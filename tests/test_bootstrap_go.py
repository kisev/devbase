"""Offline tests for the Go bootstrap template, agent rules and sync fixture."""

from __future__ import annotations

import json
import os
import re
import shlex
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
TEMPLATE = ROOT / "templates" / "bootstrap" / "go"
AGENT = ROOT / "templates" / "agents" / "go.md"
BASE_SOURCE_URL = "https://github.com/kisev/devbase.git"
FULL_COMMIT_RE = re.compile(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")
PLACEHOLDER_RE = re.compile(r"@@[^@\r\n]*@@")
ALLOWED_PLACEHOLDERS = {
    "@@PROJECT_NAME@@",
    "@@DEVBASE_TASKFILE_SHA256@@",
    "@@COPYRIGHT_HOLDER@@",
    "@@COPYRIGHT_YEAR@@",
}
LONG_SOURCE = "/srv/workspace/" + "/".join(["devbase-segment"] * 5) + "/checkout"
SECRET_PATTERNS = [
    ("aws_access_key", re.compile("AKIA" + r"[0-9A-Z]{16}")),
    ("github_token", re.compile("gh" + "[pousr]_" + r"[A-Za-z0-9]{20,}")),
    ("gitlab_token", re.compile("glpat" + "-" + r"[A-Za-z0-9_-]{20,}")),
    ("openai_style_key", re.compile("sk" + "-" + r"[A-Za-z0-9]{20,}")),
    ("slack_token", re.compile("xox" + "[baprs]" + "-" + r"[A-Za-z0-9-]{10,}")),
    ("npm_token", re.compile("npm" + "_" + r"[A-Za-z0-9]{20,}")),
    ("private_key", re.compile("-----BEGIN " + r"[A-Z ]*PRIVATE KEY-----")),
]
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

TEMPLATE_FILES = {
    "go.mod.tmpl",
    "cmd/app/main.go.tmpl",
    "internal/app/app.go.tmpl",
    "internal/app/app_test.go.tmpl",
    "README.md.tmpl",
    ".devbase/config.toml.tmpl",
    ".devbase/gates.toml.tmpl",
    "taskfile.yml.tmpl",
    "mise.toml.tmpl",
}
RENDERED_FILES = {
    ".devbase/config.toml",
    ".devbase/gates.toml",
    ".github/workflows/ci.yml",
    "AGENTS.md",
    "CHANGELOG.md",
    "README.md",
    "changelog/en.md",
    "changelog/ru.md",
    "cmd/app/main.go",
    "docs/en/README.md",
    "docs/ru/README.md",
    "go.mod",
    "internal/app/app.go",
    "internal/app/app_test.go",
    "lefthook.yml",
    "mise.toml",
    "taskfile.yml",
}
PROJECT_OWNED_PATHS = (
    ".devbase/config.toml",
    ".devbase/gates.toml",
    ".github/workflows/ci.yml",
    "AGENTS.md",
    "CHANGELOG.md",
    "README.md",
    "changelog/en.md",
    "changelog/ru.md",
    "cmd/app/main.go",
    "docs/en/README.md",
    "docs/ru/README.md",
    "go.mod",
    "internal/app/app.go",
    "internal/app/app_test.go",
    "lefthook.yml",
    "mise.toml",
    "taskfile.yml",
)
EXPECTED_PROFILE_CHECKS = {
    "core.sync-check": "devbase-check",
    "core.lefthook-validate": "lefthook-validate",
    "core.license-policy": "dev:check-core-license-policy",
    "ci.actionlint": "dev:check-ci-actionlint",
    "ci.zizmor": "dev:check-ci-zizmor",
    "go.gofmt": "dev:check-go-gofmt",
    "go.vet": "dev:check-go-vet",
    "go.staticcheck": "dev:check-go-staticcheck",
    "go.govulncheck": "dev:check-go-govulncheck",
}
EXPECTED_TIERS = {
    "required": {
        "devbase-check",
        "lefthook-validate",
        "dev:check-ci-actionlint",
        "dev:check-ci-zizmor",
        "dev:check-core-license-policy",
        "test",
        "dev:check-go-gofmt",
        "dev:check-go-vet",
        "dev:check-go-staticcheck",
        "dev:check-go-govulncheck",
    },
    "fast": {
        "devbase-check",
        "lefthook-validate",
        "dev:check-ci-actionlint",
        "dev:check-ci-zizmor",
        "dev:check-go-gofmt",
        "dev:check-go-vet",
        "dev:check-go-staticcheck",
    },
    "pre-push": {
        "devbase-check",
        "lefthook-validate",
        "dev:check-ci-actionlint",
        "dev:check-ci-zizmor",
        "test",
        "dev:check-core-license-policy",
        "dev:check-go-gofmt",
        "dev:check-go-vet",
        "dev:check-go-staticcheck",
    },
    "full": {
        "devbase-check",
        "lefthook-validate",
        "dev:check-ci-actionlint",
        "dev:check-ci-zizmor",
        "test",
        "dev:check-core-license-policy",
        "dev:check-go-gofmt",
        "dev:check-go-vet",
        "dev:check-go-staticcheck",
        "dev:check-go-govulncheck",
    },
}
EXPECTED_TOOLS = {
    "task": "3.55.0",
    "lefthook": "2.3.3",
    "python": "3.15.3",
    "gitleaks": "8.30.1",
    "trivy": "0.77.0",
    "aqua:jqlang/jq": "1.8.2",
    "aqua:rhysd/actionlint": "1.7.12",
    "aqua:zizmorcore/zizmor": "1.33.1",
    "go": "1.27.5",
    "staticcheck": "2026.2.2",
    "go:golang.org/x/vuln/cmd/govulncheck": "1.11.0",
}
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
    "go.fmt",
    "go.vet",
    "go.staticcheck",
    "go.govulncheck",
]
EXPECTED_GENERATED_TASKS = (
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    "dev:check-core-license-policy",
    "dev:check-go-gofmt",
    "dev:check-go-vet",
    "dev:check-go-staticcheck",
    "dev:check-go-govulncheck",
)
EXPECTED_MANAGED_FILES = {
    ".editorconfig",
    "LICENSE",
    ".github/workflows/devbase-fast.yml",
    ".github/workflows/devbase-pre-push.yml",
    ".github/workflows/devbase-full.yml",
    ".github/workflows/devbase-security.yml",
    ".github/workflows/devbase-docs-site.yml",
    ".github/actions/devbase-setup/action.yml",
}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def offline_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = os.environ.copy()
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
    env["PYTHONDONTWRITEBYTECODE"] = "1"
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


def render_args(
    output: Path,
    *,
    project: str = "demo-app",
    holder: str = "Example Organization",
    year: str = "2026",
    devbase_source: str = LONG_SOURCE,
) -> list[str]:
    return [
        sys.executable,
        str(BOOTSTRAP),
        "render",
        "go",
        "--project",
        project,
        "--holder",
        holder,
        "--year",
        year,
        "--devbase-source",
        devbase_source,
        "--output",
        str(output),
    ]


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


class BootstrapGoTemplateTests(unittest.TestCase):
    def test_template_and_agent_files_exist_without_secrets_or_unknown_placeholders(
        self,
    ) -> None:
        self.assertTrue(TEMPLATE.is_dir(), f"missing Go template tree: {TEMPLATE}")
        actual = {
            path.relative_to(TEMPLATE).as_posix() for path in TEMPLATE.rglob("*") if path.is_file()
        }
        self.assertEqual(actual, TEMPLATE_FILES)
        self.assertTrue(AGENT.is_file(), f"missing Go agent rules: {AGENT}")
        paths = [TEMPLATE / relative for relative in sorted(TEMPLATE_FILES)]
        paths.append(AGENT)
        for path in paths:
            text = read(path)
            self.assertTrue(text.strip(), f"empty Go template or agent file: {path}")
            assert_no_secrets(self, path, text)
            for token in PLACEHOLDER_RE.findall(text):
                self.assertIn(token, ALLOWED_PLACEHOLDERS, f"unknown placeholder {token} in {path}")
            if path in (TEMPLATE / "README.md.tmpl", AGENT):
                for line in text.splitlines():
                    self.assertLessEqual(len(line), 120, f"long line in {path}: {line}")
            lowered = text.lower()
            self.assertNotIn("core.secrets", lowered)
            self.assertNotIn("core.vulnerabilities", lowered)
            self.assertNotIn("commitlint", lowered)

        raw_config = tomllib.loads(read(TEMPLATE / ".devbase" / "config.toml.tmpl"))
        self.assertEqual(raw_config["devbase"]["profiles"], ["core", "ci", "go"])
        self.assertNotIn("spdx", raw_config["license"])
        raw_gates = tomllib.loads(read(TEMPLATE / ".devbase" / "gates.toml.tmpl"))
        self.assertEqual(raw_gates["profile_checks"], EXPECTED_PROFILE_CHECKS)
        raw_mise = tomllib.loads(read(TEMPLATE / "mise.toml.tmpl"))
        self.assertEqual(raw_mise["tools"], EXPECTED_TOOLS)

    def test_render_is_deterministic_offline_and_meets_go_contract(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-bootstrap-go-") as tmp:
            base = Path(tmp)
            first = base / "first"
            second = base / "second"
            env = offline_env()
            proc_one = run_command(render_args(first), ROOT, env)
            proc_two = run_command(render_args(second), ROOT, env)
            self.assertEqual(proc_one.returncode, 0, combined(proc_one))
            self.assertEqual(proc_two.returncode, 0, combined(proc_two))
            self.assertEqual(snapshot_tree(first), snapshot_tree(second))
            self.assertEqual(set(snapshot_tree(first)), RENDERED_FILES)
            self.assertFalse(any(path.endswith(".tmpl") for path in snapshot_tree(first)))

            for path in sorted(first.rglob("*")):
                if not path.is_file():
                    continue
                text = read(path)
                self.assertIsNone(
                    PLACEHOLDER_RE.search(text),
                    f"unresolved placeholder in {path.relative_to(first)}",
                )
                assert_no_secrets(self, path, text)
                lowered = text.lower()
                self.assertNotIn("core.secrets", lowered)
                self.assertNotIn("core.vulnerabilities", lowered)

            for config_path in (
                first / ".devbase" / "config.toml",
                first / ".devbase" / "gates.toml",
                first / "mise.toml",
                first / "taskfile.yml",
                first / "lefthook.yml",
                first / ".github" / "workflows" / "ci.yml",
            ):
                self.assertNotIn("commitlint", read(config_path).lower(), f"in {config_path}")

            go_mod = read(first / "go.mod")
            self.assertEqual(go_mod, "module example.com/demo-app\n\ngo 1.27.5\n")
            self.assertNotRegex(go_mod, r"(?m)^\s*require\b")
            self.assertNotIn("github.com/", go_mod)
            self.assertFalse((first / "go.sum").exists())
            self.assertFalse((first / "go.work").exists())

            main_text = read(first / "cmd/app/main.go")
            self.assertIn('"example.com/demo-app/internal/app"', main_text)
            self.assertIn("os.Args[1:]", main_text)
            self.assertIn("os.Stdout", main_text)
            app_text = read(first / "internal/app/app.go")
            for needle in (
                '"flag"',
                '"fmt"',
                '"io"',
                'flag.NewFlagSet("demo-app"',
                'flags.String("name", "world"',
                "func Greeting(",
                "func Run(",
            ):
                self.assertIn(needle, app_text)
            test_text = read(first / "internal/app/app_test.go")
            for needle in (
                '"testing"',
                "func TestRunDefaultGreeting(",
                "func TestRunNamedGreeting(",
                "func TestRunRejectsUnknownFlag(",
                'Run([]string{"--unknown"}',
                "code != 2",
                "Hello, world!",
                "Hello, DevBase!",
            ):
                self.assertIn(needle, test_text)
            for forbidden in ('"github.com/', "cobra", "pflag", "urfave", "kong", "testify"):
                for path in (
                    first / "go.mod",
                    first / "cmd/app/main.go",
                    first / "internal/app/app.go",
                    first / "internal/app/app_test.go",
                ):
                    self.assertNotIn(forbidden, read(path).lower(), f"{forbidden} in {path}")

            config = tomllib.loads(read(first / ".devbase" / "config.toml"))
            self.assertEqual(config["devbase"]["profiles"], ["core", "ci", "go"])
            self.assertEqual(config["devbase"]["components"], [])
            self.assertEqual(config["devbase"]["exclude_components"], [])
            self.assertNotIn("source", config["devbase"])
            self.assertEqual(config["devbase"]["extensions"], [])
            self.assertNotIn("spdx", config["license"])
            self.assertEqual(config["license"]["copyright_holder"], "Example Organization")
            self.assertEqual(config["license"]["copyright_year"], "2026")
            self.assertEqual(set(config["license"]), {"copyright_holder", "copyright_year"})
            self.assertEqual(config["overrides"].get("exclude"), [])
            self.assertEqual(config["overrides"].get("excluded_tools"), [])

            gates = tomllib.loads(read(first / ".devbase" / "gates.toml"))
            self.assertEqual(gates["profile_checks"], EXPECTED_PROFILE_CHECKS)
            self.assertNotIn("core.secrets", gates["profile_checks"])
            self.assertNotIn("core.vulnerabilities", gates["profile_checks"])
            for tier, expected in EXPECTED_TIERS.items():
                self.assertEqual(set(gates[tier]), expected, f"unexpected {tier} tier")
            self.assertNotIn("dev:check-core-license-policy", gates["fast"])
            self.assertIn("dev:check-core-license-policy", gates["required"])
            self.assertIn("dev:check-core-license-policy", gates["pre-push"])
            self.assertIn("dev:check-core-license-policy", gates["full"])
            for ci_task in ("dev:check-ci-actionlint", "dev:check-ci-zizmor"):
                for tier in ("required", "fast", "pre-push", "full"):
                    self.assertIn(ci_task, gates[tier])
            for go_task in (
                "dev:check-go-gofmt",
                "dev:check-go-vet",
                "dev:check-go-staticcheck",
            ):
                for tier in ("required", "fast", "pre-push", "full"):
                    self.assertIn(go_task, gates[tier])
            self.assertIn("dev:check-go-govulncheck", gates["required"])
            self.assertIn("dev:check-go-govulncheck", gates["full"])
            for tier in ("fast", "pre-push"):
                self.assertNotIn("dev:check-go-govulncheck", gates[tier])
            for tier in ("required", "pre-push", "full"):
                self.assertIn("test", gates[tier])
            self.assertNotIn("test", gates["fast"])
            for task_name in gates["required"]:
                self.assertIn(task_name, gates["full"])
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(task_name, gates["full"])

            mise = tomllib.loads(read(first / "mise.toml"))
            self.assertEqual(mise["tools"], EXPECTED_TOOLS)
            self.assertNotIn("bun", read(first / "mise.toml").lower())
            canonical = tomllib.loads(read(ROOT / "core" / "tools.toml"))
            for tool, version in EXPECTED_TOOLS.items():
                self.assertEqual(canonical["tools"][tool], version, f"canonical pin drift: {tool}")

            taskfile = read(first / "taskfile.yml")
            self.assertIn(
                "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'",
                taskfile,
            )
            self.assertIn("flatten: true", taskfile)
            self.assertNotIn(".devbase/taskfile.yml", taskfile)
            self.assertNotIn("remotes:", taskfile)
            self.assertIn("go test ./...", task_block(taskfile, "test"))
            fast_calls = task_calls(task_block(taskfile, "fast"))
            self.assertEqual(
                fast_calls,
                {
                    "devbase-check",
                    "lefthook-validate",
                    "dev:check-ci-actionlint",
                    "dev:check-ci-zizmor",
                    "dev:check-go-gofmt",
                    "dev:check-go-vet",
                    "dev:check-go-staticcheck",
                },
            )
            pre_push_calls = task_calls(task_block(taskfile, "pre-push"))
            self.assertEqual(
                pre_push_calls,
                {"fast", "test", "dev:check-core-license-policy"},
            )
            full_calls = task_calls(task_block(taskfile, "full"))
            self.assertEqual(
                full_calls,
                {"fast", "test", "dev:check-core-license-policy", "dev:check-go-govulncheck"},
            )
            full_expanded = expand_tasks(taskfile, "full")
            for task_name in gates["required"]:
                self.assertIn(task_name, full_expanded)
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(task_name, full_expanded)
            fast_expanded = expand_tasks(taskfile, "fast")
            for excluded in (
                "dev:check-core-license-policy",
                "dev:check-go-govulncheck",
                "test",
            ):
                self.assertNotIn(excluded, fast_expanded)
            pre_push_expanded = expand_tasks(taskfile, "pre-push")
            self.assertNotIn("dev:check-go-govulncheck", pre_push_expanded)
            self.assertNotIn("dev:check-go-govulncheck", task_block(taskfile, "fast"))
            self.assertNotIn("dev:check-go-govulncheck", task_block(taskfile, "pre-push"))
            for commit_gate in ("commit-msg", "commitlint"):
                self.assertNotIn(commit_gate, taskfile.lower())

            readme_path = first / "README.md"
            readme = read(readme_path)
            readme_lower = re.sub(r"\s+", " ", readme.lower())
            for needle in (
                "demo-app",
                "https://github.com/kisev/devbase.git",
                "task dev:setup",
                "no local devbase checkout is required",
                "example organization",
                "1.27.5",
                "2026.2.2",
                "1.11.0",
                "standard library first",
                "`flag`",
                "`testing`",
                "cmd/app",
                "internal/app",
                "gofmt -l .",
                "gofmt -w .",
                "go vet ./...",
                "staticcheck ./...",
                "govulncheck ./...",
                "go test ./...",
                "`full`",
                "vulnerability database",
                "network access",
                "offline",
                "module cache",
                "local vulnerability database",
                "`-db`",
                "mirror",
                "unreachable",
                "failure",
                "never a passing scan",
                "core.license-policy",
                "go.mod",
                "go.sum",
                "secrets",
                "environment variables",
                "permissive",
                "[profile_checks]",
                "cobra",
                "pflag",
                "urfave/cli",
                "kong",
                "ci.actionlint",
                "ci.zizmor",
                "pre-push",
            ):
                self.assertIn(needle, readme_lower, f"{needle!r} missing from Go README")
            self.assertNotIn("spdx", readme_lower)
            assert_commit_rule(self, readme, readme_path)

            agents_path = first / "AGENTS.md"
            agents = read(agents_path)
            self.assertEqual(
                [line for line in agents.splitlines() if line.startswith("# ")],
                ["# DevBase core agent rules"],
            )
            self.assertIn("# DevBase core agent rules", agents)
            self.assertIn("## Go agent rules", agents)
            self.assertNotIn("\n# Go agent rules", agents)
            self.assertLess(
                agents.index("# DevBase core agent rules"),
                agents.index("## Go agent rules"),
            )
            self.assertIn("Project: `demo-app`.", agents)
            self.assertIn("demo-app", agents.split("## Go agent rules", 1)[1])
            self.assertIn("`flag`", agents)
            self.assertIn("go vet ./...", agents)
            self.assertIn("govulncheck ./...", agents)
            assert_commit_rule(self, agents, agents_path)

            for locale in ("en", "ru"):
                doc_path = first / "docs" / locale / "README.md"
                doc = read(doc_path)
                self.assertIn("demo-app", doc)
                self.assertIn("https://github.com/kisev/devbase.git", doc)
                self.assertIn("task dev:setup", doc)
                assert_commit_rule(self, doc, doc_path)
            self.assertIn("(../ru/README.md)", read(first / "docs/en/README.md"))
            self.assertIn("(../en/README.md)", read(first / "docs/ru/README.md"))
            chooser = read(first / "CHANGELOG.md")
            self.assertIn("(changelog/en.md)", chooser)
            self.assertIn("(changelog/ru.md)", chooser)
            en_changelog = read(first / "changelog/en.md")
            ru_changelog = read(first / "changelog/ru.md")
            self.assertIn("(ru.md)", en_changelog)
            self.assertIn("(en.md)", ru_changelog)
            for text in (en_changelog, ru_changelog):
                self.assertIn("## [Unreleased]", text)
                self.assertIn("### Added", text)
            agents = read(first / "AGENTS.md")
            self.assertIn("multilingual changelog", agents)
            self.assertIn("changelog/en.md", agents)
            self.assertIn("changelog/ru.md", agents)
            self.assertIn("new required gate", agents)

    def test_go_agent_rules_cover_required_guidance(self) -> None:
        text = read(AGENT)
        self.assertTrue(text.startswith("# Go agent rules\n"))
        flat = re.sub(r"\s+", " ", text)
        for needle in (
            "@@PROJECT_NAME@@",
            "standard-library",
            "`flag`",
            "`testing`",
            "go.mod",
            "cmd/app/main.go",
            "internal/app/",
            "mise.toml",
            "gofmt -l .",
            "gofmt -w .",
            "go vet ./...",
            "staticcheck ./...",
            "go test ./...",
            "govulncheck ./...",
            "full",
            "fast",
            "pre-push",
            "vulnerability database",
            "module cache",
            "local vulnerability database",
            "`-db`",
            "mirror",
            "unreachable",
            "passing scan",
            "core.license-policy",
            "permissive",
            "secrets",
            "environment variables",
            "[profile_checks]",
            "ci.actionlint",
            "ci.zizmor",
            "cobra",
            "urfave/cli",
            "Conventional Commits 1.0.0",
        ):
            self.assertIn(needle, flat, f"{needle!r} missing from Go agent rules")

    def test_rendered_yaml_and_toml_parse(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-bootstrap-go-parse-") as tmp:
            project = Path(tmp) / "project"
            proc = run_command(render_args(project), ROOT)
            self.assertEqual(proc.returncode, 0, combined(proc))
            for relative in (
                ".devbase/config.toml",
                ".devbase/gates.toml",
                "mise.toml",
            ):
                with self.subTest(toml=relative):
                    tomllib.loads(read(project / relative))
            for path, root_keys in (
                (project / "taskfile.yml", ("version", "includes", "tasks")),
                (project / "lefthook.yml", ("remotes",)),
                (
                    project / ".github/workflows/ci.yml",
                    ("name", "on", "permissions", "jobs"),
                ),
                (
                    TEMPLATE / "taskfile.yml.tmpl",
                    ("version", "includes", "tasks"),
                ),
            ):
                with self.subTest(yaml=path.name):
                    assert_yaml_structure(self, path, root_keys)


class BootstrapGoFixtureTests(unittest.TestCase):
    def _source_commit(self, env: dict[str, str]) -> str:
        result = run_command(["git", "-C", str(ROOT), "rev-parse", "HEAD"], ROOT, env)
        self.assertEqual(result.returncode, 0, combined(result))
        commit = result.stdout.strip()
        self.assertRegex(commit, FULL_COMMIT_RE)
        return commit

    def test_isolated_sync_check_gates_without_go_or_network_invocation(self) -> None:
        self.assertTrue(DEVBASE.is_file(), f"missing DevBase engine: {DEVBASE}")
        with tempfile.TemporaryDirectory(prefix="devbase-bootstrap-go-fixture-") as tmp:
            base = Path(tmp)
            project = base / "project"
            env = offline_env()
            env["XDG_CACHE_HOME"] = str(base / "cache")
            render = run_command(
                render_args(project, devbase_source=str(ROOT)),
                ROOT,
                env,
            )
            self.assertEqual(render.returncode, 0, combined(render))
            before = {relative: read(project / relative) for relative in PROJECT_OWNED_PATHS}

            sentinel_bin = base / "sentinel-bin"
            sentinel_bin.mkdir()
            log_path = base / "tool-invocations.log"
            for binary in ("go", "gofmt", "staticcheck", "govulncheck", "curl", "wget"):
                script = sentinel_bin / binary
                script.write_text(
                    "#!/bin/sh\n"
                    f"printf '%s\\n' {shlex.quote(binary)} >> {shlex.quote(str(log_path))}\n"
                    "exit 97\n",
                    encoding="utf-8",
                )
                script.chmod(0o755)
            env["PATH"] = f"{sentinel_bin}{os.pathsep}{env.get('PATH', '')}"

            dry_run = run_command(
                [
                    sys.executable,
                    str(DEVBASE),
                    "sync",
                    "--project",
                    str(project),
                    "--devbase",
                    str(ROOT),
                    "--remote",
                    *target_args(ROOT),
                    "--dry-run",
                ],
                project,
                env,
            )
            self.assertEqual(dry_run.returncode, 0, combined(dry_run))
            self.assertIn("CREATE LICENSE", dry_run.stdout)
            for relative in (
                "LICENSE",
                ".editorconfig",
                ".devbase/manifest.json",
            ):
                self.assertFalse((project / relative).exists(), f"dry-run wrote {relative}")
            for relative in PROJECT_OWNED_PATHS:
                self.assertEqual(read(project / relative), before[relative])

            sync = run_command(
                [
                    sys.executable,
                    str(DEVBASE),
                    "sync",
                    "--project",
                    str(project),
                    "--devbase",
                    str(ROOT),
                    "--remote",
                    *target_args(ROOT),
                ],
                project,
                env,
            )
            self.assertEqual(sync.returncode, 0, combined(sync))
            for relative in EXPECTED_MANAGED_FILES:
                self.assertTrue((project / relative).is_file(), f"missing synced file: {relative}")
            self.assertFalse((project / "go.sum").exists())

            commit = self._source_commit(env)
            manifest = json.loads(read(project / ".devbase" / "manifest.json"))
            self.assertEqual(manifest["schema_version"], 3)
            self.assertRegex(manifest["runtime_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(
                {p.name for p in (project / ".devbase").iterdir()},
                {"config.toml", "gates.toml", "manifest.json"},
            )
            self.assertEqual(
                manifest["base_source"],
                {"url": BASE_SOURCE_URL, "commit": commit},
            )
            self.assertEqual(manifest["base_revision"], commit)
            self.assertRegex(manifest["base_fingerprint"], r"^[0-9a-f]{64}$")
            self.assertEqual(manifest["profiles"], ["core", "ci", "go"])
            self.assertEqual(manifest["components"], EXPECTED_COMPONENTS)
            for forbidden_component in ("core.secrets", "core.vulnerabilities"):
                self.assertNotIn(forbidden_component, manifest["components"])
            self.assertEqual(set(manifest["files"]), EXPECTED_MANAGED_FILES)
            for destination, entry in manifest["files"].items():
                for key in ("source", "profile", "tool", "sha256"):
                    self.assertIsInstance(
                        entry.get(key), str, f"bad manifest entry {destination}.{key}"
                    )

            license_text = read(project / "LICENSE")
            self.assertIn("MIT License", license_text)
            self.assertIn("Copyright (c) 2026 Example Organization", license_text)

            config = devbase.load_config(project / ".devbase/config.toml")
            commands = {
                check.task_name: check.command
                for check in devbase.load_profile_checks(ROOT, None, config)
            }
            for task_name in EXPECTED_GENERATED_TASKS:
                with self.subTest(task=task_name):
                    self.assertIn(task_name, commands)
            for command in (
                "gofmt -l .",
                "go vet ./...",
                "staticcheck ./...",
                "govulncheck ./...",
            ):
                self.assertIn(command, "\n".join(commands.values()))
            for stale in ("core.secrets", "core.vulnerabilities"):
                self.assertNotIn(stale, commands)
            self.assertNotIn("dev:check-core-secrets", commands)
            self.assertNotIn("dev:check-core-vulnerabilities", commands)

            generated_lefthook = devbase.render_hooks(ROOT, manifest["components"])
            self.assertIn("- name: gofmt", generated_lefthook)
            self.assertIn('glob: "*.go"', generated_lefthook)
            self.assertIn("gofmt -l {staged_files}", generated_lefthook)
            self.assertNotIn("govulncheck", generated_lefthook)
            self.assertNotIn("staticcheck", generated_lefthook)
            self.assertNotIn("go vet", generated_lefthook)

            for relative in PROJECT_OWNED_PATHS:
                self.assertEqual(
                    read(project / relative),
                    before[relative],
                    f"project-owned file changed by sync: {relative}",
                )

            after_sync = snapshot_tree(project)
            repeat = run_command(
                [
                    sys.executable,
                    str(DEVBASE),
                    "sync",
                    "--project",
                    str(project),
                    "--devbase",
                    str(ROOT),
                    "--remote",
                    *target_args(ROOT),
                ],
                project,
                env,
            )
            self.assertEqual(repeat.returncode, 0, combined(repeat))
            self.assertIn("No changes", repeat.stdout)
            self.assertEqual(snapshot_tree(project), after_sync)

            dry_noop = run_command(
                [
                    sys.executable,
                    str(DEVBASE),
                    "sync",
                    "--project",
                    str(project),
                    "--devbase",
                    str(ROOT),
                    "--remote",
                    *target_args(ROOT),
                    "--dry-run",
                ],
                project,
                env,
            )
            self.assertEqual(dry_noop.returncode, 0, combined(dry_noop))
            self.assertIn("No changes", dry_noop.stdout)
            self.assertEqual(snapshot_tree(project), after_sync)

            pinned = run_command(
                [
                    sys.executable,
                    str(DEVBASE),
                    "sync",
                    "--project",
                    str(project),
                    "--devbase",
                    str(ROOT),
                ],
                project,
                env,
            )
            self.assertEqual(pinned.returncode, 0, combined(pinned))
            self.assertIn("No changes", pinned.stdout)
            self.assertEqual(snapshot_tree(project), after_sync)

            check = run_command(
                [
                    sys.executable,
                    str(DEVBASE),
                    "check",
                    "--project",
                    str(project),
                    "--devbase",
                    str(ROOT),
                    "--remote",
                    *target_args(ROOT),
                ],
                project,
                env,
            )
            self.assertEqual(check.returncode, 0, combined(check))
            self.assertEqual(check.stdout.strip(), "OK")
            self.assertEqual(snapshot_tree(project), after_sync)

            gates = run_command(
                [
                    sys.executable,
                    str(DEVBASE),
                    "gates",
                    "--project",
                    str(project),
                    "--devbase",
                    str(ROOT),
                    "--remote",
                    *target_args(ROOT),
                ],
                project,
                env,
            )
            self.assertEqual(gates.returncode, 0, combined(gates))
            self.assertEqual(gates.stdout.strip(), "ok")

            self.assertNotIn("@@", "".join(text for text in before.values()))
            self.assertFalse(
                log_path.exists(),
                log_path.read_text(encoding="utf-8") if log_path.exists() else "",
            )


if __name__ == "__main__":
    unittest.main()
