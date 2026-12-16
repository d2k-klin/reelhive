"""Extract a portfolio from a committed site snapshot without building or running it."""

from __future__ import annotations

import json
import tomllib
from collections import defaultdict
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from reelhive.core.recap_capture import Fallback
from reelhive.core.recap_git import git
from reelhive.core.recap_media import Pictures
from reelhive.schemas.recap import Moment


def site_files(path: Path, ref: str) -> dict[str, str]:
    """Batch read only regular homepage and publication blobs. Never follow symlinks."""
    tree = git(
        path,
        "ls-tree",
        "-rl",
        ref,
        "--",
        "site/index.html",
        "package.json",
        "pyproject.toml",
        "index.html",
        "content/blog",
        "content/journal",
        "content/weekly",
        "content/posts",
        "_posts",
        "blog",
    )
    blobs: dict[str, str] = {}
    total = 0
    for row in tree.decode(errors="replace").splitlines():
        meta, _, name = row.partition("\t")
        mode, _, sha, size = meta.split()
        if not mode.startswith("100") or Path(name).name.startswith(("_", ".")):
            continue
        if name not in ("package.json", "pyproject.toml") and not name.lower().endswith((".html", ".md", ".mdx")):
            continue
        total += int(size)
        if total > 16_000_000 or len(blobs) >= 2000:
            raise ValueError("Site content is too large to count reliably. Turn off portfolio analysis.")
        blobs[name] = sha
    if not blobs:
        return {}
    data = git(path, "cat-file", "--batch", stdin="".join(f"{sha}\n" for sha in blobs.values()).encode())
    files = {}
    offset = 0
    for name in blobs:
        start = data.index(b"\n", offset) + 1
        length = int(data[offset:start].split()[-1])
        files[name] = data[start : start + length].decode(errors="replace")
        offset = start + length + 1
    return files


def homepage(files: dict[str, str]) -> str:
    """Read declared product homepages without importing a project or running a build."""
    for name in ("package.json", "pyproject.toml"):
        if name not in files:
            continue
        try:
            if name == "package.json":
                value = json.loads(files[name])["homepage"]
            else:
                value = tomllib.loads(files[name])["project"]["urls"]["Homepage"]
            if isinstance(value, str) and value.startswith("https://"):
                return value
        except (ValueError, TypeError, KeyError):
            continue
    return ""


class Catalog(HTMLParser):
    """Project names in the homepage's app, game and tool sections."""

    def __init__(self) -> None:
        super().__init__()
        self.groups: dict[str, list[str]] = defaultdict(list)
        self.section = ""
        self.heading: list[str] | None = None
        self.weekly = ""
        self.canonical = ""
        self.links: dict[str, str] = {}
        self.pending_link = ""
        self.heading_tag = ""
        self.details = 0
        self.icons: dict[str, str] = {}
        self.descriptions: dict[str, str] = {}
        self.src = ""
        self.product = ""
        self.paragraph: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        href = props.get("href") or ""
        if tag == "link" and props.get("rel") == "canonical" and href.startswith("https://"):
            self.canonical = href
        if tag == "details":
            self.details += 1
        if tag == "a" and self.section and not self.product and not self.details:
            self.pending_link = href
        if tag == "a" and self.section and self.product and href and not self.details:
            primary = {"app-link", "tool-meta", "play", "demo"} & set((props.get("class") or "").split())
            if primary or (self.product not in self.links and href.startswith(("https://", "/", "./"))):
                self.links[self.product] = href
        if tag == "section":
            self.section = {
                "apps": "apps",
                "products": "apps",
                "games": "games",
                "tools": "tools",
                "open-source": "open-source tools",
            }.get(props.get("id"), "")
        if tag in {"article", "section"}:
            self.product = self.src = self.pending_link = ""
        if self.section and tag == "img":
            self.src = props.get("src") or ""
        if tag == "p" and self.product and self.product not in self.descriptions:
            self.paragraph = []
        if tag == "h3" and self.section:
            self.heading = []
            self.heading_tag = "h3"
        if tag == "a" and not self.section and "weekly" in (props.get("href") or ""):
            self.heading = []
            self.heading_tag = "a"

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)
        if self.paragraph is not None:
            self.paragraph.append(data)

    def handle_endtag(self, tag):
        if tag == "details":
            self.details = max(0, self.details - 1)
        if tag == "p" and self.paragraph is not None:
            line = " ".join(" ".join(self.paragraph).split())
            if len(line) > 80:
                # A short complete phrase reads better on a card than an arbitrary trailing fragment.
                clauses = [
                    line.partition(word)[0].rstrip(".") + "." for word in (" with ", " using ", " and ", " for ")
                ]
                line = max((part for part in clauses if 18 <= len(part) <= 80), key=len, default="")
            if line:
                self.descriptions[self.product] = line
            self.paragraph = None
        if tag in {"article", "section"}:
            self.product = self.src = self.pending_link = ""
        if tag == "section":
            self.section = ""
        if tag == self.heading_tag and self.heading is not None:
            name = " ".join("".join(self.heading).split())
            self.heading = None
            if tag == "a" and name.endswith("Weekly") and len(name) <= 40:
                self.weekly = name
            if tag == "h3" and self.section and 0 < len(name) <= 60 and name not in self.groups[self.section]:
                self.groups[self.section].append(name)
                self.product = name
                if self.pending_link:
                    self.links[name] = self.pending_link
                    self.pending_link = ""
                self.icons[name] = self.src
                self.src = ""


class Portfolio:
    def __init__(self, root: Path, extra: Path | None, fallback: Fallback | None = None, site_url: str = "") -> None:
        self.fallback = fallback
        self.site_url = site_url
        self.product_urls: dict[str, str] = {}
        self.root, self.extra = root, extra
        self.catalog = Catalog()
        self.icons: dict[str, str] = {}
        self.shots: dict[str, str] = {}
        self.covers: dict[tuple[str, date, str], str] = {}
        self.spotlights: list[Moment] = []
        self.through = 12
        self.posts: dict[str, set[tuple[date, str]]] = defaultdict(set)

    def collect(self, path: Path, ref: str, end: date) -> None:
        self.through = end.month
        files = site_files(path, ref)
        catalog = Catalog()
        catalog.feed(files.get("site/index.html") or files.get("index.html", ""))
        self.catalog.weekly = catalog.weekly or self.catalog.weekly
        pictures = Pictures(self.root, path, ref, self.extra)
        base = self.site_url or catalog.canonical or homepage(files)
        for group, names in catalog.groups.items():
            for product in names:
                if product in self.catalog.groups[group]:
                    continue
                self.catalog.groups[group].append(product)
                src = catalog.icons[product]
                if src and (icon := pictures.linked(src)):
                    self.icons[product] = icon
                shot = pictures.shot(product, src)
                if not shot and self.fallback:
                    link = self.product_urls.get(product.casefold()) or catalog.links.get(product, "")
                    shot = self.fallback.find(product, link, base)
                if shot:
                    self.shots[product] = shot
                    if group in {"apps", "games"} and len(product) <= 40:
                        self.spotlights.append(
                            Moment(
                                headline=product,
                                kicker=group.title(),
                                subline=catalog.descriptions.get(product) or f"One of our {group} this year.",
                                icon=self.icons.get(product),
                                images=[shot],
                            )
                        )
        if not catalog.groups:
            previews = pictures.project_images()
            if not previews and self.fallback:
                base = self.product_urls.get(path.name.casefold()) or base
                report = pictures.sample_report() if not base else b""
                if captured := self.fallback.find(path.name, base, report=report):
                    previews = [captured]
            project_icon = pictures.project_icon()
            if previews or project_icon:
                self.spotlights.append(
                    Moment(
                        headline=path.name[:40],
                        kicker="Project",
                        subline="A look at what we built this year.",
                        icon=project_icon,
                        images=previews,
                    )
                )
        covers = []
        for name, source in files.items():
            if name in {"package.json", "pyproject.toml"}:
                continue
            lines = source.splitlines()
            if not lines or lines[0] != "---" or "---" not in lines[1:]:
                continue
            fields = {}
            for line in lines[1:]:
                if line == "---":
                    break
                key, _, value = line.partition(":")
                fields[key] = value.strip().strip("\"'")
            if fields.get("draft") == "true" or fields.get("published") == "false":
                continue
            try:
                day = date.fromisoformat((fields.get("date") or fields.get("published", ""))[:10])
            except ValueError:
                continue
            if day.year != end.year or day > end:
                continue
            title = fields.get("title") or fields.get("headline")
            kind = fields.get("publication") or (
                "weekly" if "weekly/" in name else "journal" if "journal/" in name else "blog"
            )
            if title and kind in ("blog", "journal", "weekly"):
                self.posts[kind].add((day, title))
                cover = fields.get("cover") or fields.get("coverImage") or fields.get("image")
                if cover:
                    covers.append((day, kind, title, cover))
                elif kind == "weekly" and kind not in self.shots and (shot := pictures.shot(kind)):
                    self.shots[kind] = shot
        for day, kind, title, cover in sorted(covers, reverse=True):
            if sum(k == kind for k, _, _ in self.covers) < 9 and (image := pictures.linked(cover)):
                self.covers[kind, day, title] = image

    def moments(self) -> list[Moment]:
        result = []
        for kind, names in self.catalog.groups.items():
            label = kind if len(names) > 1 else kind.removesuffix("s")
            pages: list[str] = []
            for name in names:
                if not pages or len(pages[-1]) + len(name) + 3 > 74:
                    pages.append(name)
                else:
                    pages[-1] += " · " + name
            for i, page in enumerate(pages[:3]):
                result.append(
                    Moment(
                        headline=f"{len(names)} {label}" if i == 0 else f"More {kind}",
                        subline=page,
                        kicker="On our site",
                        images=[
                            key
                            for name in page.split(" · ")
                            if (
                                key := (
                                    (self.shots.get(name) or self.icons.get(name))
                                    if "tools" in kind
                                    else (self.icons.get(name) or self.shots.get(name))
                                )
                            )
                        ][:9],
                    )
                )
            result.extend(m for m in self.spotlights if m.kicker == kind.title())
        result.extend(m for m in self.spotlights if m.kicker == "Project")
        for kind, label in (("blog", "blog articles"), ("journal", "journal posts"), ("weekly", "weekly issues")):
            posts = sorted(self.posts[kind])
            if not posts:
                continue
            count = len(posts)
            heading = f"{count} {label if count > 1 else label.removesuffix('s')}"
            if kind == "weekly":
                first, last = posts[0][0], posts[-1][0]
                result.append(
                    Moment(
                        headline=heading,
                        images=[self.shots[kind]]
                        if kind in self.shots
                        else [key for day, title in reversed(posts) if (key := self.covers.get((kind, day, title)))][
                            :9
                        ],
                        kicker=self.catalog.weekly or "In the newsletter",
                        subline=f"{first:%b %d} to {last:%b %d}" if count > 1 else f"{first:%b %d}",
                    )
                )
                continue
            example = next((title for _, title in reversed(posts) if len(title) <= 80), None)
            result.append(
                Moment(
                    headline=heading,
                    images=[key for day, title in reversed(posts) if (key := self.covers.get((kind, day, title)))][:9],
                    subline=example or "Thank you for reading along.",
                    kicker="From the archive" if example else "Published this year",
                )
            )
        published = sorted(day for posts in self.posts.values() for day, _ in posts)
        if published and published[0].month < published[-1].month and sum(map(bool, self.posts.values())) > 1:
            # Show cumulative output, leaving future months blank for an in-progress year.
            totals = [
                sum(day.month <= month for day in published) if month <= self.through else 0 for month in range(1, 13)
            ]
            result.append(
                Moment(
                    headline=str(len(published)),
                    kicker="Our growing archive",
                    subline=f"pieces published since {published[0]:%B}. Thank you for reading!",
                    monthly=totals,
                )
            )
        return result
