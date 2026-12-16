"""`reelhive eval` end to end on the smoke set: real graphs, fake providers, fixture site, no video."""

import asyncio
import json

from conftest import VERDICT_PASS, FakeModel, make_plan, make_script

from evals.run import gate, run_eval_async
from reelhive.config import Config
from reelhive.graphs.production import MAX_PLAN_REPAIRS
from reelhive.schemas.brief import Brief

JUDGE = {
    "ScriptJudgement": {"hook": 4, "clarity": 4, "audience_fit": 4, "storyline": 5, "cta": 4, "notes": "fine"},
    "PromptJudgement": {"scores": [{"scene": 1, "relevance": 4, "style": 5, "no_product_ui": 5}]},
    "SuggestionJudgement": {"specific": 4, "label_fidelity": 5, "variety": 3, "safe": 5},
}
SUGGESTIONS = {
    "suggestions": [
        {"label": "Punchier hook", "instruction": "Open with the tension the audience feels, in one sentence."},
        {"label": "Shorten by ~2s", "instruction": "Cut about five spoken words and keep the product name."},
        {"label": "Simpler wording", "instruction": "Use the words this audience would say out loud."},
    ]
}


def script_for(brief: Brief, drop_feature: bool = False) -> dict:
    return make_script(brief, drop=1 if drop_feature else None)


def plan_for(brief: Brief, beats: int, drop_feature: bool) -> dict:
    plan = make_plan(brief, drop_feature=1 if drop_feature else None, beats=beats)
    plan["scenes"][0]["visual_request"] = {"kind": "concept", "prompt": "a lighthouse in fog"}
    plan["scenes"][-2]["visual_request"] = {"kind": "product_ui"}
    return plan


class BriefAwareFake(FakeModel):
    """Answers each request for the brief named in its prompt, so one model serves many briefs at once."""

    def __init__(self, drop_feature: bool = False) -> None:
        super().__init__({})
        self.drop_feature = drop_feature

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        name = tool_specs[0]["name"]
        text = " ".join(c.get("text", "") for m in messages if m["role"] == "user" for c in m["content"])
        start = text.index("{", text.index("Brief ("))
        brief = Brief.model_validate(json.JSONDecoder().raw_decode(text[start:])[0])
        script = script_for(brief, self.drop_feature)
        payload = {
            "Script": script,
            "ScenePlan": plan_for(brief, len(script["beats"]), self.drop_feature),
            "MusicChoice": {"mood": "tech", "bpm": 110, "reason": "fits"},
            "Verdict": VERDICT_PASS,
            "Suggestions": SUGGESTIONS,
        }[name]
        self.calls.append(name)
        yield {"messageStart": {"role": "assistant"}}
        yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": f"t{len(self.calls)}", "name": name}}}}
        yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(payload)}}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "tool_use"}}
        usage = {"inputTokens": 10, "outputTokens": 5, "totalTokens": 15}
        yield {"metadata": {"usage": usage, "metrics": {"latencyMs": 1}}}


def test_smoke_eval_compares_providers_and_gates(tmp_path):
    fakes = {"good": BriefAwareFake(), "lossy": BriefAwareFake(drop_feature=True)}
    report = asyncio.run(
        run_eval_async(
            ["good", "lossy"],
            Config(),
            "smoke",
            judge=FakeModel({k: [v] * 10 for k, v in JUDGE.items()}),
            out_dir=tmp_path,
            models_for=lambda p: {"strong": fakes[p], "fast": fakes[p]},
            concurrency=3,
        )
    )
    good, lossy = report["providers"]["good"], report["providers"]["lossy"]
    assert good["briefs"] == lossy["briefs"] == 5
    assert good["success"] == 1.0 and good["schema_first_try"] == 1.0, [
        (r["brief"], r["outcome"], r.get("error")) for r in report["records"] if r["provider"] == "good"
    ]
    assert good["feature_coverage"] == good["duration_ok"] == good["pace_ok"] == 1.0
    assert good["product_ui_generated"] == 0
    assert 0 < good["visual_coverage"] <= 1  # the screenshot brief resolves its product UI scene locally
    assert good["image_count"] > 0 and good["judge_prompt_relevance"] == 4  # the generate brief's prompt
    assert good["judge_suggestion_specific"] == 4 and good["judge_suggestion_variety"] == 3  # M6 metric
    assert good["judge_storyline"] == 5 and good["tokens"] > 0 and "script" in good["node_seconds"]

    assert lossy["feature_coverage"] < 1 and lossy["success"] < 1 and lossy["fix_iterations"] == MAX_PLAN_REPAIRS
    assert any("Feature coverage" in p for p in gate({"good": lossy}, {"good": good}))
    assert gate({"good": good}, {"good": good}) == []

    out = tmp_path / next(p.name for p in tmp_path.iterdir())
    assert {"results.json", "report.md", "report.html"} <= {p.name for p in out.iterdir()}
    assert not list(out.rglob("*.mp4"))  # evals never render video
    assert "| Metric | good | lossy |" in (out / "report.md").read_text()


def test_cli_copilot_generation_and_rubrics(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from reelhive.cli import app

    cfg = tmp_path / "settings.yaml"
    cfg.write_text(
        "provider: copilot\nmodels: {copilot: {strong: judge-and-script, fast: planner}}\n"
        "nodes: {script: claude}\ntier_providers: {fast: claude}\n"
    )
    calls = []
    judge_dirs = []

    async def submit(*, name, model, system, prompt, output, directory, events):
        calls.append((name, model, output.__name__))
        if name == "judge":
            assert directory.is_dir() and "evaluation judge" in system
            judge_dirs.append(directory)
            payload = JUDGE[output.__name__]
        else:
            start = prompt.index("{", prompt.index("Brief ("))
            brief = Brief.model_validate(json.JSONDecoder().raw_decode(prompt[start:])[0])
            script = script_for(brief)
            payload = {
                "Script": script,
                "ScenePlan": plan_for(brief, len(script["beats"]), False),
                "MusicChoice": {"mood": "happy", "bpm": 150, "reason": "Warm and hopeful"},
                "Verdict": VERDICT_PASS,
            }[output.__name__]
            if name == "music":
                assert all(mood in prompt and mood in system for mood in ("cheerful", "professional", "happy"))
        return output.model_validate(payload), {"inputTokens": 10, "outputTokens": 5, "totalTokens": 15}

    monkeypatch.setattr("reelhive.providers.copilot.node.structured", submit)
    baseline = tmp_path / "baseline.json"
    result = CliRunner().invoke(
        app, ["eval", "--config", str(cfg), "--set", "smoke", "--out", str(tmp_path), "--save-baseline", str(baseline)]
    )
    assert result.exit_code == 0, (result.stdout, result.exception)
    saved = json.loads(baseline.read_text())
    assert saved["judge"] == "copilot" and saved["providers"]["copilot"]["success"] == 1
    assert saved["providers"]["copilot"]["judge_hook"] == 4
    assert saved["providers"]["copilot"]["judge_prompt_style"] == 5
    assert calls.count(("judge", "judge-and-script", "ScriptJudgement")) == 5
    assert ("judge", "judge-and-script", "PromptJudgement") in calls
    assert ("music", "planner", "MusicChoice") in calls
    assert all(not directory.exists() for directory in judge_dirs)
    records = json.loads(next(tmp_path.glob("*/results.json")).read_text())["records"]
    assert all(r["judge_tokens"] >= 15 for r in records)


def test_cli_failed_judge_never_writes_or_passes_baseline(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from reelhive.cli import app

    async def failed(chosen, config, set_name, judge, out, concurrency):
        from evals.metrics.judge import CopilotJudge

        assert chosen == ["copilot"] and isinstance(judge, CopilotJudge)
        return {
            "dir": str(out),
            "providers": {"copilot": {"success": 1}},
            "records": [{"provider": "copilot", "brief": "b", "judge_error": "no credentials"}],
        }

    monkeypatch.setattr("evals.run.run_eval_async", failed)
    args = ["eval", "--config", "evals/copilot.yaml", "--providers", "copilot", "--judge", "copilot"]
    baseline = tmp_path / "baseline.json"
    result = CliRunner().invoke(app, [*args, "--save-baseline", str(baseline)])
    assert result.exit_code == 1 and "judging failed" in result.stdout and not baseline.exists()
    baseline.write_text(json.dumps({"set": "core", "judge": "copilot", "providers": {"copilot": {"success": 1}}}))
    result = CliRunner().invoke(app, [*args, "--baseline", str(baseline)])
    assert result.exit_code == 1 and "judging failed" in result.stdout
    result = CliRunner().invoke(app, [*args, "--baseline", str(baseline), "--judge", "none"])
    assert result.exit_code == 2 and "Baseline set or judge" in result.stderr
