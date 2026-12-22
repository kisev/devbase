"""Exercise the native Lefthook 2.3.3 cache and the installed Git entrypoint."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import devbase_hooks

ROOT = Path(__file__).resolve().parents[1]
ENTRY = (
    (ROOT / "templates/bootstrap/_common/lefthook.yml.tmpl")
    .read_text()
    .replace("@@PROJECT_NAME@@", "fixture")
)


class RuntimeHooks(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.project = self.home / "project"
        self.project.mkdir()
        self.trace = self.home / "trace"
        self.enterContext(
            patch.dict(
                os.environ,
                dict(
                    PATH=os.environ["PATH"],
                    HOME=str(self.home),
                    XDG_CACHE_HOME=str(self.home / "cache"),
                    GIT_ALLOW_PROTOCOL="none",
                    GIT_CONFIG_NOSYSTEM="1",
                    GIT_TRACE=str(self.trace),
                    GIT_AUTHOR_NAME="Fixture",
                    GIT_COMMITTER_NAME="Fixture",
                    GIT_AUTHOR_EMAIL="fixture@example.org",
                    GIT_COMMITTER_EMAIL="fixture@example.org",
                ),
                clear=True,
            )
        )
        self.call("git", "init", "-qb", "main")
        self.entry = self.project / "lefthook.yml"
        self.entry.write_text(ENTRY)
        self.hook = self.project / ".git/hooks/pre-commit"
        self.launcher = self.project / ".git/info/lefthook-remotes/devbase-main/remote/lefthook.yml"

    def call(self, *args: str, fail: bool = False, cwd: Path | None = None) -> str:
        result = subprocess.run(
            args, cwd=cwd or self.project, capture_output=True, text=True, timeout=30
        )
        output = result.stdout + result.stderr
        self.assertEqual(bool(result.returncode), fail, f"{args}: {output}")
        return output

    def tearDown(self) -> None:
        self.assertNotRegex(self.trace.read_text(), r"git (clone|fetch|ls-remote|remote-https)\b")

    def install(self, ref: str = "main") -> None:
        self.assertEqual(devbase_hooks.run("install", self.project, ROOT, ref, ""), 0)

    def test_native_cache_and_git_hook(self) -> None:
        other = self.hook.with_name("pre-push")
        other.write_text("project")
        for ref in ("main", "1.2.3", "a" * 40, "b" * 64):
            with self.subTest(ref=ref):
                self.entry.write_text(ENTRY.replace("ref: main", f"ref: {ref}"))
                self.install(ref)
                self.install(ref)
                path = Path(str(self.launcher).replace("devbase-main", "devbase-" + ref))
                self.assertEqual(path.read_bytes(), (ROOT / devbase_hooks.REMOTE).read_bytes())
                self.assertFalse((path.parents[1] / ".git").exists())
                self.assertTrue(os.access(self.hook, os.X_OK))
                self.assertEqual(other.read_text(), "project")
                self.assertIn("exec task --offline dev:hook", self.hook.read_text())

    def test_install_protects_project_paths(self) -> None:
        self.hook.write_text("project")
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(self.hook.read_text(), "project")
        self.assertFalse(self.launcher.exists())
        self.hook.unlink()
        self.call("git", "config", "core.hooksPath", str(self.home / "shared"))
        with self.assertRaises(ValueError):
            self.install()
        self.assertFalse((self.home / "shared").exists())
        self.call("git", "config", "--unset", "core.hooksPath")
        self.launcher.parents[2].symlink_to(self.home)
        with self.assertRaises(ValueError):
            self.install()
        self.launcher.parents[2].unlink()
        checkout = self.launcher.parents[1] / ".git"
        checkout.mkdir(parents=True)
        with self.assertRaises(ValueError):
            self.install()
        self.assertFalse(self.launcher.exists())
        self.assertFalse(self.hook.exists())

    def test_guard_and_remote_must_resolve_once(self) -> None:
        for invalid in (
            ENTRY.replace("true", "false"),
            ENTRY.replace("dev:hook-check", "dev:gates"),
            ENTRY.replace("main", "release"),
            ENTRY + "    - name: devbase-staged\n      skip: true\n      run: echo duplicate\n",
            ENTRY + "  skip: true\n",
        ):
            with self.subTest(entry=invalid), self.assertRaises(ValueError):
                self.entry.write_text(invalid)
                self.install()
        self.assertFalse(self.hook.exists())

    def setup_consumer(self, component: str = "shell.shfmt") -> Path:
        upstream = self.home / "upstream"
        for name in ("remote", "scripts", "core", "templates/hooks", "stacks", "packs/licenses"):
            shutil.copytree(
                ROOT / name, upstream / name, ignore=shutil.ignore_patterns("__pycache__")
            )
        self.call("git", "init", "-qb", "main", cwd=upstream)
        self.call("git", "add", ".", cwd=upstream)
        self.call("git", "commit", "-qm", "test: create source", cwd=upstream)
        (self.project / "taskfile.yml").write_text(
            "version: '3'\nincludes:\n  devbase:\n"
            "    taskfile: https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\n"
            "    flatten: true\n"
        )
        self.entry.write_text(ENTRY + "    - name: project\n      run: echo project >> calls\n")
        state = self.project / ".devbase"
        state.mkdir()
        (state / "config.toml").write_text(
            f'[devbase]\ncomponents = ["{component}"]\n'
            'exclude_components = ["core.lefthook", "core.license"]\n'
        )
        with patch.dict(
            os.environ,
            GIT_ALLOW_PROTOCOL="file",
            GIT_CONFIG_COUNT="1",
            GIT_CONFIG_KEY_0=f"url.{upstream.as_uri()}.insteadOf",
            GIT_CONFIG_VALUE_0=devbase_hooks.URL,
        ):
            self.call("task", "-y", "dev:setup")
        self.trace.write_text("")
        manifest = json.loads((state / "manifest.json").read_bytes())
        return (
            self.home
            / "cache/devbase"
            / manifest["base_source"]["commit"]
            / manifest["runtime_sha256"]
        )

    def test_linked_worktree_empty_commit_and_direct_guard(self) -> None:
        runtime = self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: create project")
        self.assertEqual((self.project / "calls").read_text(), "project\n")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        commit = ("git", "commit", "--allow-empty", "-qm", "test: empty")
        self.call(*commit, cwd=linked)
        self.launcher.unlink()
        self.assertIn("dev:setup", self.call(*commit, cwd=linked, fail=True))
        (linked / "sample").write_text("staged")
        self.call("git", "add", "sample", cwd=linked)
        self.call("lefthook", "run", "pre-commit", cwd=linked, fail=True)
        self.launcher.write_text("pre-commit:\n  jobs:\n    - run: touch unexpected\n")
        self.call("git", "hook", "run", "pre-commit", cwd=linked, fail=True)
        self.assertFalse((linked / "unexpected").exists())
        with self.assertRaises(ValueError):
            self.install()
        self.launcher.unlink()
        self.launcher.symlink_to(runtime / devbase_hooks.REMOTE)
        self.call(*commit, fail=True)
        self.launcher.unlink()
        self.install()
        shutil.rmtree(runtime)
        self.call(*commit, fail=True)

    def test_bound_git_index_and_cold_task_cache(self) -> None:
        self.setup_consumer()
        (self.project / "lefthook-local.yml").write_text(
            "pre-commit:\n  jobs:\n    - name: personal\n      run: echo local >> local-calls\n"
        )
        git = self.project / ".git"
        os.environ.update(
            GIT_DIR=str(git),
            GIT_WORK_TREE=str(self.project),
            GIT_COMMON_DIR=str(git),
            GIT_INDEX_FILE=str(git / "alternate"),
            GIT_OBJECT_DIRECTORY=str(git / "objects"),
        )
        hook = ("git", "hook", "run", "pre-commit")
        path = self.project / "test file.sh"
        path.write_text("echo  test\n")
        self.call("git", "add", path.name)
        path.write_text("echo test\n")
        with patch.dict(os.environ, LEFTHOOK_EXCLUDE="shfmt"):
            self.assertIn("echo test", self.call(*hook, fail=True))
        with patch.dict(os.environ, LEFTHOOK_EXCLUDE="devbase-staged"):
            self.assertIn("Do not exclude", self.call(*hook, fail=True))
        self.call("git", "add", path.name)
        self.call(*hook)
        self.assertEqual((self.project / "calls").read_text(), "project\nproject\n")
        self.assertEqual((self.project / "local-calls").read_text(), "local\nlocal\n")
        config = self.project / ".devbase/config.toml"
        original = config.read_bytes()
        config.write_text("[invalid")
        self.call(*hook, fail=True)
        config.write_bytes(original)
        os.environ["TASK_REMOTE_CACHE_DIR"] = str(self.home / "cold")
        self.call(*hook, fail=True)

    def test_locked_tombi_jobs_after_main_advances(self) -> None:
        self.setup_consumer("docs.tombi")
        upstream = self.home / "upstream"
        (upstream / "templates/hooks/docs.tombi.yml").write_text("invalid\n")
        self.call("git", "commit", "-qam", "test: advance main", cwd=upstream)
        path = self.project / "nested/two words/example.toml"
        path.parent.mkdir(parents=True)
        path.write_text("answer=42\n")
        self.call("git", "add", str(path))
        original = self.entry.read_text()
        for matcher in ("", "glob_matcher: doublestar\n"):
            self.entry.write_text(matcher + original)
            self.call("git", "add", "lefthook.yml")
            output = self.call("git", "hook", "run", "pre-commit", fail=True)
            self.assertEqual(output.count("is not formatted"), 1, output)
