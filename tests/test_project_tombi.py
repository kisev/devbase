"""Project Tombi rules survive sync and govern both generated check paths."""

import subprocess
from pathlib import Path

import pytest

from scripts import devbase
from tests.remote_target import fixture_env

ROOT = Path(__file__).resolve().parents[1]
CONFIG = """version: '3'
includes:
  devbase:
    taskfile: '{{.DEVBASE_TASKFILE}}'
    flatten: true
vars:
  DEVBASE_PROFILES: [core]
  DEVBASE_COMPONENTS: [docs.tombi]
  DEVBASE_EXCLUDE_COMPONENTS: [core.license, core.gates]
"""
OPT_IN = "  DEVBASE_OVERRIDES: {map: {project_owned_configs: [tombi.toml]}}\n"
RULES = """[files]
include = ["sample.toml"]

[format.rules]
indent-width = 4

[lint.rules]
key-empty = "off"
"""


class TestProjectTombi:
    def call(self, *args: str, fails: bool = False) -> str:
        proc = subprocess.run(args, cwd=self.root, env=self.env, capture_output=True, text=True)
        output = proc.stdout + proc.stderr
        assert (proc.returncode != 0) == fails, f"{args}: {output}"
        return output

    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.root = tmp_path / "project"
        self.root.mkdir()
        self.env = fixture_env()
        for key in ("CI", "DEVBASE_ROOT_JSON"):
            self.env.pop(key, None)
        self.env.update(
            NO_COLOR="1",
            XDG_CACHE_HOME=str(tmp_path / "cache"),
            DEVBASE_SOURCE=str(ROOT),
            DEVBASE_TASKFILE=str(ROOT / "remote/taskfile.yml"),
        )
        self.call("git", "init", "-q")
        self.config = self.root / "taskfile.yml"
        self.config.write_text(CONFIG + OPT_IN)
        self.rules = self.root / "tombi.toml"
        self.rules.write_text(RULES)

    def task(self, name, *args, fails=False):
        return self.call("task", "--offline", f"dev:{name}", *args, fails=fails)

    def test_native_overrides_for_tree_and_staged_paths(self, subtests) -> None:
        rules = """[files]
exclude = ["**/Cargo.toml"]

[lint.rules]
key-empty = "error"

[[overrides]]
files.include = ["vendor/**/pyproject.toml"]
format.enabled = false

[[overrides]]
files.include = ["root.toml"]
lint.enabled = false
"""
        self.rules.write_text(rules)
        self.task("setup")
        self.env["GIT_INDEX_FILE"] = str(self.root / ".git/alternate")
        vendor = "vendor/one/two words/pyproject.toml"
        normal = "a/b/c/normal.toml"
        ignored = "server/Cargo.toml"
        bad = '""=1\n'
        hook = ("prek", "run")
        for name, failing in (
            (ignored, ()),
            (vendor, ("lint",)),
            ("root.toml", ("format",)),
            (normal, ("lint", "format")),
        ):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(bad)
            self.call("git", "add", name)
            for check in ("lint", "format"):
                job = f"tombi-{check}"
                fails = check in failing
                self.call("task", "--offline", f"dev:check-docs-{job}", fails=fails)
                with subtests.test(name=name, check=check):
                    result = self.call(*hook, job, fails=fails)
                    if fails:
                        diagnostic = (
                            "an empty key is discouraged" if check == "lint" else "is not formatted"
                        )
                        assert result.count(diagnostic) == 1, result
            assert path.read_text() == bad
            if name != ignored and name != normal:
                self.call("git", "rm", "-f", name)
        assert self.rules.read_text() == rules
        self.config.write_text(CONFIG.replace("docs.tombi", ""))
        components = devbase.effective_components(devbase.load_config(self.config))
        assert "tombi-" not in devbase.render_hooks(ROOT, components)

    def test_project_rules_control_tasks_and_staged_jobs(self) -> None:
        self.task("setup")
        (self.root / "sample.toml").write_text('"" = [\n    1,\n    2,\n]\n')
        self.call("git", "add", "sample.toml")
        assert self.task("sync").strip() == "No changes"
        assert self.rules.read_text() == RULES
        assert not (self.root / ".devbase").exists()
        for check, strict in (
            ("lint", RULES.replace('"off"', '"error"')),
            ("format", RULES.replace("width = 4", "width = 2")),
        ):
            for rules in (RULES, strict):
                self.rules.write_text(rules)
                self.task("check")
                assert self.task("sync").strip() == "No changes"
                assert self.rules.read_text() == rules
                self.call(
                    "task", "--offline", f"dev:check-docs-tombi-{check}", fails=rules == strict
                )
                self.call(
                    "prek",
                    "run",
                    f"tombi-{check}",
                    fails=rules == strict,
                )
        self.config.write_text(
            CONFIG.replace(", core.gates", "")
            + OPT_IN
            + """tasks:
  fast:
    cmds:
      - task: dev:check
      - task: dev:check-core-prek-validate
      - task: dev:check-docs-tombi-lint
      - task: dev:check-docs-tombi-format
  pre-push:
    cmds:
      - task: dev:check-core-license-policy
  full:
    cmds:
      - task: fast
      - task: pre-push
"""
        )
        self.task("check")
        self.config.write_text(
            self.config.read_text().replace("      - task: dev:check-docs-tombi-format\n", "")
        )
        assert "docs.tombi-format" in self.task("check", fails=True)

    def test_handoff_and_reclaim(self) -> None:
        self.rules.unlink()
        self.config.write_text(CONFIG)
        self.task("setup")
        default = self.rules.read_bytes()
        self.config.write_text(CONFIG + OPT_IN)
        assert self.task("sync").strip() == "No changes"
        assert self.rules.read_bytes() == default
        self.rules.write_text(RULES)
        self.task("check")
        assert self.task("sync", "--", "--dry-run").strip() == "No changes"
        self.config.write_text(CONFIG)
        self.task("check")
        for options in (("--dry-run",), ("--resolve", "overwrite")):
            assert "tombi.toml" in self.task("sync", "--", *options, fails=True)
            assert self.rules.read_text() == RULES
        self.call("git", "add", "tombi.toml")
        self.call(
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.org",
            "commit",
            "-qm",
            "test: preserve project rules",
        )
        assert "UPDATE tombi.toml" in self.task("sync", "--", "--dry-run")
        assert self.rules.read_text() == RULES
        self.task("sync")
        assert self.rules.read_bytes() == default

    def test_invalid_ownership(self) -> None:
        for config, reason in (
            (CONFIG + OPT_IN.replace("tombi.toml", "ruff.toml"), "project_owned_configs"),
            (CONFIG + OPT_IN.replace("[tombi.toml]", "true"), "project_owned_configs"),
            (CONFIG.replace("docs.tombi", "") + OPT_IN, "requires docs.tombi"),
        ):
            self.config.write_text(config)
            for name in ("setup", "sync", "check"):
                assert reason in self.task(name, fails=True)
            assert self.rules.read_text() == RULES
        self.config.write_text(CONFIG + OPT_IN)
        self.rules.unlink()
        for kind in ("missing", "directory", "symlink"):
            if kind == "directory":
                self.rules.mkdir()
            if kind == "symlink":
                self.rules.rmdir()
                self.rules.symlink_to(self.config)
            for name in ("setup", "sync", "check"):
                assert "regular file: tombi.toml" in self.task(name, fails=True)
            assert self.config.read_text() == CONFIG + OPT_IN
            assert not (self.root / ".editorconfig").exists()
            assert not (self.root / ".pre-commit-config.yaml").exists()
            assert not (self.root / ".devbase").exists()

    @pytest.mark.parametrize("case", ["hardlink", "malformed"])
    def test_opt_out_still_requires_valid_regular_input(self, case):
        if case == "hardlink":
            (self.root / "other").hardlink_to(self.rules)
        else:
            self.rules.write_text("invalid = [")
        for task in ("check", "sync", "setup"):
            assert "tombi.toml" in self.task(task, fails=True)
            assert not (self.root / ".editorconfig").exists()
