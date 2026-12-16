"""LLM-as-judge with fixed rubrics (plan §7). One judge model scores every provider's output."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from pydantic import BaseModel, Field
from strands import Agent
from strands.models.model import Model

from reelhive.config import Config
from reelhive.core.events import EventBus
from reelhive.providers.factory import build_model, model_id
from reelhive.schemas.brief import Brief, Generate
from reelhive.schemas.scene_spec import SceneSpec
from reelhive.schemas.script import Script

RUBRICS = Path(__file__).parents[1] / "rubrics"
Score = Field(ge=1, le=5)


@dataclass(frozen=True)
class CopilotJudge:
    model: str


Judge = Model | CopilotJudge


def build_judge(config: Config, provider: str) -> Judge | None:
    if provider == "none":
        return None
    if provider == "copilot":
        return CopilotJudge(model_id(config, provider, "strong"))
    return build_model(config, provider, "strong")


class ScriptJudgement(BaseModel):
    hook: int = Score
    clarity: int = Score
    audience_fit: int = Score
    storyline: int = Score
    cta: int = Score
    notes: str = ""


class SuggestionJudgement(BaseModel):
    specific: int = Score
    label_fidelity: int = Score
    variety: int = Score
    safe: int = Score


class PromptScore(BaseModel):
    scene: int
    relevance: int = Score
    style: int = Score
    no_product_ui: int = Score


class PromptJudgement(BaseModel):
    scores: list[PromptScore]


def concept_prompts(spec: SceneSpec) -> list[tuple[int, str, str]]:
    return [
        (s.index, s.visual_request.prompt, s.narration)
        for s in spec.scenes
        if s.visual_request.kind == "concept" and s.visual_request.prompt
    ]


async def _ask(model: Judge, rubric: str, prompt: str, output: type[BaseModel]) -> tuple[Any, int]:
    system = (RUBRICS / rubric).read_text()
    if isinstance(model, CopilotJudge):
        from reelhive.providers.copilot.node import structured

        with TemporaryDirectory() as directory:
            verdict, usage = await structured(
                name="judge",
                model=model.model,
                system=system,
                prompt=prompt,
                output=output,
                directory=Path(directory),
                events=EventBus(),
            )
        return output.model_validate(verdict), usage["totalTokens"]
    agent = Agent(model=model, system_prompt=system, callback_handler=None)
    result = await agent.invoke_async(prompt, structured_output_model=output)
    return result.structured_output, result.metrics.accumulated_usage["totalTokens"]


async def judge_run(model: Judge, brief: Brief, script: Script, spec: SceneSpec | None) -> dict[str, Any]:
    beats = "\n".join(f"{i}. [{b.role}] {b.narration}" for i, b in enumerate(script.beats, 1))
    verdict, tokens = await _ask(
        model,
        "script.md",
        f"Audience: {brief.audience}\nStoryline: {brief.storyline}\nTone: {brief.tone}\n"
        f"Closing idea (the writers polish it): {brief.closing}\n\nScript:\n{beats}",
        ScriptJudgement,
    )
    scores: dict[str, Any] = {f"judge_{k}": v for k, v in verdict.model_dump(exclude={"notes"}).items()}
    scores["judge_notes"] = verdict.notes
    prompts = concept_prompts(spec) if spec else []
    if prompts:
        style = brief.visuals.generate.style if isinstance(brief.visuals.generate, Generate) else "(none given)"
        listed = "\n".join(f"Scene {i}: prompt: {p}\n  narration: {n}" for i, p, n in prompts)
        judged, more = await _ask(model, "image-prompts.md", f"Requested style: {style}\n\n{listed}", PromptJudgement)
        tokens += more
        if sorted(s.scene for s in judged.scores) != sorted(index for index, _, _ in prompts):
            raise ValueError("The judge must score each requested image prompt exactly once.")
        for field in ("relevance", "style", "no_product_ui"):
            values = [getattr(s, field) for s in judged.scores]
            scores[f"judge_prompt_{field}"] = sum(values) / len(values)
    scores["judge_tokens"] = tokens
    return scores


async def judge_suggestions(model: Judge, brief: Brief, script: Script, suggestions: Any) -> dict[str, Any]:
    """M6: score the quick actions offered for the first beat (plan §7, suggestions metric)."""
    beats = "\n".join(f"{i}. [{b.role}] {b.narration}" for i, b in enumerate(script.beats, 1))
    listed = "\n".join(f"- {s.label}: {s.instruction}" for s in suggestions.suggestions)
    verdict, tokens = await _ask(
        model,
        "suggestions.md",
        f"Audience: {brief.audience}\nStoryline: {brief.storyline}\nClosing idea: {brief.closing}\n\n"
        f"Script:\n{beats}\n\nSuggestions for beat 1:\n{listed}",
        SuggestionJudgement,
    )
    return {**{f"judge_suggestion_{k}": v for k, v in verdict.model_dump().items()}, "judge_tokens_suggestions": tokens}
