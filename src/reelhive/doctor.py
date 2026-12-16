"""`reelhive doctor`: is everything a run needs installed and configured?"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from importlib.util import find_spec
from pathlib import Path

from reelhive.config import REPO_ROOT, Config


@dataclass
class Result:
    name: str
    ok: bool
    detail: str
    required: bool = True


# Match the workspace engines range required by jsdom 31.
NODE_REQUIREMENT = "Node.js 22.x from 22.22.2, 24.x from 24.15.0, or 26+"


def _node_version() -> tuple[bool, str]:
    node = shutil.which("node")
    if not node:
        return False, f"Install {NODE_REQUIREMENT}"
    version = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    try:
        major, minor, patch = map(int, version.removeprefix("v").split("."))
    except ValueError:
        return False, f"Could not read Node.js version. Install {NODE_REQUIREMENT}"
    ok = (major == 22 and (minor, patch) >= (22, 2)) or (major == 24 and (minor, patch) >= (15, 0)) or major >= 26
    return ok, version if ok else f"{version} requires an update. Install {NODE_REQUIREMENT}"


def _ffmpeg() -> tuple[bool, str]:
    if shutil.which("ffmpeg"):
        return True, shutil.which("ffmpeg") or ""
    if find_spec("imageio_ffmpeg"):
        return True, "bundled (imageio-ffmpeg)"
    return False, "not found; install ffmpeg"


def _espeak() -> tuple[bool, str]:
    if shutil.which("espeak-ng"):
        return True, "system espeak-ng"
    if find_spec("espeakng_loader"):
        return True, "bundled (espeakng-loader)"
    return False, "not found; install espeak-ng"


def _chrome() -> tuple[bool, str]:
    cache = Path(os.environ.get("PUPPETEER_CACHE_DIR", Path.home() / ".cache" / "puppeteer"))
    found = list((cache / "chrome-headless-shell").glob("*"))
    if found:
        return True, found[-1].name
    return False, "run: npx puppeteer browsers install chrome-headless-shell"


def _renderer_binaries() -> tuple[bool, str]:
    from reelhive.render.bridge import bundled_media_binaries

    binaries = bundled_media_binaries()
    if not binaries:
        return False, "missing; run make setup (npm ci)"
    blocked = [b.name for b in binaries if os.name != "nt" and not os.access(b, os.X_OK)]
    if blocked:
        return False, f"not executable: {', '.join(blocked)}; run npm rebuild (rendering also fixes this itself)"
    return True, "ffmpeg and ffprobe executable"


def run_checks(config: Config | None = None) -> list[Result]:
    config = config or Config()
    py_ok = (3, 11) <= sys.version_info[:2] <= (3, 12)
    credit_off = os.environ.get("REELHIVE_DISABLE_CREDIT", "").strip().lower() in ("1", "true", "yes")
    results = [
        Result("python", py_ok, sys.version.split()[0] + ("" if py_ok else "; need 3.11-3.12 (Kokoro)")),
        Result("node", *_node_version()),
        Result(
            "renderer deps",
            (REPO_ROOT / "node_modules" / "@revideo" / "renderer").exists(),
            "installed" if (REPO_ROOT / "node_modules" / "@revideo").exists() else "missing; run make setup",
        ),
        Result("headless chrome", *_chrome()),
        Result("renderer binaries", *_renderer_binaries()),
        Result("ffmpeg", *_ffmpeg()),
        Result("espeak-ng", *_espeak()),
        Result("kokoro", find_spec("kokoro") is not None, "installed" if find_spec("kokoro") else "missing"),
        Result(
            "credit",
            True,
            "disabled by REELHIVE_DISABLE_CREDIT" if credit_off else "on (Made with ReelHive by Mr.D)",
            required=False,
        ),
    ]

    providers = {config.provider, *config.nodes.values(), *config.tier_providers.values()}
    for provider in sorted(providers):
        if provider in ("claude", "openai"):
            key = "ANTHROPIC_API_KEY" if provider == "claude" else "OPENAI_API_KEY"
            results.append(Result(key, bool(os.environ.get(key)), "set" if os.environ.get(key) else "not set"))
        if provider == "bedrock":
            import boto3

            try:
                session = boto3.Session()
                ready = bool(session.get_credentials() and session.region_name)
                results.append(Result("bedrock", ready, "AWS credentials and region"))
            except Exception as e:
                results.append(Result("bedrock", False, str(e)))
        if provider in ("openai", "ollama", "copilot"):
            results.append(
                Result(provider + " SDK", find_spec(provider) is not None, f"install with uv sync --extra {provider}")
            )
        if provider == "ollama" and find_spec("ollama"):
            from ollama import Client

            try:
                available = {m.model for m in Client(host=config.ollama_host, timeout=5).list().models}
                configured = config.models.get("ollama")
                ready = configured is not None and set(configured.model_dump().values()) <= available
                results.append(Result("ollama models", ready, config.ollama_host))
            except Exception as e:
                results.append(Result("ollama server", False, str(e)))
        if provider == "copilot" and find_spec("copilot"):
            import asyncio

            from reelhive.providers.copilot.node import auth_status

            try:
                ready = asyncio.run(asyncio.wait_for(auth_status(), timeout=20))
                results.append(Result("copilot runtime/sign-in", ready, "sign in with the copilot CLI or set GH_TOKEN"))
            except Exception as e:
                results.append(Result("copilot runtime/sign-in", False, str(e)))
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        ready = Path(pw.chromium.executable_path).exists()
    results.append(Result("capture chromium", ready, "install with: playwright install chromium", required=False))
    return results
