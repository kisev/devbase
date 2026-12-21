"""Run one Linux Task invocation with private Git and remote Taskfile caches."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main(args: list[str]) -> int:
    if sys.platform != "linux":
        sys.exit("Task cache isolation requires Linux.")
    for arg in args:
        if arg == "--":
            break
        if arg.partition("=")[0] == "--remote-cache-dir":
            sys.exit("The launcher owns --remote-cache-dir.")

    env = os.environ.copy()
    env["DEVBASE_ORIGINAL_CACHE_HOME"] = env.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    with tempfile.TemporaryDirectory(prefix="devbase-task-") as directory:
        root = Path(directory).absolute()
        env["XDG_CACHE_HOME"] = str(root / "xdg")
        # Nested Task calls inherit the private remote cache as well.
        env["TASK_REMOTE_CACHE_DIR"] = str(root / "remote")
        result = subprocess.run(
            ["task", "--remote-cache-dir", env["TASK_REMOTE_CACHE_DIR"], *args],
            env=env,
            check=False,
        )
    return result.returncode if result.returncode >= 0 else 128 - result.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
