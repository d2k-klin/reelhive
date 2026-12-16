"""Turn Git history and optional personal wins into a reviewable year in review."""

from __future__ import annotations

import asyncio
import calendar
import re
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path

import httpx

from reelhive.config import Config, load_config
from reelhive.core.portfolio import Portfolio
from reelhive.core.recap_capture import Fallback
from reelhive.core.recap_git import git
from reelhive.core.recap_stats import Activity, origin
from reelhive.schemas.recap import Moment, Recap, RecapRequest

Commit = tuple[str, date, str]
GITHUB = re.compile(r"https://github\.com/([\w-]+)/([\w.-]+)/?")
ACTION = re.compile(r"^(feat(?:\([^)]+\))?!?:\s*|add |launch |release |ship |publish |introduce )", re.I)


def local_history(path: Path, year: int) -> Iterator[Commit]:
    if not (path / ".git").exists():
        raise ValueError(f"{path.name} must be the root of a Git checkout.")
    if git(path, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise ValueError(f"{path.name} is shallow. Use a full checkout for accurate totals.")
    log = git(
        path,
        "log",
        "--no-show-signature",
        "--no-notes",
        "--format=%H%x09%ct%x09%s",
        f"--since-as-filter={year - 1}-01-01T00:00:00Z",
        "HEAD",
        "--",
    )
    for line in log.decode(errors="replace").split("\n"):
        if line:
            sha, stamp, subject = line.split("\t", 2)
            yield sha, datetime.fromtimestamp(int(stamp), UTC).date(), subject


def github_history(owner: str, name: str, year: int, end: date) -> Iterator[Commit]:
    if name in {".", "..", ""}:
        raise ValueError("Use a public GitHub repository URL.")
    url = f"https://api.github.com/repos/{owner}/{name}/commits"
    params: dict[str, str | int] = {
        "since": f"{year - 1}-01-01T00:00:00Z",
        "until": f"{end}T23:59:59Z",
        "per_page": 100,
    }
    try:
        with httpx.Client(timeout=10) as client:
            for page in range(1, 21):
                response = client.get(url, params={**params, "page": page})
                response.raise_for_status()
                for row in response.json():
                    commit = row["commit"]
                    day = datetime.fromisoformat(commit["committer"]["date"]).astimezone(UTC).date()
                    yield row["sha"], day, commit["message"].partition("\n")[0]
                if "next" not in response.links:
                    return
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
        raise ValueError(f"GitHub could not supply {owner}/{name}. Check access or use a local checkout.") from error
    raise ValueError(f"Over 2,000 commits for {owner}/{name}. Use a local checkout for complete totals.")


def milestones(commits: list[Commit]) -> Iterator[Moment]:
    # Pick a representative achievement from each part of the year.
    picks: dict[int, tuple[int, Moment]] = {}
    seen: set[str] = set()
    for _, day, subject in sorted(commits, key=lambda row: row[1]):
        match = ACTION.match(subject)
        if not match:
            continue
        label = " ".join(subject.split())
        if match[1].lower().startswith("feat"):
            label = " ".join(subject[match.end() :].split())
        if (
            not label
            or len(label) > 80
            or label.lower() in seen
            or re.search(r"@|https?://|secret|password|token", label, re.I)
        ):
            continue
        seen.add(label.lower())
        # Use past tense for common imperative commit subjects.
        label = re.sub(
            r"^(add|launch|release|ship|publish|introduce) ",
            lambda m: (
                {
                    "add": "Added",
                    "launch": "Launched",
                    "release": "Released",
                    "ship": "Shipped",
                    "publish": "Published",
                    "introduce": "Introduced",
                }[m[1].lower()]
                + " "
            ),
            label,
            flags=re.I,
        )
        if len(label) > 80:
            continue
        period = (day.month - 1) // 4
        rank = int(match[1].lower().startswith("feat")) + int(len(label) < 60)
        if period not in picks or picks[period][0] <= rank:
            picks[period] = rank, Moment(headline=f"{calendar.month_abbr[day.month]} {day.day}", subline=label)
    for _, moment in picks.values():
        yield moment


def configured_director(config: Config) -> str | None:
    """Resolve the script model without contacting a provider or opting in a fresh install."""
    if "models" not in config.model_fields_set:
        return None  # Config() supplies example Claude model names.
    provider = config.provider_for("script", "strong")
    tiers = config.models.get(provider)
    if not tiers or not tiers.strong.strip():
        return None
    return f"{provider} · {tiers.strong}"


def analyze(request: RecapRequest, root: Path = Path("runs"), *, config: Config | None = None) -> Recap:
    plan = collect(request, root)
    enabled = request.creative_director
    if enabled is None:
        enabled = config is not None and configured_director(config) is not None
    if not enabled:
        return plan

    from reelhive.agents.recap_director import direct

    return asyncio.run(direct(plan, config or load_config(), request.direction))


def collect(request: RecapRequest, root: Path) -> Recap:
    year = request.year
    end = min(date(year, 12, 31), datetime.now(UTC).date())
    extra = Path(request.media_dir).expanduser() if request.media_dir else None
    if extra and (not extra.is_dir() or extra.is_symlink()):
        raise ValueError("Choose a local screenshot folder.")
    fallback = Fallback(root) if request.capture and request.portfolio else None
    site = request.site_url or ""
    portfolio = Portfolio(root, extra, fallback, site if len(request.repos) == 1 else "")
    for entry in request.product_urls:
        product, _, url = entry.partition("=")
        portfolio.product_urls[product.strip().casefold()] = url
    activity = Activity(end)
    names: list[str] = []
    commits: dict[str, Commit] = {}
    for source in dict.fromkeys(request.repos):
        path = None
        match = GITHUB.fullmatch(source)
        if match:
            name = match[2].removesuffix(".git")
            history = github_history(match[1], name, year, end)
        elif "://" in source:
            raise ValueError("Use https://github.com/owner/repo or a local Git checkout.")
        else:
            path = Path(source).expanduser().resolve()
            name = path.name
            history = local_history(path, year)
        names.append(name)
        year_shas = set()
        for commit in history:
            commits[commit[0]] = commit
            if commit[1].year == year and commit[1] <= end:
                year_shas.add(commit[0])
        if path is not None and request.activity:
            activity.local(path)
            if request.github_stats:
                if repo := origin(path):
                    activity.hosted(repo, signed_in=True)
                else:
                    activity.notes.append(f"{name} · no GitHub origin")
        elif match:
            if request.activity:
                activity.hosted(f"{match[1]}/{name}", year_shas)
            direct = portfolio.product_urls.get(name.casefold()) or portfolio.site_url
            if fallback and (picture := fallback.find(name, source, preferred_site=direct)):
                portfolio.spotlights.append(
                    Moment(
                        headline=name[:40],
                        kicker="Project",
                        subline="A look at what we built this year.",
                        images=[picture],
                    )
                )
        if request.portfolio and path is not None:
            ref = git(path, "rev-list", "--first-parent", "-1", f"--before={end}T23:59:59Z", "HEAD").decode().strip()
            if ref:
                portfolio.collect(path, ref, end)
    current = [c for c in commits.values() if c[1].year == year and c[1] <= end]
    previous = sum(
        day.year == year - 1 and (day.month, day.day) <= (end.month, end.day) for _, day, _ in commits.values()
    )
    # Reserve room for the Git summary and every personal highlight.
    shipping = activity.moments()
    moments = portfolio.moments()[: 26 - len(request.highlights) - len(shipping) - (3 if current else 0)]
    has_portfolio = bool(moments)
    if current:
        total = len(current)
        days = len({c[1] for c in current})
        monthly = [0] * 12
        for _, day, _ in current:
            monthly[day.month - 1] += 1
        peak = max(monthly)
        month = calendar.month_name[monthly.index(peak) + 1]
        unit = "commit" if total == 1 else "commits"
        moments.append(
            Moment(
                headline=f"{total:,}",
                kicker="Behind the scenes",
                subline=f"{unit} across {days} active {'day' if days == 1 else 'days'}",
            )
        )
        if total > previous > 0:
            pct = (total - previous) * 100 / previous
            gain = f"+{pct:.0f}%" if pct >= 1 else f"+{total - previous:,}"
            moments.append(
                Moment(headline=gain, subline=f"More commits than the same period in {year - 1} ({previous:,})")
            )
        elif total >= 10 and request.milestones:
            mark = max(n for power in range(len(str(total))) for n in (10**power, 5 * 10**power) if n <= total)
            reached = sorted(c[1] for c in current)[mark - 1]
            moments.append(
                Moment(
                    headline=f"{mark:,}",
                    kicker="Milestone",
                    subline=f"commits by {calendar.month_abbr[reached.month]} {reached.day}",
                )
            )
        if days > 1:
            moments.append(
                Moment(
                    headline=month,
                    kicker="Month by month",
                    subline=f"{peak:,} {'commit' if peak == 1 else 'commits'} in our busiest month",
                    monthly=monthly,
                )
            )
        if request.milestones and not has_portfolio:
            moments.extend(milestones(current))
    elif not request.highlights and not moments and not shipping:
        raise ValueError(f"No commits found in {year}. Try another year or add personal highlights.")
    moments.extend(shipping)
    moments.extend(
        Moment(headline="A proud moment" if i == 0 else "Another win", subline=item)
        for i, item in enumerate(request.highlights)
    )
    project = request.project or (names[0][:40] if len(names) == 1 else "Our year together")
    # Give each line breathing room, including at the opening and toast.
    last_note = -1
    for i, moment in enumerate(moments):
        if i - last_note < 3 or i == len(moments) - 1:
            continue
        if moment.kicker == "Behind the scenes":
            moment.note = "The small improvements add up. Keep showing up, one day at a time."
        elif moment.kicker in {"From the archive", "Our growing archive"}:
            moment.note = "A lesson we share today can be someone else’s starting point tomorrow."
        elif moment.kicker == "Apps" and last_note < 0:
            moment.note = "Think of the people you built these for. What could make their day a little easier?"
        elif moment.kicker == "Games" and last_note < 0:
            moment.note = "We made time to play, too. That’s where some of our best ideas start."
        elif moment.kicker == "On our site" and "tools" in moment.headline and not moment.headline.startswith("More"):
            moment.note = "We built tools for our own work, then shared them so others could build too."
        elif moment.headline == "A proud moment":
            moment.note = "Take a second to remember how far you’ve come."
        if moment.note:
            last_note = i
    return Recap(
        year=year,
        project=project,
        moments=moments,
        analysis_notes=activity.notes + (fallback.notes if fallback else []),
        template="showcase",
        music="feel-good.mp3",
        format="16:9",
        opening_note="Remember when all this was just an idea? Look what we built together.",
        closing_note=f"Here’s to {year + 1}. Let’s make it our best year yet.",
    )
