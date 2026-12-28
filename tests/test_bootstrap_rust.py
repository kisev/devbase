"""Offline contract tests for the Rust bootstrap template and Rust agent rules."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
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
BOOTSTRAP_ROOT = REPO / "templates" / "bootstrap"
COMMON = BOOTSTRAP_ROOT / "_common"
TEMPLATE_DIR = BOOTSTRAP_ROOT / "rust"
RUST_AGENT = REPO / "templates" / "agents" / "rust.md"
CORE_AGENT = REPO / "templates" / "agents" / "core.md"
DENY_STACK_TEMPLATE = REPO / "stacks" / "rust" / "files" / "deny.toml.tmpl"
CANONICAL_TOOLS = REPO / "core" / "tools.toml"

TEMPLATE_FILES = {
    ".config/nextest.toml",
    ".devbase/config.toml.tmpl",
    ".devbase/gates.toml.tmpl",
    "Cargo.toml.tmpl",
    "README.md.tmpl",
    "deny.toml",
    "mise.toml.tmpl",
    "src/lib.rs",
    "src/main.rs.tmpl",
    "taskfile.yml.tmpl",
    "tests/cli.rs.tmpl",
}
RUST_DESTINATIONS = {
    ".config/nextest.toml",
    ".devbase/config.toml",
    ".devbase/gates.toml",
    "Cargo.toml",
    "README.md",
    "deny.toml",
    "mise.toml",
    "src/lib.rs",
    "src/main.rs",
    "taskfile.yml",
    "tests/cli.rs",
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
    "AGENTS.md",
}
EXPECTED_RENDERED_FILES = COMMON_DESTINATIONS | RUST_DESTINATIONS
EXPECTED_TOOLS = {
    "task": "3.55.0",
    "lefthook": "2.3.3",
    "python": "3.15.3",
    "gitleaks": "8.30.1",
    "trivy": "0.77.0",
    "aqua:rhysd/actionlint": "1.7.12",
    "aqua:zizmorcore/zizmor": "1.33.1",
    "rust": "1.100.1",
    "cargo-nextest": "0.9.154",
    "cargo-deny": "0.22.3",
}
EXPECTED_PROFILE_CHECKS = {
    "core.sync-check": "devbase-check",
    "core.lefthook-validate": "lefthook-validate",
    "core.license-policy": "dev:check-core-license-policy",
    "ci.actionlint": "dev:check-ci-actionlint",
    "ci.zizmor": "dev:check-ci-zizmor",
    "rust.rustfmt": "dev:check-rust-rustfmt",
    "rust.clippy": "dev:check-rust-clippy",
    "rust.nextest": "dev:check-rust-nextest",
    "rust.deny": "dev:check-rust-deny",
}
REQUIRED_TASKS = {
    "devbase-check",
    "lefthook-validate",
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    "dev:check-core-license-policy",
    "test",
    "dev:check-rust-rustfmt",
    "dev:check-rust-clippy",
    "dev:check-rust-nextest",
    "dev:check-rust-deny",
}
FAST_TASKS = {
    "devbase-check",
    "lefthook-validate",
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    "dev:check-rust-rustfmt",
}
PRE_PUSH_TASKS = REQUIRED_TASKS
FULL_TASKS = REQUIRED_TASKS
EXPECTED_COMPONENTS = [
    "core.sync",
    "core.taskfile",
    "core.lefthook",
    "core.editorconfig",
    "core.license",
    "core.license-policy",
    "rust.rustfmt",
    "rust.clippy",
    "rust.nextest",
    "rust.deny",
    "ci.actionlint",
    "ci.zizmor",
    "ci.github",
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
CRATES_IO_INDEX = "https://github.com/rust-lang/crates.io-index"
BASE_SOURCE_URL = "https://github.com/kisev/devbase.git"
FULL_COMMIT_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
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
    script: Path,
    output: Path,
    *,
    devbase_source: str = LONG_SOURCE,
    project: str = "sample-project",
    holder: str = "Sample Holder",
    year: str = "2026",
) -> list[str]:
    return [
        sys.executable,
        str(script),
        "render",
        "rust",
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


def render_rust(
    output: Path,
    *,
    script: Path = BOOTSTRAP_SCRIPT,
    cwd: Path = REPO,
    devbase_source: str = LONG_SOURCE,
) -> subprocess.CompletedProcess[str]:
    return run_command(
        render_args(script, output, devbase_source=devbase_source),
        cwd,
        offline_env(),
    )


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


def assert_no_secret_patterns(test: unittest.TestCase, path: Path) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return
    for name, pattern in SECRET_PATTERNS:
        test.assertIsNone(
            pattern.search(text),
            f"secret pattern {name} matched in {path}",
        )


def assert_no_stale_claims(test: unittest.TestCase, text: str, where: str) -> None:
    lowered = text.lower()
    for stale in ("core.secrets", "core.vulnerabilities", "spdx", "core/license-policy.toml"):
        test.assertNotIn(stale, lowered, f"stale reference {stale!r} in {where}")


def make_isolated_source(root: Path, env: dict[str, str]) -> tuple[Path, str]:
    source = root / "fixture-source"
    (source / "scripts").mkdir(parents=True)
    shutil.copy2(REPO / "scripts/devbase_hooks.py", source / "scripts")
    shutil.copytree(REPO / "remote", source / "remote")
    (source / "core").mkdir(parents=True)
    shutil.copy2(DEVBASE_SCRIPT, source / "scripts" / "devbase.py")
    shutil.copy2(BOOTSTRAP_SCRIPT, source / "scripts" / "bootstrap.py")
    shutil.copy2(CANONICAL_TOOLS, source / "core" / "tools.toml")
    for relative in (
        "stacks/core",
        "stacks/ci",
        "stacks/rust",
        "packs/licenses",
        "templates/hooks",
    ):
        shutil.copytree(
            REPO / relative,
            source / relative,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    shutil.copytree(COMMON, source / "templates" / "bootstrap" / "_common")
    shutil.copytree(TEMPLATE_DIR, source / "templates" / "bootstrap" / "rust")
    agents = source / "templates" / "agents"
    agents.mkdir(parents=True)
    shutil.copy2(CORE_AGENT, agents / "core.md")
    shutil.copy2(RUST_AGENT, agents / "rust.md")

    git = ["git", "-C", str(source)]
    for args in (
        ["init", "-q"],
        ["add", "-A"],
        [
            "-c",
            "user.name=DevBase Test",
            "-c",
            "user.email=devbase-test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "-m",
            "fixture source",
        ],
    ):
        proc = run_command([*git, *args], root, env)
        if proc.returncode != 0:
            raise AssertionError(f"git {' '.join(args)} failed: {combined(proc)}")
    revision = run_command([*git, "rev-parse", "HEAD"], root, env)
    if revision.returncode != 0:
        raise AssertionError(f"git rev-parse HEAD failed: {combined(revision)}")
    commit = revision.stdout.strip()
    if not FULL_COMMIT_RE.fullmatch(commit):
        raise AssertionError(f"unexpected fixture commit: {commit!r}")
    return source, commit


class RustTemplateStaticTests(unittest.TestCase):
    def test_template_agent_presence_no_secrets_and_supported_placeholders(self) -> None:
        actual = {
            path.relative_to(TEMPLATE_DIR).as_posix()
            for path in TEMPLATE_DIR.rglob("*")
            if path.is_file()
        }
        self.assertEqual(actual, TEMPLATE_FILES)
        self.assertNotIn("AGENTS.md", actual)
        paths = sorted(path for path in TEMPLATE_DIR.rglob("*") if path.is_file())
        paths.append(RUST_AGENT)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.strip(), f"empty template/agent file: {path}")
            assert_no_secret_patterns(self, path)
            for token in re.findall(r"@@[^@\r\n]*@@", text):
                self.assertIn(token, ALLOWED_PLACEHOLDERS, f"unknown placeholder {token} in {path}")
            assert_no_stale_claims(self, text, str(path))
            self.assertNotIn("commitlint", text.lower(), f"commitlint referenced in {path}")

        agent = RUST_AGENT.read_text(encoding="utf-8")
        self.assertTrue(agent.startswith("# Rust project agent rules\n"))
        for line in agent.splitlines():
            self.assertLessEqual(len(line), 120, f"long line in rust agent: {line}")

        deny_text = (TEMPLATE_DIR / "deny.toml").read_text(encoding="utf-8")
        self.assertNotIn("@@", deny_text)
        self.assertNotIn("[licenses]", deny_text)
        self.assertNotIn("[advisories]", deny_text)
        self.assertEqual(
            (TEMPLATE_DIR / "deny.toml").read_bytes(),
            DENY_STACK_TEMPLATE.read_bytes(),
            "bootstrap deny.toml must be byte-identical to stacks/rust/files/deny.toml.tmpl",
        )

    def test_deny_template_is_minimal_bans_and_sources_config(self) -> None:
        text = DENY_STACK_TEMPLATE.read_text(encoding="utf-8")
        urls = re.findall(r"https?://[^\s\"'\]]+", text)
        self.assertEqual(urls, [CRATES_IO_INDEX])
        parsed = tomllib.loads((TEMPLATE_DIR / "deny.toml").read_text(encoding="utf-8"))
        self.assertEqual(set(parsed), {"bans", "sources"})
        self.assertNotIn("licenses", parsed)
        self.assertNotIn("advisories", parsed)
        self.assertEqual(set(parsed["bans"]), {"multiple-versions", "wildcards"})
        self.assertEqual(parsed["bans"]["multiple-versions"], "warn")
        self.assertEqual(parsed["bans"]["wildcards"], "allow")
        self.assertEqual(
            set(parsed["sources"]),
            {"unknown-registry", "unknown-git", "allow-registry", "allow-git"},
        )
        self.assertEqual(parsed["sources"]["unknown-registry"], "deny")
        self.assertEqual(parsed["sources"]["unknown-git"], "deny")
        self.assertEqual(parsed["sources"]["allow-registry"], [CRATES_IO_INDEX])
        self.assertEqual(parsed["sources"]["allow-git"], [])


class RustTemplateRenderTests(unittest.TestCase):
    def _render(self, root: Path) -> Path:
        project = root / "project"
        proc = render_rust(project)
        self.assertEqual(proc.returncode, 0, combined(proc))
        return project

    def test_render_is_deterministic_offline_and_no_secret_or_placeholder_leaks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = offline_env()
            listed = run_command([sys.executable, str(BOOTSTRAP_SCRIPT), "list"], REPO, env)
            self.assertEqual(listed.returncode, 0, combined(listed))
            self.assertIn("rust", listed.stdout.splitlines())
            self.assertNotIn("_common", listed.stdout.splitlines())

            first = root / "first"
            second = root / "second"
            proc_one = render_rust(first)
            proc_two = render_rust(second)
            self.assertEqual(proc_one.returncode, 0, combined(proc_one))
            self.assertEqual(proc_two.returncode, 0, combined(proc_two))
            self.assertEqual(snapshot_tree(first), snapshot_tree(second))

            rendered_paths = set(snapshot_tree(first))
            self.assertEqual(rendered_paths, EXPECTED_RENDERED_FILES)
            self.assertFalse(any(path.endswith(".tmpl") for path in rendered_paths))
            self.assertNotIn(".devbase/manifest.json", rendered_paths)
            self.assertNotIn("rustfmt.toml", rendered_paths)
            self.assertNotIn("clippy.toml", rendered_paths)

            for path in sorted(first.rglob("*")):
                if not path.is_file():
                    continue
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("@@", text, f"unresolved placeholder in {path}")
                assert_no_secret_patterns(self, path)
                assert_no_stale_claims(self, text, str(path))

            for relative in ("taskfile.yml", "lefthook.yml", ".github/workflows/ci.yml"):
                self.assertNotIn(
                    "commitlint",
                    (first / relative).read_text(encoding="utf-8").lower(),
                    f"commitlint added in {relative}",
                )
            agents = (first / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(
                [line for line in agents.splitlines() if line.startswith("# ")],
                ["# DevBase core agent rules"],
            )
            self.assertIn("# DevBase core agent rules", agents)
            self.assertIn("## Rust project agent rules", agents)
            self.assertNotIn("\n# Rust project agent rules", agents)
            self.assertLess(
                agents.index("# DevBase core agent rules"),
                agents.index("## Rust project agent rules"),
            )
            self.assertIn("Project: `sample-project`.", agents)
            assert_commit_rule(self, agents, first / "AGENTS.md")

            main_rs = (first / "src/main.rs").read_text(encoding="utf-8")
            self.assertIn('#[command(name = "sample-project"', main_rs)
            self.assertIn("Command-line entry point for sample-project.", main_rs)
            cli_test = (first / "tests/cli.rs").read_text(encoding="utf-8")
            self.assertIn('env!("CARGO_BIN_EXE_sample-project")', cli_test)

    def test_rendered_cargo_nextest_config_gates_taskfile_and_pins_match_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render(root)

            cargo_text = (project / "Cargo.toml").read_text(encoding="utf-8")
            self.assertIn("anyhow", cargo_text)
            self.assertIn("thiserror", cargo_text)
            self.assertIn("serde", cargo_text)
            self.assertIn("MIT OR Apache-2.0", cargo_text)
            cargo = tomllib.loads(cargo_text)
            package = cargo["package"]
            self.assertEqual(package["name"], "sample-project")
            self.assertEqual(package["version"], "0.1.0")
            self.assertEqual(package["edition"], "2021")
            self.assertEqual(package["rust-version"], "1.88")
            self.assertEqual(package["license"], "MIT")
            self.assertIs(package["publish"], False)
            self.assertEqual(
                cargo["dependencies"]["clap"],
                {"version": "4.6.10", "features": ["derive"]},
            )
            self.assertNotIn("bun", cargo_text.lower())

            main_rs = (project / "src/main.rs").read_text(encoding="utf-8")
            for needle in (
                "use clap::Parser;",
                "#[derive(Debug, Parser)]",
                '#[arg(long, default_value = "world")]',
                "let cli = Cli::parse();",
            ):
                self.assertIn(needle, main_rs)
            lib_rs = (project / "src/lib.rs").read_text(encoding="utf-8")
            for needle in (
                "pub fn greeting(name: &str) -> String",
                "#[cfg(test)]",
                "fn greets_named_user",
                "fn falls_back_for_blank_name",
            ):
                self.assertIn(needle, lib_rs)
            self.assertGreaterEqual(lib_rs.count("#[test]"), 2)
            cli_rs = (project / "tests/cli.rs").read_text(encoding="utf-8")
            for needle in (
                "std::process::Command",
                'env!("CARGO_BIN_EXE_sample-project")',
                '.args(["--name", "DevBase"])',
                '"Hello, DevBase!"',
            ):
                self.assertIn(needle, cli_rs)

            nextest = tomllib.loads((project / ".config/nextest.toml").read_text(encoding="utf-8"))
            self.assertEqual(nextest["profile"]["default"], {"fail-fast": True, "retries": 0})
            self.assertEqual(nextest["profile"]["ci"], {"fail-fast": False, "retries": 1})

            deny = tomllib.loads((project / "deny.toml").read_text(encoding="utf-8"))
            self.assertEqual(set(deny), {"bans", "sources"})
            self.assertEqual(
                (project / "deny.toml").read_bytes(),
                DENY_STACK_TEMPLATE.read_bytes(),
            )

            config = tomllib.loads((project / ".devbase/config.toml").read_text(encoding="utf-8"))
            self.assertEqual(config["devbase"]["profiles"], ["core", "ci", "rust"])
            self.assertEqual(config["devbase"]["components"], [])
            self.assertEqual(config["devbase"]["exclude_components"], [])
            self.assertNotIn("source", config["devbase"])
            self.assertEqual(config["devbase"]["extensions"], [])
            self.assertNotIn("spdx", config["license"])
            self.assertEqual(config["license"]["copyright_holder"], "Sample Holder")
            self.assertEqual(config["license"]["copyright_year"], "2026")
            self.assertEqual(config["license"]["policy"], {"allow": [], "deny": []})
            self.assertEqual(config["overrides"].get("exclude"), [])
            self.assertEqual(config["overrides"].get("excluded_tools"), [])

            gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
            self.assertEqual(gates["profile_checks"], EXPECTED_PROFILE_CHECKS)
            self.assertEqual(set(gates["required"]), REQUIRED_TASKS)
            self.assertEqual(set(gates["fast"]), FAST_TASKS)
            self.assertEqual(set(gates["pre-push"]), PRE_PUSH_TASKS)
            self.assertEqual(set(gates["full"]), FULL_TASKS)
            self.assertNotIn("dev:check-core-license-policy", gates["fast"])
            self.assertIn("dev:check-core-license-policy", gates["pre-push"])
            self.assertIn("dev:check-core-license-policy", gates["full"])
            for task_name in REQUIRED_TASKS:
                self.assertIn(task_name, gates["full"])
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(task_name, gates["full"])
            for check_key in ("rust.clippy", "rust.nextest", "rust.deny"):
                self.assertNotIn(EXPECTED_PROFILE_CHECKS[check_key], gates["fast"])
            self.assertNotIn("test", gates["fast"])
            for check_key in ("rust.rustfmt", "rust.clippy", "rust.nextest", "rust.deny"):
                self.assertIn(EXPECTED_PROFILE_CHECKS[check_key], gates["pre-push"])
            for stale in ("core.secrets", "core.vulnerabilities"):
                self.assertNotIn(stale, gates["profile_checks"])
                self.assertNotIn(stale, gates["required"])
            raw_gates = tomllib.loads(
                (TEMPLATE_DIR / ".devbase/gates.toml.tmpl").read_text(encoding="utf-8")
            )
            self.assertEqual(raw_gates, gates)

            mise_text = (project / "mise.toml").read_text(encoding="utf-8")
            self.assertNotIn("bun", mise_text.lower())
            mise = tomllib.loads(mise_text)
            self.assertEqual(mise["tools"], EXPECTED_TOOLS)
            canonical = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))["tools"]
            for tool, version in EXPECTED_TOOLS.items():
                self.assertEqual(canonical[tool], version, f"canonical pin drift for {tool}")
            raw_mise = tomllib.loads((TEMPLATE_DIR / "mise.toml.tmpl").read_text(encoding="utf-8"))
            self.assertEqual(raw_mise["tools"], EXPECTED_TOOLS)

            taskfile = (project / "taskfile.yml").read_text(encoding="utf-8")
            self.assertIn(
                "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'",
                taskfile,
            )
            self.assertIn("flatten: true", taskfile)
            self.assertNotIn(".devbase/taskfile.yml", taskfile)
            self.assertNotIn("remotes:", taskfile)
            self.assertIn("cargo nextest run", task_block(taskfile, "test"))
            self.assertEqual(
                task_calls(task_block(taskfile, "fast")),
                {
                    "devbase-check",
                    "lefthook-validate",
                    "dev:check-ci-actionlint",
                    "dev:check-ci-zizmor",
                    "dev:check-rust-rustfmt",
                },
            )
            self.assertEqual(
                task_calls(task_block(taskfile, "pre-push")),
                {
                    "fast",
                    "test",
                    "dev:check-core-license-policy",
                    "dev:check-rust-clippy",
                    "dev:check-rust-nextest",
                    "dev:check-rust-deny",
                },
            )
            self.assertEqual(
                task_calls(task_block(taskfile, "full")),
                {
                    "fast",
                    "test",
                    "dev:check-core-license-policy",
                    "dev:check-rust-clippy",
                    "dev:check-rust-nextest",
                    "dev:check-rust-deny",
                },
            )
            full_expanded = expand_tasks(taskfile, "full")
            for task_name in REQUIRED_TASKS:
                self.assertIn(task_name, full_expanded)
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(task_name, full_expanded)
            fast_expanded = expand_tasks(taskfile, "fast")
            for absent in (
                "dev:check-core-license-policy",
                "test",
                "dev:check-rust-clippy",
                "dev:check-rust-nextest",
                "dev:check-rust-deny",
            ):
                self.assertNotIn(absent, fast_expanded)
            for commit_gate in ("commit-msg", "commitlint"):
                self.assertNotIn(commit_gate, taskfile.lower())

    def test_readme_agent_and_docs_guidance_inherits_commit_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render(root)

            readme_path = project / "README.md"
            readme = readme_path.read_text(encoding="utf-8")
            agent_path = project / "AGENTS.md"
            agents = agent_path.read_text(encoding="utf-8")
            docs_en_path = project / "docs/en/README.md"
            docs_ru_path = project / "docs/ru/README.md"
            docs_en = docs_en_path.read_text(encoding="utf-8")
            docs_ru = docs_ru_path.read_text(encoding="utf-8")

            for path, text in (
                (agent_path, agents),
                (readme_path, readme),
                (docs_en_path, docs_en),
                (docs_ru_path, docs_ru),
            ):
                assert_commit_rule(self, text, path)
                assert_no_stale_claims(self, text, str(path))

            for needle in (
                "sample-project",
                "https://github.com/kisev/devbase.git",
                "task dev:setup",
                "No local DevBase checkout is required",
                "Copyright (c) 2026 Sample Holder",
                "clap",
                "4.6.10",
                "MIT OR Apache-2.0",
                "derive",
                "anyhow",
                "thiserror",
                "serde",
                "cargo nextest run",
                "cargo deny --offline check bans sources",
                "cargo fetch --locked",
                "core.license-policy",
                "authoritative",
                "weaken",
                "duplicate",
                "CARGO_BIN_EXE_sample-project",
                ".config/nextest.toml",
                "deny.toml",
                "[bans]",
                "[sources]",
                'multiple-versions = "warn"',
                'wildcards = "allow"',
                'unknown-registry = "deny"',
                'unknown-git = "deny"',
                "allow-git = []",
                "task dev:sync",
                "task dev:check",
                "task full",
                "dev:check-core-license-policy",
                "pre-push",
                "never in `fast`",
                "Cargo.lock",
                "Rust",
            ):
                self.assertIn(needle, readme, f"README missing {needle!r}")
            for line in readme.splitlines():
                self.assertLessEqual(len(line), 120, f"long rendered README line: {line}")
            self.assertNotIn("core.security", readme.lower())
            self.assertNotIn("bun", readme.lower())

            self.assertEqual(
                [line for line in agents.splitlines() if line.startswith("# ")],
                ["# DevBase core agent rules"],
            )
            self.assertIn("## Rust project agent rules", agents)
            rust_section = agents.split("## Rust project agent rules", 1)[1]
            self.assertNotIn("# DevBase core agent rules", rust_section)
            for needle in (
                "clap",
                "derive",
                "anyhow",
                "thiserror",
                "serde",
                "cargo nextest run",
                "cargo deny --offline check bans sources",
                "cargo fetch --locked",
                "core.license-policy",
                "authoritative",
                "weakened",
                "duplicated",
                "bypassed",
                "profile_checks",
                "full",
                "conventional commits 1.0.0",
                "secrets",
            ):
                self.assertIn(needle, rust_section.lower(), f"agent missing {needle!r}")
            self.assertIn("sample-project", agents)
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

    def test_rendered_toml_and_yaml_parse_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render(root)

            raw_toml = (
                "Cargo.toml.tmpl",
                ".config/nextest.toml",
                "deny.toml",
                ".devbase/config.toml.tmpl",
                ".devbase/gates.toml.tmpl",
                "mise.toml.tmpl",
            )
            for relative in raw_toml:
                with self.subTest(raw_toml=relative):
                    tomllib.loads((TEMPLATE_DIR / relative).read_text(encoding="utf-8"))
            rendered_toml = (
                "Cargo.toml",
                ".config/nextest.toml",
                "deny.toml",
                ".devbase/config.toml",
                ".devbase/gates.toml",
                "mise.toml",
            )
            for relative in rendered_toml:
                with self.subTest(toml=relative):
                    tomllib.loads((project / relative).read_text(encoding="utf-8"))

            assert_yaml_structure(
                self,
                TEMPLATE_DIR / "taskfile.yml.tmpl",
                ("version", "includes", "tasks"),
            )
            for path, root_keys in (
                (project / "taskfile.yml", ("version", "includes", "tasks")),
                (project / "lefthook.yml", ("remotes",)),
                (
                    project / ".github/workflows/ci.yml",
                    ("name", "on", "permissions", "jobs"),
                ),
            ):
                with self.subTest(yaml=path.name):
                    assert_yaml_structure(self, path, root_keys)


class RustFixtureTests(unittest.TestCase):
    def test_isolated_fixture_sync_check_gates_offline_without_cargo(self) -> None:
        self.assertIsNotNone(shutil.which("git"), "git must be installed for the offline fixture")
        env = offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env["XDG_CACHE_HOME"] = str(root / "cache")
            source, commit = make_isolated_source(root, env)
            project = root / "project"
            render = render_rust(
                project,
                script=source / "scripts" / "bootstrap.py",
                cwd=source,
                devbase_source=str(source),
            )
            self.assertEqual(render.returncode, 0, combined(render))
            self.assertEqual(
                set(snapshot_tree(project)),
                EXPECTED_RENDERED_FILES,
            )
            project_owned_before = snapshot_tree(project)
            deny_before = (project / "deny.toml").read_bytes()
            self.assertEqual(
                deny_before, (source / "stacks/rust/files/deny.toml.tmpl").read_bytes()
            )

            sync = run_command(
                [
                    sys.executable,
                    str(source / "scripts/devbase.py"),
                    "sync",
                    "--project",
                    str(project),
                    "--devbase",
                    str(source),
                    "--remote",
                    *target_args(source),
                ],
                project,
                env,
            )
            self.assertEqual(sync.returncode, 0, combined(sync))
            self.assertNotIn("CONFLICT", combined(sync))
            self.assertNotIn("conflict", combined(sync).lower())

            for relative, content in project_owned_before.items():
                self.assertEqual(
                    (project / relative).read_bytes(),
                    content,
                    f"project-owned file changed during sync: {relative}",
                )
            self.assertEqual((project / "deny.toml").read_bytes(), deny_before)

            for destination in (
                ".devbase/manifest.json",
                ".editorconfig",
                ".github/actions/devbase-setup/action.yml",
                ".github/workflows/devbase-fast.yml",
                ".github/workflows/devbase-pre-push.yml",
                ".github/workflows/devbase-full.yml",
                ".github/workflows/devbase-security.yml",
                ".github/workflows/devbase-docs-site.yml",
                "LICENSE",
                "clippy.toml",
                "deny.toml",
                "rustfmt.toml",
            ):
                self.assertTrue(
                    (project / destination).is_file(), f"missing synced file {destination}"
                )

            manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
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
            self.assertEqual(set(manifest["profiles"]), {"core", "ci", "rust"})
            self.assertEqual(manifest["components"], EXPECTED_COMPONENTS)
            self.assertNotIn("core.secrets", manifest["components"])
            self.assertNotIn("core.vulnerabilities", manifest["components"])
            self.assertIn("deny.toml", manifest["files"])
            deny_entry = manifest["files"]["deny.toml"]
            self.assertEqual(deny_entry["source"], "stacks/rust/files/deny.toml.tmpl")
            self.assertEqual(deny_entry["tool"], "cargo-deny")
            self.assertEqual(
                deny_entry["sha256"],
                hashlib.sha256((project / "deny.toml").read_bytes()).hexdigest(),
            )
            for managed in (
                ".editorconfig",
                "LICENSE",
                "rustfmt.toml",
                "clippy.toml",
                "deny.toml",
                ".github/workflows/devbase-fast.yml",
                ".github/actions/devbase-setup/action.yml",
            ):
                self.assertIn(managed, manifest["files"])

            license_text = (project / "LICENSE").read_text(encoding="utf-8")
            self.assertTrue(license_text.startswith("MIT License\n\n"))
            self.assertIn("Copyright (c) 2026 Sample Holder\n", license_text)

            config = devbase.load_config(project / ".devbase/config.toml")
            commands = {
                check.task_name: check.command
                for check in devbase.load_profile_checks(source, None, config)
            }
            for task_name, command in (
                ("dev:check-rust-rustfmt", "cargo fmt --all -- --check"),
                (
                    "dev:check-rust-clippy",
                    "cargo clippy --all-targets --all-features -- -D warnings",
                ),
                ("dev:check-rust-nextest", "cargo nextest run"),
                ("dev:check-rust-deny", "cargo deny --offline check bans sources"),
                (
                    "dev:check-core-license-policy",
                    'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .',
                ),
            ):
                with self.subTest(task=task_name):
                    self.assertIn(command, commands[task_name])
            for stale in ("dev:check-core-secrets", "dev:check-core-vulnerabilities"):
                self.assertNotIn(stale, commands)

            managed_lefthook = devbase.render_hooks(source, manifest["components"])
            self.assertIn("name: rustfmt", managed_lefthook)
            self.assertIn("rustfmt --check {staged_files}", managed_lefthook)
            for absent in ("name: nextest", "name: deny", "cargo nextest", "cargo deny"):
                self.assertNotIn(absent, managed_lefthook)

            after_sync = snapshot_tree(project)

            repeat = run_command(
                [
                    sys.executable,
                    str(source / "scripts/devbase.py"),
                    "sync",
                    "--project",
                    ".",
                    "--devbase",
                    str(source),
                    "--remote",
                    *target_args(source),
                ],
                project,
                env,
            )
            self.assertEqual(repeat.returncode, 0, combined(repeat))
            self.assertIn("No changes", repeat.stdout)
            self.assertEqual(snapshot_tree(project), after_sync)

            check = run_command(
                [
                    sys.executable,
                    str(source / "scripts/devbase.py"),
                    "check",
                    "--project",
                    ".",
                    "--devbase",
                    str(source),
                    "--remote",
                    *target_args(source),
                ],
                project,
                env,
            )
            self.assertEqual(check.returncode, 0, combined(check))
            self.assertEqual(check.stdout.strip(), "OK")
            self.assertEqual(snapshot_tree(project), after_sync)

            dry_run = run_command(
                [
                    sys.executable,
                    str(source / "scripts/devbase.py"),
                    "sync",
                    "--project",
                    ".",
                    "--devbase",
                    str(source),
                    "--remote",
                    *target_args(source),
                    "--dry-run",
                ],
                project,
                env,
            )
            self.assertEqual(dry_run.returncode, 0, combined(dry_run))
            self.assertIn("No changes", dry_run.stdout)
            self.assertEqual(snapshot_tree(project), after_sync)

            pinned = run_command(
                [
                    sys.executable,
                    str(source / "scripts/devbase.py"),
                    "sync",
                    "--project",
                    ".",
                    "--devbase",
                    str(source),
                ],
                project,
                env,
            )
            self.assertEqual(pinned.returncode, 0, combined(pinned))
            self.assertIn("No changes", pinned.stdout)
            self.assertEqual(snapshot_tree(project), after_sync)

            gates = run_command(
                [
                    sys.executable,
                    str(source / "scripts/devbase.py"),
                    "gates",
                    "--project",
                    ".",
                    "--devbase",
                    str(source),
                    "--remote",
                    *target_args(source),
                ],
                project,
                env,
            )
            self.assertEqual(gates.returncode, 0, combined(gates))
            self.assertEqual(gates.stdout.strip(), "ok")
            self.assertEqual(snapshot_tree(project), after_sync)


if __name__ == "__main__":
    unittest.main()
