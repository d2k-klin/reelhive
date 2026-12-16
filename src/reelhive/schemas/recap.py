"""A recap is a snapshot. Rendering a reviewed plan never reads its sources again."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Highlight = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Format = Literal["9:16", "16:9", "1:1"]
MonthCounts = Annotated[list[Annotated[int, Field(ge=0)]], Field(min_length=12, max_length=12)]


class RecapRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    year: int = Field(default_factory=lambda: datetime.now(UTC).year, ge=1971, le=9998)
    project: Title | None = None
    repos: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]] = Field(
        default_factory=list, max_length=10
    )
    highlights: list[Highlight] = Field(default_factory=list, max_length=8)
    milestones: bool = True
    portfolio: bool = True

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


class Recap(BaseModel):
    year: int = Field(ge=1971, le=9998)
    project: Title
    moments: list[Moment] = Field(min_length=1, max_length=26)
    mr_d: bool = False
    format: Format = "9:16"
