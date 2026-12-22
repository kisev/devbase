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
        proc = subprocess.run(args, cwd=self.root, env=self.env, capture_output=True, text=True)
        output = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode != 0, fails, f"{args}: {output}")
        return output

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "LEFTHOOK"))}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", NO_COLOR="1")
        self.config = self.root / ".devbase/config.toml"
        self.config.parent.mkdir()
        self.config.write_text(CONFIG + OPT_IN)
        self.rules = self.root / "tombi.toml"
        self.rules.write_text(RULES)
        self.manifest = self.config.with_name("manifest.json")

    def test_project_rules_control_tasks_and_staged_jobs(self) -> None:
        self.call("git", "init", "-q")
        (self.root / "taskfile.yml").write_text(
            "version: '3'\nincludes:\n  dev: {taskfile: .devbase/taskfile.yml, flatten: true}\n"
        )
        (self.root / "lefthook.yml").write_text("extends: [.devbase/lefthook.yml]\n")
        (self.root / "sample.toml").write_text('"" = [\n    1,\n    2,\n]\n')
        self.call("git", "add", "sample.toml")
        self.call(*ENGINE, "setup", "--remote")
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
        managed = self.config.with_name("taskfile.yml")
        managed.write_text("# local edit\n")
        self.assertIn("MODIFIED .devbase/taskfile.yml", self.call(*ENGINE, "check", fails=True))
        self.assertIn(
            "CONFLICT .devbase/taskfile.yml", self.call(*ENGINE, "sync", "--remote", fails=True)
        )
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
