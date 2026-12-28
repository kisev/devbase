"""Verified target arguments for direct remote-engine test fixtures."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path


def target_args(source: Path) -> list[str]:
    commit = subprocess.check_output(
        ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
    ).strip()
    digest = hashlib.sha256((source / "remote" / "taskfile.yml").read_bytes()).hexdigest()
    return ["--expected-commit", commit, "--expected-include-sha256", digest]
