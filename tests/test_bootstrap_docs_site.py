"""Offline contract tests for the VitePress docs-site bootstrap template."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import tomllib
import unittest
from pathlib import Path

from tests.remote_target import target_args

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "bootstrap.py"
TEMPLATE = REPO / "templates" / "bootstrap" / "docs-site"
AGENT = REPO / "templates" / "agents" / "docs-site.md"
CORE_AGENT = REPO / "templates" / "agents" / "core.md"

LONG_SOURCE = "/srv/workspace/" + "/".join(["devbase-segment"] * 5) + "/checkout"
SUPPORTED_PLACEHOLDERS = {
    "@@PROJECT_NAME@@",
    "@@DEVBASE_TASKFILE_SHA256@@",
    "@@COPYRIGHT_HOLDER@@",
    "@@COPYRIGHT_YEAR@@",
}
DIATAXIS_SECTIONS = ("tutorials", "how-to", "reference", "explanation")
DIATAXIS_PAGES = (
    "index.md",
    "tutorials/getting-started.md",
    "how-to/publish-docs.md",
    "reference/site-config.md",
    "explanation/architecture.md",
)
TEMPLATE_FILES = {
    ".gitignore",
    "README.md.tmpl",
    "package.json.tmpl",
    "package-lock.json.tmpl",
    "mise.toml.tmpl",
    "taskfile.yml.tmpl",
    ".devbase/config.toml.tmpl",
    ".devbase/gates.toml.tmpl",
    ".github/workflows/docs.yml.tmpl",
    "docs/index.md.tmpl",
    "docs/.vitepress/config.ts.tmpl",
    "scripts/generate-llms.mjs.tmpl",
    *{f"docs/en/{page}.tmpl" for page in DIATAXIS_PAGES},
    *{f"docs/ru/{page}.tmpl" for page in DIATAXIS_PAGES},
}
EXPECTED_MISE_TOOLS = {
    "task": "3.55.0",
    "lefthook": "2.3.3",
    "python": "3.15.3",
    "node": "26.15.1",
    "gitleaks": "8.30.1",
    "trivy": "0.77.0",
    "aqua:owenlamont/ryl": "0.30.1",
    "tombi": "1.12.1",
    "npm:markdownlint-cli2": "0.25.0",
    "pipx:mdformat": "1.0.0",
    "aqua:rhysd/actionlint": "1.7.12",
    "aqua:zizmorcore/zizmor": "1.33.1",
    "npm:vitepress": "1.6.4",
}
EXPECTED_PROFILE_CHECKS = {
    "core.sync-check": "devbase-check",
    "core.lefthook-validate": "lefthook-validate",
    "core.license-policy": "dev:check-core-license-policy",
    "docs.ryl-check": "dev:check-docs-ryl-check",
    "docs.ryl-format": "dev:check-docs-ryl-format",
    "docs.tombi-lint": "dev:check-docs-tombi-lint",
    "docs.tombi-format": "dev:check-docs-tombi-format",
    "docs.markdownlint": "dev:check-docs-markdownlint",
    "docs.mdformat": "dev:check-docs-mdformat",
    "ci.actionlint": "dev:check-ci-actionlint",
    "ci.zizmor": "dev:check-ci-zizmor",
}
EXPECTED_DOCS_TASKS = {
    "dev:check-docs-ryl-check",
    "dev:check-docs-ryl-format",
    "dev:check-docs-tombi-lint",
    "dev:check-docs-tombi-format",
    "dev:check-docs-markdownlint",
    "dev:check-docs-mdformat",
}
EXPECTED_CI_TASKS = {"dev:check-ci-actionlint", "dev:check-ci-zizmor"}
EXPECTED_FAST = {"devbase-check", "lefthook-validate", *EXPECTED_DOCS_TASKS, *EXPECTED_CI_TASKS}
EXPECTED_REQUIRED = {
    *EXPECTED_FAST,
    "dev:check-core-license-policy",
    "test",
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
FORBIDDEN_RENDERED = (
    "spdx",
    "core.secrets",
    "core.vulnerabilities",
    "dev:check-core-secrets",
    "dev:check-core-vulnerabilities",
    "audit-licenses",
    "docs:licenses",
    "core/license-policy.toml",
    "profile.toml",
    "component.toml",
)
FORBIDDEN_PACKAGE_WORDS = ("bun", "electron", "fumadocs", "docusaurus")
ZIZMOR_IGNORE = "# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support"
SECRET_PATTERNS = [
    ("aws_access_key", re.compile("AKIA" + r"[0-9A-Z]{16}")),
    ("github_token", re.compile("gh" + "[pousr]_" + r"[A-Za-z0-9]{20,}")),
    ("gitlab_token", re.compile("glpat" + "-" + r"[A-Za-z0-9_-]{20,}")),
    ("openai_style_key", re.compile("sk" + "-" + r"[A-Za-z0-9]{20,}")),
    ("slack_token", re.compile("xox" + "[baprs]" + "-" + r"[A-Za-z0-9-]{10,}")),
    ("npm_token", re.compile("npm" + "_" + r"[A-Za-z0-9]{20,}")),
    ("private_key", re.compile("-----BEGIN " + r"[A-Z ]*PRIVATE KEY-----")),
]


def offline_env(extra: dict[str, str] | None = None) -> dict[str, str]:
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
    env.pop("VITEPRESS_BASE", None)
    env.pop("DOCS_BASE", None)
    env.pop("DOCS_ORIGIN", None)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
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
    source_repo: Path,
    output: Path,
    *,
    project: str = "docs-demo",
    holder: str = "Example Organization",
    year: str = "2026",
    devbase_source: str = LONG_SOURCE,
    force: bool = False,
) -> list[str]:
    command = [
        sys.executable,
        str(source_repo / "scripts" / "bootstrap.py"),
        "render",
        "docs-site",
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
    if force:
        command.append("--force")
    return command


def render_docs_site(
    output: Path,
    *,
    project: str = "docs-demo",
    holder: str = "Example Organization",
    year: str = "2026",
    devbase_source: str = LONG_SOURCE,
) -> subprocess.CompletedProcess[str]:
    return run_command(
        render_args(
            REPO,
            output,
            project=project,
            holder=holder,
            year=year,
            devbase_source=devbase_source,
        ),
        REPO,
        offline_env(),
    )


def fenced_blocks(text: str) -> list[tuple[str, str]]:
    blocks: list[tuple[str, str]] = []
    in_block = False
    language = ""
    lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not in_block and stripped.startswith("```"):
            in_block = True
            language = stripped[3:].strip()
            lines = []
        elif in_block and stripped.startswith("```"):
            blocks.append((language, textwrap.dedent("\n".join(lines)).strip() + "\n"))
            in_block = False
        elif in_block:
            lines.append(line)
    return blocks


def local_links(text: str) -> list[str]:
    return re.findall(r"\[[^\]]+\]\(([^)]+)\)", text)


def secret_hits(text: str) -> list[str]:
    return [name for name, pattern in SECRET_PATTERNS if pattern.search(text)]


def all_text_files(root: Path) -> dict[str, str]:
    texts: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            texts[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8")
    return texts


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


def git(repo: Path, *args: str) -> str:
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
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {combined(proc)}")
    return proc.stdout.strip()


def make_fixture_source(root: Path) -> Path:
    source = root / "devbase-source"
    (source / "scripts").mkdir(parents=True)
    shutil.copy2(REPO / "scripts/devbase_hooks.py", source / "scripts")
    shutil.copytree(REPO / "remote", source / "remote")
    shutil.copy2(REPO / "scripts" / "devbase.py", source / "scripts" / "devbase.py")
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for relative in (
        "stacks/core",
        "stacks/docs",
        "stacks/ci",
        "packs/licenses",
        "templates/hooks",
    ):
        shutil.copytree(REPO / relative, source / relative, ignore=ignore)
    (source / "core").mkdir()
    shutil.copy2(REPO / "core" / "tools.toml", source / "core" / "tools.toml")
    git(source, "init", "-q")
    git(source, "add", "-A")
    git(source, "commit", "-q", "-m", "chore: create docs-site fixture source")
    return source


class DocsSiteTemplateContractTests(unittest.TestCase):
    def test_template_tree_renders_deterministically_and_fails_closed(self) -> None:
        actual = {
            path.relative_to(TEMPLATE).as_posix() for path in TEMPLATE.rglob("*") if path.is_file()
        }
        self.assertEqual(actual, TEMPLATE_FILES)
        self.assertNotIn("AGENTS.md", actual)
        self.assertFalse((TEMPLATE / "AGENTS.md").exists())
        self.assertFalse((TEMPLATE / ".github/workflows/devbase-docs-site.yml").exists())
        self.assertTrue(AGENT.is_file())
        self.assertTrue(CORE_AGENT.is_file())
        for relative in actual:
            lowered = relative.lower()
            for word in (*FORBIDDEN_PACKAGE_WORDS, "bun.lock", "audit-licenses"):
                self.assertNotIn(word, lowered, f"template path {relative} uses {word}")

        template_texts = all_text_files(TEMPLATE)
        template_texts["templates/agents/docs-site.md"] = AGENT.read_text(encoding="utf-8")
        placeholders: set[str] = set()
        for relative, text in template_texts.items():
            placeholders.update(re.findall(r"@@[^@\r\n]*@@", text))
            for line in text.splitlines():
                if not relative.endswith((".json", ".json.tmpl")):
                    self.assertLessEqual(len(line), 120, f"long line in {relative}")
            self.assertEqual(secret_hits(text), [], f"secret material in {relative}")
            self.assertNotIn("2 moderate", text, f"hard-coded audit counts in {relative}")
            self.assertNotIn("1 critical", text, f"hard-coded audit counts in {relative}")
        self.assertEqual(placeholders, SUPPORTED_PLACEHOLDERS)
        self.assertEqual(AGENT.read_text(encoding="utf-8").count("@@PROJECT_NAME@@"), 1)

        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-render-") as tmp:
            first = Path(tmp) / "first"
            second = Path(tmp) / "second"
            proc_one = render_docs_site(first)
            proc_two = render_docs_site(second)
            self.assertEqual(proc_one.returncode, 0, combined(proc_one))
            self.assertEqual(proc_two.returncode, 0, combined(proc_two))
            snapshot_one = snapshot_tree(first)
            self.assertEqual(snapshot_one, snapshot_tree(second))
            self.assertIn("AGENTS.md", snapshot_one)
            self.assertFalse(
                any(path.endswith(".tmpl") for path in snapshot_one),
                "rendered tree must strip .tmpl suffixes",
            )
            for relative, raw in snapshot_one.items():
                text = raw.decode("utf-8")
                self.assertNotIn("@@", text, f"unresolved placeholder in {relative}")
                self.assertEqual(secret_hits(text), [], f"secret material in rendered {relative}")
                lowered = text.lower()
                for forbidden in FORBIDDEN_RENDERED:
                    self.assertNotIn(
                        forbidden.lower(), lowered, f"{forbidden!r} in rendered {relative}"
                    )
            rendered_texts = {key: raw.decode("utf-8") for key, raw in snapshot_one.items()}
            self.assertTrue(
                rendered_texts["README.md"].startswith("# docs-demo documentation site\n")
            )
            chooser = rendered_texts["CHANGELOG.md"]
            self.assertIn("(changelog/en.md)", chooser)
            self.assertIn("(changelog/ru.md)", chooser)
            en_changelog = rendered_texts["changelog/en.md"]
            ru_changelog = rendered_texts["changelog/ru.md"]
            self.assertIn("(ru.md)", en_changelog)
            self.assertIn("(en.md)", ru_changelog)
            self.assertIn("docs-demo", en_changelog)
            self.assertIn("docs-demo", ru_changelog)
            for changelog_text in (en_changelog, ru_changelog):
                self.assertIn("## [Unreleased]", changelog_text)
                self.assertIn("### Added", changelog_text)
            self.assertNotIn("source =", rendered_texts[".devbase/config.toml"])
            self.assertIn("Example Organization", rendered_texts["docs/.vitepress/config.ts"])
            self.assertIn('"name": "docs-demo"', rendered_texts["package.json"])
            rendered_agents = rendered_texts["AGENTS.md"]
            self.assertEqual(
                [line for line in rendered_agents.splitlines() if line.startswith("# ")],
                ["# DevBase core agent rules"],
            )
            self.assertIn("## Docs-site agent rules", rendered_agents)
            self.assertNotIn("\n# Docs-site agent rules", rendered_agents)
            self.assertLess(
                rendered_agents.index("# DevBase core agent rules"),
                rendered_agents.index("## Docs-site agent rules"),
            )
            flat_agents = re.sub(r"\s+", " ", rendered_agents)
            for needle in (
                "Conventional Commits 1.0.0",
                "<type>[optional scope]: <description>",
                "BREAKING CHANGE:",
                "Node LTS `26.15.1`",
                "VitePress `1.6.4`",
                "package-lock.json",
                "`NOASSERTION`",
                "LGPL",
                "optional/user-installed",
                "Diátaxis",
                "language-switch",
                "index.md",
                "README.md",
                "VITEPRESS_BASE",
                "DOCS_BASE",
                "`/devbase/`",
                "docs/.vitepress/dist/",
                "docs:llms",
                "llms.txt",
                "llms-full.txt",
                "docs.yml",
                "devbase-docs-site.yml",
                "ci.github",
                "pages: read",
                "pages: write",
                "id-token: write",
                "github-pages",
                "third-party actions in managed workflows",
                "local `./`",
                "full commit SHAs",
                "advisories",
                "`full`",
                "`[profile_checks]`",
                "secrets",
                "multilingual changelog",
                "changelog/en.md",
                "changelog/ru.md",
                "new required gate",
            ):
                self.assertIn(needle, flat_agents, f"AGENTS.md missing {needle!r}")
            for commit_type in CONVENTIONAL_TYPES:
                self.assertIn(f"`{commit_type}`", rendered_agents)
            self.assertIn("Conventional Commits 1.0.0", rendered_texts["README.md"])

            bad_source = Path(tmp) / "bad-source"
            (bad_source / "scripts").mkdir(parents=True)
            shutil.copy2(SCRIPT, bad_source / "scripts" / "bootstrap.py")
            (bad_source / "remote").mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / "remote" / "taskfile.yml", bad_source / "remote" / "taskfile.yml")
            shutil.copytree(
                REPO / "templates" / "bootstrap" / "_common",
                bad_source / "templates" / "bootstrap" / "_common",
            )
            shutil.copytree(TEMPLATE, bad_source / "templates" / "bootstrap" / "docs-site")
            (bad_source / "templates" / "agents").mkdir(parents=True)
            shutil.copy2(CORE_AGENT, bad_source / "templates" / "agents" / "core.md")
            shutil.copy2(AGENT, bad_source / "templates" / "agents" / "docs-site.md")
            target = bad_source / "templates" / "bootstrap" / "docs-site" / "docs" / "index.md.tmpl"
            target.write_text(
                target.read_text(encoding="utf-8") + "\n@@UNKNOWN_TOKEN@@\n", encoding="utf-8"
            )
            bad_output = Path(tmp) / "bad-output"
            proc_bad = run_command(
                render_args(bad_source, bad_output),
                bad_source,
                offline_env(),
            )
            self.assertNotEqual(proc_bad.returncode, 0)
            self.assertIn("@@UNKNOWN_TOKEN@@", combined(proc_bad))
            self.assertFalse(bad_output.exists())

    def test_rendered_agents_has_single_h1(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-h1-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            self.assertEqual(proc.returncode, 0, combined(proc))
            agents = (project / "AGENTS.md").read_text(encoding="utf-8")
            self.assertTrue(agents.startswith("# DevBase core agent rules\n"))
            self.assertEqual(
                [line for line in agents.splitlines() if line.startswith("# ")],
                ["# DevBase core agent rules"],
            )
            self.assertIn("## Docs-site agent rules", agents)
            self.assertNotIn("\n# Docs-site agent rules", agents)

    def test_rendered_agents_passes_project_markdownlint_when_available(self) -> None:
        markdownlint = shutil.which("markdownlint-cli2")
        if markdownlint is None:
            self.skipTest(
                "optional external verification: markdownlint-cli2 is not installed; "
                "the required single-H1 contract is covered by test_rendered_agents_has_single_h1"
            )
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-markdown-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            self.assertEqual(proc.returncode, 0, combined(proc))
            config_template = (
                REPO / "stacks" / "docs" / "files" / ".markdownlint-cli2.jsonc.tmpl"
            ).read_text(encoding="utf-8")
            config_text = config_template.replace("@@IGNORE_JSON:markdownlint@@", "")
            self.assertEqual(json.loads(config_text)["ignores"], [])
            (project / ".markdownlint-cli2.jsonc").write_text(config_text, encoding="utf-8")
            lint = run_command([markdownlint, "AGENTS.md"], project, offline_env())
            self.assertEqual(lint.returncode, 0, combined(lint))
            self.assertNotIn("MD025", combined(lint))

    def test_vitepress_package_lock_and_mise_pins(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-pins-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            self.assertEqual(proc.returncode, 0, combined(proc))

            package_path = project / "package.json"
            package = json.loads(package_path.read_text(encoding="utf-8"))
            self.assertEqual(package["name"], "docs-demo")
            self.assertTrue(package["private"])
            self.assertEqual(package["type"], "module")
            self.assertEqual(
                package["scripts"],
                {
                    "docs:dev": "vitepress dev docs",
                    "docs:build": "vitepress build docs",
                    "docs:preview": "vitepress preview docs",
                    "docs:llms": "node scripts/generate-llms.mjs",
                },
            )
            self.assertEqual(package["devDependencies"], {"vitepress": "1.6.4"})
            self.assertNotIn("bun", package_path.read_text(encoding="utf-8").lower())

            lock_path = project / "package-lock.json"
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
            self.assertEqual(lock["lockfileVersion"], 3)
            self.assertEqual(lock["name"], "docs-demo")
            self.assertEqual(lock["packages"][""]["name"], "docs-demo")
            self.assertEqual(lock["packages"][""]["devDependencies"], {"vitepress": "1.6.4"})
            self.assertEqual(lock["packages"]["node_modules/vitepress"]["version"], "1.6.4")
            for key in lock["packages"]:
                lowered = key.lower()
                for word in FORBIDDEN_PACKAGE_WORDS:
                    self.assertNotIn(word, lowered, f"lock package {key} contains {word}")

            for path in project.rglob("*"):
                if path.is_file():
                    lowered = path.name.lower()
                    self.assertNotIn("bun.lock", lowered)
                    for word in ("fumadocs", "docusaurus", "electron", "audit-licenses"):
                        self.assertNotIn(word, lowered, f"unexpected file {path}")
            mise_path = project / "mise.toml"
            mise = tomllib.loads(mise_path.read_text(encoding="utf-8"))
            self.assertEqual(mise["tools"], EXPECTED_MISE_TOOLS)
            self.assertEqual(mise["tools"]["node"], "26.15.1")
            self.assertEqual(mise["tools"]["npm:vitepress"], "1.6.4")
            self.assertNotIn("bun", mise["tools"])
            self.assertNotIn("bun", mise_path.read_text(encoding="utf-8").lower())

            rendered = all_text_files(project)
            self.assertNotIn(
                ".github/workflows/devbase-docs-site.yml", rendered, "managed workflow is ci-pack"
            )
            self.assertTrue((project / ".github/workflows/docs.yml").is_file())

    def test_bilingual_docs_pages_counterparts_and_diataxis_trees(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-pages-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            self.assertEqual(proc.returncode, 0, combined(proc))

            docs_root = project / "docs"
            chooser = (docs_root / "index.md").read_text(encoding="utf-8")
            for needle in (
                "en/index.md",
                "ru/index.md",
                "README.md",
                "index.md",
                "VitePress `1.6.4`",
                "Node LTS `26.15.1`",
                "npm",
                "Diátaxis",
                "tutorials/",
                "how-to/",
                "reference/",
                "explanation/",
                "docs/.vitepress/dist/",
                "docs:llms",
                "llms.txt",
                "llms-full.txt",
            ):
                self.assertIn(needle, chooser, f"docs/index.md missing {needle!r}")
            chooser_links = set(local_links(chooser))
            self.assertIn("en/index.md", chooser_links)
            self.assertIn("ru/index.md", chooser_links)

            en_root = docs_root / "en"
            ru_root = docs_root / "ru"
            en_pages = {
                path.relative_to(en_root).as_posix()
                for path in en_root.rglob("*.md")
                if path.is_file()
            }
            ru_pages = {
                path.relative_to(ru_root).as_posix()
                for path in ru_root.rglob("*.md")
                if path.is_file()
            }
            self.assertEqual(en_pages, ru_pages)
            for required in ("README.md", *DIATAXIS_PAGES):
                self.assertIn(required, en_pages)
            for section in DIATAXIS_SECTIONS:
                self.assertTrue(any(page.startswith(f"{section}/") for page in en_pages))
                self.assertTrue(any(page.startswith(f"{section}/") for page in ru_pages))

            en_language = re.compile(r"(?m)^\*\*Language:\*\* English \| \[Русский\]\(([^)]+)\)$")
            ru_language = re.compile(r"(?m)^\*\*Язык:\*\* \[English\]\(([^)]+)\) \| Русский$")
            for relative in sorted(en_pages):
                en_text = (en_root / relative).read_text(encoding="utf-8")
                ru_text = (ru_root / relative).read_text(encoding="utf-8")
                self.assertRegex(en_text, r"(?m)^# \S", f"missing H1 in en/{relative}")
                self.assertRegex(ru_text, r"(?m)^# \S", f"missing H1 in ru/{relative}")
                en_match = en_language.search(en_text)
                ru_match = ru_language.search(ru_text)
                self.assertIsNotNone(en_match, f"missing language marker in en/{relative}")
                self.assertIsNotNone(ru_match, f"missing language marker in ru/{relative}")
                assert en_match is not None and ru_match is not None
                en_target = en_match.group(1)
                ru_target = ru_match.group(1)
                self.assertFalse(en_target.startswith(("/", "http://", "https://")))
                self.assertFalse(ru_target.startswith(("/", "http://", "https://")))
                self.assertEqual(
                    ((en_root / relative).parent / en_target).resolve(),
                    (ru_root / relative).resolve(),
                    f"bad language link in en/{relative}",
                )
                self.assertEqual(
                    ((ru_root / relative).parent / ru_target).resolve(),
                    (en_root / relative).resolve(),
                    f"bad language link in ru/{relative}",
                )
                self.assertEqual(
                    fenced_blocks(en_text),
                    fenced_blocks(ru_text),
                    f"fenced blocks differ between locales for {relative}",
                )
                for text in (en_text, ru_text):
                    self.assertNotIn("@@", text)
                    self.assertEqual(secret_hits(text), [])

            en_index = (en_root / "index.md").read_text(encoding="utf-8")
            ru_index = (ru_root / "index.md").read_text(encoding="utf-8")
            for index_text in (en_index, ru_index):
                links = set(local_links(index_text))
                for section_link in (
                    "tutorials/getting-started.md",
                    "how-to/publish-docs.md",
                    "reference/site-config.md",
                    "explanation/architecture.md",
                ):
                    self.assertIn(section_link, links)
            self.assertIn("README.md", (en_root / "reference/site-config.md").read_text("utf-8"))
            self.assertIn("README.md", (ru_root / "reference/site-config.md").read_text("utf-8"))

            en_combined = "\n".join(
                (en_root / relative).read_text(encoding="utf-8") for relative in sorted(en_pages)
            )
            ru_combined = "\n".join(
                (ru_root / relative).read_text(encoding="utf-8") for relative in sorted(ru_pages)
            )
            for needle in (
                "VitePress `1.6.4`",
                "Node LTS `26.15.1`",
                "npm",
                "package-lock.json",
                "docs:dev",
                "docs:build",
                "docs:preview",
                "docs:llms",
                "VITEPRESS_BASE",
                "DOCS_BASE",
                "/devbase/",
                "docs/.vitepress/dist/",
                "devbase-docs-site.yml",
                "docs.yml",
                "ci.github",
                "pages: read",
                "pages: write",
                "id-token: write",
                "contents: read",
                "github-pages",
                "page_url",
                "NOASSERTION",
                "LGPL",
                "index.md",
                "README.md",
                "Fumadocs",
                "Docusaurus",
                "Electron",
            ):
                self.assertIn(needle, en_combined, f"EN docs missing {needle!r}")
                self.assertIn(needle, ru_combined, f"RU docs missing {needle!r}")
            for forbidden in FORBIDDEN_RENDERED:
                self.assertNotIn(forbidden.lower(), en_combined.lower())
                self.assertNotIn(forbidden.lower(), ru_combined.lower())

    def test_vitepress_config_locales_nav_sidebar_search_and_base(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-config-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            self.assertEqual(proc.returncode, 0, combined(proc))
            config = (project / "docs/.vitepress/config.ts").read_text(encoding="utf-8")
            for needle in (
                "defineConfig",
                "normalizeBase",
                "process.env.VITEPRESS_BASE",
                "process.env.DOCS_BASE",
                "/devbase/",
                "locales:",
                "en:",
                "ru:",
                "label: 'English'",
                "label: 'Русский'",
                "lang: 'en-US'",
                "lang: 'ru-RU'",
                "link: '/en/'",
                "link: '/ru/'",
                "On this page",
                "На этой странице",  # noqa: RUF001 - Russian VitePress label
                "Previous page",
                "Next page",
                "Предыдущая страница",
                "Следующая страница",
                "provider: 'local'",
                "Search documentation",
                "Поиск по документации",
                "No results found for",
                "Ничего не найдено по запросу",
                "Copyright © 2026 Example Organization",
            ):
                self.assertIn(needle, config, f"config.ts missing {needle!r}")
            for locale in ("en", "ru"):
                for link in (
                    f"/{locale}/tutorials/getting-started",
                    f"/{locale}/how-to/publish-docs",
                    f"/{locale}/reference/site-config",
                    f"/{locale}/explanation/architecture",
                ):
                    self.assertIn(link, config)
            self.assertNotIn("ignoreDeadLinks", config)
            self.assertNotIn("algolia", config.lower())
            self.assertNotIn("@@", config)
            self.assertLess(
                config.index("process.env.VITEPRESS_BASE"),
                config.index("process.env.DOCS_BASE"),
            )

    def test_vitepress_config_uses_double_quoted_copyright_for_apostrophe_holder(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-holder-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project, holder="O'Reilly")
            self.assertEqual(proc.returncode, 0, combined(proc))
            config = (project / "docs/.vitepress/config.ts").read_text(encoding="utf-8")
            self.assertEqual(config.count('copyright: "Copyright © 2026 O\'Reilly"'), 3)
            self.assertNotIn("copyright: 'Copyright", config)
            self.assertNotIn("@@", config)

    def test_pages_caller_is_project_owned_and_guidance_covers_contract(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-pages-ci-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            self.assertEqual(proc.returncode, 0, combined(proc))
            caller_path = project / ".github/workflows/docs.yml"
            self.assertTrue(caller_path.is_file())
            caller = caller_path.read_text(encoding="utf-8")
            uses = re.findall(r"(?m)^\s*uses:\s*(\S+)", caller)
            self.assertEqual(uses, ["./.github/workflows/devbase-docs-site.yml"])
            self.assertTrue(all(not use.startswith("actions/") for use in uses))
            self.assertTrue(all("@" not in use for use in uses))
            self.assertIn(ZIZMOR_IGNORE, caller)
            self.assertNotIn("actions/", caller)
            self.assertNotIn("workflow_call", caller)
            self.assertRegex(caller, r"(?ms)^on:\n(?:.*\n)*?  push:\n    branches:\n      - main")
            self.assertIn("workflow_dispatch:", caller)
            top, job = caller.split("jobs:", 1)
            self.assertRegex(top, r"(?ms)^permissions:\n  contents: read$")
            self.assertNotIn("pages: write", top)
            self.assertIn("  docs-site:\n", job)
            self.assertIn(
                "    permissions:\n"
                "      contents: read\n"
                "      pages: write\n"
                "      id-token: write\n",
                job,
            )

            readme = (project / "README.md").read_text(encoding="utf-8")
            docs_texts = [
                (project / "docs/index.md").read_text(encoding="utf-8"),
                *all_text_files(project / "docs/en").values(),
                *all_text_files(project / "docs/ru").values(),
            ]
            guidance = "\n".join([readme, *docs_texts])
            lowered = guidance.lower()
            for needle in (
                "github actions",
                "devbase-docs-site.yml",
                "docs.yml",
                "ci.github",
                "contents: read",
                "pages: read",
                "pages: write",
                "id-token: write",
                "github-pages",
                "page_url",
                "third-party actions in managed workflows",
                "local `./`",
                "full commit sha",
                "immutable",
                "advisories",
                "vitepress_base",
                "docs/.vitepress/dist",
                "npm ci",
                "npm run docs:build",
                "noassertion",
                "lgpl",
                "conventional commits 1.0.0",
            ):
                self.assertIn(needle, lowered, f"Pages guidance missing {needle!r}")
            self.assertIsNone(re.search(r"\b[0-9a-f]{40}\b", guidance))
            self.assertNotIn("workflow_call", lowered)
            self.assertNotIn("actions/checkout@", lowered)
            self.assertNotIn("actions/configure-pages@", lowered)

    def test_optional_llms_generator_is_offline_deterministic_and_env_driven(self) -> None:
        node = shutil.which("node")
        self.assertIsNotNone(node, "node is required to execute scripts/generate-llms.mjs")
        assert node is not None
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-llms-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            self.assertEqual(proc.returncode, 0, combined(proc))
            fixture_page = project / "docs/en/tutorials/fixture.md"
            fixture_page.write_text(
                "# Fixture page\n\n"
                "**Language:** English | [Русский](../../ru/tutorials/fixture.md)\n\n"
                "```bash\n"
                "echo ignored-code-line\n"
                "```\n\n"
                "Deterministic fixture description for llms.\n",
                encoding="utf-8",
            )
            script_path = project / "scripts/generate-llms.mjs"
            self.assertTrue(script_path.is_file())
            script_text = script_path.read_text(encoding="utf-8")
            imports = re.findall(r"(?m)^import .* from ['\"]([^'\"]+)['\"]", script_text)
            self.assertEqual(imports, ["node:fs", "node:path", "node:url"])
            for forbidden in ("node:http", "node:https", "node:net", "fetch(", "XMLHttpRequest"):
                self.assertNotIn(forbidden, script_text)

            taskfile = (project / "taskfile.yml").read_text(encoding="utf-8")
            gates = (project / ".devbase/gates.toml").read_text(encoding="utf-8")
            self.assertNotIn("docs:llms", taskfile)
            self.assertNotIn("docs:llms", gates)
            self.assertFalse((project / "scripts/audit-licenses.mjs").exists())

            dist = project / "docs/.vitepress/dist"
            env = offline_env()
            first = run_command([node, "scripts/generate-llms.mjs"], project, env)
            self.assertEqual(first.returncode, 0, combined(first))
            index_path = dist / "llms.txt"
            full_path = dist / "llms-full.txt"
            self.assertTrue(index_path.is_file())
            self.assertTrue(full_path.is_file())
            index_bytes = index_path.read_bytes()
            full_bytes = full_path.read_bytes()
            second = run_command([node, "scripts/generate-llms.mjs"], project, env)
            self.assertEqual(second.returncode, 0, combined(second))
            self.assertEqual(index_path.read_bytes(), index_bytes)
            self.assertEqual(full_path.read_bytes(), full_bytes)

            index_text = index_bytes.decode("utf-8")
            full_text = full_bytes.decode("utf-8")
            for needle in (
                "# docs-demo documentation",
                "> Documentation for docs-demo (English and Russian).",
                "## English",
                "## Русский",
                "[docs-demo documentation (English)]"
                "(https://example.invalid/devbase/en/): Documentation for docs-demo",
                "(https://example.invalid/devbase/en/tutorials/getting-started.html)",
                "[Fixture page](https://example.invalid/devbase/en/tutorials/fixture.html): "
                "Deterministic fixture description for llms.",
                "(https://example.invalid/devbase/ru/)",
                "(https://example.invalid/devbase/ru/tutorials/getting-started.html)",
            ):
                self.assertIn(needle, index_text)
            self.assertNotIn("ignored-code-line", index_text)
            for needle in (
                "# docs-demo documentation (full text)",
                "## English",
                "## Русский",
                "<!-- source: docs/en/index.md -->",
                "<!-- url: https://example.invalid/devbase/en/ -->",
                "<!-- source: docs/ru/tutorials/getting-started.md -->",
                "# Getting started",
                "# Начало работы",
                "Deterministic fixture description for llms.",
                "echo ignored-code-line",
            ):
                self.assertIn(needle, full_text)
            for text in (index_text, full_text):
                self.assertNotIn("@@", text)
                self.assertEqual(secret_hits(text), [])

            custom_env = offline_env(
                {
                    "VITEPRESS_BASE": "custom/base",
                    "DOCS_BASE": "/ignored/",
                    "DOCS_ORIGIN": "https://docs.example.test/",
                }
            )
            custom = run_command([node, "scripts/generate-llms.mjs"], project, custom_env)
            self.assertEqual(custom.returncode, 0, combined(custom))
            custom_index = index_path.read_text(encoding="utf-8")
            self.assertIn(
                "(https://docs.example.test/custom/base/en/tutorials/getting-started.html)",
                custom_index,
            )
            self.assertIn("(https://docs.example.test/custom/base/ru/)", custom_index)
            self.assertNotIn("ignored", custom_index)

            docs_base_env = offline_env(
                {
                    "DOCS_BASE": "repo",
                    "DOCS_ORIGIN": "https://docs.example.test",
                }
            )
            docs_base = run_command([node, "scripts/generate-llms.mjs"], project, docs_base_env)
            self.assertEqual(docs_base.returncode, 0, combined(docs_base))
            docs_base_index = index_path.read_text(encoding="utf-8")
            self.assertIn("(https://docs.example.test/repo/en/)", docs_base_index)
            self.assertIn(
                "(https://docs.example.test/repo/en/tutorials/getting-started.html)",
                docs_base_index,
            )
            self.assertNotIn("custom/base", docs_base_index)

    def test_skeleton_config_gates_taskfile_and_full_gate(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-skeleton-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            self.assertEqual(proc.returncode, 0, combined(proc))

            config = tomllib.loads((project / ".devbase/config.toml").read_text("utf-8"))
            self.assertEqual(
                config["devbase"],
                {
                    "profiles": ["core", "docs", "ci"],
                    "components": [],
                    "exclude_components": [],
                    "extensions": [],
                },
            )
            self.assertEqual(
                config["license"],
                {
                    "copyright_holder": "Example Organization",
                    "copyright_year": "2026",
                    "policy": {"allow": [], "deny": []},
                },
            )
            self.assertNotIn("spdx", config["license"])
            self.assertEqual(config["overrides"]["exclude"], [])
            self.assertEqual(config["overrides"]["excluded_tools"], [])
            self.assertEqual(
                config["overrides"]["paths"],
                {"markdownlint": [], "mdformat": [], "ryl": [], "tombi": []},
            )

            gates = tomllib.loads((project / ".devbase/gates.toml").read_text("utf-8"))
            self.assertEqual(gates["profile_checks"], EXPECTED_PROFILE_CHECKS)
            for key in ("required", "fast", "pre-push", "full"):
                self.assertIsInstance(gates[key], list)
                self.assertEqual(len(gates[key]), len(set(gates[key])), f"duplicate in {key}")
            self.assertEqual(set(gates["required"]), EXPECTED_REQUIRED)
            self.assertEqual(set(gates["fast"]), EXPECTED_FAST)
            self.assertEqual(
                set(gates["pre-push"]),
                {*EXPECTED_FAST, "test", "dev:check-core-license-policy"},
            )
            self.assertEqual(set(gates["full"]), EXPECTED_REQUIRED)
            self.assertNotIn("test", gates["fast"])
            self.assertNotIn("dev:check-core-license-policy", gates["fast"])
            for mapped in EXPECTED_PROFILE_CHECKS.values():
                self.assertIn(mapped, gates["full"])
            self.assertIn("test", gates["full"])
            self.assertIn("dev:check-core-license-policy", gates["pre-push"])
            self.assertNotIn("core.secrets", gates["profile_checks"])
            self.assertNotIn("core.vulnerabilities", gates["profile_checks"])
            gates_text = (project / ".devbase/gates.toml").read_text(encoding="utf-8")
            for forbidden in FORBIDDEN_RENDERED:
                self.assertNotIn(forbidden.lower(), gates_text.lower())

            taskfile = (project / "taskfile.yml").read_text(encoding="utf-8")
            self.assertIn(
                "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'",
                taskfile,
            )
            self.assertIn("flatten: true", taskfile)
            self.assertNotIn(".devbase/taskfile.yml", taskfile)
            self.assertNotIn("docs:llms", taskfile)
            self.assertNotIn("core.secrets", taskfile.lower())
            self.assertNotIn("core.vulnerabilities", taskfile.lower())
            self.assertIn("task: dev:setup", task_block(taskfile, "hooks"))
            self.assertIn("npm run docs:build", task_block(taskfile, "test"))
            self.assertIn("task --offline dev:check", task_block(taskfile, "devbase-check"))
            self.assertIn("lefthook validate", task_block(taskfile, "lefthook-validate"))
            self.assertEqual(task_calls(task_block(taskfile, "fast")), EXPECTED_FAST)
            self.assertEqual(
                task_calls(task_block(taskfile, "pre-push")),
                {"fast", "test", "dev:check-core-license-policy"},
            )
            self.assertEqual(
                task_calls(task_block(taskfile, "full")),
                {"fast", "test", "dev:check-core-license-policy"},
            )
            self.assertLessEqual(set(gates["full"]), expand_tasks(taskfile, "full"))
            self.assertTrue(
                {
                    "hooks",
                    "test",
                    "devbase-check",
                    "lefthook-validate",
                    "fast",
                    "pre-push",
                    "full",
                }
                <= set(re.findall(r"(?m)^  ([A-Za-z0-9_-]+):\s*$", taskfile))
            )

    def test_documented_fresh_render_flow_runs_setup_then_checks(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-quickstart-") as tmp:
            root = Path(tmp)
            env = offline_env()
            env["XDG_CACHE_HOME"] = str(root / "cache")
            source = make_fixture_source(root)
            project = root / "project"
            proc = render_docs_site(project, devbase_source=str(source))
            self.assertEqual(proc.returncode, 0, combined(proc))

            readme = (project / "README.md").read_text(encoding="utf-8")
            setup = readme.split("## Setup", 1)[1].split("```bash", 1)[1].split("```", 1)[0]
            setup_lines = [line.strip() for line in setup.splitlines() if line.strip()]
            self.assertEqual(setup_lines[0], "task dev:setup -- --target-commit <full-sha>")
            self.assertEqual(setup_lines[1], "task dev:check")
            self.assertNotIn("task dev:sync", setup_lines)
            self.assertIn("npm ci", setup_lines)
            self.assertIn("https://github.com/kisev/devbase.git", readme)
            self.assertIn("runs the DevBase drift check", readme)
            self.assertNotIn("DEVBASE_SOURCE", readme)
            self.assertNotIn("task fast runs sync", readme.lower())

            gate_checks = (
                readme.split("## Gate checks", 1)[1].split("```bash", 1)[1].split("```", 1)[0]
            )
            gate_lines = [line.strip() for line in gate_checks.splitlines() if line.strip()]
            for expected_task in (
                "task dev:sync",
                "task dev:check",
                "task fast",
                "task pre-push",
                "task full",
            ):
                self.assertIn(expected_task, gate_lines)

            before_sync = set(snapshot_tree(project))
            self.assertIn(".github/workflows/docs.yml", before_sync)
            self.assertNotIn(".github/workflows/devbase-docs-site.yml", before_sync)
            git(project, "init", "-q")
            source_commit = git(source, "rev-parse", "HEAD")
            source_digest = hashlib.sha256(
                (source / "remote/taskfile.yml").read_bytes()
            ).hexdigest()
            sync = run_command(
                [
                    sys.executable,
                    str(source / "scripts/devbase.py"),
                    "setup",
                    "--ref",
                    "main",
                    "--project",
                    str(project),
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
            self.assertIn(
                "task --offline dev:hook", (project / ".git/hooks/pre-commit").read_text()
            )
            for relative in (
                ".devbase/manifest.json",
                ".github/workflows/devbase-fast.yml",
                ".github/workflows/devbase-pre-push.yml",
                ".github/workflows/devbase-full.yml",
                ".github/workflows/devbase-docs-site.yml",
                ".github/actions/devbase-setup/action.yml",
            ):
                self.assertTrue((project / relative).is_file(), f"missing {relative}")
            manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["schema_version"], 3)
            self.assertRegex(manifest["runtime_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(
                {p.name for p in (project / ".devbase").iterdir()},
                {"config.toml", "gates.toml", "manifest.json"},
            )
            self.assertEqual(manifest["profiles"], ["core", "docs", "ci"])
            self.assertNotIn(".github/workflows/docs.yml", manifest["files"])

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
            self.assertIn("OK", check.stdout.splitlines())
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

    def test_rendered_fixture_syncs_checks_and_validates_gates(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-sync-") as tmp:
            root = Path(tmp)
            env = offline_env()
            env["XDG_CACHE_HOME"] = str(root / "cache")
            source = make_fixture_source(root)
            project = root / "project"
            proc = render_docs_site(project, devbase_source=str(source))
            self.assertEqual(proc.returncode, 0, combined(proc))
            caller_path = project / ".github/workflows/docs.yml"
            original_caller = caller_path.read_bytes()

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
            manifest_path = project / ".devbase/manifest.json"
            self.assertTrue(manifest_path.is_file())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["schema_version"], 3)
            self.assertRegex(manifest["runtime_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(
                {p.name for p in (project / ".devbase").iterdir()},
                {"config.toml", "gates.toml", "manifest.json"},
            )
            self.assertEqual(manifest["profiles"], ["core", "docs", "ci"])
            self.assertEqual(
                set(manifest["components"]),
                {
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
                    "ci.actionlint",
                    "ci.zizmor",
                    "ci.github",
                },
            )
            managed = set(manifest["files"])
            self.assertIn(".github/workflows/devbase-docs-site.yml", managed)
            self.assertIn(".github/workflows/devbase-fast.yml", managed)
            self.assertNotIn(".devbase/devbase.py", managed)
            self.assertIn("LICENSE", managed)
            self.assertNotIn(".github/workflows/docs.yml", managed)
            self.assertEqual(caller_path.read_bytes(), original_caller)
            managed_workflow = (project / ".github/workflows/devbase-docs-site.yml").read_text(
                encoding="utf-8"
            )
            self.assertIn("# Managed by DevBase (profile: ci).", managed_workflow)
            self.assertTrue((project / ".github/actions/devbase-setup/action.yml").is_file())

            edited_caller = original_caller + b"# project-owned caller edit\n"
            caller_path.write_bytes(edited_caller)
            second_sync = run_command(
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
            self.assertEqual(second_sync.returncode, 0, combined(second_sync))
            self.assertIn("No changes", second_sync.stdout)
            self.assertEqual(caller_path.read_bytes(), edited_caller)

            check = run_command(
                [
                    sys.executable,
                    str(source / "scripts/devbase.py"),
                    "check",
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
            self.assertEqual(check.returncode, 0, combined(check))
            self.assertIn("OK", check.stdout.splitlines())
            gates = run_command(
                [
                    sys.executable,
                    str(source / "scripts/devbase.py"),
                    "gates",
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
            self.assertEqual(gates.returncode, 0, combined(gates))
            self.assertEqual(gates.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
