"""Offline tests for the Go bootstrap template, agent rules and sync fixture."""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
import tempfile
import tomllib
from pathlib import Path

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
    "mise.toml",
    "taskfile.yml",
)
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

        raw_config = tomllib.loads(read(TEMPLATE / ".devbase" / "config.toml.tmpl"))
        assert raw_config["devbase"]["profiles"] == ["core", "ci", "go"]
        assert "spdx" not in raw_config["license"]
        raw_gates = tomllib.loads(read(TEMPLATE / ".devbase" / "gates.toml.tmpl"))
        assert raw_gates["profile_checks"] == EXPECTED_PROFILE_CHECKS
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
                first / ".devbase" / "config.toml",
                first / ".devbase" / "gates.toml",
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

            config = tomllib.loads(read(first / ".devbase" / "config.toml"))
            assert config["devbase"]["profiles"] == ["core", "ci", "go"]
            assert config["devbase"]["components"] == []
            assert config["devbase"]["exclude_components"] == []
            assert "source" not in config["devbase"]
            assert config["devbase"]["extensions"] == []
            assert "spdx" not in config["license"]
            assert config["license"]["copyright_holder"] == "Example Organization"
            assert config["license"]["copyright_year"] == "2026"
            assert set(config["license"]) == {"copyright_holder", "copyright_year"}
            assert config["overrides"].get("exclude") == []
            assert config["overrides"].get("excluded_tools") == []

            gates = tomllib.loads(read(first / ".devbase" / "gates.toml"))
            assert gates["profile_checks"] == EXPECTED_PROFILE_CHECKS
            assert "core.secrets" not in gates["profile_checks"]
            assert "core.vulnerabilities" not in gates["profile_checks"]
            for tier, expected in EXPECTED_TIERS.items():
                assert set(gates[tier]) == expected, f"unexpected {tier} tier"
            assert "dev:check-core-license-policy" not in gates["fast"]
            assert "dev:check-core-license-policy" in gates["required"]
            assert "dev:check-core-license-policy" in gates["pre-push"]
            assert "dev:check-core-license-policy" in gates["full"]
            for ci_task in ("dev:check-ci-actionlint", "dev:check-ci-zizmor"):
                for tier in ("required", "fast", "pre-push", "full"):
                    assert ci_task in gates[tier]
            for go_task in (
                "dev:check-go-gofmt",
                "dev:check-go-vet",
                "dev:check-go-staticcheck",
            ):
                for tier in ("required", "fast", "pre-push", "full"):
                    assert go_task in gates[tier]
            assert "dev:check-go-govulncheck" in gates["required"]
            assert "dev:check-go-govulncheck" in gates["full"]
            for tier in ("fast", "pre-push"):
                assert "dev:check-go-govulncheck" not in gates[tier]
            for tier in ("required", "pre-push", "full"):
                assert "test" in gates[tier]
            assert "test" not in gates["fast"]
            for task_name in gates["required"]:
                assert task_name in gates["full"]
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                assert task_name in gates["full"]

            mise = tomllib.loads(read(first / "mise.toml"))
            assert mise["tools"] == EXPECTED_TOOLS
            assert "bun" not in read(first / "mise.toml").lower()
            canonical = tomllib.loads(read(ROOT / "core" / "tools.toml"))
            for tool, version in EXPECTED_TOOLS.items():
                assert canonical["tools"][tool] == version, f"canonical pin drift: {tool}"

            taskfile = read(first / "taskfile.yml")
            assert (
                "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'"
                in taskfile
            )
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
            for task_name in gates["required"]:
                assert task_name in full_expanded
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
                "[profile_checks]",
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
            "[profile_checks]",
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
            for relative in (
                ".devbase/config.toml",
                ".devbase/gates.toml",
                "mise.toml",
            ):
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


class TestBootstrapGoFixture:
    def _source_commit(self, env: dict[str, str]) -> str:
        result = run_command(["git", "-C", str(ROOT), "rev-parse", "HEAD"], ROOT, env)
        assert result.returncode == 0, combined(result)
        commit = result.stdout.strip()
        assert re.search(FULL_COMMIT_RE, commit) is not None
        return commit

    def test_isolated_sync_check_gates_without_go_or_network_invocation(self, subtests) -> None:
        assert DEVBASE.is_file(), f"missing DevBase engine: {DEVBASE}"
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
            assert render.returncode == 0, combined(render)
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
            assert dry_run.returncode == 0, combined(dry_run)
            assert "CREATE LICENSE" in dry_run.stdout
            for relative in (
                "LICENSE",
                ".editorconfig",
                ".devbase/manifest.json",
            ):
                assert not (project / relative).exists(), f"dry-run wrote {relative}"
            for relative in PROJECT_OWNED_PATHS:
                assert read(project / relative) == before[relative]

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
            assert sync.returncode == 0, combined(sync)
            for relative in EXPECTED_MANAGED_FILES:
                assert (project / relative).is_file(), f"missing synced file: {relative}"
            assert not (project / "go.sum").exists()

            commit = self._source_commit(env)
            manifest = json.loads(read(project / ".devbase" / "manifest.json"))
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
            assert manifest["profiles"] == ["core", "ci", "go"]
            assert manifest["components"] == EXPECTED_COMPONENTS
            for forbidden_component in ("core.secrets", "core.vulnerabilities"):
                assert forbidden_component not in manifest["components"]
            assert set(manifest["files"]) == EXPECTED_MANAGED_FILES
            for destination, entry in manifest["files"].items():
                for key in ("source", "profile", "tool", "sha256"):
                    assert isinstance(entry.get(key), str), (
                        f"bad manifest entry {destination}.{key}"
                    )

            license_text = read(project / "LICENSE")
            assert "MIT License" in license_text
            assert "Copyright (c) 2026 Example Organization" in license_text

            config = devbase.load_config(project / ".devbase/config.toml")
            commands = {
                check.task_name: check.command
                for check in devbase.load_profile_checks(ROOT, None, config)
            }
            for task_name in EXPECTED_GENERATED_TASKS:
                with subtests.test(task=task_name):
                    assert task_name in commands
            for command in (
                "gofmt -l .",
                "go vet ./...",
                "staticcheck ./...",
                "govulncheck ./...",
            ):
                assert command in "\n".join(commands.values())
            for stale in ("core.secrets", "core.vulnerabilities"):
                assert stale not in commands
            assert "dev:check-core-secrets" not in commands
            assert "dev:check-core-vulnerabilities" not in commands

            hooks = (project / ".pre-commit-config.yaml").read_text()
            assert "id: gofmt" in hooks
            assert r"\.go$" in hooks
            assert 'gofmt -l -- "$@"' in hooks
            assert "govulncheck" not in hooks
            assert "staticcheck" not in hooks
            assert "go vet" not in hooks

            for relative in PROJECT_OWNED_PATHS:
                assert read(project / relative) == before[relative], (
                    f"project-owned file changed by sync: {relative}"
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
            assert repeat.returncode == 0, combined(repeat)
            assert "No changes" in repeat.stdout
            assert snapshot_tree(project) == after_sync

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
            assert dry_noop.returncode == 0, combined(dry_noop)
            assert "No changes" in dry_noop.stdout
            assert snapshot_tree(project) == after_sync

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
            assert pinned.returncode == 0, combined(pinned)
            assert "No changes" in pinned.stdout
            assert snapshot_tree(project) == after_sync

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
            assert check.returncode == 0, combined(check)
            assert check.stdout.strip() == "OK"
            assert snapshot_tree(project) == after_sync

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
            assert gates.returncode == 0, combined(gates)
            assert gates.stdout.strip() == "ok"

            assert "@@" not in "".join(text for text in before.values())
            assert not log_path.exists(), (
                log_path.read_text(encoding="utf-8") if log_path.exists() else ""
            )
