"""Offline tests for the Go bootstrap template, agent rules and sync fixture."""

from __future__ import annotations

import re
import sys
import tempfile
import tomllib
from pathlib import Path

from scripts import devbase
from tests.bootstrap_checks import (
    assert_commit_rule,
    assert_no_secrets,
    assert_tiers,
    assert_yaml_structure,
    combined,
    expand_tasks,
    offline_env,
    reviewed_source,
    run_command,
    snapshot_tree,
    task_block,
    task_calls,
)

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "bootstrap" / "go"
AGENT = ROOT / "templates" / "agents" / "go.md"
PLACEHOLDER_RE = re.compile(r"@@[^@\r\n]*@@")
ALLOWED_PLACEHOLDERS = {
    "@@PROJECT_NAME@@",
    "@@DEVBASE_TASKFILE_SHA256@@",
    "@@DEVBASE_COMMIT@@",
    "@@COPYRIGHT_HOLDER@@",
    "@@COPYRIGHT_YEAR@@",
}
LONG_SOURCE = "/srv/workspace/" + "/".join(["devbase-segment"] * 5) + "/checkout"

TEMPLATE_FILES = {
    "go.mod.tmpl",
    "cmd/app/main.go.tmpl",
    "internal/app/app.go.tmpl",
    "internal/app/app_test.go.tmpl",
    "README.md.tmpl",
    "taskfile.yml.tmpl",
    "mise.toml.tmpl",
}
RENDERED_FILES = {
    ".pre-commit-config.yaml",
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
    "mise.toml",
    "taskfile.yml",
}
EXPECTED_PROFILE_CHECKS = {
    "core.sync-check": "devbase-check",
    "core.prek-validate": "prek-validate",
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
        "prek-validate",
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
        "prek-validate",
        "dev:check-ci-actionlint",
        "dev:check-ci-zizmor",
        "dev:check-go-gofmt",
        "dev:check-go-vet",
        "dev:check-go-staticcheck",
    },
    "pre-push": {
        "devbase-check",
        "prek-validate",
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
        "prek-validate",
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
    "aqua:j178/prek": "0.6.2",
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


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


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
        str(reviewed_source() / "scripts/bootstrap.py"),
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


class TestBootstrapGoTemplate:
    def test_template_and_agent_files_exist_without_secrets_or_unknown_placeholders(
        self,
    ) -> None:
        assert TEMPLATE.is_dir(), f"missing Go template tree: {TEMPLATE}"
        actual = {
            path.relative_to(TEMPLATE).as_posix() for path in TEMPLATE.rglob("*") if path.is_file()
        }
        assert actual == TEMPLATE_FILES
        assert AGENT.is_file(), f"missing Go agent rules: {AGENT}"
        paths = [TEMPLATE / relative for relative in sorted(TEMPLATE_FILES)]
        paths.append(AGENT)
        for path in paths:
            text = read(path)
            assert text.strip(), f"empty Go template or agent file: {path}"
            assert_no_secrets(path, text)
            for token in PLACEHOLDER_RE.findall(text):
                assert token in ALLOWED_PLACEHOLDERS, f"unknown placeholder {token} in {path}"
            if path in (TEMPLATE / "README.md.tmpl", AGENT):
                for line in text.splitlines():
                    assert len(line) <= 120, f"long line in {path}: {line}"
            lowered = text.lower()
            assert "core.secrets" not in lowered
            assert "core.vulnerabilities" not in lowered
            assert "commitlint" not in lowered

        raw_mise = tomllib.loads(read(TEMPLATE / "mise.toml.tmpl"))
        assert raw_mise["tools"] == EXPECTED_TOOLS

    def test_render_is_deterministic_offline_and_meets_go_contract(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-bootstrap-go-") as tmp:
            base = Path(tmp)
            first = base / "first"
            second = base / "second"
            env = offline_env()
            proc_one = run_command(render_args(first), ROOT, env)
            proc_two = run_command(render_args(second), ROOT, env)
            assert proc_one.returncode == 0, combined(proc_one)
            assert proc_two.returncode == 0, combined(proc_two)
            assert snapshot_tree(first) == snapshot_tree(second)
            assert set(snapshot_tree(first)) == RENDERED_FILES
            assert not any(path.endswith(".tmpl") for path in snapshot_tree(first))

            for path in sorted(first.rglob("*")):
                if not path.is_file():
                    continue
                text = read(path)
                assert PLACEHOLDER_RE.search(text) is None, (
                    f"unresolved placeholder in {path.relative_to(first)}"
                )
                assert_no_secrets(path, text)
                lowered = text.lower()
                assert "core.secrets" not in lowered
                assert "core.vulnerabilities" not in lowered

            for config_path in (
                first / "mise.toml",
                first / "taskfile.yml",
                first / ".github" / "workflows" / "ci.yml",
            ):
                assert "commitlint" not in read(config_path).lower(), f"in {config_path}"

            go_mod = read(first / "go.mod")
            assert go_mod == "module example.com/demo-app\n\ngo 1.27.5\n"
            assert re.search(r"(?m)^\s*require\b", go_mod) is None
            assert "github.com/" not in go_mod
            assert not (first / "go.sum").exists()
            assert not (first / "go.work").exists()

            main_text = read(first / "cmd/app/main.go")
            assert '"example.com/demo-app/internal/app"' in main_text
            assert "os.Args[1:]" in main_text
            assert "os.Stdout" in main_text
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
                assert needle in app_text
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
                assert needle in test_text
            for forbidden in ('"github.com/', "cobra", "pflag", "urfave", "kong", "testify"):
                for path in (
                    first / "go.mod",
                    first / "cmd/app/main.go",
                    first / "internal/app/app.go",
                    first / "internal/app/app_test.go",
                ):
                    assert forbidden not in read(path).lower(), f"{forbidden} in {path}"

            config = devbase.load_config(first / "taskfile.yml")
            assert config["devbase"]["profiles"] == ["core", "ci", "go"]
            assert config["devbase"]["components"] == []
            assert config["devbase"]["exclude_components"] == []
            assert "source" not in config["devbase"]
            assert "spdx" not in config["license"]
            assert config["license"]["copyright_holder"] == "Example Organization"
            assert config["license"]["copyright_year"] == "2026"
            assert set(config["license"]) == {"copyright_holder", "copyright_year"}
            assert config["overrides"].get("exclude") == []
            assert config["overrides"].get("excluded_tools") == []

            gates = assert_tiers(first, EXPECTED_PROFILE_CHECKS)
            for tier, names in gates.items():
                assert set(names) == EXPECTED_TIERS[tier]
            mise = tomllib.loads(read(first / "mise.toml"))
            assert mise["tools"] == EXPECTED_TOOLS
            assert "bun" not in read(first / "mise.toml").lower()
            canonical = tomllib.loads(read(ROOT / "core" / "tools.toml"))
            for tool, version in EXPECTED_TOOLS.items():
                assert canonical["tools"][tool] == version, f"canonical pin drift: {tool}"

            taskfile = read(first / "taskfile.yml")
            assert "flatten: true" in taskfile
            assert ".devbase/taskfile.yml" not in taskfile
            assert "remotes:" not in taskfile
            assert "go test ./..." in task_block(taskfile, "test")
            fast_calls = task_calls(task_block(taskfile, "fast"))
            assert fast_calls == (
                {
                    "devbase-check",
                    "prek-validate",
                    "dev:check-ci-actionlint",
                    "dev:check-ci-zizmor",
                    "dev:check-go-gofmt",
                    "dev:check-go-vet",
                    "dev:check-go-staticcheck",
                }
            )
            pre_push_calls = task_calls(task_block(taskfile, "pre-push"))
            assert pre_push_calls == {"fast", "test", "dev:check-core-license-policy"}
            full_calls = task_calls(task_block(taskfile, "full"))
            assert full_calls == {
                "fast",
                "test",
                "dev:check-core-license-policy",
                "dev:check-go-govulncheck",
            }
            full_expanded = expand_tasks(taskfile, "full")
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                assert task_name in full_expanded
            fast_expanded = expand_tasks(taskfile, "fast")
            for excluded in (
                "dev:check-core-license-policy",
                "dev:check-go-govulncheck",
                "test",
            ):
                assert excluded not in fast_expanded
            pre_push_expanded = expand_tasks(taskfile, "pre-push")
            assert "dev:check-go-govulncheck" not in pre_push_expanded
            assert "dev:check-go-govulncheck" not in task_block(taskfile, "fast")
            assert "dev:check-go-govulncheck" not in task_block(taskfile, "pre-push")
            for commit_gate in ("commit-msg", "commitlint"):
                assert commit_gate not in taskfile.lower()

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
                "taskfile.yml",
                "cobra",
                "pflag",
                "urfave/cli",
                "kong",
                "ci.actionlint",
                "ci.zizmor",
                "pre-push",
            ):
                assert needle in readme_lower, f"{needle!r} missing from Go README"
            assert "spdx" not in readme_lower
            assert_commit_rule(readme, readme_path)

            agents_path = first / "AGENTS.md"
            agents = read(agents_path)
            assert [line for line in agents.splitlines() if line.startswith("# ")] == [
                "# DevBase core agent rules"
            ]
            assert "# DevBase core agent rules" in agents
            assert "## Go agent rules" in agents
            assert "\n# Go agent rules" not in agents
            assert agents.index("# DevBase core agent rules") < agents.index("## Go agent rules")
            assert "Project: `demo-app`." in agents
            assert "demo-app" in agents.split("## Go agent rules", 1)[1]
            assert "`flag`" in agents
            assert "go vet ./..." in agents
            assert "govulncheck ./..." in agents
            assert_commit_rule(agents, agents_path)

            for locale in ("en", "ru"):
                doc_path = first / "docs" / locale / "README.md"
                doc = read(doc_path)
                assert "demo-app" in doc
                assert "https://github.com/kisev/devbase.git" in doc
                assert "task dev:setup" in doc
                assert_commit_rule(doc, doc_path)
            assert "(../ru/README.md)" in read(first / "docs/en/README.md")
            assert "(../en/README.md)" in read(first / "docs/ru/README.md")
            chooser = read(first / "CHANGELOG.md")
            assert "(changelog/en.md)" in chooser
            assert "(changelog/ru.md)" in chooser
            en_changelog = read(first / "changelog/en.md")
            ru_changelog = read(first / "changelog/ru.md")
            assert "(ru.md)" in en_changelog
            assert "(en.md)" in ru_changelog
            for text in (en_changelog, ru_changelog):
                assert "## [Unreleased]" in text
                assert "### Added" in text
            agents = read(first / "AGENTS.md")
            assert "multilingual changelog" in agents
            assert "changelog/en.md" in agents
            assert "changelog/ru.md" in agents
            assert "new required gate" in agents

    def test_go_agent_rules_cover_required_guidance(self) -> None:
        text = read(AGENT)
        assert text.startswith("# Go agent rules\n")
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
            "taskfile.yml",
            "ci.actionlint",
            "ci.zizmor",
            "cobra",
            "urfave/cli",
            "Conventional Commits 1.0.0",
        ):
            assert needle in flat, f"{needle!r} missing from Go agent rules"

    def test_rendered_yaml_and_toml_parse(self, subtests) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-bootstrap-go-parse-") as tmp:
            project = Path(tmp) / "project"
            proc = run_command(render_args(project), ROOT)
            assert proc.returncode == 0, combined(proc)
            for relative in ("mise.toml",):
                with subtests.test(toml=relative):
                    tomllib.loads(read(project / relative))
            for path, root_keys in (
                (project / "taskfile.yml", ("version", "includes", "tasks")),
                (
                    project / ".github/workflows/ci.yml",
                    ("name", "on", "permissions", "jobs"),
                ),
                (
                    TEMPLATE / "taskfile.yml.tmpl",
                    ("version", "includes", "tasks"),
                ),
            ):
                with subtests.test(yaml=path.name):
                    assert_yaml_structure(path, root_keys)
