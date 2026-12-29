"""Unit tests for the standalone DevBase core engine.

Uses only the standard library and isolated temporary DevBase source fixtures.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import TypedDict

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "devbase.py"


def _load_devbase_module():
    spec = importlib.util.spec_from_file_location("devbase_core_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DEVBASE = _load_devbase_module()

FIXTURE_PROFILES = (
    "core",
    "docs",
    "shell",
    "python",
    "rust",
    "node",
    "ci",
    "security",
    "typescript",
    "go",
)
FIXTURE_PROFILE_COMPONENTS = {
    "core": (
        "core.sync",
        "core.taskfile",
        "core.lefthook",
        "core.editorconfig",
        "core.license",
        "core.license-policy",
    ),
    "docs": ("docs.ryl", "docs.tombi", "docs.markdownlint", "docs.mdformat"),
    "shell": ("shell.shellcheck", "shell.shfmt"),
    "python": ("python.ruff", "python.ty", "python.uv", "python.pytest"),
    "rust": ("rust.rustfmt", "rust.clippy", "rust.nextest", "rust.deny"),
    "node": ("node.oxlint", "node.oxfmt"),
    "ci": ("ci.actionlint", "ci.zizmor", "ci.github"),
    "security": ("security.secrets", "security.vulnerabilities"),
    "typescript": (
        "typescript.oxlint",
        "typescript.oxfmt",
        "typescript.tsc",
        "typescript.vitest",
    ),
    "go": ("go.fmt", "go.vet", "go.staticcheck", "go.govulncheck"),
}


TEMPLATES = {
    "stacks/core/files/.editorconfig.tmpl": "root = true\n\n[*]\nindent_style = space\n",
    "packs/licenses/LICENSE.tmpl": (
        "MIT License\n\n"
        "Copyright (c) @@CONFIG:license.copyright_year@@ @@CONFIG:license.copyright_holder@@\n\n"
        "Permission is hereby granted, free of charge, to any person obtaining a copy\n"
        'of this software and associated documentation files (the "Software"), to deal\n'
        "in the Software without restriction, including without limitation the rights\n"
        "to use, copy, modify, merge, publish, distribute, sublicense, and/or sell\n"
        "copies of the Software, and to permit persons to whom the Software is\n"
        "furnished to do so, subject to the following conditions:\n\n"
        "The above copyright notice and this permission notice shall be included in all\n"
        "copies or substantial portions of the Software.\n\n"
        'THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\n'
        "IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\n"
        "FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\n"
        "AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\n"
        "LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\n"
        "OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\n"
        "SOFTWARE.\n"
    ),
    "stacks/core/files/.devbase/taskfile.yml.tmpl": (
        "version: '3'\n"
        "# placeholders {{.TASK}} and {{if .CI}}ci{{end}} must be preserved\n"
        "tasks:\n"
        "  dev:sync:\n"
        "    cmds:\n"
        "      - python3 .devbase/devbase.py sync\n"
        "@@PROFILE_CHECK_TASKS@@\n"
    ),
    "stacks/core/files/.devbase/lefthook.yml.tmpl": ("pre-commit:\n  jobs:\n@@HOOK_JOBS@@\n"),
    "stacks/docs/files/.ryl.toml.tmpl": "exclude = [@@IGNORE_TOML:ryl@@]\n",
    "stacks/docs/files/tombi.toml.tmpl": "exclude = [@@IGNORE_TOML:tombi@@]\n",
    "stacks/docs/files/.markdownlint-cli2.jsonc.tmpl": (
        '{\n  "ignore": [@@IGNORE_JSON:markdownlint@@]\n}\n'
    ),
    "stacks/docs/files/.mdformat.toml.tmpl": "exclude = [@@IGNORE_TOML:mdformat@@]\n",
    "stacks/shell/files/.shellcheckrc.tmpl": "disable=SC2034\n",
    "stacks/python/files/ruff.toml.tmpl": "exclude = [@@IGNORE_TOML:ruff@@]\n",
    "stacks/python/files/ty.toml.tmpl": (
        'python-version = "3.12"\nexclude = [".devbase"@@IGNORE_TOML_SUFFIX:ty@@]\n'
    ),
    "stacks/rust/files/rustfmt.toml.tmpl": 'edition = "2024"\n',
    "stacks/rust/files/clippy.toml.tmpl": "warn-unused = true\n",
    "stacks/rust/files/deny.toml.tmpl": '[bans]\nmultiple-versions = "warn"\n',
    "stacks/node/files/.oxlintrc.json.tmpl": ('{\n  "ignore": [@@IGNORE_JSON:oxlint@@]\n}\n'),
    "stacks/node/files/.oxfmtrc.json.tmpl": ('{\n  "ignore": [@@IGNORE_JSON:oxfmt@@]\n}\n'),
    "stacks/typescript/files/.oxlintrc.json.tmpl": (
        '{\n  "typescript": true,\n  "ignore": [@@IGNORE_JSON:oxlint@@]\n}\n'
    ),
    "stacks/typescript/files/.oxfmtrc.json.tmpl": (
        '{\n  "typescript": true,\n  "ignore": [@@IGNORE_JSON:oxfmt@@]\n}\n'
    ),
    "templates/hooks/docs.ryl.yml": (
        "- name: ryl-check\n"
        "  glob: '**/*.toml'\n"
        "  run: ryl check {staged_files}\n"
        "- name: ryl-format\n"
        "  glob: '**/*.toml'\n"
        "  run: ryl format --check {staged_files}\n"
    ),
    "templates/hooks/docs.tombi.yml": (
        "- name: tombi-lint\n  glob: '**/*.toml'\n  run: tombi lint --offline {staged_files}\n"
    ),
    "templates/hooks/docs.markdownlint.yml": (
        "- name: markdownlint\n  glob: '**/*.md'\n  run: markdownlint-cli2 {staged_files}\n"
    ),
    "templates/hooks/docs.mdformat.yml": (
        "- name: mdformat\n  glob: '**/*.md'\n  run: mdformat --check --exclude 'skills/**' {staged_files}\n"
    ),
    "templates/hooks/shell.shellcheck.yml": (
        "- name: shellcheck\n  glob: '**/*.sh'\n  run: shellcheck {staged_files}\n"
    ),
    "templates/hooks/shell.shfmt.yml": (
        "- name: shfmt\n  glob: '**/*.sh'\n  run: shfmt -d {staged_files}\n"
    ),
    "templates/hooks/python.ruff.yml": "- name: ruff\n  glob: '**/*.py'\n",
    "templates/hooks/python.uv.yml": "- name: uv-lock\n  glob: '**/*.toml'\n",
    "templates/hooks/rust.rustfmt.yml": "- name: rustfmt\n  glob: '**/*.rs'\n",
    "templates/hooks/node.oxlint.yml": "- name: oxlint\n  glob: '**/*.js'\n",
    "templates/hooks/typescript.oxlint.yml": "- name: oxlint\n  glob: '**/*.ts'\n",
    "templates/hooks/go.fmt.yml": "- name: gofmt\n  glob: '**/*.go'\n",
    "templates/hooks/ci.actionlint.yml": (
        "- name: actionlint\n"
        "  glob: '.github/workflows/*.{yml,yaml}'\n"
        "  run: actionlint -no-color -shellcheck= -pyflakes= {staged_files}\n"
    ),
    "templates/hooks/ci.zizmor.yml": (
        "- name: zizmor-workflows\n"
        "  glob: '.github/workflows/*.{yml,yaml}'\n"
        "  run: zizmor --offline --format plain --no-progress --color never {staged_files}\n"
        "- name: zizmor-actions\n"
        "  glob: '.github/actions/*/action.yml'\n"
        "  run: zizmor --offline --format plain --no-progress --color never {staged_files}\n"
    ),
    "stacks/ci/files/.github/workflows/devbase-fast.yml.tmpl": "name: DevBase fast\n",
    "stacks/ci/files/.github/workflows/devbase-pre-push.yml.tmpl": "name: DevBase pre-push\n",
    "stacks/ci/files/.github/workflows/devbase-full.yml.tmpl": "name: DevBase full\n",
    "stacks/ci/files/.github/workflows/devbase-security.yml.tmpl": "name: DevBase security\n",
    "stacks/ci/files/.github/workflows/devbase-docs-site.yml.tmpl": "name: DevBase docs site\n",
    "stacks/ci/files/.github/actions/devbase-setup/action.yml.tmpl": ("name: DevBase setup\n"),
    "core/tools.toml": (
        'schema_version = 1\n\n[tools]\ntask = "3.55.0"\nruff = "0.17.8"\nlefthook = "2.3.3"\n'
        'node = "26.15.1"\nmise = "2026.12.11"\n"aqua:rhysd/actionlint" = "1.7.12"\n'
        'shfmt = "3.15.0"\ntombi = "1.12.1"\ngo = "1.27.5"\n'
    ),
    "packs/licenses/matrixseqexpl.json.gz": "opaque test snapshot",
    "packs/licenses/license_policy.py": (
        "#!/usr/bin/env python3\nprint('license policy fixture')\n"
    ),
}


CHECK_FIXTURES = {
    "core": (
        "[[checks]]\n"
        'id = "core-sanity"\n'
        'component = "core.taskfile"\n'
        'tool = "taskfile"\n'
        'description = "Load managed Taskfile tasks"\n'
        'command = "task --list-all"\n'
        'tiers = ["fast", "pre-push", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "license-policy"\n'
        'component = "core.license-policy"\n'
        'tool = "devbase-script"\n'
        'description = "Report license compatibility and coverage gaps offline"\n'
        """command = 'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .'\n"""
        'tiers = ["pre-push", "full"]\n'
    ),
    "docs": (
        "[[checks]]\n"
        'id = "ryl-check"\n'
        'component = "docs.ryl"\n'
        'tool = "ryl"\n'
        'description = "Lint TOML documents with ryl"\n'
        'command = "ryl check ."\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "ryl-format"\n'
        'component = "docs.ryl"\n'
        'tool = "ryl"\n'
        'description = "Check TOML formatting with ryl"\n'
        'command = "ryl format --check ."\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "tombi"\n'
        'component = "docs.tombi"\n'
        'tool = "tombi"\n'
        'description = "Lint TOML documents"\n'
        'command = "tombi lint --offline ."\n'
        'tiers = ["fast", "pre-push", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "markdownlint"\n'
        'component = "docs.markdownlint"\n'
        'tool = "markdownlint"\n'
        'description = "Lint Markdown documents"\n'
        'command = "markdownlint-cli2 ."\n'
        'tiers = ["fast", "pre-push", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "mdformat"\n'
        'component = "docs.mdformat"\n'
        'tool = "mdformat"\n'
        'description = "Check Markdown formatting"\n'
        "command = \"mdformat --check --exclude 'skills/**' .\"\n"
        'tiers = ["pre-push", "full"]\n'
    ),
    "shell": (
        "[[checks]]\n"
        'id = "shellcheck"\n'
        'component = "shell.shellcheck"\n'
        'tool = "shellcheck"\n'
        'description = "Lint shell scripts"\n'
        'command = "shellcheck scripts/*.sh"\n'
        'tiers = ["fast", "pre-push", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "shfmt"\n'
        'component = "shell.shfmt"\n'
        'tool = "shfmt"\n'
        'description = "Check shell script formatting"\n'
        'command = "shfmt -d scripts/*.sh"\n'
        'tiers = ["fast", "pre-push", "full"]\n'
    ),
    "python": (
        "[[checks]]\n"
        'id = "ruff-check"\n'
        'component = "python.ruff"\n'
        'tool = "ruff"\n'
        'description = "Lint Python sources with ruff"\n'
        'command = "ruff check ."\n'
        'tiers = ["fast", "pre-push", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "ruff-format"\n'
        'component = "python.ruff"\n'
        'tool = "ruff"\n'
        'description = "Check Python formatting with ruff"\n'
        'command = "ruff format --check ."\n'
        'tiers = ["fast", "pre-push", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "ty"\n'
        'component = "python.ty"\n'
        'tool = "ty"\n'
        'description = "Type-check Python sources with ty"\n'
        'command = "ty check ."\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "uv-lock"\n'
        'component = "python.uv"\n'
        'tool = "uv"\n'
        'description = "Check Python dependency lockfile with uv"\n'
        'command = "uv lock --check"\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "pytest"\n'
        'component = "python.pytest"\n'
        'tool = "pytest"\n'
        'description = "Run Python tests with pytest"\n'
        'command = "uv run pytest"\n'
        'tiers = ["pre-push", "full"]\n'
    ),
    "rust": (
        "[[checks]]\n"
        'id = "rustfmt"\n'
        'component = "rust.rustfmt"\n'
        'tool = "rustfmt"\n'
        'description = "Check Rust formatting"\n'
        'command = "cargo fmt --all -- --check"\n'
        'tiers = ["fast", "pre-push", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "clippy"\n'
        'component = "rust.clippy"\n'
        'tool = "clippy"\n'
        'description = "Lint Rust sources with clippy"\n'
        'command = "cargo clippy --all-targets --all-features -- -D warnings"\n'
        'tiers = ["pre-push", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "nextest"\n'
        'component = "rust.nextest"\n'
        'tool = "cargo-nextest"\n'
        'description = "Run Rust tests with cargo nextest"\n'
        'command = "cargo nextest run"\n'
        'tiers = ["pre-push", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "deny"\n'
        'component = "rust.deny"\n'
        'tool = "cargo-deny"\n'
        'description = "Check Rust bans and sources with cargo-deny"\n'
        'command = "cargo deny --offline check bans sources"\n'
        'tiers = ["pre-push", "full"]\n'
    ),
    "node": (
        "[[checks]]\n"
        'id = "oxlint"\n'
        'component = "node.oxlint"\n'
        'tool = "oxlint"\n'
        'description = "Lint JavaScript and TypeScript sources"\n'
        'command = "oxlint ."\n'
        'tiers = ["fast", "pre-push", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "oxfmt"\n'
        'component = "node.oxfmt"\n'
        'tool = "oxfmt"\n'
        'description = "Check JavaScript and TypeScript formatting"\n'
        'command = "oxfmt --check ."\n'
        'tiers = ["fast", "pre-push", "full"]\n'
        "\n"
    ),
    "ci": (
        "[[checks]]\n"
        'id = "actionlint"\n'
        'component = "ci.actionlint"\n'
        'tool = "actionlint"\n'
        'description = "Lint GitHub Actions workflow YAML with actionlint"\n'
        'command = "actionlint -no-color -shellcheck= -pyflakes="\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "zizmor"\n'
        'component = "ci.zizmor"\n'
        'tool = "zizmor"\n'
        'description = "Audit GitHub Actions workflow YAML offline with zizmor"\n'
        'command = "zizmor --offline --format plain --no-progress --color never .github/workflows"\n'
        'tiers = ["fast", "full"]\n'
    ),
    "security": (
        "[[checks]]\n"
        'id = "secrets"\n'
        'component = "security.secrets"\n'
        'tool = "gitleaks"\n'
        'description = "Scan repository files for secrets with gitleaks"\n'
        'command = "gitleaks dir . --redact --no-banner --exit-code 1"\n'
        'tiers = ["full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "vulnerabilities"\n'
        'component = "security.vulnerabilities"\n'
        'tool = "trivy"\n'
        'description = "Scan filesystem dependencies for vulnerabilities with Trivy offline"\n'
        'command = "trivy fs --scanners vuln --offline-scan --skip-db-update '
        '--skip-check-update --skip-version-check --exit-code 1 ."\n'
        'tiers = ["full"]\n'
    ),
    "typescript": (
        "[[checks]]\n"
        'id = "oxlint"\n'
        'component = "typescript.oxlint"\n'
        'tool = "oxlint"\n'
        'description = "Lint TypeScript sources with oxlint"\n'
        'command = "oxlint ."\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "oxfmt-format"\n'
        'component = "typescript.oxfmt"\n'
        'tool = "oxfmt"\n'
        'description = "Check TypeScript formatting with oxfmt"\n'
        'command = "oxfmt --check ."\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "tsc"\n'
        'component = "typescript.tsc"\n'
        'tool = "tsc"\n'
        'description = "Type-check TypeScript sources"\n'
        'command = "tsc --noEmit"\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "vitest"\n'
        'component = "typescript.vitest"\n'
        'tool = "vitest"\n'
        'description = "Run TypeScript tests with Vitest"\n'
        'command = "vitest run"\n'
        'tiers = ["pre-push", "full"]\n'
    ),
    "go": (
        "[[checks]]\n"
        'id = "gofmt"\n'
        'component = "go.fmt"\n'
        'tool = "go"\n'
        'description = "Check Go formatting"\n'
        'command = "files=$(gofmt -l .) && test -z \\"$files\\""\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "vet"\n'
        'component = "go.vet"\n'
        'tool = "go"\n'
        'description = "Vet Go sources"\n'
        'command = "go vet ./..."\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "staticcheck"\n'
        'component = "go.staticcheck"\n'
        'tool = "staticcheck"\n'
        'description = "Run staticcheck on Go sources"\n'
        'command = "staticcheck ./..."\n'
        'tiers = ["fast", "full"]\n'
        "\n"
        "[[checks]]\n"
        'id = "govulncheck"\n'
        'component = "go.govulncheck"\n'
        'tool = "govulncheck"\n'
        'description = "Check Go vulnerabilities with govulncheck"\n'
        'command = "govulncheck ./..."\n'
        'tiers = ["full"]\n'
    ),
}


class DevbaseCoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-core-test-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    # -- fixture helpers -------------------------------------------------

    def make_source(self, git: bool = False) -> Path:
        del git
        source = Path(tempfile.mkdtemp(prefix="source-", dir=self.base))
        (source / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SCRIPT, source / "scripts" / "devbase.py")
        shutil.copyfile(REPO_ROOT / "scripts/devbase_hooks.py", source / "scripts/devbase_hooks.py")
        shutil.copytree(REPO_ROOT / "remote", source / "remote")
        for relative, content in TEMPLATES.items():
            path = source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        for profile, content in CHECK_FIXTURES.items():
            path = source / "stacks" / profile / "checks.toml"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        self._git(source, "init")
        self._git(source, "add", "-A")
        self._git(source, "commit", "-m", "initial fixture")
        return source

    def tasks(self, project: Path) -> str:
        config = DEVBASE.load_config(project / ".devbase/config.toml")
        source = DEVBASE.resolve_source(project, config, None)
        checks = DEVBASE.load_profile_checks(source, None, config)
        return "tasks:\n" + DEVBASE.render_profile_check_tasks(checks, "")

    def hooks(self, project: Path) -> str:
        config = DEVBASE.load_config(project / ".devbase/config.toml")
        source = DEVBASE.resolve_source(project, config, None)
        return DEVBASE.render_hooks(source, DEVBASE.effective_components(config))

    def _git(self, repo: Path, *args: str) -> str:
        proc = subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=DevBase Test",
                "-c",
                "user.email=devbase-test@example.invalid",
                *args,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout.strip()

    def make_config(
        self,
        source: Path,
        profiles: list[str] | None = None,
        extensions: list[str] | None = None,
        excluded_tools: list[str] | None = None,
        exclude: list[str] | None = None,
        paths: dict[str, list[str]] | None = None,
        components: list[str] | None = None,
        exclude_components: list[str] | None = None,
        copyright_holder: str = "DevBase Test",
        copyright_year: str = "2026",
        policy_allow: list[str] | None = None,
        policy_deny: list[str] | None = None,
        policy_exceptions: list[dict[str, str]] | None = None,
    ) -> dict:
        return {
            "devbase": {
                "profiles": list(profiles if profiles is not None else ["core"]),
                "components": list(components or []),
                "exclude_components": list(exclude_components or []),
                "source": str(source),
                "extensions": list(extensions or []),
            },
            "license": {
                "copyright_holder": copyright_holder,
                "copyright_year": copyright_year,
                "policy": {
                    "allow": list(policy_allow or []),
                    "deny": list(policy_deny or []),
                    "exceptions": [dict(entry) for entry in (policy_exceptions or [])],
                },
            },
            "overrides": {
                "exclude": list(exclude or []),
                "excluded_tools": list(excluded_tools or []),
                "paths": {key: list(value) for key, value in (paths or {}).items()},
            },
        }

    def make_project(self, config: dict, name: str = "project") -> Path:
        project = self.base / name
        project.mkdir(parents=True, exist_ok=True)
        DEVBASE.dump_config(config, project / ".devbase" / "config.toml")
        return project

    def write_config(self, project: Path, config: dict) -> None:
        DEVBASE.dump_config(config, project / ".devbase" / "config.toml")

    def check_mapping(
        self,
        source: Path,
        profiles: list[str],
        excluded_tools: list[str] | None = None,
        components: list[str] | None = None,
        exclude_components: list[str] | None = None,
    ) -> dict[str, str]:
        config = self.make_config(
            source,
            profiles=profiles,
            excluded_tools=excluded_tools or [],
            components=components or [],
            exclude_components=exclude_components or [],
        )
        canonical = DEVBASE.canonical_profiles(config)
        checks = DEVBASE.load_profile_checks(source, canonical, config)
        return {check.key: check.task_name for check in checks}

    def run_cli(
        self,
        command: str,
        *extra: str,
        project: Path,
        source: Path | None = None,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        del source
        cmd = [sys.executable, str(SCRIPT), command, "--project", str(project)]
        cmd += list(extra)
        run_env = os.environ.copy()
        run_env["PYTHONDONTWRITEBYTECODE"] = "1"
        for key in ("CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
            run_env.pop(key, None)
        if env:
            run_env.update(env)
        return subprocess.run(
            cmd,
            cwd=str(project),
            capture_output=True,
            text=True,
            env=run_env,
            check=False,
        )

    def combined(self, proc: subprocess.CompletedProcess[str]) -> str:
        return (proc.stdout or "") + (proc.stderr or "")

    def snapshot(self, root: Path) -> dict[str, tuple[int, bytes]]:
        result: dict[str, tuple[int, bytes]] = {}
        for path in sorted(root.rglob("*")):
            if path.is_file():
                rel = path.relative_to(root).as_posix()
                result[rel] = (path.stat().st_mtime_ns, path.read_bytes())
        return result

    # -- profile tests ---------------------------------------------------

    def test_profiles_are_additive_core_always_applies_and_unselected_are_absent(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["docs", "python"]))

        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))

        for expected in (
            ".editorconfig",
            ".ryl.toml",
            "tombi.toml",
            ".markdownlint-cli2.jsonc",
            ".mdformat.toml",
            "ruff.toml",
            "ty.toml",
        ):
            self.assertTrue((project / expected).is_file(), expected)
        for absent in (
            ".shellcheckrc",
            "rustfmt.toml",
            "clippy.toml",
            ".oxlintrc.json",
            ".oxfmtrc.json",
            "mypy.ini",
        ):
            self.assertFalse((project / absent).exists(), absent)

        ty_config = tomllib.loads((project / "ty.toml").read_text(encoding="utf-8"))
        self.assertEqual(ty_config["python-version"], "3.12")
        self.assertEqual(ty_config["exclude"], [".devbase"])
        taskfile = self.tasks(project)
        self.assertIn("\n  dev:check-python-ty:\n", taskfile)
        self.assertNotIn("dev:check-python-mypy:", taskfile)

        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["profiles"], ["core", "docs", "python"])
        self.assertIn("python.ty", manifest["components"])
        self.assertNotIn("python.mypy", manifest["components"])
        self.assertNotIn(".shellcheckrc", manifest["files"])
        self.assertNotIn("rustfmt.toml", manifest["files"])
        self.assertNotIn(".oxlintrc.json", manifest["files"])
        self.assertFalse((project / ".devbase/devbase.py").exists())
        hook_text = self.hooks(project)
        self.assertIn("    - name: ryl-check", hook_text)
        self.assertIn("    - name: ruff", hook_text)
        self.assertNotIn("shellcheck", hook_text)
        self.assertIn("--exclude 'skills/**'", taskfile)
        self.assertIn("mdformat --check --exclude 'skills/**' {staged_files}", hook_text)

    def test_security_profile_is_opt_in_and_core_only_is_free_of_security(self) -> None:
        source = self.make_source()
        core_project = self.make_project(
            self.make_config(source, profiles=["core"]), name="core-only"
        )
        proc = self.run_cli("sync", project=core_project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        manifest = json.loads((core_project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["profiles"], ["core"])
        for component in ("security.secrets", "security.vulnerabilities"):
            self.assertNotIn(component, manifest["components"])
        taskfile = self.tasks(core_project)
        self.assertNotIn("dev:check-security-", taskfile)
        mapping = self.check_mapping(source, ["core"])
        for key in ("security.secrets", "security.vulnerabilities"):
            self.assertNotIn(key, mapping)

        security_project = self.make_project(
            self.make_config(source, profiles=["core", "security"]), name="security-preset"
        )
        proc = self.run_cli("sync", project=security_project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        manifest = json.loads(
            (security_project / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["profiles"], ["core", "security"])
        self.assertIn("security.secrets", manifest["components"])
        self.assertIn("security.vulnerabilities", manifest["components"])
        taskfile = self.tasks(security_project)
        self.assertIn("\n  dev:check-security-secrets:\n", taskfile)
        self.assertIn("\n  dev:check-security-vulnerabilities:\n", taskfile)
        mapping = self.check_mapping(source, ["core", "security"])
        self.assertEqual(mapping["security.secrets"], "dev:check-security-secrets")
        self.assertEqual(mapping["security.vulnerabilities"], "dev:check-security-vulnerabilities")
        self.assertEqual(mapping["core.license-policy"], "dev:check-core-license-policy")

    def test_centralized_catalog_and_pack_artifacts(self) -> None:
        expected_profiles = FIXTURE_PROFILES
        expected_components = tuple(
            component
            for profile in expected_profiles
            for component in FIXTURE_PROFILE_COMPONENTS[profile]
        )
        self.assertEqual(DEVBASE.PROFILES, expected_profiles)
        self.assertEqual(DEVBASE.OPTIONAL_PROFILES, expected_profiles[1:])
        self.assertEqual(DEVBASE.COMPONENTS, expected_components)
        for component in expected_components:
            self.assertEqual(DEVBASE.COMPONENT_PROFILE[component], component.split(".", 1)[0])
            self.assertIn(component, DEVBASE.COMPONENT_TOOLS)
        expected_component_tools = {
            "python.uv": ("uv",),
            "python.pytest": ("pytest",),
            "typescript.oxlint": ("oxlint",),
            "typescript.oxfmt": ("oxfmt",),
            "typescript.tsc": ("tsc",),
            "typescript.vitest": ("vitest",),
            "rust.nextest": ("cargo-nextest",),
            "rust.deny": ("cargo-deny",),
            "go.fmt": ("go",),
            "go.vet": ("go",),
            "go.staticcheck": ("staticcheck",),
            "go.govulncheck": ("govulncheck",),
            "ci.actionlint": ("actionlint",),
            "ci.zizmor": ("zizmor",),
            "ci.github": ("github-actions",),
            "security.secrets": ("gitleaks",),
            "security.vulnerabilities": ("trivy",),
        }
        for component, tools in expected_component_tools.items():
            with self.subTest(component=component):
                self.assertEqual(DEVBASE.COMPONENT_TOOLS[component], tools)
        self.assertFalse(hasattr(DEVBASE, "load_catalog"))
        self.assertNotIn("core.secrets", DEVBASE.COMPONENTS)
        self.assertNotIn("core.vulnerabilities", DEVBASE.COMPONENTS)
        self.assertIn("security.secrets", DEVBASE.COMPONENTS)
        self.assertIn("security.vulnerabilities", DEVBASE.COMPONENTS)
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["security.secrets"], ("gitleaks",))
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["security.vulnerabilities"], ("trivy",))
        self.assertIn("gitleaks", DEVBASE.ALL_TOOLS)
        self.assertIn("gitleaks", DEVBASE.REQUIRED_TOOLS)
        security_artifacts = [
            artifact for artifact in DEVBASE.CATALOG if artifact.component.startswith("security.")
        ]
        self.assertEqual(security_artifacts, [])
        self.assertFalse((REPO_ROOT / "templates" / "hooks" / "security.secrets.yml").exists())
        self.assertFalse(
            (REPO_ROOT / "templates" / "hooks" / "security.vulnerabilities.yml").exists()
        )
        new_artifact_components = {
            "typescript.oxlint": (
                "stacks/typescript/files/.oxlintrc.json.tmpl",
                ".oxlintrc.json",
                "oxlint",
            ),
            "typescript.oxfmt": (
                "stacks/typescript/files/.oxfmtrc.json.tmpl",
                ".oxfmtrc.json",
                "oxfmt",
            ),
            "rust.deny": (
                "stacks/rust/files/deny.toml.tmpl",
                "deny.toml",
                "cargo-deny",
            ),
        }
        for component, (source, destination, tool) in new_artifact_components.items():
            artifacts = [
                artifact for artifact in DEVBASE.CATALOG if artifact.component == component
            ]
            self.assertEqual(len(artifacts), 1, component)
            self.assertEqual(artifacts[0].profile, component.split(".", 1)[0])
            self.assertEqual(artifacts[0].source, source)
            self.assertEqual(artifacts[0].destination, destination)
            self.assertEqual(artifacts[0].tool, tool)
            self.assertFalse(artifacts[0].raw)
        artifact_components = {artifact.component for artifact in DEVBASE.CATALOG}
        for component in (
            "python.uv",
            "python.pytest",
            "typescript.tsc",
            "typescript.vitest",
            "rust.nextest",
            "go.fmt",
            "go.vet",
            "go.staticcheck",
            "go.govulncheck",
        ):
            self.assertNotIn(component, artifact_components)
        ci_github_artifacts = {
            (artifact.source, artifact.destination, artifact.tool, artifact.raw)
            for artifact in DEVBASE.CATALOG
            if artifact.component == "ci.github"
        }
        self.assertEqual(
            ci_github_artifacts,
            {
                (
                    "stacks/ci/files/.github/workflows/devbase-fast.yml.tmpl",
                    ".github/workflows/devbase-fast.yml",
                    "github-actions",
                    False,
                ),
                (
                    "stacks/ci/files/.github/workflows/devbase-pre-push.yml.tmpl",
                    ".github/workflows/devbase-pre-push.yml",
                    "github-actions",
                    False,
                ),
                (
                    "stacks/ci/files/.github/workflows/devbase-full.yml.tmpl",
                    ".github/workflows/devbase-full.yml",
                    "github-actions",
                    False,
                ),
                (
                    "stacks/ci/files/.github/workflows/devbase-security.yml.tmpl",
                    ".github/workflows/devbase-security.yml",
                    "github-actions",
                    False,
                ),
                (
                    "stacks/ci/files/.github/workflows/devbase-docs-site.yml.tmpl",
                    ".github/workflows/devbase-docs-site.yml",
                    "github-actions",
                    False,
                ),
                (
                    "stacks/ci/files/.github/actions/devbase-setup/action.yml.tmpl",
                    ".github/actions/devbase-setup/action.yml",
                    "github-actions",
                    False,
                ),
            },
        )
        license_artifacts = [
            artifact for artifact in DEVBASE.CATALOG if artifact.component == "core.license"
        ]
        self.assertEqual(len(license_artifacts), 1)
        self.assertEqual(license_artifacts[0].source, "packs/licenses/LICENSE.tmpl")
        self.assertEqual(license_artifacts[0].destination, "LICENSE")
        self.assertFalse(license_artifacts[0].raw)
        policy_artifacts = [
            artifact for artifact in DEVBASE.CATALOG if artifact.component == "core.license-policy"
        ]
        self.assertEqual(policy_artifacts, [])
        self.assertEqual(
            DEVBASE.LICENSE_INPUTS,
            ("packs/licenses/license_policy.py", "packs/licenses/matrixseqexpl.json.gz"),
        )
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["core.license-policy"], ("devbase-script",))
        self.assertIn("trivy", DEVBASE.ALL_TOOLS)
        self.assertTrue(DEVBASE.REQUIRED_TOOLS)
        self.assertEqual(DEVBASE.OPTIONAL_TOOLS, frozenset())
        self.assertFalse((REPO_ROOT / "core" / "license-policy.toml").exists())
        self.assertFalse((REPO_ROOT / "stacks" / "core" / "files" / "LICENSE.tmpl").exists())
        self.assertFalse((REPO_ROOT / "templates" / "hooks" / "core.license-policy.yml").exists())

    def test_unknown_profile_is_rejected_before_any_write(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "bogus"]))

        proc = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("bogus", self.combined(proc))
        self.assertFalse((project / ".editorconfig").exists())
        self.assertFalse((project / ".devbase/devbase.py").exists())
        self.assertFalse((project / ".devbase/manifest.json").exists())
        self.assertFalse((project / ".devbase/taskfile.yml").exists())

        check = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("bogus", self.combined(check))

    def test_config_round_trip_and_path_exclusions_rendered(self) -> None:
        source = self.make_source()
        cfg = self.make_config(
            source,
            profiles=["core", "docs", "python"],
            extensions=["extensions/**"],
            exclude=["global/"],
            paths={
                "ryl": ["vendor/"],
                "markdownlint": ["dist/"],
                "tombi": ["build/"],
                "ruff": ["vendor/"],
                "ty": ["vendor/"],
            },
            components=["node.oxfmt"],
            exclude_components=["shell.shfmt"],
        )
        text = DEVBASE.dump_config(cfg)
        self.assertEqual(text, DEVBASE.dump_config(cfg))
        self.assertIn('components = ["node.oxfmt"]', text)
        self.assertIn('exclude_components = ["shell.shfmt"]', text)
        config_path = self.base / "roundtrip-config.toml"
        config_path.write_text(text, encoding="utf-8")
        loaded = DEVBASE.load_config(config_path)
        self.assertEqual(loaded, cfg)
        self.assertEqual(DEVBASE.dump_config(loaded), text)
        DEVBASE.validate_config(loaded)

        project = self.make_project(cfg)
        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))

        ryl = tomllib.loads((project / ".ryl.toml").read_text(encoding="utf-8"))
        self.assertEqual(ryl["exclude"], ["global/", "vendor/"])
        markdownlint = json.loads(
            (project / ".markdownlint-cli2.jsonc").read_text(encoding="utf-8")
        )
        self.assertEqual(markdownlint["ignore"], ["global/", "dist/"])
        tombi = tomllib.loads((project / "tombi.toml").read_text(encoding="utf-8"))
        self.assertEqual(tombi["exclude"], ["global/", "build/"])
        ruff = tomllib.loads((project / "ruff.toml").read_text(encoding="utf-8"))
        self.assertEqual(ruff["exclude"], ["global/", "vendor/"])
        ty = tomllib.loads((project / "ty.toml").read_text(encoding="utf-8"))
        self.assertEqual(ty["exclude"], [".devbase", "global/", "vendor/"])
        self.assertTrue((project / ".oxfmtrc.json").is_file())

    def test_required_tool_exclusion_is_rejected(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(source, profiles=["core", "python"], excluded_tools=["ruff"])
        )
        proc = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("ruff", self.combined(proc))
        self.assertFalse((project / ".editorconfig").exists())
        self.assertFalse((project / ".devbase/manifest.json").exists())
        self.assertFalse((project / "ty.toml").exists())

        check = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("ruff", self.combined(check))

    def test_required_oxfmt_exclusion_is_rejected(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(source, profiles=["core", "node"], excluded_tools=["oxfmt"])
        )
        proc = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("oxfmt", self.combined(proc))
        self.assertFalse((project / ".editorconfig").exists())
        self.assertFalse((project / ".oxlintrc.json").exists())
        self.assertFalse((project / ".oxfmtrc.json").exists())
        self.assertFalse((project / ".devbase/manifest.json").exists())
        check = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("oxfmt", self.combined(check))

    # -- license component tests ----------------------------------------

    def test_new_config_omits_retired_license_settings(self) -> None:
        self.assertNotIn("[license.policy]", DEVBASE._default_config_text(self.base))

    def test_generic_config_round_trip_and_config_placeholders(self) -> None:
        source = self.make_source()
        cfg = self.make_config(
            source,
            profiles=["core"],
            copyright_holder="Example Corp",
            copyright_year="2026",
            policy_allow=["Unicode-3.0"],
            policy_deny=["CC0-1.0"],
            policy_exceptions=[
                {
                    "package": "npm:example@1.2.3",
                    "license": "GPL-3.0-only",
                    "reason": "Reviewed exception",
                }
            ],
        )
        cfg["license"]["spdx"] = "Apache-2.0"
        cfg["custom"] = {
            "enabled": True,
            "nested": {"value": "kept"},
            "items": [{"name": "one", "count": 1}, {"name": "two", "count": 2}],
        }
        text = DEVBASE.dump_config(cfg)
        self.assertIn('copyright_holder = "Example Corp"', text)
        self.assertIn("[[license.policy.exceptions]]", text)
        self.assertIn("[[custom.items]]", text)
        config_path = self.base / "generic-roundtrip.toml"
        config_path.write_text(text, encoding="utf-8")
        loaded = DEVBASE.load_config(config_path)
        self.assertEqual(loaded, cfg)
        self.assertEqual(DEVBASE.dump_config(loaded), text)
        DEVBASE.validate_config(loaded)

        project = self.make_project(cfg, name="generic-config")
        sync = self.run_cli("sync", project=project, source=source)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        license_text = (project / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 Example Corp", license_text)

        missing_holder = self.make_config(source, profiles=["core"])
        del missing_holder["license"]["copyright_holder"]
        buggy_project = self.make_project(missing_holder, name="missing-holder")
        missing = self.run_cli("sync", project=buggy_project, source=source)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("license.copyright_holder", self.combined(missing))
        self.assertFalse((buggy_project / "LICENSE").exists())
        self.assertFalse((buggy_project / ".editorconfig").exists())
        self.assertFalse((buggy_project / ".devbase/manifest.json").exists())

        excluded_cfg = self.make_config(source, profiles=["core"])
        del excluded_cfg["license"]
        excluded_cfg["devbase"]["exclude_components"] = ["core.license"]
        excluded = self.make_project(excluded_cfg, name="license-excluded-config")
        excluded_sync = self.run_cli("sync", project=excluded, source=source)
        self.assertEqual(excluded_sync.returncode, 0, self.combined(excluded_sync))
        self.assertFalse((excluded / "LICENSE").exists())
        manifest = json.loads((excluded / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertNotIn("core.license", manifest["components"])
        self.assertIn("core.license-policy", manifest["components"])

        bad_year = self.make_config(source, profiles=["core"], copyright_year="26")
        bad_year_project = self.make_project(bad_year, name="generic-year")
        year_sync = self.run_cli("sync", project=bad_year_project, source=source)
        self.assertEqual(year_sync.returncode, 0, self.combined(year_sync))
        self.assertIn(
            "Copyright (c) 26 DevBase Test",
            (bad_year_project / "LICENSE").read_text(encoding="utf-8"),
        )

    def test_core_license_renders_updates_conflicts_and_can_be_excluded(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(
                source,
                profiles=["core"],
                copyright_holder="Acme Inc",
                copyright_year="2025",
            )
        )
        sync = self.run_cli("sync", project=project, source=source)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        license_text = (project / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2025 Acme Inc", license_text)
        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertIn("LICENSE", manifest["files"])
        self.assertEqual(manifest["files"]["LICENSE"]["tool"], "devbase-script")

        self.write_config(
            project,
            self.make_config(
                source,
                profiles=["core"],
                copyright_holder="Acme Two",
                copyright_year="2026",
            ),
        )
        updated = self.run_cli("sync", project=project, source=source)
        self.assertEqual(updated.returncode, 0, self.combined(updated))
        self.assertIn("UPDATE LICENSE", updated.stdout)
        self.assertIn(
            "Copyright (c) 2026 Acme Two",
            (project / "LICENSE").read_text(encoding="utf-8"),
        )

        (project / "LICENSE").write_text("LOCAL LICENSE EDIT\n", encoding="utf-8")
        self.write_config(
            project,
            self.make_config(
                source,
                profiles=["core"],
                copyright_holder="Acme Three",
                copyright_year="2026",
            ),
        )
        refused = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("CONFLICT LICENSE", self.combined(refused))
        self.assertEqual((project / "LICENSE").read_text(encoding="utf-8"), "LOCAL LICENSE EDIT\n")
        resolved = self.run_cli("sync", "--resolve", "overwrite", project=project, source=source)
        self.assertEqual(resolved.returncode, 0, self.combined(resolved))
        self.assertIn(
            "Copyright (c) 2026 Acme Three",
            (project / "LICENSE").read_text(encoding="utf-8"),
        )

        existing = self.make_project(self.make_config(source), name="existing-license")
        (existing / "LICENSE").write_text("CUSTOM PROJECT LICENSE\n", encoding="utf-8")
        conflict = self.run_cli("sync", project=existing, source=source)
        self.assertNotEqual(conflict.returncode, 0)
        self.assertIn("CONFLICT LICENSE", self.combined(conflict))
        self.assertEqual(
            (existing / "LICENSE").read_text(encoding="utf-8"),
            "CUSTOM PROJECT LICENSE\n",
        )
        self.write_config(
            existing,
            self.make_config(source, profiles=["core"], exclude_components=["core.license"]),
        )
        kept = self.run_cli("sync", project=existing, source=source)
        self.assertEqual(kept.returncode, 0, self.combined(kept))
        self.assertEqual(
            (existing / "LICENSE").read_text(encoding="utf-8"),
            "CUSTOM PROJECT LICENSE\n",
        )

    def test_core_license_policy_task_gates_fingerprint_and_exclusion(self) -> None:
        source = self.make_source()
        config = self.make_config(source, profiles=["core"])
        project = self.make_project(config)
        sync = self.run_cli("sync", project=project, source=source)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        taskfile = self.tasks(project)
        self.assertIn("\n  dev:check-core-license-policy:\n", taskfile)
        self.assertIn(
            json.dumps(
                'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .'
            ),
            taskfile,
        )
        self.assertNotIn("python3 .devbase/devbase.py licenses --project .", taskfile)
        hook_text = self.hooks(project)
        self.assertNotIn("license-policy", hook_text)
        checks = {
            check.check_id: check for check in DEVBASE.load_profile_checks(source, ["core"], config)
        }
        self.assertEqual(checks["license-policy"].tiers, ("pre-push", "full"))
        self.assertEqual(checks["license-policy"].tool, "devbase-script")
        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertRegex(manifest["runtime_sha256"], r"^[a-f0-9]{64}$")
        self.assertFalse((project / ".devbase/packs").exists())
        inputs = DEVBASE.runtime_inputs(source, {}, manifest["components"])
        self.assertTrue(set(DEVBASE.LICENSE_INPUTS).issubset(inputs))
        mapping = self.check_mapping(source, ["core"])
        self.assertIn("core.license-policy", mapping)
        self.assertEqual(mapping["core.license-policy"], "dev:check-core-license-policy")

        full = ["unit-test", *mapping.values()]
        prepush = ["unit-test", mapping["core.license-policy"]]
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=full,
            profile_checks=mapping,
        )
        gates = self.run_cli("gates", project=project, source=source)
        self.assertEqual(gates.returncode, 0, self.combined(gates))
        missing_mapping = {
            key: value for key, value in mapping.items() if key != "core.license-policy"
        }
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=full,
            profile_checks=missing_mapping,
        )
        missing = self.run_cli("gates", project=project, source=source)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("core.license-policy", self.combined(missing))
        self.assertIn("not mapped", self.combined(missing))

        bad_full = [task for task in full if task != mapping["core.license-policy"]]
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=bad_full,
            profile_checks=mapping,
        )
        not_full = self.run_cli("gates", project=project, source=source)
        self.assertNotEqual(not_full.returncode, 0)
        self.assertIn("core.license-policy", self.combined(not_full))
        self.assertIn("missing from full tier", self.combined(not_full))

        manifest_path = project / ".devbase/manifest.json"
        old_fingerprint = json.loads(manifest_path.read_text(encoding="utf-8"))["base_fingerprint"]
        # A stale checkout may still contain the retired table. It is never executed or hashed.
        self.assertNotIn("packs/licenses/license-policy.toml", inputs)
        (source / "packs/licenses/license-policy.toml").write_text("retired = true\n")
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        self.assertEqual(
            json.loads(manifest_path.read_bytes())["base_fingerprint"], old_fingerprint
        )

        snapshot = source / "packs/licenses/matrixseqexpl.json.gz"
        saved = snapshot.read_bytes()
        snapshot.write_bytes(saved + b"changed")
        stale = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(stale.returncode, 0)
        self.assertIn("STALE_BASE", stale.stdout)
        snapshot.write_bytes(saved)

        script_path = source / "packs/licenses/license_policy.py"
        script_path.write_text(
            script_path.read_text(encoding="utf-8") + "# script change\n",
            encoding="utf-8",
        )
        stale_script = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(stale_script.returncode, 0)
        self.assertIn("STALE_BASE", stale_script.stdout)
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        newer_fingerprint = json.loads(manifest_path.read_text(encoding="utf-8"))[
            "base_fingerprint"
        ]
        self.assertNotEqual(newer_fingerprint, old_fingerprint)

        self.write_config(
            project,
            self.make_config(
                source,
                profiles=["core"],
                exclude_components=["core.license-policy"],
            ),
        )
        excluded = self.run_cli("sync", project=project, source=source)
        self.assertEqual(excluded.returncode, 0, self.combined(excluded))
        taskfile = self.tasks(project)
        hook_text = self.hooks(project)
        self.assertNotIn("dev:check-core-license-policy:", taskfile)
        self.assertNotIn("license-policy", hook_text)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertNotIn("core.license-policy", manifest["components"])
        self.assertNotIn(".devbase/packs/licenses/license_policy.py", manifest["files"])
        self.assertNotIn(".devbase/packs/licenses/license-policy.toml", manifest["files"])
        self.assertFalse((project / ".devbase/packs/licenses/license_policy.py").exists())
        self.assertFalse((project / ".devbase/packs/licenses/license-policy.toml").exists())
        self.assertNotIn(
            "core.license-policy",
            self.check_mapping(source, ["core"], exclude_components=["core.license-policy"]),
        )
        ok = self.run_cli("check", project=project, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

        required_tool = self.make_project(
            self.make_config(
                source,
                profiles=["core", "security"],
                excluded_tools=["trivy"],
            ),
            name="required-trivy",
        )
        rejected = self.run_cli("sync", project=required_tool, source=source)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("trivy", self.combined(rejected))
        self.assertFalse((required_tool / "LICENSE").exists())

    # -- component model tests ------------------------------------------

    def test_single_component_attach_materializes_only_selected_component(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(source, profiles=["core"], components=["docs.ryl"])
        )
        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))

        for expected in (
            ".editorconfig",
            "LICENSE",
            ".ryl.toml",
        ):
            self.assertTrue((project / expected).is_file(), expected)
        for absent in (
            "tombi.toml",
            ".markdownlint-cli2.jsonc",
            ".mdformat.toml",
            ".shellcheckrc",
            "ruff.toml",
            "ty.toml",
            "rustfmt.toml",
            "clippy.toml",
            ".oxlintrc.json",
            ".oxfmtrc.json",
        ):
            self.assertFalse((project / absent).exists(), absent)

        taskfile = self.tasks(project)
        self.assertIn("\n  dev:check-core-core-sanity:\n", taskfile)
        self.assertIn("\n  dev:check-docs-ryl-check:\n", taskfile)
        self.assertIn("\n  dev:check-docs-ryl-format:\n", taskfile)
        for unselected in (
            "dev:check-docs-tombi:",
            "dev:check-docs-markdownlint:",
            "dev:check-docs-mdformat:",
            "dev:check-python-",
            "dev:check-node-",
        ):
            self.assertNotIn(unselected, taskfile)

        hook_text = self.hooks(project)
        self.assertNotIn("license-policy", hook_text)
        self.assertIn("    - name: ryl-check", hook_text)
        self.assertIn("    - name: ryl-format", hook_text)
        for unselected_hook in ("tombi", "markdownlint", "mdformat", "ruff", "oxlint"):
            self.assertNotIn(unselected_hook, hook_text)

        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(
            manifest["components"],
            [
                "core.sync",
                "core.taskfile",
                "core.lefthook",
                "core.editorconfig",
                "core.license",
                "core.license-policy",
                "docs.ryl",
            ],
        )
        self.assertEqual(manifest["profiles"], ["core"])
        self.assertEqual(
            set(manifest["files"]),
            {
                ".editorconfig",
                "LICENSE",
                ".ryl.toml",
            },
        )
        check = self.run_cli("check", project=project, source=source)
        self.assertEqual(check.returncode, 0, self.combined(check))

    def test_profile_preset_is_equivalent_to_its_components(self) -> None:
        source = self.make_source()
        preset_components = {
            "python": ("python.ruff", "python.ty", "python.uv", "python.pytest"),
            "rust": ("rust.rustfmt", "rust.clippy", "rust.nextest", "rust.deny"),
            "security": ("security.secrets", "security.vulnerabilities"),
            "typescript": (
                "typescript.oxlint",
                "typescript.oxfmt",
                "typescript.tsc",
                "typescript.vitest",
            ),
            "go": ("go.fmt", "go.vet", "go.staticcheck", "go.govulncheck"),
            "node": ("node.oxlint", "node.oxfmt"),
            "ci": ("ci.actionlint", "ci.zizmor", "ci.github"),
        }
        excluded_paths = {".devbase/manifest.json", ".devbase/config.toml"}
        for profile, components in preset_components.items():
            with self.subTest(profile=profile):
                preset = self.make_project(
                    self.make_config(source, profiles=["core", profile]),
                    name=f"preset-{profile}",
                )
                explicit = self.make_project(
                    self.make_config(
                        source,
                        profiles=["core"],
                        components=list(reversed(components)),
                    ),
                    name=f"explicit-{profile}",
                )
                for project in (preset, explicit):
                    proc = self.run_cli("sync", project=project, source=source)
                    self.assertEqual(proc.returncode, 0, self.combined(proc))

                preset_snapshot = {
                    key: value[1]
                    for key, value in self.snapshot(preset).items()
                    if key not in excluded_paths
                }
                explicit_snapshot = {
                    key: value[1]
                    for key, value in self.snapshot(explicit).items()
                    if key not in excluded_paths
                }
                self.assertEqual(preset_snapshot, explicit_snapshot)

                preset_manifest = json.loads(
                    (preset / ".devbase/manifest.json").read_text(encoding="utf-8")
                )
                explicit_manifest = json.loads(
                    (explicit / ".devbase/manifest.json").read_text(encoding="utf-8")
                )
                self.assertEqual(preset_manifest["components"], explicit_manifest["components"])
                self.assertEqual(preset_manifest["files"], explicit_manifest["files"])
                self.assertEqual(
                    preset_manifest["base_fingerprint"],
                    explicit_manifest["base_fingerprint"],
                )
                self.assertEqual(
                    self.check_mapping(source, ["core", profile]),
                    self.check_mapping(source, ["core"], components=list(components)),
                )

    def test_exclude_components_omits_tombi_and_keeps_other_docs(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(
                source,
                profiles=["core", "docs"],
                exclude_components=["docs.tombi"],
            )
        )
        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))

        for present in (
            ".ryl.toml",
            ".markdownlint-cli2.jsonc",
            ".mdformat.toml",
        ):
            self.assertTrue((project / present).is_file(), present)
        self.assertFalse((project / "tombi.toml").exists())

        taskfile = self.tasks(project)
        self.assertNotIn("dev:check-docs-tombi:", taskfile)
        for selected_task in (
            "dev:check-docs-ryl-check:",
            "dev:check-docs-ryl-format:",
            "dev:check-docs-markdownlint:",
            "dev:check-docs-mdformat:",
        ):
            self.assertIn(selected_task, taskfile)

        hook_text = self.hooks(project)
        self.assertNotIn("tombi-lint", hook_text)
        for selected_hook in ("ryl-check", "ryl-format", "markdownlint", "mdformat"):
            self.assertIn(f"name: {selected_hook}", hook_text)

        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertNotIn("docs.tombi", manifest["components"])
        for component in ("docs.ryl", "docs.markdownlint", "docs.mdformat"):
            self.assertIn(component, manifest["components"])
        self.assertNotIn("tombi.toml", manifest["files"])

    def test_unknown_component_is_rejected_before_any_write(self) -> None:
        source = self.make_source()
        for field in ("components", "exclude_components"):
            with self.subTest(field=field):
                if field == "components":
                    config = self.make_config(source, profiles=["core"], components=["docs.bogus"])
                else:
                    config = self.make_config(
                        source, profiles=["core"], exclude_components=["docs.bogus"]
                    )
                project = self.make_project(config, name=f"unknown-{field}")
                proc = self.run_cli("sync", project=project, source=source)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn("docs.bogus", self.combined(proc))
                self.assertFalse((project / ".editorconfig").exists())
                self.assertFalse((project / ".devbase/devbase.py").exists())
                self.assertFalse((project / ".devbase/manifest.json").exists())
                check = self.run_cli("check", project=project, source=source)
                self.assertNotEqual(check.returncode, 0)
                self.assertIn("docs.bogus", self.combined(check))

    def test_excluding_mandatory_components_is_rejected_before_any_write(self) -> None:
        source = self.make_source()
        for component in ("core.sync", "core.taskfile"):
            with self.subTest(component=component):
                project = self.make_project(
                    self.make_config(
                        source,
                        profiles=["core"],
                        exclude_components=[component],
                    ),
                    name=f"mandatory-{component.replace('.', '-')}",
                )
                proc = self.run_cli("sync", project=project, source=source)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(component, self.combined(proc))
                self.assertFalse((project / ".editorconfig").exists())
                self.assertFalse((project / ".devbase/devbase.py").exists())
                self.assertFalse((project / ".devbase/manifest.json").exists())
                check = self.run_cli("check", project=project, source=source)
                self.assertNotEqual(check.returncode, 0)
                self.assertIn(component, self.combined(check))

    def test_component_from_unselected_profile_can_be_added(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(source, profiles=["core"], components=["python.ruff"])
        )
        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertTrue((project / "ruff.toml").is_file())
        self.assertFalse((project / "ty.toml").exists())

        taskfile = self.tasks(project)
        self.assertIn("dev:check-python-ruff-check:", taskfile)
        self.assertIn("dev:check-python-ruff-format:", taskfile)
        self.assertNotIn("dev:check-python-ty:", taskfile)

        hook_text = self.hooks(project)
        self.assertIn("    - name: ruff", hook_text)
        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(
            manifest["components"],
            [
                "core.sync",
                "core.taskfile",
                "core.lefthook",
                "core.editorconfig",
                "core.license",
                "core.license-policy",
                "python.ruff",
            ],
        )
        self.assertEqual(manifest["profiles"], ["core"])
        self.assertIn("ruff.toml", manifest["files"])
        self.assertNotIn("ty.toml", manifest["files"])

    def test_hook_snippets_render_in_canonical_component_order(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))

        lines: list[str] = []
        for component in (
            "docs.ryl",
            "docs.tombi",
            "docs.markdownlint",
            "docs.mdformat",
        ):
            hook_text = TEMPLATES[f"templates/hooks/{component}.yml"]
            for line in hook_text.splitlines():
                lines.append("    " + line)
        expected = "pre-commit:\n  jobs:\n" + "\n".join(lines) + "\n"
        actual = self.hooks(project)
        self.assertEqual(actual, expected)
        self.assertNotIn("\n\n", actual)

    def test_checks_component_field_is_validated(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        checks_path = source / "stacks/docs/checks.toml"
        base_entry = (
            "[[checks]]\n"
            'id = "ryl-check"\n'
            "{component}"
            'tool = "ryl"\n'
            'description = "Lint TOML documents with ryl"\n'
            'command = "ryl check ."\n'
            'tiers = ["fast", "full"]\n'
        )
        cases = (
            ("missing", "", "component"),
            ("empty", 'component = ""\n', "component"),
            ("unknown", 'component = "docs.nope"\n', "docs.nope"),
            ("wrong-profile", 'component = "python.ruff"\n', "python.ruff"),
        )
        for name, component, expected_error in cases:
            with self.subTest(case=name):
                checks_path.write_text(base_entry.format(component=component), encoding="utf-8")
                proc = self.run_cli("sync", project=project, source=source)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(expected_error, self.combined(proc))
                self.assertFalse((project / ".devbase/manifest.json").exists())

    def test_manifest_components_round_trip_and_legacy_missing_reported(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        manifest_path = project / ".devbase/manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected_components = [
            "core.sync",
            "core.taskfile",
            "core.lefthook",
            "core.editorconfig",
            "core.license",
            "core.license-policy",
            "docs.ryl",
            "docs.tombi",
            "docs.markdownlint",
            "docs.mdformat",
        ]
        self.assertEqual(manifest["components"], expected_components)
        self.assertEqual(
            DEVBASE.serialize_manifest(manifest), manifest_path.read_text(encoding="utf-8")
        )

        manifest.pop("components")
        manifest_path.write_text(DEVBASE.serialize_manifest(manifest), encoding="utf-8")
        loaded = DEVBASE.load_manifest(project)
        self.assertIsNone(loaded.get("components"))
        check = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn(
            "OUTDATED .devbase/manifest.json components recorded None current", check.stdout
        )
        self.assertIn(str(expected_components), check.stdout)

        sync = self.run_cli("sync", project=project, source=source)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        updated = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(updated["components"], expected_components)
        ok = self.run_cli("check", project=project, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

    def test_fingerprint_changes_when_selected_component_hook_or_checks_change(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        manifest_path = project / ".devbase/manifest.json"

        def fingerprint() -> str:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            value = data["base_fingerprint"]
            assert isinstance(value, str)
            return value

        f0 = fingerprint()
        hook_path = source / "templates/hooks/docs.ryl.yml"
        hook_path.write_text(hook_path.read_text(encoding="utf-8") + "# hook change\n", "utf-8")
        stale_hook = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(stale_hook.returncode, 0)
        self.assertIn("STALE_BASE", stale_hook.stdout)
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        f1 = fingerprint()
        self.assertNotEqual(f1, f0)
        self.assertEqual(self.run_cli("check", project=project, source=source).returncode, 0)

        checks_path = source / "stacks/docs/checks.toml"
        checks_path.write_text(
            checks_path.read_text(encoding="utf-8") + "# checks change\n", "utf-8"
        )
        stale_checks = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(stale_checks.returncode, 0)
        self.assertIn("STALE_BASE", stale_checks.stdout)
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        f2 = fingerprint()
        self.assertNotEqual(f2, f1)

        unselected_hook = source / "templates/hooks/python.ruff.yml"
        unselected_hook.write_text(
            unselected_hook.read_text(encoding="utf-8") + "# unselected hook change\n", "utf-8"
        )
        unselected_checks = source / "stacks/python/checks.toml"
        unselected_checks.write_text(
            unselected_checks.read_text(encoding="utf-8") + "# unselected checks change\n", "utf-8"
        )
        ok = self.run_cli("check", project=project, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))
        self.assertNotIn("STALE_BASE", ok.stdout)
        self.assertEqual(fingerprint(), f2)

    # -- render / manifest / sync tests ---------------------------------

    def test_render_and_manifest_are_deterministic_and_round_trip(self) -> None:
        source = self.make_source()
        all_profiles = [
            "core",
            "docs",
            "shell",
            "python",
            "rust",
            "ci",
            "security",
            "typescript",
            "go",
        ]
        p1 = self.make_project(self.make_config(source, profiles=all_profiles), name="project-1")
        p2 = self.make_project(self.make_config(source, profiles=all_profiles), name="project-2")

        for project in (p1, p2):
            proc = self.run_cli("sync", project=project, source=source)
            self.assertEqual(proc.returncode, 0, self.combined(proc))

        snap1 = self.snapshot(p1)
        snap2 = self.snapshot(p2)
        self.assertEqual(
            {k: v[1] for k, v in snap1.items() if k != ".devbase/manifest.json"},
            {k: v[1] for k, v in snap2.items() if k != ".devbase/manifest.json"},
        )
        manifest_bytes = (p1 / ".devbase/manifest.json").read_bytes()
        self.assertEqual(manifest_bytes, (p2 / ".devbase/manifest.json").read_bytes())
        self.assertTrue(manifest_bytes.endswith(b"\n"))
        text = manifest_bytes.decode("utf-8")
        manifest = json.loads(text)
        self.assertEqual(DEVBASE.serialize_manifest(manifest), text)
        self.assertEqual(manifest["schema_version"], 3)
        source_commit = self._git(source, "rev-parse", "HEAD")
        self.assertEqual(manifest["base_revision"], source_commit)
        self.assertEqual(
            manifest["base_source"],
            {"url": DEVBASE.BASE_SOURCE_URL, "commit": source_commit},
        )
        self.assertEqual(len(manifest["base_fingerprint"]), 64)
        int(manifest["base_fingerprint"], 16)
        self.assertEqual(manifest["profiles"], all_profiles)
        expected_components = [
            component
            for component in DEVBASE.COMPONENTS
            if DEVBASE.COMPONENT_PROFILE[component] in all_profiles
        ]
        self.assertEqual(manifest["components"], expected_components)
        for destination, entry in manifest["files"].items():
            self.assertEqual(set(entry), {"source", "profile", "tool", "sha256"})
            content = (p1 / destination).read_bytes()
            self.assertEqual(entry["sha256"], hashlib.sha256(content).hexdigest())

    def test_repeated_sync_is_a_noop_without_rewriting_files(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        first = self.run_cli("sync", project=project, source=source)
        self.assertEqual(first.returncode, 0, self.combined(first))

        managed = [
            ".editorconfig",
            ".devbase/manifest.json",
            ".ryl.toml",
            "tombi.toml",
            ".markdownlint-cli2.jsonc",
            ".mdformat.toml",
        ]
        old_time = 1_000_000_000_000_000_000
        for rel in managed:
            os.utime(project / rel, ns=(old_time, old_time))
        before = {rel: (project / rel).stat().st_mtime_ns for rel in managed}
        contents_before = {rel: (project / rel).read_bytes() for rel in managed}

        second = self.run_cli("sync", project=project, source=source)
        self.assertEqual(second.returncode, 0, self.combined(second))
        self.assertIn("no changes", second.stdout.lower())
        for rel in managed:
            self.assertEqual((project / rel).stat().st_mtime_ns, before[rel], rel)
            self.assertEqual((project / rel).read_bytes(), contents_before[rel], rel)

    def test_dry_run_writes_nothing_for_create_update_and_remove(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        snapshot = self.snapshot(project)

        dry = self.run_cli("sync", "--dry-run", project=project, source=source)
        self.assertEqual(dry.returncode, 0, self.combined(dry))
        self.assertIn("CREATE .editorconfig", dry.stdout)
        self.assertIn("CREATE .devbase/manifest.json", dry.stdout)
        self.assertEqual(self.snapshot(project), snapshot)
        self.assertFalse((project / ".editorconfig").exists())
        self.assertFalse((project / ".devbase/manifest.json").exists())

        sync = self.run_cli("sync", project=project, source=source)
        self.assertEqual(sync.returncode, 0, self.combined(sync))

        template = source / "packs/licenses/LICENSE.tmpl"
        template.write_text(template.read_text(encoding="utf-8") + "# v2\n", encoding="utf-8")
        self.write_config(project, self.make_config(source, profiles=["core"]))
        before = self.snapshot(project)

        dry2 = self.run_cli("sync", "--dry-run", project=project, source=source)
        self.assertEqual(dry2.returncode, 0, self.combined(dry2))
        self.assertIn("UPDATE LICENSE", dry2.stdout)
        self.assertIn("REMOVE .ryl.toml", dry2.stdout)
        self.assertEqual(self.snapshot(project), before)
        self.assertTrue((project / ".ryl.toml").exists())
        self.assertNotIn("# v2", (project / "LICENSE").read_text(encoding="utf-8"))

    def test_local_edit_refusal_has_no_partial_writes_and_resolve_overwrites(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        manifest_before = (project / ".devbase/manifest.json").read_bytes()
        license_before = (project / "LICENSE").read_bytes()

        (project / ".editorconfig").write_text("LOCAL EDIT\n", encoding="utf-8")
        (project / ".ryl.toml").write_text("LOCAL YAML EDIT\n", encoding="utf-8")
        (project / "tombi.toml").unlink()
        template = source / "packs/licenses/LICENSE.tmpl"
        template.write_text(template.read_text(encoding="utf-8") + "# v2\n", encoding="utf-8")

        refused = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(refused.returncode, 0)
        output = self.combined(refused)
        self.assertIn("CONFLICT .editorconfig", output)
        self.assertIn("CONFLICT .ryl.toml", output)
        self.assertEqual((project / "LICENSE").read_bytes(), license_before)
        self.assertFalse((project / "tombi.toml").exists())
        self.assertEqual((project / ".editorconfig").read_text(encoding="utf-8"), "LOCAL EDIT\n")
        self.assertEqual((project / ".ryl.toml").read_text(encoding="utf-8"), "LOCAL YAML EDIT\n")
        self.assertEqual((project / ".devbase/manifest.json").read_bytes(), manifest_before)

        resolved = self.run_cli("sync", "--resolve", "overwrite", project=project, source=source)
        self.assertEqual(resolved.returncode, 0, self.combined(resolved))
        self.assertIn("root = true", (project / ".editorconfig").read_text(encoding="utf-8"))
        self.assertIn("exclude = []", (project / ".ryl.toml").read_text(encoding="utf-8"))
        self.assertTrue((project / "tombi.toml").is_file())
        self.assertIn("# v2", (project / "LICENSE").read_text(encoding="utf-8"))

    def test_missing_managed_file_is_recreated(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        original = (project / ".editorconfig").read_bytes()
        (project / ".editorconfig").unlink()

        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertEqual((project / ".editorconfig").read_bytes(), original)
        self.assertIn("CREATE .editorconfig", proc.stdout)

    def test_deselected_profile_removes_files_and_local_edit_blocks_removal(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)

        self.write_config(project, self.make_config(source, profiles=["core"]))
        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        for removed in (
            ".ryl.toml",
            "tombi.toml",
            ".markdownlint-cli2.jsonc",
            ".mdformat.toml",
        ):
            self.assertFalse((project / removed).exists(), removed)
            self.assertIn(f"REMOVE {removed}", proc.stdout)
        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertNotIn(".ryl.toml", manifest["files"])

        self.write_config(project, self.make_config(source, profiles=["core", "docs"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        (project / ".ryl.toml").write_text("LOCAL EDIT\n", encoding="utf-8")
        self.write_config(project, self.make_config(source, profiles=["core"]))
        manifest_before = (project / ".devbase/manifest.json").read_bytes()

        refused = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("CONFLICT .ryl.toml", self.combined(refused))
        self.assertTrue((project / ".ryl.toml").exists())
        self.assertEqual((project / ".devbase/manifest.json").read_bytes(), manifest_before)

        resolved = self.run_cli("sync", "--resolve", "overwrite", project=project, source=source)
        self.assertEqual(resolved.returncode, 0, self.combined(resolved))
        self.assertFalse((project / ".ryl.toml").exists())

    def test_project_owned_files_are_preserved(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(
                source,
                profiles=["core", "docs"],
                extensions=["docs/custom.md", "src/**"],
            )
        )
        owned = {
            "taskfile.yml": "version: '3'\ntasks:\n  own:\n    cmds: [echo own]\n",
            "README.md": "# Owned\n",
            "src/app.txt": "keep me\n",
            "docs/custom.md": "custom extension\n",
        }
        for relative, content in owned.items():
            path = project / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        for relative, content in owned.items():
            self.assertEqual((project / relative).read_text(encoding="utf-8"), content, relative)
        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        for relative in owned:
            self.assertNotIn(relative, manifest["files"])

    # -- drift checks ----------------------------------------------------

    def test_check_reports_missing_modified_outdated_and_undesired(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)

        (project / ".editorconfig").unlink()
        missing = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("MISSING .editorconfig", missing.stdout)
        self.assertFalse((project / ".editorconfig").exists())
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)

        (project / ".ryl.toml").write_text("LOCAL\n", encoding="utf-8")
        modified = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(modified.returncode, 0)
        self.assertIn("MODIFIED .ryl.toml", modified.stdout)
        self.assertEqual((project / ".ryl.toml").read_text(encoding="utf-8"), "LOCAL\n")
        self.assertEqual(
            self.run_cli(
                "sync", "--resolve", "overwrite", project=project, source=source
            ).returncode,
            0,
        )

        source_tpl = source / "stacks/docs/files/.ryl.toml.tmpl"
        source_tpl.write_text(
            source_tpl.read_text(encoding="utf-8") + "# template v2\n", encoding="utf-8"
        )
        outdated = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(outdated.returncode, 0)
        self.assertIn("OUTDATED .ryl.toml", outdated.stdout)
        self.assertNotIn("# template v2", (project / ".ryl.toml").read_text(encoding="utf-8"))

        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        self.write_config(project, self.make_config(source, profiles=["core"]))
        undesired = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(undesired.returncode, 0)
        self.assertIn("UNDESIRED .ryl.toml", undesired.stdout)
        self.assertTrue((project / ".ryl.toml").exists())

    def test_content_fingerprint_survives_unchanged_self_source_commit(self) -> None:
        source = self.make_source(git=True)
        self.write_config(source, self.make_config(source, profiles=["core"]))
        first_sync = self.run_cli("sync", project=source, source=source)
        self.assertEqual(first_sync.returncode, 0, self.combined(first_sync))
        first_rev = self._git(source, "rev-parse", "HEAD")
        manifest_before = (source / ".devbase/manifest.json").read_bytes()
        old_manifest = json.loads(manifest_before)

        self._git(source, "add", "-A")
        self._git(source, "commit", "-m", "commit generated files")
        second_rev = self._git(source, "rev-parse", "HEAD")
        self.assertNotEqual(first_rev, second_rev)

        check = self.run_cli("check", project=source, source=source)
        self.assertEqual(check.returncode, 0, self.combined(check))
        self.assertNotIn("STALE_BASE", check.stdout)
        self.assertEqual((source / ".devbase/manifest.json").read_bytes(), manifest_before)

        sync = self.run_cli("sync", project=source, source=source)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        self.assertIn("no changes", sync.stdout.lower())
        self.assertEqual((source / ".devbase/manifest.json").read_bytes(), manifest_before)
        self.assertEqual(old_manifest["base_revision"], first_rev)
        self.assertNotEqual(old_manifest["base_revision"], second_rev)

    def test_dirty_template_changes_fingerprint_and_requires_explicit_sync(self) -> None:
        source = self.make_source(git=True)
        project = self.make_project(self.make_config(source, profiles=["core"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        manifest_before = json.loads(
            (project / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        old_fingerprint = manifest_before["base_fingerprint"]

        template = source / "stacks/core/files/.editorconfig.tmpl"
        template.write_text(
            template.read_text(encoding="utf-8") + "# dirty change\n", encoding="utf-8"
        )

        check = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("STALE_BASE", check.stdout)
        stale_line = next(
            line for line in check.stdout.splitlines() if line.startswith("STALE_BASE")
        )
        self.assertIn(old_fingerprint, stale_line)
        recorded, current = stale_line.split("recorded ", 1)[1].split(" current ", 1)
        self.assertNotEqual(old_fingerprint, current)
        self.assertRegex(recorded, r"^[0-9a-f]{64}$")
        self.assertEqual(
            manifest_before,
            json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8")),
        )

        sync = self.run_cli("sync", project=project, source=source)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        manifest_after = json.loads(
            (project / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertNotEqual(manifest_after["base_fingerprint"], old_fingerprint)
        self.assertEqual(manifest_after["base_fingerprint"], current)
        self.assertIn("# dirty change", (project / ".editorconfig").read_text(encoding="utf-8"))
        ok = self.run_cli("check", project=project, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

    def test_same_content_at_different_revisions_has_equal_fingerprint(self) -> None:
        source = self.make_source(git=True)
        project = self.make_project(self.make_config(source, profiles=["core"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        first_rev = self._git(source, "rev-parse", "HEAD")
        old_manifest = (project / ".devbase/manifest.json").read_bytes()

        (source / "unrelated.txt").write_text("new revision\n", encoding="utf-8")
        self._git(source, "add", "-A")
        self._git(source, "commit", "-m", "advance source revision without changing base inputs")
        second_rev = self._git(source, "rev-parse", "HEAD")
        self.assertNotEqual(first_rev, second_rev)

        check = self.run_cli("check", project=project, source=source)
        self.assertEqual(check.returncode, 0, self.combined(check))
        self.assertNotIn("STALE_BASE", check.stdout)

        sync = self.run_cli("sync", project=project, source=source)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        self.assertIn("no changes", sync.stdout.lower())
        self.assertEqual((project / ".devbase/manifest.json").read_bytes(), old_manifest)

    def test_legacy_v1_manifest_is_stale_and_sync_upgrades_to_v3(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        manifest_path = project / ".devbase/manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["schema_version"] = 1
        manifest.pop("base_fingerprint", None)
        manifest_path.write_text(DEVBASE.serialize_manifest(manifest), encoding="utf-8")

        loaded = DEVBASE.load_manifest(project)
        self.assertEqual(loaded["schema_version"], 1)
        before = manifest_path.read_bytes()
        check = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("STALE_BASE recorded None", check.stdout)
        self.assertIn("OUTDATED .devbase/manifest.json", check.stdout)
        self.assertEqual(manifest_path.read_bytes(), before)

        sync = self.run_cli("sync", project=project, source=source)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        upgraded = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(upgraded["schema_version"], 3)
        self.assertEqual(
            upgraded["base_source"],
            {
                "url": DEVBASE.BASE_SOURCE_URL,
                "commit": self._git(source, "rev-parse", "HEAD"),
            },
        )
        self.assertEqual(len(upgraded["base_fingerprint"]), 64)
        self.assertEqual(
            upgraded["components"],
            [
                "core.sync",
                "core.taskfile",
                "core.lefthook",
                "core.editorconfig",
                "core.license",
                "core.license-policy",
            ],
        )
        ok = self.run_cli("check", project=project, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

    def test_profile_check_tasks_render_python_and_rust_commands(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "python", "rust"]))
        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        taskfile = self.tasks(project)
        for nested_task in (
            "dev:check-core-core-sanity:",
            "dev:check-python-ruff-check:",
            "dev:check-python-ruff-format:",
            "dev:check-python-ty:",
            "dev:check-python-uv-lock:",
            "dev:check-python-pytest:",
            "dev:check-rust-rustfmt:",
            "dev:check-rust-clippy:",
            "dev:check-rust-nextest:",
            "dev:check-rust-deny:",
        ):
            self.assertIn(f"\n  {nested_task}\n", taskfile)
        for command in (
            'desc: "Check Python formatting with ruff"',
            '      - "ruff check ."',
            '      - "ruff format --check ."',
            '      - "ty check ."',
            '      - "uv lock --check"',
            '      - "uv run pytest"',
            '      - "cargo clippy --all-targets --all-features -- -D warnings"',
            '      - "cargo nextest run"',
            '      - "cargo deny --offline check bans sources"',
            '    dir: "{{.ROOT_DIR}}"',
        ):
            self.assertIn(command, taskfile)
        self.assertNotIn("dev:check-docs-", taskfile)
        self.assertNotIn("dev:check-node-", taskfile)
        self.assertNotIn("dev:check-typescript-", taskfile)
        self.assertNotIn("dev:check-go-", taskfile)
        self.assertNotIn("mypy", taskfile)
        self.assertNotIn("@@PROFILE_CHECK_TASKS@@", taskfile)
        self.assertLess(
            taskfile.index("dev:check-python-ruff-check:"), taskfile.index("dev:check-python-ty:")
        )
        self.assertLess(
            taskfile.index("dev:check-python-ty:"), taskfile.index("dev:check-python-uv-lock:")
        )
        self.assertLess(
            taskfile.index("dev:check-python-uv-lock:"),
            taskfile.index("dev:check-python-pytest:"),
        )
        self.assertLess(
            taskfile.index("dev:check-rust-rustfmt:"), taskfile.index("dev:check-rust-clippy:")
        )
        self.assertLess(
            taskfile.index("dev:check-rust-clippy:"), taskfile.index("dev:check-rust-nextest:")
        )
        self.assertLess(
            taskfile.index("dev:check-rust-nextest:"), taskfile.index("dev:check-rust-deny:")
        )

    def test_node_components_are_oxlint_and_oxfmt(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "node"]))
        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertTrue((project / ".oxlintrc.json").is_file())
        self.assertTrue((project / ".oxfmtrc.json").is_file())

        taskfile = self.tasks(project)
        self.assertEqual(taskfile.count("dev:check-node-"), 2)
        self.assertIn("dev:check-node-oxlint:", taskfile)
        self.assertIn("dev:check-node-oxfmt:", taskfile)
        mapping = self.check_mapping(source, ["core", "node"])
        self.assertEqual(
            [key for key in mapping if key.startswith("node.")],
            ["node.oxlint", "node.oxfmt"],
        )
        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(
            [component for component in manifest["components"] if component.startswith("node.")],
            ["node.oxlint", "node.oxfmt"],
        )
        self.assertIn(".oxlintrc.json", manifest["files"])
        self.assertIn(".oxfmtrc.json", manifest["files"])
        self.assertEqual(
            manifest["files"][".oxlintrc.json"]["source"],
            "stacks/node/files/.oxlintrc.json.tmpl",
        )
        self.assertEqual(
            manifest["files"][".oxfmtrc.json"]["source"],
            "stacks/node/files/.oxfmtrc.json.tmpl",
        )
        hook_text = self.hooks(project)
        self.assertIn("name: oxlint", hook_text)

        self.write_config(
            project,
            self.make_config(
                source,
                profiles=["core", "node"],
                exclude_components=["node.oxfmt"],
            ),
        )
        excluded = self.run_cli("sync", project=project, source=source)
        self.assertEqual(excluded.returncode, 0, self.combined(excluded))
        self.assertTrue((project / ".oxlintrc.json").is_file())
        self.assertFalse((project / ".oxfmtrc.json").exists())
        taskfile = self.tasks(project)
        self.assertIn("dev:check-node-oxlint:", taskfile)
        self.assertNotIn("dev:check-node-oxfmt:", taskfile)
        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertNotIn("node.oxfmt", manifest["components"])
        self.assertIn("node.oxlint", manifest["components"])
        mapping = self.check_mapping(source, ["core", "node"], exclude_components=["node.oxfmt"])
        self.assertNotIn("node.oxfmt", mapping)
        self.assertIn("node.oxlint", mapping)

    def test_expanded_stack_checks_artifacts_hooks_and_gates(self) -> None:
        source = self.make_source()
        profiles = ["core", "python", "rust", "typescript", "go"]
        project = self.make_project(
            self.make_config(source, profiles=profiles), name="expanded-stack"
        )
        proc = self.run_cli("sync", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))

        for present in (
            ".oxlintrc.json",
            ".oxfmtrc.json",
            "deny.toml",
        ):
            self.assertTrue((project / present).is_file(), present)
        taskfile = self.tasks(project)
        for task_name in (
            "dev:check-python-uv-lock:",
            "dev:check-python-pytest:",
            "dev:check-rust-nextest:",
            "dev:check-rust-deny:",
            "dev:check-typescript-oxlint:",
            "dev:check-typescript-oxfmt-format:",
            "dev:check-typescript-tsc:",
            "dev:check-typescript-vitest:",
            "dev:check-go-gofmt:",
            "dev:check-go-vet:",
            "dev:check-go-staticcheck:",
            "dev:check-go-govulncheck:",
            "dev:check-core-license-policy:",
        ):
            self.assertIn(f"\n  {task_name}\n", taskfile)
        for command in (
            '      - "uv lock --check"',
            '      - "uv run pytest"',
            '      - "cargo nextest run"',
            '      - "cargo deny --offline check bans sources"',
            '      - "oxlint ."',
            '      - "oxfmt --check ."',
            '      - "tsc --noEmit"',
            '      - "vitest run"',
            '      - "files=$(gofmt -l .) && test -z \\"$files\\""',
            '      - "go vet ./..."',
            '      - "staticcheck ./..."',
            '      - "govulncheck ./..."',
        ):
            self.assertIn(command, taskfile)

        hook_text = self.hooks(project)
        for hook_name in ("uv-lock", "rustfmt", "gofmt"):
            self.assertIn(f"name: {hook_name}", hook_text)
        self.assertEqual(hook_text.count("name: oxlint"), 1)
        self.assertNotIn("license-policy", hook_text)

        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(
            manifest["files"][".oxlintrc.json"]["source"],
            "stacks/typescript/files/.oxlintrc.json.tmpl",
        )
        self.assertEqual(
            manifest["files"][".oxfmtrc.json"]["source"],
            "stacks/typescript/files/.oxfmtrc.json.tmpl",
        )
        self.assertEqual(
            manifest["files"]["deny.toml"]["source"],
            "stacks/rust/files/deny.toml.tmpl",
        )
        for component in (
            "python.uv",
            "python.pytest",
            "rust.nextest",
            "rust.deny",
            "typescript.oxlint",
            "typescript.oxfmt",
            "typescript.tsc",
            "typescript.vitest",
            "go.fmt",
            "go.vet",
            "go.staticcheck",
            "go.govulncheck",
        ):
            self.assertIn(component, manifest["components"])

        config = self.make_config(source, profiles=profiles)
        checks = {
            check.key: check for check in DEVBASE.load_profile_checks(source, profiles, config)
        }
        expected_tiers = {
            "python.uv-lock": ("fast", "full"),
            "python.pytest": ("pre-push", "full"),
            "rust.nextest": ("pre-push", "full"),
            "rust.deny": ("pre-push", "full"),
            "typescript.oxlint": ("fast", "full"),
            "typescript.oxfmt-format": ("fast", "full"),
            "typescript.tsc": ("fast", "full"),
            "typescript.vitest": ("pre-push", "full"),
            "go.gofmt": ("fast", "full"),
            "go.vet": ("fast", "full"),
            "go.staticcheck": ("fast", "full"),
            "go.govulncheck": ("full",),
        }
        for key, tiers in expected_tiers.items():
            self.assertEqual(checks[key].tiers, tiers, key)
            self.assertEqual(checks[key].task_name, f"dev:check-{key.replace('.', '-')}")

        mapping = self.check_mapping(source, profiles)
        for key in expected_tiers:
            self.assertEqual(mapping[key], f"dev:check-{key.replace('.', '-')}")
        self.assertEqual(mapping["core.license-policy"], "dev:check-core-license-policy")
        full = ["unit-test", *mapping.values()]
        prepush = ["unit-test", mapping["core.license-policy"]]
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=full,
            profile_checks=mapping,
        )
        ok = self.run_cli("gates", project=project, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

        for key in expected_tiers:
            with self.subTest(missing_mapping=key):
                missing_mapping = {k: v for k, v in mapping.items() if k != key}
                self.write_gates(
                    project,
                    required=["unit-test"],
                    fast=["unit-test"],
                    prepush=prepush,
                    full=full,
                    profile_checks=missing_mapping,
                )
                missing = self.run_cli("gates", project=project, source=source)
                self.assertNotEqual(missing.returncode, 0)
                self.assertIn(key, self.combined(missing))
                self.assertIn("not mapped", self.combined(missing))

            with self.subTest(missing_full=key):
                bad_full = [task for task in full if task != mapping[key]]
                self.write_gates(
                    project,
                    required=["unit-test"],
                    fast=["unit-test"],
                    prepush=prepush,
                    full=bad_full,
                    profile_checks=mapping,
                )
                not_full = self.run_cli("gates", project=project, source=source)
                self.assertNotEqual(not_full.returncode, 0)
                self.assertIn(key, self.combined(not_full))
                self.assertIn("missing from full tier", self.combined(not_full))

    def test_new_components_are_selectable_and_excludable(self) -> None:
        source = self.make_source()

        rust_only = self.make_project(
            self.make_config(source, profiles=["core"], components=["rust.deny"]),
            name="rust-deny-only",
        )
        proc = self.run_cli("sync", project=rust_only, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertTrue((rust_only / "deny.toml").is_file())
        self.assertFalse((rust_only / "rustfmt.toml").exists())
        taskfile = self.tasks(rust_only)
        self.assertIn("dev:check-rust-deny:", taskfile)
        self.assertNotIn("dev:check-rust-nextest:", taskfile)
        self.assertNotIn("dev:check-rust-rustfmt:", taskfile)

        tsc_only = self.make_project(
            self.make_config(source, profiles=["core"], components=["typescript.tsc"]),
            name="tsc-only",
        )
        proc = self.run_cli("sync", project=tsc_only, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertFalse((tsc_only / ".oxlintrc.json").exists())
        self.assertFalse((tsc_only / ".oxfmtrc.json").exists())
        taskfile = self.tasks(tsc_only)
        self.assertIn("dev:check-typescript-tsc:", taskfile)
        self.assertNotIn("dev:check-typescript-vitest:", taskfile)
        hook_text = self.hooks(tsc_only)
        self.assertNotIn("name: oxlint", hook_text)

        exclusions = (
            ("python", "python.pytest", "dev:check-python-pytest:", "dev:check-python-uv-lock:"),
            ("rust", "rust.deny", "dev:check-rust-deny:", "dev:check-rust-nextest:"),
            (
                "typescript",
                "typescript.vitest",
                "dev:check-typescript-vitest:",
                "dev:check-typescript-tsc:",
            ),
            ("go", "go.govulncheck", "dev:check-go-govulncheck:", "dev:check-go-gofmt:"),
        )
        for profile, excluded_component, absent_task, present_task in exclusions:
            with self.subTest(profile=profile, excluded=excluded_component):
                project = self.make_project(
                    self.make_config(
                        source,
                        profiles=["core", profile],
                        exclude_components=[excluded_component],
                    ),
                    name=f"exclude-{profile}",
                )
                proc = self.run_cli("sync", project=project, source=source)
                self.assertEqual(proc.returncode, 0, self.combined(proc))
                taskfile = self.tasks(project)
                self.assertNotIn(absent_task, taskfile)
                self.assertIn(present_task, taskfile)
                manifest = json.loads(
                    (project / ".devbase/manifest.json").read_text(encoding="utf-8")
                )
                self.assertNotIn(excluded_component, manifest["components"])
                mapping = self.check_mapping(
                    source,
                    ["core", profile],
                    exclude_components=[excluded_component],
                )
                self.assertNotIn(excluded_component, mapping)

        rust = self.make_project(
            self.make_config(
                source,
                profiles=["core", "rust"],
                exclude_components=["rust.deny"],
            ),
            name="exclude-rust-deny",
        )
        proc = self.run_cli("sync", project=rust, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertFalse((rust / "deny.toml").exists())
        self.assertTrue((rust / "rustfmt.toml").is_file())

    def test_node_typescript_destination_collisions_fail_closed_before_writes(self) -> None:
        source = self.make_source()

        class CollisionConfig(TypedDict, total=False):
            profiles: list[str]
            components: list[str]

        cases: tuple[tuple[str, CollisionConfig, tuple[str, ...]], ...] = (
            (
                "profiles",
                dict(profiles=["core", "node", "typescript"]),
                (
                    ".oxlintrc.json",
                    ".oxfmtrc.json",
                    "node.oxlint",
                    "typescript.oxlint",
                    "node.oxfmt",
                    "typescript.oxfmt",
                ),
            ),
            (
                "oxlint-components",
                dict(profiles=["core"], components=["node.oxlint", "typescript.oxlint"]),
                (".oxlintrc.json", "node.oxlint", "typescript.oxlint"),
            ),
            (
                "oxfmt-components",
                dict(profiles=["core"], components=["node.oxfmt", "typescript.oxfmt"]),
                (".oxfmtrc.json", "node.oxfmt", "typescript.oxfmt"),
            ),
        )
        for case, config_args, needles in cases:
            with self.subTest(case=case):
                project = self.make_project(
                    self.make_config(source, **config_args), name=f"collision-{case}"
                )
                before = self.snapshot(project)
                for command, extra in (
                    ("sync", ()),
                    ("sync", ("--dry-run",)),
                    ("check", ()),
                ):
                    with self.subTest(case=case, command=command, extra=extra):
                        proc = self.run_cli(command, *extra, project=project, source=source)
                        self.assertNotEqual(proc.returncode, 0, self.combined(proc))
                        output = self.combined(proc)
                        for needle in needles:
                            self.assertIn(needle, output)
                        self.assertEqual(self.snapshot(project), before)
                        self.assertFalse((project / ".editorconfig").exists())
                        self.assertFalse((project / ".devbase/devbase.py").exists())
                        self.assertFalse((project / ".devbase/manifest.json").exists())

        non_conflicting = self.make_project(
            self.make_config(
                source,
                profiles=["core"],
                components=["node.oxlint", "typescript.oxfmt"],
            ),
            name="non-conflicting-cross-selection",
        )
        proc = self.run_cli("sync", project=non_conflicting, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        oxlint = json.loads((non_conflicting / ".oxlintrc.json").read_text(encoding="utf-8"))
        oxfmt = json.loads((non_conflicting / ".oxfmtrc.json").read_text(encoding="utf-8"))
        self.assertNotIn("typescript", oxlint)
        self.assertIs(oxfmt["typescript"], True)

    def test_node_typescript_collision_resolution_by_exclusion(self) -> None:
        source = self.make_source()

        keep_typescript = self.make_project(
            self.make_config(
                source,
                profiles=["core", "node", "typescript"],
                exclude_components=["node.oxlint", "node.oxfmt"],
            ),
            name="exclude-node-conflict",
        )
        proc = self.run_cli("sync", project=keep_typescript, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        oxlint = json.loads((keep_typescript / ".oxlintrc.json").read_text(encoding="utf-8"))
        oxfmt = json.loads((keep_typescript / ".oxfmtrc.json").read_text(encoding="utf-8"))
        self.assertIs(oxlint["typescript"], True)
        self.assertIs(oxfmt["typescript"], True)
        taskfile = self.tasks(keep_typescript)
        self.assertIn("dev:check-typescript-oxlint:", taskfile)
        self.assertIn("dev:check-typescript-oxfmt-format:", taskfile)
        self.assertNotIn("dev:check-node-", taskfile)
        manifest = json.loads(
            (keep_typescript / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("node.oxlint", manifest["components"])
        self.assertNotIn("node.oxfmt", manifest["components"])
        self.assertIn("typescript.oxlint", manifest["components"])
        self.assertIn("typescript.oxfmt", manifest["components"])
        self.assertEqual(
            manifest["files"][".oxlintrc.json"]["source"],
            "stacks/typescript/files/.oxlintrc.json.tmpl",
        )
        ok = self.run_cli("check", project=keep_typescript, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

        keep_node = self.make_project(
            self.make_config(
                source,
                profiles=["core", "node", "typescript"],
                exclude_components=["typescript.oxlint", "typescript.oxfmt"],
            ),
            name="exclude-typescript-conflict",
        )
        proc = self.run_cli("sync", project=keep_node, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        oxlint = json.loads((keep_node / ".oxlintrc.json").read_text(encoding="utf-8"))
        self.assertNotIn("typescript", oxlint)
        manifest = json.loads((keep_node / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(
            manifest["files"][".oxlintrc.json"]["source"],
            "stacks/node/files/.oxlintrc.json.tmpl",
        )
        self.assertIn("node.oxlint", manifest["components"])
        self.assertIn("typescript.tsc", manifest["components"])
        self.assertIn("typescript.vitest", manifest["components"])
        taskfile = self.tasks(keep_node)
        self.assertIn("dev:check-node-oxlint:", taskfile)
        self.assertIn("dev:check-typescript-tsc:", taskfile)
        self.assertNotIn("dev:check-typescript-oxlint:", taskfile)

        component_exclusion = self.make_project(
            self.make_config(
                source,
                profiles=["core"],
                components=["node.oxlint", "typescript.oxlint"],
                exclude_components=["node.oxlint"],
            ),
            name="exclude-individual-conflict",
        )
        proc = self.run_cli("sync", project=component_exclusion, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        oxlint = json.loads((component_exclusion / ".oxlintrc.json").read_text(encoding="utf-8"))
        self.assertIs(oxlint["typescript"], True)
        taskfile = self.tasks(component_exclusion)
        self.assertIn("dev:check-typescript-oxlint:", taskfile)
        self.assertNotIn("dev:check-node-oxlint:", taskfile)

    def test_missing_or_invalid_profile_checks_file_fails_clearly(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "python"]))
        checks_path = source / "stacks/python/checks.toml"
        backup = checks_path.read_text(encoding="utf-8")
        checks_path.unlink()
        missing = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("stacks/python/checks.toml", self.combined(missing))
        self.assertFalse((project / ".editorconfig").exists())
        checks_path.write_text(backup, encoding="utf-8")

        checks_path.write_text(
            '[[checks]]\nid = "bad"\ncomponent = "python.ruff"\ntool = "ruff"\n'
            'description = "x"\ncommand = "ruff check ."\ntiers = ["nightly"]\n',
            encoding="utf-8",
        )
        invalid = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn("nightly", self.combined(invalid))
        checks_path.write_text(
            '[[checks]]\nid = "bad"\ncomponent = "python.ruff"\ntool = "ruff"\n'
            'description = "x"\ncommand = "ruff check ."\ntiers = []\n',
            encoding="utf-8",
        )
        empty_tiers = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(empty_tiers.returncode, 0)
        self.assertIn("tiers", self.combined(empty_tiers))

    def test_duplicate_generated_profile_check_task_is_rejected(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core"]))
        checks_path = source / "stacks/core/checks.toml"
        checks_path.write_text(
            '[[checks]]\nid = "same"\ncomponent = "core.taskfile"\ntool = "taskfile"\n'
            'description = "one"\ncommand = "echo one"\ntiers = ["full"]\n'
            "\n"
            '[[checks]]\nid = "same"\ncomponent = "core.taskfile"\ntool = "taskfile"\n'
            'description = "two"\ncommand = "echo two"\ntiers = ["full"]\n',
            encoding="utf-8",
        )
        proc = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("duplicate", self.combined(proc).lower())
        self.assertFalse((project / ".devbase/manifest.json").exists())

    # -- gates and measurement ------------------------------------------

    def write_gates(
        self,
        project: Path,
        required: list[str],
        fast: list[str],
        prepush: list[str],
        full: list[str],
        profile_checks: dict[str, str] | None = None,
    ) -> None:
        def arr(items: list[str]) -> str:
            return json.dumps(items)

        text = (
            f"required = {arr(required)}\n"
            f"fast = {arr(fast)}\n"
            f"pre-push = {arr(prepush)}\n"
            f"full = {arr(full)}\n"
        )
        if profile_checks is not None:
            text += "\n[profile_checks]\n"
            for key in sorted(profile_checks):
                text += f"{json.dumps(key)} = {json.dumps(profile_checks[key])}\n"
        path = project / ".devbase/gates.toml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_gates_validation_rejects_dropped_required_and_accepts_repartition(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core"]))
        mapping = self.check_mapping(source, ["core"])
        profile_task = mapping["core.core-sanity"]
        license_task = mapping["core.license-policy"]
        all_profile_tasks = list(mapping.values())
        self.write_gates(
            project,
            required=["unit-test", "integration-check"],
            fast=["unit-test"],
            prepush=["unit-test", "integration-check", license_task],
            full=["unit-test", "integration-check", *all_profile_tasks],
            profile_checks=mapping,
        )
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        ok = self.run_cli("gates", project=project, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))
        self.assertEqual(ok.stdout.strip(), "ok")

        self.write_gates(
            project,
            required=["unit-test", "integration-check"],
            fast=["unit-test"],
            prepush=["unit-test", "integration-check"],
            full=["unit-test", profile_task],
            profile_checks=mapping,
        )
        dropped = self.run_cli("gates", project=project, source=source)
        self.assertNotEqual(dropped.returncode, 0)
        self.assertIn("integration-check", self.combined(dropped))
        self.assertIn("full", self.combined(dropped))

        check = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("integration-check", self.combined(check))

        self.write_gates(
            project,
            required=["unit-test", "integration-check", "e2e"],
            fast=["unit-test"],
            prepush=["unit-test", license_task],
            full=[
                "unit-test",
                "integration-check",
                "e2e",
                "heavy-check",
                profile_task,
                *all_profile_tasks,
            ],
            profile_checks=mapping,
        )
        repartitioned = self.run_cli("gates", project=project, source=source)
        self.assertEqual(repartitioned.returncode, 0, self.combined(repartitioned))
        self.assertEqual(repartitioned.stdout.strip(), "ok")

    def test_gates_rejects_profile_check_missing_mapping_or_full_and_names_key(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "python"]))
        mapping = self.check_mapping(source, ["core", "python"])
        full_with_profile_checks = [
            "unit-test",
            *mapping.values(),
        ]
        prepush = ["unit-test", mapping["core.license-policy"]]
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=full_with_profile_checks,
            profile_checks=mapping,
        )
        ok = self.run_cli("gates", project=project, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

        missing_mapping = dict(mapping)
        del missing_mapping["python.ty"]
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=full_with_profile_checks,
            profile_checks=missing_mapping,
        )
        missing = self.run_cli("gates", project=project, source=source)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("python.ty", self.combined(missing))
        self.assertIn("not mapped", self.combined(missing))

        bad_full = [task for task in full_with_profile_checks if task != mapping["python.ty"]]
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=bad_full,
            profile_checks=mapping,
        )
        not_full = self.run_cli("gates", project=project, source=source)
        self.assertNotEqual(not_full.returncode, 0)
        self.assertIn("python.ty", self.combined(not_full))
        self.assertIn("missing from full tier", self.combined(not_full))

        empty_value = dict(mapping)
        empty_value["python.ty"] = ""
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=full_with_profile_checks,
            profile_checks=empty_value,
        )
        empty = self.run_cli("gates", project=project, source=source)
        self.assertNotEqual(empty.returncode, 0)
        self.assertIn("python.ty", self.combined(empty))
        self.assertIn("non-empty", self.combined(empty))

    def test_gates_require_only_selected_component_checks(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(source, profiles=["core"], components=["python.ruff"])
        )
        mapping = self.check_mapping(source, ["core"], components=["python.ruff"])
        self.assertEqual(
            set(mapping),
            {
                "core.core-sanity",
                "core.license-policy",
                "python.ruff-check",
                "python.ruff-format",
            },
        )
        self.assertNotIn("python.ty", mapping)
        full = ["unit-test", *mapping.values()]
        prepush = ["unit-test", mapping["core.license-policy"]]
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=full,
            profile_checks=mapping,
        )
        ok = self.run_cli("gates", project=project, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))
        self.assertEqual(ok.stdout.strip(), "ok")

        missing_mapping = {
            key: value for key, value in mapping.items() if key != "python.ruff-format"
        }
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=full,
            profile_checks=missing_mapping,
        )
        missing = self.run_cli("gates", project=project, source=source)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("python.ruff-format", self.combined(missing))
        self.assertIn("not mapped", self.combined(missing))

        bad_full = [task for task in full if task != mapping["python.ruff-format"]]
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=bad_full,
            profile_checks=mapping,
        )
        not_full = self.run_cli("gates", project=project, source=source)
        self.assertNotEqual(not_full.returncode, 0)
        self.assertIn("python.ruff-format", self.combined(not_full))
        self.assertIn("missing from full tier", self.combined(not_full))

    def test_docs_preset_expands_components_and_requires_both_ryl_checks(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "docs"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(
            [c for c in manifest["components"] if c.startswith("docs.")],
            ["docs.ryl", "docs.tombi", "docs.markdownlint", "docs.mdformat"],
        )
        mapping = self.check_mapping(source, ["core", "docs"])
        self.assertIn("docs.ryl-check", mapping)
        self.assertIn("docs.ryl-format", mapping)
        full = ["unit-test", *mapping.values()]
        prepush = ["unit-test", mapping["core.license-policy"]]
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=prepush,
            full=full,
            profile_checks=mapping,
        )
        ok = self.run_cli("gates", project=project, source=source)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

        for key in ("docs.ryl-check", "docs.ryl-format"):
            with self.subTest(key=key):
                missing_mapping = {k: v for k, v in mapping.items() if k != key}
                self.write_gates(
                    project,
                    required=["unit-test"],
                    fast=["unit-test"],
                    prepush=prepush,
                    full=full,
                    profile_checks=missing_mapping,
                )
                missing = self.run_cli("gates", project=project, source=source)
                self.assertNotEqual(missing.returncode, 0)
                self.assertIn(key, self.combined(missing))
                self.assertIn("not mapped", self.combined(missing))

                bad_full = [task for task in full if task != mapping[key]]
                self.write_gates(
                    project,
                    required=["unit-test"],
                    fast=["unit-test"],
                    prepush=prepush,
                    full=bad_full,
                    profile_checks=mapping,
                )
                not_full = self.run_cli("gates", project=project, source=source)
                self.assertNotEqual(not_full.returncode, 0)
                self.assertIn(key, self.combined(not_full))
                self.assertIn("missing from full tier", self.combined(not_full))

    def test_measure_reports_per_tier_and_per_task_json_without_task_output(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(source, profiles=["core"]), name="measure-project"
        )
        taskfile = (
            "version: '3'\n"
            "tasks:\n"
            "  fast-task:\n"
            "    cmds:\n"
            "      - echo FAST_STDOUT_SHOULD_NOT_POLLUTE\n"
            "  pre-task:\n"
            "    cmds:\n"
            "      - echo PRE\n"
            "  full-task:\n"
            "    cmds:\n"
            "      - echo FULL\n"
            "  fail-task:\n"
            "    cmds:\n"
            "      - exit 3\n"
        )
        (project / "taskfile.yml").write_text(taskfile, encoding="utf-8")
        mapping = {
            "core.core-sanity": "full-task",
            "core.license-policy": "pre-task",
        }
        self.write_gates(
            project,
            required=["fast-task", "pre-task", "full-task"],
            fast=["fast-task"],
            prepush=["fast-task", "pre-task"],
            full=["fast-task", "pre-task", "full-task"],
            profile_checks=mapping,
        )

        proc = self.run_cli("measure", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertNotIn("FAST_STDOUT_SHOULD_NOT_POLLUTE", proc.stdout)
        result = json.loads(proc.stdout)
        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["project"], str(project.resolve()))
        self.assertEqual([tier["tier"] for tier in result["tiers"]], ["fast", "pre-push", "full"])
        self.assertEqual(
            [[task["task"] for task in tier["tasks"]] for tier in result["tiers"]],
            [["fast-task"], ["fast-task", "pre-task"], ["fast-task", "pre-task", "full-task"]],
        )
        for tier in result["tiers"]:
            self.assertIsInstance(tier["duration_ms"], int)
            self.assertGreaterEqual(tier["duration_ms"], 0)
            for task in tier["tasks"]:
                self.assertIsInstance(task["duration_ms"], int)
                self.assertGreaterEqual(task["duration_ms"], 0)
                self.assertEqual(task["exit_code"], 0)

        self.write_gates(
            project,
            required=["fast-task"],
            fast=["fast-task"],
            prepush=["pre-task"],
            full=["fast-task", "pre-task", "full-task", "fail-task"],
            profile_checks=mapping,
        )
        before = (project / "taskfile.yml").read_bytes()
        failed = self.run_cli("measure", project=project, source=source)
        self.assertNotEqual(failed.returncode, 0)
        failed_result = json.loads(failed.stdout)
        fail_entries = [
            task
            for tier in failed_result["tiers"]
            for task in tier["tasks"]
            if task["task"] == "fail-task"
        ]
        self.assertEqual(len(fail_entries), 1)
        self.assertNotEqual(fail_entries[0]["exit_code"], 0)
        self.assertEqual((project / "taskfile.yml").read_bytes(), before)

    def test_gates_and_measure_require_config_and_source(self) -> None:
        source = self.make_source()
        project = self.base / "no-config-gates"
        project.mkdir()
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=["unit-test"],
            full=["unit-test"],
        )
        for command in ("gates", "measure"):
            proc = self.run_cli(command, project=project, source=source)
            self.assertNotEqual(proc.returncode, 0, command)
            self.assertIn("config", self.combined(proc).lower(), command)

    def test_measure_validates_profile_checks_before_running_tasks(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(source, profiles=["core", "python"]), name="measure-invalid"
        )
        marker = project / "ran.txt"
        (project / "taskfile.yml").write_text(
            f"version: '3'\ntasks:\n  unit-test:\n    cmds:\n      - touch {marker}\n",
            encoding="utf-8",
        )
        self.write_gates(
            project,
            required=["unit-test"],
            fast=["unit-test"],
            prepush=["unit-test"],
            full=["unit-test"],
            profile_checks={},
        )
        proc = self.run_cli("measure", project=project, source=source)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("python.ty", self.combined(proc))
        self.assertFalse(marker.exists())

    # -- tool drift, offline and error cases ----------------------------

    def test_tool_version_drift_is_warning_only_and_does_not_rewrite_mise(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "python"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        mise_text = '[tools]\ntask = "3.50.0"\nruff = "0.17.8"\nlefthook = "2.3.3"\nextra = "1.0"\n'
        (project / "mise.toml").write_text(mise_text, encoding="utf-8")

        proc = self.run_cli("check", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertIn("TOOL_DRIFT task: project 3.50.0 canonical 3.55.0", proc.stdout)
        self.assertNotIn("TOOL_DRIFT ruff", proc.stdout)
        self.assertNotIn("TOOL_DRIFT lefthook", proc.stdout)
        self.assertEqual((project / "mise.toml").read_text(encoding="utf-8"), mise_text)

    def test_tool_version_drift_accepts_exact_table_pins_without_rewriting_mise(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "python"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        mise_text = (
            "[tools]\n"
            'task = { version = "3.50.0", postinstall = "echo fixture" }\n'
            'ruff = { version = "0.17.8" }\n'
            'lefthook = { version = "2.3.3" }\n'
            'mise = { version = "2026.12.11" }\n'
            '"aqua:rhysd/actionlint" = { version = "1.7.11" }\n'
            'extra = { version = "1.0" }\n'
        )
        (project / "mise.toml").write_text(mise_text, encoding="utf-8")

        proc = self.run_cli("check", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertIn("TOOL_DRIFT task: project 3.50.0 canonical 3.55.0", proc.stdout)
        self.assertIn(
            "TOOL_DRIFT aqua:rhysd/actionlint: project 1.7.11 canonical 1.7.12",
            proc.stdout,
        )
        self.assertNotIn("TOOL_DRIFT ruff", proc.stdout)
        self.assertNotIn("TOOL_DRIFT lefthook", proc.stdout)
        self.assertNotIn("TOOL_DRIFT mise", proc.stdout)
        self.assertNotIn("TOOL_AMBIGUOUS", proc.stdout)
        self.assertEqual((project / "mise.toml").read_text(encoding="utf-8"), mise_text)

    def test_ambiguous_tool_pins_warn_separately_without_echoing_values(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core", "python"]))
        self.assertEqual(self.run_cli("sync", project=project, source=source).returncode, 0)
        mise_text = (
            "[tools]\n"
            'task = { version = ">=3.50.0 <4" }\n'
            'node = "latest"\n'
            'ruff = ["0.17.8", "secret-ruff-value"]\n'
            'lefthook = { postinstall = "secret-hook-value" }\n'
            'mise = "2026.12"\n'
            '"aqua:rhysd/actionlint" = { version = "latest" }\n'
            'shfmt = ""\n'
            'tombi = """3.15.\n0"""\n'
            'go = "\uff11.27.5"\n'
        )
        (project / "mise.toml").write_text(mise_text, encoding="utf-8")

        proc = self.run_cli("check", project=project, source=source)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        for tool in (
            "task",
            "node",
            "ruff",
            "lefthook",
            "mise",
            "aqua:rhysd/actionlint",
            "shfmt",
            "tombi",
            "go",
        ):
            self.assertIn(
                f"TOOL_AMBIGUOUS {tool}: project pin has no single exact version", proc.stdout
            )
        self.assertNotIn("TOOL_DRIFT", proc.stdout)
        for value in (
            ">=3.50.0 <4",
            "latest",
            "3.50.0",
            "3.55.0",
            "0.17.8",
            "2026.12",
            "2026.12.11",
            "secret-ruff-value",
            "secret-hook-value",
            "3.15.",
            "\uff11.27.5",
        ):
            self.assertNotIn(value, proc.stdout)
        self.assertEqual((project / "mise.toml").read_text(encoding="utf-8"), mise_text)

    def test_taskfile_braces_preserved_and_sync_check_are_offline(self) -> None:
        source = self.make_source()
        project = self.make_project(self.make_config(source, profiles=["core"]))
        offline_env = {
            "http_proxy": "http://127.0.0.1:9",
            "https_proxy": "http://127.0.0.1:9",
            "HTTP_PROXY": "http://127.0.0.1:9",
            "HTTPS_PROXY": "http://127.0.0.1:9",
            "ALL_PROXY": "http://127.0.0.1:9",
            "NO_PROXY": "",
        }
        proc = self.run_cli("sync", project=project, source=source, env=offline_env)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        taskfile = self.tasks(project)
        self.assertIn("{{.ROOT_DIR}}", taskfile)
        self.assertNotIn(".devbase/taskfile.yml", proc.stdout)
        check = self.run_cli("check", project=project, source=source, env=offline_env)
        self.assertEqual(check.returncode, 0, self.combined(check))

    def test_unknown_placeholder_is_rejected_before_writes(self) -> None:
        source = self.make_source()
        (source / "stacks/core/files/.editorconfig.tmpl").write_text(
            "root = true\n@@MYSTERY@@\n", encoding="utf-8"
        )
        project = self.make_project(self.make_config(source, profiles=["core"]))
        proc = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("@@MYSTERY@@", self.combined(proc))
        self.assertFalse((project / ".editorconfig").exists())
        self.assertFalse((project / ".devbase/devbase.py").exists())
        self.assertFalse((project / ".devbase/manifest.json").exists())

    def test_missing_config_is_an_error(self) -> None:
        source = self.make_source()
        project = self.base / "no-config"
        project.mkdir()
        sync = self.run_cli("sync", project=project, source=source)
        self.assertNotEqual(sync.returncode, 0)
        self.assertIn("config", self.combined(sync).lower())
        check = self.run_cli("check", project=project, source=source)
        self.assertNotEqual(check.returncode, 0)
        self.assertEqual(list(project.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
