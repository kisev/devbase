"""Disposable project environments for native Task and hook checks."""

from __future__ import annotations

import os


def fixture_env() -> dict[str, str]:
    """Keep disposable Git commands independent of the calling repository and hook runner."""
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PREK_")) and k != "SKIP"
    }
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return env
