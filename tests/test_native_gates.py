"""Verification follows native Task calls, never a private list of tiers."""

import json
from pathlib import Path

import pytest

from scripts import devbase as db
from tests.test_remote_includes import GitConsumerFixture

ROOT = Path(__file__).resolve().parents[1]


def validate(root):
    cfg = db.load_config(ROOT / "taskfile.yml")
    return db.native_tiers(root, cfg, db.load_profile_checks(ROOT, None, cfg))


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("dev:check-ci-actionlint", "dev:check-ci-zizmor", "ci.actionlint"),
        ("dev:check-ci-zizmor", "dev:check-ci-unsupported", "unsupported"),
        ("dev:check-python-ty", "full", "recursive"),
        ("dev:check-core-license-policy", "test", "core.license-policy"),
        ("test", "openspec-validate", "project task test"),
        ("openspec-validate", "missing", "missing"),
        ("dev:check-docs-ryl-check", "dev:check-core-license-policy", "fast"),
    ],
)
def test_bad_calls_fail_closed(old, new, problem):
    root = db.taskfile_data(ROOT / "taskfile.yml")
    tier = "fast" if "task --offline " + old in root["tasks"]["fast"]["cmds"] else "pre-push"
    calls = root["tasks"][tier]["cmds"]
    calls[calls.index("task --offline " + old)] = {"task": new}
    with pytest.raises(db.DevbaseError, match=problem):
        validate(root)


def test_native_wrappers_keep_order_and_repetitions():
    root = db.taskfile_data(ROOT / "taskfile.yml")
    tasks = root["tasks"]
    tasks["quality"] = {"cmds": [{"task": "dev:check-python-ty"}]}
    tasks["fast"]["cmds"][-1] = {"task": "quality"}
    tasks["full"]["cmds"].extend([{"task": "test"}, {"task": "test"}])
    assert validate(root)["full"][-3:] == ["openspec-validate", "test", "test"]
    tasks["quality"]["ignore_error"] = True
    with pytest.raises(db.DevbaseError, match="quality"):
        validate(root)


class TestProjectTiers(GitConsumerFixture):
    def test_native_task_execution_and_measurement(self):
        self.write_root(
            exclude=["core.prek"],
            extra="""tasks:
  verify:
    cmds:
      - echo checked >> calls
      - task: dev:check
  product:
    cmds:
      - echo product >> calls
      - test ! -f broken
  fast:
    cmds:
      - task: verify
  pre-push:
    cmds:
      - task: fast
      - task: dev:check-core-license-policy
  full:
    cmds:
      - task: pre-push
      - task: product
      - task: product
""",
        )
        self.run_tool("task", "-y", "dev:setup")
        # A scanner failure must not mask a subsequent product failure.
        tools = self.project.parent / "bin"
        tools.mkdir()
        scanner = tools / "trivy"
        scanner.write_text("#!/bin/sh\nexit 1\n")
        scanner.chmod(0o755)
        self.env["PATH"] = str(tools) + ":" + self.env["PATH"]
        calls = self.project / "calls"
        self.run_tool("task", "--offline", "full")
        assert calls.read_text().splitlines() == ["checked", "product", "product"]
        (self.project / "broken").touch()
        self.run_tool("task", "--offline", "full", fail=True)
        assert calls.read_text().splitlines()[-2:] == ["checked", "product"]
        report = json.loads(self.run_tool("task", "--offline", "dev:measure", fail=True))
        full = report["tiers"][2]
        assert [x["task"] for x in full["tasks"]] == [
            "verify",
            "dev:check-core-license-policy",
            "product",
        ]
        assert full["first_failure"]["task"] == "product"
        assert full["duration_ms"] >= 0
        self.taskfile.write_text(
            self.taskfile.read_text().replace("      - task: pre-push", "      - task: fast")
        )
        self.run_tool("task", "--offline", "full", fail=True, error="core.license-policy")

    def test_missing_workflow_tier_is_not_an_opt_out(self):
        self.write_root(components=["ci.github"])
        self.run_tool("task", "-y", "dev:setup", fail=True, error="devbase-fast.yml requires")
        assert not (self.project / ".github").exists()

    def test_project_verification_survives_without_tiers(self):
        self.include(
            components=["python.ruff"],
            extra="""tasks:
  verify:
    cmds:
      - task: dev:check-python-ruff-check
      - test ! -f reject
""",
        )
        self.run_tool("task", "--offline", "verify")
        (self.project / "reject").touch()
        self.run_tool("task", "--offline", "verify", fail=True, error="verify")
        assert "full" not in self.run_tool("task", "--offline", "--list-all").splitlines()
        self.run_tool("task", "--offline", "dev:measure", fail=True, error="core.gates")


@pytest.mark.parametrize("exclude", [[], ["core.gates"]])
def test_shadowing_cannot_replace_selected_check(exclude):
    root = {
        "vars": {"DEVBASE_EXCLUDE_COMPONENTS": exclude, "DEVBASE_COMPONENTS": ["python.ruff"]},
        "tasks": {"dev:check-python-ruff-check": ["true"]},
    }
    config = db.taskfile_config(root)
    with pytest.raises(db.DevbaseError, match="shadow"):
        db.native_tiers(root, config, db.load_profile_checks(ROOT, None, config))


def test_component_query_distinguishes_invalid_from_unselected(tmp_path, monkeypatch):
    monkeypatch.delenv("DEVBASE_ROOT_JSON", raising=False)
    assert db.cmd_component_enabled(tmp_path, ["security.secrets"]) == 2
    path = tmp_path / "taskfile.yml"
    path.write_text("version: '3'\nvars:\n  DEVBASE_PROFILES: [python]\n")
    assert db.cmd_component_enabled(tmp_path, ["python.pytest"]) == 0
    assert db.cmd_component_enabled(tmp_path, ["security.secrets"]) == 1
    assert db.cmd_component_enabled(tmp_path, ["typo"]) == 2
    path.write_text("vars: {DEVBASE_PROFILES: [invalid]}\n")
    assert db.cmd_component_enabled(tmp_path, ["security.secrets"]) == 2


@pytest.mark.parametrize(
    ("name", "field", "value"),
    [
        ("test", "platforms", ["windows"]),
        ("test", "internal", True),
        ("test", "if", False),
        ("full", "deps", ["missing"]),
        ("full", "dir", "elsewhere"),
    ],
)
def test_native_tiers_cannot_skip_or_misreport_obligations(name, field, value):
    root = db.taskfile_data(ROOT / "taskfile.yml")
    root["tasks"][name][field] = value
    with pytest.raises(db.DevbaseError, match=name):
        validate(root)


def test_tierless_workflow_cannot_target_an_empty_task():
    root = {
        "vars": {"DEVBASE_EXCLUDE_COMPONENTS": ["core.gates"], "DEVBASE_COMPONENTS": ["ci.github"]},
        "tasks": {"fast": ["quick"], "pre-push": ["test"], "full": {"cmds": []}},
    }
    config = db.taskfile_config(root)
    with pytest.raises(db.DevbaseError, match="devbase-full"):
        db.native_tiers(root, config, db.load_profile_checks(ROOT, None, config))
