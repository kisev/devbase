"""Project Tombi rules survive sync and govern both generated check paths."""

import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from scripts import devbase
from tests.remote_target import target_args

ROOT = Path(__file__).resolve().parents[1]
ENGINE = (sys.executable, str(ROOT / "scripts/devbase.py"), "--devbase", str(ROOT))
CONFIG = """[devbase]
profiles = ["core"]
components = ["docs.tombi"]
exclude_components = ["core.license"]

[overrides]
"""
OPT_IN = 'project_owned_configs = ["tombi.toml"]\n'
RULES = """[files]
include = ["sample.toml"]

[format.rules]
indent-width = 4

[lint.rules]
key-empty = "off"
"""


class ProjectTombiTests(unittest.TestCase):
    def call(self, *args: str, fails: bool = False) -> str:
        if (
            any(part in ("setup", "sync") for part in args)
            and "--remote" in args
            and "--expected-commit" not in args
        ):
            args = (*args, *target_args(Path(__file__).resolve().parents[1]))
        proc = subprocess.run(args, cwd=self.root, env=self.env, capture_output=True, text=True)
        output = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode != 0, fails, f"{args}: {output}")
        return output

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "LEFTHOOK"))}
        for key in ("CI", "DEVBASE_HOME", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
            self.env.pop(key, None)
        self.env.update(
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
            NO_COLOR="1",
            XDG_CACHE_HOME=self.enterContext(tempfile.TemporaryDirectory()),
            DEVBASE_SOURCE=str(ROOT),
        )
        self.config = self.root / ".devbase/config.toml"
        self.config.parent.mkdir()
        self.config.write_text(CONFIG + OPT_IN)
        self.rules = self.root / "tombi.toml"
        self.rules.write_text(RULES)
        self.manifest = self.config.with_name("manifest.json")

    def setup_checks(self) -> None:
        self.call("git", "init", "-q")
        (self.root / "taskfile.yml").write_text(
            f"version: '3'\nincludes:\n  dev:\n    taskfile: {ROOT}/remote/taskfile.yml\n    flatten: true\n"
        )
        (self.root / "lefthook.yml").write_text(devbase.render_hooks(ROOT, ["docs.tombi"]))
        self.call(*ENGINE, "setup", "--remote")

    def test_native_overrides_for_tree_and_staged_paths(self) -> None:
        rules = """[files]
exclude = [".devbase/**", "**/Cargo.toml"]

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
        self.setup_checks()
        self.env["GIT_INDEX_FILE"] = str(self.root / ".git/alternate")
        vendor = "vendor/one/two words/pyproject.toml"
        normal = "a/b/c/normal.toml"
        ignored = "server/Cargo.toml"
        bad = '""=1\n'
        jobs = (self.root / "lefthook.yml").read_text()
        hook = ("lefthook", "run", "pre-commit", "--no-auto-install", "--no-tty", "--job")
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
                for matcher in ("", "glob_matcher: doublestar\n"):
                    with self.subTest(name=name, check=check, matcher=matcher):
                        (self.root / "lefthook.yml").write_text(matcher + jobs)
                        result = self.call(*hook, job, fails=fails)
                        if fails:
                            diagnostic = (
                                "an empty key is discouraged"
                                if check == "lint"
                                else "is not formatted"
                            )
                            self.assertEqual(result.count(diagnostic), 1, result)
            self.assertEqual(path.read_text(), bad)
            if name != ignored and name != normal:
                self.call("git", "rm", "-f", name)
        self.assertEqual(self.rules.read_text(), rules)
        self.config.write_text(CONFIG.replace('"docs.tombi"', ""))
        components = devbase.effective_components(devbase.load_config(self.config))
        self.assertNotIn("tombi-", devbase.render_hooks(ROOT, components))

    def test_project_rules_control_tasks_and_staged_jobs(self) -> None:
        self.setup_checks()
        (self.root / "sample.toml").write_text('"" = [\n    1,\n    2,\n]\n')
        self.call("git", "add", "sample.toml")
        self.assertEqual(self.call(*ENGINE, "sync", "--remote").strip(), "No changes")
        self.assertEqual(self.rules.read_text(), RULES)
        self.assertNotIn("tombi.toml", json.loads(self.manifest.read_bytes())["files"])
        for check, strict in (
            ("lint", RULES.replace('"off"', '"error"')),
            ("format", RULES.replace("width = 4", "width = 2")),
        ):
            for rules in (RULES, strict):
                self.rules.write_text(rules)
                self.call(*ENGINE, "check", "--remote")
                self.call(*ENGINE, "check")
                self.call(*ENGINE, "sync")
                self.call(
                    "task", "--offline", f"dev:check-docs-tombi-{check}", fails=rules == strict
                )
                self.call(
                    "lefthook",
                    "run",
                    "pre-commit",
                    "--job",
                    f"tombi-{check}",
                    "--no-auto-install",
                    "--no-tty",
                    fails=rules == strict,
                )
        gates = self.config.with_name("gates.toml")
        gates.write_text(gates.read_text().replace("docs.tombi-format", "docs.unknown"))
        for flags in ([], ["--remote"]):
            self.assertIn("docs.tombi-format", self.call(*ENGINE, "check", *flags, fails=True))

    def test_release_unchanged_file_without_overwrite(self) -> None:
        self.rules.unlink()
        self.config.write_text(CONFIG)
        self.call(*ENGINE, "setup", "--remote")
        before = self.rules.read_bytes()
        self.config.write_text(CONFIG + OPT_IN)
        self.assertIn("RELEASE tombi.toml", self.call(*ENGINE, "sync", "--remote"))
        self.assertEqual(self.rules.read_bytes(), before)
        self.assertNotIn("tombi.toml", json.loads(self.manifest.read_bytes())["files"])
        self.call(*ENGINE, "check")

    def test_handoff_and_reclaim(self) -> None:
        self.rules.unlink()
        self.config.write_text(CONFIG)
        self.call(*ENGINE, "setup", "--remote")
        self.assertIn("tombi.toml", json.loads(self.manifest.read_bytes())["files"])
        self.config.write_text(CONFIG + "project_owned_configs = []\n")
        self.call(*ENGINE, "check", "--remote")
        self.config.write_text(CONFIG + OPT_IN)
        before = self.manifest.read_bytes()
        self.assertIn("RELEASE tombi.toml", self.call(*ENGINE, "sync", "--remote", "--dry-run"))
        self.rules.write_text(RULES)
        self.call(*ENGINE, "check", "--remote", fails=True)
        self.call(*ENGINE, "check", fails=True)
        self.call(*ENGINE, "sync", fails=True)
        managed = self.root / ".editorconfig"
        managed.write_text("# local edit\n")
        self.assertIn("MODIFIED .editorconfig", self.call(*ENGINE, "check", fails=True))
        self.assertIn("CONFLICT .editorconfig", self.call(*ENGINE, "sync", "--remote", fails=True))
        self.assertEqual(before, self.manifest.read_bytes())
        self.assertIn(
            "RELEASE tombi.toml", self.call(*ENGINE, "sync", "--remote", "--resolve", "overwrite")
        )
        self.assertEqual(self.rules.read_text(), RULES)
        self.assertEqual(self.call(*ENGINE, "sync", "--remote").strip(), "No changes")
        self.call(*ENGINE, "check", "--remote")
        self.config.write_text(CONFIG)
        self.assertIn("CONFLICT tombi.toml", self.call(*ENGINE, "sync", "--remote", fails=True))
        self.assertEqual(self.rules.read_text(), RULES)

    def test_invalid_ownership(self) -> None:
        cfg = devbase.load_config(self.config)
        self.assertEqual(
            tomllib.loads(devbase.dump_config(cfg))["overrides"]["project_owned_configs"],
            ["tombi.toml"],
        )
        for text in (
            OPT_IN.replace("tombi.toml", ".devbase/devbase.py"),
            "project_owned_configs = true",
        ):
            self.config.write_text(CONFIG + text)
            self.assertIn(
                "project_owned_configs", self.call(*ENGINE, "sync", "--remote", fails=True)
            )
        self.config.write_text(CONFIG.replace('"docs.tombi"', "") + OPT_IN)
        self.assertIn("requires docs.tombi", self.call(*ENGINE, "sync", "--remote", fails=True))
        self.config.write_text(CONFIG + OPT_IN)
        self.rules.unlink()
        for kind in ("missing", "directory", "symlink"):
            if kind == "directory":
                self.rules.mkdir()
            if kind == "symlink":
                self.rules.rmdir()
                self.rules.symlink_to(self.config)
            for args in (
                ("setup", "--remote"),
                ("sync", "--remote"),
                ("check",),
                ("check", "--remote"),
            ):
                self.assertIn("regular file: tombi.toml", self.call(*ENGINE, *args, fails=True))
            self.assertEqual(list(self.config.parent.iterdir()), [self.config])
