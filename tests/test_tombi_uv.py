"""Use real offline Tombi and the installed Git entrypoint with private caches."""

import os
import shlex
import shutil
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts import devbase, tombi_uv
from tests import test_remote_includes as fixtures

ROOT = Path(__file__).resolve().parents[1]
PY = "pyproject.toml"
NESTED = "vendor/with space/pyproject.toml"
GOOD = "[tool.uv]\npackage = false\n"
BAD = GOOD.replace("false", '"invalid"')
RULES = """[files]
include = ["**/*.toml"]
exclude = ["ignored/**"]

[[overrides]]
files.include = ["vendor/**/pyproject.toml"]
format.enabled = false

[[overrides]]
files.include = ["fmt/**/pyproject.toml"]
lint.enabled = false
"""
TREE = ("task", "--offline", "dev:check-docs-tombi-lint")
HOOK = ("git", "hook", "run", "pre-commit")


class TestSchema:
    def test_directives_are_comments(self):
        for value in (b'"#:schema file"', b"'''a\n#:schema test\n'''", b'"""a\n# tombi: x\n"""'):
            text = b"description = " + value
            assert not tombi_uv.has_directive(text)
            assert tombi_uv.has_directive(text + b"\n  #:schema ./other.json")

    def test_exact_paths_and_round_trip(self, subtests):
        config = {"devbase": {"components": ["docs.tombi"]}, "overrides": {}}
        for paths in ([], [PY, NESTED]):
            root = {
                "vars": {
                    "DEVBASE_COMPONENTS": ["docs.tombi"],
                    "DEVBASE_OVERRIDES": {"map": {"tombi_uv": paths}},
                }
            }
            assert devbase.taskfile_config(root)["overrides"].get("tombi_uv", []) == paths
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
            with subtests.test(invalid=invalid), pytest.raises(devbase.DevbaseError):
                devbase.validate_config(config)
        config["overrides"]["tombi_uv"] = [PY]
        config["devbase"]["components"] = []
        with pytest.raises(devbase.DevbaseError, match=r"requires docs.tombi"):
            devbase.validate_config(config)

    def test_pin_and_inputs(self, tmp_path):
        config = devbase.taskfile_config(
            {
                "vars": {
                    "DEVBASE_COMPONENTS": ["docs.tombi"],
                    "DEVBASE_OVERRIDES": {"map": {"tombi_uv": [PY]}},
                }
            }
        )
        source = tmp_path
        for name in ("core/tools.toml", devbase.UV_SCHEMA, devbase.UV_LICENSE):
            (source / name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / name, source / name)
        inputs = devbase.runtime_inputs(source)
        assert devbase.UV_SCHEMA in inputs
        for name in (devbase.UV_LICENSE, devbase.UV_SCHEMA, "core/tools.toml"):
            path = source / name
            path.write_text('[tools]\nuv = "changed"\n')
            with pytest.raises(devbase.DevbaseError, match="tombi_uv"):
                devbase.build_desired(tmp_path, source, config, None)
            shutil.copyfile(ROOT / name, path)

    def test_native_filters_and_directives(self, tmp_path):
        root = tmp_path.resolve()
        (root / "tombi.toml").write_text(RULES)
        for name in ("ignored/" + PY, "fmt/sub/" + PY, NESTED):
            path = root / name
            path.parent.mkdir(parents=True)
            path.write_text(BAD)
            assert tombi_uv.run(root, [name]) == int(name == NESTED)
        (root / "tombi.toml").write_text('[files]\ninclude = ["else.toml"]\n')
        assert tombi_uv.run(root, [NESTED]) == 0
        (root / "tombi.toml").write_text(RULES)
        with patch("scripts.tombi_uv.subprocess.run") as launch:
            assert tombi_uv.run(root, []) == 0
            launch.assert_not_called()
        for text in (
            "#:schema ./other.json\n" + GOOD,
            "  #:schema https://example.invalid/other\n" + BAD,
            "# tombi: lint.disabled = true\n" + GOOD,
            'tool = { uv = { package = "bad" } }\n',
            'tool.uv.package = "bad"\n',
        ):
            (root / PY).write_text(text)
            assert tombi_uv.run(root, [PY]) != 0
        (root / PY).unlink()
        (root / "link").symlink_to(root / "vendor/with space")
        for path in (root / PY, root / "link" / PY):
            with pytest.raises(ValueError):
                tombi_uv.run(root, [str(path.relative_to(root))])


class TestTombiConsumer(fixtures.GitConsumerFixture):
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
        for name in (PY, NESTED, "fmt/sub/" + PY):
            p = self.project / name
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_text(GOOD)
        self.include(
            components=["docs.tombi"],
            exclude=["core.license", "core.license-policy", "core.prek"],
            extra="""tasks:
  fast:
    cmds:
      - task: dev:check
      - task: dev:check-docs-tombi-lint
      - task: dev:check-docs-tombi-format
  pre-push:
    cmds:
      - task: fast
  full:
    cmds:
      - task: fast
""",
            overrides={
                "project_owned_configs": ["tombi.toml"],
                "tombi_uv": [PY, NESTED, "fmt/sub/" + PY] if enabled else [],
            },
        )
        self.env["GIT_ALLOW_PROTOCOL"] = "none"
        return self.runtime_path()

    def test_default_keeps_only_the_base_checks(self):
        self.prepare(False)
        log = self.trace_tombi()
        self.run_tool("git", "add", PY)
        self.run_tool(*TREE)
        self.run_tool(*HOOK)
        assert sorted(log.read_text().splitlines()) == sorted(
            ["lint --offline .", f"lint --offline {PY}", f"format --check --offline {PY}"]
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
        assert len(calls) == 4
        assert sum("--no-cache" in line for line in calls) == 1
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
        assert "--no-cache" not in log.read_text()
        other.write_text(BAD.replace(" = ", "="))
        self.run_tool(*HOOK)
        self.run_tool("git", "add", str(other))
        self.run_tool(*HOOK, fail=True)
        other.write_text(GOOD)
        self.run_tool("git", "add", str(other))
        assert (self.project / "tombi.toml").read_text() == RULES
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
            assert path.read_bytes() == data
