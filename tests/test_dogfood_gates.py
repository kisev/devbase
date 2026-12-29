import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FAST = [
    "devbase-check",
    "prek-validate",
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    "dev:check-docs-ryl-check",
    "dev:check-docs-ryl-format",
    "dev:check-docs-tombi-lint",
    "dev:check-docs-tombi-format",
    "dev:check-docs-markdownlint",
    "dev:check-docs-mdformat",
    "dev:check-python-ruff-check",
    "dev:check-python-ruff-format",
    "dev:check-python-ty",
]
FULL = [*FAST, "dev:check-core-license-policy", "test", "openspec-validate"]


class TestDogfoodGates:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path):
        self.project = tmp_path
        self.calls = self.project / "calls"
        self.dispatch = self.project / "dispatch"
        shutil.copyfile(ROOT / "taskfile.yml", self.project / "taskfile.yml")

        # Keep real tier dispatch and record leaf requests without executing project checks.
        task = shutil.which("task")
        if task is None:
            pytest.fail("Task is required for offline gate verification")
        self.task = task
        shim = self.project / "task"
        shim.write_text(
            """#!/bin/sh
set -eu
test "$#" = 2 && test "$1" = --offline || exit 81
test "$(pwd -P)" = "$EXPECTED_ROOT" || exit 83
case "$2" in
  fast|pre-push|full)
    echo "$2" >> dispatch
    exec "$REAL_TASK" "$@";;
  *) echo "$2" >> calls
     test "$2" != "$FAIL_LEAF";;
esac
"""
        )
        shim.chmod(0o755)

    def invoke(self, name, *, fail="", error=False):
        self.calls.write_text("")
        self.dispatch.write_text("")
        env = dict(
            os.environ,
            PATH=str(self.project) + os.pathsep + os.environ["PATH"],
            REAL_TASK=self.task,
            EXPECTED_ROOT=str(self.project.resolve()),
            DEVBASE_TASKFILE=str(ROOT / "remote/taskfile.yml"),
            DEVBASE_SOURCE=str(ROOT),
            FAIL_LEAF=fail,
        )
        env.pop("CI", None)
        result = subprocess.run(
            [self.task, "--offline", name],
            env=env,
            cwd=self.project,
            timeout=30,
            capture_output=True,
            text=True,
        )
        assert (result.returncode != 0) == error, result.stderr
        return result

    @pytest.mark.parametrize(
        ("name", "expected"), [("fast", FAST), ("pre-push", FULL), ("full", FULL)]
    )
    def test_public_tiers(self, name, expected):
        self.invoke(name)
        assert self.calls.read_text().splitlines() == expected
        self.invoke(name, fail=FAST[5], error=True)
        assert self.calls.read_text().splitlines() == FAST[:6]

    def test_measurement(self):
        report = json.loads(self.invoke("dev:measure").stdout)
        fast, push, full = report["tiers"]
        assert self.calls.read_text().splitlines() == FAST + FULL
        assert [row["task"] for row in fast["tasks"]] == FAST
        assert [row["task"] for row in push["tasks"]] == FULL
        assert push["tasks"] == full["tasks"]
        assert full["reused_from"] == "pre-push"
