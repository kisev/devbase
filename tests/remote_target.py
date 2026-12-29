"""Verified target arguments for direct remote-engine test fixtures."""

from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path


def fixture_env() -> dict[str, str]:
    """Keep disposable Git commands independent of the calling repository and hook runner."""
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PREK_")) and k != "SKIP"
    }
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return env


def target_args(source: Path) -> list[str]:
    commit = subprocess.check_output(
        ["git", "-C", str(source), "rev-parse", "HEAD"], text=True, env=fixture_env()
    ).strip()
    digest = hashlib.sha256((source / "remote" / "taskfile.yml").read_bytes()).hexdigest()
    return ["--expected-commit", commit, "--expected-include-sha256", digest]
