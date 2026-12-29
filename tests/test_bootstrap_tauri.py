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
import unittest
from pathlib import Path

from scripts import devbase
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
    "lefthook.yml",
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
    "lefthook.yml",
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
    "core.lefthook-validate": "lefthook-validate",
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
    "lefthook-validate",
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
    "lefthook-validate",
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


def assert_no_stale_contracts(test: unittest.TestCase, text: str, where: str) -> None:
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


class TauriTemplateStaticTests(unittest.TestCase):
    def test_template_tree_is_complete_non_empty_and_agent_free(self) -> None:
        self.assertTrue(TEMPLATE_DIR.is_dir(), f"missing template tree: {TEMPLATE_DIR}")
        actual = {
            path.relative_to(TEMPLATE_DIR).as_posix()
            for path in TEMPLATE_DIR.rglob("*")
            if path.is_file()
        }
        self.assertEqual(actual, TEMPLATE_FILES)
        self.assertNotIn("AGENTS.md", actual)
        self.assertFalse(
            (REPO / "templates" / "agents" / "tauri-rust-gui.md").exists(),
            "template must inherit the Rust agent without a dedicated Tauri agent file",
        )
        metadata = tomllib.loads((TEMPLATE_DIR / ".bootstrap.toml").read_text(encoding="utf-8"))
        self.assertEqual(metadata, {"schema_version": 1, "agent": "rust"})
        for relative in sorted(TEMPLATE_FILES):
            path = TEMPLATE_DIR / relative
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.strip(), f"empty template file: {path}")
            self.assertFalse(path.is_symlink(), f"template file is a symlink: {path}")
            self.assertNotIn("rune", path.name.lower(), f"Rune implementation file: {path}")

    def test_placeholders_secrets_and_stale_contracts_are_absent(self) -> None:
        for path in sorted(TEMPLATE_DIR.rglob("*")):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            for token in PLACEHOLDER_RE.findall(text):
                self.assertIn(
                    token,
                    ALLOWED_PLACEHOLDERS,
                    f"unknown placeholder {token} in {path.relative_to(REPO)}",
                )
            assert_no_secrets(self, path, text)
            assert_no_stale_contracts(self, text, str(path))
            if path.relative_to(TEMPLATE_DIR).as_posix() == "README.md.tmpl":
                continue
            lowered = text.lower()
            self.assertNotIn("rune", lowered, f"Rune implementation reference in {path}")
            self.assertNotIn("electron", lowered, f"Electron reference in {path}")
            self.assertNotIn("vitepress", lowered, f"VitePress reference in {path}")

    def test_icons_directory_contains_only_generation_readme(self) -> None:
        icons = TEMPLATE_DIR / "src-tauri" / "icons"
        self.assertEqual(sorted(path.name for path in icons.iterdir()), ["README.md"])
        for path in TEMPLATE_DIR.rglob("*"):
            if not path.is_file():
                continue
            self.assertNotIn(path.suffix.lower(), (".png", ".ico", ".icns", ".jpg", ".jpeg"))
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
            self.assertIn(needle, icon_note)
        for forbidden in ("bun.lock", "bun.lockb"):
            self.assertFalse((TEMPLATE_DIR / forbidden).exists())

    def test_json_toml_and_yaml_templates_parse(self) -> None:
        for relative in (
            "package.json.tmpl",
            "package-lock.json",
            "tsconfig.json.tmpl",
            "src-tauri/tauri.conf.json.tmpl",
            "src-tauri/capabilities/default.json",
        ):
            with self.subTest(json=relative):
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
            with self.subTest(toml=relative):
                tomllib.loads((TEMPLATE_DIR / relative).read_text(encoding="utf-8"))
        assert_yaml_structure(
            self,
            TEMPLATE_DIR / "taskfile.yml.tmpl",
            ("version", "includes", "tasks"),
        )

    def test_mise_pins_match_canonical_without_bun_electron_or_vitepress(self) -> None:
        raw_mise_text = (TEMPLATE_DIR / "mise.toml.tmpl").read_text(encoding="utf-8")
        raw_mise = tomllib.loads(raw_mise_text)
        self.assertEqual(raw_mise["tools"], EXPECTED_TOOLS)
        canonical = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))
        for tool, version in EXPECTED_TOOLS.items():
            self.assertEqual(canonical["tools"][tool], version, f"canonical pin drift for {tool}")
        profile_tool_names = {
            tool for tools in canonical["profile_tools"].values() for tool in tools
        }
        self.assertNotIn("npm:@tauri-apps/cli", profile_tool_names)
        lowered = raw_mise_text.lower()
        for forbidden in ("bun", "electron", "vitepress"):
            self.assertNotIn(forbidden, lowered)
            self.assertFalse(
                any(forbidden in str(tool).lower() for tool in raw_mise["tools"]),
                f"{forbidden} pin present",
            )


class TauriTemplateRenderTests(unittest.TestCase):
    def test_render_is_deterministic_offline_with_no_placeholders_or_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            listed = run_command([sys.executable, str(BOOTSTRAP_SCRIPT), "list"], REPO)
            self.assertEqual(listed.returncode, 0, combined(listed))
            self.assertIn("tauri-rust-gui", listed.stdout.splitlines())
            self.assertNotIn("_common", listed.stdout.splitlines())

            first = root / "first"
            second = root / "second"
            proc_one = render_tauri(first)
            proc_two = render_tauri(second)
            self.assertEqual(proc_one.returncode, 0, combined(proc_one))
            self.assertEqual(proc_two.returncode, 0, combined(proc_two))
            self.assertEqual(snapshot_tree(first), snapshot_tree(second))

            rendered_paths = set(snapshot_tree(first))
            self.assertEqual(rendered_paths, EXPECTED_RENDERED_FILES)
            self.assertFalse(any(path.endswith(".tmpl") for path in rendered_paths))
            self.assertNotIn("AGENTS.md.tmpl", rendered_paths)
            self.assertNotIn(".bootstrap.toml", rendered_paths)
            self.assertNotIn(".devbase/manifest.json", rendered_paths)
            for forbidden in ("bun.lock", "bun.lockb"):
                self.assertFalse((first / forbidden).exists())
            self.assertFalse((first / "node_modules").exists())
            self.assertFalse((first / "target").exists())

            for relative in sorted(rendered_paths):
                path = first / relative
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("@@", text, f"unresolved placeholder in {path}")
                assert_no_secrets(self, path, text)
                assert_no_stale_contracts(self, text, str(path))
                if relative == "README.md" or relative.startswith("docs/"):
                    continue
                lowered = text.lower()
                self.assertNotIn("rune", lowered, f"Rune implementation reference in {relative}")
                self.assertNotIn("electron", lowered, f"Electron reference in {relative}")
                self.assertNotIn("vitepress", lowered, f"VitePress reference in {relative}")

            self.assertIn(
                "Tauri 2 is the default Rust GUI stack",
                (first / "README.md").read_text(encoding="utf-8"),
            )
            self.assertIn(
                "Copyright (c) 2026 Sample Holder",
                (first / "README.md").read_text(encoding="utf-8"),
            )
            self.assertIn(
                "Rune is a future stack to revisit later", (first / "README.md").read_text()
            )

    def test_package_json_lockfile_and_frontend_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            proc = render_tauri(project)
            self.assertEqual(proc.returncode, 0, combined(proc))

            package_raw = (project / "package.json").read_text(encoding="utf-8")
            package = json.loads(package_raw)
            self.assertEqual(package["name"], "sample-project")
            self.assertEqual(package["version"], "0.1.0")
            self.assertIs(package["private"], True)
            self.assertEqual(package["type"], "module")
            self.assertEqual(package["engines"], {"node": "26.15.1", "npm": ">=10.0.0 <12"})
            self.assertEqual(package["scripts"], EXPECTED_SCRIPTS)
            self.assertEqual(package["devDependencies"], EXPECTED_DEV_DEPENDENCIES)
            self.assertNotIn("dependencies", package)
            self.assertNotIn("bun", package_raw.lower())
            self.assertNotIn("electron", package_raw.lower())
            self.assertNotIn("vitepress", package_raw.lower())
            canonical = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))["tools"]
            self.assertEqual(
                package["devDependencies"]["@tauri-apps/cli"],
                canonical["npm:@tauri-apps/cli"],
            )
            self.assertEqual(package["devDependencies"]["oxfmt"], canonical["npm:oxfmt"])
            self.assertEqual(package["devDependencies"]["oxlint"], canonical["npm:oxlint"])
            self.assertEqual(package["devDependencies"]["typescript"], canonical["npm:typescript"])
            self.assertEqual(package["devDependencies"]["vitest"], canonical["npm:vitest"])
            self.assertEqual(package["engines"]["node"], canonical["node"])

            lock = json.loads((project / "package-lock.json").read_text(encoding="utf-8"))
            self.assertEqual(lock["lockfileVersion"], 3)
            self.assertEqual(lock["name"], "sample-project")
            self.assertEqual(lock["version"], "0.1.0")
            root_package = lock["packages"][""]
            self.assertEqual(root_package["name"], "sample-project")
            self.assertEqual(root_package["version"], "0.1.0")
            self.assertEqual(root_package["devDependencies"], EXPECTED_DEV_DEPENDENCIES)
            self.assertNotIn("overrides", package)
            self.assertFalse(any("node_modules/lightningcss" in key for key in lock["packages"]))
            self.assertEqual(root_package["engines"], {"node": "26.15.1", "npm": ">=10.0.0 <12"})
            for name, version in EXPECTED_DEV_DEPENDENCIES.items():
                with self.subTest(locked_package=name):
                    self.assertEqual(
                        lock["packages"][f"node_modules/{name}"]["version"],
                        version,
                    )
            lock_text = (project / "package-lock.json").read_text(encoding="utf-8").lower()
            for forbidden in ("bun", "electron", "vitepress"):
                self.assertNotIn(forbidden, lock_text)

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
                with self.subTest(tsconfig_flag=flag):
                    self.assertIs(options.get(flag), True)
            self.assertIn("DOM", options["lib"])
            self.assertIn("DOM.Iterable", options["lib"])
            self.assertEqual(options["target"], "ES2022")
            self.assertEqual(options["module"], "ESNext")
            self.assertEqual(options["moduleResolution"], "Bundler")
            self.assertIn("src/**/*.ts", tsconfig["include"])
            self.assertIn("vite.config.ts", tsconfig["include"])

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
                self.assertIn(needle, vite_config)

            index_html = (project / "index.html").read_text(encoding="utf-8")
            for needle in (
                "<title>sample-project</title>",
                "<h1>sample-project</h1>",
                'src="/src/main.ts"',
                "Tauri 2 Rust GUI starter",
            ):
                self.assertIn(needle, index_html)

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
                self.assertIn(needle, main_ts)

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
                self.assertIn(needle, test_ts)

            for relative in ("package.json", "tsconfig.json", "src/main.ts", "src/main.test.ts"):
                text = (project / relative).read_text(encoding="utf-8").lower()
                self.assertIsNone(re.search(r"\bbun\b", text), relative)
                self.assertNotIn("electron", text)
                self.assertNotIn("vitepress", text)

    def test_tauri_rust_workspace_configuration_and_capabilities(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            proc = render_tauri(project)
            self.assertEqual(proc.returncode, 0, combined(proc))

            workspace = tomllib.loads((project / "Cargo.toml").read_text(encoding="utf-8"))
            self.assertEqual(workspace["workspace"]["resolver"], "2")
            self.assertEqual(workspace["workspace"]["members"], ["src-tauri"])

            cargo_text = (project / "src-tauri" / "Cargo.toml").read_text(encoding="utf-8")
            cargo = tomllib.loads(cargo_text)
            package = cargo["package"]
            self.assertEqual(package["name"], "sample-project")
            self.assertEqual(package["version"], "0.1.0")
            self.assertEqual(package["edition"], "2021")
            self.assertEqual(str(package["rust-version"]), "1.88")
            self.assertEqual(package["license"], "MIT")
            self.assertIs(package["publish"], False)
            self.assertIn("sample-project", package["description"])
            self.assertEqual(cargo["lib"]["name"], "tauri_app_lib")
            self.assertEqual(set(cargo["lib"]["crate-type"]), {"cdylib", "rlib", "staticlib"})
            self.assertEqual(set(cargo["dependencies"]), {"tauri"})
            self.assertEqual(cargo["dependencies"]["tauri"]["version"], "2.13.1")
            self.assertEqual(set(cargo["build-dependencies"]), {"tauri-build"})
            self.assertEqual(cargo["build-dependencies"]["tauri-build"]["version"], "2.8.1")
            self.assertNotIn("rune", cargo_text.lower())
            self.assertNotIn("electron", cargo_text.lower())

            build_rs = (project / "src-tauri" / "build.rs").read_text(encoding="utf-8")
            self.assertIn("fn main()", build_rs)
            self.assertIn("tauri_build::build()", build_rs)

            main_rs = (project / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")
            self.assertIn("windows_subsystem", main_rs)
            self.assertIn("tauri_app_lib::run()", main_rs)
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
                self.assertIn(needle, lib_rs)
            self.assertGreaterEqual(lib_rs.count("#[test]"), 2)

            tauri_conf = json.loads(
                (project / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8")
            )
            self.assertEqual(tauri_conf["$schema"], "https://schema.tauri.app/config/2")
            self.assertEqual(tauri_conf["productName"], "sample-project")
            self.assertEqual(tauri_conf["version"], "0.1.0")
            self.assertIn("sample-project", tauri_conf["identifier"])
            build = tauri_conf["build"]
            self.assertEqual(build["beforeDevCommand"], "npm run dev")
            self.assertEqual(build["devUrl"], "http://127.0.0.1:1420")
            self.assertEqual(build["beforeBuildCommand"], "npm run build")
            self.assertEqual(build["frontendDist"], "../dist")
            app = tauri_conf["app"]
            self.assertIs(app["withGlobalTauri"], False)
            self.assertEqual(len(app["windows"]), 1)
            self.assertEqual(app["windows"][0]["label"], "main")
            self.assertEqual(app["windows"][0]["title"], "sample-project")
            self.assertIsNone(app["security"]["csp"])
            bundle = tauri_conf["bundle"]
            self.assertIs(bundle["active"], True)
            self.assertEqual(bundle["targets"], "all")
            self.assertEqual(bundle["icon"], EXPECTED_BUNDLE_ICONS)

            capabilities = json.loads(
                (project / "src-tauri" / "capabilities" / "default.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(capabilities["$schema"], "../gen/schemas/desktop-schema.json")
            self.assertEqual(capabilities["identifier"], "default")
            self.assertEqual(capabilities["windows"], ["main"])
            self.assertEqual(capabilities["permissions"], ["core:default"])
            self.assertTrue(capabilities["description"])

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
                self.assertIn(needle, icon_note)

    def test_config_gates_taskfile_and_mise_match_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            proc = render_tauri(project)
            self.assertEqual(proc.returncode, 0, combined(proc))

            config_raw = (project / ".devbase" / "config.toml").read_text(encoding="utf-8")
            config = tomllib.loads(config_raw)
            self.assertEqual(config["devbase"]["profiles"], ["core", "ci", "rust", "typescript"])
            self.assertEqual(config["devbase"]["components"], [])
            self.assertEqual(config["devbase"]["exclude_components"], [])
            self.assertNotIn("source", config["devbase"])
            self.assertEqual(config["devbase"]["extensions"], [])
            self.assertNotIn("spdx", config_raw.lower())
            self.assertNotIn("spdx", config["license"])
            self.assertEqual(config["license"]["copyright_holder"], "Sample Holder")
            self.assertEqual(config["license"]["copyright_year"], "2026")
            self.assertEqual(set(config["license"]), {"copyright_holder", "copyright_year"})
            self.assertEqual(config["overrides"]["exclude"], [])
            self.assertEqual(config["overrides"]["excluded_tools"], [])
            self.assertEqual(config["overrides"]["paths"], {"oxlint": [], "oxfmt": []})

            gates_raw = (project / ".devbase" / "gates.toml").read_text(encoding="utf-8")
            gates = tomllib.loads(gates_raw)
            self.assertEqual(gates["profile_checks"], EXPECTED_PROFILE_CHECKS)
            self.assertEqual(set(gates["required"]), REQUIRED_TASKS)
            self.assertEqual(set(gates["fast"]), FAST_TASKS)
            self.assertEqual(set(gates["pre-push"]), PRE_PUSH_TASKS)
            self.assertEqual(set(gates["full"]), FULL_TASKS)
            self.assertNotIn("dev:check-core-license-policy", gates["fast"])
            for tier in ("required", "pre-push", "full"):
                self.assertIn("dev:check-core-license-policy", gates[tier])
            for tier in ("required", "fast", "pre-push", "full"):
                for ci_task in ("dev:check-ci-actionlint", "dev:check-ci-zizmor"):
                    self.assertIn(ci_task, gates[tier])
            self.assertNotIn("test", gates["fast"])
            for tier in ("required", "pre-push", "full"):
                self.assertIn("test", gates[tier])
            for task_name in REQUIRED_TASKS:
                self.assertIn(task_name, gates["full"])
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(task_name, gates["full"])
            for absent in (
                "dev:check-rust-clippy",
                "dev:check-rust-nextest",
                "dev:check-rust-deny",
                "dev:check-typescript-vitest",
            ):
                self.assertNotIn(absent, gates["fast"])
            for stale in (
                "core.secrets",
                "core.vulnerabilities",
                "core/lockfile",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
            ):
                self.assertNotIn(stale, gates_raw)
                self.assertNotIn(stale, config_raw)

            mise_text = (project / "mise.toml").read_text(encoding="utf-8")
            mise = tomllib.loads(mise_text)
            self.assertEqual(mise["tools"], EXPECTED_TOOLS)
            canonical = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))["tools"]
            for tool, version in EXPECTED_TOOLS.items():
                self.assertEqual(canonical[tool], version, f"canonical pin drift for {tool}")
            self.assertNotIn("bun", mise_text.lower())
            self.assertNotIn("electron", mise_text.lower())
            self.assertNotIn("vitepress", mise_text.lower())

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
            test_block = task_block(taskfile, "test")
            self.assertIn("npm test", test_block)
            self.assertIn("cargo nextest run", test_block)
            self.assertIn("npm run tauri -- dev", task_block(taskfile, "dev"))
            self.assertIn("npm run tauri -- build", task_block(taskfile, "build"))
            self.assertEqual(
                task_calls(task_block(taskfile, "fast")),
                {
                    "devbase-check",
                    "lefthook-validate",
                    "dev:check-ci-actionlint",
                    "dev:check-ci-zizmor",
                    "dev:check-rust-rustfmt",
                    "dev:check-typescript-oxlint",
                    "dev:check-typescript-oxfmt-format",
                    "dev:check-typescript-tsc",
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
                    "dev:check-typescript-vitest",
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
                    "dev:check-typescript-vitest",
                },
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
                self.assertNotIn(absent, fast_expanded)
            full_expanded = expand_tasks(taskfile, "full")
            for task_name in REQUIRED_TASKS:
                self.assertIn(task_name, full_expanded)
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(task_name, full_expanded)
            lowered_taskfile = taskfile.lower()
            for forbidden in (
                "core.secrets",
                "core.vulnerabilities",
                "commitlint",
                "commit-msg",
                "vitepress",
                "electron",
            ):
                self.assertNotIn(forbidden, lowered_taskfile)
            self.assertIsNone(re.search(r"\bbun\b", lowered_taskfile))

            nextest = tomllib.loads((project / ".config" / "nextest.toml").read_text())
            self.assertEqual(nextest["profile"]["default"], {"fail-fast": True, "retries": 0})
            self.assertEqual(nextest["profile"]["ci"], {"fail-fast": False, "retries": 1})

            deny_bytes = (project / "deny.toml").read_bytes()
            self.assertEqual(deny_bytes, DENY_STACK_TEMPLATE.read_bytes())
            deny = tomllib.loads(deny_bytes.decode("utf-8"))
            self.assertEqual(set(deny), {"bans", "sources"})
            self.assertNotIn("licenses", deny)
            self.assertNotIn("advisories", deny)
            self.assertEqual(deny["bans"], {"multiple-versions": "warn", "wildcards": "allow"})
            self.assertEqual(
                deny["sources"],
                {
                    "unknown-registry": "deny",
                    "unknown-git": "deny",
                    "allow-registry": ["https://github.com/rust-lang/crates.io-index"],
                    "allow-git": [],
                },
            )

    def test_readme_agent_and_docs_surface_tauri_guidance_and_commit_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            proc = render_tauri(project, devbase_source="/srv/devbase-checkout")
            self.assertEqual(proc.returncode, 0, combined(proc))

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
                assert_commit_rule(self, text, path)
                assert_no_secrets(self, path, text)
                assert_no_stale_contracts(self, text, str(path))

            for line in readme.splitlines():
                self.assertLessEqual(len(line), 120, f"long README line: {line}")
            for line in agents.splitlines():
                self.assertLessEqual(len(line), 120, f"long AGENTS line: {line}")

            self.assertIn("# sample-project", readme)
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
                with self.subTest(readme_needle=needle):
                    self.assertIn(needle, readme_flat)
            for forbidden in (
                "JavaScriptCore",
                "WebKit",
                "project and bundled",
                "icon placeholder",
                "greeting command",
                "exact Cargo resolution",
            ):
                with self.subTest(forbidden_readme=forbidden):
                    self.assertNotIn(forbidden, readme)
            quick_start = readme.split("## Quick start", 1)[1].split("```bash", 1)[1]
            quick_start = quick_start.split("```", 1)[0]
            quick_lines = [line.strip() for line in quick_start.splitlines() if line.strip()]
            self.assertEqual(quick_lines[0], "task dev:setup -- --target-commit <full-sha>")
            self.assertNotIn("task dev:sync", quick_lines)
            self.assertIn("npm ci", quick_lines)
            self.assertIn("npm run tauri -- dev", quick_lines)
            self.assertNotIn("DEVBASE_SOURCE", readme)
            self.assertIn("https://github.com/kisev/devbase.git", readme_flat)

            self.assertEqual(
                [line for line in agents.splitlines() if line.startswith("# ")],
                ["# DevBase core agent rules"],
            )
            self.assertIn("# DevBase core agent rules", agents)
            self.assertIn("## Rust project agent rules", agents)
            self.assertNotIn("\n# Rust project agent rules", agents)
            self.assertNotIn("TypeScript agent rules", agents)
            self.assertNotIn("Tauri agent rules", agents)
            self.assertLess(
                agents.index("# DevBase core agent rules"),
                agents.index("## Rust project agent rules"),
            )
            core_part, rust_part = agents.split("## Rust project agent rules", 1)
            self.assertTrue(core_part.endswith("\n\n"), "agent sections need one blank line")
            self.assertTrue(rust_part.strip())
            self.assertIn("Project: `sample-project`.", agents)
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
                self.assertIn(needle, rust_part.lower(), f"Rust agent missing {needle!r}")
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

    def test_rendered_yaml_files_have_stdlib_structure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            proc = render_tauri(project)
            self.assertEqual(proc.returncode, 0, combined(proc))
            for relative, root_keys in {
                "taskfile.yml": ("version", "includes", "tasks"),
                "lefthook.yml": ("remotes",),
                ".github/workflows/ci.yml": ("name", "on", "permissions", "jobs"),
            }.items():
                path = project / relative
                with self.subTest(yaml=relative):
                    assert_yaml_structure(self, path, root_keys)


class TauriFixtureTests(unittest.TestCase):
    def test_documented_quick_start_initial_setup_runs_offline(self) -> None:
        self.assertIsNotNone(shutil.which("git"), "git must be installed for the offline fixture")
        env = offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env["XDG_CACHE_HOME"] = str(root / "cache")
            source, _commit = make_isolated_source(root, env)
            project = root / "project"
            render = render_tauri(
                project,
                script=source / "scripts" / "bootstrap.py",
                cwd=source,
                devbase_source=str(source),
            )
            self.assertEqual(render.returncode, 0, combined(render))
            readme = (project / "README.md").read_text(encoding="utf-8")
            quick_start = readme.split("## Quick start", 1)[1].split("```bash", 1)[1]
            quick_start = quick_start.split("```", 1)[0]
            lines = [line.strip() for line in quick_start.splitlines() if line.strip()]
            self.assertEqual(lines[0], "task dev:setup -- --target-commit <full-sha>")
            self.assertEqual(lines[1], "npm ci")
            subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True)
            self.assertNotIn("DEVBASE_SOURCE", readme)
            caller_before = (project / ".github/workflows/ci.yml").read_bytes()
            proc = run_command(
                [
                    sys.executable,
                    str(source / "scripts" / "devbase.py"),
                    "setup",
                    "--ref",
                    "main",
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
            self.assertEqual(proc.returncode, 0, combined(proc))
            self.assertIn(
                "task --offline dev:hook", (project / ".git/hooks/pre-commit").read_text()
            )
            for relative in (
                ".devbase/manifest.json",
                ".github/workflows/devbase-fast.yml",
                ".github/workflows/devbase-pre-push.yml",
                ".github/workflows/devbase-full.yml",
            ):
                self.assertTrue((project / relative).is_file(), f"missing {relative}")
            self.assertEqual(
                (project / ".github/workflows/ci.yml").read_bytes(),
                caller_before,
                "project-owned CI caller must stay unchanged",
            )

    def test_isolated_fixture_sync_check_gates_and_dry_run_offline(self) -> None:
        self.assertIsNotNone(shutil.which("git"), "git must be installed for the offline fixture")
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
            self.assertEqual(render.returncode, 0, combined(render))
            self.assertEqual(set(snapshot_tree(project)), EXPECTED_RENDERED_FILES)
            project_owned_before = snapshot_tree(project)
            deny_before = (project / "deny.toml").read_bytes()
            self.assertEqual(
                deny_before, (source / "stacks" / "rust" / "files" / "deny.toml.tmpl").read_bytes()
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

            expected_after = (
                EXPECTED_MANAGED_FILES | {".devbase/manifest.json"} | set(project_owned_before)
            )
            self.assertEqual(set(snapshot_tree(project)), expected_after)
            for destination in sorted(EXPECTED_MANAGED_FILES):
                self.assertTrue(
                    (project / destination).is_file(), f"missing synced file {destination}"
                )

            manifest = json.loads(
                (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
            )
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
            self.assertNotEqual(manifest["base_fingerprint"], commit)
            self.assertEqual(manifest["profiles"], ["core", "rust", "ci", "typescript"])
            self.assertEqual(manifest["components"], EXPECTED_COMPONENTS)
            self.assertEqual(set(manifest["files"]), EXPECTED_MANAGED_FILES)
            self.assertNotIn("core.secrets", manifest["components"])
            self.assertNotIn("core.vulnerabilities", manifest["components"])
            self.assertIn("ci.actionlint", manifest["components"])
            self.assertIn("ci.zizmor", manifest["components"])
            self.assertIn("ci.github", manifest["components"])
            self.assertIn(".github/workflows/devbase-fast.yml", manifest["files"])
            self.assertIn(".github/workflows/devbase-docs-site.yml", manifest["files"])
            self.assertIn(".github/actions/devbase-setup/action.yml", manifest["files"])
            self.assertNotIn(".github/workflows/ci.yml", manifest["files"])
            deny_entry = manifest["files"]["deny.toml"]
            self.assertEqual(deny_entry["source"], "stacks/rust/files/deny.toml.tmpl")
            self.assertEqual(deny_entry["tool"], "cargo-deny")
            self.assertEqual(
                deny_entry["sha256"],
                hashlib.sha256((project / "deny.toml").read_bytes()).hexdigest(),
            )
            self.assertEqual(
                manifest["files"][".oxlintrc.json"]["source"],
                "stacks/typescript/files/.oxlintrc.json.tmpl",
            )
            self.assertEqual(
                manifest["files"][".oxfmtrc.json"]["source"],
                "stacks/typescript/files/.oxfmtrc.json.tmpl",
            )
            self.assertEqual(manifest["files"]["LICENSE"]["source"], "packs/licenses/LICENSE.tmpl")

            license_text = (project / "LICENSE").read_text(encoding="utf-8")
            self.assertTrue(license_text.startswith("MIT License\n\n"))
            self.assertIn("Copyright (c) 2026 Sample Holder\n", license_text)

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
                with self.subTest(task=task_name):
                    self.assertIn(command, commands[task_name])
            for absent in (
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
                "dev:check-python-",
                "dev:check-go-",
                "dev:check-docs-",
            ):
                self.assertNotIn(absent, "\n".join(commands))

            managed_lefthook = devbase.render_hooks(source, manifest["components"])
            for needle in (
                "gitleaks protect --staged --redact --no-banner",
                "name: actionlint",
                "actionlint -no-color -shellcheck= -pyflakes=",
                "name: zizmor-workflows",
                "zizmor --offline --format plain --no-progress --color never {staged_files}",
                "name: rustfmt",
                "rustfmt --check {staged_files}",
                "name: oxlint",
                "oxlint {staged_files}",
            ):
                self.assertIn(needle, managed_lefthook)
            for absent in (
                "name: nextest",
                "name: deny",
                "name: vitest",
                "name: tsc",
                "name: oxfmt",
                "name: python-",
                "name: gofmt",
            ):
                self.assertNotIn(absent, managed_lefthook)

            oxlint = json.loads((project / ".oxlintrc.json").read_text(encoding="utf-8"))
            self.assertIn("typescript", oxlint["plugins"])
            self.assertEqual(oxlint["ignorePatterns"], [])
            oxfmt = json.loads((project / ".oxfmtrc.json").read_text(encoding="utf-8"))
            self.assertEqual(oxfmt["printWidth"], 100)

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
                    self.assertNotIn(stale, lowered, f"stale {stale!r} in {relative}")

            for relative in sorted(project.rglob("*")):
                if not path_is_file(relative):
                    continue
                text = relative.read_text(encoding="utf-8", errors="ignore")
                assert_no_secrets(self, relative, text)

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


def path_is_file(path: Path) -> bool:
    return path.is_file()


if __name__ == "__main__":
    unittest.main()
