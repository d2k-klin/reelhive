"""Validated brief and local visual sources (plan §4)."""

from __future__ import annotations

import re
from typing import Annotated, Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from reelhive.schemas.recap import Recap
from reelhive.schemas.scene_spec import Direction, IntroText, Scene
from reelhive.schemas.voice import Voice

Color = Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
# What a Reel, Short or TikTok needs that an explainer doesn't: vertical, quick cuts, readable muted (most feeds
# autoplay without sound) and a hook in the first frame. The studio fills the same values when a platform is picked.
PLATFORM_DEFAULTS = {"format": "9:16", "pacing": "punchy", "captions": True, "cold_open": True}
GITHUB_REPO = re.compile(r"^https://github\.com/[\w.-]+/[\w.-]+/?$")
# The angle of the video. Every agent reads the guidance with the brief, so it steers the research, the story,
# the scenes and the review alike; the brief's own audience, storyline and key points still say what to tell.
KINDS = {
    "architecture": "An architecture video for technical viewers: how the system is built. Name its real parts "
    "(services, stores, queues, libraries) from the sources, show how they connect and how data and requests flow "
    "between them, and why it is designed that way. Prefer diagrams and the repository's own images over marketing "
    "screens. Never invent a component the sources don't name.",
    "user": "A user's-eye video: follow one person using the product to get something done, step by step, in what "
    "they see and do on screen and what they get out of it. Talk about outcomes, not internals: no code, no "
    "architecture. Prefer screenshots of the product in use.",
    "developer": "A getting-started video for developers: what the project is for, how to install or integrate it, "
    "the first thing to build with it and where to go next. Use the commands, APIs and names exactly as the sources "
    "spell them, and show code or terminal shots where they help.",
}


class Options(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Brand(Options):
    colors: list[Color] = Field(default_factory=list, max_length=3, description="Accent, background, text")
    logo: str | None = None


class Screenshots(Options):
    url: str
    routes: list[str] = Field(default_factory=list, max_length=10)
    storage_state: str | None = None
    mask: list[str] = Field(default_factory=list)
    frame: Literal["browser", "phone", "none"] = "none"

    @field_validator("url")
    @classmethod
    def http_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("use an http(s) URL without embedded credentials")
        return value


class Images(Options):
    dir: str
    captions: str | None = None
    describe_images: bool = False


class Generate(Options):
    provider: Literal["openai"] = "openai"
    style: str = ""
    max_images: int = Field(6, ge=0, le=20)


class Visuals(Options):
    source: Literal["auto", "screenshots", "images", "generate", "none"] = "auto"
    url: str | None = None
    screenshots: Screenshots | None = None
    images: Images | str | None = None
    generate: Generate | bool = False

    @model_validator(mode="after")
    def expand_shortcuts(self) -> Visuals:
        if self.url:
            if self.screenshots:
                raise ValueError("use either visuals.url or visuals.screenshots")
            self.screenshots = Screenshots(url=self.url)
            self.url = None
        if isinstance(self.images, str):
            self.images = Images(dir=self.images)
        if isinstance(self.images, Images) and not self.images.dir.strip():
            self.images = None  # a blank folder would otherwise resolve to the working directory
        if self.generate is True:
            self.generate = Generate()
        required = {"screenshots": self.screenshots, "images": self.images, "generate": self.generate}
        if self.source in required and not required[self.source]:
            raise ValueError(f"visuals.source={self.source} requires its source settings")
        return self


class Brief(Options):
    recap: Recap | None = None

    @model_validator(mode="after")
    def recap_settings(self) -> Brief:
        if self.recap and (
            self.frame_review
            or self.narration != self.recap.voiced
            or self.level != "low"
            or self.format != self.recap.format
        ):
            raise ValueError("Recaps use local review, low level and the planned narration and format.")
        return self

    level: Literal["low", "medium", "high"] = Field(
        "low", description="Customization level: low = agents decide most, high = you direct every scene"
    )
    audience: str = Field(min_length=3)
    storyline: str = Field(min_length=3)
    features: list[str] = Field(
        min_length=1, max_length=8, description="Key points as rough notes; the agents research them and write the copy"
    )
    duration: int = Field(60, ge=15, le=180)
    format: Literal["16:9", "9:16", "1:1"] = "16:9"
    voice: Voice = Voice()
    closing: str = Field(
        min_length=3,
        max_length=200,
        description="The idea of the closing call to action; the agents polish the wording",
    )
    website: str | None = Field(
        None, max_length=300, description="Product website: researched for the story and used for screenshots"
    )
    documents: list[str] = Field(
        default_factory=list,
        max_length=5,
        description="PDFs or slide decks (.pptx, .ppt, .odp): read for the story, their pages usable as scene images",
    )
    repo: str | None = Field(
        None,
        max_length=300,
        description="A public GitHub repository URL or a local project folder: its file tree, READMEs, docs and "
        "manifests are researched, and its own images (diagrams, screenshots) become scene images",
    )
    kind: Literal["architecture", "user", "developer"] | None = Field(
        None,
        description="The video's angle: `architecture` (how the system is built), `user` (a user getting something "
        "done) or `developer` (getting started). Unset, a product explainer",
    )
    context: str | None = Field(
        None, max_length=4000, description="Extra info for the agents: facts, pricing, release notes, anything to use"
    )
    credit: Literal["end", "corner"] = "end"
    tone: str = "clear and direct"
    narrator: str | None = Field(
        None,
        max_length=200,
        description="Who tells the story, as a character the whole narration speaks as, e.g. 'a deadpan nature "
        "documentary narrator'. Pair it with a named voice that suits them",
    )
    pacing: Literal["slow", "balanced", "fast", "punchy"] = Field(
        "balanced", description="How quickly the picture changes; `punchy` cuts every 2-3 seconds, for social feeds"
    )
    platform: Literal["reels", "shorts", "tiktok"] | None = Field(
        None,
        description="Made for Instagram Reels, YouTube Shorts or TikTok: a vertical, punchy, captioned cut that "
        "opens on its hook and keeps text clear of the app's buttons",
    )
    directing_style: Direction = "classic"
    website_style: bool = True
    brand: Brand = Brand()
    theme: Literal["default", "dark", "brand"] = "default"
    music_mood: Literal["calm", "upbeat", "dramatic", "inspiring", "tech"] | None = None
    cta_url: str | None = Field(None, max_length=60)
    intro: IntroText | None = Field(
        None, description="Opening screen text; when set it is used exactly. Otherwise the agents write it"
    )
    visuals: Visuals = Visuals()

    scenes: list[Scene] | None = Field(None, min_length=1, max_length=40)
    music_track: str | None = None
    music_volume: float = Field(0.3, ge=0, le=1)
    captions: bool = Field(
        False, description="Show the narration on screen, phrase by phrase, highlighting each word as it is spoken"
    )
    cold_open: bool = Field(
        False, description="Open on the hook and show the intro screen after it, instead of opening with the intro"
    )
    frame_review: bool = Field(
        False,
        description="Send one rendered frame per shot to the review provider for a visual review (vision model)",
    )
    narration: bool = Field(True, description="Mix the voice-over into the video")
    music: bool = Field(True, description="Add background music")
    sound_effects: bool = Field(
        True,
        description="Let the sound designer add a few sound effects where the picture earns them (often none)",
    )

    @field_validator("level", mode="before")
    @classmethod
    def legacy_level(cls, value: Any) -> Any:
        return "low" if value == "small" else value  # briefs written before 0.4 said "small"

    @field_validator("website")
    @classmethod
    def website_url(cls, value: str | None) -> str | None:
        if value:
            Screenshots(url=value)  # same rule: http(s), no embedded credentials
        return value or None

    @field_validator("repo")
    @classmethod
    def repo_source(cls, value: str | None) -> str | None:
        if value and "://" in value and not GITHUB_REPO.match(value.removesuffix(".git")):
            raise ValueError("repo must be a public GitHub URL (https://github.com/owner/name) or a local folder")
        return value or None

    @field_validator("documents")
    @classmethod
    def document_types(cls, value: list[str]) -> list[str]:
        from reelhive.visuals.documents import SUFFIXES

        for name in value:
            if not name.lower().endswith(tuple(SUFFIXES)):
                raise ValueError(f"documents must be PDF, .pptx, .ppt or .odp files: {name}")
        return value

    @model_validator(mode="before")
    @classmethod
    def platform_defaults(cls, data: Any) -> Any:
        """A platform brings its own defaults; anything the brief says itself wins."""
        if isinstance(data, dict) and data.get("platform"):
            data = {**PLATFORM_DEFAULTS, **data}
        return data

    @model_validator(mode="before")
    @classmethod
    def screenshots_from_website(cls, data: Any) -> Any:
        """A product website doubles as the screenshot source unless the brief says otherwise."""
        if isinstance(data, dict) and data.get("website"):
            visuals = dict(data.get("visuals") or {})
            if visuals.get("source", "auto") in ("auto", "screenshots") and not (
                visuals.get("url") or visuals.get("screenshots")
            ):
                visuals["url"] = data["website"]
                data = {**data, "visuals": visuals}
        return data
