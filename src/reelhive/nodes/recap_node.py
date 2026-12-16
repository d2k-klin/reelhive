"""Assemble the reviewed text on beat-aligned cards with an uplifting local score."""

from __future__ import annotations

from math import ceil

from reelhive.audio.music_library import pick_track
from reelhive.core.context import RunContext
from reelhive.nodes.base import FunctionNode
from reelhive.nodes.timing_node import credit_for
from reelhive.schemas.brief import Brief
from reelhive.schemas.recap import Moment, Recap
from reelhive.schemas.scene_spec import FORMATS, HookScene, HookText, Motion, Scene, SceneSpec, Theme
from reelhive.schemas.script import Beat, Script


def cards(plan: Recap) -> list[Moment]:
    return [
        Moment(headline=str(plan.year), subline=plan.project),
        *plan.moments,
        Moment(headline="We did it!", subline="To everyone who built, tested, read or cheered us on, thank you."),
        Moment(headline=f"Cheers to {plan.year + 1}!", subline="Here’s to even bigger dreams and more wins together."),
    ]


def seconds(card: Moment) -> int:
    return min(6, max(4, ceil((len(card.headline.split()) + len(card.subline.split())) / 3) + 1))


def recap_brief(plan: Recap) -> Brief:
    sequence = cards(plan)
    return Brief(
        storyline=f"{plan.project} · {plan.year} in review",
        audience="Our community",
        features=[f"{m.headline} — {m.subline}" for m in plan.moments[:8]],
        closing=sequence[-1].subline,
        format=plan.format,
        duration=sum(map(seconds, sequence)),
        tone="joyful and grateful",
        narration=False,
        sound_effects=False,
        music_mood="inspiring",
        recap=plan,
    )


class RecapNode(FunctionNode):
    name = "scenes"

    def run(self, ctx: RunContext) -> None:
        plan = ctx.brief.recap
        assert plan
        w, h = FORMATS[plan.format]
        scenes: list[Scene] = []
        beats: list[Beat] = []
        start = 0
        sequence = cards(plan)
        for i, card in enumerate(sequence, 1):
            duration = seconds(card)
            line = f"{card.headline} — {card.subline}"
            beats.append(Beat(role="hook" if i == 1 else "cta" if i == len(sequence) else "feature", narration=line))
            scenes.append(
                HookScene(
                    index=i,
                    narration=line,
                    start=start,
                    duration=duration,
                    text=HookText(headline=card.headline, subline=card.subline),
                    monthly=card.monthly,
                    kicker=card.kicker,
                )
            )
            start += duration
        ctx.script = Script(title=ctx.brief.storyline, beats=beats)
        ctx.path("script.json").write_text(ctx.script.model_dump_json(indent=2))
        credit = credit_for(ctx.brief) if plan.mr_d else None
        ctx.spec = SceneSpec(
            format=plan.format,
            width=w,
            height=h,
            scenes=scenes,
            recap_year=plan.year,
            duration=start + (credit.duration if credit else 0),
            credit=credit,
            theme=Theme(muted="#fffaf0"),
            motion=Motion(enter=0.75, transition=0.36, open=0),
            music=pick_track("inspiring", 120)["file"] if ctx.brief.music else None,
        )
        ctx.events.emit("node.task", node=self.name, task=f"{len(scenes)} moments · {start}s · local soundtrack")
