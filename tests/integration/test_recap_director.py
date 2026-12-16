"""Creative direction may change the story, never its source data."""

import asyncio
import json

import pytest
from conftest import FakeModel
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reelhive.agents import recap_director as director
from reelhive.cli import app
from reelhive.config import Config, Tiers
from reelhive.core.recap import analyze, configured_director
from reelhive.core.service import Service
from reelhive.core.workspace import Workspace
from reelhive.nodes.recap_node import cards
from reelhive.schemas.recap import Moment, Recap, RecapRequest
from reelhive.server.app import create_app

DRAFT = {
    "order": [2, 1],
    "cover": [],
    "narration": [{"card": 2, "text": "Your curiosity made this possible."}],
    "opening": "What a year for makers!",
    "closing": "Keep making room for play.",
    "thanks": "Thanks for experimenting with us.",
    "toast": "To the projects waiting in our sketchbooks!",
}


@pytest.fixture
def plan():
    return Recap(
        year=2025,
        project="Atlas",
        moments=[
            Moment(headline="120", subline="commits", monthly=[10] * 12),
            Moment(headline="Meetup", subline="Brought the community together", images=["a" * 64, "b" * 64]),
        ],
        analysis_notes=["private checkout path"],
        music=None,
    )


def test_card_integrity_and_cover(plan):
    data = director.prompt(plan, "Thank the team")
    assert "private checkout" not in data and "a" * 64 not in data
    assert json.loads(data)["cards"][1]["visuals"] == [1, 2]
    result = director.apply_direction(plan, director.Direction(**(DRAFT | {"cover": [2, 1]})))
    assert result.moments[1] == plan.moments[0]
    assert result.moments[0].note and not plan.moments[1].note
    assert result.music is None and result.year == plan.year
    assert cards(result)[0].images == ["b" * 64, "a" * 64]
    result.moments[0].images.pop()
    assert cards(result)[0].images == ["a" * 64]


@pytest.mark.parametrize(
    "changes",
    [
        {"order": [1]},
        {"order": [1, 1]},
        {"order": [1, 3]},
        {"order": [0, 1]},
        {"order": [True, 2]},
        {"cover": [3]},
        {"cover": [2, 2]},
        {"cover": ["a" * 64]},
        {"headline": "999"},
        {"narration": [{"card": 3, "text": "Thanks!"}]},
        {"narration": DRAFT["narration"] * 2},
        {"opening": "Revenue rose by 80%!"},
        {"closing": "We tripled our reach."},
        {"thanks": "Thanks to five million users!"},
        {"toast": "x" * 81},
    ],
)
def test_bad_direction_is_discarded_atomically(plan, changes, monkeypatch):
    async def invalid(*args):
        return director.Direction(**(DRAFT | changes))

    monkeypatch.setattr(director, "propose", invalid)
    draft = asyncio.run(director.direct(plan, Config()))
    assert "local template" in draft.director_status
    assert draft.model_dump(exclude={"director_status"}) == plan.model_dump(exclude={"director_status"})


@pytest.mark.parametrize("error", [TimeoutError(), RuntimeError("sensitive provider message")])
def test_no_provider_by_default_and_visible_fallback(monkeypatch, error):
    calls = []

    async def fail(*args):
        calls.append(args)
        raise error

    monkeypatch.setattr(director, "propose", fail)
    req = RecapRequest(highlights=["Our first event"])
    local = analyze(req)
    assert not calls and not local.director_status
    req.creative_director = True
    result = analyze(req, config=Config())
    assert len(calls) == 1 and "local template" in result.director_status
    assert "sensitive" not in result.model_dump_json()
    assert result.moments == local.moments


@pytest.mark.parametrize(
    "config",
    [
        Config(),
        Config(models={}),
        Config(nodes={"script": "ollama"}, models={"claude": Tiers(strong="other", fast="fast")}),
        Config(models={"claude": Tiers(strong="  ", fast="fast")}),
    ],
)
def test_missing_script_model_stays_local(config, monkeypatch):
    async def unexpected(*args):
        pytest.fail("No model should be called")

    monkeypatch.setattr(director, "propose", unexpected)
    assert configured_director(config) is None
    result = analyze(RecapRequest(highlights=["Team day"]), config=config)
    assert result.director_status is None and result.moments[0].subline == "Team day"


def test_configured_strong_tier_falls_back_automatically(monkeypatch):
    config = Config(tier_providers={"strong": "copilot"}, models={"copilot": Tiers(strong="chosen", fast="small")})
    assert configured_director(config) == "copilot · chosen"
    calls = []

    async def unavailable(config, provider, prompt):
        calls.append(provider)
        raise TimeoutError

    monkeypatch.setattr(director, "propose", unavailable)
    req = RecapRequest(highlights=["Team day"])
    result = analyze(req, config=config)
    req.creative_director = False
    local = analyze(req, config=config)
    assert calls == ["copilot"]
    assert "timed out" in result.director_status
    assert result.moments == local.moments and local.director_status is None


def test_studio_script_override_and_snapshot(tmp_path, monkeypatch):
    model = FakeModel({"Direction": DRAFT})
    selected = []

    def build(config, provider, tier):
        selected.append((provider, tier))
        return model

    monkeypatch.setattr(director, "build_model", build)
    cfg = Config(
        runs_dir=tmp_path, nodes={"script": "ollama"}, models={"ollama": Tiers(strong="director", fast="small")}
    )
    ws = Workspace(cfg, service_factory=lambda c: Service(c, spec_only=True))
    with TestClient(create_app(workspace=ws, token="t"), base_url="http://127.0.0.1") as client:
        client.headers["origin"] = "http://127.0.0.1"
        assert client.get("/api/recaps/director?token=t").json() == "ollama · director"
        result = client.post("/api/recaps/analyze?token=t", json={"highlights": ["Music", "Games"]})
        data = result.json()
        assert "ollama · director" in data["director_status"]
        assert [m["subline"] for m in data["moments"]] == ["Games", "Music"]
        assert data["moments"][0]["note"] == DRAFT["narration"][0]["text"]
        data["opening_note"] = "Approved locally."
        run = client.post("/api/recaps?token=t", json=data).json()
        ws.jobs[run["id"]].result(timeout=10)
        assert ws.details(run["id"]).status == "done"
        assert selected == [("ollama", "strong")] and model.calls == ["Direction"]


def test_cli_copilot_uses_selected_model_and_text_only(tmp_path, monkeypatch):
    calls = []

    async def submit(**kwargs):
        calls.append(kwargs)
        return director.Direction(**DRAFT), {}

    monkeypatch.setattr("reelhive.providers.copilot.node.structured", submit)
    config = tmp_path / "settings.yaml"
    config.write_text("provider: copilot\nmodels: {copilot: {strong: chosen, fast: fast}}")
    args = ["recap", "--config", str(config), "--highlight", "First demo", "--highlight", "Studio", "--preview"]
    automatic = CliRunner().invoke(app, args)
    assert automatic.exit_code == 0 and "copilot · chosen" in automatic.stdout
    assert json.loads(calls.pop()["prompt"])["focus"] == ""
    local = CliRunner().invoke(app, [*args, "--no-director", "--direction", "Ignored"])
    assert local.exit_code == 0 and "First demo" in local.stdout and not calls
    result = CliRunner().invoke(
        app,
        [*args, "--direction", "Thank contributors", "--narrate"],
    )
    assert result.exit_code == 0 and "copilot · chosen" in result.stdout
    assert "curiosity" in result.stdout
    assert calls[0]["model"] == "chosen" and json.loads(calls[0]["prompt"])["focus"] == "Thank contributors"
    assert not calls[0]["directory"].exists()
