"""Offline contract tests for the TypeScript bootstrap template and agent rules."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from scripts import devbase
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
    "lefthook.yml",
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
    "core.lefthook-validate": "lefthook-validate",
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
    "lefthook-validate",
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
    "lefthook-validate",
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
    "core.lefthook",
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
CONVENTIONAL_TYPES = (
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "revert",
)
SUPPORTED_PLACEHOLDERS = {
    "@@PROJECT_NAME@@",
    "@@DEVBASE_TASKFILE_SHA256@@",
    "@@COPYRIGHT_HOLDER@@",
    "@@COPYRIGHT_YEAR@@",
}
PLACEHOLDER_RE = re.compile(r"@@[^@\r\n]*@@")
SECRET_PATTERNS = [
    ("aws_access_key", re.compile("AKIA" + r"[0-9A-Z]{16}")),
    ("github_token", re.compile("gh" + "[pousr]_" + r"[A-Za-z0-9]{20,}")),
    ("gitlab_token", re.compile("glpat" + "-" + r"[A-Za-z0-9_-]{20,}")),
    ("openai_style_key", re.compile("sk" + "-" + r"[A-Za-z0-9]{20,}")),
    ("slack_token", re.compile("xox" + "[baprs]" + "-" + r"[A-Za-z0-9-]{10,}")),
    ("npm_token", re.compile("npm" + "_" + r"[A-Za-z0-9]{20,}")),
    ("private_key", re.compile("-----BEGIN " + r"[A-Z ]*PRIVATE KEY-----")),
]


def offline_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    unreachable = "http://127.0.0.1:9"
    for key in (
        "http_proxy",
        "https_proxy",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "all_proxy",
        "ALL_PROXY",
    ):
        env[key] = unreachable
    env["NO_PROXY"] = ""
    for key in ("DEVBASE_HOME", "CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
        env.pop(key, None)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env


def run_command(
    command: list[str],
    cwd: Path,
    env: dict[str, str] | None = None,
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=str(cwd),
        env=env or offline_env(),
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout,
    )


def combined(proc: subprocess.CompletedProcess[str]) -> str:
    return (proc.stdout or "") + (proc.stderr or "")


def snapshot_tree(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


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


def task_block(taskfile_text: str, task_name: str) -> str:
    pattern = re.compile(rf"(?m)^  {re.escape(task_name)}:\s*$")
    match = pattern.search(taskfile_text)
    if match is None:
        raise AssertionError(f"task {task_name} not found in taskfile")
    rest = taskfile_text[match.end() :]
    next_task = re.search(r"(?m)^  \S[^\n]*:\s*$", rest)
    end = next_task.start() if next_task else len(rest)
    return match.group(0) + "\n" + rest[:end]


def task_calls(block: str) -> set[str]:
    return set(re.findall(r"(?m)^\s*-\s+task\s+--offline\s+(\S+)\s*$", block))


def expand_tasks(taskfile_text: str, task_name: str, seen: set[str] | None = None) -> set[str]:
    visited = set() if seen is None else seen
    if task_name in visited:
        return visited
    visited.add(task_name)
    try:
        block = task_block(taskfile_text, task_name)
    except AssertionError:
        return visited
    for called in task_calls(block):
        if re.search(rf"(?m)^  {re.escape(called)}:\s*$", taskfile_text):
            expand_tasks(taskfile_text, called, visited)
        else:
            visited.add(called)
    return visited


def assert_commit_rule(test: unittest.TestCase, text: str, path: Path) -> None:
    flat = re.sub(r"\s+", " ", text).lower()
    test.assertIn("conventional commits 1.0.0", flat, f"missing rule in {path}")
    test.assertIn("<type>[optional scope]: <description>", text, f"missing header in {path}")
    for commit_type in CONVENTIONAL_TYPES:
        test.assertIn(f"`{commit_type}`", text, f"missing commit type {commit_type!r} in {path}")
    for needle in (
        "optional scope",
        "imperative",
        "english",
        "optional body",
        "footer",
        "breaking change",
        "secrets",
        "history rewriting",
        "documented convention",
    ):
        test.assertIn(needle, flat, f"missing {needle!r} in {path}")
    test.assertIn("`!`", text, f"missing ! breaking marker in {path}")
    test.assertIn("`BREAKING CHANGE:`", text, f"missing BREAKING CHANGE footer in {path}")
    test.assertTrue(
        "operator" in flat or "оператор" in flat,
        f"missing operator-command rule in {path}",
    )


def assert_yaml_structure(
    test: unittest.TestCase, path: Path, root_keys: tuple[str, ...] = ()
) -> None:
    """Assert standard-library structural validity of the YAML subset used by templates."""
    text = path.read_text(encoding="utf-8")
    test.assertTrue(text.strip(), f"empty YAML file: {path}")
    test.assertTrue(text.endswith("\n"), f"YAML file must end with a newline: {path}")
    root_seen: list[str] = []
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip(" ")
        test.assertNotIn(
            "\t",
            line[: len(line) - len(stripped)],
            f"tab indentation in {path}:{number}",
        )
        test.assertEqual(line, line.rstrip(), f"trailing whitespace in {path}:{number}")
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(stripped)
        test.assertEqual(indent % 2, 0, f"invalid YAML indentation in {path}:{number}")
        if indent == 0:
            match = re.match(r"^([A-Za-z0-9_.-]+):(?:\s|$)", stripped)
            test.assertIsNotNone(match, f"invalid top-level YAML key in {path}:{number}")
            assert match is not None
            root_seen.append(match.group(1))
        else:
            test.assertTrue(
                stripped.startswith("- ")
                or re.match(r"^[A-Za-z0-9_.-]+:(?:\s|$)", stripped) is not None,
                f"invalid indented YAML entry in {path}:{number}: {line!r}",
            )
    for key in root_keys:
        test.assertIn(key, root_seen, f"missing top-level YAML key {key!r} in {path}")
    test.assertEqual(len(root_seen), len(set(root_seen)), f"duplicate top-level YAML key in {path}")


def assert_no_secrets(test: unittest.TestCase, path: Path, text: str) -> None:
    for name, pattern in SECRET_PATTERNS:
        test.assertIsNone(pattern.search(text), f"secret pattern {name} matched in {path}")


def expected_mise_tools() -> dict[str, str]:
    expected: dict[str, str] = {}
    for profile in ("core", "ci", "typescript"):
        for tool in PROFILE_TOOLS[profile]:
            expected[tool] = TOOL_VERSIONS[tool]
    return expected


class TypeScriptTemplateSourceTests(unittest.TestCase):
    def test_template_and_agent_files_exist_and_are_nonempty(self) -> None:
        actual = {
            path.relative_to(TEMPLATE_ROOT).as_posix()
            for path in TEMPLATE_ROOT.rglob("*")
            if path.is_file()
        }
        self.assertEqual(actual, TEMPLATE_FILES)
        for relative in sorted(TEMPLATE_FILES):
            path = TEMPLATE_ROOT / relative
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.strip(), f"empty template file: {path}")
        self.assertTrue(TYPESCRIPT_AGENT.is_file(), "missing TypeScript agent file")
        self.assertTrue(TYPESCRIPT_AGENT.read_text(encoding="utf-8").strip())
        self.assertTrue(CORE_AGENT.is_file(), "missing core agent file")

    def test_supported_placeholders_only_and_no_secrets(self) -> None:
        paths = sorted(path for path in TEMPLATE_ROOT.rglob("*") if path.is_file())
        paths.append(TYPESCRIPT_AGENT)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            for token in PLACEHOLDER_RE.findall(text):
                self.assertIn(
                    token, SUPPORTED_PLACEHOLDERS, f"unknown placeholder {token} in {path}"
                )
            assert_no_secrets(self, path, text)

    def test_template_tree_ships_no_bun_lockfiles_package_lock_or_node_modules(self) -> None:
        for name in FORBIDDEN_TEMPLATE_ARTIFACTS:
            with self.subTest(name=name):
                self.assertFalse((TEMPLATE_ROOT / name).exists(), f"forbidden template file {name}")
        for path in sorted(TEMPLATE_ROOT.rglob("*")):
            with self.subTest(path=path.relative_to(TEMPLATE_ROOT).as_posix()):
                self.assertNotIn(path.name, ("bun.lock", "bun.lockb", "package-lock.json"))
                self.assertNotIn("node_modules", path.parts)

    def test_json_and_toml_templates_parse_before_rendering(self) -> None:
        json.loads((TEMPLATE_ROOT / "package.json.tmpl").read_text(encoding="utf-8"))
        json.loads((TEMPLATE_ROOT / "tsconfig.json.tmpl").read_text(encoding="utf-8"))
        for relative in (
            ".devbase/config.toml.tmpl",
            ".devbase/gates.toml.tmpl",
            "mise.toml.tmpl",
        ):
            with self.subTest(toml=relative):
                tomllib.loads((TEMPLATE_ROOT / relative).read_text(encoding="utf-8"))

    def test_yaml_templates_have_stdlib_structure(self) -> None:
        for relative in ("taskfile.yml.tmpl",):
            path = TEMPLATE_ROOT / relative
            with self.subTest(yaml=relative):
                assert_yaml_structure(self, path, ("version", "includes", "tasks"))


class TypeScriptRenderTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-bootstrap-ts-")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_render_is_deterministic_offline_and_matches_expected_layout(self) -> None:
        first = self.root / "first"
        second = self.root / "second"
        proc_one = run_command(render_args(first), REPO, offline_env())
        proc_two = run_command(render_args(second), REPO, offline_env())
        self.assertEqual(proc_one.returncode, 0, combined(proc_one))
        self.assertEqual(proc_two.returncode, 0, combined(proc_two))
        self.assertEqual(snapshot_tree(first), snapshot_tree(second))

        rendered = snapshot_tree(first)
        self.assertEqual(set(rendered), EXPECTED_RENDERED_FILES)
        self.assertFalse(any(path.endswith(".tmpl") for path in rendered))
        for forbidden in (
            "bun.lock",
            "bun.lockb",
            "package-lock.json",
            "node_modules",
            "AGENTS.md.tmpl",
        ):
            self.assertFalse(
                any(path == forbidden or path.startswith(f"{forbidden}/") for path in rendered)
            )
        self.assertNotIn("node_modules", {part for path in rendered for part in path.split("/")})

        for relative in sorted(rendered):
            path = first / relative
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("@@", text, f"unresolved placeholder in {path}")
            assert_no_secrets(self, path, text)

        agents = (first / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(
            [line for line in agents.splitlines() if line.startswith("# ")],
            ["# DevBase core agent rules"],
        )
        self.assertIn("# DevBase core agent rules", agents)
        self.assertIn("## TypeScript agent rules", agents)
        self.assertNotIn("\n# TypeScript agent rules", agents)
        self.assertLess(
            agents.index("# DevBase core agent rules"),
            agents.index("## TypeScript agent rules"),
        )
        self.assertIn("Project: `sample-project`.", agents)
        core_part, stack_part = agents.split("## TypeScript agent rules", 1)
        self.assertTrue(core_part.endswith("\n\n"), "agent sections need one blank line")
        self.assertTrue(stack_part.strip())
        assert_commit_rule(self, agents, first / "AGENTS.md")

    def test_package_json_contract_matches_canonical_pins(self) -> None:
        project = render_typescript(self.root / "project")
        raw = (project / "package.json").read_text(encoding="utf-8")
        data = json.loads(raw)
        self.assertEqual(data["name"], "sample-project")
        self.assertIs(data["private"], True)
        self.assertEqual(data["type"], "module")
        self.assertEqual(data["engines"], {"node": "26.15.1", "npm": ">=10.0.0 <12"})
        self.assertEqual(data["scripts"], EXPECTED_SCRIPTS)
        self.assertNotIn("dependencies", data)
        expected_dev = {
            "oxfmt": "0.84.0",
            "oxlint": "1.99.0",
            "typescript": "7.1.2",
            "vitest": "5.1.2",
        }
        self.assertEqual(data["devDependencies"], expected_dev)
        self.assertEqual(data["devDependencies"]["oxfmt"], TOOL_VERSIONS["npm:oxfmt"])
        self.assertEqual(data["devDependencies"]["oxlint"], TOOL_VERSIONS["npm:oxlint"])
        self.assertEqual(data["devDependencies"]["typescript"], TOOL_VERSIONS["npm:typescript"])
        self.assertEqual(data["devDependencies"]["vitest"], TOOL_VERSIONS["npm:vitest"])
        self.assertEqual(data["engines"]["node"], EXPECTED_DEPENDENCY_VERSIONS["node"])
        self.assertNotIn("bun", raw.lower())
        self.assertNotIn("bun", (TEMPLATE_ROOT / "package.json.tmpl").read_text().lower())

    def test_tsconfig_is_strict_with_es2024_bundler_settings(self) -> None:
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
            with self.subTest(flag=flag):
                self.assertIs(options.get(flag), True)
        self.assertEqual(options["target"], "ES2024")
        self.assertEqual(options["module"], "ESNext")
        self.assertEqual(options["moduleResolution"], "Bundler")
        self.assertEqual(options["lib"], ["ES2024"])
        self.assertEqual(options["rootDir"], ".")
        self.assertEqual(options["outDir"], "dist")
        self.assertEqual(set(data["include"]), {"src/**/*.ts", "tests/**/*.ts"})
        self.assertNotRegex(raw.lower(), r"\bbun\b")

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
            self.assertIn(needle, source)
        self.assertNotIn("bun", source.lower())
        tests = (project / "tests/index.test.ts").read_text(encoding="utf-8")
        for needle in (
            'import { describe, expect, it } from "vitest";',
            'import { greet, run } from "../src/index";',
            'describe("sample-project starter"',
            "greets the default name",
            'expect(run([])).toEqual({ message: "Hello, world!" });',
            'expect(greet("  Team  ")).toBe("Hello, Team!");',
        ):
            self.assertIn(needle, tests)
        self.assertNotIn("bun", tests.lower())

    def test_config_gates_and_tiers_match_contract(self) -> None:
        project = render_typescript(self.root / "project")
        config_raw = (project / ".devbase/config.toml").read_text(encoding="utf-8")
        config = tomllib.loads(config_raw)
        self.assertEqual(config["devbase"]["profiles"], ["core", "ci", "typescript"])
        self.assertEqual(config["devbase"]["components"], [])
        self.assertEqual(config["devbase"]["exclude_components"], [])
        self.assertNotIn("source", config["devbase"])
        self.assertEqual(config["devbase"]["extensions"], [])
        self.assertNotIn("spdx", config["license"])
        self.assertNotIn("spdx", config_raw.lower())
        self.assertEqual(config["license"]["copyright_holder"], "Sample Holder")
        self.assertEqual(config["license"]["copyright_year"], "2026")
        self.assertEqual(set(config["license"]), {"copyright_holder", "copyright_year"})
        self.assertEqual(config["overrides"]["exclude"], [])
        self.assertEqual(config["overrides"]["excluded_tools"], [])
        self.assertEqual(config["overrides"]["paths"], {"oxfmt": [], "oxlint": []})

        gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
        self.assertEqual(gates["profile_checks"], EXPECTED_PROFILE_CHECKS)
        self.assertEqual(set(gates["required"]), EXPECTED_REQUIRED)
        self.assertEqual(set(gates["fast"]), EXPECTED_FAST)
        self.assertEqual(set(gates["pre-push"]), EXPECTED_PRE_PUSH)
        self.assertEqual(set(gates["full"]), EXPECTED_FULL)
        self.assertNotIn("core.secrets", gates["profile_checks"])
        self.assertNotIn("core.vulnerabilities", gates["profile_checks"])
        self.assertNotIn("dev:check-core-license-policy", gates["fast"])
        for tier in ("required", "pre-push", "full"):
            self.assertIn("dev:check-core-license-policy", gates[tier])
        for task_name in ("dev:check-ci-actionlint", "dev:check-ci-zizmor"):
            for tier in ("required", "fast", "pre-push", "full"):
                self.assertIn(task_name, gates[tier])
        for check_id in ("oxlint", "oxfmt-format", "tsc"):
            task_name = f"dev:check-typescript-{check_id}"
            for tier in ("required", "fast", "pre-push", "full"):
                self.assertIn(task_name, gates[tier])
        for tier in ("required", "pre-push", "full"):
            self.assertIn("dev:check-typescript-vitest", gates[tier])
        self.assertNotIn("dev:check-typescript-vitest", gates["fast"])
        self.assertIn("test", gates["required"])
        self.assertNotIn("test", gates["fast"])
        self.assertIn("test", gates["pre-push"])
        self.assertIn("test", gates["full"])
        for task_name in gates["required"]:
            self.assertIn(task_name, gates["full"])
        for task_name in EXPECTED_PROFILE_CHECKS.values():
            self.assertIn(task_name, gates["full"])

        for relative in (".devbase/gates.toml", ".devbase/config.toml"):
            text = (project / relative).read_text(encoding="utf-8").lower()
            self.assertNotIn("core.secrets", text)
            self.assertNotIn("core.vulnerabilities", text)

    def test_taskfile_wrappers_preserve_tiers_without_stale_checks(self) -> None:
        project = render_typescript(self.root / "project")
        taskfile = (project / "taskfile.yml").read_text(encoding="utf-8")
        self.assertIn(
            "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'",
            taskfile,
        )
        self.assertIn("flatten: true", taskfile)
        self.assertNotIn(".devbase/taskfile.yml", taskfile)
        self.assertNotIn("remotes:", taskfile)
        self.assertIn("task --offline dev:check", task_block(taskfile, "devbase-check"))
        self.assertIn("lefthook validate", task_block(taskfile, "lefthook-validate"))
        self.assertIn("npm test", task_block(taskfile, "test"))

        fast_calls = task_calls(task_block(taskfile, "fast"))
        self.assertIn("devbase-check", fast_calls)
        self.assertIn("lefthook-validate", fast_calls)
        self.assertIn("dev:check-ci-actionlint", fast_calls)
        self.assertIn("dev:check-ci-zizmor", fast_calls)
        self.assertIn("dev:check-typescript-oxlint", fast_calls)
        self.assertIn("dev:check-typescript-oxfmt-format", fast_calls)
        self.assertIn("dev:check-typescript-tsc", fast_calls)
        self.assertNotIn("dev:check-core-license-policy", fast_calls)
        self.assertNotIn("dev:check-typescript-vitest", fast_calls)
        self.assertNotIn("test", fast_calls)

        pre_push_calls = task_calls(task_block(taskfile, "pre-push"))
        self.assertIn("fast", pre_push_calls)
        self.assertIn("test", pre_push_calls)
        self.assertIn("dev:check-core-license-policy", pre_push_calls)
        self.assertIn("dev:check-typescript-vitest", pre_push_calls)

        full_calls = task_calls(task_block(taskfile, "full"))
        self.assertIn("fast", full_calls)
        self.assertIn("test", full_calls)
        self.assertIn("dev:check-core-license-policy", full_calls)
        self.assertIn("dev:check-typescript-vitest", full_calls)

        fast_expanded = expand_tasks(taskfile, "fast")
        self.assertIn("dev:check-ci-actionlint", fast_expanded)
        self.assertIn("dev:check-ci-zizmor", fast_expanded)
        self.assertIn("dev:check-typescript-oxlint", fast_expanded)
        self.assertIn("dev:check-typescript-oxfmt-format", fast_expanded)
        self.assertIn("dev:check-typescript-tsc", fast_expanded)
        self.assertNotIn("dev:check-core-license-policy", fast_expanded)
        self.assertNotIn("dev:check-typescript-vitest", fast_expanded)

        pre_push_expanded = expand_tasks(taskfile, "pre-push")
        self.assertIn("dev:check-core-license-policy", pre_push_expanded)
        self.assertIn("dev:check-typescript-vitest", pre_push_expanded)
        self.assertIn("test", pre_push_expanded)

        full_expanded = expand_tasks(taskfile, "full")
        gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
        for task_name in gates["required"]:
            self.assertIn(task_name, full_expanded)
        for task_name in EXPECTED_PROFILE_CHECKS.values():
            self.assertIn(task_name, full_expanded)
        self.assertIn("dev:check-core-license-policy", full_expanded)
        self.assertIn("dev:check-typescript-vitest", full_expanded)

        lowered = taskfile.lower()
        self.assertNotIn("core.secrets", lowered)
        self.assertNotIn("core.vulnerabilities", lowered)
        self.assertNotIn("commitlint", lowered)
        self.assertNotIn("commit-msg", lowered)

    def test_mise_pins_match_canonical_and_have_no_bun(self) -> None:
        project = render_typescript(self.root / "project")
        expected = expected_mise_tools()
        self.assertEqual(
            expected,
            {
                "task": "3.55.0",
                "lefthook": "2.3.3",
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
            },
        )
        for profile in ("core", "ci", "typescript"):
            self.assertNotIn("bun", PROFILE_TOOLS[profile])
        for tool, version in EXPECTED_DEPENDENCY_VERSIONS.items():
            self.assertEqual(TOOL_VERSIONS[tool], version)
            self.assertEqual(expected[tool], version)
        self.assertNotIn("bun", TOOL_VERSIONS)
        self.assertFalse(any(str(tool).startswith("bun") for tool in TOOL_VERSIONS))

        mise = tomllib.loads((project / "mise.toml").read_text(encoding="utf-8"))
        self.assertEqual(mise["tools"], expected)
        self.assertNotIn("bun", mise["tools"])
        self.assertFalse(any(str(tool).startswith("bun") for tool in mise["tools"]))
        raw_mise_text = (TEMPLATE_ROOT / "mise.toml.tmpl").read_text(encoding="utf-8")
        raw_mise = tomllib.loads(raw_mise_text)
        self.assertEqual(raw_mise["tools"], expected)
        self.assertNotIn("bun", raw_mise["tools"])
        self.assertNotIn("bun", raw_mise_text.lower())
        self.assertNotIn("bun", (project / "mise.toml").read_text(encoding="utf-8").lower())

    def test_readme_agent_and_docs_surface_guidance_and_commit_rule(self) -> None:
        project = render_typescript(self.root / "project")
        readme_path = project / "README.md"
        agent_path = project / "AGENTS.md"
        en_path = project / "docs/en/README.md"
        ru_path = project / "docs/ru/README.md"
        readme = readme_path.read_text(encoding="utf-8")
        agents = agent_path.read_text(encoding="utf-8")
        en = en_path.read_text(encoding="utf-8")
        ru = ru_path.read_text(encoding="utf-8")
        self.assertIn("# sample-project", readme)
        for path, text in (
            (readme_path, readme),
            (agent_path, agents),
            (en_path, en),
            (ru_path, ru),
        ):
            assert_commit_rule(self, text, path)
            assert_no_secrets(self, path, text)
        for line in readme.splitlines():
            self.assertLessEqual(len(line), 120, f"long README line: {line}")
        for line in agents.splitlines():
            self.assertLessEqual(len(line), 120, f"long AGENTS line: {line}")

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
            with self.subTest(readme_needle=needle):
                self.assertIn(needle, readme)
        self.assertNotIn("bun as the default", readme.lower())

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
            with self.subTest(agent_needle=needle):
                self.assertIn(needle, agents)

        chooser = (project / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("(changelog/en.md)", chooser)
        self.assertIn("(changelog/ru.md)", chooser)
        en_changelog = (project / "changelog/en.md").read_text(encoding="utf-8")
        ru_changelog = (project / "changelog/ru.md").read_text(encoding="utf-8")
        self.assertIn("(ru.md)", en_changelog)
        self.assertIn("(en.md)", ru_changelog)
        for changelog_text in (en_changelog, ru_changelog):
            self.assertIn("## [Unreleased]", changelog_text)
            self.assertIn("### Added", changelog_text)
        self.assertIn("multilingual changelog", agents)
        self.assertIn("changelog/en.md", agents)
        self.assertIn("changelog/ru.md", agents)
        self.assertIn("new required gate", agents)

        for relative in ("taskfile.yml", "lefthook.yml", "mise.toml", ".github/workflows/ci.yml"):
            lowered = (project / relative).read_text(encoding="utf-8").lower()
            self.assertNotIn("commitlint", lowered, f"commitlint added in {relative}")
            self.assertNotIn("commit-msg", lowered, f"commit-msg hook added in {relative}")

    def test_rendered_yaml_files_have_stdlib_structure(self) -> None:
        project = render_typescript(self.root / "project")
        for relative, root_keys in {
            "taskfile.yml": ("version", "includes", "tasks"),
            "lefthook.yml": ("remotes",),
            ".github/workflows/ci.yml": ("name", "on", "permissions", "jobs"),
        }.items():
            path = project / relative
            with self.subTest(yaml=relative):
                assert_yaml_structure(self, path, root_keys)


class TypeScriptSyncFixtureTests(unittest.TestCase):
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
            self.assertEqual(rendered.returncode, 0, combined(rendered))
            project_owned = snapshot_tree(project)
            self.assertEqual(set(project_owned), EXPECTED_RENDERED_FILES)

            commit_proc = run_command(
                ["git", "-C", str(REPO), "rev-parse", "HEAD"], REPO, offline_env()
            )
            self.assertEqual(commit_proc.returncode, 0, combined(commit_proc))
            expected_commit = commit_proc.stdout.strip()
            self.assertRegex(expected_commit, r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")

            sync = self.run_devbase(project, "sync")
            self.assertEqual(sync.returncode, 0, combined(sync))
            self.assertNotIn("CONFLICT", combined(sync))

            for relative, content in project_owned.items():
                self.assertEqual(
                    (project / relative).read_bytes(),
                    content,
                    f"project-owned file changed by sync: {relative}",
                )

            for relative in expected_managed_files():
                self.assertTrue((project / relative).is_file(), f"missing managed file {relative}")
            for forbidden in ("bun.lock", "bun.lockb", "package-lock.json", "node_modules"):
                self.assertFalse((project / forbidden).exists(), f"unexpected {forbidden}")

            for config_name in (".oxlintrc.json", ".oxfmtrc.json"):
                text = (project / config_name).read_text(encoding="utf-8")
                self.assertNotIn("@@", text, f"unresolved token in {config_name}")
                json.loads(text)
            license_text = (project / "LICENSE").read_text(encoding="utf-8")
            self.assertIn("MIT License", license_text)
            self.assertIn("Copyright (c) 2026 Sample Holder", license_text)

            manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["schema_version"], 3)
            self.assertRegex(manifest["runtime_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(
                {p.name for p in (project / ".devbase").iterdir()},
                {"config.toml", "gates.toml", "manifest.json"},
            )
            self.assertEqual(
                manifest["base_source"],
                {
                    "url": "https://github.com/kisev/devbase.git",
                    "commit": expected_commit,
                },
            )
            fingerprint = manifest["base_fingerprint"]
            self.assertIsInstance(fingerprint, str)
            self.assertRegex(fingerprint, r"^[0-9a-f]{64}$")
            self.assertNotEqual(fingerprint, expected_commit)
            self.assertEqual(manifest["profiles"], ["core", "ci", "typescript"])
            self.assertEqual(manifest["components"], EXPECTED_COMPONENTS)
            self.assertNotIn("core.secrets", manifest["components"])
            self.assertNotIn("core.vulnerabilities", manifest["components"])
            self.assertNotIn("node.oxlint", manifest["components"])
            self.assertNotIn("node.oxfmt", manifest["components"])
            self.assertEqual(set(manifest["files"]), EXPECTED_MANAGED_FILES)
            self.assertEqual(
                manifest["files"][".oxlintrc.json"]["source"],
                "stacks/typescript/files/.oxlintrc.json.tmpl",
            )
            self.assertEqual(
                manifest["files"][".oxfmtrc.json"]["source"],
                "stacks/typescript/files/.oxfmtrc.json.tmpl",
            )
            self.assertEqual(manifest["files"]["LICENSE"]["source"], "packs/licenses/LICENSE.tmpl")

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
                self.assertIn(task_name, commands)
            managed_hooks = devbase.render_hooks(REPO, manifest["components"])
            self.assertIn("name: oxlint", managed_hooks)
            self.assertIn("oxlint {staged_files}", managed_hooks)
            for absent_hook in ("name: vitest", "name: tsc", "name: oxfmt"):
                self.assertNotIn(absent_hook, managed_hooks)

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
                self.assertNotIn("core.secrets", lowered, relative)
                self.assertNotIn("core.vulnerabilities", lowered, relative)

            after_sync = snapshot_tree(project)
            repeat_sync = self.run_devbase(project, "sync")
            self.assertEqual(repeat_sync.returncode, 0, combined(repeat_sync))
            self.assertEqual(repeat_sync.stdout.strip(), "No changes")
            self.assertEqual(snapshot_tree(project), after_sync)

            check = self.run_devbase(project, "check")
            self.assertEqual(check.returncode, 0, combined(check))
            self.assertIn("OK", check.stdout)
            self.assertEqual(snapshot_tree(project), after_sync)

            dry_run = self.run_devbase(project, "sync", "--dry-run")
            self.assertEqual(dry_run.returncode, 0, combined(dry_run))
            self.assertEqual(dry_run.stdout.strip(), "No changes")
            self.assertEqual(snapshot_tree(project), after_sync)

            pinned = self.run_devbase(project, "sync", "--devbase", str(REPO))
            self.assertEqual(pinned.returncode, 0, combined(pinned))
            self.assertEqual(pinned.stdout.strip(), "No changes")
            self.assertEqual(snapshot_tree(project), after_sync)

            gates = self.run_devbase(project, "gates")
            self.assertEqual(gates.returncode, 0, combined(gates))
            self.assertEqual(gates.stdout.strip(), "ok")
            self.assertEqual(snapshot_tree(project), after_sync)

            for path in sorted(project.rglob("*")):
                if not path.is_file():
                    continue
                text = path.read_text(encoding="utf-8", errors="ignore")
                assert_no_secrets(self, path, text)


def expected_managed_files() -> set[str]:
    return set(EXPECTED_MANAGED_FILES) | {".devbase/manifest.json"}


if __name__ == "__main__":
    unittest.main()
