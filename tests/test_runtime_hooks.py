"""Exercise native hooks through Git, using only private checkouts and file transport."""

import os
import shutil
from pathlib import Path

from tests import test_remote_includes as fixtures


class NativeHooks(fixtures.GitConsumerFixture):
    def test_selected_ruff_on_partially_staged_first_commit(self):
        config = self.project / ".devbase/config.toml"
        config.parent.mkdir()
        config.write_text(
            '[devbase]\ncomponents = ["python.ruff"]\n'
            'exclude_components = ["core.prek", "core.license"]\n'
        )
        # A separate native config must not shadow the file checked by our gate.
        (self.project / "prek.toml").write_text("repos = []\n")
        self.include()
        for event in ("pre-push", "commit-msg"):
            self.assertFalse((self.project / ".git/hooks" / event).exists())
        hooks = (self.project / ".pre-commit-config.yaml").read_text()
        self.assertNotIn("secret-scan", hooks)
        self.assertNotIn("tombi", hooks)

        # The installed lint jobs need just the local config and prepared tools.
        shutil.rmtree(config.parent)
        shutil.rmtree(Path(self.env["XDG_CACHE_HOME"]))
        (self.project / "taskfile.yml").unlink()
        tools = self.project.parent / "bin"
        tools.mkdir()
        for name in ("git", "dirname", "prek"):
            (tools / name).symlink_to(shutil.which(name) or self.fail(name))
        log = self.project.parent / "ruff-calls"
        self.env.update(
            PATH=str(tools),
            GIT_ALLOW_PROTOCOL="none",
            RUFF=shutil.which("ruff") or self.fail("missing ruff"),
            LOG=str(log),
        )
        name = "nested/two words.py"
        sample = self.project / name
        sample.parent.mkdir()
        good, bad = "print(1)\n", "print(undefined)\n"
        sample.write_text(bad)
        (self.project / "broken.toml").write_text("bad = [\n")
        (self.project / "unstaged.py").write_text(bad)
        self.run_tool("git", "add", name, "broken.toml", ".pre-commit-config.yaml")
        sample.write_text(good)
        commit = ("git", "commit", "-qm", "test: exercise staged lint")
        self.run_tool(*commit, fail=True, error="ruff")
        self.assertEqual(sample.read_text(), good)

        proxy = tools / "ruff"
        proxy.write_text('#!/bin/sh\nprintf "%s\\n" "$@" >> "$LOG"\nexec "$RUFF" "$@"\n')
        proxy.chmod(0o755)
        self.run_tool(*commit, fail=True, error="F821")
        self.assertEqual(sample.read_text(), good)
        self.assertEqual(self.run_tool("git", "show", ":" + name), bad.strip())
        self.run_tool("git", "rev-parse", "--verify", "HEAD", fail=True)

        self.run_tool("git", "add", name)
        sample.write_text(bad)
        log.write_text("")
        self.run_tool(*commit)
        self.assertEqual(self.run_tool("git", "show", "HEAD:" + name), good.strip())
        self.assertEqual(sample.read_text(), bad)
        self.assertCountEqual(
            log.read_text().splitlines(),
            ["check", "--force-exclude", name, "format", "--check", "--force-exclude", name],
        )
        self.run_tool("ruff", "check", name, fail=True)

    def test_project_events_and_empty_push(self):
        entry = self.project / ".pre-commit-config.yaml"
        entry.write_text(
            """default_install_hook_types: [pre-commit, commit-msg, pre-push]
repos:
  - repo: local
    hooks:
      - id: header
        name: Project message
        language: unsupported
        entry: grep -q '^test:'
        stages: [commit-msg]
      - id: push
        name: Project push
        language: unsupported
        entry: task --offline pre-push
        always_run: true
        pass_filenames: false
        stages: [pre-push]
"""
        )
        before = entry.read_bytes()
        self.include(
            extra="""tasks:
  pre-push:
    cmds:
      - echo push >> "$HOME/calls"
      - test ! -f "$HOME/reject"
"""
        )
        taskfile = self.project / "taskfile.yml"
        tasks = taskfile.read_bytes()
        self.run_tool("task", "dev:sync", "--", "--target-commit", self.main)
        self.run_tool("task", "dev:setup")
        self.assertEqual(entry.read_bytes(), before)
        self.assertEqual(taskfile.read_bytes(), tasks)
        self.run_tool("git", "add", ".pre-commit-config.yaml", "taskfile.yml")
        self.run_tool("git", "commit", "-qm", "invalid", fail=True, error="Project message")
        self.run_tool("git", "rev-parse", "--verify", "HEAD", fail=True)
        self.run_tool("git", "commit", "-qm", "test: declare project checks")
        remote = self.project.parent / "remote.git"
        self.run_tool("git", "init", "--bare", "-qb", "main", remote)
        push = ("git", "push", "-q", remote, "main")
        self.run_tool(*push)
        calls = self.project.parent / "calls"
        self.assertEqual(calls.read_text(), "push\n")
        before_push = self.run_tool("git", "rev-parse", "HEAD")
        self.run_tool("git", "commit", "--allow-empty", "-qm", "test: empty update")
        reject = self.project.parent / "reject"
        reject.touch()
        self.assertIn("Project push", self.run_tool(*push, fail=True))
        self.assertEqual(calls.read_text(), "push\npush\n")
        self.assertEqual(self.run_tool("git", "rev-parse", "HEAD", cwd=remote), before_push)

        reject.unlink()
        trace = self.project.parent / "offline.trace"
        cold = {
            "TASK_REMOTE_CACHE_DIR": str(self.project.parent / "cold-task"),
            "XDG_CACHE_HOME": str(self.project.parent / "cold-cache"),
            "GIT_TRACE": str(trace),
        }
        self.assertIn("cache", self.run_tool(*push, fail=True, env=cold).lower())
        self.assertNotRegex(trace.read_text(), r"git (clone|fetch|ls-remote|remote-https)\b")
        self.assertEqual(calls.read_text(), "push\npush\n")
        self.run_tool(*push)
        self.assertEqual(calls.read_text(), "push\npush\npush\n")
        self.assertEqual(
            self.run_tool("git", "rev-parse", "HEAD", cwd=remote),
            self.run_tool("git", "rev-parse", "HEAD"),
        )

    def test_setup_without_selected_hooks(self):
        config = self.project / ".devbase/config.toml"
        config.parent.mkdir()
        config.write_text('[devbase]\nexclude_components = ["core.prek", "core.license"]\n')
        self.include(expect_hooks=False)
        self.assertFalse((self.project / ".pre-commit-config.yaml").exists())
        self.run_tool("task", "--offline", "dev:check")

    def test_no_selected_hooks_leaves_foreign_config_alone(self):
        config = self.project / ".devbase/config.toml"
        config.parent.mkdir()
        config.write_text('[devbase]\nexclude_components = ["core.prek", "core.license"]\n')
        other = self.project / "other.yaml"
        other.write_text("repos: []\n")
        (self.project / ".pre-commit-config.yaml").symlink_to(other)
        self.include(expect_hooks=False)
        self.run_tool("task", "--offline", "dev:check")
        self.assertEqual(other.read_text(), "repos: []\n")

    def test_missing_config_fails_explicit_validation(self):
        self.include()
        path = self.project / ".pre-commit-config.yaml"
        validate = ("task", "--offline", "dev:check-core-prek-validate")
        self.run_tool(*validate)
        path.unlink()
        self.run_tool(*validate, fail=True, error=path.name)
        self.assertFalse(path.exists())

    def test_sync_and_ci_do_not_install_hooks(self):
        self.include()
        self.run_tool("prek", "uninstall")
        hook = self.project / ".git/hooks/pre-commit"
        self.assertFalse(hook.exists())
        self.run_tool("task", "dev:sync", "--", "--target-commit", self.main)
        self.assertFalse(hook.exists())
        pair = {
            "CI": "true",
            "DEVBASE_SOURCE": str(self.base),
            "DEVBASE_TASKFILE": str(self.base / "remote/taskfile.yml"),
        }
        self.run_tool("task", "--offline", "dev:sync", env=pair)
        self.assertFalse(hook.exists())
        self.run_tool("task", "dev:setup")
        self.assertTrue(os.access(hook, os.X_OK))

    def test_native_install_chains_an_existing_check_until_explicit_retirement(self):
        check = self.project / "project-check"
        check.write_text('#!/bin/sh\necho run >> "$HOME/calls"\n')
        check.chmod(0o755)
        previous = self.project / ".git/hooks/pre-commit"
        original = b"#!/bin/sh\nexec ./project-check\n"
        previous.write_bytes(original)
        previous.chmod(0o755)
        (self.project / ".pre-commit-config.yaml").write_text(
            """repos:
  - repo: local
    hooks:
      - id: project-check
        name: Project check
        language: unsupported
        entry: ./project-check
        always_run: true
        pass_filenames: false
        stages: [pre-commit]
"""
        )
        self.include()
        self.run_tool("git", "add", check, ".pre-commit-config.yaml")
        self.run_tool("git", "commit", "-qm", "test: demonstrate double execution")
        calls = self.project.parent / "calls"
        self.assertEqual(calls.read_text(), "run\nrun\n")

        self.run_tool("prek", "uninstall")
        self.assertEqual(previous.read_bytes(), original)
        previous.rename(self.project.parent / "reviewed-hook")
        self.run_tool("task", "dev:setup")
        calls.write_text("")
        self.run_tool("git", "commit", "--allow-empty", "-qm", "test: verify single execution")
        self.assertEqual(calls.read_text(), "run\n")
