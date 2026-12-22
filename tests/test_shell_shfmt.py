"""Offline shell format checks with real Git, Task, Lefthook and shfmt."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = (sys.executable, ".devbase/devbase.py", "check-shfmt")
TASK = ("task", "--offline", "dev:check-shell-shfmt")
HOOK = ("lefthook", "run", "pre-commit", "--job", "shfmt", "--no-auto-install", "--no-tty")
DEEP = "a/b/c/two words.sh"
GOOD = "if true; then\n    echo ok\nfi\n"
BAD = GOOD.replace("    ", "  ")
EDITOR = "root = true\n[*.sh]\nindent_style = space\nindent_size = 4\n"
CONFIG = """[devbase]
profiles = ["core"]
components = ["shell.shfmt"]
exclude_components = ["core.editorconfig", "core.license"]
[overrides]
exclude = ["**/generated/*.sh"]
[overrides.paths]
shfmt = ["vendor/**"]
"""


class ShfmtTests(unittest.TestCase):
    def put(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def call(self, *args: str, fails: bool = False) -> str:
        proc = subprocess.run(args, cwd=self.root, env=self.env, capture_output=True, text=True)
        output = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode != 0, fails, f"{args}: {output}")
        return output

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "LEFTHOOK"))}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", NO_COLOR="1")
        self.call("git", "init", "-q")
        self.call("git", "config", "user.name", "Fixture")
        self.call("git", "config", "user.email", "fixture@example.org")
        self.call("git", "commit", "-qm", "test: initialize fixture", "--allow-empty")
        self.put(".devbase/config.toml", CONFIG)
        self.put(".editorconfig", EDITOR)
        self.put(
            "taskfile.yml",
            "version: '3'\nincludes:\n  dev: {taskfile: .devbase/taskfile.yml, flatten: true}\n",
        )
        source = (sys.executable, str(ROOT / "scripts/devbase.py"))
        self.call(*source, "setup", "--remote", "--devbase", str(ROOT))
        repeat = self.call(*source, "sync", "--remote", "--devbase", str(ROOT))
        self.assertEqual(repeat.strip(), "No changes")
        self.assertEqual((self.root / ".editorconfig").read_text(), EDITOR)
        self.env["GIT_INDEX_FILE"] = str(self.root / ".git/alternate")

    def test_tree_and_explicit(self) -> None:
        paths = ["root.sh", DEEP, "-name.sh"]
        for path in paths:
            self.put(path, GOOD)
        self.call("git", "add", "--", *paths)
        self.call(*TASK)
        ignored = [
            "vendor/a.sh",
            "x/generated/b.sh",
            "generated/c.sh",
            ".agents/a.sh",
            ".devbase/q.sh",
            "notes.txt",
        ]
        for path in [*ignored, ".venv/script.sh", "node_modules/a.sh"]:
            self.put(path, BAD)
        self.call("git", "add", *ignored)
        self.call(*TASK)
        self.put(DEEP, BAD)
        self.call(*ENGINE, "--", "root.sh", *ignored, ".venv/script.sh")
        self.assertEqual(self.call(*ENGINE, "--", DEEP, DEEP, fails=True).count("+    echo ok"), 1)
        self.assertIn(DEEP, self.call(*TASK, fails=True))
        self.call(*ENGINE, "--", "../escape.sh", fails=True)
        self.call(*ENGINE, "--", "/absolute.sh", fails=True)
        self.call(*ENGINE, "--staged")
        self.call("git", "add", DEEP)
        self.call(*ENGINE, "--staged", "--", *ignored)
        self.call(*ENGINE, "--staged", "--", DEEP, fails=True)

    def test_partial_staging(self) -> None:
        for remote in (True, False):
            for matcher in ("", "glob_matcher: doublestar\n"):
                config = (
                    (ROOT / "remote/lefthook.yml").read_text()
                    if remote
                    else "extends: [.devbase/lefthook.yml]\n"
                )
                self.put("lefthook.yml", matcher + config)
                for path in ("root.sh", DEEP):
                    with self.subTest(remote=remote, matcher=matcher, path=path):
                        for index, disk in [(BAD, GOOD), (GOOD, BAD)]:
                            self.put(path, index)
                            self.call("git", "add", path)
                            self.put(path, disk)
                            self.call(*ENGINE, "--staged", fails=index == BAD)
                            result = self.call(*HOOK, fails=index == BAD)
                            self.assertEqual(result.count("+    echo ok"), int(index == BAD))
                            self.assertEqual(self.call("git", "show", ":" + path), index)
                            self.assertEqual((self.root / path).read_text(), disk)
                        self.put(path, GOOD)
        self.env.pop("GIT_INDEX_FILE")
        self.assertEqual(self.call("git", "ls-files"), "")

    def test_empty_and_renamed(self) -> None:
        self.put("old.sh", BAD)
        self.call("git", "add", "old.sh")
        self.call("git", "commit", "-qm", "test: add script")
        self.call("git", "mv", "old.sh", "renamed.sh")
        self.assertIn("renamed.sh", self.call(*ENGINE, "--staged", fails=True))
        self.call("git", "rm", "-f", "renamed.sh")
        self.put("vendor/bad.sh", BAD)
        (self.root / "link.sh").symlink_to("vendor/bad.sh")
        self.call("git", "add", "vendor/bad.sh", "link.sh")
        for config in [
            (ROOT / "remote/lefthook.yml").read_text(),
            "extends: [.devbase/lefthook.yml]\n",
        ]:
            self.put("lefthook.yml", config)
            self.call(*HOOK)
        self.call(*TASK)
        self.env["GIT_INDEX_FILE"] = str(self.root / "vendor/bad.sh")
        self.call(*ENGINE, "--staged", fails=True)

    def test_no_tool_when_excluded_and_no_fallback_on_error(self) -> None:
        self.put("vendor/bad.sh", BAD)
        self.call("git", "add", "vendor/bad.sh")
        self.put("bin/shfmt", "#!/bin/sh\necho invoked >> calls\nexit 7\n")
        (self.root / "bin/shfmt").chmod(0o755)
        self.env.update(PATH=str(self.root / "bin") + os.pathsep + self.env["PATH"], COLUMNS="36")
        self.put("lefthook.yml", (ROOT / "remote/lefthook.yml").read_text())
        self.call(*HOOK)
        self.call(*TASK)
        self.assertFalse((self.root / "calls").exists())
        self.put(DEEP, GOOD)
        self.call("git", "add", DEEP)
        self.call(*HOOK, fails=True)
        self.assertEqual((self.root / "calls").read_text(), "invoked\n")
        self.put(".devbase/config.toml", CONFIG.replace("vendor/**", "../vendor/**"))
        self.call(*HOOK, fails=True)
        self.assertEqual((self.root / "calls").read_text(), "invoked\n")

    def test_legacy_remote_and_selection(self) -> None:
        self.put(
            "lefthook.yml",
            "glob_matcher: doublestar\n" + (ROOT / "remote/lefthook.yml").read_text(),
        )
        self.put(DEEP, BAD)
        self.call("git", "add", DEEP)
        self.put(".devbase/config.toml", CONFIG.replace('["shell.shfmt"]', "[]"))
        self.call(*HOOK)
        self.put(".devbase/config.toml", CONFIG)
        # Model only the previous engine's two public operations used by this job.
        self.put(
            ".devbase/devbase.py",
            """import sys
if sys.argv[1:] == ["--help"]:
    print("{sync,check,component-enabled}")
elif sys.argv[1:] != ["component-enabled", "shell.shfmt"]:
    sys.exit(2)
""",
        )
        self.assertEqual(self.call(*HOOK, fails=True).count("+    echo ok"), 1)
