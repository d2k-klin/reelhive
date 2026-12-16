"""Small, content-addressed recap stills. Source paths and original metadata stay out of plans."""

from __future__ import annotations

import base64
import hashlib
import re
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image, ImageOps

from reelhive.core.recap_git import git

MAX_BYTES = 8_000_000
REPORTS = ("examples/sample-report.html", "examples/demo.html", "demo/index.html", "sample-report.html")
EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}


def media_path(root: Path, key: str) -> Path:
    folder = root / ".recap-media"
    path = folder / f"{key}.webp"
    if not re.fullmatch("[a-f0-9]{64}", key) or folder.is_symlink() or path.is_symlink():
        raise ValueError("Invalid recap image.")
    return path


def svg_icon(data: bytes) -> bytes:
    # Render as an image, never a document. Chromium disables scripts and external references in image mode.
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(offline=True, service_workers="block")
            page.route("**/*", lambda route: route.abort())
            url = "data:image/svg+xml;base64," + base64.b64encode(data).decode()
            result = page.evaluate(
                """async src => {
                const image = new Image();
                image.src = src;
                await image.decode();
                const c = document.createElement('canvas');
                c.width = c.height = 384;
                c.getContext('2d').drawImage(image, 0, 0, 384, 384);
                return c.toDataURL();
            }""",
                url,
            )
            return base64.b64decode(result.split(",")[1])
        finally:
            browser.close()


def cache_image(root: Path, data: bytes, *, svg: bool = False) -> str | None:
    if len(data) > MAX_BYTES:
        return None
    if svg:
        from playwright.sync_api import Error

        if len(data) > 128_000:
            return None
        try:
            data = svg_icon(data)
        except Error:
            return None
    try:
        with Image.open(BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as source:
            if source.width * source.height > 20_000_000 or min(source.size) < 32:
                return None
            source.thumbnail((1200, 900))
            image = ImageOps.exif_transpose(source).convert("RGBA")
            image.info.clear()
            out = BytesIO()
            image.save(out, "WEBP", quality=86)
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    content = out.getvalue()
    key = hashlib.sha256(content).hexdigest()
    dest = media_path(root, key)
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
            tmp.write(content)
        Path(tmp.name).replace(dest)
    return key


def slug(value: str) -> str:
    return re.sub("[^a-z0-9]", "", value.lower())


class Pictures:
    """Resolve site-relative references and named screenshots inside one selected snapshot."""

    def __init__(self, root: Path, path: Path, ref: str, extra: Path | None):
        self.root = root
        self.path = path
        self.blobs: dict[str, str] = {}
        self.reports: dict[str, str] = {}
        self.extra: dict[str, Path] = {}
        self.loaded: dict[str, str | None] = {}
        tree = git(path, "ls-tree", "-rl", ref)
        for row in tree.decode(errors="replace").splitlines():
            meta, _, name = row.partition("\t")
            mode, _, sha, size = meta.split()
            if mode.startswith("100") and name in REPORTS and int(size) <= 1_000_000:
                self.reports[name] = sha
            if mode.startswith("100") and Path(name).suffix.lower() in EXTENSIONS and int(size) <= MAX_BYTES:
                self.blobs[name] = sha
        if extra:
            for file in sorted(extra.iterdir()):
                if (
                    file.suffix.lower() in EXTENSIONS - {".svg"}
                    and not file.is_symlink()
                    and file.is_file()
                    and file.stat().st_size <= MAX_BYTES
                ):
                    self.extra[file.name] = file

    def load(self, name: str) -> str | None:
        if name not in self.loaded:
            if len(self.loaded) >= 48:
                return None
            if name in self.extra:
                data = self.extra[name].read_bytes()
            else:
                data = git(self.path, "cat-file", "blob", self.blobs[name])
            self.loaded[name] = cache_image(self.root, data, svg=name.lower().endswith(".svg"))
        return self.loaded[name]

    def linked(self, src: str) -> str | None:
        name = src.partition("?")[0].lstrip("/")
        for prefix in ("site/", "public/", "static/", ""):
            if prefix + name in self.blobs:
                return self.load(prefix + name)
        return None

    def sample_report(self) -> bytes:
        for name in REPORTS:
            if name in self.reports:
                return git(self.path, "cat-file", "blob", self.reports[name])
        return b""

    def project_icon(self) -> str | None:
        for name in self.blobs:
            if Path(name).stem.lower() in {"app-icon", "icon", "apple-touch-icon", "logo", "favicon"}:
                if icon := self.load(name):
                    return icon
        return None

    def project_images(self) -> list[str]:
        named = self.shot(self.path.name)
        images = [named] if named else []
        for name in self.blobs:
            path = Path(name)
            if path.suffix.lower() != ".svg" and {"screenshots", "shots"} & set(path.parts):
                if (key := self.load(name)) and key not in images:
                    images.append(key)
                if len(images) == 4:
                    break
        return images

    def shot(self, title: str, src: str = "") -> str | None:
        aliases = {slug(title), *(slug(part) for part in src.split("/") if "-" in part and "." not in part)}
        aliases.discard("")
        for name in [*self.extra, *self.blobs]:
            p = Path(name)
            if p.suffix.lower() == ".svg":
                continue
            stem = slug(p.stem)
            in_shots = name in self.extra or bool({"shots", "screenshots", "playwright"} & set(p.parts))
            for alias in aliases:
                if (in_shots and (stem.startswith(alias) or stem.endswith(alias))) or stem in {
                    alias + suffix for suffix in ("desktop", "screenshot", "gameplay", "preview")
                }:
                    if key := self.load(name):
                        return key
        return None
