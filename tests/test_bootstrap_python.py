"""Offline smoke tests for the Python bootstrap template and agent rules."""

from __future__ import annotations

import json
import re
import subprocess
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
    "core.prek-validate": "prek-validate",
    "core.license-policy": "dev:check-core-license-policy",
    "ci.actionlint": "dev:check-ci-actionlint",
    "ci.zizmor": "dev:check-ci-zizmor",
    "python.ruff-check": "dev:check-python-ruff-check",
    "python.ruff-format": "dev:check-python-ruff-format",
    "python.ty": "dev:check-python-ty",
    "python.uv-lock": "dev:check-python-uv-lock",
    "python.pytest": "test",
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
    "core.prek",
    "core.editorconfig",
    "core.license",
    "core.license-policy",
    "ci.actionlint",
    "ci.zizmor",
    "ci.github",
    "python.ruff",
    "python.ty",
    "python.uv",
    "python.pytest",
}
EXPECTED_TOOLS = (
    "task",
    "aqua:j178/prek",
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
    "dev:check-core-prek-validate",
    "dev:check-core-license-policy",
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    *PYTHON_CHECK_TASKS,
    "dev:check-python-pytest",
)
PLACEHOLDER_RE = re.compile(r"@@[^@\r\n]*@@")
ALLOWED_PLACEHOLDERS = {
    "@@PROJECT_NAME@@",
    "@@DEVBASE_TASKFILE_SHA256@@",
    "@@COPYRIGHT_HOLDER@@",
    "@@COPYRIGHT_YEAR@@",
}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def git_head() -> str:
    proc = run_command(["git", "-C", str(ROOT), "rev-parse", "HEAD"], ROOT, offline_env())
    if proc.returncode != 0:
        raise AssertionError(f"cannot resolve git HEAD: {combined(proc)}")
    return proc.stdout.strip()


class TestPythonTemplateFiles:
    def test_template_and_agent_files_exist_non_empty_and_have_no_secrets(self) -> None:
        assert TEMPLATE.is_dir(), f"missing Python template tree: {TEMPLATE}"
        actual = {
            path.relative_to(TEMPLATE).as_posix() for path in TEMPLATE.rglob("*") if path.is_file()
        }
        assert actual == TEMPLATE_FILES
        assert not any(path.name == "AGENTS.md" for path in TEMPLATE.rglob("*")), (
            "template trees must not define AGENTS.md"
        )
        assert AGENT.is_file(), f"missing Python agent rules: {AGENT}"

        paths = sorted(path for path in TEMPLATE.rglob("*") if path.is_file())
        paths.append(AGENT)
        for path in paths:
            text = read(path)
            assert text.strip(), f"empty template or agent file: {path}"
            assert_no_secrets(path, text)
            for token in PLACEHOLDER_RE.findall(text):
                assert token in ALLOWED_PLACEHOLDERS, f"unknown placeholder {token} in {path}"
            if path.name != "uv.lock.tmpl":  # uv writes artifact URLs and hashes on one line.
                for line in text.splitlines():
                    assert len(line) <= 120, f"long line in {path}: {line}"

    def test_python_agent_rules_cover_required_guidance(self) -> None:
        text = read(AGENT)
        assert text.startswith("# Python agent rules\n")
        assert "LLM" not in text
        assert "OCR" not in text
        for needle in (
            "standard-library",
            "argparse",
            "pytest-xdist",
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
            "devbase-tests",
            "uv sync --locked",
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
            assert needle in text, f"{needle!r} missing from Python agent rules"


class TestPythonTemplateRender:
    def render_python(self, output: Path) -> None:
        assert BOOTSTRAP.is_file(), f"missing bootstrap renderer: {BOOTSTRAP}"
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
        assert result.returncode == 0, (
            f"bootstrap render failed\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )

    def test_render_is_deterministic_and_replaces_all_placeholders_without_secrets(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-python-template-") as tmp:
            root = Path(tmp)
            first = root / "first"
            second = root / "second"
            self.render_python(first)
            self.render_python(second)
            snapshot = snapshot_tree(first)
            assert snapshot == snapshot_tree(second)

            rendered_paths = set(snapshot)
            assert rendered_paths == RENDERED_DESTINATIONS
            assert not any(path.endswith(".tmpl") for path in rendered_paths)
            for relative in sorted(rendered_paths):
                path = first / relative
                text = read(path)
                assert PLACEHOLDER_RE.search(text) is None, (
                    f"unresolved placeholder in rendered {relative}"
                )
                assert_no_secrets(path, text)

            config = tomllib.loads(read(first / ".devbase/config.toml"))
            assert "source" not in config["devbase"]
            assert config["license"]["copyright_holder"] == HOLDER
            assert config["license"]["copyright_year"] == YEAR
            assert PROJECT_NAME in read(first / "pyproject.toml")
            assert PROJECT_NAME in read(first / "README.md")

    def test_rendered_config_gates_taskfile_and_mise_match_contract(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-python-contract-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)

            config = tomllib.loads(read(project / ".devbase/config.toml"))
            assert config["devbase"]["profiles"] == ["core", "ci", "python"]
            assert config["devbase"]["components"] == []
            assert config["devbase"]["exclude_components"] == []
            assert "source" not in config["devbase"]
            assert config["devbase"]["extensions"] == []
            assert "spdx" not in config["license"]
            assert config["license"]["copyright_holder"] == HOLDER
            assert config["license"]["copyright_year"] == YEAR
            assert set(config["license"]) == {"copyright_holder", "copyright_year"}
            assert config["overrides"].get("exclude") == []
            assert config["overrides"].get("excluded_tools") == []
            assert config["overrides"].get("paths") == {"ruff": [], "ty": []}

            raw_text = read(project / ".devbase/config.toml").lower()
            for forbidden in ("spdx", "core.secrets", "core.vulnerabilities"):
                assert forbidden not in raw_text

            gates = tomllib.loads(read(project / ".devbase/gates.toml"))
            assert gates["profile_checks"] == EXPECTED_PROFILE_CHECKS
            assert gates["profile_checks"]["python.pytest"] == "test"
            assert "dev:check-python-pytest" not in read(project / ".devbase/gates.toml")
            assert "core.secrets" not in gates["profile_checks"]
            assert "core.vulnerabilities" not in gates["profile_checks"]
            assert "dev:check-core-license-policy" not in gates["fast"]
            for tier in ("required", "pre-push", "full"):
                assert "dev:check-core-license-policy" in gates[tier]
            for tier in ("required", "fast", "pre-push", "full"):
                for task_name in ("dev:check-ci-actionlint", "dev:check-ci-zizmor"):
                    assert task_name in gates[tier]
                for task_name in PYTHON_CHECK_TASKS:
                    assert task_name in gates[tier]
            for tier in ("required", "pre-push", "full"):
                assert "test" in gates[tier]
            assert "test" not in gates["fast"]
            for task_name in gates["required"]:
                assert task_name in gates["full"]
            for mapped in EXPECTED_PROFILE_CHECKS.values():
                assert mapped in gates["full"]

            taskfile = read(project / "taskfile.yml")
            assert (
                "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'"
                in taskfile
            )
            assert "flatten: true" in taskfile
            assert ".devbase/taskfile.yml" not in taskfile
            for forbidden in ("remotes:", "commitlint", "commit-msg"):
                assert forbidden not in taskfile.lower()
            assert "task --offline dev:check-python-pytest" in task_block(taskfile, "test")
            assert "UV_LOCKED: '1'" in taskfile
            assert "UV_OFFLINE: '1'" in taskfile
            assert "task --offline dev:check" in task_block(taskfile, "devbase-check")
            assert "prek validate-config .pre-commit-config.yaml" in task_block(
                taskfile, "prek-validate"
            )
            fast_calls = task_calls(task_block(taskfile, "fast"))
            for expected in (
                "devbase-check",
                "prek-validate",
                "dev:check-ci-actionlint",
                "dev:check-ci-zizmor",
                *PYTHON_CHECK_TASKS,
            ):
                assert expected in fast_calls
            assert "dev:check-core-license-policy" not in fast_calls
            assert "test" not in fast_calls
            pre_push_calls = task_calls(task_block(taskfile, "pre-push"))
            assert "fast" in pre_push_calls
            assert "test" in pre_push_calls
            assert "dev:check-core-license-policy" in pre_push_calls
            full_calls = task_calls(task_block(taskfile, "full"))
            assert "fast" in full_calls
            assert "test" in full_calls
            assert "dev:check-core-license-policy" in full_calls
            full_expanded = expand_tasks(taskfile, "full")
            for task_name in gates["required"]:
                assert task_name in full_expanded
            for mapped in EXPECTED_PROFILE_CHECKS.values():
                assert mapped in full_expanded
            assert "dev:check-core-license-policy" not in expand_tasks(taskfile, "fast")
            assert taskfile.count("task --offline dev:check-python-pytest") == 1

            canonical = tomllib.loads(read(TOOLS))["tools"]
            mise = tomllib.loads(read(project / "mise.toml"))
            assert set(mise["tools"]) == set(EXPECTED_TOOLS)
            for tool in EXPECTED_TOOLS:
                assert mise["tools"][tool] == canonical[tool], (
                    f"mise pin for {tool} does not match core/tools.toml"
                )
            assert mise["tools"]["ruff"] == "0.17.8"
            assert mise["tools"]["ty"] == "1.5.0"
            assert mise["tools"]["uv"] == "0.14.0"
            assert "pytest" not in mise["tools"] and "pipx:pytest" not in mise["tools"]
            assert "bun" not in read(project / "mise.toml").lower()
            raw_mise = tomllib.loads(read(TEMPLATE / "mise.toml.tmpl"))
            assert raw_mise["tools"] == mise["tools"]

    def test_pyproject_uv_lock_and_stdlib_sources(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-python-meta-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)

            pyproject_text = read(project / "pyproject.toml")
            pyproject = tomllib.loads(pyproject_text)
            assert pyproject["project"]["name"] == PROJECT_NAME
            assert pyproject["project"]["version"] == "0.1.0"
            assert ">=3.12" in pyproject["project"]["requires-python"]
            assert pyproject["project"]["dependencies"] == []
            assert "optional-dependencies" not in pyproject["project"]
            assert pyproject["project"]["scripts"][PROJECT_NAME] == "app.cli:main"
            assert pyproject["tool"]["uv"]["package"] is False
            for forbidden in ("typer", "pydantic"):
                assert forbidden not in pyproject_text.lower()
                assert forbidden not in read(TEMPLATE / "pyproject.toml.tmpl").lower()

            uv_lock_text = read(project / "uv.lock")
            uv_lock = tomllib.loads(uv_lock_text)
            assert uv_lock["version"] == 1
            assert "requires-python" in uv_lock
            packages = {entry["name"]: entry for entry in uv_lock["package"]}
            package = packages[PROJECT_NAME]
            assert not package.get("dependencies")
            assert pyproject["dependency-groups"]["dev"] == [{"include-group": "devbase-tests"}]
            for name, version in (("pytest", "9.2.0"), ("pytest-xdist", "3.9.0")):
                assert packages[name]["version"] == version
                assert f"{name}=={version}" in pyproject["dependency-groups"]["devbase-tests"]
                assert all(
                    wheel["hash"].startswith("sha256:") for wheel in packages[name]["wheels"]
                )
            assert pyproject["tool"]["pytest"]["ini_options"]["addopts"] == "-n 2"
            assert package["name"] == PROJECT_NAME
            assert package["version"] == "0.1.0"
            assert package["source"] == {"virtual": "."}
            for forbidden in ("typer", "pydantic"):
                assert forbidden not in uv_lock_text.lower()

            cli_text = read(project / "src/app/cli.py")
            assert "import argparse" in cli_text
            assert f'prog="{PROJECT_NAME}"' in cli_text
            for forbidden in ("import pytest", "import typer", "import pydantic"):
                assert forbidden not in cli_text
            assert "def main(argv" in cli_text
            assert 'if __name__ == "__main__":' in cli_text

            test_text = read(project / "tests/test_cli.py")
            assert "import pytest" in test_text and "unittest" not in test_text
            assert "@pytest.mark.parametrize" in test_text
            for forbidden in ("typer", "pydantic"):
                assert forbidden not in test_text.lower()

            init_text = read(project / "src/app/__init__.py")
            assert PROJECT_NAME in init_text
            assert "__version__" in init_text

    def test_rendered_agents_readme_and_docs_surface_commit_rule_and_guidance(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-python-docs-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)

            agents_path = project / "AGENTS.md"
            agents = read(agents_path)
            assert [line for line in agents.splitlines() if line.startswith("# ")] == [
                "# DevBase core agent rules"
            ]
            assert "# DevBase core agent rules" in agents
            assert "## Python agent rules" in agents
            assert "\n# Python agent rules" not in agents
            assert agents.index("# DevBase core agent rules") < agents.index(
                "## Python agent rules"
            )
            assert PROJECT_NAME in agents
            assert "argparse" in agents
            assert "pytest-xdist" in agents
            assert "ruff check ." in agents
            assert "ty check ." in agents
            assert_commit_rule(agents, agents_path)
            for line in agents.splitlines():
                assert len(line) <= 120, f"long rendered AGENTS line: {line}"

            readme_path = project / "README.md"
            readme = read(readme_path)
            assert readme.startswith(f"# {PROJECT_NAME}\n")
            for needle in (
                "standard-library",
                "argparse",
                "pytest-xdist",
                "uv run --locked --offline pytest -n 0",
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
                "uv sync --locked",
                "duplicate linters",
                "task full",
                "dev:check-core-license-policy",
                "[profile_checks]",
                "AGENTS.md",
            ):
                assert needle in readme, f"{needle!r} missing from Python README"
            assert_commit_rule(readme, readme_path)
            for line in readme.splitlines():
                assert len(line) <= 120, f"long rendered README line: {line}"
            assert "commitlint" not in readme.lower()

            en_path = project / "docs/en/README.md"
            ru_path = project / "docs/ru/README.md"
            en = read(en_path)
            ru = read(ru_path)
            assert "(../ru/README.md)" in en
            assert "(../en/README.md)" in ru
            assert PROJECT_NAME in en
            assert PROJECT_NAME in ru
            assert_commit_rule(en, en_path)
            assert_commit_rule(ru, ru_path)
            chooser = read(project / "CHANGELOG.md")
            assert "(changelog/en.md)" in chooser
            assert "(changelog/ru.md)" in chooser
            en_changelog = read(project / "changelog/en.md")
            ru_changelog = read(project / "changelog/ru.md")
            assert "(ru.md)" in en_changelog
            assert "(en.md)" in ru_changelog
            for text in (en_changelog, ru_changelog):
                assert "## [Unreleased]" in text
                assert "### Added" in text
            agents = read(project / "AGENTS.md")
            assert "multilingual changelog" in agents
            assert "changelog/en.md" in agents
            assert "changelog/ru.md" in agents
            assert "new required gate" in agents

    def test_rendered_python_tests_and_cli_run_offline_with_stdlib(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-python-smoke-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)

            # Reuse the prepared runner. The rendered lock is checked independently.
            lock = run_command(["uv", "lock", "--check", "--offline"], project, offline_env())
            assert lock.returncode == 0, combined(lock)
            env = offline_env()
            # Filters and reports requested for DevBase belong to the outer suite.
            env.pop("PYTEST_ADDOPTS", None)
            tests = run_command([sys.executable, "-m", "pytest", "-vv"], project, env)
            output = combined(tests)
            assert tests.returncode == 0, output
            assert "test_greeting[default]" in output
            assert "test_greeting[named]" in output
            assert "2 passed" in output

            cli = run_command(
                [sys.executable, "-S", "-m", "app.cli", "--name", "DevBase"],
                project,
                offline_env({"PYTHONPATH": str(project / "src")}),
            )
            assert cli.returncode == 0, f"rendered CLI failed:\n{combined(cli)}"
            assert cli.stdout.strip() == "Hello, DevBase!"

            default_cli = run_command(
                [sys.executable, "-S", "-m", "app.cli"],
                project,
                offline_env({"PYTHONPATH": str(project / "src")}),
            )
            assert default_cli.returncode == 0, combined(default_cli)
            assert default_cli.stdout.strip() == "Hello, world!"

    def test_raw_templates_parse_as_toml_and_rendered_yaml_parses(self, subtests) -> None:
        for relative in (
            ".devbase/config.toml.tmpl",
            ".devbase/gates.toml.tmpl",
            "mise.toml.tmpl",
            "pyproject.toml.tmpl",
            "uv.lock.tmpl",
        ):
            with subtests.test(toml=relative):
                tomllib.loads(read(TEMPLATE / relative))
        raw_gates = tomllib.loads(read(TEMPLATE / ".devbase/gates.toml.tmpl"))
        assert raw_gates["profile_checks"] == EXPECTED_PROFILE_CHECKS

        assert_yaml_structure(TEMPLATE / "taskfile.yml.tmpl", ("version", "includes", "tasks"))
        with tempfile.TemporaryDirectory(prefix="devbase-python-yaml-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)
            for relative, root_keys in {
                "taskfile.yml": ("version", "includes", "tasks"),
                ".github/workflows/ci.yml": ("name", "on", "permissions", "jobs"),
            }.items():
                with subtests.test(yaml=relative):
                    assert_yaml_structure(project / relative, root_keys)


class TestPythonSyncCheckFixture:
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
        assert result.returncode == 0, combined(result)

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
        assert BOOTSTRAP.is_file()
        assert DEVBASE.is_file()
        head = git_head()
        assert re.search(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$", head) is not None

        with tempfile.TemporaryDirectory(prefix="devbase-python-sync-") as tmp:
            project = Path(tmp) / "project"
            self.render_python(project)
            initial = snapshot_tree(project)
            assert set(initial) == RENDERED_DESTINATIONS
            assert "source" not in tomllib.loads(read(project / ".devbase/config.toml"))["devbase"]

            sync = self.devbase_cli("sync", project)
            assert sync.returncode == 0, f"fixture sync failed:\n{combined(sync)}"
            for relative in MANAGED_FILES:
                assert (project / relative).is_file(), f"missing synced fixture file: {relative}"

            for relative in sorted(PROJECT_OWNED_PATHS):
                assert (project / relative).read_bytes() == initial[relative], (
                    f"project-owned file changed by sync: {relative}"
                )

            manifest_path = project / ".devbase/manifest.json"
            manifest = json.loads(read(manifest_path))
            assert manifest["schema_version"] == 3
            assert re.search(r"^[0-9a-f]{64}$", manifest["runtime_sha256"]) is not None
            assert {p.name for p in (project / ".devbase").iterdir()} == {
                "config.toml",
                "gates.toml",
                "manifest.json",
            }
            assert manifest["base_source"] == {
                "url": "https://github.com/kisev/devbase.git",
                "commit": head,
            }
            assert re.search(r"^[0-9a-f]{64}$", manifest["base_fingerprint"]) is not None
            assert set(manifest["profiles"]) == {"core", "ci", "python"}
            assert len(manifest["profiles"]) == 3
            assert set(manifest["components"]) == EXPECTED_COMPONENTS
            assert len(manifest["components"]) == len(EXPECTED_COMPONENTS)
            for forbidden in (
                "core.secrets",
                "core.vulnerabilities",
            ):
                assert forbidden not in manifest["components"]
            config = devbase.load_config(project / ".devbase/config.toml")
            commands = {
                check.task_name: check.command
                for check in devbase.load_profile_checks(ROOT, None, config)
            }
            for forbidden in (
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
            ):
                assert forbidden not in commands
            for managed in (
                "LICENSE",
                "ruff.toml",
                "ty.toml",
                ".github/workflows/devbase-fast.yml",
                ".github/workflows/devbase-pre-push.yml",
                ".github/workflows/devbase-full.yml",
                ".github/actions/devbase-setup/action.yml",
            ):
                assert managed in manifest["files"]
            for owned in sorted(PROJECT_OWNED_PATHS):
                assert owned not in manifest["files"], f"project-owned path managed: {owned}"
            assert ".github/workflows/ci.yml" not in manifest["files"]

            license_text = read(project / "LICENSE")
            assert "MIT License" in license_text
            assert f"Copyright (c) {YEAR} {HOLDER}" in license_text

            ruff_config = tomllib.loads(read(project / "ruff.toml"))
            assert ruff_config["target-version"] == "py312"
            assert ruff_config["line-length"] == 100
            ty_config = tomllib.loads(read(project / "ty.toml"))
            assert ty_config["environment"]["python-version"] == "3.12"
            assert ".devbase" in ty_config["src"]["exclude"]

            for task_name in GENERATED_CHECK_TASKS:
                assert task_name in commands
            for command in (
                "ruff check .",
                "ruff format --check .",
                "ty check .",
                "uv lock --check",
                "actionlint -no-color -shellcheck= -pyflakes=",
                "zizmor --offline --format plain --no-progress --color never .github/workflows",
                'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .',
            ):
                assert command in "\n".join(commands.values())
            assert commands["dev:check-python-pytest"] == "uv run pytest"

            hooks = (project / ".pre-commit-config.yaml").read_text()
            assert "id: ruff-check" in hooks
            assert "id: ruff-format" in hooks
            assert "id: uv-lock" in hooks
            assert "pytest" not in hooks.lower()
            assert "id: ty" not in hooks
            assert "http://" not in hooks
            assert "https://" not in hooks

            for workflow in (
                ".github/workflows/devbase-fast.yml",
                ".github/workflows/devbase-pre-push.yml",
                ".github/workflows/devbase-full.yml",
            ):
                assert "workflow_call" in read(project / workflow)
            assert (project / ".github/workflows/ci.yml").read_bytes() == initial[
                ".github/workflows/ci.yml"
            ]

            manifest_bytes = manifest_path.read_bytes()
            after_sync = snapshot_tree(project)
            repeat = self.devbase_cli("sync", project)
            assert repeat.returncode == 0, combined(repeat)
            assert "No changes" in repeat.stdout
            assert manifest_path.read_bytes() == manifest_bytes
            assert snapshot_tree(project) == after_sync

            before_check = snapshot_tree(project)
            check = self.devbase_cli("check", project)
            assert check.returncode == 0, f"fixture check failed:\n{combined(check)}"
            assert "OK" in check.stdout
            assert "TOOL_DRIFT" not in combined(check)
            assert snapshot_tree(project) == before_check

            pinned_check = self.devbase_cli("check", project, "--devbase", str(ROOT))
            assert pinned_check.returncode == 0, (
                f"pinned fixture check failed:\n{combined(pinned_check)}"
            )
            assert "OK" in pinned_check.stdout

            before_pinned = snapshot_tree(project)
            pinned = self.devbase_cli("sync", project, "--devbase", str(ROOT))
            assert pinned.returncode == 0, combined(pinned)
            assert "No changes" in pinned.stdout
            assert snapshot_tree(project) == before_pinned

            before_dry = snapshot_tree(project)
            dry_run = self.devbase_cli("sync", project, "--dry-run")
            assert dry_run.returncode == 0, combined(dry_run)
            assert "No changes" in dry_run.stdout
            assert snapshot_tree(project) == before_dry

            gates = self.devbase_cli("gates", project)
            assert gates.returncode == 0, combined(gates)
            assert gates.stdout.strip() == "ok"
