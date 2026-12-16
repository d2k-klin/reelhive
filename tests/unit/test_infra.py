"""Events, config, levels, provider factory, music library, doctor."""

import json
import runpy
from types import SimpleNamespace

import pytest

from reelhive.agents.music_director import MusicChoice, MusicDirectorNode
from reelhive.audio.music_library import MOODS, MUSIC_DIR, load_manifest, pick_track
from reelhive.config import REPO_ROOT, Config, load_config
from reelhive.core.events import EventBus, replay
from reelhive.doctor import run_checks
from reelhive.levels import LEVELS
from reelhive.providers.factory import ProviderError, build_models


def test_events_fan_out_log_and_replay(tmp_path):
    seen = []
    bus = EventBus(tmp_path / "run.log.jsonl")
    bus.subscribe(seen.append)
    bus.emit("node.started", node="script")
    bus.emit("node.finished", node="script", status="completed", seconds=1.0, tokens=10)
    with pytest.raises(ValueError):
        bus.emit("node.exploded", node="x")
    assert [e.type for e in seen] == ["node.started", "node.finished"]
    assert [(e.type, e.data) for e in replay(tmp_path / "run.log.jsonl")] == [(e.type, e.data) for e in seen]


def test_config_defaults_and_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert load_config().models["claude"].strong == "claude-sonnet-5-5"
    (tmp_path / "config.yaml").write_text("models:\n  claude: {strong: a, fast: b}\nruns_dir: out\n")
    cfg = load_config()
    assert (cfg.models["claude"].fast, str(cfg.runs_dir)) == ("b", "out")


def test_small_level_pins_accent_and_speed(brief):
    voice = brief.voice.model_copy(update={"accent": "uk", "speed": 1.2})
    filled = LEVELS["low"].defaults(brief.model_copy(update={"voice": voice}))
    assert (filled["voice"].accent, filled["voice"].speed, filled["voice"].gender) == ("us", 1.0, "female")
    assert LEVELS["low"].approval_stops == ()


def test_factory_builds_claude_tiers():
    models = build_models(Config())
    assert {t: m.get_config()["model_id"] for t, m in models.items()} == {
        "strong": "claude-sonnet-5-5",
        "fast": "claude-haiku-5-5",
    }


def test_factory_rejects_unavailable_providers():
    with pytest.raises(ProviderError, match="models.ollama"):
        build_models(Config(provider="ollama"))
    with pytest.raises(ProviderError, match="models.claude"):
        build_models(Config(models={}))


def test_music_manifest_is_cc0_and_complete():
    tracks = load_manifest()
    assert {t["mood"] for t in tracks} == set(MOODS)
    for t in tracks:
        assert t["license"] == "CC0-1.0" and t["source"]
        assert (MUSIC_DIR / t["file"]).exists()


@pytest.mark.parametrize("mood", ["cheerful", "professional", "happy"])
def test_new_music_moods_are_available_in_briefs_and_defaults(brief, mood):
    defaults = Config.model_validate({"defaults": {"music_mood": mood}}).defaults
    selected = type(brief).model_validate({**brief.model_dump(), "music_mood": defaults.music_mood})
    tracks = [t for t in load_manifest() if t["mood"] == mood]
    assert len({t["file"] for t in tracks}) >= 2
    for track in tracks:
        ctx = SimpleNamespace(brief=selected, events=SimpleNamespace(emit=lambda *args, **kwargs: None))
        MusicDirectorNode().apply(ctx, MusicChoice(mood="tech", bpm=track["bpm"], reason="Test"))
        assert ctx.music["file"] == str(MUSIC_DIR / track["file"])


def test_pick_track_prefers_mood_then_nearest_bpm():
    assert pick_track("calm", 150)["mood"] == "calm"
    assert pick_track("polka", 118)["bpm"] == 120
    assert pick_track("tech", 110)["file"].endswith("tech-110.mp3")


@pytest.mark.parametrize("level", ["low", "medium", "high"])
def test_music_director_honors_selected_track_at_every_level(brief, level):
    track = load_manifest()[0]
    ctx = SimpleNamespace(brief=brief.model_copy(update={"level": level, "music_track": track["file"]}))
    MusicDirectorNode().apply(ctx, MusicChoice(mood="calm", bpm=150, reason="Test"))
    assert ctx.music == {**track, "file": str(MUSIC_DIR / track["file"])}


def test_music_director_rejects_invalid_track_at_low_level(brief):
    ctx = SimpleNamespace(brief=brief.model_copy(update={"level": "low", "music_track": "missing.mp3"}))
    with pytest.raises(ValueError, match="CC0 library"):
        MusicDirectorNode().apply(ctx, MusicChoice(mood="calm", bpm=150, reason="Test"))


def test_doctor_reports_credit_state(monkeypatch):
    monkeypatch.setenv("REELHIVE_DISABLE_CREDIT", "true")
    credit = {r.name: r for r in run_checks()}["credit"]
    assert "disabled" in credit.detail and not credit.required
    monkeypatch.delenv("REELHIVE_DISABLE_CREDIT")
    assert "on" in {r.name: r for r in run_checks()}["credit"].detail


def test_manifest_json_is_well_formed():
    assert json.loads((MUSIC_DIR / "manifest.json").read_text())["tracks"]


def test_placeholder_generator_preserves_curated_music(tmp_path, monkeypatch):
    curated = {"file": "piano.mp3", "source": "https://example.com/piano", "license": "CC0-1.0"}
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"tracks": [curated]}))
    generator = runpy.run_path(str(REPO_ROOT / "scripts/make_music.py"))["main"]
    monkeypatch.setitem(generator.__globals__, "OUT", tmp_path)
    monkeypatch.setitem(generator.__globals__, "TRACKS", {})
    generator()
    assert json.loads(manifest.read_text())["tracks"] == [curated]


@pytest.mark.parametrize(
    ("version", "ok"),
    [
        ("v20.19.0", False),
        ("v22.22.1", False),
        ("v22.22.2", True),
        ("v22.23.0", True),
        ("v23.11.0", False),
        ("v24.14.0", False),
        ("v24.15.0", True),
        ("v25.0.0", False),
        ("v26.0.0", True),
        ("v27.0.0", True),
        ("v22.22", False),
        ("", False),
    ],
)
def test_doctor_checks_supported_node_versions(monkeypatch, version, ok):
    from reelhive import doctor

    monkeypatch.setattr(doctor.shutil, "which", lambda _name: "/usr/bin/node")
    monkeypatch.setattr(doctor.subprocess, "run", lambda *_a, **_k: SimpleNamespace(stdout=f"{version}\n"))
    assert doctor._node_version()[0] is ok
