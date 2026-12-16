"""Find a usable product view when the selected snapshot has no screenshot."""

from __future__ import annotations

import base64
import hashlib
import re
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic, time
from urllib.parse import urljoin, urlsplit

import httpx
from PIL import Image, ImageStat
from playwright.sync_api import Error, Route, sync_playwright

from reelhive.core.recap_media import MAX_BYTES, REPORTS, cache_image, media_path
from reelhive.visuals.capture import same_origin
from reelhive.visuals.products import public

LIMIT = 16
GITHUB = re.compile(r"https://github\.com/([\w-]+/[\w.-]+)/?")


def web_url(raw: str) -> bool:
    try:
        p = urlsplit(raw)
        return bool(
            p.scheme == "https"
            and p.hostname
            and not p.username
            and not p.password
            and p.port in (None, 443)
            and not p.query
            and not p.fragment
            and "\\" not in raw
            and not any(c.isspace() for c in raw)
            and public(raw)
        )
    except ValueError:
        return False


def repository_view(repo: str, preferred_site: str = "") -> tuple[str, bytes] | None:
    """Only public, anonymous GitHub reads. Never launch code from a linked repository."""
    if repo.split("/")[-1] in (".", ".."):
        return None
    with httpx.Client(base_url=f"https://api.github.com/repos/{repo}/", timeout=6, trust_env=False) as api:
        tree = api.get("git/trees/HEAD?recursive=1").raise_for_status().json()["tree"]
        candidates = []
        for entry in tree:
            if entry.get("mode") not in {"100644", "100755"} or not 0 < entry.get("size", 0) <= MAX_BYTES:
                continue
            name = entry["path"].lower()
            path = Path(name)
            if name in REPORTS and entry["size"] <= 1_000_000:
                priority = 2
            elif path.suffix in {".png", ".jpg", ".jpeg", ".webp"} and (
                {"shots", "screenshots"} & set(path.parts) or name.startswith(("docs/images/", "images/"))
            ):
                priority = 0 if {"shots", "screenshots"} & set(path.parts) else 1
            else:
                continue
            candidates.append((priority, "settings" in name, "dark" in name, name, entry["sha"]))
        if candidates:
            *_, name, sha = min(candidates)
            if re.fullmatch("[a-f0-9]{40}", sha):
                blob = api.get(f"git/blobs/{sha}").raise_for_status().json()
                return name, base64.b64decode(blob["content"])
        home = preferred_site or api.get("").raise_for_status().json().get("homepage")
        if home and not GITHUB.fullmatch(home) and web_url(home):
            return home, b""
    return None


def screenshot(url: str, report: bytes = b"") -> bytes:
    """Load a single public app in a new guest context, or a static report with no network or scripts."""
    if not report and not web_url(url):
        raise ValueError("Expected a public HTTPS page.")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(
                viewport={"width": 1440, "height": 900},
                locale="en-US",
                device_scale_factor=1,
                color_scheme="light",
                reduced_motion="reduce",
                accept_downloads=False,
                service_workers="block",
                offline=bool(report),
                java_script_enabled=not report,
            )
            page = context.new_page()
            page.set_default_timeout(6000)
            context.on("page", lambda other: other.close() if other != page else None)
            context.route_web_socket("**/*", lambda socket: socket.close())

            def guard(route: Route) -> None:
                request = route.request
                if report or request.method != "GET" or request.resource_type in {"media", "eventsource"}:
                    route.abort()
                    return
                try:
                    same_origin(url, request.url)
                    if request.is_navigation_request() and request.frame != page.main_frame:
                        raise ValueError
                    # Playwright routing normally sees only the first hop of a redirect.
                    response = route.fetch(max_redirects=0, timeout=6000)
                    if 300 <= response.status < 400:
                        same_origin(url, response.headers.get("location", ""))
                    route.fulfill(response=response)
                except (Error, ValueError):
                    route.abort()

            context.route("**/*", guard)
            if report:
                page.set_content(report.decode(errors="replace"), wait_until="domcontentloaded")
            else:
                response = page.goto(url, wait_until="domcontentloaded", timeout=12000)
                same_origin(url, page.url)
                if not response or not response.ok:
                    raise ValueError("Capture unavailable")
            page.wait_for_function(
                """() => document.body && (document.body.innerText.trim().length>30 ||
                document.querySelector('canvas, main img, svg[role=img]'))""",
                timeout=4500,
            )
            # Games often paint a complete splash screen before loading their first interactive view.
            page.locator(
                'progress[aria-label^="Loading" i]:visible, progress[aria-label^="Opening" i]:visible, '
                '[role="progressbar"][aria-label^="Loading" i]:visible, body[aria-busy=true]'
            ).first.wait_for(state="hidden", timeout=8500)
            page.evaluate("""() => Promise.race([Promise.all([document.fonts.ready,
                ...Array.from(document.images).filter(i=>i.getBoundingClientRect().top<innerHeight)
                .map(i=>i.decode().catch(()=>{}))]), new Promise(r=>setTimeout(r,2200))])""")
            if page.locator("input[type=password]:visible").count() or re.search(
                r"access denied|just a moment|page not found|verify you are human", page.title(), re.I
            ):
                raise ValueError("The page requires access")
            pixels = page.screenshot(
                animations="disabled",
                mask_color="#202622",
                mask=[
                    page.locator(
                        "input:not([type=button],[type=submit],[type=range],[type=checkbox],[type=radio]):visible,textarea:visible"
                    )
                ],
            )
            with Image.open(BytesIO(pixels)) as image:
                if max(ImageStat.Stat(image.convert("RGB")).stddev) < 6:
                    raise ValueError("Blank capture")
            return pixels
        finally:
            browser.close()


class Fallback:
    def __init__(self, root: Path):
        self.root = root
        self.results: dict[str, str | None] = {}
        self.started: float | None = None
        self.notes: list[str] = []

    def find(
        self, product: str, href: str, base: str = "", *, report: bytes = b"", preferred_site: str = ""
    ) -> str | None:
        if not report and not href:
            self.notes.append(f"{product} · no public page linked")
            return None
        if not report and href.startswith(("#", "?", "//")):
            return None
        try:
            url = hashlib.sha256(report).hexdigest() if report else urljoin(base, href)
            if url in self.results:
                return self.results[url]
            # Keep only an opaque lookup and normalized image, never the source URL or browser state.
            digest = hashlib.sha256((url + "\n" + preferred_site).encode()).hexdigest()
            lookup = media_path(self.root, digest).with_suffix(".preview")
            if not lookup.is_symlink() and lookup.is_file() and time() - lookup.stat().st_mtime < 86400:
                existing = lookup.read_text()
                if re.fullmatch("[a-f0-9]{64}", existing) and media_path(self.root, existing).is_file():
                    self.notes.append(f"{product} · cached preview from the past 24 hours")
                    self.results[url] = existing
                    return existing
            self.started = self.started or monotonic()
            if len(self.results) >= LIMIT or monotonic() - self.started > 90:
                if "Capture limit reached." not in self.notes:
                    self.notes.append("Capture limit reached.")
                return None
            self.results[url] = None
            source = "live page"
            if report:
                source = "sample report"
                data = screenshot("", report)
            elif match := GITHUB.fullmatch(url):
                try:
                    view = repository_view(match[1].removesuffix(".git"), preferred_site)
                except httpx.HTTPError:
                    if not preferred_site:
                        raise
                    view = (preferred_site, b"")
                if not view:
                    raise ValueError
                name, data = view
                if not data:
                    data = screenshot(name)
                elif name.endswith(".html"):
                    source = "sample report"
                    data = screenshot("", data)
                else:
                    source = "linked repository"
            else:
                data = screenshot(url)
            key = cache_image(self.root, data)
            if not key:
                raise ValueError
            with NamedTemporaryFile(dir=lookup.parent, delete=False) as pointer:
                pointer.write(key.encode())
            Path(pointer.name).replace(lookup)
            self.results[url] = key
            self.notes.append(f"{product} · {source}")
            return key
        except httpx.HTTPStatusError as error:
            status = error.response.status_code
            reason = (
                "GitHub request limit reached"
                if status == 429 or error.response.headers.get("x-ratelimit-remaining") == "0"
                else "no public preview available"
            )
            self.notes.append(f"{product} · {reason}")
            return None
        except (Error, ValueError, TypeError, KeyError, OSError, httpx.HTTPError):
            self.notes.append(f"{product} · no usable public preview")
            return None
