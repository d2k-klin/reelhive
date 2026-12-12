"""Small, reversible presentation edits from the vision reviewer. No asset paths or copy from the model."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from reelhive.schemas.scene_spec import ImageScene, SceneSpec, ScreenshotScene


class VisualRepair(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scene: int = Field(ge=1)
    action: Literal["clean", "overlay", "center", "split-left", "split-right", "hide_pointer", "larger_detail"]
    reason: str = Field(min_length=1, max_length=240)


def apply_repairs(spec: SceneSpec, repairs: list[dict]) -> list[dict]:
    changes = []
    timeline = spec.timeline()
    seen = set()
    for raw in repairs:
        repair = VisualRepair.model_validate(raw)
        shot = next((s for s in spec.scenes if s.index == repair.scene), None)
        if not shot:
            continue
        action = repair.action
        field: str
        value: str | bool
        if action in ("clean", "overlay") and not shot.visual and shot.continuity == "auto":
            position = timeline.index(shot)
            prior = getattr(timeline[position - 1], "visual", None) if position else None
            if not prior or prior.media != "image":
                continue
            field, value = "continuity", action
        elif action in ("center", "split-left", "split-right") and isinstance(shot, (ImageScene, ScreenshotScene)):
            field, value = "layout", action
        elif action == "hide_pointer" and shot.visual and shot.walkthrough == "auto":
            field, value = "walkthrough", "off"
        elif action == "larger_detail" and (getattr(shot.text, "subline", None) or getattr(shot.text, "body", None)):
            field, value = "larger_detail", True
        else:
            continue
        key = (shot.index, field)
        before = getattr(shot, field)
        if key in seen or before == value:
            continue
        seen.add(key)
        setattr(shot, field, value)
        changes.append(
            {"scene": shot.index, "before": {field: before}, "after": {field: value}, "reason": repair.reason}
        )
    return changes
