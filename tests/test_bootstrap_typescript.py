"""Offline contract tests for the TypeScript bootstrap template and agent rules."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

import pytest

from scripts import devbase
from tests.bootstrap_checks import (
    assert_commit_rule,
    assert_no_secrets,
    assert_yaml_structure,
    combined,
    expand_tasks,
    offline_env,
    run_command,
    snapshot_tree,
    task_block,
    task_calls,
)
from tests.remote_target import target_args

REPO = Path(__file__).resolve().parents[1]
BOOTSTRAP_SCRIPT = REPO / "scripts" / "bootstrap.py"
DEVBASE_SCRIPT = REPO / "scripts" / "devbase.py"
TEMPLATE_ROOT = REPO / "templates" / "bootstrap" / "typescript"
COMMON_ROOT = REPO / "templates" / "bootstrap" / "_common"
TYPESCRIPT_AGENT = REPO / "templates" / "agents" / "typescript.md"
CORE_AGENT = REPO / "templates" / "agents" / "core.md"
TOOLS_FILE = REPO / "core" / "tools.toml"

CANONICAL_TOOLS = tomllib.loads(TOOLS_FILE.read_text(encoding="utf-8"))
PROFILE_TOOLS = CANONICAL_TOOLS["profile_tools"]
TOOL_VERSIONS = CANONICAL_TOOLS["tools"]

TEMPLATE_FILES = {
    ".devbase/config.toml.tmpl",
    ".devbase/gates.toml.tmpl",
    ".gitignore",
    "README.md.tmpl",
    "mise.toml.tmpl",
    "package.json.tmpl",
    "src/index.ts.tmpl",
    "taskfile.yml.tmpl",
    "tests/index.test.ts.tmpl",
    "tsconfig.json.tmpl",
}
EXPECTED_RENDERED_FILES = {
    ".devbase/config.toml",
    ".devbase/gates.toml",
    ".github/workflows/ci.yml",
    ".gitignore",
    "AGENTS.md",
    "CHANGELOG.md",
    "README.md",
    "changelog/en.md",
    "changelog/ru.md",
    "docs/en/README.md",
    "docs/ru/README.md",
    "mise.toml",
    "package.json",
    "src/index.ts",
    "taskfile.yml",
    "tests/index.test.ts",
    "tsconfig.json",
}
FORBIDDEN_TEMPLATE_ARTIFACTS = (
    "bun.lock",
    "bun.lockb",
    "package-lock.json",
    "node_modules",
    "AGENTS.md",
)
EXPECTED_SCRIPTS = {
    "build": "tsc -p tsconfig.json",
    "check": "npm run lint && npm run format:check && npm run typecheck && npm test",
    "format": "oxfmt .",
    "format:check": "oxfmt --check .",
    "lint": "oxlint .",
    "test": "vitest run",
    "typecheck": "tsc --noEmit",
}
EXPECTED_DEPENDENCY_VERSIONS = {
    "node": "26.15.1",
    "npm:oxlint": "1.99.0",
    "npm:oxfmt": "0.84.0",
    "npm:typescript": "7.1.2",
    "npm:vitest": "5.1.2",
}
EXPECTED_PROFILE_CHECKS = {
    "core.sync-check": "devbase-check",
    "core.prek-validate": "prek-validate",
    "core.license-policy": "dev:check-core-license-policy",
    "ci.actionlint": "dev:check-ci-actionlint",
    "ci.zizmor": "dev:check-ci-zizmor",
    "typescript.oxlint": "dev:check-typescript-oxlint",
    "typescript.oxfmt-format": "dev:check-typescript-oxfmt-format",
    "typescript.tsc": "dev:check-typescript-tsc",
    "typescript.vitest": "dev:check-typescript-vitest",
}
EXPECTED_REQUIRED = {
    "devbase-check",
    "prek-validate",
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    "dev:check-core-license-policy",
    "test",
    "dev:check-typescript-oxlint",
    "dev:check-typescript-oxfmt-format",
    "dev:check-typescript-tsc",
    "dev:check-typescript-vitest",
}
EXPECTED_FAST = {
    "devbase-check",
    "prek-validate",
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    "dev:check-typescript-oxlint",
    "dev:check-typescript-oxfmt-format",
    "dev:check-typescript-tsc",
}
EXPECTED_PRE_PUSH = EXPECTED_REQUIRED
EXPECTED_FULL = EXPECTED_REQUIRED
EXPECTED_COMPONENTS = [
    "core.sync",
    "core.taskfile",
    "core.prek",
    "core.editorconfig",
    "core.license",
    "core.license-policy",
    "ci.actionlint",
    "ci.zizmor",
    "ci.github",
    "typescript.oxlint",
    "typescript.oxfmt",
    "typescript.tsc",
    "typescript.vitest",
]
EXPECTED_MANAGED_FILES = {
    ".editorconfig",
    "LICENSE",
    ".github/actions/devbase-setup/action.yml",
    ".github/workflows/devbase-fast.yml",
    ".github/workflows/devbase-pre-push.yml",
    ".github/workflows/devbase-full.yml",
    ".github/workflows/devbase-security.yml",
    ".github/workflows/devbase-docs-site.yml",
    ".oxlintrc.json",
    ".oxfmtrc.json",
}
SUPPORTED_PLACEHOLDERS = {
    "@@PROJECT_NAME@@",
    "@@DEVBASE_TASKFILE_SHA256@@",
    "@@COPYRIGHT_HOLDER@@",
    "@@COPYRIGHT_YEAR@@",
}
PLACEHOLDER_RE = re.compile(r"@@[^@\r\n]*@@")


def render_args(
    output: Path,
    *,
    project: str = "sample-project",
    holder: str = "Sample Holder",
    year: str = "2026",
    devbase_source: str | None = None,
) -> list[str]:
    return [
        sys.executable,
        str(BOOTSTRAP_SCRIPT),
        "render",
        "typescript",
        "--project",
        project,
        "--holder",
        holder,
        "--year",
        year,
        "--devbase-source",
        devbase_source or str(REPO),
        "--output",
        str(output),
    ]


def render_typescript(output: Path) -> Path:
    proc = run_command(render_args(output), REPO, offline_env())
    if proc.returncode != 0:
        raise AssertionError(f"render failed: {combined(proc)}")
    return output


def expected_mise_tools() -> dict[str, str]:
    expected: dict[str, str] = {}
    for profile in ("core", "ci", "typescript"):
        for tool in PROFILE_TOOLS[profile]:
            expected[tool] = TOOL_VERSIONS[tool]
    return expected


class TestTypeScriptTemplateSource:
    def test_template_and_agent_files_exist_and_are_nonempty(self) -> None:
        actual = {
            path.relative_to(TEMPLATE_ROOT).as_posix()
            for path in TEMPLATE_ROOT.rglob("*")
            if path.is_file()
        }
        assert actual == TEMPLATE_FILES
        for relative in sorted(TEMPLATE_FILES):
            path = TEMPLATE_ROOT / relative
            text = path.read_text(encoding="utf-8")
            assert text.strip(), f"empty template file: {path}"
        assert TYPESCRIPT_AGENT.is_file(), "missing TypeScript agent file"
        assert TYPESCRIPT_AGENT.read_text(encoding="utf-8").strip()
        assert CORE_AGENT.is_file(), "missing core agent file"

    def test_supported_placeholders_only_and_no_secrets(self) -> None:
        paths = sorted(path for path in TEMPLATE_ROOT.rglob("*") if path.is_file())
        paths.append(TYPESCRIPT_AGENT)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            for token in PLACEHOLDER_RE.findall(text):
                assert token in SUPPORTED_PLACEHOLDERS, f"unknown placeholder {token} in {path}"
            assert_no_secrets(path, text)

    def test_template_tree_ships_no_bun_lockfiles_package_lock_or_node_modules(
        self, subtests
    ) -> None:
        for name in FORBIDDEN_TEMPLATE_ARTIFACTS:
            with subtests.test(name=name):
                assert not (TEMPLATE_ROOT / name).exists(), f"forbidden template file {name}"
        for path in sorted(TEMPLATE_ROOT.rglob("*")):
            with subtests.test(path=path.relative_to(TEMPLATE_ROOT).as_posix()):
                assert path.name not in (("bun.lock", "bun.lockb", "package-lock.json"))
                assert "node_modules" not in path.parts

    def test_json_and_toml_templates_parse_before_rendering(self, subtests) -> None:
        json.loads((TEMPLATE_ROOT / "package.json.tmpl").read_text(encoding="utf-8"))
        json.loads((TEMPLATE_ROOT / "tsconfig.json.tmpl").read_text(encoding="utf-8"))
        for relative in (
            ".devbase/config.toml.tmpl",
            ".devbase/gates.toml.tmpl",
            "mise.toml.tmpl",
        ):
            with subtests.test(toml=relative):
                tomllib.loads((TEMPLATE_ROOT / relative).read_text(encoding="utf-8"))

    def test_yaml_templates_have_stdlib_structure(self, subtests) -> None:
        for relative in ("taskfile.yml.tmpl",):
            path = TEMPLATE_ROOT / relative
            with subtests.test(yaml=relative):
                assert_yaml_structure(path, ("version", "includes", "tasks"))


class TestTypeScriptRender:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.root = tmp_path

    def test_render_is_deterministic_offline_and_matches_expected_layout(self) -> None:
        first = self.root / "first"
        second = self.root / "second"
        proc_one = run_command(render_args(first), REPO, offline_env())
        proc_two = run_command(render_args(second), REPO, offline_env())
        assert proc_one.returncode == 0, combined(proc_one)
        assert proc_two.returncode == 0, combined(proc_two)
        assert snapshot_tree(first) == snapshot_tree(second)

        rendered = snapshot_tree(first)
        assert set(rendered) == EXPECTED_RENDERED_FILES
        assert not any(path.endswith(".tmpl") for path in rendered)
        for forbidden in (
            "bun.lock",
            "bun.lockb",
            "package-lock.json",
            "node_modules",
            "AGENTS.md.tmpl",
        ):
            assert not any(
                path == forbidden or path.startswith(f"{forbidden}/") for path in rendered
            )
        assert "node_modules" not in {part for path in rendered for part in path.split("/")}

        for relative in sorted(rendered):
            path = first / relative
            text = path.read_text(encoding="utf-8")
            assert "@@" not in text, f"unresolved placeholder in {path}"
            assert_no_secrets(path, text)

        agents = (first / "AGENTS.md").read_text(encoding="utf-8")
        assert [line for line in agents.splitlines() if line.startswith("# ")] == [
            "# DevBase core agent rules"
        ]
        assert "# DevBase core agent rules" in agents
        assert "## TypeScript agent rules" in agents
        assert "\n# TypeScript agent rules" not in agents
        assert agents.index("# DevBase core agent rules") < agents.index(
            "## TypeScript agent rules"
        )
        assert "Project: `sample-project`." in agents
        core_part, stack_part = agents.split("## TypeScript agent rules", 1)
        assert core_part.endswith("\n\n"), "agent sections need one blank line"
        assert stack_part.strip()
        assert_commit_rule(agents, first / "AGENTS.md")

    def test_package_json_contract_matches_canonical_pins(self) -> None:
        project = render_typescript(self.root / "project")
        raw = (project / "package.json").read_text(encoding="utf-8")
        data = json.loads(raw)
        assert data["name"] == "sample-project"
        assert data["private"] is True
        assert data["type"] == "module"
        assert data["engines"] == {"node": "26.15.1", "npm": ">=10.0.0 <12"}
        assert data["scripts"] == EXPECTED_SCRIPTS
        assert "dependencies" not in data
        expected_dev = {
            "oxfmt": "0.84.0",
            "oxlint": "1.99.0",
            "typescript": "7.1.2",
            "vitest": "5.1.2",
        }
        assert data["devDependencies"] == expected_dev
        assert data["devDependencies"]["oxfmt"] == TOOL_VERSIONS["npm:oxfmt"]
        assert data["devDependencies"]["oxlint"] == TOOL_VERSIONS["npm:oxlint"]
        assert data["devDependencies"]["typescript"] == TOOL_VERSIONS["npm:typescript"]
        assert data["devDependencies"]["vitest"] == TOOL_VERSIONS["npm:vitest"]
        assert data["engines"]["node"] == EXPECTED_DEPENDENCY_VERSIONS["node"]
        assert "bun" not in raw.lower()
        assert "bun" not in (TEMPLATE_ROOT / "package.json.tmpl").read_text().lower()

    def test_tsconfig_is_strict_with_es2024_bundler_settings(self, subtests) -> None:
        project = render_typescript(self.root / "project")
        raw = (project / "tsconfig.json").read_text(encoding="utf-8")
        data = json.loads(raw)
        options = data["compilerOptions"]
        for flag in (
            "strict",
            "noUncheckedIndexedAccess",
            "exactOptionalPropertyTypes",
            "noImplicitOverride",
            "noFallthroughCasesInSwitch",
            "noUnusedLocals",
            "noUnusedParameters",
            "verbatimModuleSyntax",
            "isolatedModules",
        ):
            with subtests.test(flag=flag):
                assert options.get(flag) is True
        assert options["target"] == "ES2024"
        assert options["module"] == "ESNext"
        assert options["moduleResolution"] == "Bundler"
        assert options["lib"] == ["ES2024"]
        assert options["rootDir"] == "."
        assert options["outDir"] == "dist"
        assert set(data["include"]) == {"src/**/*.ts", "tests/**/*.ts"}
        assert re.search(r"\bbun\b", raw.lower()) is None

    def test_source_and_vitest_tests_contain_contract_markers(self) -> None:
        project = render_typescript(self.root / "project")
        source = (project / "src/index.ts").read_text(encoding="utf-8")
        for needle in (
            "Minimal module for sample-project",
            "export interface CliResult",
            "export function greet(name: string): string",
            "export function run(args: readonly string[]): CliResult",
            'args[0] ?? "world"',
        ):
            assert needle in source
        assert "bun" not in source.lower()
        tests = (project / "tests/index.test.ts").read_text(encoding="utf-8")
        for needle in (
            'import { describe, expect, it } from "vitest";',
            'import { greet, run } from "../src/index";',
            'describe("sample-project starter"',
            "greets the default name",
            'expect(run([])).toEqual({ message: "Hello, world!" });',
            'expect(greet("  Team  ")).toBe("Hello, Team!");',
        ):
            assert needle in tests
        assert "bun" not in tests.lower()

    def test_config_gates_and_tiers_match_contract(self) -> None:
        project = render_typescript(self.root / "project")
        config_raw = (project / ".devbase/config.toml").read_text(encoding="utf-8")
        config = tomllib.loads(config_raw)
        assert config["devbase"]["profiles"] == ["core", "ci", "typescript"]
        assert config["devbase"]["components"] == []
        assert config["devbase"]["exclude_components"] == []
        assert "source" not in config["devbase"]
        assert config["devbase"]["extensions"] == []
        assert "spdx" not in config["license"]
        assert "spdx" not in config_raw.lower()
        assert config["license"]["copyright_holder"] == "Sample Holder"
        assert config["license"]["copyright_year"] == "2026"
        assert set(config["license"]) == {"copyright_holder", "copyright_year"}
        assert config["overrides"]["exclude"] == []
        assert config["overrides"]["excluded_tools"] == []
        assert config["overrides"]["paths"] == {"oxfmt": [], "oxlint": []}

        gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
        assert gates["profile_checks"] == EXPECTED_PROFILE_CHECKS
        assert set(gates["required"]) == EXPECTED_REQUIRED
        assert set(gates["fast"]) == EXPECTED_FAST
        assert set(gates["pre-push"]) == EXPECTED_PRE_PUSH
        assert set(gates["full"]) == EXPECTED_FULL
        assert "core.secrets" not in gates["profile_checks"]
        assert "core.vulnerabilities" not in gates["profile_checks"]
        assert "dev:check-core-license-policy" not in gates["fast"]
        for tier in ("required", "pre-push", "full"):
            assert "dev:check-core-license-policy" in gates[tier]
        for task_name in ("dev:check-ci-actionlint", "dev:check-ci-zizmor"):
            for tier in ("required", "fast", "pre-push", "full"):
                assert task_name in gates[tier]
        for check_id in ("oxlint", "oxfmt-format", "tsc"):
            task_name = f"dev:check-typescript-{check_id}"
            for tier in ("required", "fast", "pre-push", "full"):
                assert task_name in gates[tier]
        for tier in ("required", "pre-push", "full"):
            assert "dev:check-typescript-vitest" in gates[tier]
        assert "dev:check-typescript-vitest" not in gates["fast"]
        assert "test" in gates["required"]
        assert "test" not in gates["fast"]
        assert "test" in gates["pre-push"]
        assert "test" in gates["full"]
        for task_name in gates["required"]:
            assert task_name in gates["full"]
        for task_name in EXPECTED_PROFILE_CHECKS.values():
            assert task_name in gates["full"]

        for relative in (".devbase/gates.toml", ".devbase/config.toml"):
            text = (project / relative).read_text(encoding="utf-8").lower()
            assert "core.secrets" not in text
            assert "core.vulnerabilities" not in text

    def test_taskfile_wrappers_preserve_tiers_without_stale_checks(self) -> None:
        project = render_typescript(self.root / "project")
        taskfile = (project / "taskfile.yml").read_text(encoding="utf-8")
        assert (
            "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'"
            in taskfile
        )
        assert "flatten: true" in taskfile
        assert ".devbase/taskfile.yml" not in taskfile
        assert "remotes:" not in taskfile
        assert "task --offline dev:check" in task_block(taskfile, "devbase-check")
        assert "prek validate-config .pre-commit-config.yaml" in task_block(
            taskfile, "prek-validate"
        )
        assert "npm test" in task_block(taskfile, "test")

        fast_calls = task_calls(task_block(taskfile, "fast"))
        assert "devbase-check" in fast_calls
        assert "prek-validate" in fast_calls
        assert "dev:check-ci-actionlint" in fast_calls
        assert "dev:check-ci-zizmor" in fast_calls
        assert "dev:check-typescript-oxlint" in fast_calls
        assert "dev:check-typescript-oxfmt-format" in fast_calls
        assert "dev:check-typescript-tsc" in fast_calls
        assert "dev:check-core-license-policy" not in fast_calls
        assert "dev:check-typescript-vitest" not in fast_calls
        assert "test" not in fast_calls

        pre_push_calls = task_calls(task_block(taskfile, "pre-push"))
        assert "fast" in pre_push_calls
        assert "test" in pre_push_calls
        assert "dev:check-core-license-policy" in pre_push_calls
        assert "dev:check-typescript-vitest" in pre_push_calls

        full_calls = task_calls(task_block(taskfile, "full"))
        assert "fast" in full_calls
        assert "test" in full_calls
        assert "dev:check-core-license-policy" in full_calls
        assert "dev:check-typescript-vitest" in full_calls

        fast_expanded = expand_tasks(taskfile, "fast")
        assert "dev:check-ci-actionlint" in fast_expanded
        assert "dev:check-ci-zizmor" in fast_expanded
        assert "dev:check-typescript-oxlint" in fast_expanded
        assert "dev:check-typescript-oxfmt-format" in fast_expanded
        assert "dev:check-typescript-tsc" in fast_expanded
        assert "dev:check-core-license-policy" not in fast_expanded
        assert "dev:check-typescript-vitest" not in fast_expanded

        pre_push_expanded = expand_tasks(taskfile, "pre-push")
        assert "dev:check-core-license-policy" in pre_push_expanded
        assert "dev:check-typescript-vitest" in pre_push_expanded
        assert "test" in pre_push_expanded

        full_expanded = expand_tasks(taskfile, "full")
        gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
        for task_name in gates["required"]:
            assert task_name in full_expanded
        for task_name in EXPECTED_PROFILE_CHECKS.values():
            assert task_name in full_expanded
        assert "dev:check-core-license-policy" in full_expanded
        assert "dev:check-typescript-vitest" in full_expanded

        lowered = taskfile.lower()
        assert "core.secrets" not in lowered
        assert "core.vulnerabilities" not in lowered
        assert "commitlint" not in lowered
        assert "commit-msg" not in lowered

    def test_mise_pins_match_canonical_and_have_no_bun(self) -> None:
        project = render_typescript(self.root / "project")
        expected = expected_mise_tools()
        assert expected == (
            {
                "task": "3.55.0",
                "aqua:j178/prek": "0.6.2",
                "python": "3.15.3",
                "gitleaks": "8.30.1",
                "trivy": "0.77.0",
                "aqua:jqlang/jq": "1.8.2",
                "aqua:rhysd/actionlint": "1.7.12",
                "aqua:zizmorcore/zizmor": "1.33.1",
                "node": "26.15.1",
                "npm:oxlint": "1.99.0",
                "npm:oxfmt": "0.84.0",
                "npm:typescript": "7.1.2",
                "npm:vitest": "5.1.2",
            }
        )
        for profile in ("core", "ci", "typescript"):
            assert "bun" not in PROFILE_TOOLS[profile]
        for tool, version in EXPECTED_DEPENDENCY_VERSIONS.items():
            assert TOOL_VERSIONS[tool] == version
            assert expected[tool] == version
        assert "bun" not in TOOL_VERSIONS
        assert not any(str(tool).startswith("bun") for tool in TOOL_VERSIONS)

        mise = tomllib.loads((project / "mise.toml").read_text(encoding="utf-8"))
        assert mise["tools"] == expected
        assert "bun" not in mise["tools"]
        assert not any(str(tool).startswith("bun") for tool in mise["tools"])
        raw_mise_text = (TEMPLATE_ROOT / "mise.toml.tmpl").read_text(encoding="utf-8")
        raw_mise = tomllib.loads(raw_mise_text)
        assert raw_mise["tools"] == expected
        assert "bun" not in raw_mise["tools"]
        assert "bun" not in raw_mise_text.lower()
        assert "bun" not in (project / "mise.toml").read_text(encoding="utf-8").lower()

    def test_readme_agent_and_docs_surface_guidance_and_commit_rule(self, subtests) -> None:
        project = render_typescript(self.root / "project")
        readme_path = project / "README.md"
        agent_path = project / "AGENTS.md"
        en_path = project / "docs/en/README.md"
        ru_path = project / "docs/ru/README.md"
        readme = readme_path.read_text(encoding="utf-8")
        agents = agent_path.read_text(encoding="utf-8")
        en = en_path.read_text(encoding="utf-8")
        ru = ru_path.read_text(encoding="utf-8")
        assert "# sample-project" in readme
        for path, text in (
            (readme_path, readme),
            (agent_path, agents),
            (en_path, en),
            (ru_path, ru),
        ):
            assert_commit_rule(text, path)
            assert_no_secrets(path, text)
        for line in readme.splitlines():
            assert len(line) <= 120, f"long README line: {line}"
        for line in agents.splitlines():
            assert len(line) <= 120, f"long AGENTS line: {line}"

        for needle in (
            "Node LTS `26.15.1`",
            "npm",
            "package-lock.json",
            "npm install",
            "core.license-policy",
            "advisory",
            "incomplete coverage",
            "lockfile-less `package.json`",
            "Bun is optional and user-installed only",
            "NOASSERTION",
            "LGPL",
            "bun.lock",
            "bun.lockb",
            "oxlint",
            "oxfmt",
            "vitest",
            "ESLint",
            "Prettier",
            "Jest",
            "node:util",
            "parseArgs",
            "Commander",
            "[profile_checks]",
            "task dev:setup",
            "task dev:sync",
            "task full",
            "No local DevBase checkout is required",
            "https://github.com/kisev/devbase.git",
            "Conventional Commits 1.0.0",
        ):
            with subtests.test(readme_needle=needle):
                assert needle in readme
        assert "bun as the default" not in readme.lower()

        for needle in (
            "Node LTS `26.15.1` with `npm` as the default runtime and package manager",
            "package-lock.json",
            "npm install",
            "core.license-policy",
            "advisory",
            "incomplete coverage",
            "lockfile-less `package.json`",
            "Bun is optional and user-installed only",
            "NOASSERTION",
            "LGPL",
            "bun.lock",
            "bun.lockb",
            "oxlint",
            "oxfmt --check",
            "vitest run",
            "ESLint",
            "Prettier",
            "Jest",
            "node:util",
            "parseArgs",
            "Commander",
            "strict",
            "noUncheckedIndexedAccess",
            "exactOptionalPropertyTypes",
            "noImplicitOverride",
            "noFallthroughCasesInSwitch",
            "noUnusedLocals",
            "noUnusedParameters",
            ".oxlintrc.json",
            ".oxfmtrc.json",
            "task dev:sync",
            "[profile_checks]",
            "full",
            "Conventional Commits 1.0.0",
        ):
            with subtests.test(agent_needle=needle):
                assert needle in agents

        chooser = (project / "CHANGELOG.md").read_text(encoding="utf-8")
        assert "(changelog/en.md)" in chooser
        assert "(changelog/ru.md)" in chooser
        en_changelog = (project / "changelog/en.md").read_text(encoding="utf-8")
        ru_changelog = (project / "changelog/ru.md").read_text(encoding="utf-8")
        assert "(ru.md)" in en_changelog
        assert "(en.md)" in ru_changelog
        for changelog_text in (en_changelog, ru_changelog):
            assert "## [Unreleased]" in changelog_text
            assert "### Added" in changelog_text
        assert "multilingual changelog" in agents
        assert "changelog/en.md" in agents
        assert "changelog/ru.md" in agents
        assert "new required gate" in agents

        for relative in ("taskfile.yml", "mise.toml", ".github/workflows/ci.yml"):
            lowered = (project / relative).read_text(encoding="utf-8").lower()
            assert "commitlint" not in lowered, f"commitlint added in {relative}"
            assert "commit-msg" not in lowered, f"commit-msg hook added in {relative}"

    def test_rendered_yaml_files_have_stdlib_structure(self, subtests) -> None:
        project = render_typescript(self.root / "project")
        for relative, root_keys in {
            "taskfile.yml": ("version", "includes", "tasks"),
            ".github/workflows/ci.yml": ("name", "on", "permissions", "jobs"),
        }.items():
            path = project / relative
            with subtests.test(yaml=relative):
                assert_yaml_structure(path, root_keys)


class TestTypeScriptSyncFixture:
    def run_devbase(
        self,
        project: Path,
        *args: str,
    ) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, str(DEVBASE_SCRIPT), *args, "--project", str(project)]
        if "--devbase" not in args:
            command.extend(["--devbase", str(REPO), "--remote"])
        if args and args[0] in ("setup", "sync") and "--expected-commit" not in args:
            command.extend(target_args(REPO))
        env = offline_env()
        env["XDG_CACHE_HOME"] = str(project.parent / "cache")
        return run_command(command, project, env)

    def test_isolated_offline_sync_check_and_gates_fixture(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-bootstrap-ts-sync-") as tmp:
            root = Path(tmp)
            project = root / "project"
            rendered = run_command(
                render_args(project, devbase_source=str(REPO)),
                REPO,
                offline_env(),
            )
            assert rendered.returncode == 0, combined(rendered)
            project_owned = snapshot_tree(project)
            assert set(project_owned) == EXPECTED_RENDERED_FILES

            commit_proc = run_command(
                ["git", "-C", str(REPO), "rev-parse", "HEAD"], REPO, offline_env()
            )
            assert commit_proc.returncode == 0, combined(commit_proc)
            expected_commit = commit_proc.stdout.strip()
            assert re.search(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$", expected_commit) is not None

            sync = self.run_devbase(project, "sync")
            assert sync.returncode == 0, combined(sync)
            assert "CONFLICT" not in combined(sync)

            for relative, content in project_owned.items():
                assert (project / relative).read_bytes() == content, (
                    f"project-owned file changed by sync: {relative}"
                )

            for relative in expected_managed_files():
                assert (project / relative).is_file(), f"missing managed file {relative}"
            for forbidden in ("bun.lock", "bun.lockb", "package-lock.json", "node_modules"):
                assert not (project / forbidden).exists(), f"unexpected {forbidden}"

            for config_name in (".oxlintrc.json", ".oxfmtrc.json"):
                text = (project / config_name).read_text(encoding="utf-8")
                assert "@@" not in text, f"unresolved token in {config_name}"
                json.loads(text)
            license_text = (project / "LICENSE").read_text(encoding="utf-8")
            assert "MIT License" in license_text
            assert "Copyright (c) 2026 Sample Holder" in license_text

            manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
            assert manifest["schema_version"] == 3
            assert re.search(r"^[0-9a-f]{64}$", manifest["runtime_sha256"]) is not None
            assert {p.name for p in (project / ".devbase").iterdir()} == {
                "config.toml",
                "gates.toml",
                "manifest.json",
            }
            assert manifest["base_source"] == (
                {
                    "url": "https://github.com/kisev/devbase.git",
                    "commit": expected_commit,
                }
            )
            fingerprint = manifest["base_fingerprint"]
            assert isinstance(fingerprint, str)
            assert re.search(r"^[0-9a-f]{64}$", fingerprint) is not None
            assert fingerprint != expected_commit
            assert manifest["profiles"] == ["core", "ci", "typescript"]
            assert manifest["components"] == EXPECTED_COMPONENTS
            assert "core.secrets" not in manifest["components"]
            assert "core.vulnerabilities" not in manifest["components"]
            assert "node.oxlint" not in manifest["components"]
            assert "node.oxfmt" not in manifest["components"]
            assert set(manifest["files"]) == EXPECTED_MANAGED_FILES
            assert (
                manifest["files"][".oxlintrc.json"]["source"]
                == "stacks/typescript/files/.oxlintrc.json.tmpl"
            )
            assert (
                manifest["files"][".oxfmtrc.json"]["source"]
                == "stacks/typescript/files/.oxfmtrc.json.tmpl"
            )
            assert manifest["files"]["LICENSE"]["source"] == "packs/licenses/LICENSE.tmpl"

            config = devbase.load_config(project / ".devbase/config.toml")
            commands = {
                check.task_name: check.command
                for check in devbase.load_profile_checks(REPO, None, config)
            }
            for task_name in (
                "dev:check-typescript-oxlint",
                "dev:check-typescript-oxfmt-format",
                "dev:check-typescript-tsc",
                "dev:check-typescript-vitest",
                "dev:check-ci-actionlint",
                "dev:check-ci-zizmor",
                "dev:check-core-license-policy",
            ):
                assert task_name in commands
            hooks = (project / ".pre-commit-config.yaml").read_text()
            assert "id: oxlint" in hooks
            assert "entry: oxlint" in hooks
            for absent_hook in ("id: vitest", "id: tsc", "id: oxfmt"):
                assert absent_hook not in hooks

            for relative in (
                ".devbase/config.toml",
                ".devbase/gates.toml",
                ".devbase/manifest.json",
                "taskfile.yml",
                "mise.toml",
                "README.md",
                "AGENTS.md",
            ):
                lowered = (project / relative).read_text(encoding="utf-8").lower()
                assert "core.secrets" not in lowered, relative
                assert "core.vulnerabilities" not in lowered, relative

            after_sync = snapshot_tree(project)
            repeat_sync = self.run_devbase(project, "sync")
            assert repeat_sync.returncode == 0, combined(repeat_sync)
            assert repeat_sync.stdout.strip() == "No changes"
            assert snapshot_tree(project) == after_sync

            check = self.run_devbase(project, "check")
            assert check.returncode == 0, combined(check)
            assert "OK" in check.stdout
            assert snapshot_tree(project) == after_sync

            dry_run = self.run_devbase(project, "sync", "--dry-run")
            assert dry_run.returncode == 0, combined(dry_run)
            assert dry_run.stdout.strip() == "No changes"
            assert snapshot_tree(project) == after_sync

            pinned = self.run_devbase(project, "sync", "--devbase", str(REPO))
            assert pinned.returncode == 0, combined(pinned)
            assert pinned.stdout.strip() == "No changes"
            assert snapshot_tree(project) == after_sync

            gates = self.run_devbase(project, "gates")
            assert gates.returncode == 0, combined(gates)
            assert gates.stdout.strip() == "ok"
            assert snapshot_tree(project) == after_sync

            for path in sorted(project.rglob("*")):
                if not path.is_file():
                    continue
                text = path.read_text(encoding="utf-8", errors="ignore")
                assert_no_secrets(path, text)


def expected_managed_files() -> set[str]:
    return set(EXPECTED_MANAGED_FILES) | {".devbase/manifest.json"}
