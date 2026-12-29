"""Offline contract tests for the VitePress docs-site bootstrap template."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import tomllib
from pathlib import Path

import pytest

from tests.bootstrap_checks import (
    CONVENTIONAL_TYPES,
    SECRET_PATTERNS,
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
    "aqua:j178/prek": "0.6.2",
    "python": "3.15.3",
    "node": "26.15.1",
    "gitleaks": "8.30.1",
    "trivy": "0.77.0",
    "aqua:jqlang/jq": "1.8.2",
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
    "core.prek-validate": "prek-validate",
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
EXPECTED_FAST = {"devbase-check", "prek-validate", *EXPECTED_DOCS_TASKS, *EXPECTED_CI_TASKS}
EXPECTED_REQUIRED = {
    *EXPECTED_FAST,
    "dev:check-core-license-policy",
    "test",
}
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


class TestDocsSiteTemplateContract:
    def test_template_tree_renders_deterministically_and_fails_closed(self) -> None:
        actual = {
            path.relative_to(TEMPLATE).as_posix() for path in TEMPLATE.rglob("*") if path.is_file()
        }
        assert actual == TEMPLATE_FILES
        assert "AGENTS.md" not in actual
        assert not (TEMPLATE / "AGENTS.md").exists()
        assert not (TEMPLATE / ".github/workflows/devbase-docs-site.yml").exists()
        assert AGENT.is_file()
        assert CORE_AGENT.is_file()
        for relative in actual:
            lowered = relative.lower()
            for word in (*FORBIDDEN_PACKAGE_WORDS, "bun.lock", "audit-licenses"):
                assert word not in lowered, f"template path {relative} uses {word}"

        template_texts = all_text_files(TEMPLATE)
        template_texts["templates/agents/docs-site.md"] = AGENT.read_text(encoding="utf-8")
        placeholders: set[str] = set()
        for relative, text in template_texts.items():
            placeholders.update(re.findall(r"@@[^@\r\n]*@@", text))
            for line in text.splitlines():
                if not relative.endswith((".json", ".json.tmpl")):
                    assert len(line) <= 120, f"long line in {relative}"
            assert secret_hits(text) == [], f"secret material in {relative}"
            assert "2 moderate" not in text, f"hard-coded audit counts in {relative}"
            assert "1 critical" not in text, f"hard-coded audit counts in {relative}"
        assert placeholders == SUPPORTED_PLACEHOLDERS
        assert AGENT.read_text(encoding="utf-8").count("@@PROJECT_NAME@@") == 1

        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-render-") as tmp:
            first = Path(tmp) / "first"
            second = Path(tmp) / "second"
            proc_one = render_docs_site(first)
            proc_two = render_docs_site(second)
            assert proc_one.returncode == 0, combined(proc_one)
            assert proc_two.returncode == 0, combined(proc_two)
            snapshot_one = snapshot_tree(first)
            assert snapshot_one == snapshot_tree(second)
            assert "AGENTS.md" in snapshot_one
            assert not any(path.endswith(".tmpl") for path in snapshot_one), (
                "rendered tree must strip .tmpl suffixes"
            )
            for relative, raw in snapshot_one.items():
                text = raw.decode("utf-8")
                assert "@@" not in text, f"unresolved placeholder in {relative}"
                assert secret_hits(text) == [], f"secret material in rendered {relative}"
                lowered = text.lower()
                for forbidden in FORBIDDEN_RENDERED:
                    assert forbidden.lower() not in lowered, f"{forbidden!r} in rendered {relative}"
            rendered_texts = {key: raw.decode("utf-8") for key, raw in snapshot_one.items()}
            assert rendered_texts["README.md"].startswith("# docs-demo documentation site\n")
            chooser = rendered_texts["CHANGELOG.md"]
            assert "(changelog/en.md)" in chooser
            assert "(changelog/ru.md)" in chooser
            en_changelog = rendered_texts["changelog/en.md"]
            ru_changelog = rendered_texts["changelog/ru.md"]
            assert "(ru.md)" in en_changelog
            assert "(en.md)" in ru_changelog
            assert "docs-demo" in en_changelog
            assert "docs-demo" in ru_changelog
            for changelog_text in (en_changelog, ru_changelog):
                assert "## [Unreleased]" in changelog_text
                assert "### Added" in changelog_text
            assert "source =" not in rendered_texts[".devbase/config.toml"]
            assert "Example Organization" in rendered_texts["docs/.vitepress/config.ts"]
            assert '"name": "docs-demo"' in rendered_texts["package.json"]
            rendered_agents = rendered_texts["AGENTS.md"]
            assert [line for line in rendered_agents.splitlines() if line.startswith("# ")] == [
                "# DevBase core agent rules"
            ]
            assert "## Docs-site agent rules" in rendered_agents
            assert "\n# Docs-site agent rules" not in rendered_agents
            assert rendered_agents.index("# DevBase core agent rules") < rendered_agents.index(
                "## Docs-site agent rules"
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
                assert needle in flat_agents, f"AGENTS.md missing {needle!r}"
            for commit_type in CONVENTIONAL_TYPES:
                assert f"`{commit_type}`" in rendered_agents
            assert "Conventional Commits 1.0.0" in rendered_texts["README.md"]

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
            assert proc_bad.returncode != 0
            assert "@@UNKNOWN_TOKEN@@" in combined(proc_bad)
            assert not bad_output.exists()

    def test_rendered_agents_has_single_h1(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-h1-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            assert proc.returncode == 0, combined(proc)
            agents = (project / "AGENTS.md").read_text(encoding="utf-8")
            assert agents.startswith("# DevBase core agent rules\n")
            assert [line for line in agents.splitlines() if line.startswith("# ")] == [
                "# DevBase core agent rules"
            ]
            assert "## Docs-site agent rules" in agents
            assert "\n# Docs-site agent rules" not in agents

    def test_rendered_agents_passes_project_markdownlint_when_available(self) -> None:
        markdownlint = shutil.which("markdownlint-cli2")
        if markdownlint is None:
            pytest.skip(
                "optional external verification: markdownlint-cli2 is not installed; "
                "the required single-H1 contract is covered by test_rendered_agents_has_single_h1"
            )
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-markdown-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            assert proc.returncode == 0, combined(proc)
            config_template = (
                REPO / "stacks" / "docs" / "files" / ".markdownlint-cli2.jsonc.tmpl"
            ).read_text(encoding="utf-8")
            config_text = config_template.replace("@@IGNORE_JSON:markdownlint@@", "")
            assert json.loads(config_text)["ignores"] == []
            (project / ".markdownlint-cli2.jsonc").write_text(config_text, encoding="utf-8")
            lint = run_command([markdownlint, "AGENTS.md"], project, offline_env())
            assert lint.returncode == 0, combined(lint)
            assert "MD025" not in combined(lint)

    def test_vitepress_package_lock_and_mise_pins(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-pins-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            assert proc.returncode == 0, combined(proc)

            package_path = project / "package.json"
            package = json.loads(package_path.read_text(encoding="utf-8"))
            assert package["name"] == "docs-demo"
            assert package["private"]
            assert package["type"] == "module"
            assert package["scripts"] == (
                {
                    "docs:dev": "vitepress dev docs",
                    "docs:build": "vitepress build docs",
                    "docs:preview": "vitepress preview docs",
                    "docs:llms": "node scripts/generate-llms.mjs",
                }
            )
            assert package["devDependencies"] == {"vitepress": "1.6.4"}
            assert "bun" not in package_path.read_text(encoding="utf-8").lower()

            lock_path = project / "package-lock.json"
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
            assert lock["lockfileVersion"] == 3
            assert lock["name"] == "docs-demo"
            assert lock["packages"][""]["name"] == "docs-demo"
            assert lock["packages"][""]["devDependencies"] == {"vitepress": "1.6.4"}
            assert lock["packages"]["node_modules/vitepress"]["version"] == "1.6.4"
            for key in lock["packages"]:
                lowered = key.lower()
                for word in FORBIDDEN_PACKAGE_WORDS:
                    assert word not in lowered, f"lock package {key} contains {word}"

            for path in project.rglob("*"):
                if path.is_file():
                    lowered = path.name.lower()
                    assert "bun.lock" not in lowered
                    for word in ("fumadocs", "docusaurus", "electron", "audit-licenses"):
                        assert word not in lowered, f"unexpected file {path}"
            mise_path = project / "mise.toml"
            mise = tomllib.loads(mise_path.read_text(encoding="utf-8"))
            assert mise["tools"] == EXPECTED_MISE_TOOLS
            assert mise["tools"]["node"] == "26.15.1"
            assert mise["tools"]["npm:vitepress"] == "1.6.4"
            assert "bun" not in mise["tools"]
            assert "bun" not in mise_path.read_text(encoding="utf-8").lower()

            rendered = all_text_files(project)
            assert ".github/workflows/devbase-docs-site.yml" not in rendered, (
                "managed workflow is ci-pack"
            )
            assert (project / ".github/workflows/docs.yml").is_file()

    def test_bilingual_docs_pages_counterparts_and_diataxis_trees(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-pages-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            assert proc.returncode == 0, combined(proc)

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
                assert needle in chooser, f"docs/index.md missing {needle!r}"
            chooser_links = set(local_links(chooser))
            assert "en/index.md" in chooser_links
            assert "ru/index.md" in chooser_links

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
            assert en_pages == ru_pages
            for required in ("README.md", *DIATAXIS_PAGES):
                assert required in en_pages
            for section in DIATAXIS_SECTIONS:
                assert any(page.startswith(f"{section}/") for page in en_pages)
                assert any(page.startswith(f"{section}/") for page in ru_pages)

            en_language = re.compile(r"(?m)^\*\*Language:\*\* English \| \[Русский\]\(([^)]+)\)$")
            ru_language = re.compile(r"(?m)^\*\*Язык:\*\* \[English\]\(([^)]+)\) \| Русский$")
            for relative in sorted(en_pages):
                en_text = (en_root / relative).read_text(encoding="utf-8")
                ru_text = (ru_root / relative).read_text(encoding="utf-8")
                assert re.search(r"(?m)^# \S", en_text) is not None, f"missing H1 in en/{relative}"
                assert re.search(r"(?m)^# \S", ru_text) is not None, f"missing H1 in ru/{relative}"
                en_match = en_language.search(en_text)
                ru_match = ru_language.search(ru_text)
                assert en_match is not None, f"missing language marker in en/{relative}"
                assert ru_match is not None, f"missing language marker in ru/{relative}"
                assert en_match is not None and ru_match is not None
                en_target = en_match.group(1)
                ru_target = ru_match.group(1)
                assert not en_target.startswith(("/", "http://", "https://"))
                assert not ru_target.startswith(("/", "http://", "https://"))
                assert ((en_root / relative).parent / en_target).resolve() == (
                    ru_root / relative
                ).resolve(), f"bad language link in en/{relative}"
                assert ((ru_root / relative).parent / ru_target).resolve() == (
                    en_root / relative
                ).resolve(), f"bad language link in ru/{relative}"
                assert fenced_blocks(en_text) == fenced_blocks(ru_text), (
                    f"fenced blocks differ between locales for {relative}"
                )
                for text in (en_text, ru_text):
                    assert "@@" not in text
                    assert secret_hits(text) == []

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
                    assert section_link in links
            assert "README.md" in (en_root / "reference/site-config.md").read_text("utf-8")
            assert "README.md" in (ru_root / "reference/site-config.md").read_text("utf-8")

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
                assert needle in en_combined, f"EN docs missing {needle!r}"
                assert needle in ru_combined, f"RU docs missing {needle!r}"
            for forbidden in FORBIDDEN_RENDERED:
                assert forbidden.lower() not in en_combined.lower()
                assert forbidden.lower() not in ru_combined.lower()

    def test_vitepress_config_locales_nav_sidebar_search_and_base(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-config-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            assert proc.returncode == 0, combined(proc)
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
                assert needle in config, f"config.ts missing {needle!r}"
            for locale in ("en", "ru"):
                for link in (
                    f"/{locale}/tutorials/getting-started",
                    f"/{locale}/how-to/publish-docs",
                    f"/{locale}/reference/site-config",
                    f"/{locale}/explanation/architecture",
                ):
                    assert link in config
            assert "ignoreDeadLinks" not in config
            assert "algolia" not in config.lower()
            assert "@@" not in config
            assert config.index("process.env.VITEPRESS_BASE") < config.index(
                "process.env.DOCS_BASE"
            )

    def test_vitepress_config_uses_double_quoted_copyright_for_apostrophe_holder(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-holder-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project, holder="O'Reilly")
            assert proc.returncode == 0, combined(proc)
            config = (project / "docs/.vitepress/config.ts").read_text(encoding="utf-8")
            assert config.count('copyright: "Copyright © 2026 O\'Reilly"') == 3
            assert "copyright: 'Copyright" not in config
            assert "@@" not in config

    def test_pages_caller_is_project_owned_and_guidance_covers_contract(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-pages-ci-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            assert proc.returncode == 0, combined(proc)
            caller_path = project / ".github/workflows/docs.yml"
            assert caller_path.is_file()
            caller = caller_path.read_text(encoding="utf-8")
            uses = re.findall(r"(?m)^\s*uses:\s*(\S+)", caller)
            assert uses == ["./.github/workflows/devbase-docs-site.yml"]
            assert all(not use.startswith("actions/") for use in uses)
            assert all("@" not in use for use in uses)
            assert ZIZMOR_IGNORE in caller
            assert "actions/" not in caller
            assert "workflow_call" not in caller
            assert (
                re.search(r"(?ms)^on:\n(?:.*\n)*?  push:\n    branches:\n      - main", caller)
                is not None
            )
            assert "workflow_dispatch:" in caller
            top, job = caller.split("jobs:", 1)
            assert re.search(r"(?ms)^permissions:\n  contents: read$", top) is not None
            assert "pages: write" not in top
            assert "  docs-site:\n" in job
            assert (
                "    permissions:\n"
                "      contents: read\n"
                "      pages: write\n"
                "      id-token: write\n"
            ) in job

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
                assert needle in lowered, f"Pages guidance missing {needle!r}"
            assert re.search(r"\b[0-9a-f]{40}\b", guidance) is None
            assert "workflow_call" not in lowered
            assert "actions/checkout@" not in lowered
            assert "actions/configure-pages@" not in lowered

    def test_optional_llms_generator_is_offline_deterministic_and_env_driven(self) -> None:
        node = shutil.which("node")
        assert node is not None, "node is required to execute scripts/generate-llms.mjs"
        assert node is not None
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-llms-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            assert proc.returncode == 0, combined(proc)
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
            assert script_path.is_file()
            script_text = script_path.read_text(encoding="utf-8")
            imports = re.findall(r"(?m)^import .* from ['\"]([^'\"]+)['\"]", script_text)
            assert imports == ["node:fs", "node:path", "node:url"]
            for forbidden in ("node:http", "node:https", "node:net", "fetch(", "XMLHttpRequest"):
                assert forbidden not in script_text

            taskfile = (project / "taskfile.yml").read_text(encoding="utf-8")
            gates = (project / ".devbase/gates.toml").read_text(encoding="utf-8")
            assert "docs:llms" not in taskfile
            assert "docs:llms" not in gates
            assert not (project / "scripts/audit-licenses.mjs").exists()

            dist = project / "docs/.vitepress/dist"
            env = offline_env()
            first = run_command([node, "scripts/generate-llms.mjs"], project, env)
            assert first.returncode == 0, combined(first)
            index_path = dist / "llms.txt"
            full_path = dist / "llms-full.txt"
            assert index_path.is_file()
            assert full_path.is_file()
            index_bytes = index_path.read_bytes()
            full_bytes = full_path.read_bytes()
            second = run_command([node, "scripts/generate-llms.mjs"], project, env)
            assert second.returncode == 0, combined(second)
            assert index_path.read_bytes() == index_bytes
            assert full_path.read_bytes() == full_bytes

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
                assert needle in index_text
            assert "ignored-code-line" not in index_text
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
                assert needle in full_text
            for text in (index_text, full_text):
                assert "@@" not in text
                assert secret_hits(text) == []

            custom_env = offline_env(
                {
                    "VITEPRESS_BASE": "custom/base",
                    "DOCS_BASE": "/ignored/",
                    "DOCS_ORIGIN": "https://docs.example.test/",
                }
            )
            custom = run_command([node, "scripts/generate-llms.mjs"], project, custom_env)
            assert custom.returncode == 0, combined(custom)
            custom_index = index_path.read_text(encoding="utf-8")
            assert (
                "(https://docs.example.test/custom/base/en/tutorials/getting-started.html)"
                in custom_index
            )
            assert "(https://docs.example.test/custom/base/ru/)" in custom_index
            assert "ignored" not in custom_index

            docs_base_env = offline_env(
                {
                    "DOCS_BASE": "repo",
                    "DOCS_ORIGIN": "https://docs.example.test",
                }
            )
            docs_base = run_command([node, "scripts/generate-llms.mjs"], project, docs_base_env)
            assert docs_base.returncode == 0, combined(docs_base)
            docs_base_index = index_path.read_text(encoding="utf-8")
            assert "(https://docs.example.test/repo/en/)" in docs_base_index
            assert (
                "(https://docs.example.test/repo/en/tutorials/getting-started.html)"
                in docs_base_index
            )
            assert "custom/base" not in docs_base_index

    def test_skeleton_config_gates_taskfile_and_full_gate(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-skeleton-") as tmp:
            project = Path(tmp) / "project"
            proc = render_docs_site(project)
            assert proc.returncode == 0, combined(proc)

            config = tomllib.loads((project / ".devbase/config.toml").read_text("utf-8"))
            assert config["devbase"] == (
                {
                    "profiles": ["core", "docs", "ci"],
                    "components": [],
                    "exclude_components": [],
                    "extensions": [],
                }
            )
            assert config["license"] == (
                {
                    "copyright_holder": "Example Organization",
                    "copyright_year": "2026",
                }
            )
            assert "spdx" not in config["license"]
            assert config["overrides"]["exclude"] == []
            assert config["overrides"]["excluded_tools"] == []
            assert config["overrides"]["paths"] == {
                "markdownlint": [],
                "mdformat": [],
                "ryl": [],
                "tombi": [],
            }

            gates = tomllib.loads((project / ".devbase/gates.toml").read_text("utf-8"))
            assert gates["profile_checks"] == EXPECTED_PROFILE_CHECKS
            for key in ("required", "fast", "pre-push", "full"):
                assert isinstance(gates[key], list)
                assert len(gates[key]) == len(set(gates[key])), f"duplicate in {key}"
            assert set(gates["required"]) == EXPECTED_REQUIRED
            assert set(gates["fast"]) == EXPECTED_FAST
            assert set(gates["pre-push"]) == {
                *EXPECTED_FAST,
                "test",
                "dev:check-core-license-policy",
            }
            assert set(gates["full"]) == EXPECTED_REQUIRED
            assert "test" not in gates["fast"]
            assert "dev:check-core-license-policy" not in gates["fast"]
            for mapped in EXPECTED_PROFILE_CHECKS.values():
                assert mapped in gates["full"]
            assert "test" in gates["full"]
            assert "dev:check-core-license-policy" in gates["pre-push"]
            assert "core.secrets" not in gates["profile_checks"]
            assert "core.vulnerabilities" not in gates["profile_checks"]
            gates_text = (project / ".devbase/gates.toml").read_text(encoding="utf-8")
            for forbidden in FORBIDDEN_RENDERED:
                assert forbidden.lower() not in gates_text.lower()

            taskfile = (project / "taskfile.yml").read_text(encoding="utf-8")
            assert (
                "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'"
                in taskfile
            )
            assert "flatten: true" in taskfile
            assert ".devbase/taskfile.yml" not in taskfile
            assert "docs:llms" not in taskfile
            assert "core.secrets" not in taskfile.lower()
            assert "core.vulnerabilities" not in taskfile.lower()
            assert "task: dev:setup" in task_block(taskfile, "hooks")
            assert "npm run docs:build" in task_block(taskfile, "test")
            assert "task --offline dev:check" in task_block(taskfile, "devbase-check")
            assert "prek validate-config .pre-commit-config.yaml" in task_block(
                taskfile, "prek-validate"
            )
            assert task_calls(task_block(taskfile, "fast")) == EXPECTED_FAST
            assert task_calls(task_block(taskfile, "pre-push")) == {
                "fast",
                "test",
                "dev:check-core-license-policy",
            }
            assert task_calls(task_block(taskfile, "full")) == {
                "fast",
                "test",
                "dev:check-core-license-policy",
            }
            assert set(gates["full"]) <= expand_tasks(taskfile, "full")
            assert {
                "hooks",
                "test",
                "devbase-check",
                "prek-validate",
                "fast",
                "pre-push",
                "full",
            } <= set(re.findall(r"(?m)^  ([A-Za-z0-9_-]+):\s*$", taskfile))

    def test_documented_fresh_render_flow_runs_setup_then_checks(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-quickstart-") as tmp:
            root = Path(tmp)
            env = offline_env()
            env["XDG_CACHE_HOME"] = str(root / "cache")
            source = make_fixture_source(root)
            project = root / "project"
            proc = render_docs_site(project, devbase_source=str(source))
            assert proc.returncode == 0, combined(proc)

            readme = (project / "README.md").read_text(encoding="utf-8")
            setup = readme.split("## Setup", 1)[1].split("```bash", 1)[1].split("```", 1)[0]
            setup_lines = [line.strip() for line in setup.splitlines() if line.strip()]
            assert setup_lines[0] == "task dev:setup -- --target-commit <full-sha>"
            assert setup_lines[1] == "task dev:check"
            assert "task dev:sync" not in setup_lines
            assert "npm ci" in setup_lines
            assert "https://github.com/kisev/devbase.git" in readme
            assert "runs the DevBase drift check" in readme
            assert "DEVBASE_SOURCE" not in readme
            assert "task fast runs sync" not in readme.lower()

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
                assert expected_task in gate_lines

            before_sync = set(snapshot_tree(project))
            assert ".github/workflows/docs.yml" in before_sync
            assert ".github/workflows/devbase-docs-site.yml" not in before_sync
            git(project, "init", "-q")
            source_commit = git(source, "rev-parse", "HEAD")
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
                ".github/workflows/devbase-docs-site.yml",
                ".github/actions/devbase-setup/action.yml",
            ):
                assert (project / relative).is_file(), f"missing {relative}"
            manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
            assert manifest["schema_version"] == 3
            assert re.search(r"^[0-9a-f]{64}$", manifest["runtime_sha256"]) is not None
            assert {p.name for p in (project / ".devbase").iterdir()} == {
                "config.toml",
                "gates.toml",
                "manifest.json",
            }
            assert manifest["profiles"] == ["core", "docs", "ci"]
            assert ".github/workflows/docs.yml" not in manifest["files"]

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
            assert "OK" in check.stdout.splitlines()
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

    def test_rendered_fixture_syncs_checks_and_validates_gates(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-docs-site-sync-") as tmp:
            root = Path(tmp)
            env = offline_env()
            env["XDG_CACHE_HOME"] = str(root / "cache")
            source = make_fixture_source(root)
            project = root / "project"
            proc = render_docs_site(project, devbase_source=str(source))
            assert proc.returncode == 0, combined(proc)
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
            assert sync.returncode == 0, combined(sync)
            manifest_path = project / ".devbase/manifest.json"
            assert manifest_path.is_file()
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            assert manifest["schema_version"] == 3
            assert re.search(r"^[0-9a-f]{64}$", manifest["runtime_sha256"]) is not None
            assert {p.name for p in (project / ".devbase").iterdir()} == {
                "config.toml",
                "gates.toml",
                "manifest.json",
            }
            assert manifest["profiles"] == ["core", "docs", "ci"]
            assert set(manifest["components"]) == (
                {
                    "core.sync",
                    "core.taskfile",
                    "core.prek",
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
                }
            )
            managed = set(manifest["files"])
            assert ".github/workflows/devbase-docs-site.yml" in managed
            assert ".github/workflows/devbase-fast.yml" in managed
            assert ".devbase/devbase.py" not in managed
            assert "LICENSE" in managed
            assert ".github/workflows/docs.yml" not in managed
            assert caller_path.read_bytes() == original_caller
            managed_workflow = (project / ".github/workflows/devbase-docs-site.yml").read_text(
                encoding="utf-8"
            )
            assert "# Managed by DevBase (profile: ci)." in managed_workflow
            assert (project / ".github/actions/devbase-setup/action.yml").is_file()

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
            assert second_sync.returncode == 0, combined(second_sync)
            assert "No changes" in second_sync.stdout
            assert caller_path.read_bytes() == edited_caller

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
            assert check.returncode == 0, combined(check)
            assert "OK" in check.stdout.splitlines()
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
            assert gates.returncode == 0, combined(gates)
            assert gates.stdout.strip() == "ok"
