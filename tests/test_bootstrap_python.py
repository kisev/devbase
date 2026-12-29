"""Offline smoke tests for the Python bootstrap template and agent rules."""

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

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = ROOT / "scripts" / "bootstrap.py"
DEVBASE = ROOT / "scripts" / "devbase.py"
TEMPLATE = ROOT / "templates" / "bootstrap" / "python"
AGENT = ROOT / "templates" / "agents" / "python.md"
TOOLS = ROOT / "core" / "tools.toml"

PROJECT_NAME = "demo-app"
HOLDER = "Example Organization"
YEAR = "2026"

TEMPLATE_FILES = {
    "pyproject.toml.tmpl",
    "uv.lock.tmpl",
    "src/app/__init__.py.tmpl",
    "src/app/cli.py.tmpl",
    "tests/test_cli.py.tmpl",
    "README.md.tmpl",
    ".devbase/config.toml.tmpl",
    ".devbase/gates.toml.tmpl",
    "taskfile.yml.tmpl",
    "mise.toml.tmpl",
}
COMMON_DESTINATIONS = {
    ".devbase/config.toml",
    ".devbase/gates.toml",
    ".github/workflows/ci.yml",
    "CHANGELOG.md",
    "changelog/en.md",
    "changelog/ru.md",
    "docs/en/README.md",
    "docs/ru/README.md",
    "lefthook.yml",
    "mise.toml",
    "taskfile.yml",
}
TEMPLATE_DESTINATIONS = {
    "pyproject.toml",
    "uv.lock",
    "src/app/__init__.py",
    "src/app/cli.py",
    "tests/test_cli.py",
    "README.md",
    ".devbase/config.toml",
    ".devbase/gates.toml",
    "taskfile.yml",
    "mise.toml",
}
RENDERED_DESTINATIONS = COMMON_DESTINATIONS | TEMPLATE_DESTINATIONS | {"AGENTS.md"}
PROJECT_OWNED_PATHS = {
    "AGENTS.md",
    "README.md",
    "pyproject.toml",
    "uv.lock",
    "src/app/__init__.py",
    "src/app/cli.py",
    "tests/test_cli.py",
    ".devbase/config.toml",
    ".devbase/gates.toml",
    "taskfile.yml",
    "lefthook.yml",
    "mise.toml",
    ".github/workflows/ci.yml",
    "CHANGELOG.md",
    "changelog/en.md",
    "changelog/ru.md",
    "docs/en/README.md",
    "docs/ru/README.md",
}
EXPECTED_PROFILE_CHECKS = {
    "core.sync-check": "devbase-check",
    "core.lefthook-validate": "lefthook-validate",
    "core.license-policy": "dev:check-core-license-policy",
    "ci.actionlint": "dev:check-ci-actionlint",
    "ci.zizmor": "dev:check-ci-zizmor",
    "python.ruff-check": "dev:check-python-ruff-check",
    "python.ruff-format": "dev:check-python-ruff-format",
    "python.ty": "dev:check-python-ty",
    "python.uv-lock": "dev:check-python-uv-lock",
}
PYTHON_CHECK_TASKS = (
    "dev:check-python-ruff-check",
    "dev:check-python-ruff-format",
    "dev:check-python-ty",
    "dev:check-python-uv-lock",
)
CORE_CI_CHECK_TASKS = (
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    "dev:check-core-license-policy",
)
EXPECTED_COMPONENTS = {
    "core.sync",
    "core.taskfile",
    "core.lefthook",
    "core.editorconfig",
    "core.license",
    "core.license-policy",
    "ci.actionlint",
    "ci.zizmor",
    "ci.github",
    "python.ruff",
    "python.ty",
    "python.uv",
}
EXPECTED_TOOLS = (
    "task",
    "lefthook",
    "python",
    "gitleaks",
    "trivy",
    "aqua:jqlang/jq",
    "aqua:rhysd/actionlint",
    "aqua:zizmorcore/zizmor",
    "ruff",
    "ty",
    "uv",
)
MANAGED_FILES = (
    ".editorconfig",
    ".devbase/manifest.json",
    "LICENSE",
    "ruff.toml",
    "ty.toml",
    ".github/workflows/devbase-fast.yml",
    ".github/workflows/devbase-pre-push.yml",
    ".github/workflows/devbase-full.yml",
    ".github/workflows/devbase-security.yml",
    ".github/workflows/devbase-docs-site.yml",
    ".github/actions/devbase-setup/action.yml",
)
GENERATED_CHECK_TASKS = (
    "dev:check-core-sync-check",
    "dev:check-core-lefthook-validate",
    "dev:check-core-license-policy",
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    *PYTHON_CHECK_TASKS,
)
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
PLACEHOLDER_RE = re.compile(r"@@[^@\r\n]*@@")
ALLOWED_PLACEHOLDERS = {
    "@@PROJECT_NAME@@",
    "@@DEVBASE_TASKFILE_SHA256@@",
    "@@COPYRIGHT_HOLDER@@",
    "@@COPYRIGHT_YEAR@@",
}
SECRET_PATTERNS = [
    ("aws_access_key", re.compile("AKIA" + r"[0-9A-Z]{16}")),
    ("github_token", re.compile("gh" + "[pousr]_" + r"[A-Za-z0-9]{20,}")),
    ("gitlab_token", re.compile("glpat" + "-" + r"[A-Za-z0-9_-]{20,}")),
    ("openai_style_key", re.compile("sk" + "-" + r"[A-Za-z0-9]{20,}")),
    ("slack_token", re.compile("xox" + "[baprs]" + "-" + r"[A-Za-z0-9-]{10,}")),
    ("npm_token", re.compile("npm" + "_" + r"[A-Za-z0-9]{20,}")),
    ("private_key", re.compile("-----BEGIN " + r"[A-Z ]*PRIVATE KEY-----")),
]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def offline_env(extra: dict[str, str] | None = None) -> dict[str, str]:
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
    env["no_proxy"] = ""
    for key in ("DEVBASE_HOME", "CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
        env.pop(key, None)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    if extra:
        env.update(extra)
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


def git_head() -> str:
    proc = run_command(["git", "-C", str(ROOT), "rev-parse", "HEAD"], ROOT, offline_env())
    if proc.returncode != 0:
        raise AssertionError(f"cannot resolve git HEAD: {combined(proc)}")
    return proc.stdout.strip()


class PythonTemplateFilesTests(unittest.TestCase):
    def test_template_and_agent_files_exist_non_empty_and_have_no_secrets(self) -> None:
        self.assertTrue(TEMPLATE.is_dir(), f"missing Python template tree: {TEMPLATE}")
        actual = {
            path.relative_to(TEMPLATE).as_posix() for path in TEMPLATE.rglob("*") if path.is_file()
        }
        self.assertEqual(actual, TEMPLATE_FILES)
        self.assertFalse(
            any(path.name == "AGENTS.md" for path in TEMPLATE.rglob("*")),
            "template trees must not define AGENTS.md",
        )
        self.assertTrue(AGENT.is_file(), f"missing Python agent rules: {AGENT}")

        paths = sorted(path for path in TEMPLATE.rglob("*") if path.is_file())
        paths.append(AGENT)
        for path in paths:
            text = read(path)
            self.assertTrue(text.strip(), f"empty template or agent file: {path}")
            assert_no_secrets(self, path, text)
            for token in PLACEHOLDER_RE.findall(text):
                self.assertIn(token, ALLOWED_PLACEHOLDERS, f"unknown placeholder {token} in {path}")
            for line in text.splitlines():
                self.assertLessEqual(len(line), 120, f"long line in {path}: {line}")

    def test_python_agent_rules_cover_required_guidance(self) -> None:
        text = read(AGENT)
        self.assertTrue(text.startswith("# Python agent rules\n"))
        self.assertNotIn("LLM", text)
        self.assertNotIn("OCR", text)
        for needle in (
            "standard-library",
            "argparse",
            "unittest",
            "pyproject.toml",
            "uv.lock",
            "src/app/",
            "uv sync",
            "uv run",
            "uv lock --check",
            "ruff check .",
            "ruff format --check .",
            "ty check .",
            "duplicate linters",
            "pytest",
            "python.pytest",
            "optional `python.pytest`",
            "exclude_components",
            "typer",
            "pydantic",
            "secrets",
            "environment variables",
            "task test",
            "`pre-push`",
            "`full`",
            "core.license-policy",
            "[profile_checks]",
            "Conventional Commits 1.0.0",
            "commit automation",
        ):
            self.assertIn(needle, text, f"{needle!r} missing from Python agent rules")


class PythonTemplateRenderTests(unittest.TestCase):
    def render_python(self, output: Path) -> None:
        self.assertTrue(BOOTSTRAP.is_file(), f"missing bootstrap renderer: {BOOTSTRAP}")
        result = run_command(
            [
                sys.executable,
                str(BOOTSTRAP),
                "render",
                "python",
                "--project",
                PROJECT_NAME,
                "--holder",
                HOLDER,
                "--year",
                YEAR,
                "--devbase-source",
                str(ROOT),
                "--output",
                str(output),
            ],
            ROOT,
            offline_env(),
        )
        self.assertEqual(
            result.returncode,
            0,
            f"bootstrap render failed\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )

    def test_render_is_deterministic_and_replaces_all_placeholders_without_secrets(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-python-template-") as tmp:
            root = Path(tmp)
            first = root / "first"
            second = root / "second"
            self.render_python(first)
            self.render_python(second)
            snapshot = snapshot_tree(first)
            self.assertEqual(snapshot, snapshot_tree(second))

            rendered_paths = set(snapshot)
            self.assertEqual(rendered_paths, RENDERED_DESTINATIONS)
            self.assertFalse(any(path.endswith(".tmpl") for path in rendered_paths))
            for relative in sorted(rendered_paths):
                path = first / relative
                text = read(path)
                self.assertIsNone(
                    PLACEHOLDER_RE.search(text),
                    f"unresolved placeholder in rendered {relative}",
                )
                assert_no_secrets(self, path, text)

            config = tomllib.loads(read(first / ".devbase/config.toml"))
            self.assertNotIn("source", config["devbase"])
            self.assertEqual(config["license"]["copyright_holder"], HOLDER)
            self.assertEqual(config["license"]["copyright_year"], YEAR)
            self.assertIn(PROJECT_NAME, read(first / "pyproject.toml"))
            self.assertIn(PROJECT_NAME, read(first / "README.md"))

    def test_rendered_config_gates_taskfile_and_mise_match_contract(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-python-contract-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)

            config = tomllib.loads(read(project / ".devbase/config.toml"))
            self.assertEqual(config["devbase"]["profiles"], ["core", "ci", "python"])
            self.assertEqual(config["devbase"]["components"], [])
            self.assertEqual(config["devbase"]["exclude_components"], ["python.pytest"])
            self.assertNotIn("source", config["devbase"])
            self.assertEqual(config["devbase"]["extensions"], [])
            self.assertNotIn("spdx", config["license"])
            self.assertEqual(config["license"]["copyright_holder"], HOLDER)
            self.assertEqual(config["license"]["copyright_year"], YEAR)
            self.assertEqual(set(config["license"]), {"copyright_holder", "copyright_year"})
            self.assertEqual(config["overrides"].get("exclude"), [])
            self.assertEqual(config["overrides"].get("excluded_tools"), [])
            self.assertEqual(config["overrides"].get("paths"), {"ruff": [], "ty": []})

            raw_text = read(project / ".devbase/config.toml").lower()
            for forbidden in ("spdx", "core.secrets", "core.vulnerabilities"):
                self.assertNotIn(forbidden, raw_text)

            gates = tomllib.loads(read(project / ".devbase/gates.toml"))
            self.assertEqual(gates["profile_checks"], EXPECTED_PROFILE_CHECKS)
            self.assertNotIn("python.pytest", gates["profile_checks"])
            self.assertNotIn("dev:check-python-pytest", read(project / ".devbase/gates.toml"))
            self.assertNotIn("core.secrets", gates["profile_checks"])
            self.assertNotIn("core.vulnerabilities", gates["profile_checks"])
            self.assertNotIn("dev:check-core-license-policy", gates["fast"])
            for tier in ("required", "pre-push", "full"):
                self.assertIn("dev:check-core-license-policy", gates[tier])
            for tier in ("required", "fast", "pre-push", "full"):
                for task_name in ("dev:check-ci-actionlint", "dev:check-ci-zizmor"):
                    self.assertIn(task_name, gates[tier])
                for task_name in PYTHON_CHECK_TASKS:
                    self.assertIn(task_name, gates[tier])
            for tier in ("required", "pre-push", "full"):
                self.assertIn("test", gates[tier])
            self.assertNotIn("test", gates["fast"])
            for task_name in gates["required"]:
                self.assertIn(task_name, gates["full"])
            for mapped in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(mapped, gates["full"])

            taskfile = read(project / "taskfile.yml")
            self.assertIn(
                "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'",
                taskfile,
            )
            self.assertIn("flatten: true", taskfile)
            self.assertNotIn(".devbase/taskfile.yml", taskfile)
            for forbidden in ("remotes:", "commitlint", "commit-msg"):
                self.assertNotIn(forbidden, taskfile.lower())
            self.assertIn(
                "python3 -m unittest discover -s tests -v",
                task_block(taskfile, "test"),
            )
            self.assertIn("task --offline dev:check", task_block(taskfile, "devbase-check"))
            self.assertIn("lefthook validate", task_block(taskfile, "lefthook-validate"))
            fast_calls = task_calls(task_block(taskfile, "fast"))
            for expected in (
                "devbase-check",
                "lefthook-validate",
                "dev:check-ci-actionlint",
                "dev:check-ci-zizmor",
                *PYTHON_CHECK_TASKS,
            ):
                self.assertIn(expected, fast_calls)
            self.assertNotIn("dev:check-core-license-policy", fast_calls)
            self.assertNotIn("test", fast_calls)
            pre_push_calls = task_calls(task_block(taskfile, "pre-push"))
            self.assertIn("fast", pre_push_calls)
            self.assertIn("test", pre_push_calls)
            self.assertIn("dev:check-core-license-policy", pre_push_calls)
            full_calls = task_calls(task_block(taskfile, "full"))
            self.assertIn("fast", full_calls)
            self.assertIn("test", full_calls)
            self.assertIn("dev:check-core-license-policy", full_calls)
            full_expanded = expand_tasks(taskfile, "full")
            for task_name in gates["required"]:
                self.assertIn(task_name, full_expanded)
            for mapped in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(mapped, full_expanded)
            self.assertNotIn("dev:check-core-license-policy", expand_tasks(taskfile, "fast"))
            self.assertNotIn("dev:check-python-pytest", taskfile)

            canonical = tomllib.loads(read(TOOLS))["tools"]
            mise = tomllib.loads(read(project / "mise.toml"))
            self.assertEqual(set(mise["tools"]), set(EXPECTED_TOOLS))
            for tool in EXPECTED_TOOLS:
                self.assertEqual(
                    mise["tools"][tool],
                    canonical[tool],
                    f"mise pin for {tool} does not match core/tools.toml",
                )
            self.assertEqual(mise["tools"]["ruff"], "0.17.8")
            self.assertEqual(mise["tools"]["ty"], "1.5.0")
            self.assertEqual(mise["tools"]["uv"], "0.14.0")
            self.assertNotIn("pytest", mise["tools"])
            self.assertNotIn("bun", read(project / "mise.toml").lower())
            raw_mise = tomllib.loads(read(TEMPLATE / "mise.toml.tmpl"))
            self.assertEqual(raw_mise["tools"], mise["tools"])

    def test_pyproject_uv_lock_and_stdlib_sources(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-python-meta-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)

            pyproject_text = read(project / "pyproject.toml")
            pyproject = tomllib.loads(pyproject_text)
            self.assertEqual(pyproject["project"]["name"], PROJECT_NAME)
            self.assertEqual(pyproject["project"]["version"], "0.1.0")
            self.assertIn(">=3.12", pyproject["project"]["requires-python"])
            self.assertEqual(pyproject["project"]["dependencies"], [])
            self.assertNotIn("optional-dependencies", pyproject["project"])
            self.assertEqual(pyproject["project"]["scripts"][PROJECT_NAME], "app.cli:main")
            self.assertEqual(pyproject["tool"]["uv"]["package"], False)
            for forbidden in ("pytest", "typer", "pydantic"):
                self.assertNotIn(forbidden, pyproject_text.lower())
                self.assertNotIn(
                    forbidden,
                    read(TEMPLATE / "pyproject.toml.tmpl").lower(),
                )

            uv_lock_text = read(project / "uv.lock")
            uv_lock = tomllib.loads(uv_lock_text)
            self.assertEqual(uv_lock["version"], 1)
            self.assertIn("requires-python", uv_lock)
            self.assertEqual(len(uv_lock["package"]), 1)
            package = uv_lock["package"][0]
            self.assertEqual(package["name"], PROJECT_NAME)
            self.assertEqual(package["version"], "0.1.0")
            self.assertEqual(package["source"], {"virtual": "."})
            for forbidden in ("pytest", "typer", "pydantic"):
                self.assertNotIn(forbidden, uv_lock_text.lower())

            cli_text = read(project / "src/app/cli.py")
            self.assertIn("import argparse", cli_text)
            self.assertIn(f'prog="{PROJECT_NAME}"', cli_text)
            for forbidden in ("import pytest", "import typer", "import pydantic"):
                self.assertNotIn(forbidden, cli_text)
            self.assertIn("def main(argv", cli_text)
            self.assertIn('if __name__ == "__main__":', cli_text)

            test_text = read(project / "tests/test_cli.py")
            self.assertIn("import unittest", test_text)
            self.assertEqual(len(re.findall(r"(?m)^    def test_", test_text)), 2)
            for forbidden in ("pytest", "typer", "pydantic"):
                self.assertNotIn(forbidden, test_text.lower())

            init_text = read(project / "src/app/__init__.py")
            self.assertIn(PROJECT_NAME, init_text)
            self.assertIn("__version__", init_text)

    def test_rendered_agents_readme_and_docs_surface_commit_rule_and_guidance(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-python-docs-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)

            agents_path = project / "AGENTS.md"
            agents = read(agents_path)
            self.assertEqual(
                [line for line in agents.splitlines() if line.startswith("# ")],
                ["# DevBase core agent rules"],
            )
            self.assertIn("# DevBase core agent rules", agents)
            self.assertIn("## Python agent rules", agents)
            self.assertNotIn("\n# Python agent rules", agents)
            self.assertLess(
                agents.index("# DevBase core agent rules"),
                agents.index("## Python agent rules"),
            )
            self.assertIn(PROJECT_NAME, agents)
            self.assertIn("argparse", agents)
            self.assertIn("unittest", agents)
            self.assertIn("ruff check .", agents)
            self.assertIn("ty check .", agents)
            assert_commit_rule(self, agents, agents_path)
            for line in agents.splitlines():
                self.assertLessEqual(len(line), 120, f"long rendered AGENTS line: {line}")

            readme_path = project / "README.md"
            readme = read(readme_path)
            self.assertTrue(readme.startswith(f"# {PROJECT_NAME}\n"))
            for needle in (
                "standard-library",
                "argparse",
                "unittest",
                "python3 -m unittest discover -s tests -v",
                "PYTHONPATH=src python3 -m app.cli --name DevBase",
                "uv sync",
                "uv run",
                "uv lock --check",
                "ruff check .",
                "ruff format --check .",
                "ty check .",
                "python.ruff",
                "python.ty",
                "python.uv",
                "python.pytest",
                "exclude_components",
                "duplicate linters",
                "task full",
                "dev:check-core-license-policy",
                "[profile_checks]",
                "AGENTS.md",
            ):
                self.assertIn(needle, readme, f"{needle!r} missing from Python README")
            assert_commit_rule(self, readme, readme_path)
            for line in readme.splitlines():
                self.assertLessEqual(len(line), 120, f"long rendered README line: {line}")
            self.assertNotIn("commitlint", readme.lower())

            en_path = project / "docs/en/README.md"
            ru_path = project / "docs/ru/README.md"
            en = read(en_path)
            ru = read(ru_path)
            self.assertIn("(../ru/README.md)", en)
            self.assertIn("(../en/README.md)", ru)
            self.assertIn(PROJECT_NAME, en)
            self.assertIn(PROJECT_NAME, ru)
            assert_commit_rule(self, en, en_path)
            assert_commit_rule(self, ru, ru_path)
            chooser = read(project / "CHANGELOG.md")
            self.assertIn("(changelog/en.md)", chooser)
            self.assertIn("(changelog/ru.md)", chooser)
            en_changelog = read(project / "changelog/en.md")
            ru_changelog = read(project / "changelog/ru.md")
            self.assertIn("(ru.md)", en_changelog)
            self.assertIn("(en.md)", ru_changelog)
            for text in (en_changelog, ru_changelog):
                self.assertIn("## [Unreleased]", text)
                self.assertIn("### Added", text)
            agents = read(project / "AGENTS.md")
            self.assertIn("multilingual changelog", agents)
            self.assertIn("changelog/en.md", agents)
            self.assertIn("changelog/ru.md", agents)
            self.assertIn("new required gate", agents)

    def test_rendered_python_tests_and_cli_run_offline_with_stdlib(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-python-smoke-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)

            tests = run_command(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                project,
                offline_env(),
            )
            output = combined(tests)
            self.assertEqual(tests.returncode, 0, f"rendered unittest failed:\n{output}")
            self.assertIn("test_default_greeting", output)
            self.assertIn("test_named_greeting", output)
            self.assertIn("Ran 2 tests", output)
            self.assertIn("OK", output)

            cli = run_command(
                [sys.executable, "-m", "app.cli", "--name", "DevBase"],
                project,
                offline_env({"PYTHONPATH": str(project / "src")}),
            )
            self.assertEqual(cli.returncode, 0, f"rendered CLI failed:\n{combined(cli)}")
            self.assertEqual(cli.stdout.strip(), "Hello, DevBase!")

            default_cli = run_command(
                [sys.executable, "-m", "app.cli"],
                project,
                offline_env({"PYTHONPATH": str(project / "src")}),
            )
            self.assertEqual(default_cli.returncode, 0, combined(default_cli))
            self.assertEqual(default_cli.stdout.strip(), "Hello, world!")

    def test_raw_templates_parse_as_toml_and_rendered_yaml_parses(self) -> None:
        for relative in (
            ".devbase/config.toml.tmpl",
            ".devbase/gates.toml.tmpl",
            "mise.toml.tmpl",
            "pyproject.toml.tmpl",
            "uv.lock.tmpl",
        ):
            with self.subTest(toml=relative):
                tomllib.loads(read(TEMPLATE / relative))
        raw_gates = tomllib.loads(read(TEMPLATE / ".devbase/gates.toml.tmpl"))
        self.assertEqual(raw_gates["profile_checks"], EXPECTED_PROFILE_CHECKS)

        assert_yaml_structure(
            self, TEMPLATE / "taskfile.yml.tmpl", ("version", "includes", "tasks")
        )
        with tempfile.TemporaryDirectory(prefix="devbase-python-yaml-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)
            for relative, root_keys in {
                "taskfile.yml": ("version", "includes", "tasks"),
                "lefthook.yml": ("remotes",),
                ".github/workflows/ci.yml": ("name", "on", "permissions", "jobs"),
            }.items():
                with self.subTest(yaml=relative):
                    assert_yaml_structure(self, project / relative, root_keys)


class PythonSyncCheckFixtureTests(unittest.TestCase):
    def render_python(self, output: Path) -> None:
        result = run_command(
            [
                sys.executable,
                str(BOOTSTRAP),
                "render",
                "python",
                "--project",
                PROJECT_NAME,
                "--holder",
                HOLDER,
                "--year",
                YEAR,
                "--devbase-source",
                str(ROOT),
                "--output",
                str(output),
            ],
            ROOT,
            offline_env(),
        )
        self.assertEqual(result.returncode, 0, combined(result))

    def devbase_cli(
        self, command: str, project: Path, *extra: str
    ) -> subprocess.CompletedProcess[str]:
        args = [
            sys.executable,
            str(DEVBASE),
            command,
            "--project",
            str(project),
            *extra,
        ]
        if "--devbase" not in extra:
            args.extend(["--devbase", str(ROOT), "--remote"])
        if command in ("setup", "sync") and "--expected-commit" not in extra:
            args.extend(target_args(ROOT))
        env = offline_env()
        env["XDG_CACHE_HOME"] = str(project.parent / "cache")
        return run_command(args, project, env)

    def test_isolated_sync_check_gates_fixture_is_idempotent_and_offline(self) -> None:
        self.assertTrue(BOOTSTRAP.is_file())
        self.assertTrue(DEVBASE.is_file())
        head = git_head()
        self.assertRegex(head, r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")

        with tempfile.TemporaryDirectory(prefix="devbase-python-sync-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)
            initial = snapshot_tree(project)
            self.assertEqual(set(initial), RENDERED_DESTINATIONS)
            self.assertNotIn(
                "source",
                tomllib.loads(read(project / ".devbase/config.toml"))["devbase"],
            )

            sync = self.devbase_cli("sync", project)
            self.assertEqual(sync.returncode, 0, f"fixture sync failed:\n{combined(sync)}")
            for relative in MANAGED_FILES:
                self.assertTrue(
                    (project / relative).is_file(),
                    f"missing synced fixture file: {relative}",
                )

            for relative in sorted(PROJECT_OWNED_PATHS):
                self.assertEqual(
                    (project / relative).read_bytes(),
                    initial[relative],
                    f"project-owned file changed by sync: {relative}",
                )

            manifest_path = project / ".devbase/manifest.json"
            manifest = json.loads(read(manifest_path))
            self.assertEqual(manifest["schema_version"], 3)
            self.assertRegex(manifest["runtime_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(
                {p.name for p in (project / ".devbase").iterdir()},
                {"config.toml", "gates.toml", "manifest.json"},
            )
            self.assertEqual(
                manifest["base_source"],
                {"url": "https://github.com/kisev/devbase.git", "commit": head},
            )
            self.assertRegex(manifest["base_fingerprint"], r"^[0-9a-f]{64}$")
            self.assertEqual(set(manifest["profiles"]), {"core", "ci", "python"})
            self.assertEqual(len(manifest["profiles"]), 3)
            self.assertEqual(set(manifest["components"]), EXPECTED_COMPONENTS)
            self.assertEqual(len(manifest["components"]), len(EXPECTED_COMPONENTS))
            for forbidden in (
                "python.pytest",
                "core.secrets",
                "core.vulnerabilities",
            ):
                self.assertNotIn(forbidden, manifest["components"])
            config = devbase.load_config(project / ".devbase/config.toml")
            commands = {
                check.task_name: check.command
                for check in devbase.load_profile_checks(ROOT, None, config)
            }
            for forbidden in (
                "dev:check-python-pytest",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
            ):
                self.assertNotIn(forbidden, commands)
            for managed in (
                "LICENSE",
                "ruff.toml",
                "ty.toml",
                ".github/workflows/devbase-fast.yml",
                ".github/workflows/devbase-pre-push.yml",
                ".github/workflows/devbase-full.yml",
                ".github/actions/devbase-setup/action.yml",
            ):
                self.assertIn(managed, manifest["files"])
            for owned in sorted(PROJECT_OWNED_PATHS):
                self.assertNotIn(owned, manifest["files"], f"project-owned path managed: {owned}")
            self.assertNotIn(".github/workflows/ci.yml", manifest["files"])

            license_text = read(project / "LICENSE")
            self.assertIn("MIT License", license_text)
            self.assertIn(f"Copyright (c) {YEAR} {HOLDER}", license_text)

            ruff_config = tomllib.loads(read(project / "ruff.toml"))
            self.assertEqual(ruff_config["target-version"], "py312")
            self.assertEqual(ruff_config["line-length"], 100)
            ty_config = tomllib.loads(read(project / "ty.toml"))
            self.assertEqual(ty_config["environment"]["python-version"], "3.12")
            self.assertIn(".devbase", ty_config["src"]["exclude"])

            for task_name in GENERATED_CHECK_TASKS:
                self.assertIn(task_name, commands)
            for command in (
                "ruff check .",
                "ruff format --check .",
                "ty check .",
                "uv lock --check",
                "actionlint -no-color -shellcheck= -pyflakes=",
                "zizmor --offline --format plain --no-progress --color never .github/workflows",
                'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .',
            ):
                self.assertIn(command, "\n".join(commands.values()))
            self.assertNotIn("pytest", "\n".join(commands).lower())

            generated_lefthook = devbase.render_hooks(ROOT, manifest["components"])
            self.assertIn("name: ruff-check", generated_lefthook)
            self.assertIn("name: ruff-format", generated_lefthook)
            self.assertIn("name: uv-lock", generated_lefthook)
            self.assertNotIn("pytest", generated_lefthook.lower())
            self.assertNotIn("name: ty", generated_lefthook)
            self.assertNotIn("http://", generated_lefthook)
            self.assertNotIn("https://", generated_lefthook)

            for workflow in (
                ".github/workflows/devbase-fast.yml",
                ".github/workflows/devbase-pre-push.yml",
                ".github/workflows/devbase-full.yml",
            ):
                self.assertIn("workflow_call", read(project / workflow))
            self.assertEqual(
                (project / ".github/workflows/ci.yml").read_bytes(),
                initial[".github/workflows/ci.yml"],
            )

            manifest_bytes = manifest_path.read_bytes()
            after_sync = snapshot_tree(project)
            repeat = self.devbase_cli("sync", project)
            self.assertEqual(repeat.returncode, 0, combined(repeat))
            self.assertIn("No changes", repeat.stdout)
            self.assertEqual(manifest_path.read_bytes(), manifest_bytes)
            self.assertEqual(snapshot_tree(project), after_sync)

            before_check = snapshot_tree(project)
            check = self.devbase_cli("check", project)
            self.assertEqual(check.returncode, 0, f"fixture check failed:\n{combined(check)}")
            self.assertIn("OK", check.stdout)
            self.assertNotIn("TOOL_DRIFT", combined(check))
            self.assertEqual(snapshot_tree(project), before_check)

            pinned_check = self.devbase_cli("check", project, "--devbase", str(ROOT))
            self.assertEqual(
                pinned_check.returncode,
                0,
                f"pinned fixture check failed:\n{combined(pinned_check)}",
            )
            self.assertIn("OK", pinned_check.stdout)

            before_pinned = snapshot_tree(project)
            pinned = self.devbase_cli("sync", project, "--devbase", str(ROOT))
            self.assertEqual(pinned.returncode, 0, combined(pinned))
            self.assertIn("No changes", pinned.stdout)
            self.assertEqual(snapshot_tree(project), before_pinned)

            before_dry = snapshot_tree(project)
            dry_run = self.devbase_cli("sync", project, "--dry-run")
            self.assertEqual(dry_run.returncode, 0, combined(dry_run))
            self.assertIn("No changes", dry_run.stdout)
            self.assertEqual(snapshot_tree(project), before_dry)

            gates = self.devbase_cli("gates", project)
            self.assertEqual(gates.returncode, 0, combined(gates))
            self.assertEqual(gates.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
