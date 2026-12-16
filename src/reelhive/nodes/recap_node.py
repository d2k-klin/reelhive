"""Assemble the reviewed text on beat-aligned cards with an uplifting local score."""

from __future__ import annotations

from math import ceil

from reelhive.audio.music_library import MUSIC_DIR, load_manifest
from reelhive.core.context import RunContext
from reelhive.core.recap_media import media_path
from reelhive.nodes.base import FunctionNode
from reelhive.nodes.narrate_node import narrate
from reelhive.nodes.timing_node import LEAD, credit_for
from reelhive.schemas.brief import Brief
from reelhive.schemas.recap import Moment, Recap
from reelhive.schemas.scene_spec import FORMATS, HookScene, HookText, Motion, Scene, SceneSpec, Theme
from reelhive.schemas.script import Beat, Script
from reelhive.schemas.voice import Voice


def cards(plan: Recap) -> list[Moment]:
    # Sample across chapters so the cover includes both products and publications.
    groups = [m.images or ([m.icon] if m.icon else []) for m in plan.moments]
    gallery = list(dict.fromkeys(image for group in groups for image in group))
    selected = [key for key in plan.cover_images if key in gallery]
    if selected:
        gallery = selected
    elif len(gallery) > 6:
        gallery = [gallery[round(i * (len(gallery) - 1) / 5)] for i in range(6)]
    return [
        Moment(headline=str(plan.year), subline=plan.project, images=gallery[:6], note=plan.opening_note),
        *plan.moments,
        Moment(headline="We did it!", subline=plan.thanks),
        Moment(headline=f"Cheers to {plan.year + 1}!", subline=plan.toast, note=plan.closing_note),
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
        narration=plan.voiced,
        voice=Voice(name=plan.voice),
        music=plan.music is not None,
        music_track=plan.music,
        music_volume=0.075,
        sound_effects=False,
        music_mood=next((t["mood"] for t in load_manifest() if t["file"] == plan.music), None) if plan.music else None,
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

        def still(key: str) -> str:
            rel = f"visuals/recap/{key}.webp"
            target = ctx.path(rel)
            if not target.is_file():
                cached = media_path(ctx.run_dir.parent, key)
                if not cached.is_file():
                    raise ValueError("A recap image is missing. Analyze the project again or remove the image.")
                target.write_bytes(cached.read_bytes())
            return rel

        for i, card in enumerate(sequence, 1):
            duration = seconds(card)
            spoken = card.note if ctx.brief.narration else ""
            line = spoken or f"{card.headline} — {card.subline}"
            if spoken:
                ctx.events.emit("node.task", node=self.name, task=f"Voicing note {i} of {len(sequence)}")
                duration = max(duration, ceil(LEAD + narrate(ctx, i, spoken) + 0.65))
            beats.append(Beat(role="hook" if i == 1 else "cta" if i == len(sequence) else "feature", narration=line))
            scenes.append(
                HookScene(
                    index=i,
                    narration=spoken,
                    audio=f"audio/scene_{i:02d}.wav" if spoken else None,
                    words=[
                        w.model_copy(update={"start": LEAD + w.start, "end": LEAD + w.end})
                        for w in ctx.words.get(i, [])
                    ],
                    gallery=[still(key) for key in card.images] if plan.template == "showcase" else [],
                    icon=still(card.icon) if card.icon and plan.template == "showcase" else None,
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
            recap_template=plan.template,
            duration=start + (credit.duration if credit else 0),
            credit=credit,
            theme=Theme(muted="#fffaf0"),
            motion=Motion(enter=0.75, transition=0.36, open=0),
            music=str(MUSIC_DIR / plan.music) if plan.music and ctx.brief.music else None,
            music_volume=ctx.brief.music_volume,
        )
        ctx.events.emit("node.task", node=self.name, task=f"{len(scenes)} moments · {start}s")
