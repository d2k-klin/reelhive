"""A recap is a snapshot. Rendering a reviewed plan never reads its sources again."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from reelhive.schemas.voice import VoiceName

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Highlight = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Format = Literal["9:16", "16:9", "1:1"]
MonthCounts = Annotated[list[Annotated[int, Field(ge=0)]], Field(min_length=12, max_length=12)]


MediaId = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
Template = Literal["showcase", "classic"]


class RecapRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    year: int = Field(default_factory=lambda: datetime.now(UTC).year, ge=1971, le=9998)
    project: Title | None = None
    repos: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]] = Field(
        default_factory=list, max_length=10
    )
    highlights: list[Highlight] = Field(default_factory=list, max_length=8)
    creative_director: bool | None = Field(
        None, description="Use the configured script model by default. Set false for template-only planning."
    )
    direction: str = Field("", max_length=240)
    milestones: bool = True
    portfolio: bool = True
    capture: bool = False
    site_url: str | None = Field(None, max_length=512, pattern=r"^https://")
    product_urls: list[
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=560, pattern=r"^[^=]+?=https://.+")]
    ] = Field(default_factory=list, max_length=16)
    github_stats: bool = False
    activity: bool = True
    media_dir: str | None = Field(None, min_length=1, max_length=512)

    @model_validator(mode="after")
    def sources(self) -> RecapRequest:
        if self.year > datetime.now(UTC).year:
            raise ValueError("Choose this year or a past year.")
        if not self.repos and not self.highlights:
            raise ValueError("Add a Git project or at least one highlight.")
        return self


class Moment(BaseModel):
    kicker: Title | None = None
    headline: Title
    subline: Highlight
    monthly: MonthCounts | None = None
    icon: MediaId | None = None
    images: list[MediaId] = Field(default_factory=list, max_length=9)
    note: Note = ""

    @model_validator(mode="after")
    def one_visual(self) -> Moment:
        if self.monthly is not None and (self.images or self.icon):
            raise ValueError("A chart occupies the image area. Put images on a separate highlight.")
        return self


class Recap(BaseModel):
    year: int = Field(ge=1971, le=9998)
    project: Title
    moments: list[Moment] = Field(min_length=1, max_length=26)
    analysis_notes: list[str] = Field(default_factory=list)
    director_status: str | None = None
    cover_images: list[MediaId] = Field(default_factory=list, max_length=6)
    mr_d: bool = False
    format: Format = "9:16"
    template: Template = "classic"
    music: str | None = "another-august.mp3"
    narrator: bool = False
    voice: VoiceName = "af_heart"
    opening_note: Note = ""
    closing_note: Note = ""
    thanks: Highlight = "To everyone who built, tested, read or cheered us on, thank you."
    toast: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=80)] = (
        "Here’s to even bigger dreams and more wins together."
    )

    @field_validator("music")
    @classmethod
    def library_track(cls, value: str | None) -> str | None:
        if value is not None:
            from reelhive.audio.music_library import load_manifest

            if value not in {track["file"] for track in load_manifest()}:
                raise ValueError("Choose a track from the music library, or turn off music.")
        return value

    @property
    def voiced(self) -> bool:
        return self.narrator and bool(self.opening_note or self.closing_note or any(m.note for m in self.moments))
