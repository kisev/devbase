"""Offline contract tests for the Rust bootstrap template and Rust agent rules."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

from scripts import devbase
from tests.bootstrap_checks import (
    SECRET_PATTERNS,
    assert_commit_rule,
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
    "mise.toml",
    "taskfile.yml",
    "AGENTS.md",
}
EXPECTED_RENDERED_FILES = COMMON_DESTINATIONS | RUST_DESTINATIONS
EXPECTED_TOOLS = {
    "task": "3.55.0",
    "aqua:j178/prek": "0.6.2",
    "python": "3.15.3",
    "gitleaks": "8.30.1",
    "trivy": "0.77.0",
    "aqua:jqlang/jq": "1.8.2",
    "aqua:rhysd/actionlint": "1.7.12",
    "aqua:zizmorcore/zizmor": "1.33.1",
    "rust": "1.100.1",
    "cargo-nextest": "0.9.154",
    "cargo-deny": "0.22.3",
}
EXPECTED_PROFILE_CHECKS = {
    "core.sync-check": "devbase-check",
    "core.prek-validate": "prek-validate",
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
    "prek-validate",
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
    "prek-validate",
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    "dev:check-rust-rustfmt",
}
PRE_PUSH_TASKS = REQUIRED_TASKS
FULL_TASKS = REQUIRED_TASKS
EXPECTED_COMPONENTS = [
    "core.sync",
    "core.taskfile",
    "core.prek",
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


def assert_no_secret_patterns(path: Path) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return
    for name, pattern in SECRET_PATTERNS:
        assert pattern.search(text) is None, f"secret pattern {name} matched in {path}"


def assert_no_stale_claims(text: str, where: str) -> None:
    lowered = text.lower()
    for stale in ("core.secrets", "core.vulnerabilities", "spdx", "core/license-policy.toml"):
        assert stale not in lowered, f"stale reference {stale!r} in {where}"


def make_isolated_source(root: Path, env: dict[str, str]) -> tuple[Path, str]:
    source = root / "fixture-source"
    (source / "scripts").mkdir(parents=True)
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


class TestRustTemplateStatic:
    def test_template_agent_presence_no_secrets_and_supported_placeholders(self) -> None:
        actual = {
            path.relative_to(TEMPLATE_DIR).as_posix()
            for path in TEMPLATE_DIR.rglob("*")
            if path.is_file()
        }
        assert actual == TEMPLATE_FILES
        assert "AGENTS.md" not in actual
        paths = sorted(path for path in TEMPLATE_DIR.rglob("*") if path.is_file())
        paths.append(RUST_AGENT)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            assert text.strip(), f"empty template/agent file: {path}"
            assert_no_secret_patterns(path)
            for token in re.findall(r"@@[^@\r\n]*@@", text):
                assert token in ALLOWED_PLACEHOLDERS, f"unknown placeholder {token} in {path}"
            assert_no_stale_claims(text, str(path))
            assert "commitlint" not in text.lower(), f"commitlint referenced in {path}"

        agent = RUST_AGENT.read_text(encoding="utf-8")
        assert agent.startswith("# Rust project agent rules\n")
        for line in agent.splitlines():
            assert len(line) <= 120, f"long line in rust agent: {line}"

        deny_text = (TEMPLATE_DIR / "deny.toml").read_text(encoding="utf-8")
        assert "@@" not in deny_text
        assert "[licenses]" not in deny_text
        assert "[advisories]" not in deny_text
        assert (TEMPLATE_DIR / "deny.toml").read_bytes() == DENY_STACK_TEMPLATE.read_bytes(), (
            "bootstrap deny.toml must be byte-identical to stacks/rust/files/deny.toml.tmpl"
        )

    def test_deny_template_is_minimal_bans_and_sources_config(self) -> None:
        text = DENY_STACK_TEMPLATE.read_text(encoding="utf-8")
        urls = re.findall(r"https?://[^\s\"'\]]+", text)
        assert urls == [CRATES_IO_INDEX]
        parsed = tomllib.loads((TEMPLATE_DIR / "deny.toml").read_text(encoding="utf-8"))
        assert set(parsed) == {"bans", "sources"}
        assert "licenses" not in parsed
        assert "advisories" not in parsed
        assert set(parsed["bans"]) == {"multiple-versions", "wildcards"}
        assert parsed["bans"]["multiple-versions"] == "warn"
        assert parsed["bans"]["wildcards"] == "allow"
        assert set(parsed["sources"]) == {
            "unknown-registry",
            "unknown-git",
            "allow-registry",
            "allow-git",
        }
        assert parsed["sources"]["unknown-registry"] == "deny"
        assert parsed["sources"]["unknown-git"] == "deny"
        assert parsed["sources"]["allow-registry"] == [CRATES_IO_INDEX]
        assert parsed["sources"]["allow-git"] == []


class TestRustTemplateRender:
    def _render(self, root: Path) -> Path:
        project = root / "project"
        proc = render_rust(project)
        assert proc.returncode == 0, combined(proc)
        return project

    def test_render_is_deterministic_offline_and_no_secret_or_placeholder_leaks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = offline_env()
            listed = run_command([sys.executable, str(BOOTSTRAP_SCRIPT), "list"], REPO, env)
            assert listed.returncode == 0, combined(listed)
            assert "rust" in listed.stdout.splitlines()
            assert "_common" not in listed.stdout.splitlines()

            first = root / "first"
            second = root / "second"
            proc_one = render_rust(first)
            proc_two = render_rust(second)
            assert proc_one.returncode == 0, combined(proc_one)
            assert proc_two.returncode == 0, combined(proc_two)
            assert snapshot_tree(first) == snapshot_tree(second)

            rendered_paths = set(snapshot_tree(first))
            assert rendered_paths == EXPECTED_RENDERED_FILES
            assert not any(path.endswith(".tmpl") for path in rendered_paths)
            assert ".devbase/manifest.json" not in rendered_paths
            assert "rustfmt.toml" not in rendered_paths
            assert "clippy.toml" not in rendered_paths

            for path in sorted(first.rglob("*")):
                if not path.is_file():
                    continue
                text = path.read_text(encoding="utf-8")
                assert "@@" not in text, f"unresolved placeholder in {path}"
                assert_no_secret_patterns(path)
                assert_no_stale_claims(text, str(path))

            for relative in ("taskfile.yml", ".github/workflows/ci.yml"):
                assert "commitlint" not in (first / relative).read_text(encoding="utf-8").lower(), (
                    f"commitlint added in {relative}"
                )
            agents = (first / "AGENTS.md").read_text(encoding="utf-8")
            assert [line for line in agents.splitlines() if line.startswith("# ")] == [
                "# DevBase core agent rules"
            ]
            assert "# DevBase core agent rules" in agents
            assert "## Rust project agent rules" in agents
            assert "\n# Rust project agent rules" not in agents
            assert agents.index("# DevBase core agent rules") < agents.index(
                "## Rust project agent rules"
            )
            assert "Project: `sample-project`." in agents
            assert_commit_rule(agents, first / "AGENTS.md")

            main_rs = (first / "src/main.rs").read_text(encoding="utf-8")
            assert '#[command(name = "sample-project"' in main_rs
            assert "Command-line entry point for sample-project." in main_rs
            cli_test = (first / "tests/cli.rs").read_text(encoding="utf-8")
            assert 'env!("CARGO_BIN_EXE_sample-project")' in cli_test

    def test_rendered_cargo_nextest_config_gates_taskfile_and_pins_match_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render(root)

            cargo_text = (project / "Cargo.toml").read_text(encoding="utf-8")
            assert "anyhow" in cargo_text
            assert "thiserror" in cargo_text
            assert "serde" in cargo_text
            assert "MIT OR Apache-2.0" in cargo_text
            cargo = tomllib.loads(cargo_text)
            package = cargo["package"]
            assert package["name"] == "sample-project"
            assert package["version"] == "0.1.0"
            assert package["edition"] == "2021"
            assert package["rust-version"] == "1.88"
            assert package["license"] == "MIT"
            assert package["publish"] is False
            assert cargo["dependencies"]["clap"] == {"version": "4.6.10", "features": ["derive"]}
            assert "bun" not in cargo_text.lower()

            main_rs = (project / "src/main.rs").read_text(encoding="utf-8")
            for needle in (
                "use clap::Parser;",
                "#[derive(Debug, Parser)]",
                '#[arg(long, default_value = "world")]',
                "let cli = Cli::parse();",
            ):
                assert needle in main_rs
            lib_rs = (project / "src/lib.rs").read_text(encoding="utf-8")
            for needle in (
                "pub fn greeting(name: &str) -> String",
                "#[cfg(test)]",
                "fn greets_named_user",
                "fn falls_back_for_blank_name",
            ):
                assert needle in lib_rs
            assert lib_rs.count("#[test]") >= 2
            cli_rs = (project / "tests/cli.rs").read_text(encoding="utf-8")
            for needle in (
                "std::process::Command",
                'env!("CARGO_BIN_EXE_sample-project")',
                '.args(["--name", "DevBase"])',
                '"Hello, DevBase!"',
            ):
                assert needle in cli_rs

            nextest = tomllib.loads((project / ".config/nextest.toml").read_text(encoding="utf-8"))
            assert nextest["profile"]["default"] == {"fail-fast": True, "retries": 0}
            assert nextest["profile"]["ci"] == {"fail-fast": False, "retries": 1}

            deny = tomllib.loads((project / "deny.toml").read_text(encoding="utf-8"))
            assert set(deny) == {"bans", "sources"}
            assert (project / "deny.toml").read_bytes() == DENY_STACK_TEMPLATE.read_bytes()

            config = tomllib.loads((project / ".devbase/config.toml").read_text(encoding="utf-8"))
            assert config["devbase"]["profiles"] == ["core", "ci", "rust"]
            assert config["devbase"]["components"] == []
            assert config["devbase"]["exclude_components"] == []
            assert "source" not in config["devbase"]
            assert config["devbase"]["extensions"] == []
            assert "spdx" not in config["license"]
            assert config["license"]["copyright_holder"] == "Sample Holder"
            assert config["license"]["copyright_year"] == "2026"
            assert set(config["license"]) == {"copyright_holder", "copyright_year"}
            assert config["overrides"].get("exclude") == []
            assert config["overrides"].get("excluded_tools") == []

            gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
            assert gates["profile_checks"] == EXPECTED_PROFILE_CHECKS
            assert set(gates["required"]) == REQUIRED_TASKS
            assert set(gates["fast"]) == FAST_TASKS
            assert set(gates["pre-push"]) == PRE_PUSH_TASKS
            assert set(gates["full"]) == FULL_TASKS
            assert "dev:check-core-license-policy" not in gates["fast"]
            assert "dev:check-core-license-policy" in gates["pre-push"]
            assert "dev:check-core-license-policy" in gates["full"]
            for task_name in REQUIRED_TASKS:
                assert task_name in gates["full"]
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                assert task_name in gates["full"]
            for check_key in ("rust.clippy", "rust.nextest", "rust.deny"):
                assert EXPECTED_PROFILE_CHECKS[check_key] not in gates["fast"]
            assert "test" not in gates["fast"]
            for check_key in ("rust.rustfmt", "rust.clippy", "rust.nextest", "rust.deny"):
                assert EXPECTED_PROFILE_CHECKS[check_key] in gates["pre-push"]
            for stale in ("core.secrets", "core.vulnerabilities"):
                assert stale not in gates["profile_checks"]
                assert stale not in gates["required"]
            raw_gates = tomllib.loads(
                (TEMPLATE_DIR / ".devbase/gates.toml.tmpl").read_text(encoding="utf-8")
            )
            assert raw_gates == gates

            mise_text = (project / "mise.toml").read_text(encoding="utf-8")
            assert "bun" not in mise_text.lower()
            mise = tomllib.loads(mise_text)
            assert mise["tools"] == EXPECTED_TOOLS
            canonical = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))["tools"]
            for tool, version in EXPECTED_TOOLS.items():
                assert canonical[tool] == version, f"canonical pin drift for {tool}"
            raw_mise = tomllib.loads((TEMPLATE_DIR / "mise.toml.tmpl").read_text(encoding="utf-8"))
            assert raw_mise["tools"] == EXPECTED_TOOLS

            taskfile = (project / "taskfile.yml").read_text(encoding="utf-8")
            assert (
                "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'"
                in taskfile
            )
            assert "flatten: true" in taskfile
            assert ".devbase/taskfile.yml" not in taskfile
            assert "remotes:" not in taskfile
            assert "cargo nextest run" in task_block(taskfile, "test")
            assert task_calls(task_block(taskfile, "fast")) == (
                {
                    "devbase-check",
                    "prek-validate",
                    "dev:check-ci-actionlint",
                    "dev:check-ci-zizmor",
                    "dev:check-rust-rustfmt",
                }
            )
            assert task_calls(task_block(taskfile, "pre-push")) == (
                {
                    "fast",
                    "test",
                    "dev:check-core-license-policy",
                    "dev:check-rust-clippy",
                    "dev:check-rust-nextest",
                    "dev:check-rust-deny",
                }
            )
            assert task_calls(task_block(taskfile, "full")) == (
                {
                    "fast",
                    "test",
                    "dev:check-core-license-policy",
                    "dev:check-rust-clippy",
                    "dev:check-rust-nextest",
                    "dev:check-rust-deny",
                }
            )
            full_expanded = expand_tasks(taskfile, "full")
            for task_name in REQUIRED_TASKS:
                assert task_name in full_expanded
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                assert task_name in full_expanded
            fast_expanded = expand_tasks(taskfile, "fast")
            for absent in (
                "dev:check-core-license-policy",
                "test",
                "dev:check-rust-clippy",
                "dev:check-rust-nextest",
                "dev:check-rust-deny",
            ):
                assert absent not in fast_expanded
            for commit_gate in ("commit-msg", "commitlint"):
                assert commit_gate not in taskfile.lower()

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
                assert_commit_rule(text, path)
                assert_no_stale_claims(text, str(path))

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
                "advisory",
                "incomplete coverage",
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
                assert needle in readme, f"README missing {needle!r}"
            for line in readme.splitlines():
                assert len(line) <= 120, f"long rendered README line: {line}"
            assert "core.security" not in readme.lower()
            assert "bun" not in readme.lower()

            assert [line for line in agents.splitlines() if line.startswith("# ")] == [
                "# DevBase core agent rules"
            ]
            assert "## Rust project agent rules" in agents
            rust_section = agents.split("## Rust project agent rules", 1)[1]
            assert "# DevBase core agent rules" not in rust_section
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
                "advisory",
                "incomplete coverage",
                "profile_checks",
                "full",
                "conventional commits 1.0.0",
                "secrets",
            ):
                assert needle in rust_section.lower(), f"agent missing {needle!r}"
            assert "sample-project" in agents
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

    def test_rendered_toml_and_yaml_parse_checks(self, subtests) -> None:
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
                with subtests.test(raw_toml=relative):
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
                with subtests.test(toml=relative):
                    tomllib.loads((project / relative).read_text(encoding="utf-8"))

            assert_yaml_structure(
                TEMPLATE_DIR / "taskfile.yml.tmpl",
                ("version", "includes", "tasks"),
            )
            for path, root_keys in (
                (project / "taskfile.yml", ("version", "includes", "tasks")),
                (
                    project / ".github/workflows/ci.yml",
                    ("name", "on", "permissions", "jobs"),
                ),
            ):
                with subtests.test(yaml=path.name):
                    assert_yaml_structure(path, root_keys)


class TestRustFixture:
    def test_isolated_fixture_sync_check_gates_offline_without_cargo(self, subtests) -> None:
        assert shutil.which("git") is not None, "git must be installed for the offline fixture"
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
            assert render.returncode == 0, combined(render)
            assert set(snapshot_tree(project)) == EXPECTED_RENDERED_FILES
            project_owned_before = snapshot_tree(project)
            deny_before = (project / "deny.toml").read_bytes()
            assert deny_before == (source / "stacks/rust/files/deny.toml.tmpl").read_bytes()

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
            assert sync.returncode == 0, combined(sync)
            assert "CONFLICT" not in combined(sync)
            assert "conflict" not in combined(sync).lower()

            for relative, content in project_owned_before.items():
                assert (project / relative).read_bytes() == content, (
                    f"project-owned file changed during sync: {relative}"
                )
            assert (project / "deny.toml").read_bytes() == deny_before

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
                assert (project / destination).is_file(), f"missing synced file {destination}"

            manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
            assert manifest["schema_version"] == 3
            assert re.search(r"^[0-9a-f]{64}$", manifest["runtime_sha256"]) is not None
            assert {p.name for p in (project / ".devbase").iterdir()} == {
                "config.toml",
                "gates.toml",
                "manifest.json",
            }
            assert manifest["base_source"] == {"url": BASE_SOURCE_URL, "commit": commit}
            assert manifest["base_revision"] == commit
            assert re.search(r"^[0-9a-f]{64}$", manifest["base_fingerprint"]) is not None
            assert set(manifest["profiles"]) == {"core", "ci", "rust"}
            assert manifest["components"] == EXPECTED_COMPONENTS
            assert "core.secrets" not in manifest["components"]
            assert "core.vulnerabilities" not in manifest["components"]
            assert "deny.toml" in manifest["files"]
            deny_entry = manifest["files"]["deny.toml"]
            assert deny_entry["source"] == "stacks/rust/files/deny.toml.tmpl"
            assert deny_entry["tool"] == "cargo-deny"
            assert (
                deny_entry["sha256"]
                == hashlib.sha256((project / "deny.toml").read_bytes()).hexdigest()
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
                assert managed in manifest["files"]

            license_text = (project / "LICENSE").read_text(encoding="utf-8")
            assert license_text.startswith("MIT License\n\n")
            assert "Copyright (c) 2026 Sample Holder\n" in license_text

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
                with subtests.test(task=task_name):
                    assert command in commands[task_name]
            for stale in ("dev:check-core-secrets", "dev:check-core-vulnerabilities"):
                assert stale not in commands

            hooks = (project / ".pre-commit-config.yaml").read_text()
            assert "id: rustfmt" in hooks
            assert "rustfmt --check" in hooks
            for absent in ("id: nextest", "id: deny", "cargo nextest", "cargo deny"):
                assert absent not in hooks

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
            assert repeat.returncode == 0, combined(repeat)
            assert "No changes" in repeat.stdout
            assert snapshot_tree(project) == after_sync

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
            assert check.returncode == 0, combined(check)
            assert check.stdout.strip() == "OK"
            assert snapshot_tree(project) == after_sync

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
            assert dry_run.returncode == 0, combined(dry_run)
            assert "No changes" in dry_run.stdout
            assert snapshot_tree(project) == after_sync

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
            assert pinned.returncode == 0, combined(pinned)
            assert "No changes" in pinned.stdout
            assert snapshot_tree(project) == after_sync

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
            assert gates.returncode == 0, combined(gates)
            assert gates.stdout.strip() == "ok"
            assert snapshot_tree(project) == after_sync
