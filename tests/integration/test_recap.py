"""Year in Review uses real Git and the local production path without a provider."""

import json
import os
import subprocess
from datetime import UTC, datetime

import httpx
import pytest
from conftest import stub_renderer
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reelhive.audio.mixer import probe
from reelhive.cli import app
from reelhive.core.recap import analyze
from reelhive.core.service import Service
from reelhive.core.workspace import Workspace
from reelhive.nodes.recap_node import cards, recap_brief
from reelhive.schemas.recap import RecapRequest
from reelhive.schemas.scene_spec import CREDIT_TEXT
from reelhive.server.app import create_app


def git(path, *args, day="2023-02-01"):
    stamp = f"{day}T12:00:00Z"
    subprocess.run(
        ["git", "-C", str(path), *args],
        check=True,
        env={
            **os.environ,
            "GIT_AUTHOR_NAME": "Example",
            "GIT_COMMITTER_NAME": "Example",
            "GIT_AUTHOR_EMAIL": "example@example.org",
            "GIT_COMMITTER_EMAIL": "example@example.org",
            "GIT_AUTHOR_DATE": stamp,
            "GIT_COMMITTER_DATE": stamp,
        },
    )


def commit(path, message, day):
    git(path, "add", ".")
    git(path, "commit", "--allow-empty", "-qm", message, day=day)


def test_combined_history_year_boundaries_and_shared_commits(tmp_path):
    a = tmp_path / "one"
    b = tmp_path / "two"
    a.mkdir()
    git(a, "init", "-q")
    commit(a, "Initial", "2022-12-31")
    commit(a, "feat: add offline mode", "2023-01-01")
    git(tmp_path, "clone", "-q", str(a), str(b))
    commit(a, "Add secret key", "2023-12-31")
    commit(a, "Add future", "2024-01-01")
    commit(b, "Ship new docs", "2023-12-31")
    plan = analyze(RecapRequest(year=2023, repos=[str(a), str(b), str(a)], highlights=["We met in person"]))
    assert [m.headline for m in plan.moments[:3]] == ["3", "+200%", "December"]
    assert plan.moments[0].subline == "commits across 2 active days"
    assert plan.moments[2].monthly == [1] + [0] * 10 + [2]
    assert [m.subline for m in plan.moments[3:]] == ["Added offline mode", "Shipped new docs", "We met in person"]
    assert str(tmp_path) not in plan.model_dump_json()
    assert "example.org" not in plan.model_dump_json()


def test_portfolio_uses_year_end_snapshot_and_publication_dates(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "index.html").write_text("""
        <section id="apps"><article><h3>Atlas</h3></article></section>
        <section id="games"><h3>Island</h3></section>
        <section id="open-source"><h3>Wind</h3><h3>Sun</h3></section>
        <a href="/news-weekly/">News Weekly</a>""")
    posts = tmp_path / "content/blog"
    posts.mkdir(parents=True)
    for name in ["blog", "journal", "weekly", "_template", "draft", "future"]:
        (posts / f"{name}.html").write_text(f"""---
title: A day: in the life
publication: {name if name in ("journal", "weekly") else "blog"}
draft: {"true" if name == "draft" else "false"}
date: {"2024" if name == "future" else "2023"}-01-01
---
""")
    (posts / "spring.md").write_text("---\ntitle: Spring edition\ndate: 2023-04-04\npublication: journal\n---")
    (posts / "link.html").symlink_to(posts / "blog.html")
    for day in range(1, 11):
        commit(tmp_path, "Add content", f"2023-02-{day:02d}")
    (tmp_path / "index.html").write_text("<section id='apps'><h3>Next year</h3></section>")
    commit(tmp_path, "New year", "2024-02-01")
    plan = analyze(RecapRequest(year=2023, repos=[str(tmp_path)]))
    assert [m.headline for m in plan.moments[:6]] == [
        "1 app",
        "1 game",
        "2 open-source tools",
        "1 blog article",
        "2 journal posts",
        "1 weekly issue",
    ]
    assert plan.moments[0].subline == "Atlas"
    assert plan.moments[3].subline == "A day: in the life"
    assert plan.moments[5].kicker == "News Weekly"
    assert plan.moments[6].monthly == [3, 3, 3] + [4] * 9
    assert plan.moments[8].subline == "commits by Feb 10"
    assert not any("%" in m.headline for m in plan.moments)
    assert analyze(RecapRequest(year=2023, repos=[str(tmp_path)], portfolio=False)).moments[0].headline == "10"


def test_public_history_pagination_and_failure(monkeypatch):
    def get(client, url, params):
        if not url.endswith("/commits"):
            return httpx.Response(
                200, request=httpx.Request("GET", url), json={"total_count": 0} if url.endswith("/runs") else []
            )
        assert url == "https://api.github.com/repos/team/project/commits"
        page = params["page"]
        row = {
            "sha": str(page),
            "commit": {"committer": {"date": "2023-10-12T10:00:00Z"}, "message": "Add public docs"},
        }
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json=[row],
            headers={"Link": '<https://example.com/>; rel="next"'} if page == 1 else {},
        )

    monkeypatch.setattr(httpx.Client, "get", get)
    request = RecapRequest(repos=["https://github.com/team/project.git"], year=2023, milestones=False)
    assert [m.headline for m in analyze(request).moments] == ["2"]
    monkeypatch.setattr(
        httpx.Client,
        "get",
        lambda *a, **kw: httpx.Response(403, request=httpx.Request("GET", "https://api.github.com")),
    )
    with pytest.raises(ValueError, match="GitHub could not"):
        analyze(request)


def test_notes_only_cli_and_invalid_sources(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # Do not pick up a developer's configured model.
    result = CliRunner().invoke(
        app, ["recap", "--year", "2023", "--preview", "--highlight", "First demo", "--highlight", "First sale"]
    )
    assert result.exit_code == 0
    assert "First demo" in result.stdout and "First sale" in result.stdout and "2024" in result.stdout
    assert "commit" not in result.stdout
    with pytest.raises(ValueError, match="at least one"):
        RecapRequest()
    with pytest.raises(ValueError, match="past year"):
        RecapRequest(year=datetime.now(UTC).year + 1, highlights=["future"])
    for repo in [str(tmp_path), "https://example.com/team/project"]:
        with pytest.raises(ValueError, match="Git"):
            analyze(RecapRequest(repos=[repo]))
    git(tmp_path, "init", "-q")
    commit(tmp_path, "Too late", "2024-02-01")
    with pytest.raises(ValueError, match="No commits"):
        analyze(RecapRequest(year=2023, repos=[str(tmp_path)]))


@pytest.mark.parametrize("credit", [True, False])
def test_local_export_and_credit(config, monkeypatch, credit):
    monkeypatch.delenv("REELHIVE_DISABLE_CREDIT", raising=False)
    plan = analyze(RecapRequest(year=2023, highlights=["Launched in three countries"]))
    plan.mr_d = credit
    svc = Service(config, renderer=stub_renderer)
    result = svc.run(recap_brief(plan))
    assert result.status == "done"
    info = probe(result.video)
    assert info["has_audio"] and not info["has_subtitles"]
    assert info["comment"] == (CREDIT_TEXT if credit else None)
    ctx = svc.load(result.run_dir)
    assert not ctx.models and bool(ctx.spec.credit) == credit
    assert [s.text.subline for s in ctx.spec.scenes] == [c.subline for c in cards(plan)]
    assert ctx.spec.scenes[-1].text.headline == "Cheers to 2024!"


def test_studio_review_then_queue(config):
    ws = Workspace(config, service_factory=lambda c: Service(c, spec_only=True))
    with TestClient(create_app(workspace=ws, token="t"), base_url="http://127.0.0.1") as client:
        client.headers["origin"] = "http://127.0.0.1"
        value = {"year": 2023, "highlights": ["Draft"]}
        assert client.post("/api/recaps/analyze", json=value).status_code == 401
        result = client.post("/api/recaps/analyze?token=t", json=value)
        plan = result.json()
        assert not ws.list_runs()
        plan["moments"][0]["subline"] = "Approved"
        plan["format"] = "1:1"
        view = client.post("/api/recaps?token=t", json=plan).json()
        ws.jobs[view["id"]].result(timeout=10)
        run = ws.details(view["id"])
        assert run.status == "done" and run.provider == "local"
        assert run.spec.width == run.spec.height == 1080
        assert run.spec.scenes[1].text.subline == "Approved"


def test_failed_layout_stops_before_master(config):
    def broken(spec, out, on_progress):
        out.with_name("layout.json").write_text(json.dumps({"shots": []}))

    result = Service(config, renderer=broken).run(recap_brief(analyze(RecapRequest(highlights=["Milestone"]))))
    assert result.status == "stopped" and not result.video


def test_showcase_collects_committed_media_and_freezes_the_plan(config, tmp_path):
    from PIL import Image

    from reelhive.core.recap_media import media_path

    site = tmp_path / "source"
    site.mkdir()
    git(site, "init", "-q")
    (site / "index.html").write_text("""
    <section id="apps"><article><img src="/app.png"><h3>Atlas</h3><p>Make maps.</p></article></section>
    <section id="tools"><article><h3>Shore</h3></article></section>
    """)
    extra = tmp_path / "screens"
    for folder in (site / "docs/screenshots", site / "content/blog", extra):
        folder.mkdir(parents=True)
    for path, color in [
        (site / "app.png", "red"),
        (site / "docs/screenshots/atlas-desktop.png", "green"),
        (site / "story.webp", "blue"),
        (extra / "Shore.png", "yellow"),
    ]:
        Image.new("RGB", (120, 80), color).save(path)
    (site / "link.png").symlink_to(site / "app.png")
    for title, cover in [("Story", "story.webp"), ("Link", "link.png"), ("Outside", "../../secret.png")]:
        (site / f"content/blog/{title}.md").write_text(f"---\ntitle: {title}\ncover: /{cover}\ndate: 2023-02-01\n---")
    commit(site, "Published", "2023-02-12")
    (site / "app.png").write_bytes(b"not an image")
    plan = analyze(RecapRequest(year=2023, repos=[str(site)], media_dir=str(extra)), config.runs_dir)
    assert plan.template == "showcase" and plan.format == "16:9" and not plan.mr_d
    apps, atlas, tools, posts = plan.moments[:4]
    assert apps.images == [atlas.icon] and atlas.subline == "Make maps."
    assert len(atlas.images) == len(tools.images) == len(posts.images) == 1
    assert len(set(apps.images + atlas.images + tools.images + posts.images)) == 4
    assert str(tmp_path) not in plan.model_dump_json()
    site.rename(tmp_path / "moved")
    service = Service(config, spec_only=True)
    result = service.run(recap_brief(plan))
    spec = service.load(result.run_dir).spec
    assert spec.recap_template == "showcase"
    assert (result.run_dir / spec.scenes[2].icon).read_bytes() == media_path(config.runs_dir, atlas.icon).read_bytes()
    assert len(spec.scenes[0].gallery) == 4
    assert spec.music.endswith("/feel-good.mp3")
    with pytest.raises(ValueError):
        media_path(config.runs_dir, "../app.png")


@pytest.mark.parametrize(
    ("track", "mood"),
    [
        ("happy-moments.mp3", "happy"),
        ("bright-eyes.mp3", "cheerful"),
        ("catchy-swing.mp3", "cheerful"),
        ("city-sunshine.mp3", "professional"),
        ("exploration-theme.mp3", "professional"),
    ],
)
def test_recap_keeps_selected_soundtrack_and_mood(config, track, mood):
    plan = analyze(RecapRequest(highlights=["Team day"]))
    plan.music = track
    brief = recap_brief(plan)
    assert brief.music_track == track and brief.music_mood == mood
    service = Service(config, spec_only=True)
    spec = service.load(service.run(brief).run_dir).spec
    assert spec.music.endswith("/" + track)


def test_music_and_sparse_motivational_notes(config):
    from conftest import StubTTS

    from reelhive.schemas.recap import Recap

    tts = StubTTS()
    service = Service(config, tts=tts, spec_only=True)
    plan = analyze(RecapRequest(highlights=["First workshop", "New release"]))
    with pytest.raises(ValueError, match="library"):
        Recap.model_validate(plan.model_dump() | {"music": "../../private.mp3"})
    plan.music = None
    plan.narrator = True
    plan.voice = "bm_fable"
    plan.moments[0].note = ""
    plan.moments[1].note = "We kept going, day after day, even when it felt like we still had a long way to go."
    result = service.run(recap_brief(plan))
    spec = service.load(result.run_dir).spec
    assert tts.calls == [plan.opening_note, plan.moments[1].note, plan.closing_note]
    assert tts.voices == ["bm_fable"] * 3 and spec.music is None
    assert not spec.scenes[1].audio and not spec.scenes[1].words
    assert spec.scenes[2].duration > 7 and spec.scenes[2].words[0].start >= 0.3
    assert spec.scenes[3].start > spec.scenes[2].start + spec.scenes[2].words[-1].end
    plan.narrator = False
    assert not recap_brief(plan).narration and not recap_brief(plan).music
    plan.music = "first-light-particles.mp3"
    result = service.run(recap_brief(plan))
    spec = service.load(result.run_dir).spec
    assert spec.music.endswith("/first-light-particles.mp3") and not any(s.audio for s in spec.scenes)
    assert len(tts.calls) == 3


def test_recap_image_upload_preview_and_invalid_input(config):
    from io import BytesIO

    from PIL import Image

    data = BytesIO()
    Image.new("RGB", (120, 80), "red").save(data, "PNG")
    with TestClient(create_app(workspace=Workspace(config), token="t"), base_url="http://127.0.0.1") as client:
        client.headers["origin"] = "http://127.0.0.1"
        url = "/api/recaps/media"
        result = client.post(url + "?token=t", files={"file": ("a.png", data.getvalue())})
        key = result.json()["key"]
        assert client.get(f"{url}/{key}").status_code == 401
        preview = client.get(f"{url}/{key}?token=t")
        assert preview.headers["content-type"] == "image/webp"
        assert client.post(url + "?token=t", files={"file": ("a.jpg", b"bad")}).status_code == 422


def test_year_activity_dates_pipeline_changes_and_shared_tags(tmp_path):
    project = tmp_path / "atlas"
    project.mkdir()
    git(project, "init", "-q")
    commit(project, "First step", "2022-12-30")
    git(project, "tag", "old")
    git(project, "tag", "-a", "v1", "-m", "Published", day="2023-01-01")
    ci = project / ".github/workflows"
    ci.mkdir(parents=True)
    (ci / "tests.yml").write_text("name: Tests")
    commit(project, "Set up checks", "2023-12-31")
    git(project, "tag", "v2")
    commit(project, "Next", "2024-01-01")
    git(project, "tag", "later")
    git(tmp_path, "clone", "-q", str(project), "copy")
    sources = [str(project), str(tmp_path / "copy")]
    plan = analyze(RecapRequest(year=2023, repos=sources))
    assert [(m.kicker, m.headline) for m in plan.moments] == [
        ("Behind the scenes", "1"),
        ("Git tags", "2"),
        ("Continuous integration", "1"),
    ]
    assert "configuration" in plan.moments[-1].subline
    assert len(analyze(RecapRequest(year=2023, repos=sources, activity=False)).moments) == 1


def test_hosted_year_activity_is_optional_and_release_dates_are_utc(monkeypatch, tmp_path):
    from reelhive.core import recap_stats

    git(tmp_path, "init", "-q")
    git(tmp_path, "remote", "add", "origin", "git@github.com:team/atlas.git")
    commit(tmp_path, "First change", "2023-02-01")

    def get(repo, endpoint, params, signed_in):
        assert signed_in and repo == "team/atlas"
        if endpoint == "releases":
            return [
                {"id": i, "published_at": stamp, "draft": i == 3, "prerelease": i == 4}
                for i, stamp in enumerate(
                    [
                        "2022-12-31T23:59:59Z",
                        "2024-01-01T00:01:00+02:00",
                        "2024-01-01T00:00:00Z",
                        "2023-01-01T00:00:00Z",
                        "2023-01-01T00:00:00Z",
                    ]
                )
            ]
        assert endpoint == "actions/runs" and params["created"] == "2023-01-01..2023-12-31"
        return {"total_count": 1380 if params.get("status") == "success" else 1400}

    monkeypatch.setattr(recap_stats, "github_get", get)
    values = RecapRequest(year=2023, repos=[str(tmp_path)])
    assert not analyze(values).analysis_notes
    values.github_stats = True
    plan = analyze(values)
    assert [(m.kicker, m.headline) for m in plan.moments[-2:]] == [("Shipped", "1"), ("GitHub Actions", "1,400")]
    assert "1,380 successful" in plan.moments[-1].subline

    def missing(*args):
        raise FileNotFoundError()

    monkeypatch.setattr(recap_stats, "github_get", missing)
    partial = analyze(values)
    assert len(partial.moments) == 1 and len(partial.analysis_notes) == 2
    assert all("unavailable" in note for note in partial.analysis_notes)


def test_portfolio_capture_only_fills_unmatched_products(monkeypatch, tmp_path):
    from io import BytesIO

    from PIL import Image

    from reelhive.core import recap_capture

    git(tmp_path, "init", "-q")
    (tmp_path / "index.html").write_text("""
    <link rel="canonical" href="https://studio.example">
    <section id="apps"><article><h3>Atlas</h3><a href="/atlas">Try</a></article></section>
    <section id="games"><article><h3>Island</h3><a href="/info">Play</a></article></section>
    <section id="tools"><article><a href="/sun"><h3>Sun</h3></a></article></section>
    """)
    shots = tmp_path / "shots"
    shots.mkdir()
    Image.new("RGB", (120, 80), "red").save(shots / "atlas.png")
    commit(tmp_path, "Published", "2023-01-01")
    seen = []

    def screenshot(url):
        seen.append(url)
        stream = BytesIO()
        Image.new("RGB", (120, 80), "blue").save(stream, "PNG")
        return stream.getvalue()

    monkeypatch.setattr(recap_capture, "screenshot", screenshot)
    req = RecapRequest(year=2023, repos=[str(tmp_path)], product_urls=["Island=https://play.example/"])
    analyze(req, tmp_path / "out")
    assert not seen
    req.capture = True
    plan = analyze(req, tmp_path / "out")
    assert seen == ["https://play.example/", "https://studio.example/sun"]
    assert all(m.images for m in plan.moments if m.kicker == "On our site")
    assert "https://" not in plan.model_dump_json()
    assert len(plan.analysis_notes) == 2
    cached = analyze(req, tmp_path / "out")
    assert len(seen) == 2 and cached.moments == plan.moments
    assert all("cached preview" in note for note in cached.analysis_notes)


def test_public_tags_use_current_commits_and_skip_partial_totals(monkeypatch):
    from datetime import date

    from reelhive.core import recap_stats

    def get(repo, endpoint, params, signed_in):
        assert not signed_in
        if endpoint == "tags":
            return [{"name": "v2", "commit": {"sha": "a"}}, {"name": "v1", "commit": {"sha": "b"}}]
        if endpoint == "releases":
            return [{"id": 1, "draft": False, "prerelease": False, "published_at": "2023-06-02T12:00:00Z"}] * 100
        return {"total_count": 0}

    monkeypatch.setattr(recap_stats, "github_get", get)
    activity = recap_stats.Activity(date(2023, 12, 31))
    activity.hosted("team/atlas", {"a"})
    activity.hosted("Team/ATLAS", {"a"})
    assert activity.tags == {("v2", "a")} and activity.releases == 0
    assert any("release data unavailable" in message for message in activity.notes)
