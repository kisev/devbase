"""Reviewed Taskfile pins, clean Git pairs and read-only CI paths."""

import hashlib
import sys

import pytest

from tests.test_remote_includes import PUBLIC, SCRIPT, GitConsumerFixture


class TestBaseSource(GitConsumerFixture):
    @pytest.mark.parametrize(
        ("key", "value", "error"),
        [
            ("DEVBASE_REPO", "https://example.org/devbase.git", "DEVBASE_REPO"),
            ("DEVBASE_COMMIT", "main", "DEVBASE_COMMIT"),
            ("DEVBASE_COMMIT", "", "DEVBASE_COMMIT"),
            ("DEVBASE_COMMIT", "a" * 41, "DEVBASE_COMMIT"),
            ("DEVBASE_COMMIT", "A" * 40, "DEVBASE_COMMIT"),
        ],
    )
    def test_invalid_or_moving_pin_is_not_filled_by_environment(self, key, value, error):
        self.write_root()
        text = self.taskfile.read_text()
        line = next(line for line in text.splitlines() if line.startswith(f"  {key}:"))
        self.taskfile.write_text(text.replace(line, f"  {key}: '{value}'" if value else ""))
        before = self.snapshot()
        self.run_tool(
            "task",
            "-y",
            "dev:setup",
            env={"DEVBASE_COMMIT": self.main, "DEVBASE_REPO": PUBLIC},
            fail=True,
            error=error,
        )
        assert self.snapshot() == before
        assert not self.runtime_path().exists()

    def test_old_loader_and_cli_overrides_refused(self):
        self.write_root()
        before = self.snapshot()
        # A previous loader could pass these flags without a reviewed Taskfile binding.
        digest = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        self.run_tool(
            sys.executable,
            "-I",
            "-B",
            SCRIPT,
            "sync",
            "--remote",
            "--devbase",
            self.base,
            "--expected-commit",
            self.main,
            "--expected-include-sha256",
            digest,
            fail=True,
            error="reviewed Taskfile",
        )
        for args in (
            ("--target-commit", self.sha),
            ("--devbase", self.base),
            ("$(touch executed)",),
        ):
            self.run_tool("task", "-y", "dev:sync", "--", *args, fail=True, error="Only dev:sync")
        assert self.snapshot() == before
        assert not self.runtime_path().exists()

    def test_wrong_commit_and_changed_source_refuse_before_launch(self):
        self.write_root(commit=self.sha)
        before = self.snapshot()
        for command in ("dev:setup", "dev:sync", "dev:check"):
            self.run_tool(
                "task", "--offline", command, env=self.pair, fail=True, error="Wrong DevBase commit"
            )
            assert self.snapshot() == before
        self.write_root()
        before = self.snapshot()
        code = self.base / "scripts/devbase.py"
        self.run_tool(
            "git", "update-index", "--assume-unchanged", "scripts/devbase.py", cwd=self.base
        )
        code.write_text("open('candidate-ran', 'w').close()\n")
        for command in ("dev:setup", "dev:sync", "dev:check"):
            self.run_tool(
                "task", "--offline", command, env=self.pair, fail=True, error="Changed DevBase"
            )
            assert self.snapshot() == before
            assert not self.runtime_path().exists()

    def test_ci_never_falls_back_to_cached_or_remote_code(self):
        self.include(extra="tasks:\n  project:\n    cmds: [echo ready]\n")
        runtime = self.runtime_path()
        (runtime / "scripts/devbase.py").write_text("open('cached', 'w').close()\n")
        self.env.update(CI="true", GIT_ALLOW_PROTOCOL="none")
        assert self.run_tool("task", "--offline", "project") == "ready"
        before = self.snapshot()
        for pair in (
            {},
            {"DEVBASE_SOURCE": str(self.base)},
            {"DEVBASE_TASKFILE": self.pair["DEVBASE_TASKFILE"]},
            {**self.pair, "DEVBASE_SOURCE": str(self.project)},
        ):
            for command in ("dev:sync", "dev:check"):
                self.run_tool("task", "--offline", command, env=pair, fail=True, error="DEVBASE_")
                self.run_tool(
                    sys.executable,
                    "-I",
                    "-B",
                    SCRIPT,
                    command.split(":")[1],
                    "--devbase",
                    self.base,
                    env=pair,
                    fail=True,
                    error="DEVBASE_",
                )
                assert self.snapshot() == before

    def test_ci_setup_refuses_and_sync_preserves_native_settings(self):
        self.write_root(components=["python.ruff"])
        ci = {**self.pair, "CI": "true", "GIT_ALLOW_PROTOCOL": "none"}
        before = self.snapshot()
        for task in ("dev:setup", "dev:sync"):
            self.run_tool("task", "--offline", task, env=ci, fail=True)
            assert self.snapshot() == before

        self.run_tool("task", "--offline", "dev:sync", env=self.pair)
        ruff = self.project / "ruff.toml"
        ruff.write_text(ruff.read_text().replace("line-length = 100", "line-length = 120"))
        assert "line-length = 120" in ruff.read_text()
        hooks = (self.project / ".pre-commit-config.yaml").read_text()
        assert "repo: local" in hooks
        assert not any(word in hooks for word in ("git fetch", "git clone", "http://", "https://"))
        before = self.snapshot()
        for args in ((), ("--", "--dry-run"), ("--", "--resolve", "overwrite")):
            assert self.run_tool("task", "--offline", "dev:sync", *args, env=ci) == "No changes"
            assert self.snapshot() == before
        self.run_tool("task", "--offline", "dev:check", env=ci)
        self.run_tool("task", "--offline", "dev:setup", env=ci, fail=True, error="disabled")
        assert self.snapshot() == before
        assert not self.runtime_path().exists()
        ruff.write_text("line-length = [")
        before = self.snapshot()
        self.run_tool("task", "--offline", "dev:sync", env=ci, fail=True, error="ruff.toml")
        assert self.snapshot() == before

    def test_ci_refuses_corrupt_template_even_if_git_ignores_the_change(self):
        self.write_root(components=["python.ruff"])
        self.run_tool("task", "--offline", "dev:sync", env=self.pair)
        before = self.snapshot()
        path = "stacks/python/files/ruff.toml.tmpl"
        self.run_tool("git", "update-index", "--assume-unchanged", path, cwd=self.base)
        (self.base / path).write_text("line-length = 120\n")
        ci = {**self.pair, "CI": "true"}
        self.run_tool(
            "task",
            "--offline",
            "dev:sync",
            "--",
            "--resolve=overwrite",
            env=ci,
            fail=True,
            error="runtime mismatch",
        )
        assert self.snapshot() == before
