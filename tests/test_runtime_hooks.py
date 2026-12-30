"""Exercise native hooks through Git, using only private checkouts and file transport."""

import os
import re
import shutil
from pathlib import Path

import pytest

from tests import test_remote_includes as fixtures


class TestLinkedHooks(fixtures.GitConsumerFixture):
    @pytest.fixture
    def linked(self, git_consumer):
        self.write_root(
            components=["python.ruff"], exclude=["core.gates", "core.license", "core.prek"]
        )
        self.run_tool("git", "add", "taskfile.yml")
        self.run_tool("git", "commit", "-qm", "test: base")
        main = self.project.rename(self.project.with_name("main repo"))
        dev = main.with_name("linked checkout")
        self.run_tool("git", "worktree", "add", "-qb", "dev", dev, cwd=main)
        self.project = dev
        hook = main / ".git/hooks/pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text('#!/bin/sh\necho main >> "$HOME/calls"\n')
        hook.chmod(0o755)
        private = Path(self.run_tool("git", "rev-parse", "--absolute-git-dir")) / "hooks"
        return main, private

    def test_private_setup_preserves_sibling(self, linked):
        main, private = linked
        self.run_tool("git", "config", "--local", "core.hooksPath", main / ".git/hooks")
        self.run_tool("git", "config", "extensions.worktreeConfig", "true")
        self.run_tool("git", "config", "--worktree", "core.hooksPath", private)
        shared = main / ".git/hooks/pre-commit"
        files = [main / ".git/config", private.parent / "config.worktree", shared]
        before = [f.read_bytes() for f in files]
        index = self.run_tool("git", "ls-files", "--stage")
        for _ in range(2):
            self.run_tool("task", "-y", "dev:setup")
            assert os.access(private / "pre-commit", os.X_OK)
            assert {f.name for f in private.iterdir()} == {"pre-commit"}
            assert [f.read_bytes() for f in files] == before
            assert self.run_tool("git", "ls-files", "--stage") == index

        self.run_tool("git", "hook", "run", "pre-commit", cwd=main)
        example = self.project / "example.py"
        example.write_text("print(missing)\n")
        self.run_tool("git", "add", example.name, ".pre-commit-config.yaml")
        self.run_tool("git", "commit", "-qm", "test: reject", fail=True, error="F821")
        example.write_text("print(1)\n")
        self.run_tool("git", "add", example.name)
        self.run_tool("git", "commit", "-qm", "test: valid")
        assert (main.parent / "calls").read_text() == "main\n"

    def test_shared_config_is_not_private_consent(self, linked):
        main, private = linked
        self.run_tool("git", "config", "--local", "core.hooksPath", private)
        assert fixtures.devbase._private_hook_git_dir(self.project) is None
        self.run_tool("git", "config", "extensions.worktreeConfig", "true")
        assert fixtures.devbase._private_hook_git_dir(self.project) is None
        assert fixtures.devbase._private_hook_git_dir(main) is None

    @pytest.mark.parametrize(
        "kind",
        [
            "shared",
            "collision",
            "home",
            "relative",
            "duplicate",
            "override",
            "directory-link",
            "file-link",
        ],
    )
    def test_refuse_unsafe_private_path(self, linked, kind):
        main, private = linked
        shared = main / ".git/hooks"
        original = (shared / "pre-commit").read_bytes()
        self.run_tool("git", "config", "extensions.worktreeConfig", "true")
        target = shared if kind == "shared" else private
        self.run_tool("git", "config", "--worktree", "core.hooksPath", target)
        if kind in {"collision", "home", "relative"}:
            path = {
                "collision": private,
                "home": Path("~") / private.relative_to(main.parent),
                "relative": private.relative_to(main),
            }[kind]
            self.run_tool("git", "config", "--local", "core.hooksPath", path)
        elif kind == "duplicate":
            self.run_tool("git", "config", "--worktree", "--add", "core.hooksPath", private)
        elif kind == "override":
            self.env.update(
                GIT_CONFIG_COUNT="2",
                GIT_CONFIG_KEY_1="core.hooksPath",
                GIT_CONFIG_VALUE_1=str(shared),
            )
        elif kind == "directory-link":
            private.symlink_to(shared, target_is_directory=True)
        elif kind == "file-link":
            private.mkdir()
            (private / "pre-commit").hardlink_to(shared / "pre-commit")
        self.run_tool("task", "-y", "dev:setup", fail=True, error="private")
        assert (shared / "pre-commit").read_bytes() == original
        assert not (shared / "pre-commit.legacy").exists()
        assert not (self.project / ".pre-commit-config.yaml").exists()


class TestNativeHooks(fixtures.GitConsumerFixture):
    @pytest.mark.skipif(os.name != "posix", reason="POSIX file creation masks")
    def test_all_installed_events_check_modes_before_prek(self, subtests):
        def git(*args):
            return self.run_tool("git", *args)

        note = self.project / "notes.txt"
        note.write_text("base\n")
        git("add", note.name)
        git("commit", "-qm", "test: base")
        old = git("rev-parse", "HEAD")
        message = ".git/COMMIT_EDITMSG"
        events = {
            "pre-commit": [],
            "commit-msg": [message],
            "prepare-commit-msg": [message, "message"],
            "post-commit": [],
            "pre-merge-commit": [],
            "post-merge": ["0"],
            "pre-rebase": ["main"],
            "post-rewrite": ["amend"],
            "post-checkout": [old, "HEAD", "1"],
            "pre-push": ["origin", str(self.project.parent / "remote.git")],
        }
        config = self.project / ".pre-commit-config.yaml"
        config.write_text(
            f"""default_install_hook_types: &events [{", ".join(events)}]
repos:
  - repo: local
    hooks:
      - id: witness
        name: Witness
        language: unsupported
        entry: sh -c 'echo run >> "$HOME/calls"'
        always_run: true
        pass_filenames: false
        stages: *events
"""
        )
        git("add", config.name)
        git("commit", "-qm", "test: select events")
        new = git("rev-parse", "HEAD")
        events["post-checkout"][1] = new
        self.include()
        inputs = {
            "pre-push": f"refs/heads/main {new} refs/heads/main {old}\n",
            "post-rewrite": f"{old} {new}\n",
        }
        stdin = self.project.parent / "stdin"
        calls = self.project.parent / "calls"
        unused = self.project.parent / "unused-prek-home"
        self.env["GIT_ALLOW_PROTOCOL"] = "none"
        note.write_text("local\n")
        before = self.snapshot()
        index = git("ls-files", "--stage")
        for event, args in events.items():
            with subtests.test(event=event):
                stdin.write_text(inputs.get(event, ""))
                calls.write_text("")
                hook = (
                    "sh",
                    "-c",
                    'umask 002 && exec git hook run "$@"',
                    "probe",
                    f"--to-stdin={stdin}",
                    event,
                    "--",
                    *args,
                )
                note.chmod(0o600)
                self.run_tool(*hook, env={"PREK_HOME": str(unused)}, fail=True, error="notes.txt")
                assert not unused.exists() and not calls.read_text()
                assert note.stat().st_mode & 0o777 == 0o600
                assert self.snapshot() == before and git("ls-files", "--stage") == index
                note.chmod(0o664)
                self.run_tool(*hook)
                assert calls.read_text() == "run\n"
                assert note.stat().st_mode & 0o777 == 0o664
                assert self.snapshot() == before and git("ls-files", "--stage") == index

    @pytest.mark.skipif(os.name != "posix", reason="POSIX file creation masks")
    @pytest.mark.parametrize("event", ["pre-commit", "commit-msg"])
    def test_refuse_mode_changes_before_prek(self, event, subtests):
        config = self.project / ".pre-commit-config.yaml"
        config.write_text(
            f"""default_install_hook_types: [{event}]
repos:
  - repo: local
    hooks:
      - id: noop
        name: Noop
        entry: /bin/true
        language: unsupported
        stages: [{event}]
        always_run: true
"""
        )
        sample = self.project / "two words.txt"
        sample.write_text("base\n")
        self.run_tool("git", "add", config.name, sample.name)
        self.run_tool("git", "commit", "-qm", "test: base")
        self.include(expect_hooks=event == "pre-commit")
        cache = self.project.parent / "unused-prek-home"
        self.env.update(PREK_HOME=str(cache), GIT_ALLOW_PROTOCOL="none")
        (self.project / "example.py").write_text("print(1)\n")
        self.run_tool("git", "add", "example.py")
        for mask, mode, expected, split in [
            ("002", 0o600, "0664", False),
            ("022", 0o640, "0644", False),
            ("002", 0o644, "0664", True),
            ("002", 0o755, "0775", True),
            ("022", 0o664, "0644", True),
        ]:
            with subtests.test(mask=mask, mode=oct(mode), split=split):
                sample.chmod(mode)
                if split:
                    sample.write_text("staged\n")
                    self.run_tool("git", "add", sample.name)
                sample.write_text("pending edit\n")
                before = self.snapshot()
                index = self.run_tool("git", "ls-files", "--stage")
                self.run_tool(
                    "sh",
                    "-c",
                    'umask "$1" && exec git commit -qm "test: unsafe mode"',
                    "probe",
                    mask,
                    fail=True,
                    error=f"prek could change '{sample.name}' from {mode:04o} to {expected}",
                )
                assert self.snapshot() == before and sample.stat().st_mode & 0o777 == mode
                assert self.run_tool("git", "ls-files", "--stage") == index
                assert not cache.exists()

    @pytest.mark.skipif(os.name != "posix", reason="POSIX file creation masks")
    def test_mode_inspection_failure_stops_before_prek(self):
        self.include()
        invalid = self.project.parent / "broken-index"
        invalid.write_text("invalid\n")
        self.run_tool(
            "git",
            "hook",
            "run",
            "pre-commit",
            env={"GIT_INDEX_FILE": str(invalid)},
            fail=True,
            error="cannot inspect unstaged changes",
        )
        assert invalid.read_text() == "invalid\n"

    def test_selected_ruff_on_partially_staged_first_commit(self):
        # A separate native config must not shadow the file checked by our gate.
        (self.project / "prek.toml").write_text("repos = []\n")
        self.include(
            components=("python.ruff",), exclude=("core.gates", "core.prek", "core.license")
        )
        for event in ("pre-push", "commit-msg"):
            assert not (self.project / ".git/hooks" / event).exists()
        hooks = (self.project / ".pre-commit-config.yaml").read_text()
        assert "secret-scan" not in hooks
        assert "tombi" not in hooks

        # The installed lint jobs need just the local config and prepared tools.
        assert not (self.project / ".devbase").exists()
        shutil.rmtree(Path(self.env["XDG_CACHE_HOME"]))
        (self.project / "taskfile.yml").unlink()
        tools = self.project.parent / "bin"
        tools.mkdir()
        for name in ("git", "dirname", "prek"):
            (tools / name).symlink_to(shutil.which(name) or pytest.fail(name))
        log = self.project.parent / "ruff-calls"
        self.env.update(
            PATH=str(tools),
            GIT_ALLOW_PROTOCOL="none",
            GIT_TRACE="1",
            RUFF=shutil.which("ruff") or pytest.fail("missing ruff"),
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
        assert sample.read_text() == good

        proxy = tools / "ruff"
        proxy.write_text('#!/bin/sh\nprintf "%s\\n" "$@" >> "$LOG"\nexec "$RUFF" "$@"\n')
        proxy.chmod(0o755)
        self.run_tool(*commit, fail=True, error="F821")
        assert sample.read_text() == good
        assert self.run_tool("git", "show", ":" + name) == bad.strip()
        self.run_tool("git", "rev-parse", "--verify", "HEAD", fail=True)

        self.run_tool("git", "add", name)
        sample.write_text(bad)
        log.write_text("")
        self.run_tool(*commit)
        assert self.run_tool("git", "show", "HEAD:" + name) == good.strip()
        assert sample.read_text() == bad
        assert sorted(log.read_text().splitlines()) == sorted(
            ["check", "--force-exclude", name, "format", "--check", "--force-exclude", name]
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
      - echo "$PRE_COMMIT_TO_REF" >> "$HOME/refs"
      - test ! -f "$HOME/reject"
"""
        )
        taskfile = self.project / "taskfile.yml"
        tasks = taskfile.read_bytes()
        self.run_tool("task", "dev:sync")
        self.run_tool("task", "dev:setup")
        assert entry.read_bytes() == before
        assert taskfile.read_bytes() == tasks
        notes = self.project / "notes.txt"
        notes.write_text("base\n")
        self.run_tool("git", "add", ".pre-commit-config.yaml", "taskfile.yml", notes.name)
        self.run_tool("git", "commit", "-qm", "invalid", fail=True, error="Project message")
        self.run_tool("git", "rev-parse", "--verify", "HEAD", fail=True)
        self.run_tool("git", "commit", "-qm", "test: declare project checks")
        remote = self.project.parent / "remote.git"
        self.run_tool("git", "init", "--bare", "-qb", "main", remote)
        self.run_tool("git", "remote", "add", "origin", remote)
        push = ("git", "push", "-q", "origin", "main")
        self.run_tool(*push)
        calls = self.project.parent / "calls"
        assert calls.read_text() == "push\n"
        before_push = self.run_tool("git", "rev-parse", "HEAD")
        self.run_tool(*push)  # Already up to date.
        self.run_tool("git", "push", "-q", "origin", "HEAD:refs/heads/copy", "HEAD:refs/tags/tmp")
        self.run_tool("git", "push", "-q", "origin", ":refs/tags/tmp")
        assert calls.read_text() == "push\n"
        self.run_tool("git", "commit", "--allow-empty", "-qm", "test: empty update")
        next_push = self.run_tool("git", "rev-parse", "HEAD")
        if os.name == "posix":
            # The nonzero remote tip makes prek hide pending edits on this update.
            notes.write_text("pending edit\n")
            notes.chmod(0o600)
            for ref in ("main", ":refs/heads/copy"):
                self.run_tool(
                    "sh",
                    "-c",
                    'umask 002 && exec git push -q origin "$1"',
                    "probe",
                    ref,
                    fail=True,
                    error="notes.txt",
                )
                assert calls.read_text() == "push\n"
                assert (
                    notes.read_text() == "pending edit\n" and notes.stat().st_mode & 0o777 == 0o600
                )
            notes.write_text("base\n")
        reject = self.project.parent / "reject"
        reject.touch()
        assert "Project push" in self.run_tool(*push, fail=True)
        assert calls.read_text() == "push\npush\n"
        assert self.run_tool("git", "rev-parse", "HEAD", cwd=remote) == before_push

        reject.unlink()
        trace = self.project.parent / "offline.trace"
        cold = {
            "TASK_REMOTE_CACHE_DIR": str(self.project.parent / "cold-task"),
            "XDG_CACHE_HOME": str(self.project.parent / "cold-cache"),
            "GIT_TRACE": str(trace),
        }
        assert "cache" in self.run_tool(*push, fail=True, env=cold).lower()
        assert re.search(r"git (clone|fetch|ls-remote|remote-https)\b", trace.read_text()) is None
        assert calls.read_text() == "push\npush\n"
        self.run_tool(*push)
        assert calls.read_text() == "push\npush\npush\n"
        assert (self.project.parent / "refs").read_text().splitlines() == [
            before_push,
            next_push,
            next_push,
        ]
        assert self.run_tool("git", "rev-parse", "HEAD", cwd=remote) == self.run_tool(
            "git", "rev-parse", "HEAD"
        )
        notes.write_text("next\n")
        self.run_tool("git", "add", notes.name)
        self.run_tool("git", "commit", "-qm", "test: mixed push")
        self.run_tool(*push, ":refs/heads/copy")
        assert calls.read_text() == "push\n" * 4
        assert (
            self.run_tool("git", "for-each-ref", "--format=%(refname)", cwd=remote)
            == "refs/heads/main"
        )
        assert self.run_tool("git", "rev-parse", "HEAD", cwd=remote) == self.run_tool(
            "git", "rev-parse", "HEAD"
        )

    def test_setup_without_selected_hooks(self):
        self.include(expect_hooks=False, exclude=("core.gates", "core.prek", "core.license"))
        assert not (self.project / ".pre-commit-config.yaml").exists()
        self.run_tool("task", "--offline", "dev:check")

    def test_no_selected_hooks_leaves_foreign_config_alone(self):
        other = self.project / "other.yaml"
        other.write_text("repos: []\n")
        (self.project / ".pre-commit-config.yaml").symlink_to(other)
        self.include(expect_hooks=False, exclude=("core.gates", "core.prek", "core.license"))
        self.run_tool("task", "--offline", "dev:check")
        assert other.read_text() == "repos: []\n"

    def test_missing_config_fails_explicit_validation(self):
        self.include()
        path = self.project / ".pre-commit-config.yaml"
        validate = ("task", "--offline", "dev:check-core-prek-validate")
        self.run_tool(*validate)
        path.unlink()
        self.run_tool(*validate, fail=True, error=path.name)
        assert not path.exists()

    def test_sync_and_ci_do_not_install_hooks(self):
        self.include()
        self.run_tool("prek", "uninstall")
        hook = self.project / ".git/hooks/pre-commit"
        assert not hook.exists()
        self.run_tool("task", "dev:sync")
        assert not hook.exists()
        pair = {
            "CI": "true",
            "DEVBASE_SOURCE": str(self.base),
            "DEVBASE_TASKFILE": str(self.base / "remote/taskfile.yml"),
        }
        self.run_tool("task", "--offline", "dev:sync", env=pair)
        assert not hook.exists()
        self.run_tool("task", "dev:setup")
        assert os.access(hook, os.X_OK)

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
        assert calls.read_text() == "run\nrun\n"

        self.run_tool("prek", "uninstall")
        assert previous.read_bytes() == original
        previous.rename(self.project.parent / "reviewed-hook")
        self.run_tool("task", "dev:setup")
        calls.write_text("")
        self.run_tool("git", "commit", "--allow-empty", "-qm", "test: verify single execution")
        assert calls.read_text() == "run\n"
