"""Read the selected Git snapshot without fetching missing objects."""

import os
import subprocess
from pathlib import Path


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
