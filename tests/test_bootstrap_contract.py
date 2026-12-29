"""Offline contract tests for the bootstrap renderer, common skeleton and core agent."""

from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import TypedDict

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "bootstrap.py"
BOOTSTRAP_ROOT = REPO / "templates" / "bootstrap"
COMMON = BOOTSTRAP_ROOT / "_common"
CORE_AGENT = REPO / "templates" / "agents" / "core.md"

COMMON_FILES = {
    ".devbase/config.toml.tmpl",
    ".devbase/gates.toml.tmpl",
    ".github/workflows/ci.yml.tmpl",
    "CHANGELOG.md",
    "changelog/en.md",
    "changelog/ru.md",
    "docs/en/README.md",
    "docs/ru/README.md",
    "mise.toml.tmpl",
    "taskfile.yml.tmpl",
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
EXPECTED_TOOLS = {
    "task": "3.55.0",
    "aqua:j178/prek": "0.6.2",
    "python": "3.15.3",
    "gitleaks": "8.30.1",
    "trivy": "0.77.0",
    "aqua:jqlang/jq": "1.8.2",
    "aqua:rhysd/actionlint": "1.7.12",
    "aqua:zizmorcore/zizmor": "1.33.1",
}
EXPECTED_PROFILE_CHECKS = {
    "core.sync-check": "devbase-check",
    "core.prek-validate": "prek-validate",
    "core.license-policy": "dev:check-core-license-policy",
    "ci.actionlint": "dev:check-ci-actionlint",
    "ci.zizmor": "dev:check-ci-zizmor",
}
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
ZIZMOR_IGNORE = "# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support"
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


def load_bootstrap_module():
    spec = importlib.util.spec_from_file_location("bootstrap_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_minimal_source(root: Path) -> None:
    (root / "scripts").mkdir(parents=True)
    shutil.copy2(SCRIPT, root / "scripts" / "bootstrap.py")
    (root / "remote").mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO / "remote" / "taskfile.yml", root / "remote" / "taskfile.yml")
    common = root / "templates" / "bootstrap" / "_common"
    (common / ".devbase").mkdir(parents=True)
    (common / ".devbase" / "config.toml.tmpl").write_text(
        "\n".join(
            [
                "[devbase]",
                'profiles = ["core", "ci"]',
                'source = "@@DEVBASE_SOURCE@@"',
                "",
                "[license]",
                'copyright_holder = "@@COPYRIGHT_HOLDER@@"',
                'copyright_year = "@@COPYRIGHT_YEAR@@"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    (common / "all.txt.tmpl").write_text(
        "\n".join(
            [
                "project=@@PROJECT_NAME@@",
                "holder=@@COPYRIGHT_HOLDER@@",
                "year=@@COPYRIGHT_YEAR@@",
                "source=@@DEVBASE_SOURCE@@",
                "",
            ]
        ),
        encoding="utf-8",
    )
    (common / "raw.bin").write_bytes(b"\xff\xfe@@IGNORED_BINARY@@\x00")
    agents = root / "templates" / "agents"
    agents.mkdir(parents=True)
    (agents / "core.md").write_text(
        "# Core agent rules\n\nRules for `@@PROJECT_NAME@@` from `@@DEVBASE_SOURCE@@`.\n",
        encoding="utf-8",
    )
    stack = root / "templates" / "bootstrap" / "extra-stack"
    stack.mkdir(parents=True)
    (stack / "README.md.tmpl").write_text("# Extra stack for @@PROJECT_NAME@@\n", encoding="utf-8")
    (stack / "stack.txt").write_text("source=@@DEVBASE_SOURCE@@\n", encoding="utf-8")
    (agents / "extra-stack.md").write_text(
        "# Extra stack agent rules\n\n"
        "```text\n"
        "# not a heading\n"
        "```\n\n"
        "Use `@@PROJECT_NAME@@` for stack work.\n",
        encoding="utf-8",
    )


def make_actual_common_source(
    root: Path,
    *,
    template: str = "base",
    extra_files: dict[str, str | bytes] | None = None,
) -> None:
    (root / "scripts").mkdir(parents=True)
    shutil.copy2(SCRIPT, root / "scripts" / "bootstrap.py")
    (root / "remote").mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO / "remote" / "taskfile.yml", root / "remote" / "taskfile.yml")
    shutil.copytree(COMMON, root / "templates" / "bootstrap" / "_common")
    (root / "templates" / "agents").mkdir(parents=True)
    shutil.copy2(CORE_AGENT, root / "templates" / "agents" / "core.md")
    template_dir = root / "templates" / "bootstrap" / template
    template_dir.mkdir(parents=True)
    for relative, content in (extra_files or {}).items():
        path = template_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")


class RenderOverrides(TypedDict, total=False):
    project: str
    holder: str
    year: str
    devbase_source: str
    force: bool


def render_args(
    source_repo: Path,
    template: str,
    output: Path,
    *,
    project: str = "sample-project",
    holder: str = "Sample Holder",
    year: str = "2026",
    devbase_source: str | None = LONG_SOURCE,
    force: bool = False,
) -> list[str]:
    command = [
        sys.executable,
        str(source_repo / "scripts" / "bootstrap.py"),
        "render",
        template,
        "--project",
        project,
        "--holder",
        holder,
        "--year",
        year,
        "--output",
        str(output),
    ]
    if devbase_source is not None:
        command.extend(["--devbase-source", devbase_source])
    if force:
        command.append("--force")
    return command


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


def h1_headings(text: str) -> list[str]:
    headings: list[str] = []
    fence_char = ""
    fence_length = 0
    previous: str | None = None
    for line in text.splitlines():
        if fence_char:
            stripped = line.lstrip(" ")
            if (
                len(line) - len(stripped) <= 3
                and stripped.startswith(fence_char * fence_length)
                and set(stripped.rstrip()) == {fence_char}
            ):
                fence_char = ""
                fence_length = 0
            previous = None
            continue
        fence_match = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence_match is not None:
            marker = fence_match.group(1)
            fence_char = marker[0]
            fence_length = len(marker)
            previous = None
            continue
        if (
            re.match(r"^ {0,3}=+[ \t]*$", line) is not None
            and previous is not None
            and previous.strip()
            and re.match(r"^ {0,3}#(?=[ \t]|$)", previous) is None
        ):
            headings.append(previous)
            previous = None
            continue
        if re.match(r"^ {0,3}#(?=[ \t]|$)", line):
            headings.append(line)
            previous = None
        else:
            previous = line
    return headings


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


class RendererCliContractTests(unittest.TestCase):
    def test_list_discovers_templates_deterministically_without_hardcoding(self) -> None:
        script_text = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("KNOWN_TEMPLATES", script_text)
        self.assertNotIn("docs-site", script_text)
        self.assertNotIn("tauri-rust-gui", script_text)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            templates = root / "templates" / "bootstrap"
            for name in ("zeta", "alpha"):
                directory = templates / name
                directory.mkdir()
                (directory / "item.txt.tmpl").write_text("@@PROJECT_NAME@@\n", encoding="utf-8")
            hidden = templates / ".hidden"
            hidden.mkdir()
            (hidden / "item.txt.tmpl").write_text("hidden\n", encoding="utf-8")
            (templates / "not-a-directory.txt").write_text("ignored\n", encoding="utf-8")
            env = offline_env()
            first = run_command(
                [sys.executable, str(root / "scripts/bootstrap.py"), "list"], root, env
            )
            second = run_command(
                [sys.executable, str(root / "scripts/bootstrap.py"), "list"], root, env
            )
            self.assertEqual(first.returncode, 0, combined(first))
            self.assertEqual(second.returncode, 0, combined(second))
            self.assertEqual(first.stdout, second.stdout)
            self.assertEqual(
                first.stdout.splitlines(),
                ["alpha", "extra-stack", "zeta"],
            )
            self.assertNotIn("_common", first.stdout)
            self.assertNotIn(".hidden", first.stdout)

    def test_unknown_template_fails_closed_without_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            output = root / "project"
            proc = run_command(render_args(root, "does-not-exist", output), root, offline_env())
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("does-not-exist", combined(proc))
            self.assertIn("extra-stack", combined(proc))
            self.assertFalse(output.exists())

    def test_render_is_deterministic_offline_and_replaces_all_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            first = root / "first"
            second = root / "second"
            env = offline_env()
            proc_one = run_command(render_args(root, "extra-stack", first), root, env)
            proc_two = run_command(render_args(root, "extra-stack", second), root, env)
            self.assertEqual(proc_one.returncode, 0, combined(proc_one))
            self.assertEqual(proc_two.returncode, 0, combined(proc_two))
            self.assertEqual(snapshot_tree(first), snapshot_tree(second))

            rendered_paths = set(snapshot_tree(first))
            self.assertIn("all.txt", rendered_paths)
            self.assertIn("README.md", rendered_paths)
            self.assertFalse(any(path.endswith(".tmpl") for path in rendered_paths))
            self.assertEqual(
                (first / "all.txt").read_text(encoding="utf-8"),
                "\n".join(
                    [
                        "project=sample-project",
                        "holder=Sample Holder",
                        "year=2026",
                        f"source={LONG_SOURCE}",
                        "",
                    ]
                ),
            )
            self.assertEqual(
                (first / "README.md").read_text(encoding="utf-8"),
                "# Extra stack for sample-project\n",
            )
            self.assertEqual(
                (first / "stack.txt").read_text(encoding="utf-8"),
                f"source={LONG_SOURCE}\n",
            )
            self.assertEqual(
                (first / "raw.bin").read_bytes(),
                b"\xff\xfe@@IGNORED_BINARY@@\x00",
            )
            for path in sorted(first.rglob("*")):
                if not path.is_file() or path.name == "raw.bin":
                    continue
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("@@", text, f"unresolved placeholder in {path}")
            agents = (first / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(h1_headings(agents), ["# Core agent rules"])
            self.assertIn("## Extra stack agent rules", agents)
            self.assertNotIn("\n# Extra stack agent rules", agents)
            self.assertIn("Rules for `sample-project` from", agents)
            self.assertIn(f"Rules for `sample-project` from `{LONG_SOURCE}`.", agents)
            self.assertLess(
                agents.index("# Core agent rules"),
                agents.index("## Extra stack agent rules"),
            )
            core_part, stack_part = agents.split("## Extra stack agent rules", 1)
            self.assertTrue(
                core_part.endswith("\n\n"), "sections must be separated by one blank line"
            )
            self.assertIn("# not a heading", stack_part)
            self.assertIn("Use `sample-project` for stack work.", stack_part)

    def test_template_metadata_selects_alternate_agent_and_is_not_materialized(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            template_dir = root / "templates" / "bootstrap" / "metadata-stack"
            template_dir.mkdir(parents=True)
            (template_dir / "README.md.tmpl").write_text(
                "# Metadata stack for @@PROJECT_NAME@@\n", encoding="utf-8"
            )
            (template_dir / ".bootstrap.toml").write_text(
                'schema_version = 1\nagent = "shared-agent"\n', encoding="utf-8"
            )
            agents_root = root / "templates" / "agents"
            (agents_root / "metadata-stack.md").write_text(
                "# Default metadata stack agent\n", encoding="utf-8"
            )
            (agents_root / "shared-agent.md").write_text(
                "# Shared agent rules\n\nSelected for `@@PROJECT_NAME@@`.\n",
                encoding="utf-8",
            )
            output = root / "project"
            proc = run_command(render_args(root, "metadata-stack", output), root, offline_env())
            self.assertEqual(proc.returncode, 0, combined(proc))
            rendered = snapshot_tree(output)
            self.assertNotIn(".bootstrap.toml", rendered)
            self.assertFalse(
                any(path.endswith(".bootstrap.toml") for path in rendered),
                "template metadata must not be materialized",
            )
            agents = (output / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(h1_headings(agents), ["# Core agent rules"])
            self.assertIn("## Shared agent rules", agents)
            self.assertIn("Selected for `sample-project`.", agents)
            self.assertNotIn("Default metadata stack agent", agents)

    def test_template_metadata_validation_fails_closed_before_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            template_dir = root / "templates" / "bootstrap" / "metadata-stack"
            template_dir.mkdir(parents=True)
            (template_dir / "README.md.tmpl").write_text("# Metadata stack\n", encoding="utf-8")
            metadata = template_dir / ".bootstrap.toml"
            invalid_cases = {
                "invalid_toml": "schema_version = \n",
                "wrong_schema": 'schema_version = 2\nagent = "extra-stack"\n',
                "bool_schema": 'schema_version = true\nagent = "extra-stack"\n',
                "string_schema": 'schema_version = "1"\nagent = "extra-stack"\n',
                "missing_schema": 'agent = "extra-stack"\n',
                "missing_agent": "schema_version = 1\n",
                "empty_agent": 'schema_version = 1\nagent = ""\n',
                "path_agent": 'schema_version = 1\nagent = "../extra-stack"\n',
                "slash_agent": 'schema_version = 1\nagent = "rust/evil"\n',
                "space_agent": 'schema_version = 1\nagent = "bad agent"\n',
                "nonstring_agent": "schema_version = 1\nagent = 5\n",
                "unknown_key": 'schema_version = 1\nagent = "extra-stack"\nextra = true\n',
                "missing_agent_file": 'schema_version = 1\nagent = "missing-agent"\n',
            }
            for name, content in invalid_cases.items():
                with self.subTest(case=name):
                    metadata.write_text(content, encoding="utf-8")
                    output = root / f"out-{name}"
                    proc = run_command(
                        render_args(root, "metadata-stack", output), root, offline_env()
                    )
                    self.assertNotEqual(proc.returncode, 0, combined(proc))
                    self.assertIn("metadata", combined(proc).lower())
                    if name == "missing_agent_file":
                        self.assertIn("missing-agent", combined(proc))
                    self.assertFalse(output.exists())

            outside = root / "outside-metadata.toml"
            outside.write_text('schema_version = 1\nagent = "extra-stack"\n', encoding="utf-8")
            metadata.unlink()
            metadata.symlink_to(outside)
            symlink_output = root / "out-symlink-metadata"
            proc = run_command(
                render_args(root, "metadata-stack", symlink_output),
                root,
                offline_env(),
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("symlink", combined(proc).lower())
            self.assertIn(".bootstrap.toml", combined(proc))
            self.assertFalse(symlink_output.exists())

            metadata.unlink()
            metadata.write_text("schema_version = 2\n", encoding="utf-8")
            sentinel_output = root / "sentinel-output"
            sentinel_output.mkdir()
            (sentinel_output / "notes.txt").write_text("keep\n", encoding="utf-8")
            proc = run_command(
                render_args(root, "metadata-stack", sentinel_output, force=True),
                root,
                offline_env(),
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(snapshot_tree(sentinel_output), {"notes.txt": b"keep\n"})

    def test_invalid_inputs_and_unknown_placeholders_fail_before_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            invalid_cases: list[tuple[str, RenderOverrides]] = [
                ("empty-project", {"project": ""}),
                ("blank-project", {"project": "   "}),
                ("invalid-project", {"project": "../bad"}),
                ("project-space", {"project": "bad name"}),
                ("empty-holder", {"holder": ""}),
                ("multiline-holder", {"holder": "line1\nline2"}),
                ("control-holder", {"holder": "bad\tvalue"}),
                ("quote-holder", {"holder": 'bad"value'}),
                ("backslash-holder", {"holder": "bad\\value"}),
                ("empty-year", {"year": ""}),
                ("short-year", {"year": "26"}),
                ("long-year", {"year": "20266"}),
                ("alpha-year", {"year": "abcd"}),
                ("empty-source", {"devbase_source": ""}),
                ("multiline-source", {"devbase_source": "line1\nline2"}),
                ("quote-source", {"devbase_source": 'path"value'}),
                ("backslash-source", {"devbase_source": "path\\value"}),
            ]
            for name, overrides in invalid_cases:
                with self.subTest(case=name):
                    output = root / f"out-{name}"
                    proc = run_command(
                        render_args(root, "extra-stack", output, **overrides),
                        root,
                        offline_env(),
                    )
                    self.assertNotEqual(proc.returncode, 0, combined(proc))
                    self.assertFalse(output.exists() and any(output.rglob("*")))

            bad_tree = root / "bad-placeholder"
            make_minimal_source(bad_tree)
            (bad_tree / "templates/bootstrap/_common/bad.txt").write_text(
                "@@UNKNOWN_TOKEN@@\n", encoding="utf-8"
            )
            output = root / "out-unknown"
            proc = run_command(
                render_args(bad_tree, "extra-stack", output), bad_tree, offline_env()
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("@@UNKNOWN_TOKEN@@", combined(proc))
            self.assertFalse(output.exists())

            bad_agent_tree = root / "bad-agent-placeholder"
            make_minimal_source(bad_agent_tree)
            (bad_agent_tree / "templates/agents/core.md").write_text(
                "# Core\n\n@@UNKNOWN_AGENT@@\n", encoding="utf-8"
            )
            output = root / "out-agent-unknown"
            proc = run_command(
                render_args(bad_agent_tree, "extra-stack", output),
                bad_agent_tree,
                offline_env(),
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("@@UNKNOWN_AGENT@@", combined(proc))
            self.assertFalse(output.exists())

    def test_template_paths_symlinks_and_agents_md_are_rejected(self) -> None:
        module = load_bootstrap_module()
        for bad_destination in ("../escape.txt", "/absolute.txt", "a/../../b.txt", "a\\b.txt"):
            with self.subTest(destination=bad_destination):
                with self.assertRaises(module.BootstrapError) as ctx:
                    module._validate_destination(bad_destination)
                self.assertIn("invalid template destination", str(ctx.exception))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            template_dir = root / "templates/bootstrap/extra-stack"
            agents_file = template_dir / "AGENTS.md"
            agents_file.write_text("# forbidden\n", encoding="utf-8")
            output = root / "out-agents"
            proc = run_command(render_args(root, "extra-stack", output), root, offline_env())
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("AGENTS.md", combined(proc))
            self.assertFalse(output.exists())
            agents_file.unlink()

            agents_tmpl = template_dir / "AGENTS.md.tmpl"
            agents_tmpl.write_text("# forbidden\n", encoding="utf-8")
            output = root / "out-agents-tmpl"
            proc = run_command(render_args(root, "extra-stack", output), root, offline_env())
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("AGENTS.md", combined(proc))
            self.assertFalse(output.exists())
            agents_tmpl.unlink()

            outside = root / "outside.txt"
            outside.write_text("outside\n", encoding="utf-8")
            symlink = template_dir / "linked.txt"
            symlink.symlink_to(outside)
            output = root / "out-symlink"
            proc = run_command(render_args(root, "extra-stack", output), root, offline_env())
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("symlink", combined(proc).lower())
            self.assertIn("linked.txt", combined(proc))
            self.assertFalse(output.exists())
            symlink.unlink()

            linked_dir = template_dir / "linked-dir"
            linked_dir.symlink_to(root, target_is_directory=True)
            output = root / "out-symlink-dir"
            proc = run_command(render_args(root, "extra-stack", output), root, offline_env())
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("symlink", combined(proc).lower())
            self.assertFalse(output.exists())

    def test_output_file_and_conflict_preflight_with_force_only_rewrite_planned(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_actual_common_source(root)
            output_file = root / "not-a-directory"
            output_file.write_text("keep file\n", encoding="utf-8")
            proc = run_command(render_args(root, "base", output_file), root, offline_env())
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn(str(output_file), combined(proc))
            self.assertEqual(output_file.read_text(encoding="utf-8"), "keep file\n")

            project = root / "project"
            initial = run_command(render_args(root, "base", project), root, offline_env())
            self.assertEqual(initial.returncode, 0, combined(initial))
            original = snapshot_tree(project)

            taskfile = project / "taskfile.yml"
            taskfile.write_text(taskfile.read_text(encoding="utf-8") + "edited\n", encoding="utf-8")
            edited_taskfile = taskfile.read_bytes()
            config = project / ".devbase/config.toml"
            config.unlink()
            notes = project / "notes.txt"
            notes.write_text("keep notes\n", encoding="utf-8")

            conflict = run_command(render_args(root, "base", project), root, offline_env())
            self.assertNotEqual(conflict.returncode, 0)
            self.assertIn("taskfile.yml", combined(conflict))
            self.assertEqual(taskfile.read_bytes(), edited_taskfile)
            self.assertFalse(config.exists(), "missing planned file must not be created on abort")
            self.assertEqual(notes.read_text(encoding="utf-8"), "keep notes\n")

            forced = run_command(
                render_args(root, "base", project, force=True), root, offline_env()
            )
            self.assertEqual(forced.returncode, 0, combined(forced))
            self.assertEqual(taskfile.read_bytes(), original["taskfile.yml"])
            self.assertEqual(config.read_bytes(), original[".devbase/config.toml"])
            self.assertEqual(notes.read_text(encoding="utf-8"), "keep notes\n")
            for destination, content in original.items():
                self.assertEqual(
                    (project / destination).read_bytes(),
                    content,
                    f"--force changed planned file {destination}",
                )


class CommonSkeletonContractTests(unittest.TestCase):
    def test_every_stack_renders_without_source_and_accepts_pinned_ci_include(self) -> None:
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        source = Path(fixture.name)
        for directory in ("remote", "core", "stacks", "templates/hooks", "packs/licenses"):
            shutil.copytree(
                REPO / directory, source / directory, ignore=shutil.ignore_patterns("__pycache__")
            )
        (source / "scripts").mkdir()
        shutil.copy2(REPO / "scripts/devbase.py", source / "scripts")
        git_env = {k: v for k, v in offline_env().items() if not k.startswith("GIT_")}
        git_env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "test: freeze runtime"]):
            git = run_command(
                ["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", *args],
                source,
                git_env,
            )
            self.assertEqual(git.returncode, 0, combined(git))

        source_commit = run_command(["git", "rev-parse", "HEAD"], source, git_env).stdout.strip()
        source_digest = (
            __import__("hashlib")
            .sha256((source / "remote" / "taskfile.yml").read_bytes())
            .hexdigest()
        )
        for template in load_bootstrap_module().available_templates():
            with self.subTest(template=template), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                project = root / "project"
                env = git_env.copy()
                env["XDG_CACHE_HOME"] = str(root / "cache")
                render = run_command(
                    render_args(REPO, template, project, devbase_source=None), REPO, env
                )
                self.assertEqual(render.returncode, 0, combined(render))
                config = tomllib.loads((project / ".devbase/config.toml").read_text())
                self.assertNotIn("source", config["devbase"])
                hooks = project / ".pre-commit-config.yaml"
                self.assertFalse(hooks.exists())
                before = snapshot_tree(project)
                sync = run_command(
                    [
                        sys.executable,
                        "-I",
                        "-B",
                        str(source / "scripts/devbase.py"),
                        "sync",
                        "--project",
                        ".",
                        "--devbase",
                        str(source),
                        "--remote",
                        "--expected-commit",
                        source_commit,
                        "--expected-include-sha256",
                        source_digest,
                    ],
                    project,
                    env,
                )
                self.assertEqual(sync.returncode, 0, combined(sync))
                config_text = hooks.read_text()
                self.assertIn("repo: local", config_text)
                self.assertIn("language: unsupported", config_text)
                self.assertIn("id: actionlint", config_text)
                self.assertIn("id: zizmor-workflows", config_text)
                self.assertNotIn("commit-msg", config_text)
                self.assertNotIn("commitlint", config_text)
                self.assertNotIn("pre-push", config_text)
                hooks.write_text(
                    config_text + "      - id: project-check\n"
                    "        name: project-check\n"
                    "        language: unsupported\n"
                    "        entry: git status --short\n"
                    "        pass_filenames: false\n"
                )
                after = snapshot_tree(project)
                for path, content in before.items():
                    self.assertEqual(after[path], content, path)
                env.update(
                    CI="true",
                    DEVBASE_SOURCE=str(source),
                    DEVBASE_TASKFILE=str(source / "remote/taskfile.yml"),
                )
                for args in (
                    ["dev:sync"],
                    ["dev:sync", "--", "--dry-run"],
                    ["devbase-check"],
                    ["prek-validate"],
                ):
                    result = run_command(["task", "--offline", *args], project, env)
                    self.assertEqual(result.returncode, 0, combined(result))
                    if args[0] == "dev:sync":
                        self.assertEqual(result.stdout.strip(), "No changes")
                    self.assertEqual(snapshot_tree(project), after)

    def _render_common(self, root: Path, *, template: str = "base") -> Path:
        make_actual_common_source(root, template=template)
        project = root / "project"
        proc = run_command(render_args(root, template, project), root, offline_env())
        self.assertEqual(proc.returncode, 0, combined(proc))
        return project

    def test_common_files_exist_as_exact_owned_skeleton(self) -> None:
        actual = {
            path.relative_to(COMMON).as_posix() for path in COMMON.rglob("*") if path.is_file()
        }
        self.assertEqual(actual, COMMON_FILES)
        for relative in sorted(COMMON_FILES):
            text = (COMMON / relative).read_text(encoding="utf-8")
            self.assertTrue(text.strip(), f"empty common template: {relative}")
            for line in text.splitlines():
                self.assertLessEqual(len(line), 120, f"long line in {relative}: {line}")

    def test_rendered_common_config_gates_and_mise_parse_and_match_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render_common(root)
            self.assertEqual(
                {
                    path.relative_to(project).as_posix()
                    for path in project.rglob("*")
                    if path.is_file()
                },
                COMMON_DESTINATIONS,
            )
            for path in sorted(project.rglob("*")):
                if path.is_file():
                    text = path.read_text(encoding="utf-8")
                    self.assertNotIn("@@", text, f"unresolved token in rendered {path}")
                    lowered = text.lower()
                    self.assertNotIn("core.secrets", lowered)
                    self.assertNotIn("core.vulnerabilities", lowered)
                    self.assertNotIn("spdx", lowered)

            config = tomllib.loads((project / ".devbase/config.toml").read_text(encoding="utf-8"))
            self.assertEqual(config["devbase"]["profiles"], ["core", "ci"])
            self.assertEqual(config["devbase"]["components"], [])
            self.assertEqual(config["devbase"]["exclude_components"], [])
            self.assertNotIn("source", config["devbase"])
            self.assertEqual(config["devbase"]["extensions"], [])
            self.assertNotIn("spdx", config["license"])
            self.assertEqual(config["license"]["copyright_holder"], "Sample Holder")
            self.assertEqual(config["license"]["copyright_year"], "2026")
            self.assertEqual(set(config["license"]), {"copyright_holder", "copyright_year"})
            self.assertIn("overrides", config)
            self.assertEqual(config["overrides"].get("exclude"), [])
            self.assertEqual(config["overrides"].get("excluded_tools"), [])

            gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
            self.assertEqual(gates["profile_checks"], EXPECTED_PROFILE_CHECKS)
            self.assertNotIn("core.secrets", gates["profile_checks"])
            self.assertNotIn("core.vulnerabilities", gates["profile_checks"])
            self.assertNotIn("dev:check-core-license-policy", gates["fast"])
            self.assertIn("dev:check-core-license-policy", gates["required"])
            self.assertIn("dev:check-core-license-policy", gates["pre-push"])
            self.assertIn("dev:check-core-license-policy", gates["full"])
            for task_name in ("dev:check-ci-actionlint", "dev:check-ci-zizmor"):
                self.assertIn(task_name, gates["required"])
                self.assertIn(task_name, gates["fast"])
                self.assertIn(task_name, gates["pre-push"])
                self.assertIn(task_name, gates["full"])
            self.assertIn("test", gates["required"])
            self.assertIn("test", gates["pre-push"])
            self.assertIn("test", gates["full"])
            self.assertNotIn("test", gates["fast"])
            for task_name in gates["required"]:
                self.assertIn(task_name, gates["full"])
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(task_name, gates["full"])

            mise = tomllib.loads((project / "mise.toml").read_text(encoding="utf-8"))
            self.assertEqual(mise["tools"], EXPECTED_TOOLS)
            self.assertNotIn("bun", (project / "mise.toml").read_text(encoding="utf-8").lower())
            raw_mise = tomllib.loads((COMMON / "mise.toml.tmpl").read_text(encoding="utf-8"))
            self.assertEqual(raw_mise["tools"], EXPECTED_TOOLS)

            raw_config = tomllib.loads(
                (COMMON / ".devbase/config.toml.tmpl").read_text(encoding="utf-8")
            )
            self.assertEqual(raw_config["devbase"]["profiles"], ["core", "ci"])
            self.assertNotIn("source", raw_config["devbase"])
            self.assertNotIn(
                "source =",
                (COMMON / ".devbase/config.toml.tmpl").read_text(encoding="utf-8"),
            )
            raw_gates = tomllib.loads(
                (COMMON / ".devbase/gates.toml.tmpl").read_text(encoding="utf-8")
            )
            self.assertEqual(raw_gates["profile_checks"], EXPECTED_PROFILE_CHECKS)

    def test_taskfile_prek_and_ci_caller_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render_common(root)
            taskfile = (project / "taskfile.yml").read_text(encoding="utf-8")
            self.assertIn(
                "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'",
                taskfile,
            )
            self.assertIn("flatten: true", taskfile)
            self.assertNotIn(".devbase/taskfile.yml", taskfile)
            self.assertNotIn("remotes:", taskfile)
            self.assertNotIn("core.secrets", taskfile)
            self.assertNotIn("core.vulnerabilities", taskfile)
            self.assertIn("task --offline dev:check", task_block(taskfile, "devbase-check"))
            self.assertIn(
                "prek validate-config .pre-commit-config.yaml",
                task_block(taskfile, "prek-validate"),
            )

            fast_calls = task_calls(task_block(taskfile, "fast"))
            self.assertIn("devbase-check", fast_calls)
            self.assertIn("prek-validate", fast_calls)
            self.assertIn("dev:check-ci-actionlint", fast_calls)
            self.assertIn("dev:check-ci-zizmor", fast_calls)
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
            gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
            for task_name in gates["required"]:
                self.assertIn(task_name, full_expanded)
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(task_name, full_expanded)
            self.assertNotIn("dev:check-core-license-policy", expand_tasks(taskfile, "fast"))
            for commit_gate in ("commit-msg", "commitlint"):
                self.assertNotIn(commit_gate, taskfile.lower())

            self.assertIn("task: dev:setup", task_block(taskfile, "hooks"))
            self.assertNotIn("prek install", taskfile)

            ci_text = (project / ".github/workflows/ci.yml").read_text(encoding="utf-8")
            self.assertIn("pull_request:", ci_text)
            self.assertIn("workflow_dispatch:", ci_text)
            self.assertIn("branches:\n      - main", ci_text)
            self.assertNotIn("write-all", ci_text.lower())
            self.assertNotIn("devbase-security.yml", ci_text)
            self.assertNotIn("devbase-docs-site.yml", ci_text)
            uses_lines = [
                line.strip() for line in ci_text.splitlines() if line.strip().startswith("uses:")
            ]
            self.assertEqual(len(uses_lines), 3)
            expected_uses = {
                "./.github/workflows/devbase-fast.yml",
                "./.github/workflows/devbase-pre-push.yml",
                "./.github/workflows/devbase-full.yml",
            }
            self.assertEqual(
                {line.split()[1] for line in uses_lines},
                expected_uses,
            )
            for line in uses_lines:
                self.assertIn(ZIZMOR_IGNORE, line)
                self.assertNotIn("@", line)
            self.assertIn("permissions:\n  contents: read", ci_text)
            self.assertIn("contents: read", ci_text)
            self.assertNotIn("commitlint", ci_text.lower())

            for path in (project / "taskfile.yml", project / "mise.toml"):
                lowered = path.read_text(encoding="utf-8").lower()
                self.assertNotIn("commitlint", lowered, f"commitlint added in {path}")

    def test_common_yaml_toml_parse_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render_common(root)
            for relative in (
                ".devbase/config.toml",
                ".devbase/gates.toml",
                "mise.toml",
            ):
                with self.subTest(toml=relative):
                    tomllib.loads((project / relative).read_text(encoding="utf-8"))
            for raw in sorted(COMMON_FILES):
                if raw.endswith(".toml.tmpl"):
                    tomllib.loads((COMMON / raw).read_text(encoding="utf-8"))
            yaml_paths = {
                project / "taskfile.yml": ("version", "includes", "tasks"),
                project / ".github/workflows/ci.yml": (
                    "name",
                    "on",
                    "permissions",
                    "jobs",
                ),
            }
            for path, root_keys in yaml_paths.items():
                with self.subTest(yaml=path.name):
                    assert_yaml_structure(self, path, root_keys)
            raw_yaml = {
                COMMON / "taskfile.yml.tmpl": ("version", "includes", "tasks"),
                COMMON / ".github/workflows/ci.yml.tmpl": (
                    "name",
                    "on",
                    "permissions",
                    "jobs",
                ),
            }
            for raw, root_keys in raw_yaml.items():
                with self.subTest(raw_yaml=raw.name):
                    assert_yaml_structure(self, raw, root_keys)

    def test_common_docs_have_links_commit_rule_and_safe_line_lengths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render_common(root)
            en_path = project / "docs/en/README.md"
            ru_path = project / "docs/ru/README.md"
            en = en_path.read_text(encoding="utf-8")
            ru = ru_path.read_text(encoding="utf-8")
            self.assertIn("(../ru/README.md)", en)
            self.assertIn("(../en/README.md)", ru)
            self.assertIn("sample-project", en)
            self.assertIn("sample-project", ru)
            for doc in (en, ru):
                self.assertIn("https://github.com/kisev/devbase.git", doc)
                self.assertIn("task dev:setup", doc)
                self.assertIn(".pre-commit-config.yaml", doc)
                self.assertIn("prek", doc)
                self.assertIn("dev:sync", doc)
            for path, text in ((en_path, en), (ru_path, ru)):
                for line in text.splitlines():
                    self.assertLessEqual(len(line), 120, f"long rendered line in {path}: {line}")
            assert_commit_rule(self, en, en_path)
            assert_commit_rule(self, ru, ru_path)
            for text, is_en in ((en, True), (ru, False)):
                self.assertNotIn("commitlint", text.lower())
                self.assertIn("task dev:sync", text)
                self.assertIn("task full", text)
                self.assertIn("CHANGELOG.md", text)
                for needle in (
                    "changelog/en.md",
                    "changelog/ru.md",
                    "Keep a Changelog",
                    "Unreleased",
                    "human-written" if is_en else "вручную",
                    "no automatic" if is_en else "не используется",
                ):
                    self.assertIn(needle, text, f"missing {needle!r} in rendered docs")

            chooser_path = project / "CHANGELOG.md"
            en_changelog_path = project / "changelog/en.md"
            ru_changelog_path = project / "changelog/ru.md"
            chooser = chooser_path.read_text(encoding="utf-8")
            en_changelog = en_changelog_path.read_text(encoding="utf-8")
            ru_changelog = ru_changelog_path.read_text(encoding="utf-8")
            self.assertIn("(changelog/en.md)", chooser)
            self.assertIn("(changelog/ru.md)", chooser)
            self.assertIn("Keep a Changelog", chooser)
            self.assertIn("no automatic generator", chooser.lower())
            self.assertIn("(ru.md)", en_changelog)
            self.assertIn("(en.md)", ru_changelog)
            for path, text in (
                (chooser_path, chooser),
                (en_changelog_path, en_changelog),
                (ru_changelog_path, ru_changelog),
            ):
                self.assertIn("sample-project" if path != chooser_path else "# Changelog", text)
                self.assertNotIn("@@", text)
                for line in text.splitlines():
                    self.assertLessEqual(len(line), 120, f"long rendered line in {path}: {line}")
            for text in (en_changelog, ru_changelog):
                self.assertIn("## [Unreleased]", text)
                self.assertIn("### Added", text)
                self.assertIn("Conventional Commits 1.0.0", text)
                self.assertIn("(../CHANGELOG.md)", text)

    def test_core_agent_and_rendered_agents_include_commit_rule_and_boundaries(self) -> None:
        core = CORE_AGENT.read_text(encoding="utf-8")
        for line in core.splitlines():
            self.assertLessEqual(len(line), 120, f"long line in core agent: {line}")
        flat_core = re.sub(r"\s+", " ", core).lower()
        for needle in (
            "openspec",
            "openspec validate --all",
            "openspec-verify-change",
            "opsx verify",
            "critical",
            "owned paths",
            "dependencies",
            "serialization points",
            "english",
            "secrets",
            "task full",
            "mandatory merge gate",
            "profile_checks",
            "hooks deterministic",
            "offline",
            "generative llm/ocr review",
            "core.license-policy",
            "pre-push",
            "never `fast`",
            "task dev:setup",
            "task dev:sync",
            "task dev:check",
            "remote github",
            "https://github.com/kisev/devbase.git",
            "no local devbase checkout is required",
            "temporary setup fetch",
            "project-owned",
            ".pre-commit-config.yaml",
            "prek",
            ".github/workflows/ci.yml",
            "multilingual changelog",
            "changelog/en.md",
            "changelog/ru.md",
            "changelog/<locale>.md",
            "language-switch",
            "keep a changelog-style sections",
            "unreleased",
            "added",
            "changed",
            "fixed",
            "removed",
            "security",
            "human-written",
            "user-visible",
            "no automatic",
            "new required gate",
        ):
            self.assertIn(needle, flat_core, f"core agent missing {needle!r}")
        assert_commit_rule(self, core, CORE_AGENT)
        self.assertIn("not a new required gate", flat_core)
        self.assertIn("explicit operator command", flat_core)
        self.assertIn("CHANGELOG.md", core)
        self.assertNotIn("@@DEVBASE_SOURCE@@", core)
        self.assertNotIn("local devbase source", flat_core)
        self.assertNotIn("remain in the local devbase checkout", flat_core)
        for token in re.findall(r"@@[^@\r\n]*@@", core):
            self.assertIn(
                token,
                {
                    "@@PROJECT_NAME@@",
                    "@@DEVBASE_TASKFILE_SHA256@@",
                    "@@COPYRIGHT_HOLDER@@",
                    "@@COPYRIGHT_YEAR@@",
                },
            )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render_common(root)
            agents = (project / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(h1_headings(agents), ["# DevBase core agent rules"])
            self.assertIn("Project: `sample-project`.", agents)
            self.assertNotIn("## Python", agents)
            self.assertNotIn("@@", agents)
            assert_commit_rule(self, agents, project / "AGENTS.md")
            flat_agents = re.sub(r"\s+", " ", agents).lower()
            for needle in (
                "task dev:setup",
                "https://github.com/kisev/devbase.git",
                "no local devbase checkout is required",
                "multilingual changelog",
                "changelog/en.md",
                "changelog/ru.md",
                "changelog/<locale>.md",
                "keep a changelog-style sections",
                "human-written",
                "user-visible",
                "no automatic",
                "new required gate",
            ):
                self.assertIn(needle, flat_agents, f"rendered AGENTS.md missing {needle!r}")
            self.assertNotIn("@@DEVBASE_SOURCE@@", agents)
            self.assertNotIn("local devbase source", flat_agents)

            source = root / "custom-source"
            make_actual_common_source(
                source,
                template="generic",
                extra_files={"README.md": "# Generic\n"},
            )
            (source / "templates/agents/generic.md").write_text(
                "# Generic stack agent rules\n\nStack guidance for `@@PROJECT_NAME@@`.\n",
                encoding="utf-8",
            )
            custom_project = root / "custom-project"
            proc = run_command(
                render_args(source, "generic", custom_project), source, offline_env()
            )
            self.assertEqual(proc.returncode, 0, combined(proc))
            custom_agents = (custom_project / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(h1_headings(custom_agents), ["# DevBase core agent rules"])
            self.assertIn("## Generic stack agent rules", custom_agents)
            self.assertNotIn("\n# Generic stack agent rules", custom_agents)
            self.assertLess(
                custom_agents.index("# DevBase core agent rules"),
                custom_agents.index("## Generic stack agent rules"),
            )
            self.assertIn("Stack guidance for `sample-project`.", custom_agents)
            self.assertIn("# DevBase core agent rules\n", custom_agents)
            core_rendered, stack_rendered = custom_agents.split("## Generic stack agent rules", 1)
            self.assertTrue(core_rendered.endswith("\n\n"))
            self.assertNotIn("@@", custom_agents)
            self.assertTrue(stack_rendered.strip().endswith("Stack guidance for `sample-project`."))

    def test_agent_composition_demotes_setext_h1_and_preserves_fences(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            make_actual_common_source(
                source,
                template="setext-stack",
                extra_files={"README.md": "# Setext stack\n"},
            )
            (source / "templates/agents/setext-stack.md").write_text(
                "Setext stack agent rules\n"
                "========================\n"
                "\n"
                "Use `@@PROJECT_NAME@@` for stack work.\n"
                "\n"
                "```text\n"
                "Not a heading\n"
                "=============\n"
                "```\n"
                "\n"
                "## Existing H2\n"
                "\n"
                "Second section\n"
                "--------------\n",
                encoding="utf-8",
            )
            first = root / "first"
            second = root / "second"
            proc_one = run_command(
                render_args(source, "setext-stack", first), source, offline_env()
            )
            proc_two = run_command(
                render_args(source, "setext-stack", second), source, offline_env()
            )
            self.assertEqual(proc_one.returncode, 0, combined(proc_one))
            self.assertEqual(proc_two.returncode, 0, combined(proc_two))
            self.assertEqual(snapshot_tree(first), snapshot_tree(second))
            agents = (first / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(h1_headings(agents), ["# DevBase core agent rules"])
            self.assertIn(
                "Setext stack agent rules\n------------------------",
                agents,
            )
            self.assertNotIn(
                "Setext stack agent rules\n========================",
                agents,
            )
            self.assertIn("Not a heading\n=============", agents)
            self.assertIn("## Existing H2", agents)
            self.assertIn("Second section\n--------------", agents)
            self.assertIn("Use `sample-project` for stack work.", agents)


class BootstrapSafetyScanTests(unittest.TestCase):
    def test_templates_agents_and_rendered_output_have_no_secret_patterns(self) -> None:
        paths = sorted(path for path in COMMON.rglob("*") if path.is_file())
        paths.append(CORE_AGENT)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_actual_common_source(root)
            project = root / "project"
            proc = run_command(render_args(root, "base", project), root, offline_env())
            self.assertEqual(proc.returncode, 0, combined(proc))
            paths.extend(sorted(path for path in project.rglob("*") if path.is_file()))
            for path in paths:
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                for name, pattern in SECRET_PATTERNS:
                    self.assertIsNone(
                        pattern.search(text),
                        f"secret pattern {name} matched in {path}",
                    )
                if path.is_relative_to(project):
                    self.assertNotIn("@@", text, f"unresolved placeholder in {path}")

    def test_only_supported_placeholders_are_used_by_common_and_core_agent(self) -> None:
        allowed = {
            "@@PROJECT_NAME@@",
            "@@DEVBASE_TASKFILE_SHA256@@",
            "@@COPYRIGHT_HOLDER@@",
            "@@COPYRIGHT_YEAR@@",
        }
        paths = sorted(path for path in COMMON.rglob("*") if path.is_file())
        paths.append(CORE_AGENT)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            for token in re.findall(r"@@[^@\r\n]*@@", text):
                self.assertIn(token, allowed, f"unknown placeholder {token} in {path}")


if __name__ == "__main__":
    unittest.main()
