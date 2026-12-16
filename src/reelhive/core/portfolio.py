"""Extract a portfolio from a committed site snapshot without building or running it."""

from __future__ import annotations

import os
import subprocess
from collections import defaultdict
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from reelhive.schemas.recap import Moment


def git(path: Path, *args: str, stdin: bytes = b"") -> bytes:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    try:
        return subprocess.run(
            ["git", "--no-pager", "-C", str(path.resolve()), *args],
            env=env,
            input=stdin,
            check=True,
            capture_output=True,
            timeout=30,
        ).stdout
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError(f"Cannot read Git history for {path.name}. Check Git and the current branch.") from error


def site_files(path: Path, ref: str) -> dict[str, str]:
    """Batch read only regular homepage and publication blobs. Never follow symlinks."""
    tree = git(
        path,
        "ls-tree",
        "-rl",
        ref,
        "--",
        "site/index.html",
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
        if not name.lower().endswith((".html", ".md", ".mdx")):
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


class Catalog(HTMLParser):
    """Project names in the homepage's app, game and tool sections."""

    def __init__(self) -> None:
        super().__init__()
        self.groups: dict[str, list[str]] = defaultdict(list)
        self.section = ""
        self.heading: list[str] | None = None
        self.weekly = ""

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == "section":
            self.section = {
                "apps": "apps",
                "products": "apps",
                "games": "games",
                "tools": "tools",
                "open-source": "open-source tools",
            }.get(props.get("id"), "")
        if tag == "h3" and self.section:
            self.heading = []
        if tag == "a" and "weekly" in (props.get("href") or ""):
            self.heading = []

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if tag == "section":
            self.section = ""
        if tag in {"h3", "a"} and self.heading is not None:
            name = " ".join("".join(self.heading).split())
            self.heading = None
            if tag == "a" and name.endswith("Weekly") and len(name) <= 40:
                self.weekly = name
            if tag == "h3" and self.section and 0 < len(name) <= 60 and name not in self.groups[self.section]:
                self.groups[self.section].append(name)


class Portfolio:
    def __init__(self) -> None:
        self.catalog = Catalog()
        self.through = 12
        self.posts: dict[str, set[tuple[date, str]]] = defaultdict(set)

    def collect(self, path: Path, ref: str, end: date) -> None:
        self.through = end.month
        files = site_files(path, ref)
        self.catalog.feed(files.get("site/index.html") or files.get("index.html", ""))
        for name, source in files.items():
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
                    )
                )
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
                        kicker=self.catalog.weekly or "In the newsletter",
                        subline=f"{first:%b %d} to {last:%b %d}" if count > 1 else f"{first:%b %d}",
                    )
                )
                continue
            example = next((title for _, title in reversed(posts) if len(title) <= 80), None)
            result.append(
                Moment(
                    headline=heading,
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
