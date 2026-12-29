"""Use real offline Tombi and the installed Git entrypoint with private caches."""

import json
import os
import shlex
import shutil
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import devbase, tombi_uv
from tests import test_remote_includes as fixtures

ROOT = Path(__file__).resolve().parents[1]
PY = "pyproject.toml"
NESTED = "vendor/with space/pyproject.toml"
GOOD = "[tool.uv]\npackage = false\n"
BAD = GOOD.replace("false", '"invalid"')
RULES = """[files]
include = ["**/*.toml"]
exclude = [".devbase/**", "ignored/**"]

[[overrides]]
files.include = ["vendor/**/pyproject.toml"]
format.enabled = false

[[overrides]]
files.include = ["fmt/**/pyproject.toml"]
lint.enabled = false
"""
TREE = ("task", "--offline", "dev:check-docs-tombi-lint")
HOOK = ("git", "hook", "run", "pre-commit")


class SchemaTests(unittest.TestCase):
    def test_directives_are_comments(self):
        for value in (b'"#:schema file"', b"'''a\n#:schema test\n'''", b'"""a\n# tombi: x\n"""'):
            text = b"description = " + value
            self.assertFalse(tombi_uv.has_directive(text))
            self.assertTrue(tombi_uv.has_directive(text + b"\n  #:schema ./other.json"))

    def test_exact_paths_and_round_trip(self):
        config = {"devbase": {"components": ["docs.tombi"]}, "overrides": {}}
        original = devbase.dump_config(config)
        for paths in ([], [PY, NESTED]):
            config["overrides"]["tombi_uv"] = paths
            text = devbase.dump_config(devbase.validate_config(config))
            self.assertEqual(tomllib.loads(text)["overrides"].get("tombi_uv", []), paths)
            self.assertEqual(text == original, not paths)
        for invalid in (
            PY,
            [1],
            [PY, PY],
            ["*.toml"],
            ["uv.toml"],
            ["./" + PY],
            ["a//" + PY],
            ["../" + PY],
            ["/" + PY],
            ["**/" + PY],
            ["a\\b/" + PY],
            ["a\n/" + PY],
        ):
            config["overrides"]["tombi_uv"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(devbase.DevbaseError):
                devbase.validate_config(config)
        config["overrides"]["tombi_uv"] = [PY]
        config["devbase"]["components"] = []
        with self.assertRaisesRegex(devbase.DevbaseError, "requires docs.tombi"):
            devbase.validate_config(config)

    def test_pin_and_inputs(self):
        config = {"overrides": {"tombi_uv": [PY]}}
        source = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name in ("core/tools.toml", devbase.UV_SCHEMA, devbase.UV_LICENSE):
            (source / name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / name, source / name)
        inputs = devbase.runtime_inputs(source, {}, ["docs.tombi"], config)
        self.assertIn(devbase.UV_SCHEMA, inputs)
        self.assertNotIn(devbase.UV_SCHEMA, devbase.runtime_inputs(source, {}, ["docs.tombi"]))
        for name in (devbase.UV_LICENSE, devbase.UV_SCHEMA, "core/tools.toml"):
            path = source / name
            path.write_text('[tools]\nuv = "changed"\n')
            with self.assertRaisesRegex(devbase.DevbaseError, "tombi_uv"):
                devbase.runtime_inputs(source, {}, ["docs.tombi"], config)
            shutil.copyfile(ROOT / name, path)

    def test_native_filters_and_directives(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (root / "tombi.toml").write_text(RULES)
        for name in ("ignored/" + PY, "fmt/sub/" + PY, NESTED):
            path = root / name
            path.parent.mkdir(parents=True)
            path.write_text(BAD)
            self.assertEqual(tombi_uv.run(root, [name]), int(name == NESTED))
        (root / "tombi.toml").write_text('[files]\ninclude = ["else.toml"]\n')
        self.assertEqual(tombi_uv.run(root, [NESTED]), 0)
        (root / "tombi.toml").write_text(RULES)
        with patch("scripts.tombi_uv.subprocess.run") as launch:
            self.assertEqual(tombi_uv.run(root, []), 0)
            launch.assert_not_called()
        for text in (
            "#:schema ./other.json\n" + GOOD,
            "  #:schema https://example.invalid/other\n" + BAD,
            "# tombi: lint.disabled = true\n" + GOOD,
            'tool = { uv = { package = "bad" } }\n',
            'tool.uv.package = "bad"\n',
        ):
            (root / PY).write_text(text)
            self.assertNotEqual(tombi_uv.run(root, [PY]), 0)
        (root / PY).unlink()
        (root / "link").symlink_to(root / "vendor/with space")
        for path in (root / PY, root / "link" / PY):
            with self.assertRaises(ValueError):
                tombi_uv.run(root, [str(path.relative_to(root))])


class TombiConsumer(fixtures.GitConsumerFixture):
    def trace_tombi(self):
        executable = shutil.which("tombi")
        assert executable
        directory = self.project.parent / "bin"
        directory.mkdir()
        proxy = directory / "tombi"
        log = self.project.parent / "invocations"
        proxy.write_text(
            f'#!/bin/sh\necho "$*" >> {shlex.quote(str(log))}\n'
            f'exec {shlex.quote(executable)} "$@"\n'
        )
        proxy.chmod(0o700)
        self.env["PATH"] = str(directory) + os.pathsep + self.env["PATH"]
        return log

    def prepare(self, enabled):
        rules = self.project / "tombi.toml"
        rules.write_text(RULES)
        config = self.project / ".devbase/config.toml"
        config.parent.mkdir()
        config.write_text(
            '[devbase]\ncomponents = ["docs.tombi"]\n'
            'exclude_components = ["core.license", "core.prek"]\n'
            '[overrides]\nproject_owned_configs = ["tombi.toml"]\n'
            + (f'tombi_uv = ["{PY}", "{NESTED}", "fmt/sub/{PY}"]\n' if enabled else "")
        )
        for name in (PY, NESTED, "fmt/sub/" + PY):
            p = self.project / name
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_text(GOOD)
        self.include()
        self.env["GIT_ALLOW_PROTOCOL"] = "none"
        manifest = json.loads((self.project / ".devbase/manifest.json").read_text())
        runtime = (
            Path(self.env["XDG_CACHE_HOME"]) / "devbase" / self.main / manifest["runtime_sha256"]
        )
        self.assertEqual((runtime / devbase.UV_SCHEMA).exists(), enabled)
        return runtime

    def test_default_keeps_only_the_base_checks(self):
        self.prepare(False)
        log = self.trace_tombi()
        self.run_tool("git", "add", PY)
        self.run_tool(*TREE)
        self.run_tool(*HOOK)
        self.assertCountEqual(
            log.read_text().splitlines(),
            ["lint --offline .", f"lint --offline {PY}", f"format --check --offline {PY}"],
        )

    def test_installed_hook_and_tree(self):
        runtime = self.prepare(True)
        log = self.trace_tombi()
        self.env["GIT_INDEX_FILE"] = str(self.project / ".git/alternate")
        self.run_tool("git", "add", NESTED)
        root = self.project / PY
        nested = self.project / NESTED
        self.run_tool(*TREE)
        self.run_tool(*HOOK)
        calls = log.read_text().splitlines()
        self.assertEqual(len(calls), 4)
        self.assertEqual(sum("--no-cache" in line for line in calls), 1)
        root.write_text(BAD)
        self.run_tool(*TREE, fail=True)
        self.run_tool(*HOOK)
        root.write_text(GOOD)
        nested.write_text(BAD.replace(" = ", "="))
        self.run_tool(*HOOK)
        self.run_tool(*TREE, fail=True)
        self.run_tool("git", "add", NESTED)
        # Only the optional schema rejects this value. Native formatting is off here.
        self.run_tool(*HOOK)
        for tier in ("fast", "full"):
            self.run_tool(
                "task", "--offline", tier, fail=True, error="expected a value of type Boolean"
            )
        nested.write_text(GOOD.replace(" = ", "="))
        self.run_tool(*HOOK)
        self.run_tool(*TREE)
        self.run_tool("git", "add", NESTED)
        other = self.project / "fmt/sub/pyproject.toml"
        other.write_text(BAD)
        self.run_tool("git", "add", str(other))
        log.write_text("")
        self.run_tool(*HOOK)
        self.assertNotIn("--no-cache", log.read_text())
        other.write_text(BAD.replace(" = ", "="))
        self.run_tool(*HOOK)
        self.run_tool("git", "add", str(other))
        self.run_tool(*HOOK, fail=True)
        other.write_text(GOOD)
        self.run_tool("git", "add", str(other))
        self.assertEqual((self.project / "tombi.toml").read_text(), RULES)
        schema = runtime / devbase.UV_SCHEMA
        schema.write_text("{}")
        self.run_tool(*TREE, fail=True, error="invalid DevBase runtime")
        schema.unlink()
        self.run_tool(*HOOK)

    def test_ambient_cache(self):
        self.prepare(True)
        cache = self.project.parent / "ambient"
        self.env["TOMBI_CACHE_HOME"] = str(cache)
        path = cache / "https/www.schemastore.org/uv.json"
        path.parent.mkdir(parents=True)
        for data in (b"{", b'{"type":"object","additionalProperties":true}'):
            path.write_bytes(data)
            (self.project / PY).write_text(GOOD)
            self.run_tool(*TREE)
            (self.project / PY).write_text(BAD)
            self.run_tool(*TREE, fail=True)
            self.assertEqual(path.read_bytes(), data)
