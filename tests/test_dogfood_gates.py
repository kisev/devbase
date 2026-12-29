import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import devbase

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
        self.gates = self.project / devbase.GATES_REL
        self.gates.parent.mkdir()
        for path in ("taskfile.yml", devbase.GATES_REL, devbase.CONFIG_REL):
            shutil.copyfile(ROOT / path, self.project / path)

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
  dev:fast|dev:pre-push|dev:full)
    test -z "${TIER_ENTERED:-}" || exit 82
    echo "$2" >> dispatch
    export TIER_ENTERED=1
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
        env.pop("TIER_ENTERED", None)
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

    def test_public_and_mapped_tiers(self, subtests):
        traces = {}
        for tier in devbase.TIERS:
            for name in (tier, "dev:" + tier):
                with subtests.test(name=name):
                    self.invoke(name)
                    assert self.dispatch.read_text().splitlines() == (
                        ["dev:" + tier] if name == tier else []
                    )
                    traces[name] = self.calls.read_text().splitlines()
                    assert traces[name] == (FAST if tier == "fast" else FULL)
        assert traces["fast"] == traces["full"][: len(FAST)]
        assert traces["pre-push"] == traces["full"]
        assert traces["full"].count("test") == 1

    def test_public_wrapper_can_fail_after_identical_leaves(self, subtests):
        taskfile = self.project / "taskfile.yml"
        command = "      - task --offline dev:pre-push"
        taskfile.write_text(taskfile.read_text().replace(command, command + "\n      - exit 23"))
        for name in ("full", "dev:pre-push", "pre-push"):
            with subtests.test(name=name):
                self.invoke(name, error=name == "pre-push")
                assert self.calls.read_text().splitlines() == FULL

    def test_shared_failure_stops_public_and_mapped_paths(self, subtests):
        for name in ("full", "pre-push", "dev:full", "dev:pre-push"):
            with subtests.test(name=name):
                self.invoke(name, fail=FULL[13], error=True)
                assert self.calls.read_text().splitlines() == FULL[:14]

    def test_diagnostics(self):
        gates = self.gates.read_text()
        self.gates.write_text(gates.replace('fast = "dev:check-python-ty"', 'fast = "missing"'))
        assert "tier_end.fast" in self.invoke("fast", error=True).stderr
        assert "GATES: gates: tier_end.fast" in self.invoke("dev:check", error=True).stdout
        self.gates.write_text(gates)
        (self.project / devbase.CONFIG_REL).write_text("[broken")
        for name in ("fast", "dev:check"):
            result = self.invoke(name, error=True)
            assert "invalid config" in result.stderr
            assert ".devbase/config.toml" in result.stderr
            assert self.calls.read_text() == ""

    def test_measurement(self):
        report = json.loads(self.invoke("dev:measure").stdout)
        assert report["timing_mode"] == "single-pass-prefix"
        assert self.calls.read_text().splitlines() == FULL
        fast, push, full = report["tiers"]
        assert [t["task"] for t in fast["tasks"]] == FAST
        assert [t["task"] for t in full["tasks"]] == FULL
        assert push["tasks"] == full["tasks"]
        assert push["duration_ms"] == full["duration_ms"]

        data, _ = devbase._load_gate_context(ROOT, None)
        self.gates.write_text(
            "".join(f"{key} = {json.dumps(data[key])}\n" for key in ("required", *devbase.TIERS))
            + "[profile_checks]\n"
            + "".join(f'"{key}" = "{value}"\n' for key, value in data["profile_checks"].items())
        )
        report = json.loads(self.invoke("dev:measure").stdout)
        assert report["timing_mode"] == "independent"
        assert self.calls.read_text().splitlines() == FAST + FULL + FULL
