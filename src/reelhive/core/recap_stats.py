"""Calendar-year shipping activity. Keep tags, published releases and CI runs distinct."""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx

from reelhive.core.recap_git import git
from reelhive.schemas.recap import Moment

REMOTE = re.compile(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([\w-]+/[\w.-]+)/?")
PIPELINES = (
    ".github/workflows",
    ".gitlab-ci.yml",
    "Jenkinsfile",
    ".circleci/config.yml",
    "azure-pipelines.yml",
    "bitbucket-pipelines.yml",
    ".travis.yml",
)


def origin(path: Path) -> str | None:
    # Ignore non-GitHub remotes, credentials and arbitrary hostnames.
    try:
        raw = git(path, "config", "--local", "--no-includes", "--get", "remote.origin.url")
    except ValueError:
        return None
    url = raw.decode(errors="replace").strip()
    if match := REMOTE.fullmatch(url):
        repo = match[1].removesuffix(".git")
        if repo.split("/")[1] not in ("", ".", ".."):
            return repo
    return None


def github_get(repo: str, endpoint: str, params: dict[str, Any], signed_in: bool) -> Any:
    if not re.fullmatch(r"[\w-]+/[\w.-]+", repo) or repo.split("/")[1] in (".", ".."):
        raise ValueError("Invalid GitHub project")
    route = f"repos/{repo}/{endpoint}"
    if signed_in:
        # Fixed GET endpoints. gh keeps its credentials outside ReelHive.
        return json.loads(
            subprocess.run(
                ["gh", "api", "--hostname", "github.com", "--method", "GET", route + "?" + urlencode(params)],
                timeout=12,
                capture_output=True,
                check=True,
                stdin=subprocess.DEVNULL,
            ).stdout
        )
    with httpx.Client(timeout=8) as client:
        return client.get("https://api.github.com/" + route, params=params).raise_for_status().json()


def records(repo: str, endpoint: str, signed_in: bool) -> Iterator[dict]:
    for page in range(1, 11):
        items = github_get(repo, endpoint, {"per_page": 100, "page": page}, signed_in)
        if not isinstance(items, list):
            raise ValueError("Unexpected GitHub response")
        yield from items
        if len(items) < 100:
            return
    raise ValueError("Too many results for a reliable total")


def in_period(stamp: str, end: date) -> bool:
    day = datetime.fromisoformat(stamp).astimezone(UTC).date()
    return day.year == end.year and day <= end


class Activity:
    def __init__(self, end: date):
        self.end = end
        self.tags: set[tuple[str, str]] = set()
        self.pipeline_edits: set[str] = set()
        self.hosts: set[str] = set()
        self.releases = 0
        self.runs = 0
        self.success = 0
        self.notes: list[str] = []

    def local(self, path: Path) -> None:
        # Lightweight tags have no creation timestamp, so Git uses the target commit date.
        initial = len(self.tags)
        tags = git(
            path, "for-each-ref", "--format=%(refname:strip=2)%09%(objectname)%09%(creatordate:unix)", "refs/tags"
        )
        for line in tags.decode(errors="replace").splitlines():
            name, sha, stamp = line.split("\t")
            if stamp:
                day = datetime.fromtimestamp(int(stamp), UTC).date()
                if day.year == self.end.year and day <= self.end:
                    self.tags.add((name, sha))
        if len(self.tags) > initial:
            self.notes.append(f"{path.name} · {len(self.tags) - initial} distinct Git tags in the selected year")
        changes = git(
            path,
            "log",
            "--no-show-signature",
            "--no-notes",
            "--format=%H%x09%ct",
            f"--since-as-filter={self.end.year}-01-01T00:00:00Z",
            "HEAD",
            "--",
            *PIPELINES,
        )
        for row in changes.decode().splitlines():
            sha, stamp = row.split("\t")
            day = datetime.fromtimestamp(int(stamp), UTC).date()
            if day.year == self.end.year and day <= self.end:
                self.pipeline_edits.add(sha)

    def hosted(self, repo: str, commits: set[str] | None = None, *, signed_in: bool = False) -> None:
        if repo.lower() in self.hosts:
            return
        self.hosts.add(repo.lower())
        label = repo.rsplit("/", 1)[1]
        errors = (httpx.HTTPError, ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError)
        if commits is not None:
            try:
                tags = {
                    (t["name"], t["commit"]["sha"])
                    for t in records(repo, "tags", signed_in)
                    if t["commit"]["sha"] in commits
                }
                self.tags.update(tags)
                self.notes.append(f"{label} · {len(tags)} tags on commits in the selected year")
            except errors:
                self.notes.append(f"{label} · tag data unavailable")
        try:
            published = {
                r["id"]
                for r in records(repo, "releases", signed_in)
                if not r["draft"]
                and not r["prerelease"]
                and r.get("published_at")
                and in_period(r["published_at"], self.end)
            }
            self.releases += len(published)
            self.notes.append(f"{label} · {len(published)} published releases")
        except errors:
            self.notes.append(f"{label} · release data unavailable")
        try:
            params = {"created": f"{self.end.year}-01-01..{self.end}", "per_page": 1}

            def count(**filters: str) -> int:
                return int(github_get(repo, "actions/runs", {**params, **filters}, signed_in)["total_count"])

            runs = count()
            success = count(status="success") if runs else 0
            if not 0 <= success <= runs:
                raise ValueError("Workflow counts changed")
            self.runs += runs
            self.success += success
            self.notes.append(f"{label} · {success} of {runs} GitHub Actions runs succeeded")
        except errors:
            self.notes.append(f"{label} · workflow data unavailable")

    def moments(self) -> list[Moment]:
        result = []
        if self.tags:
            result.append(
                Moment(
                    kicker="Git tags",
                    headline=f"{len(self.tags):,}",
                    subline="Git tags for the year" if len(self.tags) > 1 else "Git tag for the year",
                )
            )
        if self.releases:
            result.append(
                Moment(
                    kicker="Shipped",
                    headline=f"{self.releases:,}",
                    subline="published GitHub releases" if self.releases > 1 else "published GitHub release",
                )
            )
        if self.runs:
            result.append(
                Moment(
                    kicker="GitHub Actions",
                    headline=f"{self.runs:,}",
                    subline=f"workflow {'runs' if self.runs != 1 else 'run'} · {self.success:,} successful",
                )
            )
        elif self.pipeline_edits:
            result.append(
                Moment(
                    kicker="Continuous integration",
                    headline=f"{len(self.pipeline_edits):,}",
                    subline="commits updating CI configuration"
                    if len(self.pipeline_edits) > 1
                    else "commit updating CI configuration",
                )
            )
        return result
