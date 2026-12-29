"""Offline contract tests for the Tauri 2 Rust GUI bootstrap template."""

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

REPO = Path(__file__).resolve().parents[1]
BOOTSTRAP_SCRIPT = REPO / "scripts" / "bootstrap.py"
DEVBASE_SCRIPT = REPO / "scripts" / "devbase.py"
BOOTSTRAP_ROOT = REPO / "templates" / "bootstrap"
COMMON = BOOTSTRAP_ROOT / "_common"
TEMPLATE_DIR = BOOTSTRAP_ROOT / "tauri-rust-gui"
CORE_AGENT = REPO / "templates" / "agents" / "core.md"
RUST_AGENT = REPO / "templates" / "agents" / "rust.md"
DENY_STACK_TEMPLATE = REPO / "stacks" / "rust" / "files" / "deny.toml.tmpl"
CANONICAL_TOOLS = REPO / "core" / "tools.toml"

TEMPLATE_FILES = {
    ".bootstrap.toml",
    ".config/nextest.toml",
    ".devbase/config.toml.tmpl",
    ".devbase/gates.toml.tmpl",
    ".gitignore",
    "Cargo.toml",
    "README.md.tmpl",
    "deny.toml",
    "index.html.tmpl",
    "mise.toml.tmpl",
    "package-lock.json",
    "package.json.tmpl",
    "src-tauri/Cargo.toml",
    "src-tauri/build.rs",
    "src-tauri/capabilities/default.json",
    "src-tauri/icons/README.md",
    "src-tauri/src/lib.rs",
    "src-tauri/src/main.rs",
    "src-tauri/tauri.conf.json.tmpl",
    "src/main.test.ts.tmpl",
    "src/main.ts.tmpl",
    "taskfile.yml.tmpl",
    "tsconfig.json.tmpl",
    "vite.config.ts.tmpl",
}
COMMON_DESTINATIONS = {
    ".devbase/config.toml",
    ".devbase/gates.toml",
    ".github/workflows/ci.yml",
    "AGENTS.md",
    "CHANGELOG.md",
    "changelog/en.md",
    "changelog/ru.md",
    "docs/en/README.md",
    "docs/ru/README.md",
    "mise.toml",
    "taskfile.yml",
}
TEMPLATE_DESTINATIONS = {
    ".config/nextest.toml",
    ".devbase/config.toml",
    ".devbase/gates.toml",
    ".gitignore",
    "Cargo.toml",
    "README.md",
    "deny.toml",
    "index.html",
    "mise.toml",
    "package-lock.json",
    "package.json",
    "src-tauri/Cargo.toml",
    "src-tauri/build.rs",
    "src-tauri/capabilities/default.json",
    "src-tauri/icons/README.md",
    "src-tauri/src/lib.rs",
    "src-tauri/src/main.rs",
    "src-tauri/tauri.conf.json",
    "src/main.test.ts",
    "src/main.ts",
    "taskfile.yml",
    "tsconfig.json",
    "vite.config.ts",
}
EXPECTED_RENDERED_FILES = COMMON_DESTINATIONS | TEMPLATE_DESTINATIONS
PROJECT_OWNED_PATHS = EXPECTED_RENDERED_FILES - {
    ".github/workflows/ci.yml",
    "AGENTS.md",
    "docs/en/README.md",
    "docs/ru/README.md",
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
    "node": "26.15.1",
    "rust": "1.100.1",
    "cargo-nextest": "0.9.154",
    "cargo-deny": "0.22.3",
    "npm:oxlint": "1.99.0",
    "npm:oxfmt": "0.84.0",
    "npm:typescript": "7.1.2",
    "npm:vitest": "5.1.2",
    "npm:@tauri-apps/cli": "2.13.1",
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
    "typescript.oxlint": "dev:check-typescript-oxlint",
    "typescript.oxfmt-format": "dev:check-typescript-oxfmt-format",
    "typescript.tsc": "dev:check-typescript-tsc",
    "typescript.vitest": "dev:check-typescript-vitest",
}
REQUIRED_TASKS = {
    "devbase-check",
    "prek-validate",
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    "test",
    "dev:check-core-license-policy",
    "dev:check-rust-rustfmt",
    "dev:check-rust-clippy",
    "dev:check-rust-nextest",
    "dev:check-rust-deny",
    "dev:check-typescript-oxlint",
    "dev:check-typescript-oxfmt-format",
    "dev:check-typescript-tsc",
    "dev:check-typescript-vitest",
}
FAST_TASKS = {
    "devbase-check",
    "prek-validate",
    "dev:check-ci-actionlint",
    "dev:check-ci-zizmor",
    "dev:check-rust-rustfmt",
    "dev:check-typescript-oxlint",
    "dev:check-typescript-oxfmt-format",
    "dev:check-typescript-tsc",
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
    "rustfmt.toml",
    "clippy.toml",
    "deny.toml",
    ".oxlintrc.json",
    ".oxfmtrc.json",
}
EXPECTED_DEV_DEPENDENCIES = {
    "@tauri-apps/cli": "2.13.1",
    "oxfmt": "0.84.0",
    "oxlint": "1.99.0",
    "typescript": "7.1.2",
    "vite": "7.3.8",
    "vitest": "5.1.2",
}
EXPECTED_SCRIPTS = {
    "dev": "vite",
    "build": "tsc --noEmit && vite build",
    "preview": "vite preview",
    "lint": "oxlint .",
    "format": "oxfmt .",
    "format:check": "oxfmt --check .",
    "typecheck": "tsc --noEmit",
    "test": "vitest run",
    "check": "npm run lint && npm run format:check && npm run typecheck && npm test",
    "tauri": "tauri",
}
EXPECTED_BUNDLE_ICONS = [
    "icons/32x32.png",
    "icons/128x128.png",
    "icons/128x128@2x.png",
    "icons/icon.icns",
    "icons/icon.ico",
]
BASE_SOURCE_URL = "https://github.com/kisev/devbase.git"
FULL_COMMIT_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
ALLOWED_PLACEHOLDERS = {
    "@@PROJECT_NAME@@",
    "@@DEVBASE_TASKFILE_SHA256@@",
    "@@COPYRIGHT_HOLDER@@",
    "@@COPYRIGHT_YEAR@@",
}
PLACEHOLDER_RE = re.compile(r"@@[^@\r\n]*@@")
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
        "tauri-rust-gui",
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


def render_tauri(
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


def assert_no_stale_contracts(text: str, where: str) -> None:
    lowered = text.lower()
    for stale in (
        "core.secrets",
        "core.vulnerabilities",
        "dev:check-core-secrets",
        "dev:check-core-vulnerabilities",
        "spdx",
        "devbase.py licenses",
        "core/license-policy.toml",
        "schema_version = 2",
    ):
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
        "stacks/typescript",
        "packs/licenses",
        "templates/hooks",
    ):
        shutil.copytree(
            REPO / relative,
            source / relative,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    shutil.copytree(COMMON, source / "templates" / "bootstrap" / "_common")
    shutil.copytree(TEMPLATE_DIR, source / "templates" / "bootstrap" / "tauri-rust-gui")
    shutil.copytree(REPO / "templates" / "agents", source / "templates" / "agents")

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


class TestTauriTemplateStatic:
    def test_template_tree_is_complete_non_empty_and_agent_free(self) -> None:
        assert TEMPLATE_DIR.is_dir(), f"missing template tree: {TEMPLATE_DIR}"
        actual = {
            path.relative_to(TEMPLATE_DIR).as_posix()
            for path in TEMPLATE_DIR.rglob("*")
            if path.is_file()
        }
        assert actual == TEMPLATE_FILES
        assert "AGENTS.md" not in actual
        assert not (REPO / "templates" / "agents" / "tauri-rust-gui.md").exists(), (
            "template must inherit the Rust agent without a dedicated Tauri agent file"
        )
        metadata = tomllib.loads((TEMPLATE_DIR / ".bootstrap.toml").read_text(encoding="utf-8"))
        assert metadata == {"schema_version": 1, "agent": "rust"}
        for relative in sorted(TEMPLATE_FILES):
            path = TEMPLATE_DIR / relative
            text = path.read_text(encoding="utf-8")
            assert text.strip(), f"empty template file: {path}"
            assert not path.is_symlink(), f"template file is a symlink: {path}"
            assert "rune" not in path.name.lower(), f"Rune implementation file: {path}"

    def test_placeholders_secrets_and_stale_contracts_are_absent(self) -> None:
        for path in sorted(TEMPLATE_DIR.rglob("*")):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            for token in PLACEHOLDER_RE.findall(text):
                assert token in ALLOWED_PLACEHOLDERS, (
                    f"unknown placeholder {token} in {path.relative_to(REPO)}"
                )
            assert_no_secrets(path, text)
            assert_no_stale_contracts(text, str(path))
            if path.relative_to(TEMPLATE_DIR).as_posix() == "README.md.tmpl":
                continue
            lowered = text.lower()
            assert "rune" not in lowered, f"Rune implementation reference in {path}"
            assert "electron" not in lowered, f"Electron reference in {path}"
            assert "vitepress" not in lowered, f"VitePress reference in {path}"

    def test_icons_directory_contains_only_generation_readme(self) -> None:
        icons = TEMPLATE_DIR / "src-tauri" / "icons"
        assert sorted(path.name for path in icons.iterdir()) == ["README.md"]
        for path in TEMPLATE_DIR.rglob("*"):
            if not path.is_file():
                continue
            assert path.suffix.lower() not in ((".png", ".ico", ".icns", ".jpg", ".jpeg"))
        icon_note = (icons / "README.md").read_text(encoding="utf-8")
        for needle in (
            "tauri -- icon",
            "32x32.png",
            "128x128.png",
            "128x128@2x.png",
            "icon.icns",
            "icon.ico",
            "square source PNG",
            "environment variables",
            "secrets",
            "never place secrets",
        ):
            assert needle in icon_note
        for forbidden in ("bun.lock", "bun.lockb"):
            assert not (TEMPLATE_DIR / forbidden).exists()

    def test_json_toml_and_yaml_templates_parse(self, subtests) -> None:
        for relative in (
            "package.json.tmpl",
            "package-lock.json",
            "tsconfig.json.tmpl",
            "src-tauri/tauri.conf.json.tmpl",
            "src-tauri/capabilities/default.json",
        ):
            with subtests.test(json=relative):
                json.loads((TEMPLATE_DIR / relative).read_text(encoding="utf-8"))
        for relative in (
            ".bootstrap.toml",
            ".config/nextest.toml",
            ".devbase/config.toml.tmpl",
            ".devbase/gates.toml.tmpl",
            "Cargo.toml",
            "deny.toml",
            "mise.toml.tmpl",
            "src-tauri/Cargo.toml",
        ):
            with subtests.test(toml=relative):
                tomllib.loads((TEMPLATE_DIR / relative).read_text(encoding="utf-8"))
        assert_yaml_structure(
            TEMPLATE_DIR / "taskfile.yml.tmpl",
            ("version", "includes", "tasks"),
        )

    def test_mise_pins_match_canonical_without_bun_electron_or_vitepress(self) -> None:
        raw_mise_text = (TEMPLATE_DIR / "mise.toml.tmpl").read_text(encoding="utf-8")
        raw_mise = tomllib.loads(raw_mise_text)
        assert raw_mise["tools"] == EXPECTED_TOOLS
        canonical = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))
        for tool, version in EXPECTED_TOOLS.items():
            assert canonical["tools"][tool] == version, f"canonical pin drift for {tool}"
        profile_tool_names = {
            tool for tools in canonical["profile_tools"].values() for tool in tools
        }
        assert "npm:@tauri-apps/cli" not in profile_tool_names
        lowered = raw_mise_text.lower()
        for forbidden in ("bun", "electron", "vitepress"):
            assert forbidden not in lowered
            assert not any(forbidden in str(tool).lower() for tool in raw_mise["tools"]), (
                f"{forbidden} pin present"
            )


class TestTauriTemplateRender:
    def test_render_is_deterministic_offline_with_no_placeholders_or_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            listed = run_command([sys.executable, str(BOOTSTRAP_SCRIPT), "list"], REPO)
            assert listed.returncode == 0, combined(listed)
            assert "tauri-rust-gui" in listed.stdout.splitlines()
            assert "_common" not in listed.stdout.splitlines()

            first = root / "first"
            second = root / "second"
            proc_one = render_tauri(first)
            proc_two = render_tauri(second)
            assert proc_one.returncode == 0, combined(proc_one)
            assert proc_two.returncode == 0, combined(proc_two)
            assert snapshot_tree(first) == snapshot_tree(second)

            rendered_paths = set(snapshot_tree(first))
            assert rendered_paths == EXPECTED_RENDERED_FILES
            assert not any(path.endswith(".tmpl") for path in rendered_paths)
            assert "AGENTS.md.tmpl" not in rendered_paths
            assert ".bootstrap.toml" not in rendered_paths
            assert ".devbase/manifest.json" not in rendered_paths
            for forbidden in ("bun.lock", "bun.lockb"):
                assert not (first / forbidden).exists()
            assert not (first / "node_modules").exists()
            assert not (first / "target").exists()

            for relative in sorted(rendered_paths):
                path = first / relative
                text = path.read_text(encoding="utf-8")
                assert "@@" not in text, f"unresolved placeholder in {path}"
                assert_no_secrets(path, text)
                assert_no_stale_contracts(text, str(path))
                if relative == "README.md" or relative.startswith("docs/"):
                    continue
                lowered = text.lower()
                assert "rune" not in lowered, f"Rune implementation reference in {relative}"
                assert "electron" not in lowered, f"Electron reference in {relative}"
                assert "vitepress" not in lowered, f"VitePress reference in {relative}"

            assert "Tauri 2 is the default Rust GUI stack" in (first / "README.md").read_text(
                encoding="utf-8"
            )
            assert "Copyright (c) 2026 Sample Holder" in (first / "README.md").read_text(
                encoding="utf-8"
            )
            assert "Rune is a future stack to revisit later" in (first / "README.md").read_text()

    def test_package_json_lockfile_and_frontend_contract(self, subtests) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            proc = render_tauri(project)
            assert proc.returncode == 0, combined(proc)

            package_raw = (project / "package.json").read_text(encoding="utf-8")
            package = json.loads(package_raw)
            assert package["name"] == "sample-project"
            assert package["version"] == "0.1.0"
            assert package["private"] is True
            assert package["type"] == "module"
            assert package["engines"] == {"node": "26.15.1", "npm": ">=10.0.0 <12"}
            assert package["scripts"] == EXPECTED_SCRIPTS
            assert package["devDependencies"] == EXPECTED_DEV_DEPENDENCIES
            assert "dependencies" not in package
            assert "bun" not in package_raw.lower()
            assert "electron" not in package_raw.lower()
            assert "vitepress" not in package_raw.lower()
            canonical = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))["tools"]
            assert package["devDependencies"]["@tauri-apps/cli"] == canonical["npm:@tauri-apps/cli"]
            assert package["devDependencies"]["oxfmt"] == canonical["npm:oxfmt"]
            assert package["devDependencies"]["oxlint"] == canonical["npm:oxlint"]
            assert package["devDependencies"]["typescript"] == canonical["npm:typescript"]
            assert package["devDependencies"]["vitest"] == canonical["npm:vitest"]
            assert package["engines"]["node"] == canonical["node"]

            lock = json.loads((project / "package-lock.json").read_text(encoding="utf-8"))
            assert lock["lockfileVersion"] == 3
            assert lock["name"] == "sample-project"
            assert lock["version"] == "0.1.0"
            root_package = lock["packages"][""]
            assert root_package["name"] == "sample-project"
            assert root_package["version"] == "0.1.0"
            assert root_package["devDependencies"] == EXPECTED_DEV_DEPENDENCIES
            assert "overrides" not in package
            assert not any("node_modules/lightningcss" in key for key in lock["packages"])
            assert root_package["engines"] == {"node": "26.15.1", "npm": ">=10.0.0 <12"}
            for name, version in EXPECTED_DEV_DEPENDENCIES.items():
                with subtests.test(locked_package=name):
                    assert lock["packages"][f"node_modules/{name}"]["version"] == version
            lock_text = (project / "package-lock.json").read_text(encoding="utf-8").lower()
            for forbidden in ("bun", "electron", "vitepress"):
                assert forbidden not in lock_text

            tsconfig = json.loads((project / "tsconfig.json").read_text(encoding="utf-8"))
            options = tsconfig["compilerOptions"]
            for flag in (
                "strict",
                "noEmit",
                "noUncheckedIndexedAccess",
                "exactOptionalPropertyTypes",
                "isolatedModules",
                "verbatimModuleSyntax",
            ):
                with subtests.test(tsconfig_flag=flag):
                    assert options.get(flag) is True
            assert "DOM" in options["lib"]
            assert "DOM.Iterable" in options["lib"]
            assert options["target"] == "ES2022"
            assert options["module"] == "ESNext"
            assert options["moduleResolution"] == "Bundler"
            assert "src/**/*.ts" in tsconfig["include"]
            assert "vite.config.ts" in tsconfig["include"]

            vite_config = (project / "vite.config.ts").read_text(encoding="utf-8")
            for needle in (
                'from "vite"',
                "defineConfig",
                "clearScreen: false",
                'host: "127.0.0.1"',
                "port: 1420",
                "strictPort: true",
                'target: "es2022"',
                'outDir: "dist"',
                "emptyOutDir: true",
            ):
                assert needle in vite_config

            index_html = (project / "index.html").read_text(encoding="utf-8")
            for needle in (
                "<title>sample-project</title>",
                "<h1>sample-project</h1>",
                'src="/src/main.ts"',
                "Tauri 2 Rust GUI starter",
            ):
                assert needle in index_html

            main_ts = (project / "src/main.ts").read_text(encoding="utf-8")
            for needle in (
                "export function greeting(name: string): string",
                "from sample-project!",
                'document.querySelector<HTMLElement>("#app")',
                'typeof document !== "undefined"',
                "mount();",
                'button.type = "button"',
                'button.textContent = "Greet"',
            ):
                assert needle in main_ts

            test_ts = (project / "src/main.test.ts").read_text(encoding="utf-8")
            for needle in (
                'import { describe, expect, it } from "vitest";',
                'import { greeting } from "./main";',
                'describe("sample-project frontend"',
                'greeting("   ")',
                "Hello, world from sample-project!",
                'greeting("DevBase")',
                "Hello, DevBase from sample-project!",
                "expect(",
            ):
                assert needle in test_ts

            for relative in ("package.json", "tsconfig.json", "src/main.ts", "src/main.test.ts"):
                text = (project / relative).read_text(encoding="utf-8").lower()
                assert re.search(r"\bbun\b", text) is None, relative
                assert "electron" not in text
                assert "vitepress" not in text

    def test_tauri_rust_workspace_configuration_and_capabilities(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            proc = render_tauri(project)
            assert proc.returncode == 0, combined(proc)

            workspace = tomllib.loads((project / "Cargo.toml").read_text(encoding="utf-8"))
            assert workspace["workspace"]["resolver"] == "2"
            assert workspace["workspace"]["members"] == ["src-tauri"]

            cargo_text = (project / "src-tauri" / "Cargo.toml").read_text(encoding="utf-8")
            cargo = tomllib.loads(cargo_text)
            package = cargo["package"]
            assert package["name"] == "sample-project"
            assert package["version"] == "0.1.0"
            assert package["edition"] == "2021"
            assert str(package["rust-version"]) == "1.88"
            assert package["license"] == "MIT"
            assert package["publish"] is False
            assert "sample-project" in package["description"]
            assert cargo["lib"]["name"] == "tauri_app_lib"
            assert set(cargo["lib"]["crate-type"]) == {"cdylib", "rlib", "staticlib"}
            assert set(cargo["dependencies"]) == {"tauri"}
            assert cargo["dependencies"]["tauri"]["version"] == "2.13.1"
            assert set(cargo["build-dependencies"]) == {"tauri-build"}
            assert cargo["build-dependencies"]["tauri-build"]["version"] == "2.8.1"
            assert "rune" not in cargo_text.lower()
            assert "electron" not in cargo_text.lower()

            build_rs = (project / "src-tauri" / "build.rs").read_text(encoding="utf-8")
            assert "fn main()" in build_rs
            assert "tauri_build::build()" in build_rs

            main_rs = (project / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")
            assert "windows_subsystem" in main_rs
            assert "tauri_app_lib::run()" in main_rs
            lib_rs = (project / "src-tauri" / "src" / "lib.rs").read_text(encoding="utf-8")
            for needle in (
                "pub fn greeting(name: &str) -> String",
                "tauri::Builder::default()",
                "tauri::generate_context!()",
                "#[cfg(test)]",
                "#[test]",
                "fn greets_named_user",
                "fn falls_back_for_blank_name",
            ):
                assert needle in lib_rs
            assert lib_rs.count("#[test]") >= 2

            tauri_conf = json.loads(
                (project / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8")
            )
            assert tauri_conf["$schema"] == "https://schema.tauri.app/config/2"
            assert tauri_conf["productName"] == "sample-project"
            assert tauri_conf["version"] == "0.1.0"
            assert "sample-project" in tauri_conf["identifier"]
            build = tauri_conf["build"]
            assert build["beforeDevCommand"] == "npm run dev"
            assert build["devUrl"] == "http://127.0.0.1:1420"
            assert build["beforeBuildCommand"] == "npm run build"
            assert build["frontendDist"] == "../dist"
            app = tauri_conf["app"]
            assert app["withGlobalTauri"] is False
            assert len(app["windows"]) == 1
            assert app["windows"][0]["label"] == "main"
            assert app["windows"][0]["title"] == "sample-project"
            assert app["security"]["csp"] is None
            bundle = tauri_conf["bundle"]
            assert bundle["active"] is True
            assert bundle["targets"] == "all"
            assert bundle["icon"] == EXPECTED_BUNDLE_ICONS

            capabilities = json.loads(
                (project / "src-tauri" / "capabilities" / "default.json").read_text(
                    encoding="utf-8"
                )
            )
            assert capabilities["$schema"] == "../gen/schemas/desktop-schema.json"
            assert capabilities["identifier"] == "default"
            assert capabilities["windows"] == ["main"]
            assert capabilities["permissions"] == ["core:default"]
            assert capabilities["description"]

            icon_note = (project / "src-tauri" / "icons" / "README.md").read_text(encoding="utf-8")
            for needle in (
                "tauri -- icon",
                "32x32.png",
                "128x128.png",
                "128x128@2x.png",
                "icon.icns",
                "icon.ico",
                "TAURI_SIGNING_PRIVATE_KEY",
                "never place secrets",
            ):
                assert needle in icon_note

    def test_config_gates_taskfile_and_mise_match_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            proc = render_tauri(project)
            assert proc.returncode == 0, combined(proc)

            config_raw = (project / ".devbase" / "config.toml").read_text(encoding="utf-8")
            config = tomllib.loads(config_raw)
            assert config["devbase"]["profiles"] == ["core", "ci", "rust", "typescript"]
            assert config["devbase"]["components"] == []
            assert config["devbase"]["exclude_components"] == []
            assert "source" not in config["devbase"]
            assert config["devbase"]["extensions"] == []
            assert "spdx" not in config_raw.lower()
            assert "spdx" not in config["license"]
            assert config["license"]["copyright_holder"] == "Sample Holder"
            assert config["license"]["copyright_year"] == "2026"
            assert set(config["license"]) == {"copyright_holder", "copyright_year"}
            assert config["overrides"]["exclude"] == []
            assert config["overrides"]["excluded_tools"] == []
            assert config["overrides"]["paths"] == {"oxlint": [], "oxfmt": []}

            gates_raw = (project / ".devbase" / "gates.toml").read_text(encoding="utf-8")
            gates = tomllib.loads(gates_raw)
            assert gates["profile_checks"] == EXPECTED_PROFILE_CHECKS
            assert set(gates["required"]) == REQUIRED_TASKS
            assert set(gates["fast"]) == FAST_TASKS
            assert set(gates["pre-push"]) == PRE_PUSH_TASKS
            assert set(gates["full"]) == FULL_TASKS
            assert "dev:check-core-license-policy" not in gates["fast"]
            for tier in ("required", "pre-push", "full"):
                assert "dev:check-core-license-policy" in gates[tier]
            for tier in ("required", "fast", "pre-push", "full"):
                for ci_task in ("dev:check-ci-actionlint", "dev:check-ci-zizmor"):
                    assert ci_task in gates[tier]
            assert "test" not in gates["fast"]
            for tier in ("required", "pre-push", "full"):
                assert "test" in gates[tier]
            for task_name in REQUIRED_TASKS:
                assert task_name in gates["full"]
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                assert task_name in gates["full"]
            for absent in (
                "dev:check-rust-clippy",
                "dev:check-rust-nextest",
                "dev:check-rust-deny",
                "dev:check-typescript-vitest",
            ):
                assert absent not in gates["fast"]
            for stale in (
                "core.secrets",
                "core.vulnerabilities",
                "core/lockfile",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
            ):
                assert stale not in gates_raw
                assert stale not in config_raw

            mise_text = (project / "mise.toml").read_text(encoding="utf-8")
            mise = tomllib.loads(mise_text)
            assert mise["tools"] == EXPECTED_TOOLS
            canonical = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))["tools"]
            for tool, version in EXPECTED_TOOLS.items():
                assert canonical[tool] == version, f"canonical pin drift for {tool}"
            assert "bun" not in mise_text.lower()
            assert "electron" not in mise_text.lower()
            assert "vitepress" not in mise_text.lower()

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
            test_block = task_block(taskfile, "test")
            assert "npm test" in test_block
            assert "cargo nextest run" in test_block
            assert "npm run tauri -- dev" in task_block(taskfile, "dev")
            assert "npm run tauri -- build" in task_block(taskfile, "build")
            assert task_calls(task_block(taskfile, "fast")) == (
                {
                    "devbase-check",
                    "prek-validate",
                    "dev:check-ci-actionlint",
                    "dev:check-ci-zizmor",
                    "dev:check-rust-rustfmt",
                    "dev:check-typescript-oxlint",
                    "dev:check-typescript-oxfmt-format",
                    "dev:check-typescript-tsc",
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
                    "dev:check-typescript-vitest",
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
                    "dev:check-typescript-vitest",
                }
            )
            fast_expanded = expand_tasks(taskfile, "fast")
            for absent in (
                "dev:check-core-license-policy",
                "test",
                "dev:check-rust-clippy",
                "dev:check-rust-nextest",
                "dev:check-rust-deny",
                "dev:check-typescript-vitest",
            ):
                assert absent not in fast_expanded
            full_expanded = expand_tasks(taskfile, "full")
            for task_name in REQUIRED_TASKS:
                assert task_name in full_expanded
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                assert task_name in full_expanded
            lowered_taskfile = taskfile.lower()
            for forbidden in (
                "core.secrets",
                "core.vulnerabilities",
                "commitlint",
                "commit-msg",
                "vitepress",
                "electron",
            ):
                assert forbidden not in lowered_taskfile
            assert re.search(r"\bbun\b", lowered_taskfile) is None

            nextest = tomllib.loads((project / ".config" / "nextest.toml").read_text())
            assert nextest["profile"]["default"] == {"fail-fast": True, "retries": 0}
            assert nextest["profile"]["ci"] == {"fail-fast": False, "retries": 1}

            deny_bytes = (project / "deny.toml").read_bytes()
            assert deny_bytes == DENY_STACK_TEMPLATE.read_bytes()
            deny = tomllib.loads(deny_bytes.decode("utf-8"))
            assert set(deny) == {"bans", "sources"}
            assert "licenses" not in deny
            assert "advisories" not in deny
            assert deny["bans"] == {"multiple-versions": "warn", "wildcards": "allow"}
            assert deny["sources"] == (
                {
                    "unknown-registry": "deny",
                    "unknown-git": "deny",
                    "allow-registry": ["https://github.com/rust-lang/crates.io-index"],
                    "allow-git": [],
                }
            )

    def test_readme_agent_and_docs_surface_tauri_guidance_and_commit_rule(self, subtests) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            proc = render_tauri(project, devbase_source="/srv/devbase-checkout")
            assert proc.returncode == 0, combined(proc)

            readme_path = project / "README.md"
            agent_path = project / "AGENTS.md"
            en_path = project / "docs" / "en" / "README.md"
            ru_path = project / "docs" / "ru" / "README.md"
            readme = readme_path.read_text(encoding="utf-8")
            agents = agent_path.read_text(encoding="utf-8")
            en = en_path.read_text(encoding="utf-8")
            ru = ru_path.read_text(encoding="utf-8")

            for path, text in (
                (readme_path, readme),
                (agent_path, agents),
                (en_path, en),
                (ru_path, ru),
            ):
                assert_commit_rule(text, path)
                assert_no_secrets(path, text)
                assert_no_stale_contracts(text, str(path))

            for line in readme.splitlines():
                assert len(line) <= 120, f"long README line: {line}"
            for line in agents.splitlines():
                assert len(line) <= 120, f"long AGENTS line: {line}"

            assert "# sample-project" in readme
            readme_flat = re.sub(r"\s+", " ", readme)
            for needle in (
                "Tauri 2 is the default Rust GUI stack",
                "Rune is a future stack to revisit later",
                "not implemented",
                "no Rune crates",
                "No Electron",
                "Node LTS `26.15.1`",
                "`npm`",
                "package-lock.json",
                "Bun is optional and user-installed only",
                "not pinned or required",
                "NOASSERTION",
                "statically linked LGPL components",
                "Tauri 2 line",
                "`@tauri-apps/cli` `2.13.1`",
                "`tauri` `2.13.1`",
                "`tauri-build` `2.8.1`",
                "Vite `7.3.8`",
                "TypeScript `7.1.2`",
                "Vitest `5.1.2`",
                "oxlint `1.99.0`",
                "oxfmt `0.84.0`",
                "Apache-2.0 OR MIT",
                "MIT",
                "main` window",
                "core:default",
                "TAURI_SIGNING_PRIVATE_KEY",
                "TAURI_SIGNING_PRIVATE_KEY_PASSWORD",
                "npm run tauri -- icon",
                "npm run tauri -- dev",
                "npm run tauri -- build",
                "cargo nextest run",
                "cargo deny --offline check bans sources",
                "core.license-policy",
                'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .',
                "advisory",
                "pre-push",
                "never in `fast`",
                "has no hook",
                "[profile_checks]",
                "task dev:sync",
                "task dev:check",
                "task full",
                "src-tauri/icons/README.md",
                "icon generation instructions",
                "third-party actions in managed workflows",
                "immutable full commit SHAs",
                "local `./`",
                "ci.actionlint",
                "ci.zizmor",
                "dev:check-ci-actionlint",
                "dev:check-ci-zizmor",
                ".bootstrap.toml",
                "templates/agents/core.md",
                "templates/agents/rust.md",
                "Conventional Commits 1.0.0",
            ):
                with subtests.test(readme_needle=needle):
                    assert needle in readme_flat
            for forbidden in (
                "JavaScriptCore",
                "WebKit",
                "project and bundled",
                "icon placeholder",
                "greeting command",
                "exact Cargo resolution",
            ):
                with subtests.test(forbidden_readme=forbidden):
                    assert forbidden not in readme
            quick_start = readme.split("## Quick start", 1)[1].split("```bash", 1)[1]
            quick_start = quick_start.split("```", 1)[0]
            quick_lines = [line.strip() for line in quick_start.splitlines() if line.strip()]
            assert quick_lines[0] == "task dev:setup -- --target-commit <full-sha>"
            assert "task dev:sync" not in quick_lines
            assert "npm ci" in quick_lines
            assert "npm run tauri -- dev" in quick_lines
            assert "DEVBASE_SOURCE" not in readme
            assert "https://github.com/kisev/devbase.git" in readme_flat

            assert [line for line in agents.splitlines() if line.startswith("# ")] == [
                "# DevBase core agent rules"
            ]
            assert "# DevBase core agent rules" in agents
            assert "## Rust project agent rules" in agents
            assert "\n# Rust project agent rules" not in agents
            assert "TypeScript agent rules" not in agents
            assert "Tauri agent rules" not in agents
            assert agents.index("# DevBase core agent rules") < agents.index(
                "## Rust project agent rules"
            )
            core_part, rust_part = agents.split("## Rust project agent rules", 1)
            assert core_part.endswith("\n\n"), "agent sections need one blank line"
            assert rust_part.strip()
            assert "Project: `sample-project`." in agents
            for needle in (
                "cargo nextest run",
                "cargo deny --offline check bans sources",
                "core.license-policy",
                "advisory",
                "profile_checks",
                "full",
                "conventional commits 1.0.0",
                "secrets",
            ):
                assert needle in rust_part.lower(), f"Rust agent missing {needle!r}"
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

    def test_rendered_yaml_files_have_stdlib_structure(self, subtests) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            proc = render_tauri(project)
            assert proc.returncode == 0, combined(proc)
            for relative, root_keys in {
                "taskfile.yml": ("version", "includes", "tasks"),
                ".github/workflows/ci.yml": ("name", "on", "permissions", "jobs"),
            }.items():
                path = project / relative
                with subtests.test(yaml=relative):
                    assert_yaml_structure(path, root_keys)


class TestTauriFixture:
    def test_documented_quick_start_initial_setup_runs_offline(self) -> None:
        assert shutil.which("git") is not None, "git must be installed for the offline fixture"
        env = offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env["XDG_CACHE_HOME"] = str(root / "cache")
            source, source_commit = make_isolated_source(root, env)
            project = root / "project"
            render = render_tauri(
                project,
                script=source / "scripts" / "bootstrap.py",
                cwd=source,
                devbase_source=str(source),
            )
            assert render.returncode == 0, combined(render)
            readme = (project / "README.md").read_text(encoding="utf-8")
            quick_start = readme.split("## Quick start", 1)[1].split("```bash", 1)[1]
            quick_start = quick_start.split("```", 1)[0]
            lines = [line.strip() for line in quick_start.splitlines() if line.strip()]
            assert lines[0] == "task dev:setup -- --target-commit <full-sha>"
            assert lines[1] == "npm ci"
            subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True)
            assert "DEVBASE_SOURCE" not in readme
            caller_before = (project / ".github/workflows/ci.yml").read_bytes()
            env.pop("CI", None)
            env.update(
                DEVBASE_SOURCE=str(source), DEVBASE_TASKFILE=str(source / "remote/taskfile.yml")
            )
            setup = run_command(
                ["task", "--offline", "dev:setup", "--", "--target-commit", source_commit],
                project,
                env,
            )
            assert setup.returncode == 0, combined(setup)
            hook = project / ".git/hooks/pre-commit"
            assert os.access(hook, os.X_OK)
            assert "prek" in hook.read_text()
            assert (project / ".pre-commit-config.yaml").is_file()
            for relative in (
                ".devbase/manifest.json",
                ".github/workflows/devbase-fast.yml",
                ".github/workflows/devbase-pre-push.yml",
                ".github/workflows/devbase-full.yml",
            ):
                assert (project / relative).is_file(), f"missing {relative}"
            assert (project / ".github/workflows/ci.yml").read_bytes() == caller_before, (
                "project-owned CI caller must stay unchanged"
            )

    def test_isolated_fixture_sync_check_gates_and_dry_run_offline(self, subtests) -> None:
        assert shutil.which("git") is not None, "git must be installed for the offline fixture"
        env = offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env["XDG_CACHE_HOME"] = str(root / "cache")
            source, commit = make_isolated_source(root, env)
            project = root / "project"
            render = render_tauri(
                project,
                script=source / "scripts" / "bootstrap.py",
                cwd=source,
                devbase_source=str(source),
            )
            assert render.returncode == 0, combined(render)
            assert set(snapshot_tree(project)) == EXPECTED_RENDERED_FILES
            project_owned_before = snapshot_tree(project)
            deny_before = (project / "deny.toml").read_bytes()
            assert (
                deny_before
                == (source / "stacks" / "rust" / "files" / "deny.toml.tmpl").read_bytes()
            )

            sync = run_command(
                [
                    sys.executable,
                    str(source / "scripts" / "devbase.py"),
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

            expected_after = (
                EXPECTED_MANAGED_FILES
                | {".devbase/manifest.json", ".pre-commit-config.yaml"}
                | set(project_owned_before)
            )
            assert set(snapshot_tree(project)) == expected_after
            for destination in sorted(EXPECTED_MANAGED_FILES):
                assert (project / destination).is_file(), f"missing synced file {destination}"

            manifest = json.loads(
                (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
            )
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
            assert manifest["base_fingerprint"] != commit
            assert manifest["profiles"] == ["core", "rust", "ci", "typescript"]
            assert manifest["components"] == EXPECTED_COMPONENTS
            assert set(manifest["files"]) == EXPECTED_MANAGED_FILES
            assert "core.secrets" not in manifest["components"]
            assert "core.vulnerabilities" not in manifest["components"]
            assert "ci.actionlint" in manifest["components"]
            assert "ci.zizmor" in manifest["components"]
            assert "ci.github" in manifest["components"]
            assert ".github/workflows/devbase-fast.yml" in manifest["files"]
            assert ".github/workflows/devbase-docs-site.yml" in manifest["files"]
            assert ".github/actions/devbase-setup/action.yml" in manifest["files"]
            assert ".github/workflows/ci.yml" not in manifest["files"]
            deny_entry = manifest["files"]["deny.toml"]
            assert deny_entry["source"] == "stacks/rust/files/deny.toml.tmpl"
            assert deny_entry["tool"] == "cargo-deny"
            assert (
                deny_entry["sha256"]
                == hashlib.sha256((project / "deny.toml").read_bytes()).hexdigest()
            )
            assert (
                manifest["files"][".oxlintrc.json"]["source"]
                == "stacks/typescript/files/.oxlintrc.json.tmpl"
            )
            assert (
                manifest["files"][".oxfmtrc.json"]["source"]
                == "stacks/typescript/files/.oxfmtrc.json.tmpl"
            )
            assert manifest["files"]["LICENSE"]["source"] == "packs/licenses/LICENSE.tmpl"

            license_text = (project / "LICENSE").read_text(encoding="utf-8")
            assert license_text.startswith("MIT License\n\n")
            assert "Copyright (c) 2026 Sample Holder\n" in license_text

            config = devbase.load_config(project / ".devbase/config.toml")
            commands = {
                check.task_name: check.command
                for check in devbase.load_profile_checks(source, None, config)
            }
            for task_name, command in (
                (
                    "dev:check-ci-actionlint",
                    "actionlint -no-color -shellcheck= -pyflakes=",
                ),
                (
                    "dev:check-ci-zizmor",
                    "zizmor --offline --format plain --no-progress --color never .github/workflows",
                ),
                ("dev:check-rust-rustfmt", "cargo fmt --all -- --check"),
                (
                    "dev:check-rust-clippy",
                    "cargo clippy --all-targets --all-features -- -D warnings",
                ),
                ("dev:check-rust-nextest", "cargo nextest run"),
                ("dev:check-rust-deny", "cargo deny --offline check bans sources"),
                ("dev:check-typescript-oxlint", "oxlint ."),
                ("dev:check-typescript-oxfmt-format", "oxfmt --check ."),
                ("dev:check-typescript-tsc", "tsc --noEmit"),
                ("dev:check-typescript-vitest", "vitest run"),
                (
                    "dev:check-core-license-policy",
                    'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .',
                ),
            ):
                with subtests.test(task=task_name):
                    assert command in commands[task_name]
            for absent in (
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
                "dev:check-python-",
                "dev:check-go-",
                "dev:check-docs-",
            ):
                assert absent not in "\n".join(commands)

            hooks = (project / ".pre-commit-config.yaml").read_text()
            for needle in (
                "gitleaks protect --staged --redact --no-banner",
                "id: actionlint",
                "actionlint -no-color -shellcheck= -pyflakes=",
                "id: zizmor-workflows",
                "zizmor --offline --format plain --no-progress --color never",
                "id: rustfmt",
                "rustfmt --check",
                "id: oxlint",
                "entry: oxlint",
            ):
                assert needle in hooks
            for absent in (
                "id: nextest",
                "id: deny",
                "id: vitest",
                "id: tsc",
                "id: oxfmt",
                "id: python-",
                "id: gofmt",
            ):
                assert absent not in hooks

            oxlint = json.loads((project / ".oxlintrc.json").read_text(encoding="utf-8"))
            assert "typescript" in oxlint["plugins"]
            assert oxlint["ignorePatterns"] == []
            oxfmt = json.loads((project / ".oxfmtrc.json").read_text(encoding="utf-8"))
            assert oxfmt["printWidth"] == 100

            for relative in (
                ".devbase/config.toml",
                ".devbase/gates.toml",
                ".devbase/manifest.json",
                "README.md",
                "AGENTS.md",
                "taskfile.yml",
                "mise.toml",
            ):
                lowered = (project / relative).read_text(encoding="utf-8").lower()
                for stale in ("core.secrets", "core.vulnerabilities", "spdx"):
                    assert stale not in lowered, f"stale {stale!r} in {relative}"

            for relative in sorted(project.rglob("*")):
                if not path_is_file(relative):
                    continue
                text = relative.read_text(encoding="utf-8", errors="ignore")
                assert_no_secrets(relative, text)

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


def path_is_file(path: Path) -> bool:
    return path.is_file()
