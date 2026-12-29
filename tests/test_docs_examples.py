import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import textwrap
import tomllib
from pathlib import Path

import pytest

from scripts import devbase
from tests.remote_target import target_args

PACK_COMMAND = (
    'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .'
)

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "devbase.py"
README = ROOT / "README.md"
AGENTS = ROOT / "AGENTS.md"
DOCS = ROOT / "docs"
EN = DOCS / "en"
RU = DOCS / "ru"
DOCS_INDEX = DOCS / "README.md"
EN_INDEX = EN / "README.md"
RU_INDEX = RU / "README.md"
GETTING_STARTED = EN / "tutorials" / "getting-started.md"
RU_GETTING_STARTED = RU / "tutorials" / "getting-started.md"
ADOPT_COMPONENTS = EN / "how-to" / "adopt-components.md"
RU_ADOPT_COMPONENTS = RU / "how-to" / "adopt-components.md"
GOVERNANCE = EN / "explanation" / "governance.md"
PLANNING = EN / "explanation" / "planning-rules.md"

LOCALIZED_PAGES = [
    "tutorials/getting-started.md",
    "how-to/adopt-components.md",
    "how-to/bootstrap-docs-site.md",
    "how-to/bootstrap-project.md",
    "how-to/choose-license-policy.md",
    "how-to/configure-ci.md",
    "how-to/dogfood-devbase.md",
    "how-to/install-toolchain.md",
    "how-to/manage-drift.md",
    "how-to/measure-gates.md",
    "how-to/update-base.md",
    "reference/baseline.md",
    "reference/bootstrap.md",
    "reference/changelog.md",
    "reference/ci.md",
    "reference/cli.md",
    "reference/components.md",
    "reference/config.md",
    "reference/docs-site.md",
    "reference/gates.md",
    "reference/license-policy.md",
    "reference/manifest.md",
    "reference/security.md",
    "reference/skill.md",
    "reference/stacks.md",
    "reference/toolchain.md",
    "explanation/architecture.md",
    "explanation/governance.md",
    "explanation/planning-rules.md",
]

REMOVED_EXPANSION_PAGES: list[str] = []

PROJECT_OWNED_FILES = {
    "README.md": "# Fixture project\n\nThis file is project-owned and must never be rewritten by sync.\n",
    "src/app.py": 'def greet(name: str) -> str:\n    return f"hello {name}"\n',
    "src/app.txt": "project-owned source\n",
    "mise.toml": (
        "[tools]\n"
        'task = "3.55.0"\n'
        '"aqua:j178/prek" = "0.6.2"\n'
        'python = "3.15.3"\n'
        'node = "26.15.1"\n'
        'gitleaks = "8.30.1"\n'
        'trivy = "0.77.0"\n'
        '"aqua:owenlamont/ryl" = "0.30.1"\n'
        'tombi = "1.12.1"\n'
        '"npm:markdownlint-cli2" = "0.25.0"\n'
        '"pipx:mdformat" = "1.0.0"\n'
        'shellcheck = "0.12.0"\n'
        'shfmt = "3.15.0"\n'
        'ruff = "0.17.8"\n'
        'ty = "1.5.0"\n'
        'rust = "1.100.1"\n'
        '"npm:oxlint" = "1.99.0"\n'
        '"npm:oxfmt" = "0.84.0"\n'
    ),
}

SECRET_PATTERNS = [
    ("aws_access_key", re.compile("AKIA" + r"[0-9A-Z]{16}")),
    ("github_token", re.compile("gh" + "[pousr]_" + r"[A-Za-z0-9]{20,}")),
    ("gitlab_token", re.compile("glpat" + "-" + r"[A-Za-z0-9_-]{20,}")),
    ("openai_style_key", re.compile("sk" + "-" + r"[A-Za-z0-9]{20,}")),
    ("slack_token", re.compile("xox" + "[baprs]" + "-" + r"[A-Za-z0-9-]{10,}")),
    ("npm_token", re.compile("npm" + "_" + r"[A-Za-z0-9]{20,}")),
    ("private_key", re.compile("-----BEGIN " + r"[A-Z ]*PRIVATE KEY-----")),
]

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
    "python.ruff-check": "dev:check-python-ruff-check",
    "python.ruff-format": "dev:check-python-ruff-format",
    "python.ty": "dev:check-python-ty",
}
EXPECTED_COMPONENTS = {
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
    "python.ruff",
    "python.ty",
}


def read(path):
    return path.read_text(encoding="utf-8")


def flat(text):
    return re.sub(r"\s+", " ", text)


def fenced_blocks(text):
    """Return dedented fenced code blocks as (language, content)."""
    blocks = []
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


def find_block(text, language, *needles):
    for block_language, content in fenced_blocks(text):
        if block_language == language and all(needle in content for needle in needles):
            return content
    raise AssertionError(f"no {language} block containing {needles!r}")


def manifest_destinations(data):
    """Extract relative managed destinations from the manifest regardless of layout."""
    found = set()

    def add(value):
        if (
            isinstance(value, str)
            and value
            and not value.startswith("/")
            and ".." not in Path(value).parts
        ):
            found.add(value)

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key in {"destination", "dest", "path", "target"} and isinstance(value, str):
                    add(value)
                elif key in {"files", "destinations", "entries", "managed", "managed_files"}:
                    if isinstance(value, dict):
                        for entry_key, entry_value in value.items():
                            add(entry_key)
                            walk(entry_value)
                    elif isinstance(value, list):
                        for item in value:
                            add(item)
                            walk(item)
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(data)
    return sorted(item for item in found if item != ".devbase/manifest.json")


def tree_snapshot(project):
    snapshot = {}
    for path in sorted(project.rglob("*")):
        if path.is_file():
            snapshot[str(path.relative_to(project))] = path.read_bytes()
    return snapshot


class TestDocumentationContent:
    def test_license_audit_and_migration_examples(self):
        for locale in (EN, RU):
            reference = read(locale / "reference/license-policy.md")
            migration = read(locale / "how-to/choose-license-policy.md")
            command = "task --offline dev:check-core-license-policy"
            assert find_block(reference, "bash", command).strip() == command
            steps = find_block(migration, "bash", command).splitlines()
            assert steps == (
                [
                    "task --offline dev:check",
                    command,
                    "task --offline pre-push",
                    "task --offline full",
                ]
            )
            for term in (
                "Trivy",
                "jq",
                "OSADL",
                "matrixseqexpl.json.gz",
                "release.spdx.json",
                "STATIC_LINK",
                "BUILD_TOOL_OF",
            ):
                assert term in reference
            for term in ("0.3.0", "core.license", "mit-v1", "required_locks"):
                assert term in migration

    def _all_docs(self):
        paths = [README, AGENTS, DOCS_INDEX, EN_INDEX, RU_INDEX]
        paths.extend(sorted((ROOT / "docs").glob("**/*.md")))
        return paths

    def _local_links(self, text):
        targets = []
        in_block = False
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("```"):
                in_block = not in_block
                continue
            if in_block:
                continue
            cleaned = re.sub(r"`[^`]*`", "", line)
            for match in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", cleaned):
                targets.append(match.group(1).strip())
            for match in re.finditer(r"""<a\s+[^>]*href=["']([^"']+)["']""", cleaned):
                targets.append(match.group(1).strip())
        return targets

    def _assert_local_links_resolve(self, path):
        for target in self._local_links(read(path)):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = target.split("#", 1)[0].strip()
            if not path_part:
                continue
            resolved = (path.parent / path_part).resolve()
            assert resolved.exists(), (
                f"broken local link in {path.relative_to(ROOT)}: {target!r} -> {resolved}"
            )

    def test_required_docs_exist_and_expansion_pages_removed(self):
        required = [README, AGENTS, DOCS_INDEX, EN_INDEX, RU_INDEX]
        required.extend(EN / relative for relative in LOCALIZED_PAGES)
        required.extend(RU / relative for relative in LOCALIZED_PAGES)
        for path in required:
            assert path.is_file(), f"missing documentation: {path}"
            assert read(path).strip(), f"empty documentation: {path}"
        for old in (
            DOCS / "adoption.md",
            DOCS / "governance.md",
            DOCS / "planning-rules.md",
            DOCS / "baseline.md",
        ):
            assert not old.exists(), f"old unlocalized documentation still exists: {old}"
        for removed in REMOVED_EXPANSION_PAGES:
            for locale in (EN, RU):
                path = locale / removed
                assert not path.exists(), f"removed expansion docs still exists: {path}"

    def test_root_readme_is_short_localized_entrypoint(self):
        readme = read(README)
        assert len(readme.splitlines()) <= 60, "root README must stay a short entrypoint"
        assert "docs/en/README.md" in readme
        assert "docs/ru/README.md" in readme
        assert "docs/README.md" in readme
        assert "[Русский](docs/ru/README.md)" in readme
        assert "## Add DevBase to a project" not in readme
        lower = readme.lower()
        assert "components" in lower
        assert "presets" in lower
        assert "dogfood" in lower
        assert "taskfile.yml" in readme
        assert "packs/licenses/" in readme
        for needle in (
            "bootstrap",
            "tauri",
            "core.secrets",
            "core.vulnerabilities",
        ):
            assert needle not in lower, f"removed expansion needle {needle!r} in README"
        for needle in (
            "typescript",
            "python.uv",
            "python.pytest",
            "rust.nextest",
            "rust.deny",
            "typescript.oxlint",
            "typescript.vitest",
            "go.fmt",
            "govulncheck",
            "node lts",
            "npm",
            "bun",
            "noassertion",
            "lgpl",
            "bun.lock",
            "colliding",
            "cargo-deny",
            "reference/stacks.md",
            "conventional commits",
            "ci",
            "ci.actionlint",
            "ci.zizmor",
            "ci.github",
            "actionlint",
            "zizmor",
            "ghalint",
            "aqua:rhysd/actionlint",
            "1.7.12",
            "aqua:zizmorcore/zizmor",
            "1.33.1",
            "devbase-setup",
            "ci.yml",
            "security",
            "docs-site",
            "major.minor.patch",
            "major.minor",
            "full commit sha",
        ):
            assert needle in lower, f"stack-expansion needle {needle!r} missing from README"
        for needle in (
            "https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main",
            "flatten: true",
            ".pre-commit-config.yaml",
            "prek install",
            "task dev:setup",
            "default ref is `main`",
            "release tags",
            "full commit sha",
            "no local devbase checkout",
            "symlink",
            "tool caches",
        ):
            assert needle in lower, f"remote adoption needle {needle!r} missing from README"
        assert 'source = "../devbase"' not in readme
        assert "Task" + "file.yml" not in readme
        self._assert_local_links_resolve(README)

    def test_docs_chooser_and_indexes_cover_diataxis_and_all_pages(self):
        chooser = read(DOCS_INDEX)
        for needle in (
            "English",
            "en/README.md",
            "ru/README.md",
            "Diátaxis",
            "tutorials",
            "how-to",
            "packs/licenses/",
        ):
            assert needle in chooser, f"{needle!r} missing from docs/README.md"
        self._assert_local_links_resolve(DOCS_INDEX)

        for index_path, locale_root in ((EN_INDEX, EN), (RU_INDEX, RU)):
            index = read(index_path)
            assert "tutorials/" in index
            assert "how-to/" in index
            assert "reference/" in index
            assert "explanation/" in index
            resolved_links = {
                (index_path.parent / target.split("#", 1)[0]).resolve()
                for target in self._local_links(index)
                if not target.startswith(("http://", "https://", "mailto:", "#"))
            }
            for relative in LOCALIZED_PAGES:
                expected = (locale_root / relative).resolve()
                assert expected in resolved_links, (
                    f"index {index_path.relative_to(ROOT)} must link {relative}"
                )
            self._assert_local_links_resolve(index_path)

    def test_all_local_links_and_language_switches_resolve(self):
        for path in self._all_docs():
            self._assert_local_links_resolve(path)

        for source, counterpart in ((EN_INDEX, RU_INDEX), (RU_INDEX, EN_INDEX)):
            expected = Path(os.path.relpath(counterpart, source.parent)).as_posix()
            assert expected in self._local_links(read(source)), (
                f"{source.relative_to(ROOT)} missing language switch to {expected}"
            )
        for relative in LOCALIZED_PAGES:
            en_path = EN / relative
            ru_path = RU / relative
            en_to_ru = Path(os.path.relpath(ru_path, en_path.parent)).as_posix()
            ru_to_en = Path(os.path.relpath(en_path, ru_path.parent)).as_posix()
            assert en_to_ru in self._local_links(read(en_path)), (
                f"{en_path.relative_to(ROOT)} missing Russian counterpart link {en_to_ru}"
            )
            assert ru_to_en in self._local_links(read(ru_path)), (
                f"{ru_path.relative_to(ROOT)} missing English counterpart link {ru_to_en}"
            )

    def test_localized_pages_have_identical_fenced_blocks(self):
        for relative in LOCALIZED_PAGES:
            en_path = EN / relative
            ru_path = RU / relative
            assert fenced_blocks(read(en_path)) == fenced_blocks(read(ru_path)), (
                f"localized fenced blocks differ: {en_path.relative_to(ROOT)} vs {ru_path.relative_to(ROOT)}"
            )

    def test_tutorials_contain_matching_runnable_fixture_blocks(self):
        en_text = read(GETTING_STARTED)
        ru_text = read(RU_GETTING_STARTED)
        assert fenced_blocks(en_text) == fenced_blocks(ru_text), (
            "tutorial fenced blocks must match exactly between locales"
        )
        parsed_configs = {}
        parsed_gates_by_locale = {}
        for path in (GETTING_STARTED, RU_GETTING_STARTED):
            text = read(path)
            config = find_block(
                text, "toml", "[devbase]", "profiles =", "extensions =", "overrides"
            )
            assert "spdx" not in config
            assert 'ruff = [".devbase"]' in config
            parsed_config = tomllib.loads(config)
            assert "source" not in parsed_config["devbase"]
            assert parsed_config["devbase"]["profiles"] == ["core"]
            assert parsed_config["devbase"]["components"] == (
                [
                    "docs.ryl",
                    "docs.tombi",
                    "docs.markdownlint",
                    "docs.mdformat",
                    "python.ruff",
                    "python.ty",
                ]
            )
            assert parsed_config["devbase"]["exclude_components"] == []
            assert parsed_config["overrides"]["paths"]["ty"] == []
            assert "spdx" not in parsed_config["license"]
            assert parsed_config["license"]["copyright_holder"] == "Example Organization"
            assert parsed_config["license"]["copyright_year"] == "2026"
            assert "policy" not in parsed_config["license"]
            parsed_configs[path] = parsed_config

            gates = find_block(
                text, "toml", "required =", "fast =", "pre-push =", "full =", "profile_checks"
            )
            parsed_gates = tomllib.loads(gates)
            parsed_gates_by_locale[path] = parsed_gates
            assert "test" in parsed_gates["required"]
            assert parsed_gates["profile_checks"] == EXPECTED_PROFILE_CHECKS
            assert "dev:check-core-license-policy" in parsed_gates["required"]
            assert "dev:check-core-license-policy" not in parsed_gates["fast"]
            assert "dev:check-core-license-policy" in parsed_gates["pre-push"]
            assert "dev:check-core-license-policy" in parsed_gates["full"]
            for tier in ("required", "fast", "pre-push", "full"):
                assert not [task for task in parsed_gates[tier] if "shell" in task], (
                    f"{tier} must not reference unselected shell components"
                )
            for mapped in EXPECTED_PROFILE_CHECKS.values():
                if not mapped.startswith("dev:check-"):
                    continue
                assert mapped in parsed_gates["full"]
                if mapped == "dev:check-core-license-policy":
                    assert mapped not in parsed_gates["fast"]
                else:
                    assert mapped in parsed_gates["fast"]

            taskfile = find_block(
                text,
                "yaml",
                "includes:",
                "flatten: true",
                "https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main",
            )
            assert "version: '3'" in taskfile
            assert "devbase-check:" in taskfile
            assert "prek-validate:" in taskfile
            assert ".devbase/taskfile.yml" not in taskfile
            assert "prek validate-config .pre-commit-config.yaml" in taskfile
            assert "taskfile: '{{.DEVBASE_TASKFILE | default \"" in taskfile
            assert "task --offline dev:check" in taskfile
            assert "prek install" in text
            assert "dev:hook" not in text
            assert "dev:staged" not in text
            assert "task dev:setup" in text
            assert "task dev:sync -- --dry-run" in text
            assert "task dev:sync" in text
            assert "task dev:check" in text
            assert "task dev:gates" in text
            assert "task dev:measure" in text
            assert 'scripts/devbase.py" setup|sync|check|measure|gates' in text
            assert "--remote" in text
            assert "python3 ../devbase/scripts/devbase.py" not in text
            assert 'source = "../devbase"' not in text
            for needle in (
                "remote/taskfile.yml",
                ".pre-commit-config.yaml",
                "task dev:setup",
                "flatten: true",
                "dev:gates",
                "--remote",
                "--devbase DIR",
                "DEVBASE_SOURCE",
                'source = "."',
            ):
                assert needle in text, f"remote adoption needle {needle!r} missing from tutorial"
            assert "task --offline dev:check-core-license-policy" in text
            assert "license_policy.py licenses [--project DIR] [--devbase DIR]" not in text
            assert "--project DIR" in text
            assert "--devbase DIR" in text
            assert "--resolve overwrite" in text
            assert "STALE_BASE" in text
            assert "core.license" in text
            assert "core.license-policy" in text
            assert "dev:check-core-license-policy" in text
            assert "packs/licenses/license_policy.py" in text
            assert "python3 .devbase/devbase.py licenses" not in text
            assert "bun install" not in text
            for forbidden in (
                "core.secrets",
                "core.vulnerabilities",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
                "ci.actionlint",
                "ci.zizmor",
                "dev:check-ci-actionlint",
                "dev:check-ci-zizmor",
                "scripts/bootstrap.py",
                "tauri",
                "docs-site",
            ):
                assert forbidden not in text.lower(), f"removed expansion needle {forbidden}"
            assert "Task" + "file.yml" not in text
            for forbidden in (
                "python3 scripts/devbase.py",
                "scripts/devbase.py gates",
                "task dev:sync --dry-run",
                "task dev:sync --resolve",
                "--force",
                "--yes",
            ):
                assert forbidden not in text

        assert parsed_configs[GETTING_STARTED] == parsed_configs[RU_GETTING_STARTED]
        assert parsed_gates_by_locale[GETTING_STARTED] == parsed_gates_by_locale[RU_GETTING_STARTED]
        for blocks in (fenced_blocks(en_text), fenced_blocks(ru_text)):
            assert any(lang == "text" and "licenses" in content for lang, content in blocks)

    def test_adopt_components_documents_single_component_and_exclusion_examples(self):
        en_text = read(ADOPT_COMPONENTS)
        ru_text = read(RU_ADOPT_COMPONENTS)
        assert fenced_blocks(en_text) == fenced_blocks(ru_text), (
            "adopt-components fenced blocks must match exactly between locales"
        )
        parsed_by_locale = {}
        for text in (en_text, ru_text):
            single = find_block(
                text,
                "toml",
                'profiles = ["core"]',
                'components = ["docs.ryl"]',
                "exclude_components = []",
            )
            parsed_single = tomllib.loads(single)
            assert parsed_single["devbase"]["profiles"] == ["core"]
            assert parsed_single["devbase"]["components"] == ["docs.ryl"]
            assert parsed_single["devbase"]["exclude_components"] == []
            assert "source" not in parsed_single["devbase"]
            assert "spdx" not in parsed_single["license"]
            assert parsed_single["license"]["copyright_holder"] == "Example Organization"
            assert parsed_single["license"]["copyright_year"] == "2026"

            excluded = find_block(
                text,
                "toml",
                'profiles = ["core", "docs"]',
                'exclude_components = ["docs.tombi"]',
            )
            parsed_excluded = tomllib.loads(excluded)
            assert parsed_excluded["devbase"]["exclude_components"] == ["docs.tombi"]
            assert "source" not in parsed_excluded["devbase"]
            assert "spdx" not in parsed_excluded["license"]
            parsed_existing = tomllib.loads(
                find_block(
                    text,
                    "toml",
                    'profiles = ["core"]',
                    'exclude_components = ["core.license"]',
                )
            )
            assert parsed_existing["devbase"]["exclude_components"] == ["core.license"]
            assert "source" not in parsed_existing["devbase"]
            assert "license" not in parsed_existing
            parsed_by_locale[text] = (parsed_single, parsed_excluded, parsed_existing)

        assert parsed_by_locale[en_text] == parsed_by_locale[ru_text]

    def test_documented_content_covers_component_model_and_contracts(self):
        en_docs = [EN / relative for relative in LOCALIZED_PAGES]
        ru_docs = [RU / relative for relative in LOCALIZED_PAGES]
        en_all = "\n".join(read(path) for path in en_docs)
        ru_all = "\n".join(read(path) for path in ru_docs)
        assert "component" in ru_all.lower()

        components = read(EN / "reference" / "components.md")
        ru_components = read(RU / "reference" / "components.md")
        for text in (components, ru_components):
            for component_id in (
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
                "shell.shellcheck",
                "shell.shfmt",
                "python.ruff",
                "python.ty",
                "python.uv",
                "python.pytest",
                "rust.rustfmt",
                "rust.clippy",
                "rust.nextest",
                "rust.deny",
                "node.oxlint",
                "node.oxfmt",
                "typescript.oxlint",
                "typescript.oxfmt",
                "typescript.tsc",
                "typescript.vitest",
                "go.fmt",
                "go.vet",
                "go.staticcheck",
                "go.govulncheck",
                "ci.actionlint",
                "ci.zizmor",
                "ci.github",
            ):
                assert component_id in text, f"component id {component_id!r} must be documented"
            for removed_component in (
                "core.secrets",
                "core.vulnerabilities",
            ):
                assert removed_component not in text
            assert "node.prettier" not in text
            assert "python.mypy" not in text
        assert "required formatter" in components.lower()
        assert "обязательный форматтер" in ru_components.lower()
        for text in (components, en_all):
            assert "exclude_components" in text
            assert "core.license" in text
            assert "core.license-policy" in text
            assert "dev:check-core-license-policy" in text
            assert "dev:check-docs-ryl-check" in text
            assert "dev:check-docs-ryl-format" in text
            assert "dev:check-python-ty" in text
            assert "packs/licenses/license_policy.py" in text
            assert PACK_COMMAND in text
            assert "node.prettier" not in text
            assert "npm:prettier" not in text
            assert "pypi:mypy" not in text

        combined_owned = "\n".join(read(path) for path in self._all_docs())
        combined_owned_lower = combined_owned.lower()
        for stale_python_alternative in (
            "python.mypy",
            "pypi:mypy",
            "dev:check-python-mypy",
            "python.pyright",
            "pypi:pyright",
        ):
            assert stale_python_alternative not in combined_owned_lower
        assert "docs.yamllint" not in combined_owned.lower()
        assert "dev:check-docs-yamllint" not in combined_owned.lower()
        assert "pypi:yamllint" not in combined_owned.lower()
        assert "yamllint --config-file" not in combined_owned.lower()
        assert "yamlfmt" not in combined_owned.lower()
        assert "node.prettier" not in combined_owned.lower()
        assert "npm:prettier" not in combined_owned.lower()
        assert "dev:check-node-prettier" not in combined_owned.lower()
        assert ".oxfmtrc.json` (optional)" not in combined_owned.lower()
        assert "Task" + "file.yml" not in combined_owned
        for expansion in (
            "core.secrets",
            "core.vulnerabilities",
            "core.security",
            "future optional ci pack",
            "not shipped by core in this change",
            "будущий необязательный ci pack",
            "будущим необязательным ci pack",
            "local-only setup",
            "setup does not fetch",
            "no remote base source is fetched",
            "ghalint is required",
            "ghalint is pinned",
            'source = "../devbase"',
            "engine and hooks never fetch",
            "hooks never fetch",
            "never fetches the network",
            "no remote include",
            "there are no remote includes",
        ):
            assert expansion not in combined_owned.lower(), f"stale docs claim {expansion!r}"
        assert "skills/devbase/skill.md" in combined_owned.lower()
        assert "scripts/bootstrap.py render docs-site" in combined_owned
        for path in (
            GETTING_STARTED,
            RU_GETTING_STARTED,
            ADOPT_COMPONENTS,
            RU_ADOPT_COMPONENTS,
            EN / "reference" / "components.md",
            RU / "reference" / "components.md",
            EN / "reference" / "config.md",
            RU / "reference" / "config.md",
            EN / "reference" / "gates.md",
            RU / "reference" / "gates.md",
            EN / "reference" / "toolchain.md",
            RU / "reference" / "toolchain.md",
        ):
            assert ".yamllint.yml" not in read(path), f"stale yamllint config in {path}"
        for old_path in (
            "docs/adoption.md",
            "docs/governance.md",
            "docs/planning-rules.md",
            "docs/baseline.md",
        ):
            assert old_path not in combined_owned

        config_page = read(EN / "reference" / "config.md")
        for needle in (
            ".devbase/config.toml",
            "profiles",
            "components",
            "exclude_components",
            "source",
            "extensions",
            "overrides",
            "excluded_tools",
            "paths",
            "mandatory",
            "[license]",
            "spdx",
            "copyright_holder",
            "copyright_year",
            "@@CONFIG:",
            "packs/licenses/",
            "schema_version = 3",
            "schema_version = 2",
            "base_source",
            "https://github.com/kisev/devbase.git",
            "40-character lowercase",
            "moving tag/branch refs",
            "outdated",
            "offline manifest-only check",
            "recomputes",
            "fail closed",
            'source = "."',
            "cache/temp",
            "--devbase <checkout>",
            "no token",
            "auto-sync",
            "ci.actionlint",
            "ci.zizmor",
            "ci.github",
            "devbase-setup",
            "ci.yml",
            "No changes",
        ):
            assert needle in flat(config_page)
        config_example = tomllib.loads(
            find_block(
                config_page,
                "toml",
                "[devbase]",
                "profiles =",
                "[license]",
            )
        )
        assert "spdx" not in config_example["license"]
        for removed in (
            "profile.toml",
            "components/*.toml",
            "core.secrets",
            "core.vulnerabilities",
        ):
            assert removed not in config_page

        cli_page = read(EN / "reference" / "cli.md")
        for needle in (
            "sync|check|measure|gates",
            PACK_COMMAND,
            "--project DIR",
            "--devbase DIR",
            "--dry-run",
            "--resolve overwrite",
            "STALE_BASE",
            "schema_version = 3",
            "schema_version = 2",
            "schema_version = 1",
            "base_source",
            "https://github.com/kisev/devbase.git",
            "40-character lowercase",
            "moving refs",
            "outdated",
            "unknown or unsupported versions fail closed",
            "Pinned CI sync",
            "clean no-op state",
            "writes the updated managed files",
            "base_fingerprint",
            "base_revision",
            "STALE_BASE recorded <recorded> current <current>",
            "offline manifest-only check",
            "detect base drift",
            "recomputes",
            "cache/temp",
            "--devbase <checkout>",
            "no token",
            "auto-sync",
            'source = "."',
            "non-fatal",
            "Exit codes",
            "dev:check-core-license-policy",
            "ci.actionlint",
            "ci.zizmor",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
            "ci.github",
            "devbase-setup",
            "ci.yml",
            "No changes",
        ):
            assert needle in flat(cli_page)
        assert "python3 .devbase/devbase.py licenses" not in cli_page
        assert "bun install" not in cli_page
        for removed in (
            "profile.toml",
            "components/*.toml",
            "core.secrets",
            "core.vulnerabilities",
        ):
            assert removed not in cli_page

        gates_page = read(EN / "reference" / "gates.md")
        for needle in (
            "[profile_checks]",
            "full",
            "fast",
            "pre-push",
            "LLM/OCR",
            "pre-commit",
            "core.license-policy",
            "dev:check-core-license-policy",
            "packs/licenses/license_policy.py",
            PACK_COMMAND,
            "not `fast`",
            "pre-commit",
            "license-policy",
            "dev:check-docs-ryl-check",
            "dev:check-docs-ryl-format",
            "dev:check-python-ty",
            "selected component check",
            "ci.actionlint",
            "ci.zizmor",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
            "ghalint",
            "optional guidance",
        ):
            assert needle in flat(gates_page)
        for removed in (
            "core.secrets",
            "core.vulnerabilities",
            "dev:check-core-secrets",
            "dev:check-core-vulnerabilities",
            "ghalint is required",
            "ghalint is pinned",
            "ghalint replaces",
        ):
            assert removed not in gates_page.lower()

        manifest_page = read(EN / "reference" / "manifest.md")
        for needle in (
            "schema_version = 3",
            "schema_version = 2",
            "schema_version = 1",
            "base_source",
            "https://github.com/kisev/devbase.git",
            "40-character lowercase hexadecimal commit SHA",
            "Tags or branches MAY be resolved",
            "moving refs MUST NOT be stored",
            "base_fingerprint",
            "base_revision",
            "components",
            "packs/licenses/",
            "license_policy.py",
            "renders the root `LICENSE`",
            "not copied under",
            "outdated",
            "does not silently rewrite",
            "Unknown or unsupported manifest schema versions fail closed",
            "recomputes `base_fingerprint`",
            "recorded and current",
            "offline manifest-only check",
            "detect base drift",
            'source = "."',
            "cache/temp",
            "--devbase <checkout>",
            "remote/taskfile.yml",
            ".pre-commit-config.yaml",
            "task dev:setup",
            "no local DevBase checkout",
            "runtime_sha256",
            "does not fetch `base_source`",
            "no token",
            "ci.github",
            "devbase-setup",
            "ci.yml",
            "No changes",
            "auto-sync",
            "STALE_BASE",
            "diagnostic",
            "Pinned CI sync",
            "clean no-op state",
            "manifest change fails before",
            "explicit `task dev:sync`",
            "writes the updated managed files",
        ):
            assert needle in flat(manifest_page)
        manifest_example = json.loads(
            find_block(manifest_page, "json", "schema_version", "base_source")
        )
        assert manifest_example["schema_version"] == 3
        assert manifest_example["base_source"] == (
            {
                "url": "https://github.com/kisev/devbase.git",
                "commit": "<full 40-char lowercase commit SHA>",
            }
        )
        assert "base_fingerprint" in manifest_example
        assert "base_revision" in manifest_example
        assert "profile.toml" not in manifest_page
        assert "components/*.toml" not in manifest_page

        toolchain_page = read(EN / "reference" / "toolchain.md")
        for needle in (
            'ty = "1.5.0"',
            'trivy = "0.77.0"',
            "aqua:aquasecurity/trivy",
            "Apache-2.0",
            "packs/licenses/",
            '"aqua:owenlamont/ryl" = "0.30.1"',
            "docs.ryl",
            "ryl check .",
            "ryl format --check .",
            '"npm:oxlint"',
            '"npm:oxfmt"',
            'uv = "0.14.0"',
            '"pipx:pytest" = "9.2.0"',
            'cargo-nextest = "0.9.154"',
            'cargo-deny = "0.22.3"',
            '"npm:typescript" = "7.1.2"',
            '"npm:vitest" = "5.1.2"',
            'go = "1.27.5"',
            'staticcheck = "2026.2.2"',
            '"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"',
            "Apache-2.0 OR MIT",
            "MIT OR Apache-2.0",
            "BSD-3-Clause",
            "NOASSERTION",
            "LGPL",
            "bun.lock",
            "bun.lockb",
            "Node LTS",
            "package-lock.json",
            "collision",
            ".oxlintrc.json",
            ".oxfmtrc.json",
            "[bans]",
            "[sources]",
            "core.license-policy",
            "govulncheck",
            "-db",
            "clean environment",
            "binary",
            "ty.toml",
            ".devbase",
            "permissive",
            "Baseline",
            "offline",
            '"aqua:rhysd/actionlint" = "1.7.12"',
            '"aqua:zizmorcore/zizmor" = "1.33.1"',
            "aqua:rhysd/actionlint",
            "aqua:zizmorcore/zizmor",
            "actionlint",
            "zizmor",
            "ghalint",
            "optional guidance",
            "Both checks run in `fast` and `full`",
            "no `bun`, VitePress or ghalint core pin",
            "MIT",
        ):
            assert needle in flat(toolchain_page)
        for removed in (
            '"npm:vitepress" = "1.6.4"',
            'actionlint = "1.7.12"',
            'zizmor = "1.33.1"',
            "pypi:mypy",
            "npm:prettier",
            'bun = "',
        ):
            assert removed not in toolchain_page
        for needle in (
            '"npm:@tauri-apps/cli" = "2.13.1"',
            "tauri-rust-gui",
            "tauri-build",
            "TAURI_SIGNING_PRIVATE_KEY",
            "TAURI_SIGNING_PRIVATE_KEY_PASSWORD",
            "core:default",
            "deny-by-default",
            "VitePress `1.6.4`",
            "ci-pack",
        ):
            assert needle in flat(toolchain_page), f"{needle!r} missing from toolchain page"

        for text in (en_all, ru_all):
            for needle in (
                "components",
                "exclude_components",
                "dev:sync",
                "dev:check",
                "dev:measure",
                ".devbase/manifest.json",
                "base_fingerprint",
                "STALE_BASE",
                "[profile_checks]",
                "python.ty",
                "ty check .",
                "node.oxlint",
                "node.oxfmt",
                "taskfile.yml",
                "flatten: true",
                "core.license",
                "core.license-policy",
                "dev:check-core-license-policy",
                "[license.inventory]",
                "packs/licenses/license_policy.py",
                PACK_COMMAND,
            ):
                if needle in ("components", "exclude_components"):
                    continue
                assert needle in flat(text)

        for text in (read(GETTING_STARTED), read(RU_GETTING_STARTED)):
            for needle in (
                "exclude_components",
                ".devbase/config.toml",
                "ty.toml",
                "python.ty",
                "fast",
                "pre-push",
                "full",
                "core.license",
                "core.license-policy",
                "dev:check-core-license-policy",
                "[license]",
                "copyright_holder",
                "copyright_year",
                "license",
                "packs/licenses/license_policy.py",
                "schema_version = 3",
                "schema_version = 2",
                "base_source",
                "https://github.com/kisev/devbase.git",
                "base_fingerprint",
                "base_revision",
                "outdated",
                "runtime_sha256",
                "cache/temp",
                "--devbase <checkout>",
                "task dev:setup",
                "remote/taskfile.yml",
                ".pre-commit-config.yaml",
                "flatten: true",
                "devbase_source",
                "--remote",
            ):
                assert needle in flat(text.lower()), f"{needle!r} missing from localized tutorial"
            assert "task --offline dev:check-core-license-policy" in text
            assert "python3 .devbase/devbase.py licenses" not in text
            assert 'source = "../devbase"' not in text
            assert "python3 ../devbase/scripts/devbase.py" not in text
        for needle in (
            "full 40-character lowercase commit SHA",
            "moving refs",
            "explicit reviewed update flow",
            "auto-sync",
            "optional `ci` profile",
            "devbase-setup",
            "No changes",
            "ci.yml",
            "remote/taskfile.yml",
            ".pre-commit-config.yaml",
            "task dev:setup",
            "default ref is `main`",
            "release tags",
            "full commit SHA",
            "no local",
            "tool-managed",
            "runtime_sha256",
        ):
            assert needle in flat(read(GETTING_STARTED)), f"{needle!r} missing from tutorial"
        en_tutorial = read(GETTING_STARTED).lower()
        ru_tutorial = read(RU_GETTING_STARTED).lower()
        for needle in ("components", "presets"):
            assert needle in flat(en_tutorial)
        for needle in ("компоненты", "пресеты"):
            assert needle in flat(ru_tutorial)

        dogfood = read(EN / "how-to" / "dogfood-devbase.md")
        ru_dogfood = read(RU / "how-to" / "dogfood-devbase.md")
        for text in (dogfood, ru_dogfood):
            for needle in (
                ".devbase/manifest.json",
                "exclude_components",
                "python.ty",
                "task dev:check",
                "core.license",
                "core.license-policy",
                "dev:check-core-license-policy",
                'profiles = ["core", "ci"]',
                "ci.actionlint",
                "ci.zizmor",
                "dev:check-ci-actionlint",
                "dev:check-ci-zizmor",
                "ci.github",
                ".github/actions/devbase-setup/action.yml",
                "No changes",
                "LICENSE",
                "[license]",
                "packs/licenses/",
                "license_policy.py",
                "task dev:sync -- --dry-run",
                "base_source",
                "https://github.com/kisev/devbase.git",
                "schema_version = 3",
                "schema_version = 2",
                "base_fingerprint",
                "base_revision",
                'source = "."',
                "--devbase <checkout>",
                "cache/temp",
                "task dev:setup",
                "remote/taskfile.yml",
            ):
                assert needle in flat(text)
            for removed in (
                "core.secrets",
                "core.vulnerabilities",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
            ):
                assert removed not in text
            assert "python3 .devbase/devbase.py licenses" not in text
            assert 'source = "../devbase"' not in text
        for needle in (
            "outdated",
            "offline manifest-only check",
            "moving refs",
            "explicit reviewed update flow",
            "auto-sync",
            "full 40-character lowercase commit",
            "task dev:setup",
            "remote/taskfile.yml",
            "no local",
            "does not fetch `base_source`",
        ):
            assert needle in flat(dogfood), f"{needle!r} missing from dogfood guide"
        assert "dogfood" in dogfood.lower()
        assert "source templates" in dogfood.lower()
        assert "materialized" in dogfood.lower()
        assert "dogfood" in ru_dogfood.lower()
        assert "материализованными" in ru_dogfood.lower()
        for needle in (
            "components",
            "presets",
            "exclude_components",
            "dogfood",
            "source templates",
            "materialized",
            "packs/licenses/",
            "license_policy.py",
            "base_fingerprint",
            "provenance",
        ):
            assert needle in flat(en_all.lower())

        governance = read(GOVERNANCE)
        for needle in (
            "meta-specifications",
            "base_fingerprint",
            "base_revision",
            "deviation",
            "reference",
            "reviewable",
            "task dev:sync -- --dry-run",
            "task dev:sync",
            "openspec validate --all",
            "profile_checks",
            "core.license-policy",
            "dev:check-core-license-policy",
            "dev:check-docs-ryl-check",
            "dev:check-docs-ryl-format",
            ".markdownlint-cli2.jsonc",
            "core.license",
            "Apache-2.0",
            "clean",
            "readiness gate",
            "vibe",
            "components",
            "exclude_components",
            "dogfoods",
            "materialized",
            "../reference/baseline.md",
            "packs/licenses/",
            "license_policy.py",
            PACK_COMMAND,
            "Archive `devbase-foundation` first",
            "Archive `license-policy` only after",
            "Archive `base-source` only after",
            "do not expand core for new stacks, bootstrap templates, docs-site generation",
            "schema_version = 3",
            "schema_version = 2",
            "base_source",
            "https://github.com/kisev/devbase.git",
            "40-character lowercase",
            "moving refs",
            "base_fingerprint",
            "base_revision",
            "outdated",
            "offline manifest-only check",
            "recomputes `base_fingerprint`",
            "STALE_BASE recorded <fingerprint> current <fingerprint>",
            'source = "."',
            "cache/temp",
            "--devbase <checkout>",
            "no token",
            "auto-sync",
            "task dev:setup",
            "remote/taskfile.yml",
            ".pre-commit-config.yaml",
            "does not fetch `base_source`",
            "openspec-verify-change",
            "opsx verify",
            "CRITICAL",
            "advisory",
            "openspec config profile",
            "openspec update",
            "sync does not manage",
            "pre-push",
            "full",
            "Conventional Commits 1.0.0",
            "Commit conventions",
            "[commits.md](../../../templates/planning-rules/commits.md)",
            "never rewritten",
            "explicit operator command",
            "not a new required task, hook, CI check or tool",
            'profiles = ["core", "ci"]',
            "ci.actionlint",
            "ci.zizmor",
            "ci.github",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
            "devbase-setup",
            "ci.yml",
            "No changes",
            "major.minor.patch",
            "major.minor",
        ):
            assert needle in flat(governance), f"{needle!r} missing from governance explanation"
        for removed in (
            "core.secrets",
            "core.vulnerabilities",
            "dev:check-core-secrets",
            "dev:check-core-vulnerabilities",
        ):
            assert removed not in governance
        assert "python3 .devbase/devbase.py licenses" not in governance

        planning = read(PLANNING)
        planning_lower = planning.lower()
        for needle in (
            "owned paths",
            "dependencies",
            "contract",
            "acceptance tests",
            "serialization points",
            "verification",
            "minimal record",
            "shared behavior",
            "vertical",
            "openspec-verify-change",
            "opsx verify",
            "critical",
            "advisory",
            "openspec config profile",
            "openspec update",
            "sync does not manage",
            "task full",
            "openspec validate --all",
            "conventional commits 1.0.0",
            "commits.md",
            "commit conventions",
            "no new required gate, hook or tool",
            "../../../templates/planning-rules/",
        ):
            assert needle in (
                planning_lower if needle != "../../../templates/planning-rules/" else planning
            )

        for path in (GETTING_STARTED, RU_GETTING_STARTED):
            text = read(path)
            assert "docs.ryl" in text
            assert "dev:check-docs-ryl-check" in text
            assert "dev:check-docs-ryl-format" in text
            assert "ryl check ." in text
            assert "ryl format --check ." in text
            assert "docs.yamllint" not in text
            assert "dev:check-docs-yamllint" not in text
            assert "yamllint = []" not in text
            assert "--dry-run" in text
            assert "--resolve overwrite" in text
            assert "dev:sync" in text
            assert "dev:check" in text
            assert "dev:measure" in text
            assert "gates" in text
            assert "base_fingerprint" in text
            assert "base_revision" in text
            assert "STALE_BASE" in text
            assert "core.license" in text
            assert "core.license-policy" in text
            assert "dev:check-core-license-policy" in text
            assert "[license]" in text
            assert "LICENSE" in text

    def test_verify_workflow_guidance_is_advisory_and_copyable(self):
        agents = read(AGENTS)
        for needle in (
            "openspec-verify-change",
            "opsx verify",
            "SHOULD",
            "advisory",
            "CRITICAL",
            "does not replace tests",
            "task fast",
            "task pre-push",
            "task full",
            "openspec validate --all",
            "explicit operator command",
            "openspec config profile",
            "openspec update",
        ):
            assert needle in agents, f"AGENTS.md missing verify needle {needle!r}"

        readme = read(README)
        for needle in ("openspec-verify-change", "opsx verify", "governance"):
            assert needle in readme, f"README.md missing verify needle {needle!r}"

        localized_pages = (
            "explanation/governance.md",
            "explanation/planning-rules.md",
            "tutorials/getting-started.md",
            "how-to/adopt-components.md",
            "how-to/update-base.md",
        )
        common = (
            "openspec-verify-change",
            "opsx verify",
            "CRITICAL",
            "task full",
            "openspec validate --all",
            "openspec config profile",
            "openspec update",
            "AGENTS.md",
            "openspec/config.yaml",
        )
        for relative in localized_pages:
            en_text = read(EN / relative)
            ru_text = read(RU / relative)
            assert fenced_blocks(en_text) == fenced_blocks(ru_text), (
                f"verify guidance fenced blocks differ for {relative}"
            )
            en_flat = flat(en_text)
            ru_flat = flat(ru_text)
            for needle in common:
                assert needle in en_flat, f"{needle!r} missing from EN {relative}"
                assert needle in ru_flat, f"{needle!r} missing from RU {relative}"
            assert "advisory" in en_flat, f"EN {relative} must mark verify advisory"
            assert "рекоменд" in ru_flat.lower(), f"RU {relative} must mark verify advisory"
            assert "sync does not manage" in en_flat.lower(), (
                f"EN {relative} must state sync ownership boundary"
            )
            assert "sync не управляет" in ru_flat.lower(), (
                f"RU {relative} must state sync ownership boundary"
            )

        config = read(ROOT / "openspec" / "config.yaml")
        for needle in (
            "openspec-verify-change",
            "opsx verify",
            "advisory",
            "CRITICAL",
            "task full",
            "openspec validate --all",
            "explicit operator",
            "do not add a required gate or CI step",
        ):
            assert needle in config, f"config archive guidance missing {needle!r}"

        example = "\n".join(
            read(ROOT / "templates" / "examples" / "example-change" / name)
            for name in ("proposal.md", "design.md", "tasks.md")
        )
        for needle in (
            "openspec-verify-change",
            "opsx verify",
            "CRITICAL",
            "advisory",
            "task full",
            "openspec validate --all",
        ):
            assert needle in example, f"example change missing verify needle {needle!r}"

        foundation_spec = read(ROOT / "openspec" / "specs" / "governance" / "spec.md")
        for needle in (
            "### Requirement: Changes are verified against artifacts before archiving",
            "openspec-verify-change",
            "opsx verify",
            "CRITICAL",
            "openspec config profile",
            "openspec update",
            "operator",
        ):
            assert needle in foundation_spec, f"foundation spec missing {needle!r}"

    def test_conventional_commits_rule_is_documented_copyable_and_gate_free(self):
        fragment = ROOT / "templates" / "planning-rules" / "commits.md"
        assert fragment.is_file(), f"missing commit convention fragment: {fragment}"
        fragment_text = read(fragment)
        fragment_flat = flat(fragment_text)
        commit_types = (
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
        for needle in (
            "Conventional Commits 1.0.0",
            "<type>[optional scope]: <description>",
            "BREAKING CHANGE:",
            "imperative English",
            "MUST NOT contain secrets",
            "subsequent commits",
            "Existing history is not rewritten",
            "explicit operator command",
            "documented convention",
            "not a new required hook, task, CI check or tool",
            "Sync does not manage",
            "AGENTS.md",
        ):
            assert needle in fragment_flat, f"commits.md missing {needle!r}"
        for commit_type in commit_types:
            assert f"`{commit_type}`" in fragment_text, f"commits.md missing {commit_type}"

        rules_readme = read(ROOT / "templates" / "planning-rules" / "README.md")
        assert "[commits.md](commits.md)" in rules_readme
        assert "Conventional Commits 1.0.0" in rules_readme

        agents = flat(read(AGENTS))
        for needle in (
            "Conventional Commits 1.0.0",
            "<type>[optional scope]: <description>",
            "BREAKING CHANGE:",
            "templates/planning-rules/commits.md",
            "composed agent",
            "not a new required gate, hook or tool",
            "explicit-operator-command only",
        ):
            assert needle in agents, f"AGENTS.md missing commit rule needle {needle!r}"
        for commit_type in commit_types:
            assert f"`{commit_type}`" in agents

        config = flat(read(ROOT / "openspec" / "config.yaml"))
        for needle in (
            "Conventional Commits 1.0.0",
            "<type>[optional scope]: <description>",
            "BREAKING CHANGE:",
            "templates/planning-rules/commits.md",
            "explicit operator command",
            "not a new required gate, hook or tool",
        ):
            assert needle in config, f"openspec/config.yaml missing commit rule needle {needle!r}"

        governance_en = read(GOVERNANCE)
        governance_ru = read(RU / "explanation" / "governance.md")
        planning_en = read(PLANNING)
        planning_ru = read(RU / "explanation" / "planning-rules.md")
        assert "## Commit conventions" in governance_en
        assert "## Соглашение" in governance_ru
        assert "коммитах" in governance_ru
        for relative in ("explanation/governance.md", "explanation/planning-rules.md"):
            en_text = read(EN / relative)
            ru_text = read(RU / relative)
            assert fenced_blocks(en_text) == fenced_blocks(ru_text), (
                f"commit convention fenced blocks differ for {relative}"
            )
            assert "Conventional Commits 1.0.0" in en_text
            assert "Conventional Commits 1.0.0" in ru_text
            assert "[commits.md](../../../templates/planning-rules/commits.md)" in en_text, (
                f"EN {relative} must link the copyable commits fragment"
            )
            assert "[commits.md](../../../templates/planning-rules/commits.md)" in ru_text, (
                f"RU {relative} must link the copyable commits fragment"
            )
        for needle in (
            "<type>[optional scope]: <description>",
            "BREAKING CHANGE:",
            "no secrets",
            "explicit operator command",
            "not a new required task, hook, CI check or tool",
        ):
            assert needle in flat(governance_en)
        assert "не переписывается" in flat(governance_ru)
        assert "явной команде оператора" in flat(governance_ru)
        assert "не новая обязательная задача, хук, CI-проверка или инструмент" in flat(
            governance_ru
        )
        assert "Sync не управляет" in flat(governance_ru)
        assert "never rewritten" in flat(governance_en)
        assert "explicit operator command" in flat(governance_en)
        assert "[Commit conventions](governance.md#commit-conventions)" in flat(planning_en)
        assert "governance.md#соглашение-о-коммитах" in flat(planning_ru)  # noqa: RUF001
        assert '<a href="governance.md#соглашение-о-коммитах">' in planning_ru  # noqa: RUF001
        assert "commits.md](../../../templates/planning-rules/commits.md)" in flat(planning_ru)
        assert "no new required gate, hook or tool" in flat(planning_en)
        assert "не добавляется новый обязательный гейт, хук или инструмент" in flat(planning_ru)

        for path in (
            ROOT / "docs" / "en" / "explanation" / "planning-rules.md",
            ROOT / "docs" / "ru" / "explanation" / "planning-rules.md",
        ):
            self._assert_local_links_resolve(path)
        for planning_text in (planning_en, planning_ru):
            flat_planning = flat(planning_text)
            assert "Conventional Commits 1.0.0" in flat_planning
            assert "<type>[optional scope]: <description>" in flat_planning
            for commit_type in commit_types:
                assert f"`{commit_type}`" in flat_planning
            assert "`!`" in flat_planning
            assert "`BREAKING CHANGE:`" in flat_planning
            assert "DevBase" in flat_planning
        flat_planning_en = flat(planning_en)
        flat_planning_ru = flat(planning_ru)
        for needle in (
            "imperative English",
            "no secrets",
            "DevBase and in consuming, generated or run-via-DevBase projects",
        ):
            assert needle in flat_planning_en, f"{needle!r} missing from EN planning rules"
        for needle in (
            "повелительном наклонении на английском",
            "не содержат секретов",
            "в DevBase и в потребляющих, сгенерированных или запускаемых через DevBase проектах",
        ):
            assert needle in flat_planning_ru, f"{needle!r} missing from RU planning rules"
        assert (
            "subsequent commits in DevBase and in consuming, generated or run-via-DevBase projects"
            in flat(read(ROOT / "openspec" / "config.yaml"))
        )

        combined = "\n".join(
            [
                fragment_text,
                rules_readme,
                read(AGENTS),
                read(ROOT / "openspec" / "config.yaml"),
                governance_en,
                governance_ru,
                planning_en,
                planning_ru,
            ]
        ).lower()
        for stale in (
            "free-form commit",
            "no commit convention",
            "any commit format",
            "commit messages are unrestricted",
            "commit message format is optional",
            "commitlint",
        ):
            assert stale not in combined, f"stale commit-convention claim: {stale!r}"

    def test_multilingual_changelog_rule_is_documented_copyable_and_links_resolve(self):
        readme = read(README)
        assert "[changelog](CHANGELOG.md)" in readme
        self._assert_local_links_resolve(README)

        chooser_path = ROOT / "CHANGELOG.md"
        en_changelog_path = ROOT / "changelog" / "en.md"
        ru_changelog_path = ROOT / "changelog" / "ru.md"
        for path in (chooser_path, en_changelog_path, ru_changelog_path):
            assert path.is_file(), f"missing changelog file: {path}"
            self._assert_local_links_resolve(path)
        chooser = read(chooser_path)
        assert "(changelog/en.md)" in chooser
        assert "(changelog/ru.md)" in chooser
        assert "Keep a Changelog" in chooser
        assert "no automatic generator" in chooser.lower()
        assert "(templates/planning-rules/changelog.md)" in chooser
        en_changelog = read(en_changelog_path)
        ru_changelog = read(ru_changelog_path)
        assert re.findall(r"^## .+$", en_changelog, re.MULTILINE) == re.findall(
            r"^## .+$", ru_changelog, re.MULTILINE
        )
        for text, switch, counterpart in (
            (en_changelog, "[Русский](ru.md)", "English"),
            (ru_changelog, "[English](en.md)", "Русский"),
        ):
            assert switch in text
            assert counterpart in text
            assert "## [Unreleased]" in text
            for section in ("Added", "Changed", "Security"):
                assert f"### {section}" in text
            assert "Conventional Commits 1.0.0" in text
            assert "(../templates/planning-rules/changelog.md)" in text
            assert "(../templates/planning-rules/commits.md)" in text
            assert "(../CHANGELOG.md)" in text
            assert "## [0.1.0] - 2026-12-22" in text
            assert text.index("## [Unreleased]") < text.index("## [0.1.0]")

        fragment_path = ROOT / "templates" / "planning-rules" / "changelog.md"
        assert fragment_path.is_file(), f"missing changelog fragment: {fragment_path}"
        fragment = read(fragment_path)
        fragment_flat = flat(fragment)
        for needle in (
            "multilingual changelog",
            "changelog/en.md",
            "changelog/ru.md",
            "root `CHANGELOG.md` language chooser",
            "docs/README.md",
            "changelog/<locale>.md",
            "language-switch links",
            "Keep a Changelog-style headings",
            "## [Unreleased]",
            "YYYY-MM-DD",
            "human-written entries",
            "user-visible impact",
            "Conventional Commits 1.0.0",
            "[Conventional Commits 1.0.0](commits.md)",
            "documented convention only",
            "Do not add a changelog generator",
            "new required gate",
            "Sync does not manage",
            "AGENTS.md",
            "MUST NOT contain secrets",
        ):
            assert needle in fragment_flat, f"changelog.md missing {needle!r}"
        for section in ("Added", "Changed", "Fixed", "Removed", "Security"):
            assert f"### {section}" in fragment
        rules_readme = read(ROOT / "templates" / "planning-rules" / "README.md")
        assert "[changelog.md](changelog.md)" in rules_readme
        assert "multilingual changelog" in rules_readme.lower()

        agents = flat(read(AGENTS))
        for needle in (
            "multilingual changelog",
            "changelog/en.md",
            "changelog/ru.md",
            "CHANGELOG.md",
            "changelog/<locale>.md",
            "language-switch links",
            "Keep a Changelog-style sections",
            "Unreleased",
            "Added",
            "Changed",
            "Fixed",
            "Removed",
            "Security",
            "human-written",
            "user-visible",
            "never auto-generated",
            "no generator, tool, hook, check or new required gate",
            "templates/planning-rules/changelog.md",
            "composed agent",
            "without invented release tags or versions",
        ):
            assert needle in agents, f"AGENTS.md missing changelog needle {needle!r}"

        config = flat(read(ROOT / "openspec" / "config.yaml"))
        for needle in (
            "multilingual changelog",
            "changelog/en.md",
            "changelog/ru.md",
            "CHANGELOG.md",
            "changelog/<locale>.md",
            "Keep a Changelog-style sections",
            "Unreleased",
            "Added",
            "Changed",
            "Fixed",
            "Removed",
            "Security",
            "human-written",
            "user-visible",
            "never auto-generated",
            "no generator, tool, hook, check or new required gate",
            "templates/planning-rules/changelog.md",
            "bootstrap common skeleton",
            "composed agent instructions",
        ):
            assert needle in config, f"openspec/config.yaml missing changelog needle {needle!r}"

        governance_en = read(GOVERNANCE)
        governance_ru = read(RU / "explanation" / "governance.md")
        planning_en = read(PLANNING)
        planning_ru = read(RU / "explanation" / "planning-rules.md")
        reference_en_path = EN / "reference" / "changelog.md"
        reference_ru_path = RU / "reference" / "changelog.md"
        reference_en = read(reference_en_path)
        reference_ru = read(reference_ru_path)
        bootstrap_en = read(EN / "reference" / "bootstrap.md")
        bootstrap_ru = read(RU / "reference" / "bootstrap.md")
        skill_en = read(EN / "reference" / "skill.md")
        skill_ru = read(RU / "reference" / "skill.md")
        assert "## Multilingual changelogs" in governance_en
        assert governance_en.count("## Multilingual changelogs") == 1
        assert "## Мультиязычные журналы изменений" in governance_ru
        assert "**Language:** English | [Русский](../../ru/reference/changelog.md)" in reference_en
        assert "**Язык:** [English](../../en/reference/changelog.md) | Русский" in reference_ru
        for relative in (
            "reference/changelog.md",
            "explanation/governance.md",
            "explanation/planning-rules.md",
            "reference/bootstrap.md",
            "reference/skill.md",
        ):
            en_text = read(EN / relative)
            ru_text = read(RU / relative)
            assert fenced_blocks(en_text) == fenced_blocks(ru_text), (
                f"changelog fenced blocks differ for {relative}"
            )
            self._assert_local_links_resolve(EN / relative)
            self._assert_local_links_resolve(RU / relative)

        for label, text in (
            ("EN governance", governance_en),
            ("RU governance", governance_ru),
            ("EN planning rules", planning_en),
            ("RU planning rules", planning_ru),
            ("EN changelog reference", reference_en),
            ("RU changelog reference", reference_ru),
        ):
            flat_text = flat(text)
            lowered = flat_text.lower()
            for needle in (
                "changelog/en.md",
                "changelog/ru.md",
                "CHANGELOG.md",
                "changelog/<locale>.md",
                "Keep a Changelog",
                "Unreleased",
                "Added",
                "Changed",
                "Fixed",
                "Removed",
                "Security",
                "Conventional Commits 1.0.0",
            ):
                assert needle in flat_text, f"{label} missing {needle!r}"
            switch_needle = "language-switch" if label.startswith("EN") else "переключения языка"
            assert switch_needle in lowered, f"{label} missing {switch_needle!r}"
            assert "templates/planning-rules/changelog.md" in flat_text
        for label, text in (
            ("EN governance", governance_en),
            ("EN planning rules", planning_en),
            ("EN changelog reference", reference_en),
        ):
            flat_lower = flat(text).lower()
            for needle in ("human-written", "user-visible", "new required gate"):
                assert needle in flat_lower, f"{label} missing {needle!r}"
        for label, text in (
            ("RU governance", governance_ru),
            ("RU planning rules", planning_ru),
            ("RU changelog reference", reference_ru),
        ):
            assert "написанные вручную" in flat(text), f"{label} missing human-written note"
            assert "видимых пользователю" in flat(text), f"{label} missing user-visible note"
            assert "обязательный гейт" in flat(text).lower(), f"{label} missing gate boundary"
        assert "[Multilingual changelogs](governance.md#multilingual-changelogs)" in flat(
            planning_en
        )
        assert "governance.md#мультиязычные-журналы-изменений" in flat(planning_ru)
        for text in (bootstrap_en, bootstrap_ru):
            for needle in (
                "CHANGELOG.md",
                "changelog/en.md",
                "changelog/ru.md",
                "changelog/<locale>.md",
                "Keep a Changelog",
                "templates/planning-rules/changelog.md",
            ):
                assert needle in flat(text), f"bootstrap reference missing {needle!r}"
        assert "multilingual changelog" in flat(bootstrap_en).lower()
        assert "мультиязычн" in flat(bootstrap_ru).lower()
        assert "never auto-generated" in flat(bootstrap_en).lower()
        assert "не генерируются автоматически" in flat(bootstrap_ru).lower()
        for text in (skill_en, skill_ru):
            for needle in (
                "changelog/en.md",
                "changelog/ru.md",
                "CHANGELOG.md",
                "changelog/<locale>.md",
                "templates/planning-rules/changelog.md",
            ):
                assert needle in flat(text), f"skill reference missing {needle!r}"
        for index_path in (EN_INDEX, RU_INDEX):
            assert "reference/changelog.md" in read(index_path)
        assert "CHANGELOG.md" in read(DOCS_INDEX)

        combined = "\n".join(
            [
                fragment,
                read(ROOT / "templates" / "planning-rules" / "README.md"),
                read(AGENTS),
                read(ROOT / "openspec" / "config.yaml"),
                governance_en,
                governance_ru,
                planning_en,
                planning_ru,
                reference_en,
                reference_ru,
            ]
        ).lower()
        for stale in (
            "single changelog file with all languages inline",
            "changelog generator is required",
            "new required changelog gate",
        ):
            assert stale not in combined, f"stale changelog claim: {stale!r}"

    def test_bootstrap_docs_cover_renderer_skeleton_templates_and_commit_inheritance(self):
        how_to_en = read(EN / "how-to" / "bootstrap-project.md")
        how_to_ru = read(RU / "how-to" / "bootstrap-project.md")
        reference_en = read(EN / "reference" / "bootstrap.md")
        reference_ru = read(RU / "reference" / "bootstrap.md")
        toolchain_en = read(EN / "reference" / "toolchain.md")
        toolchain_ru = read(RU / "reference" / "toolchain.md")
        assert fenced_blocks(how_to_en) == fenced_blocks(how_to_ru), (
            "bootstrap how-to fenced blocks must match exactly between locales"
        )
        assert fenced_blocks(reference_en) == fenced_blocks(reference_ru), (
            "bootstrap reference fenced blocks must match exactly between locales"
        )
        assert fenced_blocks(toolchain_en) == fenced_blocks(toolchain_ru), (
            "toolchain reference fenced blocks must match exactly between locales"
        )
        assert (
            "**Language:** English | [Русский](../../ru/how-to/bootstrap-project.md)" in how_to_en
        )
        assert "**Language:** English | [Русский](../../ru/reference/bootstrap.md)" in reference_en
        assert "**Language:** English | [Русский](../../ru/reference/toolchain.md)" in toolchain_en
        assert "**Язык:** [English](../../en/how-to/bootstrap-project.md) | Русский" in how_to_ru
        assert "**Язык:** [English](../../en/reference/bootstrap.md) | Русский" in reference_ru
        assert "**Язык:** [English](../../en/reference/toolchain.md) | Русский" in toolchain_ru

        reference_needles = (
            "scripts/bootstrap.py",
            "python3 scripts/bootstrap.py list",
            "render TEMPLATE",
            "--project",
            "--holder",
            "--year",
            "DEVBASE_TASKFILE",
            "--output",
            "--force",
            "@@PROJECT_NAME@@",
            "@@COPYRIGHT_HOLDER@@",
            "@@COPYRIGHT_YEAR@@",
            "@@DEVBASE_SOURCE@@",
            "templates/bootstrap/",
            ".tmpl",
            "templates/agents/core.md",
            "templates/agents/<template>.md",
            "AGENTS.md",
            ".devbase/config.toml",
            ".devbase/gates.toml",
            "taskfile.yml",
            ".pre-commit-config.yaml",
            "mise.toml",
            ".github/workflows/ci.yml",
            "docs/en/README.md",
            "docs/ru/README.md",
            "devbase-fast.yml",
            "devbase-pre-push.yml",
            "devbase-full.yml",
            "contents: read",
            "ci.actionlint",
            "ci.zizmor",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
            "dev:check-core-license-policy",
            "pre-push",
            "fast",
            "full",
            "[license]",
            "copyright_holder",
            "copyright_year",
            "spdx",
            "[overrides]",
            "python.pytest",
            "uv sync --locked",
            "argparse",
            "pytest-xdist",
            'ruff = "0.17.8"',
            'ty = "1.5.0"',
            'uv = "0.14.0"',
            "Node LTS `26.15.1`",
            "npm",
            "package-lock.json",
            "oxlint",
            "oxfmt",
            "tsc --noEmit",
            "vitest",
            "NOASSERTION",
            "LGPL",
            "bun.lock",
            "bun.lockb",
            "clap",
            "nextest",
            "cargo nextest run",
            "cargo deny --offline check bans sources",
            "cargo fetch --locked",
            "deny.toml",
            "[bans]",
            "[sources]",
            "core.license-policy",
            "flag",
            "testing",
            "gofmt",
            "go vet",
            "staticcheck",
            "govulncheck",
            "-db",
            "Conventional Commits 1.0.0",
            "<type>[optional scope]: <description>",
            "BREAKING CHANGE:",
            "docs-site",
            "Tauri",
            "DevBase skill",
            "conventional-commits",
            "templates/planning-rules/**",
            "remote/taskfile.yml",
            ".pre-commit-config.yaml",
            "task dev:setup",
            "flatten: true",
        )
        for text in (reference_en, reference_ru):
            flat_text = flat(text)
            for needle in reference_needles:
                assert needle in flat_text, f"{needle!r} missing from bootstrap reference"
            for commit_type in (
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
            ):
                assert f"`{commit_type}`" in flat_text
        for needle in (
            "English imperative description",
            "no history rewriting",
            "explicit-operator-command",
            "vulnerability database",
        ):
            assert needle in flat(reference_en)
        for needle in (
            "повелительном наклонении",
            "история не переписывается",
            "команде оператора",
            "база уязвимостей",
        ):
            assert needle in flat(reference_ru)
        assert "project-owned" in reference_en
        assert "принадлежащий проекту" in reference_ru

        render_block = find_block(
            how_to_en,
            "bash",
            "scripts/bootstrap.py render python",
            "--project example-python",
            "--holder",
            "--year",
            "--output ../example-python",
        )
        assert "--project example-python" in render_block
        find_block(how_to_en, "bash", "python3 scripts/bootstrap.py list")
        find_block(
            how_to_en,
            "bash",
            "cd ../example-python",
            "task dev:setup",
            "task dev:sync -- --dry-run",
            "task dev:check",
            "task fast",
        )
        find_block(how_to_en, "bash", "task pre-push", "task full")
        tauri_render_block = find_block(
            how_to_en,
            "bash",
            "scripts/bootstrap.py render tauri-rust-gui",
            "--project example-tauri",
            "--holder",
            "--year",
            "--output ../example-tauri",
        )
        assert "--project example-tauri" in tauri_render_block
        find_block(
            how_to_en,
            "bash",
            "cd ../example-tauri",
            "task dev:setup",
            "npm ci",
            "task dev:check",
            "task fast",
        )
        find_block(how_to_en, "bash", "npm run tauri -- dev", "npm run tauri -- build")

        how_to_needles = (
            "python3 scripts/bootstrap.py list",
            "scripts/bootstrap.py render python",
            "--project example-python",
            "--output ../example-python",
            "cd ../example-python",
            "task dev:setup",
            "task dev:sync -- --dry-run",
            "task dev:check",
            "task fast",
            "remote/taskfile.yml",
            ".pre-commit-config.yaml",
            "flatten: true",
            "task pre-push",
            "task full",
            "task dev:sync -- --dry-run",
            "Conventional Commits 1.0.0",
            "<type>[optional scope]: <description>",
            "BREAKING CHANGE:",
            "npm install",
            "package-lock.json",
            "NOASSERTION",
            "LGPL",
            "bun.lock",
            "bun.lockb",
            "actionlint",
            "zizmor",
            "dev:check-core-license-policy",
            "docs-site",
            "Tauri",
            "DevBase skill",
            "conventional-commits",
            "templates/planning-rules/**",
        )
        for text in (how_to_en, how_to_ru):
            flat_text = flat(text)
            for needle in how_to_needles:
                assert needle in flat_text, f"{needle!r} missing from bootstrap how-to"
            assert "python3 ../devbase/scripts/devbase.py" not in flat_text
            assert 'source = "../devbase"' not in flat_text
        for index_path, index_needles in (
            (
                EN_INDEX,
                (
                    "optional docs-site and Tauri template trees",
                    "DevBase skill package is covered separately",
                ),
            ),
            (
                RU_INDEX,
                (
                    "необязательные деревья шаблонов docs-site и Tauri",
                    "пакет навыка DevBase описан отдельно",
                ),
            ),
        ):
            flat_index = flat(read(index_path))
            for needle in index_needles:
                assert needle in flat_index, (
                    f"index {index_path.name} missing bootstrap scope summary {needle!r}"
                )
        for needle in ("explicit-operator-command only", "never overwritten"):
            assert needle in flat(how_to_en)
        for needle in ("команде оператора", "не перезаписываются"):
            assert needle in flat(how_to_ru)

        tauri_pages = (
            how_to_en,
            how_to_ru,
            reference_en,
            reference_ru,
            toolchain_en,
            toolchain_ru,
        )
        tauri_needles = (
            "tauri-rust-gui",
            "Tauri 2",
            "Rune",
            "Electron",
            "Node LTS `26.15.1`",
            "`npm`",
            "package-lock.json",
            "NOASSERTION",
            "LGPL",
            "bun.lock",
            "bun.lockb",
            "@tauri-apps/cli",
            "2.13.1",
            "tauri-build",
            "2.8.1",
            "`vite` `7.3.8`",
            "`tauri` `2.13.1`",
            "`tauri-build` `2.8.1`",
            "Apache-2.0 OR MIT",
            "core.license-policy",
            "pre-push",
            "full",
            "fast",
            "core:default",
            "deny-by-default",
            "npm run tauri -- icon",
            "path/to/app-icon.png",
            "TAURI_SIGNING_PRIVATE_KEY",
            "TAURI_SIGNING_PRIVATE_KEY_PASSWORD",
            "npm run tauri -- dev",
            "npm run tauri -- build",
            ".bootstrap.toml",
            'agent = "rust"',
            "H1",
            "H2",
            "VitePress `1.6.4`",
            "docs-site",
            "ci-pack",
            "security",
            'profiles = ["core", "ci", "rust", "typescript"]',
            "ci.actionlint",
            "ci.zizmor",
            '"aqua:rhysd/actionlint" = "1.7.12"',
            '"aqua:zizmorcore/zizmor" = "1.33.1"',
            "ci.github",
            "devbase-fast.yml",
            "devbase-pre-push.yml",
            "devbase-full.yml",
            ".github/actions/devbase-setup/action.yml",
            ".github/workflows/ci.yml",
            "Cargo.lock",
        )
        for text in tauri_pages:
            flat_text = flat(text)
            for needle in tauri_needles:
                assert needle in flat_text, (
                    f"Tauri docs needle {needle!r} missing from EN/RU bootstrap pages"
                )

        assert "no `pre-commit` hook" in flat(reference_en)
        assert "без хука `pre-commit`" in flat(reference_ru)
        for text in (how_to_en, reference_en, toolchain_en):
            lowered_flat = flat(text).lower()
            for needle in (
                "future stack",
                "no rune crates",
                "electron is not included",
                "user-installed",
                "no dedicated tauri agent",
                "hook",
                "binary placeholder",
                "tauri 2-line version constraints",
                "resolved via `cargo.lock`",
            ):
                assert needle in lowered_flat, f"Tauri EN docs needle {needle!r} missing"
        for text in (how_to_ru, reference_ru, toolchain_ru):
            lowered_flat = flat(text).lower()
            for needle in (
                "будущий стек",
                "реализации rune",
                "electron не включается",
                "необязател",
                "отдельного агента tauri",
                "хук",
                "бинарн",
                "линии tauri 2",
                "разрешаются через `cargo.lock`",
            ):
                assert needle in lowered_flat, f"Tauri RU docs needle {needle!r} missing"
        for text, needle in (
            (how_to_en, "bootstrap pack owns the renderer, common skeleton"),
            (reference_en, "bootstrap pack owns the renderer, common skeleton"),
            (how_to_ru, "пакет bootstrap владеет рендерером, общим скелетом"),
            (reference_ru, "пакет bootstrap владеет рендерером, общим скелетом"),
        ):
            assert needle in flat(text).lower(), f"bootstrap scope needle {needle!r} missing"

        for text in (how_to_en, how_to_ru, reference_en, reference_ru):
            flat_text = flat(text)
            for needle in (
                "`@tauri-apps/cli` `2.13.1`",
                "`tauri` `2.13.1`",
                "`tauri-build` `2.8.1`",
                "`vite` `7.3.8`",
                "templates/agents/rust.md",
            ):
                assert needle in flat_text, f"Tauri pin/agent needle {needle!r} missing"
        for text in (toolchain_en, toolchain_ru):
            assert '"npm:@tauri-apps/cli" = "2.13.1"' in flat(text), (
                "toolchain must document the canonical Tauri CLI pin"
            )

        allowed_placeholders = {
            "@@PROJECT_NAME@@",
            "@@COPYRIGHT_HOLDER@@",
            "@@COPYRIGHT_YEAR@@",
            "@@DEVBASE_SOURCE@@",
            "@@...@@",
        }
        for text in tauri_pages:
            found_placeholders = set(re.findall(r"@@[^@\r\n]*@@", text))
            assert found_placeholders - allowed_placeholders == set(), (
                "unexpected placeholder in bootstrap/toolchain docs"
            )
            for forbidden in (
                "<from-secret-manager>",
                "REPLACE_ME",
                "CHANGEME",
                'TAURI_SIGNING_PRIVATE_KEY="',
                'TAURI_SIGNING_PRIVATE_KEY_PASSWORD="',
            ):
                assert forbidden not in text, f"secret placeholder {forbidden!r} in docs"

        for text in tauri_pages:
            lowered = text.lower()
            for stale in (
                "core.secrets",
                "core.vulnerabilities",
                "core.security",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
                "requires `spdx`",
                "required `spdx`",
                "spdx is required",
                "`spdx` field is required",
                "обязательное поле `spdx`",
                "`spdx` обязателен",
                "требуется поле `spdx`",
                "rune is implemented",
                "rune implementation is included",
                "rune crates are included",
                "includes rune crates",
                "electron is included",
                "electron dependency is included",
                "electron is the default",
                "uses electron",
                "bun is the default",
                "bun is pinned",
                "bun is a default",
                "bun is required",
                "bun is the package manager",
                "use bun",
                "bun lockfile is supported",
                "bun.lock is supported",
                "bun.lockb is supported",
                "bun install",
                'bun = "',
                "license policy runs in fast",
                "license-policy runs in fast",
                "license policy is in fast",
                "runs during fast",
                "license policy hook",
                "license-policy hook",
                "license policy has a hook",
                "tauri template includes vitepress",
                "tauri depends on vitepress",
                "tauri uses vitepress",
                "vitepress is a tauri dependency",
                "tauri template pins vitepress",
                "vitepress is part of the tauri template",
                "bootstrap ships docs-site",
                "bootstrap ships the skill",
                "docs-site template is shipped by bootstrap",
                "devbase skill is shipped by bootstrap",
                'profiles = ["core", "rust", "typescript"]',
                "selects the `core`, `rust` and `typescript` profiles",
                "without `ci`",
                "без `ci`",
                "selects no `ci`",
                "не выбирает `ci`",
                "greeting command",
                "командой `greeting`",
                "exact cargo resolution",
                "точное разрешение cargo",
            ):
                assert stale not in lowered, f"stale bootstrap claim {stale!r} in docs"

    def test_stack_expansion_docs_cover_components_pins_bun_and_caveats(self):
        stacks_en = read(EN / "reference" / "stacks.md")
        stacks_ru = read(RU / "reference" / "stacks.md")
        assert fenced_blocks(stacks_en) == fenced_blocks(stacks_ru), (
            "stack reference fenced blocks must match exactly between locales"
        )
        for component in (
            "python.ruff",
            "python.ty",
            "python.uv",
            "python.pytest",
            "rust.rustfmt",
            "rust.clippy",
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
            assert component in stacks_en, f"{component!r} missing from EN stack reference"
            assert component in stacks_ru, f"{component!r} missing from RU stack reference"

        common_en = (
            'uv = "0.14.0"',
            "Apache-2.0 OR MIT",
            "pipx:pytest",
            "9.2.0",
            "26.15.1",
            "npm:oxlint",
            "npm:oxfmt",
            "npm:typescript",
            "7.1.2",
            "npm:vitest",
            "5.1.2",
            "cargo-nextest",
            "0.9.154",
            "cargo-deny",
            "0.22.3",
            "MIT OR Apache-2.0",
            'go = "1.27.5"',
            "BSD-3-Clause",
            "staticcheck",
            "2026.2.2",
            "go:golang.org/x/vuln/cmd/govulncheck",
            "1.11.0",
            "Node LTS",
            "npm",
            "package-lock.json",
            "Bun",
            "NOASSERTION",
            "LGPL",
            "permissive",
            "allow-tier",
            "bun.lock",
            "bun.lockb",
            ".oxlintrc.json",
            ".oxfmtrc.json",
            "exclude_components",
            "[bans]",
            "[sources]",
            "[licenses]",
            "[advisories]",
            "core.license-policy",
            "cargo deny --offline check bans sources",
            "clap",
            "govulncheck ./...",
            "full",
            "pre-push",
            "-db",
            "mirror",
            "permissive/allow-tier",
            "Conventional Commits 1.0.0",
            "commits.md",
            "one Oxc stack",
            "standard library",
            "vulnerability database",
            "user-installed",
            "destination",
            "module cache",
            "local vulnerability database",
            "unreachable",
            "Rejected higher-sprawl alternatives",
            "Poetry",
            "Conda",
            "pip-tools",
            "Black",
            "isort",
            "Flake8",
            "Pylint",
            "mypy",
            "pyright",
            "second test runner",
            "third-party runtime dependencies",
            "`uv`/`ruff`/`ty`/`pytest`",
        )
        for needle in common_en:
            assert needle.lower() in flat(stacks_en).lower(), (
                f"{needle!r} missing from EN stack reference"
            )
        for needle in (
            'uv = "0.14.0"',
            "pipx:pytest",
            "npm:typescript",
            "cargo-nextest",
            "cargo-deny",
            'go = "1.27.5"',
            "staticcheck",
            "go:golang.org/x/vuln/cmd/govulncheck",
            "Node LTS",
            "package-lock.json",
            "Bun",
            "NOASSERTION",
            "LGPL",
            "permissive",
            "bun.lock",
            "bun.lockb",
            ".oxlintrc.json",
            ".oxfmtrc.json",
            "exclude_components",
            "[bans]",
            "[sources]",
            "[licenses]",
            "[advisories]",
            "core.license-policy",
            "cargo deny --offline check bans sources",
            "clap",
            "govulncheck ./...",
            "full",
            "-db",
            "baseline.md",
            "Conventional Commits 1.0.0",
            "commits.md",
            "необязателен",
            "коллизи",
            "стандартную библиотеку",
            "база уязвимостей",
            "зеркало",
            "кэш модулей",
            "локальная база уязвимостей",
            "недоступная база",
            "Отклонённые альтернативы",
            "Poetry",
            "Conda",
            "pip-tools",
            "Black",
            "isort",
            "Flake8",
            "Pylint",
            "mypy",
            "pyright",
            "второй test runner",
            "сторонних runtime-зависимостей",
            "`uv`/`ruff`/`ty`/`pytest`",
        ):
            assert needle.lower() in flat(stacks_ru).lower(), (
                f"{needle!r} missing from RU stack reference"
            )

        page_needles = {
            "reference/components.md": (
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
                "NOASSERTION",
                "LGPL",
                ".oxlintrc.json",
                ".oxfmtrc.json",
                "exclude_components",
            ),
            "reference/toolchain.md": (
                'uv = "0.14.0"',
                "pipx:pytest",
                "npm:typescript",
                "npm:vitest",
                "cargo-nextest",
                "cargo-deny",
                'go = "1.27.5"',
                "staticcheck",
                "go:golang.org/x/vuln/cmd/govulncheck",
                "Node LTS",
                "package-lock.json",
                "NOASSERTION",
                "LGPL",
                "bun.lock",
                "bun.lockb",
                "govulncheck",
                "core.license-policy",
                "permissive",
                "baseline.md",
                '"npm:@tauri-apps/cli"',
                "2.13.1",
                "tauri-rust-gui",
                "tauri-build",
                "7.3.8",
                "TAURI_SIGNING_PRIVATE_KEY",
                "TAURI_SIGNING_PRIVATE_KEY_PASSWORD",
                "core:default",
                "deny-by-default",
                "docs-site",
                "ci-pack",
                "rune",
                "electron",
            ),
            "reference/gates.md": (
                "python.pytest",
                "typescript.vitest",
                "rust.nextest",
                "rust.deny",
                "go.govulncheck",
                "cargo-deny",
                "core.license-policy",
                "full",
            ),
            "reference/config.md": (
                "typescript",
                "go",
                ".oxlintrc.json",
                ".oxfmtrc.json",
                "exclude_components",
            ),
            "reference/cli.md": (
                "typescript",
                ".oxlintrc.json",
                ".oxfmtrc.json",
                "exclude_components",
                "collision",
            ),
            "explanation/architecture.md": (
                "python.uv",
                "typescript",
                "go",
                "NOASSERTION",
                "LGPL",
                "bun.lock",
                "govulncheck",
                "collision",
            ),
            "how-to/adopt-components.md": (
                "python.uv",
                "python.pytest",
                "rust.nextest",
                "typescript.vitest",
                "go.govulncheck",
                "NOASSERTION",
                "exclude_components",
            ),
            "how-to/install-toolchain.md": (
                'uv = "0.14.0"',
                "pipx:pytest",
                "npm:typescript",
                "cargo-nextest",
                "cargo-deny",
                'go = "1.27.5"',
                "NOASSERTION",
                "LGPL",
                "govulncheck",
                "permissive",
            ),
            "how-to/dogfood-devbase.md": (
                "python.uv",
                "typescript",
                "go",
                "dev:sync",
                "base_fingerprint",
            ),
        }
        for relative, needles in page_needles.items():
            for locale in (EN, RU):
                text = flat(read(locale / relative)).lower()
                for needle in needles:
                    needle_lower = needle.lower()
                    if locale is RU and needle_lower == "collision":
                        needle_lower = "коллиз"
                    assert needle_lower in text, (
                        f"{needle!r} missing from {locale.relative_to(ROOT)}/{relative}"
                    )
        assert "selected component set" in flat(read(EN / "how-to" / "dogfood-devbase.md"))
        assert "выбранного набора компонентов" in flat(read(RU / "how-to" / "dogfood-devbase.md"))

        all_site_text = "\n".join(read(path) for path in self._all_docs()).lower()
        for stale in (
            "bun is the default",
            "bun is pinned",
            "bun is a default",
            "bun lockfile is supported",
            "bun.lock is supported",
            "bun.lockb is supported",
            "bun install",
            'bun = "',
        ):
            assert stale not in all_site_text, f"stale Bun claim {stale!r} in docs"

    def test_docs_site_docs_cover_template_runtime_pages_llms_and_license_boundaries(self):
        how_to_en = read(EN / "how-to" / "bootstrap-docs-site.md")
        how_to_ru = read(RU / "how-to" / "bootstrap-docs-site.md")
        reference_en = read(EN / "reference" / "docs-site.md")
        reference_ru = read(RU / "reference" / "docs-site.md")
        assert fenced_blocks(how_to_en) == fenced_blocks(how_to_ru), (
            "docs-site how-to fenced blocks must match exactly between locales"
        )
        assert fenced_blocks(reference_en) == fenced_blocks(reference_ru), (
            "docs-site reference fenced blocks must match exactly between locales"
        )
        assert (
            "**Language:** English | [Русский](../../ru/how-to/bootstrap-docs-site.md)" in how_to_en
        )
        assert "**Language:** English | [Русский](../../ru/reference/docs-site.md)" in reference_en
        assert "**Язык:** [English](../../en/how-to/bootstrap-docs-site.md) | Русский" in how_to_ru
        assert "**Язык:** [English](../../en/reference/docs-site.md) | Русский" in reference_ru

        render_block = find_block(
            how_to_en,
            "bash",
            "scripts/bootstrap.py render docs-site",
            "--project example-docs",
            "--holder",
            "--year",
            "--output ../example-docs",
        )
        assert "scripts/bootstrap.py render docs-site" in render_block
        docs_install_block = find_block(
            how_to_en,
            "bash",
            "cd ../example-docs",
            "task dev:setup",
            "task dev:sync -- --dry-run",
            "task dev:sync",
            "npm ci",
            "task dev:check",
            "task fast",
        )
        install_lines = [line.strip() for line in docs_install_block.splitlines() if line.strip()]
        assert install_lines.index(
            "task dev:setup -- --target-commit <full-sha>"
        ) < install_lines.index("task dev:sync"), (
            "fresh docs-site render must run task dev:setup before task dev:sync"
        )
        assert "python3 ../devbase/scripts/devbase.py sync --project ." not in how_to_en
        assert 'source = "@@DEVBASE_SOURCE@@"' not in reference_en
        find_block(how_to_en, "bash", "DOCS_BASE=/ npm run docs:build")
        find_block(reference_en, "bash", "npm ci", "npm run docs:build", "npm run docs:llms")
        permissions = find_block(
            reference_en, "yaml", "contents: read", "pages: write", "id-token: write"
        )
        assert "pages: write" in permissions
        assert "id-token: write" in permissions

        common_needles = (
            "docs-site",
            "VitePress `1.6.4`",
            "Node LTS `26.15.1`",
            "npm",
            "package-lock.json",
            "Bun",
            "NOASSERTION",
            "LGPL",
            "bun.lock",
            "bun.lockb",
            "Diátaxis",
            "tutorials/",
            "how-to/",
            "reference/",
            "explanation/",
            "docs/index.md",
            "README.md",
            "index.md",
            "docs/en/",
            "docs/ru/",
            "docs/.vitepress/config.ts",
            "local",
            "ignoreDeadLinks",
            "VITEPRESS_BASE",
            "DOCS_BASE",
            "/devbase/",
            "docs/.vitepress/dist",
            "npm ci",
            "npm run docs:build",
            "npm run docs:llms",
            "scripts/generate-llms.mjs",
            "llms.txt",
            "llms-full.txt",
            ".github/workflows/docs.yml",
            ".github/workflows/devbase-docs-site.yml",
            "ci.github",
            "contents: read",
            "pages: read",
            "pages: write",
            "id-token: write",
            "github-pages",
            "page_url",
            "commit SHA",
            "core.license-policy",
            "pre-push",
            "full",
            "fast",
            "task dev:setup",
            "remote/taskfile.yml",
            ".pre-commit-config.yaml",
            "flatten: true",
        )
        how_to_needles = (
            "scripts/bootstrap.py render docs-site",
            "task dev:setup",
            "task dev:sync",
            "task dev:check",
            "task fast",
            "task pre-push",
            "task full",
            "docs/en/index.md",
            "docs/ru/index.md",
            "offline",
        )
        reference_needles = (
            "scripts/bootstrap.py",
            "task dev:setup",
            "task dev:sync",
            "Fumadocs",
            "Docusaurus",
            "Electron",
            "DOCS_ORIGIN",
            "https://example.invalid",
            "zizmor",
            "offline",
        )
        page_specs = (
            ("en/how-to/bootstrap-docs-site.md", how_to_en, how_to_needles),
            ("ru/how-to/bootstrap-docs-site.md", how_to_ru, how_to_needles),
            ("en/reference/docs-site.md", reference_en, reference_needles),
            ("ru/reference/docs-site.md", reference_ru, reference_needles),
        )
        for relative, text, extra_needles in page_specs:
            flat_text = flat(text)
            for needle in (*common_needles, *extra_needles):
                if needle == "offline" and relative.startswith("ru/"):
                    continue
                assert needle in flat_text, f"{needle!r} missing from {relative}"
            assert "task dev:sync" in flat_text, f"task dev:sync missing from {relative}"
        for how_to_text, needle in (
            (how_to_en, "DevBase drift check (`task dev:check`)"),
            (how_to_ru, "проверку дрейфа DevBase (`task dev:check`)"),
        ):
            assert needle in flat(how_to_text)
        for reference_text, needles in (
            (
                reference_en,
                (
                    "double-quoted TypeScript string literals",
                    "apostrophes",
                    "fresh-render setup with `task dev:setup` and no local checkout",
                    "DevBase drift check (`task dev:check`), not as sync",
                    "third-party actions in managed workflows",
                    "local `./` workflow and action references remain local path references",
                ),
            ),
            (
                reference_ru,
                (
                    "строковые литералы TypeScript в двойных кавычках",
                    "апострофами",
                    "настройку после первого рендера через `task dev:setup` без локальной копии",
                    "проверку дрейфа DevBase (`task dev:check`)",
                    "сторонние действия в управляемых workflow",
                    "локальные ссылки `./`",
                ),
            ),
        ):
            for needle in needles:
                assert needle in flat(reference_text), f"{needle!r} missing from reference"

        for locale, text in (
            ("en", "\n".join((how_to_en, reference_en))),
            ("ru", "\n".join((how_to_ru, reference_ru))),
        ):
            lowered = text.lower()
            for stale in (
                "spdx",
                "core.secrets",
                "core.vulnerabilities",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
                "ci.actionlint",
                "ci.zizmor",
                "dev:check-ci-actionlint",
                "dev:check-ci-zizmor",
                "bun is the default",
                "bun is pinned",
                "bun is a default",
                "bun lockfile is supported",
                "bun.lock is supported",
                "bun.lockb is supported",
                "bun install",
                'bun = "',
                "fumadocs is shipped",
                "docusaurus is shipped",
                "fumadocs is the default",
                "docusaurus is the default",
                "2 moderate",
                "1 critical",
                "task fast runs sync",
                "запускает sync",
            ):
                assert stale not in lowered, f"stale docs-site claim {stale!r} in {locale}"
        assert "rejected and not shipped" in reference_en
        assert "отклонены и не поставляются" in reference_ru
        assert "No duplicate inventory helper" in reference_en
        assert "Дублирующий инструмент инвентаризации" in reference_ru
        assert "non-blocking" in reference_en.lower()
        assert "не блокирует" in reference_ru.lower()
        assert "least privilege" in how_to_en.lower()
        assert "минимальные разрешения" in how_to_ru.lower()

    def test_license_docs_match_generic_placeholders(self):
        template = read(ROOT / "packs/licenses/LICENSE.tmpl")
        for field in ("copyright_holder", "copyright_year"):
            assert f"@@CONFIG:license.{field}@@" in template
        for locale in (EN, RU):
            config = read(locale / "reference/config.md")
            example = tomllib.loads(find_block(config, "toml", "[devbase]", "[license]"))
            assert "copyright_holder" in example["license"]
            assert "copyright_year" in example["license"]
            assert "spdx" not in example["license"]
            assert "policy" not in example["license"]
            assert "@@CONFIG:" in config

    def test_license_pack_cli_and_base_source_docs_match_actual_behavior(self):
        wrong_usage = "license_policy.py licenses [--project DIR] [--devbase DIR]"
        usage = PACK_COMMAND.removesuffix("--project .") + "[--project DIR]"
        for locale in (EN, RU):
            for relative in ("reference/cli.md", "tutorials/getting-started.md"):
                text = read(locale / relative)
                assert usage in text
                assert "dev:check-core-license-policy" in text

        manifest_en = flat(read(EN / "reference" / "manifest.md"))
        manifest_ru = flat(read(RU / "reference" / "manifest.md"))
        for text in (manifest_en, manifest_ru):
            for needle in (
                "runtime_sha256",
                "license_policy.py",
                "packs/licenses/LICENSE.tmpl",
                "LICENSE",
            ):
                assert needle in text
        assert "renders the root `LICENSE`" in manifest_en
        assert "рендерит корневое управляемое назначение `LICENSE`" in manifest_ru

        for relative in ("reference/manifest.md", "reference/cli.md"):
            en_text = flat(read(EN / relative))
            ru_text = flat(read(RU / relative))
            for needle in (
                "schema_version = 1",
                "schema_version = 2",
                "STALE_BASE",
                "fail-closed",
                "--devbase",
                "dev:check",
                "dev:sync",
                "no-op",
            ):
                assert needle in en_text, f"{needle!r} missing from EN {relative}"
                assert needle in ru_text, f"{needle!r} missing from RU {relative}"
            assert "unknown or unsupported" in en_text.lower()
            assert "неизвестные или неподдерживаемые" in ru_text.lower()
            assert "clean no-op state" in en_text
            assert "чистого no-op состояния" in ru_text
            assert "writes the updated managed files" in en_text
            assert "записывает" in ru_text
            assert "Pinned CI sync" in en_text
            assert "Закреплённый CI sync" in ru_text
            assert "manifest change" in en_text
            assert "изменение манифеста" in ru_text

        for locale in (EN, RU):
            for path in locale.rglob("*.md"):
                if path.name == "baseline.md":
                    continue
                source = read(path)
                text = flat(source)
                assert wrong_usage not in text, f"stale pack CLI usage in {path}"
                for _, example in fenced_blocks(source):
                    assert (
                        re.search(
                            r"(?:license_policy[.]py|dev:check-core-license-policy).*--(?:policy|prepare|format|devbase)\b",
                            example,
                        )
                        is None
                    ), f"retired audit syntax in {path}"
                assert "older/unknown" not in text, f"stale schema wording in {path}"
                assert "более старые/неизвестные" not in text, f"stale schema wording in {path}"

        for locale in (EN, RU):
            readme_text = read(locale / "README.md")
            for needle in (
                "schema_version = 3",
                "base_source",
                "base_fingerprint",
                "base_revision",
            ):
                assert needle in readme_text, f"{needle!r} missing from {locale}/README.md"

        agents = flat(read(AGENTS))
        for needle in (
            "schema_version = 3",
            "base_source",
            'url = "https://github.com/kisev/devbase.git"',
            "base_fingerprint",
            "base_revision",
            "schema_version = 1",
            "schema_version = 2",
            "STALE_BASE",
            "clean no-op",
        ):
            assert needle in agents, f"{needle!r} missing from AGENTS.md"

    def test_base_source_docs_cover_manifest_and_ci_contract(self):
        manifest_en = read(EN / "reference" / "manifest.md")
        manifest_ru = read(RU / "reference" / "manifest.md")
        assert fenced_blocks(manifest_en) == fenced_blocks(manifest_ru), (
            "manifest fenced blocks must match exactly between locales"
        )
        manifest_localized_example = json.loads(
            find_block(manifest_en, "json", "schema_version", "base_source")
        )
        ru_manifest_example = json.loads(
            find_block(manifest_ru, "json", "schema_version", "base_source")
        )
        assert manifest_localized_example == ru_manifest_example
        assert manifest_localized_example["schema_version"] == 3
        assert manifest_localized_example["base_source"] == (
            {
                "url": "https://github.com/kisev/devbase.git",
                "commit": "<full 40-char lowercase commit SHA>",
            }
        )

        common_needles = (
            "base_source",
            "https://github.com/kisev/devbase.git",
            "64-character",
            "schema_version = 3",
            "schema_version = 2",
            "outdated",
            "base_fingerprint",
            "base_revision",
            "fingerprint",
            "closed",
            "moving refs",
            "offline manifest-only check",
            'source = "."',
            "--devbase <checkout>",
            "cache/temp",
            "token",
            "auto-sync",
            "task dev:setup",
            "remote/taskfile.yml",
            ".pre-commit-config.yaml",
            "flatten: true",
            "no local devbase checkout",
            "devbase_taskfile",
            "does not fetch `base_source`",
        )
        pages = (
            "reference/manifest.md",
            "reference/config.md",
            "reference/cli.md",
            "how-to/adopt-components.md",
            "how-to/dogfood-devbase.md",
            "how-to/update-base.md",
            "how-to/manage-drift.md",
            "explanation/architecture.md",
            "explanation/governance.md",
            "tutorials/getting-started.md",
        )
        for relative in pages:
            text = re.sub(r"\s+", " ", read(EN / relative)).lower()
            for needle in common_needles:
                assert needle in text, f"{needle!r} missing from base-source docs page {relative}"

        for relative in (
            "reference/manifest.md",
            "reference/config.md",
            "reference/cli.md",
            "explanation/governance.md",
            "how-to/dogfood-devbase.md",
        ):
            ru_text = read(RU / relative)
            for needle in (
                "base_source",
                "https://github.com/kisev/devbase.git",
                "schema_version = 3",
                "base_fingerprint",
                "base_revision",
            ):
                assert needle in ru_text, (
                    f"{needle!r} missing from Russian base-source page {relative}"
                )

        core_readme = re.sub(r"\s+", " ", read(ROOT / "stacks" / "core" / "README.md"))
        for needle in (
            "schema_version = 3",
            "base_source",
            "https://github.com/kisev/devbase.git",
            "40-character lowercase commit SHA",
            "64-character",
            "moving refs",
            "base_fingerprint",
            "base_revision",
            "outdated",
            "offline manifest-only check",
            'source = "."',
            "cache/temp",
            "--devbase <checkout>",
            "token",
            "auto-sync",
            "task dev:setup",
            "remote/taskfile.yml",
            ".pre-commit-config.yaml",
            "flatten: true",
            "No persistent DevBase checkout is required",
            "does not fetch `base_source`",
        ):
            assert needle in core_readme, f"{needle!r} missing from core profile README"

    def test_local_coverage_guidance_in_both_languages(self, subtests):
        for locale, example in (
            ("en", "pre-push: covered by task full"),
            ("ru", "pre-push: покрыт запуском task full"),
        ):
            with subtests.test(locale=locale):
                reference = ROOT / "docs" / locale / "reference"
                gates = (reference / "gates.md").read_text(encoding="utf-8")
                assert example in gates
                assert "gates.md#" in (reference / "skill.md").read_text(encoding="utf-8")

    def test_baseline_evidence_reflects_foundation_and_optional_packs(self):
        en_baseline = read(EN / "reference" / "baseline.md")
        ru_baseline = read(RU / "reference" / "baseline.md")
        assert fenced_blocks(en_baseline) == fenced_blocks(ru_baseline), (
            "baseline fenced blocks must match exactly between locales"
        )
        assert "[Русский](../../ru/reference/baseline.md)" in en_baseline
        assert "[English](../../en/reference/baseline.md)" in ru_baseline

        common_needles = (
            "2026-12-20",
            "2026-12-21",
            "schema_version = 3",
            "base_source",
            "base_fingerprint",
            "base_revision",
            "c1ff141db0b1b85c344494b6ce10e01e3d6cd85e3c6a3388181d2689e9b3b317",
            "ecceac0021279b402ec5e343b9c926e95d858188f7ec9cdecee38465e1589493",
            "dcd9c14a74c00f28357f4dafe38c3231361b3dddea493554072d12b609522455",
            "stack-expansion",
            "remote-includes",
            "remote/taskfile.yml",
            "remote/lefthook.yml",
            "task dev:setup",
            "DEVBASE_SOURCE",
            "--remote",
            "component-enabled",
            "tests.test_remote_includes",
            "Ran 4 tests in 0.858s",
            "1005 ms",
            "ci-pack",
            "security-pack",
            "bootstrap",
            "docs-site",
            "tauri-rust-gui",
            "devbase-skill",
            "conventional-commits",
            "gates",
            "governance",
            "licenses",
            "planning-rules",
            "profiles",
            "sync",
            "openspec validate --all",
            "Totals: 15 passed, 0 failed (15 items)",
            "openspec/changes/archive/2026-12-21-remote-includes/",
            "openspec/changes/archive/2026-12-20-",
            "multilingual-changelog",
            "CHANGELOG.md",
            "changelog/en.md",
            "changelog/ru.md",
            "changelog/<locale>.md",
            "templates/planning-rules/changelog.md",
            "Keep a Changelog",
            "[Unreleased]",
            "Added",
            "Changed",
            "Fixed",
            "Removed",
            "Security",
            "34 docs",
            "14 planning rules",
            "138",
            "75",
            'profiles = ["core", "ci"]',
            "ci.actionlint",
            "ci.zizmor",
            "ci.github",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
            "dev:check-core-license-policy",
            "dev:check-docs-mdformat",
            "dev:check-python-ty",
            "pre-push",
            "full",
            "fast",
            "mdformat --check --exclude 'skills/**'",
            "Conventional Commits 1.0.0",
            "templates/planning-rules/commits.md",
            "BREAKING CHANGE:",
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
            'uv = "0.14.0"',
            '"pipx:pytest" = "9.2.0"',
            '"npm:typescript" = "7.1.2"',
            '"npm:vitest" = "5.1.2"',
            'cargo-nextest = "0.9.154"',
            'cargo-deny = "0.22.3"',
            'go = "1.27.5"',
            'staticcheck = "2026.2.2"',
            '"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"',
            '"aqua:rhysd/actionlint" = "1.7.12"',
            '"aqua:zizmorcore/zizmor" = "1.33.1"',
            '"npm:@tauri-apps/cli" = "2.13.1"',
            "8.30.1",
            "0.77.0",
            "26.15.1",
            "1.6.4",
            "29/29",
            "110.5 s",
            "mise install --dry-run",
            "mise all tools are installed",
            "Python 3.12.16",
            "v22.24.0",
            "ryl 0.30.1",
            "tombi 1.12.0",
            "mdformat 1.0.0",
            "markdownlint-cli2",
            "ruff 0.17.8",
            "ty 1.5.0",
            "uv 0.14.0",
            "pytest 9.2.0",
            "rustc 1.88.0",
            "cargo-nextest 0.9.154",
            "cargo-deny 0.22.3",
            "1.95.0",
            "0.80.0",
            "Version 7.1.2",
            "vitest/5.1.2",
            "tauri-cli 2.13.1",
            "go1.27.5",
            "staticcheck 2026.2.2",
            "govulncheck@v1.11.0",
            "1.7.12",
            "zizmor 1.33.1",
            "16",
            "13",
            "task dev:sync -- --dry-run",
            "task dev:check",
            "python3 .devbase/devbase.py gates --project .",
            "task dev:check-core-license-policy",
            "lefthook validate",
            "task dev:check-ci-actionlint",
            "task dev:check-ci-zizmor",
            "actionlint -no-color -shellcheck= -pyflakes=",
            "zizmor --offline --format plain --no-progress --color never .github/workflows",
            "ryl check .",
            "ryl format --check .",
            "tombi lint --offline .",
            "tombi format --check --offline .",
            "markdownlint-cli2",
            "mdformat --check --exclude 'skills/**'",
            "ruff check .",
            "ruff format --check .",
            "ty check .",
            "python3 -m unittest discover -s tests -p 'test_*.py' -v",
            "task fast",
            "task pre-push",
            "task full",
            "task dev:measure",
            "`task fast` | 0 |",
            "`task pre-push` | 0 |",
            "`task full` | 0 |",
            "`task dev:measure` | 0 |",
            "`openspec validate --all` | 0 |",
            "`python3 -m unittest discover -s tests -p 'test_*.py' -v` | 0 |",
            "Ran 353 tests in",
            "40 files already formatted",
            "28 files",
            "216 files",
            "All checks passed!",
            "0 issues in 0 files",
            "No findings to report. Good job! (5 ignored, 2 suppressed)",
            "python.uv",
            "python.pytest",
            "typescript.oxlint",
            "typescript.oxfmt",
            "typescript.tsc",
            "typescript.vitest",
            "rust.nextest",
            "rust.deny",
            "go.fmt",
            "go.vet",
            "go.staticcheck",
            "go.govulncheck",
            "tests.test_stack_typescript",
            "NOASSERTION",
            "LGPL",
            "bun.lock",
            "bun.lockb",
            "fail-closed",
            "44 tests in 8.749s",
            "devbase-fast.yml",
            "devbase-docs-site.yml",
            "devbase-setup",
            "ghalint",
            "major.minor.patch",
            "major.minor",
            "No changes",
            "security.secrets",
            "security.vulnerabilities",
            "dev:check-security-secrets",
            "dev:check-security-vulnerabilities",
            "gitleaks dir . --redact --no-banner --exit-code 1",
            "trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .",
            "TRIVY_CACHE_DIR",
            "Ran 9 tests in 3.330s",
            "fake",
            "scripts/bootstrap.py",
            "templates/bootstrap/_common/",
            "tests.test_bootstrap_contract",
            "tests.test_bootstrap_python",
            "tests.test_bootstrap_go",
            "tests.test_bootstrap_rust",
            "tests.test_bootstrap_typescript",
            "tests.test_bootstrap_docs_site",
            "tests.test_bootstrap_tauri",
            "AGENTS.md",
            "unittest",
            "scripts/bootstrap.py render docs-site",
            "npm ci",
            "npm run docs:build",
            "docs/.vitepress/dist/index.html",
            "VITEPRESS_BASE",
            "npm run docs:llms",
            "llms.txt",
            "llms-full.txt",
            "10.9.9",
            "a9d010453664f13505f9105dda2f40815aa2a666a951db0dd1e7ea15a8f766ca",
            "5fe0ae6b5039fc31e5f9a595b1457178cbe5624ba4a13a470da91501d6ac8fa9",
            "scripts/bootstrap.py render tauri-rust-gui",
            "cargo metadata",
            "--no-deps",
            "^2.13.1",
            "^2.8.1",
            "edition `2021`",
            "rust_version",
            "cdylib",
            "rlib",
            "staticlib",
            "core:default",
            "Rune",
            "Electron",
            "cargo build",
            "skills/devbase/SKILL.md",
            "skills/devbase/references/foundation.md",
            "optional-packs.md",
            "npx skills",
            "Ran 12 tests",
            "tests.test_devbase_skill",
            "tests.test_planning_rules",
            "tests.test_pack_license",
            "tests.test_base_source",
            "42 tests in 12.428s",
            "openspec-verify-change",
            "opsx verify",
            "CRITICAL",
        )
        stale_needles = (
            'profiles = ["core"]',
            "Ran 145 tests",
            "Ran 134 tests",
            "Totals: 6 passed, 0 failed (6 items)",
            "Totals: 14 passed, 0 failed (14 items)",
            "No new tool pins were added",
            "Ran 345 tests",
            "Ran 349 tests",
            "long-requirement WARNINGs",
            "Ran 11 tests",
            "37 files already formatted",
            "38 files already formatted",
            "190 files",
            "203 files",
            "33 docs",
            "не добавила новых",
            "schema_version = 2",
            "105 files already formatted",
            "115 files already formatted",
            "0 issues in 91 files",
            "mdformat --check` | 0 |",
            "licenses --devbase",
            'spdx = "MIT"',
            "1ddd0cc3",
            "1e3c85d506f0f19937254deed7b26284257988cc546207989ad980e88124f390",
            "d0b3d552b4c6bdbbaafeb6ee3b5ba51649d1ecf04b9c81aa6a6a514c8613083f",
            "984a94e31c229d4fb2215740bc3d08cd5ac12ba9e86b06ada865dd9152c555fd",
            "Bun is supported",
            "bun.lock is supported",
            "FAILED (failures=",
        )
        for path, text in (
            (EN / "reference" / "baseline.md", en_baseline),
            (RU / "reference" / "baseline.md", ru_baseline),
        ):
            flat_text = flat(text)
            for needle in common_needles:
                assert needle in flat_text, f"{needle!r} missing from {path.relative_to(ROOT)}"
            for stale in stale_needles:
                assert stale not in text, (
                    f"stale baseline claim {stale!r} in {path.relative_to(ROOT)}"
                )
            for name, pattern in SECRET_PATTERNS:
                assert pattern.search(text) is None, f"possible secret material ({name}) in {path}"

        assert "0 warnings" in flat(en_baseline)
        assert "0 предупреждений" in flat(ru_baseline)
        assert "manual release checklist" in flat(en_baseline)
        assert "ручной чек-лист" in flat(ru_baseline)
        assert "no overwrite without explicit `--force`" in flat(en_baseline)
        assert "отсутствием перезаписи без явного `--force`" in flat(ru_baseline)
        assert "Archiving was performed by explicit operator command" in flat(en_baseline)
        assert "Архивация выполнена" in flat(ru_baseline)
        for baseline in (en_baseline, ru_baseline):
            assert "openspec/changes/archive/2026-12-21-native-ci-reuse/" in baseline
            assert "360" in baseline
        assert "fourteen specs" in flat(en_baseline)
        assert "четырнадцати спек" in flat(ru_baseline)
        assert "not a new required gate, hook, tool" in flat(en_baseline)
        assert "не новый обязательный гейт, хук, инструмент" in flat(ru_baseline)
        assert "No real Trivy vulnerability DB scan is claimed" in flat(en_baseline)
        assert "реальный скан уязвимостей Trivy с БД не заявляется" in flat(ru_baseline)  # noqa: RUF001
        assert "### Multilingual changelog" in en_baseline
        assert "### Мультиязычный журнал изменений" in ru_baseline
        assert "entries are never" in flat(en_baseline)
        assert "auto-generated" in flat(en_baseline)
        assert "никогда не генерируются автоматически" in flat(ru_baseline)
        assert "no generator" in flat(en_baseline)
        assert "генератор" in flat(ru_baseline)

    def test_agents_contains_workspace_and_documentation_rules(self):
        agents = read(AGENTS)
        for needle in (
            "English",
            "Russian",
            "No secrets",
            "OpenSpec",
            "operator command",
            "owned paths",
            "vibe",
            "gitlaw",
            "skills",
            "full",
            "base_fingerprint",
            "profile_checks",
            "components",
            "exclude_components",
            "dogfoods",
            "baseline",
            "docs/en/",
            "docs/ru/",
            "Diátaxis",
            "language-switch",
            "docs/<locale>/",
            "skills/devbase/SKILL.md",
            "skills/devbase/references/foundation.md",
            "skills/devbase/references/optional-packs.md",
            "npx skills",
            "explicit operator action",
            "unresolved placeholders",
            "--exclude 'skills/**'",
            "mdformat 1.0.0",
            "core.license",
            "core.license-policy",
            "packs/licenses/",
            "license_policy.py",
            PACK_COMMAND,
            "pre-push",
            "fast",
            "Conventional Commits 1.0.0",
            "commits.md",
            "BREAKING CHANGE:",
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
            'uv = "0.14.0"',
            '"pipx:pytest" = "9.2.0"',
            '"npm:typescript" = "7.1.2"',
            '"npm:vitest" = "5.1.2"',
            'cargo-nextest = "0.9.154"',
            'cargo-deny = "0.22.3"',
            'go = "1.27.5"',
            'staticcheck = "2026.2.2"',
            '"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"',
            "no `bun` pin",
            "Node LTS",
            "package-lock.json",
            "bun.lock",
            "incomplete coverage",
            "permissive",
            "collision",
            "core.license-policy",
            "govulncheck",
            "-db",
            "mirror",
            "docs/en/reference/stacks.md",
            "docs/ru/reference/stacks.md",
            'profiles = ["core", "ci"]',
            "ci.actionlint",
            "ci.zizmor",
            "ci.github",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
            "ghalint",
            '"aqua:rhysd/actionlint" = "1.7.12"',
            '"aqua:zizmorcore/zizmor" = "1.33.1"',
            "devbase-setup",
            ".github/workflows/ci.yml",
            "major.minor.patch",
            "major.minor",
            "No changes",
            "docs/en/reference/ci.md",
            "docs/ru/reference/ci.md",
            "docs/en/how-to/configure-ci.md",
            "docs/ru/how-to/configure-ci.md",
        ):
            assert needle.lower() in agents.lower(), f"{needle!r} missing from AGENTS.md"
        assert 'ty = "1.5.0"' in agents
        assert "mypy" not in agents.lower()
        assert 'bun = "' not in agents
        for removed in (
            "core.secrets",
            "core.vulnerabilities",
            "tauri",
            "scripts/bootstrap.py",
        ):
            assert removed not in agents.lower(), f"removed expansion needle {removed} in AGENTS"
        assert "OSADL" in agents
        assert "jq" in agents
        assert "required_locks" in agents
        assert "docs/adoption.md" not in agents
        assert "docs/baseline.md" not in agents
        assert "docs/governance.md" not in agents
        assert "docs/en/explanation/governance.md" in agents
        assert "docs/ru/explanation/governance.md" in agents
        self._assert_local_links_resolve(AGENTS)

    def test_skill_docs_cover_package_boundaries_and_conventional_commits(self, subtests):
        en_text = read(EN / "reference" / "skill.md")
        ru_text = read(RU / "reference" / "skill.md")
        assert fenced_blocks(en_text) == fenced_blocks(ru_text), (
            "skill reference fenced blocks must match exactly between locales"
        )
        en_flat = flat(en_text)
        ru_flat = flat(ru_text)
        en_lower = en_flat.lower()
        ru_lower = ru_flat.lower()
        for needle in (
            "skills/devbase/skill.md",
            "skills/devbase/references/foundation.md",
            "skills/devbase/references/optional-packs.md",
            "npx skills",
            "task dev:sync",
            "--resolve overwrite",
            "scripts/bootstrap.py",
            "--force",
            "vibe",
            "gitlaw",
            "schema_version = 3",
            "base_source",
            "base_fingerprint",
            "base_revision",
            "remote/taskfile.yml",
            ".pre-commit-config.yaml",
            "task dev:setup",
            "flatten: true",
            "core.sync",
            "core.taskfile",
            "exclude_components",
            "packs/licenses/",
            "license_policy.py",
            "core.license",
            "core.license-policy",
            "pre-push",
            "trivy",
            "0.77.0",
            "osadl",
            "jq",
            "dev:check-core-license-policy",
            "permissive",
            "[profile_checks]",
            "full",
            "fast",
            "llm/ocr",
            "openspec-verify-change",
            "opsx verify",
            "critical",
            "task full",
            "openspec validate --all",
            "conventional commits 1.0.0",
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
            "optional scope",
            "<type>[optional scope]: <description>",
            "!",
            "breaking change:",
            "amend",
            "rebase",
            "force-push",
            "python.uv",
            "python.pytest",
            "typescript",
            "node lts `26.15.1`",
            "npm",
            "package-lock.json",
            "rust.nextest",
            "rust.deny",
            "go.fmt",
            "go.vet",
            "go.staticcheck",
            "go.govulncheck",
            "noassertion",
            "lgpl",
            "ci.actionlint",
            "ci.zizmor",
            "ghalint",
            "gitleaks",
            "vitepress `1.6.4`",
            "docs/en/",
            "docs/ru/",
            "diátaxis",
            "github pages",
            "llms.txt",
            "tauri 2",
            "tauri-rust-gui",
            "rune",
            "skills/**",
            "mdformat 1.0.0",
            "markdownlint",
            "tests/test_devbase_skill.py",
            "tests/test_docs_examples.py",
        ):
            with subtests.test(locale="en", needle=needle):
                assert needle in en_lower, f"{needle!r} missing from EN skill reference"
            with subtests.test(locale="ru", needle=needle):
                assert needle in ru_lower, f"{needle!r} missing from RU skill reference"
        for needle in (
            "immutable full `major.minor.patch` tags only after a green `full` gate",
            "moving `major.minor` on each patch release",
            "`main` as latest",
            "no `v` prefix",
            "manual checklist with no automatic tag, release or publishing workflow",
            "the `_common` skeleton selects `core` and `ci`",
            "each overlay adds its selected stack profile",
            "node lts `26.15.1` with npm is the pinned default only for node-based templates "
            "(`typescript`, `docs-site`, `tauri-rust-gui`), not for `python`, `rust` or `go`",
            "final tauri template selects `core`, `ci`, `rust` and `typescript`",
            "no local devbase checkout",
            "default ref is `main`",
            "release tags",
            "full commit sha",
            "without fetching `base_source`",
        ):
            with subtests.test(locale="en", needle=needle):
                assert needle in en_lower, f"{needle!r} missing from EN skill reference"
        for needle in (
            "неизменяемые полные теги `major.minor.patch` только после зелёного гейта `full`",
            "перемещаемый `major.minor` при каждом патч-релизе",
            "`main` как последний",
            "без префикса `v`",
            "ручной чек-лист без автоматического создания тега, релиза или публикации",
            "скелет `_common` выбирает `core` и `ci`",
            "каждый оверлей добавляет выбранный профиль стека",
            "node lts `26.15.1` с npm закреплён по умолчанию только для шаблонов на node "  # noqa: RUF001
            "(`typescript`, `docs-site`, `tauri-rust-gui`), а не для `python`, `rust` или `go`",  # noqa: RUF001
            "итоговый шаблон tauri выбирает `core`, `ci`, `rust` и `typescript`",
            "локальная копия devbase",
            "ref по умолчанию",
            "теги релиза",
            "полный commit sha",
            "не загружает `base_source`",
        ):
            with subtests.test(locale="ru", needle=needle):
                assert needle in ru_lower, f"{needle!r} missing from RU skill reference"
        for needle in (
            "explicit operator permission",
            "explicit operator action",
            "no commit hook",
            "english imperative",
            "no secrets",
            "history rewrite",
            "no electron",
            "security",
            "bootstrap",
            "language-switch",
            "not a required gate",
        ):
            assert needle in en_flat.lower(), f"{needle!r} missing from EN skill reference"
        for needle in (
            "явное действие оператора",
            "разрешения оператора",
            "без commit-хука",
            "на английском",
            "без секретов",
            "переписывание истории",
            "electron",
            "безопасност",
            "bootstrap",
            "переключения языка",
            "не является обязательным гейтом",
        ):
            assert needle in ru_flat.lower(), f"{needle!r} missing from RU skill reference"

        governance_en = read(GOVERNANCE)
        governance_ru = read(RU / "explanation" / "governance.md")
        assert "--exclude 'skills/**'" in governance_en
        assert "--exclude 'skills/**'" in governance_ru
        assert "skills/devbase/SKILL.md" in governance_en
        assert "skills/devbase/SKILL.md" in governance_ru
        assert "mdformat 1.0.0 on Python 3.12" in governance_en
        assert "mdformat 1.0.0 на Python 3.12" in governance_ru

        readme = read(README)
        assert "skills/devbase/SKILL.md" in readme
        assert "npx skills" in readme
        assert "docs/en/reference/skill.md" in readme
        chooser = read(DOCS_INDEX)
        assert "skills/devbase/SKILL.md" in chooser
        assert "npx skills" in chooser
        for index_path in (EN_INDEX, RU_INDEX):
            index = read(index_path)
            assert "reference/skill.md" in index

        for text in (en_text, ru_text):
            assert re.search(r"@@[^@\n]*@@", text) is None, "unresolved placeholder token"
            for stale in (
                "profile.toml",
                "core.secrets",
                "core.vulnerabilities",
                "bun is the default",
                "bun is pinned",
                "bun install",
                "[license] spdx",
            ):
                assert stale not in text.lower(), f"stale skill-doc claim {stale!r}"
            assert re.search(r"(?i)\bspdx\s*=", text) is None
            for name, pattern in SECRET_PATTERNS:
                assert pattern.search(text) is None, f"possible secret material ({name})"

    def test_ci_docs_cover_profile_workflows_setup_boundaries_and_release_policy(self):
        reference_en = read(EN / "reference" / "ci.md")
        reference_ru = read(RU / "reference" / "ci.md")
        how_to_en = read(EN / "how-to" / "configure-ci.md")
        how_to_ru = read(RU / "how-to" / "configure-ci.md")
        for en_text, ru_text, relative in (
            (reference_en, reference_ru, "reference/ci.md"),
            (how_to_en, how_to_ru, "how-to/configure-ci.md"),
        ):
            assert fenced_blocks(en_text) == fenced_blocks(ru_text), (
                f"CI docs fenced blocks differ for {relative}"
            )
        assert "**Language:** English | [Русский](../../ru/reference/ci.md)" in reference_en
        assert "**Language:** English | [Русский](../../ru/how-to/configure-ci.md)" in how_to_en
        assert "**Язык:** [English](../../en/reference/ci.md) | Русский" in reference_ru
        assert "**Язык:** [English](../../en/how-to/configure-ci.md) | Русский" in how_to_ru

        reference_code_needles = (
            "ci.actionlint",
            "ci.zizmor",
            "ci.github",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
            "actionlint -no-color -shellcheck= -pyflakes=",
            "zizmor --offline --format plain --no-progress --color never .github/workflows",
            "[profile_checks]",
            "ghalint",
            '"aqua:rhysd/actionlint"',
            '"aqua:zizmorcore/zizmor"',
            "1.7.12",
            "1.33.1",
            "aqua",
            "MIT",
            "devbase-fast.yml",
            "devbase-pre-push.yml",
            "devbase-full.yml",
            "devbase-security.yml",
            "devbase-docs-site.yml",
            ".github/actions/devbase-setup/action.yml",
            ".github/workflows/ci.yml",
            "workflow_call",
            "dev:check",
            "devbase-measure",
            "page_url",
            "persist-credentials: false",
            "zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support",
            "schema_version = 3",
            "https://github.com/kisev/devbase.git",
            "cache/temp",
            "--devbase <checkout>",
            "GIT_TERMINAL_PROMPT=0",
            "No changes",
            "STALE_BASE",
            "git rev-parse HEAD",
            "dev:sync",
            "auto-sync",
            "dev:check-security-secrets",
            "dev:check-security-vulnerabilities",
            "gitleaks",
            "8.30.1",
            "0.77.0",
            ".cache/trivy",
            "TRIVY_CACHE_DIR",
            "trivy fs --download-db-only --cache-dir",
            "core.license-policy",
            "dev:check-core-license-policy",
            "packs/licenses/",
            "26.15.1",
            "Node LTS",
            "npm ci --no-audit --no-fund",
            "npm run docs:build",
            "VITEPRESS_BASE",
            "docs/.vitepress/dist",
            "pages: read",
            "pages: write",
            "id-token: write",
            "github-pages",
            "Bun",
            "VitePress",
            "major.minor.patch",
            "major.minor",
            "main",
            "SHA",
            "fast",
            "full",
        )
        for text in (reference_en, reference_ru):
            flat_text = flat(text)
            for needle in reference_code_needles:
                assert needle in flat_text, f"{needle!r} missing from CI reference"
        for needle in (
            "public HTTPS",
            "no token",
            "keyed by URL and commit",
            "40- or 64-character",
            "fails closed",
            "security profile",
            "offline",
            "no server runtime",
            "manual checklist",
            "no `v` prefix",
            "immutable full `major.minor.patch`",
            "consumer SHA pinning",
            "optional guidance only",
        ):
            assert needle in flat(reference_en), f"{needle!r} missing from EN CI reference"
        for needle in (
            "публичному HTTPS",
            "без токена",
            "ключом из URL и",
            "40- или 64-символьный",
            "fail-closed",
            "профиля security",
            "офлайн",
            "серверного runtime",
            "ручному чек-листу",
            "без префикса `v`",
            "неизменяемые полные теги `major.minor.patch`",
            "SHA-пиннинг",
            "необязательная рекомендация",
        ):
            assert needle in flat(reference_ru), f"{needle!r} missing from RU CI reference"

        how_to_needles = (
            "ci.actionlint",
            "ci.zizmor",
            "ci.github",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
            "[profile_checks]",
            "ghalint",
            '"aqua:rhysd/actionlint" = "1.7.12"',
            '"aqua:zizmorcore/zizmor" = "1.33.1"',
            "devbase-fast.yml",
            "devbase-pre-push.yml",
            "devbase-full.yml",
            "devbase-security.yml",
            "devbase-docs-site.yml",
            ".github/actions/devbase-setup/action.yml",
            ".github/workflows/ci.yml",
            "task dev:sync -- --dry-run",
            "task dev:sync",
            "task dev:check",
            "task fast",
            "devbase-setup",
            "schema_version = 3",
            "cache/temp",
            "--devbase <checkout>",
            "No changes",
            "dev:check-security-secrets",
            "dev:check-security-vulnerabilities",
            ".cache/trivy",
            "TRIVY_CACHE_DIR",
            "core.license-policy",
            "26.15.1",
            "npm",
            "npm ci --no-audit --no-fund",
            "npm run docs:build",
            "VITEPRESS_BASE",
            "docs/.vitepress/dist",
            "page_url",
            "major.minor.patch",
            "major.minor",
            "SHA",
            "full",
        )
        for text in (how_to_en, how_to_ru):
            flat_text = flat(text)
            for needle in how_to_needles:
                assert needle in flat_text, f"{needle!r} missing from configure-ci"
        assert "no `spdx` field is required" in flat(how_to_en)
        assert "поле `spdx` не требуется" in flat(how_to_ru)

        parsed = {}
        for locale, text in (("en", how_to_en), ("ru", how_to_ru)):
            config = tomllib.loads(
                find_block(
                    text,
                    "toml",
                    "[devbase]",
                    'profiles = ["core", "ci"]',
                    "[license]",
                )
            )
            assert config["devbase"]["profiles"] == ["core", "ci"]
            assert config["devbase"]["components"] == []
            assert config["devbase"]["exclude_components"] == []
            assert "spdx" not in config["license"]
            gates = tomllib.loads(
                find_block(
                    text,
                    "toml",
                    "required =",
                    "fast =",
                    "pre-push =",
                    "full =",
                    "[profile_checks]",
                )
            )
            assert gates["profile_checks"]["ci.actionlint"] == "dev:check-ci-actionlint"
            assert gates["profile_checks"]["ci.zizmor"] == "dev:check-ci-zizmor"
            for tier in ("required", "fast", "pre-push", "full"):
                assert "dev:check-ci-actionlint" in gates[tier]
                assert "dev:check-ci-zizmor" in gates[tier]
            mise = tomllib.loads(
                find_block(
                    text,
                    "toml",
                    '"aqua:rhysd/actionlint" = "1.7.12"',
                    '"aqua:zizmorcore/zizmor" = "1.33.1"',
                )
            )
            assert mise["tools"]["aqua:rhysd/actionlint"] == "1.7.12"
            assert mise["tools"]["aqua:zizmorcore/zizmor"] == "1.33.1"
            assert "bun" not in mise["tools"]
            caller = find_block(
                text,
                "yaml",
                "uses: ./.github/workflows/devbase-fast.yml",
                "uses: ./.github/workflows/devbase-pre-push.yml",
                "uses: ./.github/workflows/devbase-full.yml",
            )
            assert "pull_request" in caller
            assert "workflow_dispatch" in caller
            assert "write-all" not in caller
            find_block(
                text,
                "bash",
                "task dev:sync -- --dry-run",
                "task dev:sync",
                "task dev:check",
                "task fast",
            )
            find_block(
                text,
                "bash",
                "mise exec -- actionlint --version",
                "mise exec -- zizmor --version",
            )
            parsed[locale] = (config, gates, mise)
        assert parsed["en"] == parsed["ru"]

        stack_readme = flat(read(ROOT / "stacks" / "ci" / "README.md"))
        for needle in (
            "ci.actionlint",
            "ci.zizmor",
            "ci.github",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
            "actionlint -no-color -shellcheck= -pyflakes=",
            "zizmor --offline --format plain --no-progress --color never .github/workflows",
            "ghalint",
            '"aqua:rhysd/actionlint" = "1.7.12"',
            '"aqua:zizmorcore/zizmor" = "1.33.1"',
            "devbase-fast.yml",
            "devbase-docs-site.yml",
            ".github/actions/devbase-setup/action.yml",
            ".github/workflows/ci.yml",
            "workflow_call",
            "schema_version = 3",
            "https://github.com/kisev/devbase.git",
            "cache/temp",
            "--devbase <checkout>",
            "No changes",
            "auto-sync",
            "dev:check-security-secrets",
            "dev:check-security-vulnerabilities",
            "core.license-policy",
            "26.15.1",
            "Bun",
            "VitePress",
            "server runtime",
            "major.minor.patch",
            "major.minor",
            "no `v` prefix",
            "manual",
        ):
            assert needle in stack_readme, f"{needle!r} missing from stacks/ci/README.md"

        for path in self._all_docs():
            lowered = flat(read(path)).lower()
            for stale in (
                "future optional ci pack",
                "not shipped by core in this change",
                "будущий необязательный ci pack",
                "будущим необязательным ci pack",
                "core.security",
                "local-only setup",
                "setup does not fetch",
                "no remote base source is fetched",
                "ghalint is required",
                "ghalint is pinned",
                "ghalint replaces actionlint",
                "spdx is required",
                "требуется поле `spdx`",
                "обязательное поле `spdx`",
            ):
                assert stale not in lowered, f"stale CI claim {stale!r} in {path.relative_to(ROOT)}"

    def test_security_docs_cover_profile_commands_tiers_and_boundaries(self):
        en_security = read(EN / "reference" / "security.md")
        ru_security = read(RU / "reference" / "security.md")
        assert fenced_blocks(en_security) == fenced_blocks(ru_security), (
            "security reference fenced blocks must match exactly between locales"
        )
        assert "**Language:** English | [Русский](../../ru/reference/security.md)" in en_security
        assert "**Язык:** [English](../../en/reference/security.md) | Русский" in ru_security

        checks = tomllib.loads(read(ROOT / "stacks" / "security" / "checks.toml"))["checks"]
        commands = {check["id"]: check["command"] for check in checks}
        assert commands == (
            {
                "secrets": "gitleaks dir . --redact --no-banner --exit-code 1",
                "vulnerabilities": (
                    "trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update "
                    "--skip-version-check --exit-code 1 ."
                ),
            }
        )
        common_needles = (
            "security.secrets",
            "security.vulnerabilities",
            'profiles = ["core", "security"]',
            'components = ["security.secrets"]',
            "dev:check-security-secrets",
            "dev:check-security-vulnerabilities",
            "[profile_checks]",
            "full",
            "fast",
            "pre-push",
            "exclude_components",
            'gitleaks = "8.30.1"',
            'trivy = "0.77.0"',
            'profile_tools.security = ["gitleaks", "trivy"]',
            "--redact",
            "--no-banner",
            "--exit-code 1",
            "TRIVY_CACHE_DIR",
            'trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .',
            "--offline-scan",
            "--skip-db-update",
            "--skip-check-update",
            "--skip-version-check",
            "--scanners vuln",
            "core.license-policy",
            "packs/licenses/",
            "--scanners license",
            "ci-pack",
            "stack-expansion",
            "secret-scan",
            "gitleaks protect --staged --redact --no-banner",
            "core.prek",
            "security.md",
        )
        for text in (en_security, ru_security):
            flat_text = flat(text)
            for command in commands.values():
                assert command in flat_text
            for needle in common_needles:
                assert needle in flat_text, (
                    f"{needle!r} missing from security reference {text[:40]!r}"
                )
            for stale in (
                "core.secrets",
                "core.vulnerabilities",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
                "future optional ci pack",
                "local-only setup",
            ):
                assert stale not in text.lower(), f"stale security claim {stale!r}"
            for name, pattern in SECRET_PATTERNS:
                assert pattern.search(text) is None, f"possible secret material ({name})"

        en_flat = flat(en_security)
        ru_flat = flat(ru_security)
        for needle in (
            "opt-in",
            "not part of `core`",
            "`full` only",
            "have no `pre-commit` hook",
            "fails closed",
            "separate online/setup step",
            "missing database is never a pass",
            "materializes no CI workflow",
            "integration boundary",
            "advisory",
            "single scanner pin",
            "do not run license scans",
            "removes only that component's runtime task",
            "no pin is added or changed",
        ):
            assert needle in en_flat, f"{needle!r} missing from EN security reference"
        for needle in (
            "явным подключением",
            "не входит в `core`",
            "только `full`",
            "не имеют хука `pre-commit`",
            "падает fail-closed",
            "отдельном онлайн-шаге",
            "никогда не является успехом",
            "не материализует CI workflow",
            "граница интеграции",
            "без блокировок",
            "единственный пин сканера",
            "не сканируют лицензии",
            "задачу проверки",
            "новые пины не добавляются и не меняются",
        ):
            assert needle in ru_flat, f"{needle!r} missing from RU security reference"

        page_needles = {
            "reference/components.md": (
                "security.secrets",
                "security.vulnerabilities",
                "dev:check-security-secrets",
                "dev:check-security-vulnerabilities",
                "exclude_components",
                "security.md",
                "full",
            ),
            "reference/config.md": (
                'profiles = ["core", "security"]',
                "security.secrets",
                "security.vulnerabilities",
                "dev:check-security-secrets",
                "dev:check-security-vulnerabilities",
                "exclude_components",
                "TRIVY_CACHE_DIR",
                "core.license-policy",
                "packs/licenses/",
                "security.md",
            ),
            "reference/gates.md": (
                "security.secrets",
                "security.vulnerabilities",
                "dev:check-security-secrets",
                "dev:check-security-vulnerabilities",
                "exclude_components",
                "core.license-policy",
                "--scanners license",
                "security.md",
                "full",
            ),
            "reference/toolchain.md": (
                'gitleaks = "8.30.1"',
                'trivy = "0.77.0"',
                "profile_tools.security",
                "TRIVY_CACHE_DIR",
                'trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .',
                "core.license-policy",
                "--scanners license",
                "ci-pack",
                "security.md",
            ),
            "how-to/adopt-components.md": (
                "security.secrets",
                "security.vulnerabilities",
                'profiles = ["core", "security"]',
                "dev:check-security-secrets",
                "dev:check-security-vulnerabilities",
                "exclude_components",
                "TRIVY_CACHE_DIR",
                'trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .',
                "core.license-policy",
                "packs/licenses/",
                "--scanners license",
                "../reference/security.md",
            ),
            "tutorials/getting-started.md": (
                "security.secrets",
                "security.vulnerabilities",
                "dev:check-security-secrets",
                "dev:check-security-vulnerabilities",
                "TRIVY_CACHE_DIR",
                'trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .',
                "core.license-policy",
                "packs/licenses/",
                "ci-pack",
                "../reference/security.md",
                "full",
            ),
            "explanation/architecture.md": (
                "security.secrets",
                "security.vulnerabilities",
                "dev:check-security-secrets",
                "dev:check-security-vulnerabilities",
                "TRIVY_CACHE_DIR",
                'trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .',
                "core.license-policy",
                "packs/licenses/",
                "ci-pack",
                "stack-expansion",
                "security.md",
            ),
        }
        for relative, needles in page_needles.items():
            for locale in (EN, RU):
                flat_text = flat(read(locale / relative))
                for needle in needles:
                    assert needle in flat_text, (
                        f"{needle!r} missing from {locale.relative_to(ROOT)}/{relative}"
                    )

        for locale in (EN, RU):
            index = flat(read(locale / "README.md"))
            for needle in (
                "reference/security.md",
                "security.secrets",
                "security.vulnerabilities",
                "full",
                "core.license-policy",
                "packs/licenses/",
                "ci-pack",
            ):
                assert needle in index, (
                    f"{needle!r} missing from {locale.relative_to(ROOT)}/README.md"
                )
        readme = flat(read(README)).lower()
        for needle in (
            "security.secrets",
            "security.vulnerabilities",
            "docs/en/reference/security.md",
            "trivy_cache_dir",
            "core.license-policy",
            "packs/licenses/",
            "ci-pack",
        ):
            assert needle in readme, f"{needle!r} missing from README.md"
        agents = flat(read(AGENTS)).lower()
        for needle in (
            "optional `security` profile",
            "security.secrets",
            "security.vulnerabilities",
            "dev:check-security-secrets",
            "dev:check-security-vulnerabilities",
            'gitleaks = "8.30.1"',
            'trivy = "0.77.0"',
            "profile_tools.security",
            "trivy_cache_dir",
            'trivy fs --download-db-only --cache-dir "$trivy_cache_dir" .',
            "core.license-policy",
            "packs/licenses/",
            "--scanners license",
            "ci-pack",
            "stack-expansion",
            "docs/en/reference/security.md",
            "docs/ru/reference/security.md",
        ):
            assert needle in agents, f"{needle!r} missing from AGENTS.md"

        updated_pages = (
            [EN / relative for relative in page_needles]
            + [RU / relative for relative in page_needles]
            + [README, AGENTS]
        )
        for path in updated_pages:
            lowered = flat(read(path)).lower()
            for stale in (
                "core.secrets",
                "core.vulnerabilities",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
                "security profile is core",
                "security workflow belongs to core",
                "security workflow is in core",
                "core security workflow",
            ):
                assert stale not in lowered, (
                    f"stale security claim {stale!r} in {path.relative_to(ROOT)}"
                )

    def test_created_docs_and_tests_contain_no_secret_material(self):
        candidates = [
            README,
            AGENTS,
            Path(__file__),
            ROOT / "tests" / "test_planning_rules.py",
        ]
        candidates.extend(sorted((ROOT / "docs").glob("**/*")))
        candidates.extend(sorted((ROOT / "templates").glob("**/*")))
        for path in candidates:
            if not path.is_file():
                continue
            text = read(path)
            for name, pattern in SECRET_PATTERNS:
                match = pattern.search(text)
                assert match is None, (
                    f"possible secret material ({name}) found in {path.relative_to(ROOT)}"
                )


class TestDocumentedExample:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path):
        assert SCRIPT.is_file(), f"missing DevBase script: {SCRIPT.relative_to(ROOT)}"
        base = tmp_path
        self.base = base
        self.project = base / "project"
        self.project.mkdir()
        self.devbases = ROOT

        # Build the fixture from the runnable blocks in the localized getting-started tutorial.
        tutorial = read(GETTING_STARTED)
        self.config_toml = find_block(
            tutorial, "toml", "[devbase]", "profiles =", "extensions =", "overrides"
        )
        self.gates_toml = find_block(
            tutorial, "toml", "required =", "fast =", "pre-push =", "full =", "profile_checks"
        )
        self.taskfile_doc_yml = find_block(
            tutorial,
            "yaml",
            "includes:",
            "flatten: true",
            "https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main",
        )
        assert "task dev:setup" in tutorial
        assert 'source = "../devbase"' not in self.config_toml
        # Exercise the documented CI override without rewriting the native include.
        digest = hashlib.sha256((ROOT / "remote/taskfile.yml").read_bytes()).hexdigest()
        self.taskfile_yml = self.taskfile_doc_yml.replace(
            "<sha256-of-reviewed-remote-taskfile>", digest
        )

        (self.project / ".devbase").mkdir()
        (self.project / "src").mkdir()
        (self.project / ".devbase" / "config.toml").write_text(self.config_toml, encoding="utf-8")
        (self.project / ".devbase" / "gates.toml").write_text(self.gates_toml, encoding="utf-8")
        (self.project / "taskfile.yml").write_text(self.taskfile_yml, encoding="utf-8")
        for relative, content in PROJECT_OWNED_FILES.items():
            path = self.project / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

        self.guard_dir = base / "guard"
        self.guard_dir.mkdir()
        self.network_marker = base / "network.attempts"
        (self.guard_dir / "sitecustomize.py").write_text(
            textwrap.dedent(
                """
                import os
                import socket

                marker = os.environ.get("DEVBASE_NETWORK_MARKER")

                def _block(what):
                    if marker:
                        with open(marker, "a", encoding="utf-8") as handle:
                            handle.write(what + "\\n")
                    raise RuntimeError("network access is forbidden in this fixture: " + what)

                _real_socket = socket.socket

                class _GuardedSocket(_real_socket):
                    def connect(self, address):
                        _block("connect:" + repr(address))

                    def connect_ex(self, address):
                        _block("connect_ex:" + repr(address))

                socket.socket = _GuardedSocket

                def _guarded_create_connection(address, *args, **kwargs):
                    _block("create_connection:" + repr(address))

                socket.create_connection = _guarded_create_connection

                def _guarded_getaddrinfo(host, *args, **kwargs):
                    _block("getaddrinfo:" + repr(host))

                socket.getaddrinfo = _guarded_getaddrinfo
                """
            ).lstrip(),
            encoding="utf-8",
        )
        existing_pythonpath = os.environ.get("PYTHONPATH", "")
        self.env = dict(os.environ)
        self.env["PYTHONPATH"] = str(self.guard_dir) + (
            os.pathsep + existing_pythonpath if existing_pythonpath else ""
        )
        self.env["DEVBASE_NETWORK_MARKER"] = str(self.network_marker)
        # Simulate the documented temporary base acquisition with a supplied local checkout; no network.
        self.env.pop("CI", None)
        self.env["DEVBASE_HOME"] = str(self.devbases)
        self.env["DEVBASE_SOURCE"] = str(self.devbases)
        self.env["DEVBASE_TASKFILE"] = str(self.devbases / "remote/taskfile.yml")
        self.env["XDG_CACHE_HOME"] = str(base / "cache")
        self.env["GIT_ALLOW_PROTOCOL"] = "file"
        # Keep tool caches outside the fixture tree so measure/check snapshots observe only project files.
        self.env["TY_CACHE_DIR"] = str(base / "ty-cache")
        self.env["RUFF_CACHE_DIR"] = str(base / "ruff-cache")
        self.env["RYL_NO_CACHE"] = "1"
        for proxy in (
            "http_proxy",
            "https_proxy",
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "all_proxy",
            "ALL_PROXY",
        ):
            self.env[proxy] = "http://127.0.0.1:9"
        self.env["NO_PROXY"] = ""

    def run_command(self, command, expect=0, cwd=None, env=None):
        result = subprocess.run(
            command,
            cwd=self.project if cwd is None else cwd,
            env=self.env if env is None else env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        combined = f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        if expect == 0:
            assert result.returncode == 0, f"command failed: {' '.join(command)}\n{combined}"
        else:
            assert result.returncode != 0, (
                f"command unexpectedly succeeded: {' '.join(command)}\n{combined}"
            )
        assert not self.network_marker.exists(), (
            f"network access attempted during {' '.join(command)}: "
            + (
                self.network_marker.read_text(encoding="utf-8")
                if self.network_marker.exists()
                else ""
            )
        )
        return result

    def run_source_cli(self, *args, expect=0):
        # Simulate the documented remote setup flow with a supplied local checkout and no network.
        command = [
            sys.executable,
            str(SCRIPT),
            *args,
            "--project",
            ".",
            "--devbase",
            str(self.devbases),
            "--remote",
        ]
        if args and args[0] in ("setup", "sync") and "--expected-commit" not in args:
            command.extend(target_args(self.devbases))
        return self.run_command(command, expect=expect)

    def run_project_cli(self, *args, expect=0):
        command = [sys.executable, "-I", "-B", str(SCRIPT), *args, "--project", "."]
        return self.run_command(command, expect=expect)

    def run_pack_cli(self, *args, expect=0, env=None):
        pack = self.runtime(self.project) / "packs/licenses/license_policy.py"
        assert pack.is_file(), "verified license pack CLI is missing"
        command = [sys.executable, "-I", "-B", str(pack), *args, "--project", "."]
        return self.run_command(command, expect=expect, env=env)

    def runtime(self, project):
        state = project / ".devbase"
        assert {path.name for path in state.iterdir()} == {
            "config.toml",
            "gates.toml",
            "manifest.json",
        }
        manifest = json.loads(read(state / "manifest.json"))
        assert re.search(r"^[0-9a-f]{64}$", manifest["runtime_sha256"]) is not None
        runtime = (
            Path(self.env["XDG_CACHE_HOME"])
            / "devbase"
            / manifest["base_source"]["commit"]
            / manifest["runtime_sha256"]
        )
        pack = runtime / "packs/licenses"
        assert (pack / "license_policy.py").read_bytes() == (
            ROOT / "packs/licenses/license_policy.py"
        ).read_bytes()
        assert (pack / "matrixseqexpl.json.gz").read_bytes() == (
            ROOT / "packs/licenses/matrixseqexpl.json.gz"
        ).read_bytes()
        assert not (pack / "license-policy.toml").exists()
        return runtime

    def selected_checks(self, project, manifest):
        config = tomllib.loads(read(project / ".devbase/config.toml"))
        checks = devbase.load_profile_checks(self.runtime(project), None, config)
        assert [check.key for check in checks] == manifest["check_keys"]
        commands = {check.task_name: check.command for check in checks}
        assert commands["dev:check-core-license-policy"] == PACK_COMMAND
        return commands

    def run_task(self, *args, expect=0):
        return self.run_command(["task", "--offline", *args], expect=expect)

    def assert_project_owned_untouched(self, expected_snapshot):
        for relative, content in expected_snapshot.items():
            if relative in {
                ".devbase/config.toml",
                ".devbase/gates.toml",
                "taskfile.yml",
                ".pre-commit-config.yaml",
                *PROJECT_OWNED_FILES.keys(),
            }:
                path = self.project / relative
                assert path.is_file(), f"project-owned file disappeared: {relative}"
                assert path.read_text(encoding="utf-8") == content, (
                    f"project-owned file changed: {relative}"
                )

    def _gates_data(self):
        return tomllib.loads((self.project / ".devbase" / "gates.toml").read_text(encoding="utf-8"))

    def assert_manifest_base_source(self, manifest, source_root=None):
        assert manifest.get("schema_version") == 3
        base_source = manifest.get("base_source")
        assert isinstance(base_source, dict), f"manifest base_source must be an object: {manifest}"
        assert set(base_source) == {"url", "commit"}
        assert base_source["url"] == "https://github.com/kisev/devbase.git"
        assert re.search(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$", base_source["commit"]) is not None
        if source_root is not None:
            head = subprocess.run(
                ["git", "-C", str(source_root), "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                check=False,
            )
            assert head.returncode == 0, head.stderr
            assert base_source["commit"] == head.stdout.strip()

    def test_documented_bootstrap_render_runs_offline_with_commit_rule(self):
        how_to = read(EN / "how-to" / "bootstrap-project.md")
        render_block = find_block(
            how_to,
            "bash",
            "scripts/bootstrap.py render python",
            "--output ../example-python",
        )
        tokens = shlex.split(render_block.replace("\\\n", " "))
        assert tokens[0] == "python3"
        assert tokens[1:4] == ["scripts/bootstrap.py", "render", "python"]
        output_index = tokens.index("--output") + 1
        output_dir = self.base / "bootstrapped"
        tokens[output_index] = str(output_dir)
        tokens[0] = sys.executable
        result = self.run_command(tokens, cwd=ROOT)
        assert "Rendered" in result.stdout
        assert output_dir.is_dir(), "documented render command created no project"
        agents = read(output_dir / "AGENTS.md")
        assert sum(1 for line in agents.splitlines() if line.startswith("# ")) == 1, (
            "rendered AGENTS.md must have exactly one top-level H1"
        )
        assert "# DevBase core agent rules" in agents
        assert "## Python agent rules" in agents
        config = tomllib.loads(read(output_dir / ".devbase" / "config.toml"))
        assert config["devbase"]["profiles"] == ["core", "ci", "python"]
        assert config["devbase"]["exclude_components"] == []
        assert "spdx" not in config["license"]
        commit_types = (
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
        for relative in ("AGENTS.md", "README.md", "docs/en/README.md", "docs/ru/README.md"):
            text = read(output_dir / relative)
            for needle in (
                "Conventional Commits 1.0.0",
                "<type>[optional scope]: <description>",
                "BREAKING CHANGE:",
            ):
                assert needle in text, f"{needle!r} missing from rendered {relative}"
            for commit_type in commit_types:
                assert f"`{commit_type}`" in text, f"missing {commit_type} in rendered {relative}"
            if relative != "README.md":
                assert (
                    "multilingual changelog" if relative == "AGENTS.md" else "changelog/en.md"
                ) in text, f"changelog rule missing from rendered {relative}"
            assert re.search(r"@@[^@\r\n]*@@", text) is None, (
                f"unresolved bootstrap placeholder in rendered {relative}"
            )
        rendered_chooser = read(output_dir / "CHANGELOG.md")
        assert "(changelog/en.md)" in rendered_chooser
        assert "(changelog/ru.md)" in rendered_chooser
        rendered_en_changelog = read(output_dir / "changelog/en.md")
        rendered_ru_changelog = read(output_dir / "changelog/ru.md")
        assert "(ru.md)" in rendered_en_changelog
        assert "(en.md)" in rendered_ru_changelog
        for text in (rendered_en_changelog, rendered_ru_changelog):
            assert "## [Unreleased]" in text
            assert "### Added" in text
            assert re.search(r"@@[^@\r\n]*@@", text) is None

    def test_documented_sync_check_measure_flow(self):
        assert "remote/taskfile.yml" in self.taskfile_doc_yml
        assert "flatten: true" in self.taskfile_doc_yml
        hook_path = self.project / ".pre-commit-config.yaml"
        assert not hook_path.exists()
        expected_owned = {
            ".devbase/config.toml": self.config_toml,
            ".devbase/gates.toml": self.gates_toml,
            "taskfile.yml": self.taskfile_yml,
            **PROJECT_OWNED_FILES,
        }

        bootstrap = self.run_source_cli("sync")
        assert hook_path.is_file()
        self.run_command(["prek", "validate-config", hook_path.name])
        expected_owned[hook_path.name] = read(hook_path) + "# project customization\n"
        hook_path.write_text(expected_owned[hook_path.name], encoding="utf-8")

        manifest_path = self.project / ".devbase" / "manifest.json"
        assert manifest_path.is_file(), "manifest .devbase/manifest.json was not created"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assert_manifest_base_source(manifest, ROOT)
        assert str(manifest.get("base_fingerprint", "")).strip(), (
            "manifest base_fingerprint must be non-empty"
        )
        assert re.search(r"^[0-9a-f]{64}$", manifest["base_fingerprint"]) is not None
        assert "base_revision" in manifest
        assert str(manifest["base_revision"]).strip(), "manifest base_revision must be non-empty"
        assert manifest.get("profiles") == ["core"]
        assert set(manifest.get("components", [])) == EXPECTED_COMPONENTS

        self.runtime(self.project)

        destinations = manifest_destinations(manifest)
        assert len(destinations) >= 2, f"manifest records too few managed destinations: {manifest}"
        for destination in destinations:
            path = self.project / destination
            assert path.is_file(), f"managed file from manifest is missing: {destination}"
        assert not any(path.startswith(".devbase/") for path in destinations)
        assert ".editorconfig" in destinations
        assert "LICENSE" in destinations
        license_text = (self.project / "LICENSE").read_text(encoding="utf-8")
        assert "MIT License" in license_text
        assert "Copyright (c) 2026 Example Organization" in license_text
        assert ".ryl.toml" in destinations
        assert ".yamllint.yml" not in destinations
        assert not (self.project / ".yamllint.yml").exists()
        assert "tombi.toml" in destinations
        assert ".markdownlint-cli2.jsonc" in destinations
        assert ".mdformat.toml" in destinations
        assert "ruff.toml" in destinations
        assert "ty.toml" in destinations
        assert ".shellcheckrc" not in destinations
        assert not (self.project / ".shellcheckrc").exists()
        assert ".markdownlint.json" not in destinations
        assert not (self.project / ".markdownlint.json").exists()
        ty_config_text = (self.project / "ty.toml").read_text(encoding="utf-8")
        assert ".devbase" in ty_config_text
        assert "3.12" in ty_config_text
        assert bootstrap.stdout.strip() or bootstrap.stderr.strip()

        commands = self.selected_checks(self.project, manifest)
        assert self._gates_data()["profile_checks"] == EXPECTED_PROFILE_CHECKS
        assert set(manifest["check_keys"]) == set(EXPECTED_PROFILE_CHECKS)
        for mapped in EXPECTED_PROFILE_CHECKS.values():
            if mapped.startswith("dev:check-"):
                assert mapped in commands
        for command in ("ryl check .", "ryl format --check .", "ruff check .", "ty check ."):
            assert command in commands.values()
        for removed in ("gitleaks dir .", "trivy fs --scanners vuln", "yamllint"):
            assert removed not in "\n".join(commands.values())
        self.run_task("dev:check-shell-shfmt", expect=1)
        hooks = read(hook_path)
        assert "license_policy.py" not in hooks
        assert "license-policy" not in hooks
        assert "devbase.py licenses" not in hooks
        assert "secret-scan" in hooks
        assert "gitleaks protect --staged --redact --no-banner" in hooks
        assert "ryl" in hooks
        assert "yamllint" not in hooks
        assert "shellcheck" not in hooks
        assert "shfmt" not in hooks
        assert "oxlint" not in hooks

        # Project-owned files stay untouched across every documented command.
        self.assert_project_owned_untouched(expected_owned)
        synced_bytes = tree_snapshot(self.project)

        # Documented dry-run writes nothing through Task or the supplied checkout.
        dry_run = self.run_task("dev:sync", "--", "--dry-run")
        assert dry_run.stdout.strip() or dry_run.stderr.strip()
        after_dry_run = tree_snapshot(self.project)
        assert after_dry_run == synced_bytes, "task dev:sync -- --dry-run modified the project tree"

        cli_dry_run = self.run_project_cli("sync", "--dry-run")
        assert cli_dry_run.stdout.strip() or cli_dry_run.stderr.strip()
        assert tree_snapshot(self.project) == synced_bytes, (
            "scripts/devbase.py sync --dry-run modified the project tree"
        )

        # Repeated sync is a no-op.
        repeated = self.run_task("dev:sync")
        assert "No changes" in repeated.stdout
        assert tree_snapshot(self.project) == synced_bytes, "repeated sync changed files"

        check = self.run_project_cli("check")
        assert tree_snapshot(self.project) == synced_bytes, "check changed files"
        assert "OK" in check.stdout
        assert "STALE_BASE" not in check.stdout + check.stderr
        self.assert_project_owned_untouched(expected_owned)

        task_check = self.run_task("dev:check")
        assert tree_snapshot(self.project) == synced_bytes, "task dev:check changed files"
        assert task_check.stdout.strip() or task_check.stderr.strip()

        license_check = self.run_pack_cli("licenses", env={**self.env, "PATH": ""})
        assert "Trivy unavailable" in license_check.stdout
        assert tree_snapshot(self.project) == synced_bytes, "licenses changed files"
        for args in (
            ("--prepare",),
            ("--policy", "table.toml"),
            ("--format", "json"),
            ("--devbase", "."),
        ):
            rejected = self.run_pack_cli("licenses", *args, expect=1)
            assert "unrecognized arguments" in rejected.stderr
        task_license = self.run_task("dev:check-core-license-policy")
        assert tree_snapshot(self.project) == synced_bytes, "license policy task changed files"
        for result in (license_check, task_license):
            assert "DevBase license audit (advisory)" in result.stdout
            assert "WARNING: no package evidence" in result.stdout
            assert "Coverage: incomplete" in result.stdout

        measure = self.run_project_cli("measure")
        assert tree_snapshot(self.project) == synced_bytes, "measure changed files"
        try:
            measured = json.loads(measure.stdout)
        except json.JSONDecodeError as exc:
            pytest.fail(
                f"measure did not emit JSON: {exc}\nSTDOUT:\n{measure.stdout}\nSTDERR:\n{measure.stderr}"
            )
        assert measured, "measure JSON is empty"
        assert "fast" in measure.stdout
        assert "full" in measure.stdout
        for tier in measured.get("tiers", []):
            for task in tier.get("tasks", []):
                assert task.get("exit_code") == 0, (
                    f"measured task failed: {task}\nSTDOUT:\n{measure.stdout}\nSTDERR:\n{measure.stderr}"
                )

        # Validate the documented gate mapping through the supplied checkout.
        valid_gates = self.run_project_cli("gates")
        assert valid_gates.stdout.strip() or valid_gates.stderr.strip()
        self.assert_project_owned_untouched(expected_owned)

    def test_documented_drift_and_local_edit_resolution(self):
        self.run_source_cli("sync")
        manifest = json.loads(
            (self.project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        destinations = manifest_destinations(manifest)
        assert destinations, f"manifest has no destinations: {manifest}"
        # Pick an ordinary managed destination to exercise conflict protection.
        candidates = [
            destination for destination in destinations if not destination.startswith(".devbase/")
        ]
        assert candidates, f"manifest has no profile config destinations: {manifest}"
        target = self.project / candidates[0]
        original_target = target.read_bytes()
        before = tree_snapshot(self.project)

        # Hand edit a managed file: check reports drift, exits non-zero and changes nothing.
        target.write_text("# local manual edit\n", encoding="utf-8")
        drifted = tree_snapshot(self.project)
        check = self.run_project_cli("check", expect=1)
        combined = (check.stdout + "\n" + check.stderr).lower()
        assert str(target.relative_to(self.project)).lower() in combined
        assert tree_snapshot(self.project) == drifted, "check modified drifted files"

        # Sync refuses to clobber the local edit without explicit resolution.
        refused = self.run_project_cli("sync", expect=1)
        refused_output = (refused.stdout + "\n" + refused.stderr).lower()
        assert str(target.relative_to(self.project)).lower() in refused_output
        assert target.read_text(encoding="utf-8") == "# local manual edit\n"

        # Explicit resolution overwrites only the conflicting managed file and restores a clean tree.
        self.run_task("dev:sync", "--", "--resolve", "overwrite")
        assert target.read_bytes() == original_target
        self.run_project_cli("check")
        after = tree_snapshot(self.project)
        for relative, value in before.items():
            if relative in PROJECT_OWNED_FILES or relative in {
                ".devbase/config.toml",
                ".devbase/gates.toml",
                "taskfile.yml",
                ".pre-commit-config.yaml",
            }:
                assert after[relative] == value, f"project-owned file changed: {relative}"

    def test_existing_license_conflict_and_exclusion_migration(self):
        custom_license = "Existing project license\n"
        (self.project / "LICENSE").write_text(custom_license, encoding="utf-8")
        conflict = self.run_source_cli("sync", expect=1)
        combined = (conflict.stdout + "\n" + conflict.stderr).lower()
        assert "conflict license" in combined
        assert (self.project / "LICENSE").read_text(encoding="utf-8") == custom_license

        excluded_config = self.config_toml.replace(
            "exclude_components = []", 'exclude_components = ["core.license"]'
        )
        assert excluded_config != self.config_toml
        (self.project / ".devbase" / "config.toml").write_text(excluded_config, encoding="utf-8")
        self.run_source_cli("sync")
        manifest = json.loads(
            (self.project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        assert "core.license" not in manifest.get("components", [])
        assert "LICENSE" not in manifest_destinations(manifest)
        assert "core.license-policy" in manifest["components"]
        audit = self.run_task("dev:check-core-license-policy")
        assert "missing or ambiguous project grant" in audit.stdout
        assert (self.project / "LICENSE").read_text(encoding="utf-8") == custom_license

        (self.project / ".devbase" / "config.toml").write_text(self.config_toml, encoding="utf-8")
        self.run_task("dev:sync", "--", "--resolve", "overwrite")
        license_text = (self.project / "LICENSE").read_text(encoding="utf-8")
        assert "MIT License" in license_text
        assert "Copyright (c) 2026 Example Organization" in license_text
        manifest = json.loads(
            (self.project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        assert "core.license" in manifest.get("components", [])
        assert "LICENSE" in manifest_destinations(manifest)
        self.run_project_cli("check")

    def test_tool_version_drift_is_a_nonfatal_warning(self):
        self.run_source_cli("sync")
        mise = self.project / "mise.toml"
        original = mise.read_text(encoding="utf-8")
        drifted_mise = original.replace(
            '"aqua:owenlamont/ryl" = "0.30.1"', '"aqua:owenlamont/ryl" = "0.0.1"'
        )
        assert original != drifted_mise
        mise.write_text(drifted_mise, encoding="utf-8")
        before = tree_snapshot(self.project)

        check = self.run_project_cli("check", expect=0)
        combined = (check.stdout + "\n" + check.stderr).lower()
        assert "aqua:owenlamont/ryl" in combined
        assert "0.0.1" in combined
        assert "0.30.1" in combined
        assert "tool_drift" in combined
        assert tree_snapshot(self.project) == before, "tool drift check rewrote project files"
        assert mise.read_text(encoding="utf-8") == drifted_mise

    def test_git_revision_difference_alone_is_not_stale(self):
        self.run_source_cli("sync")
        manifest_path = self.project / ".devbase" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        fingerprint = manifest["base_fingerprint"]
        current_revision = manifest["base_revision"]
        other_revision = "0" * 40 if current_revision != "0" * 40 else "1" * 40
        original = manifest_path.read_text(encoding="utf-8")
        # Change only the diagnostic value, preserving the synced array layout.
        altered = original.replace(
            f'"base_revision": {json.dumps(current_revision)}',
            f'"base_revision": {json.dumps(other_revision)}',
        )
        assert json.loads(altered) == {**manifest, "base_revision": other_revision}
        manifest_path.write_text(altered, encoding="utf-8")
        before = tree_snapshot(self.project)

        # A different diagnostic git HEAD alone is not a stale base content fingerprint.
        check = self.run_project_cli("check", expect=0)
        combined = check.stdout + "\n" + check.stderr
        assert "STALE_BASE" not in combined
        assert tree_snapshot(self.project) == before, "check rewrote project files"

        # Sync stays a no-op with unchanged content and preserves the diagnostic revision.
        sync = self.run_project_cli("sync")
        assert "No changes" in sync.stdout
        updated = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert updated["base_fingerprint"] == fingerprint
        assert updated["base_revision"] == other_revision
        assert updated["base_source"] == manifest["base_source"]
        assert tree_snapshot(self.project) == before, "no-op sync changed files"
        self.run_project_cli("check")

    def test_stale_base_fingerprint_is_reported_without_rewrite(self):
        self.run_source_cli("sync")
        manifest_path = self.project / ".devbase" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        current = manifest["base_fingerprint"]
        stale = "0" * 64 if current != "0" * 64 else "1" * 64
        manifest["base_fingerprint"] = stale
        manifest_path.write_text(
            json.dumps(manifest, sort_keys=True, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        before = tree_snapshot(self.project)

        check = self.run_project_cli("check", expect=1)
        combined = check.stdout + "\n" + check.stderr
        assert "STALE_BASE" in combined
        assert stale in combined
        assert current in combined
        assert tree_snapshot(self.project) == before, "stale base check rewrote project files"

        # Updating the base content fingerprint requires an explicit sync with a reviewable manifest diff.
        sync = self.run_project_cli("sync")
        assert ".devbase/manifest.json" in sync.stdout
        updated = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert updated["base_fingerprint"] == current
        self.run_project_cli("check")

    def test_dirty_source_content_changes_fingerprint_and_requires_sync(self):
        source_copy = self.base / "devbase-source"
        for relative in ("scripts", "stacks", "templates", "core", "packs", "remote"):
            shutil.copytree(ROOT / relative, source_copy / relative)
        subprocess.run(["git", "init", "-q"], cwd=source_copy, check=True)
        subprocess.run(
            ["git", "-C", str(source_copy), "config", "user.email", "fixture@example.invalid"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(source_copy), "config", "user.name", "Fixture"],
            check=True,
        )
        subprocess.run(["git", "-C", str(source_copy), "add", "-A"], check=True)
        subprocess.run(
            ["git", "-C", str(source_copy), "commit", "--no-gpg-sign", "-qm", "fixture base"],
            check=True,
        )

        def run_with_copy(*args, expect=0):
            env = dict(self.env)
            env["DEVBASE_HOME"] = str(source_copy)
            env["DEVBASE_SOURCE"] = str(source_copy)
            env["DEVBASE_TASKFILE"] = str(source_copy / "remote/taskfile.yml")
            command = [
                sys.executable,
                str(SCRIPT),
                *args,
                "--project",
                ".",
            ]
            return self.run_command(command, expect=expect, env=env)

        run_with_copy("sync")
        manifest_path = self.project / ".devbase" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assert_manifest_base_source(manifest, source_copy)
        original_fingerprint = manifest["base_fingerprint"]

        # Changing a selected profile template changes the fingerprint and requires explicit sync.
        template = source_copy / "stacks" / "docs" / "files" / ".ryl.toml.tmpl"
        template.write_text(
            template.read_text(encoding="utf-8") + "# changed template\n", encoding="utf-8"
        )
        before = tree_snapshot(self.project)
        check = run_with_copy("check", expect=1)
        combined = check.stdout + "\n" + check.stderr
        assert "STALE_BASE" in combined
        assert original_fingerprint in combined
        changed_fingerprint = re.search(r"STALE_BASE recorded \S+ current ([0-9a-f]{64})", combined)
        assert changed_fingerprint is not None, combined
        assert changed_fingerprint is not None
        assert changed_fingerprint.group(1) != original_fingerprint
        assert tree_snapshot(self.project) == before, "stale check rewrote project files"

        dry_run = run_with_copy("sync", "--dry-run")
        assert "UPDATE .ryl.toml" in dry_run.stdout
        sync = run_with_copy("sync")
        assert ".devbase/manifest.json" in sync.stdout
        run_with_copy("check", expect=0)
        updated = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert updated["base_fingerprint"] == changed_fingerprint.group(1)

        # Changing selected profile check contracts, tool metadata or license pack inputs requires explicit sync.
        for relative in (
            "stacks/python/checks.toml",
            "core/tools.toml",
            "packs/licenses/license_policy.py",
        ):
            target = source_copy / relative
            target.write_text(
                target.read_text(encoding="utf-8") + "\n# changed metadata\n", encoding="utf-8"
            )
        metadata_check = run_with_copy("check", expect=1)
        assert "STALE_BASE" in metadata_check.stdout + metadata_check.stderr
        run_with_copy("sync")
        run_with_copy("check", expect=0)

    def test_invalid_gate_mapping_missing_profile_check_names_it(self):
        self.run_source_cli("sync")
        gates = self.project / ".devbase" / "gates.toml"
        original = gates.read_text(encoding="utf-8")
        missing_line = '"docs.ryl-check" = "dev:check-docs-ryl-check"\n'
        assert missing_line in original
        gates.write_text(original.replace(missing_line, ""), encoding="utf-8")

        result = self.run_project_cli("gates", expect=1)
        combined = (result.stdout + "\n" + result.stderr).lower()
        assert "docs.ryl-check" in combined
        assert "profile check" in combined

        license_line = '"core.license-policy" = "dev:check-core-license-policy"\n'
        assert license_line in original
        gates.write_text(original.replace(license_line, ""), encoding="utf-8")
        result = self.run_project_cli("gates", expect=1)
        combined = (result.stdout + "\n" + result.stderr).lower()
        assert "core.license-policy" in combined
        assert "profile check" in combined

        # A mapped profile task that does not appear in full is rejected and names the profile check.
        missing_task = '  "dev:check-python-ty",\n'
        assert missing_task in original
        head, full_start = original.split("full = [", 1)
        full_body, profile_start = full_start.split("]\n\n[profile_checks]", 1)
        assert missing_task in full_body
        partial = (
            head
            + "full = ["
            + full_body.replace(missing_task, "", 1)
            + "]\n\n[profile_checks]"
            + profile_start
        )
        gates.write_text(partial, encoding="utf-8")
        result = self.run_project_cli("gates", expect=1)
        combined = (result.stdout + "\n" + result.stderr).lower()
        assert "python.ty" in combined
        assert "dev:check-python-ty" in combined
        assert "full" in combined

    def test_single_component_fixture_materializes_only_selected_component(self):
        single = self.base / "single"
        (single / ".devbase").mkdir(parents=True)
        guide = read(ADOPT_COMPONENTS)
        single_config = find_block(
            guide,
            "toml",
            'components = ["docs.ryl"]',
            "exclude_components = []",
        )
        (single / ".devbase" / "config.toml").write_text(single_config, encoding="utf-8")
        (single / ".devbase" / "gates.toml").write_text(
            textwrap.dedent(
                """
                required = [
                  "devbase-check",
                  "prek-validate",
                  "dev:check-core-license-policy",
                  "dev:check-docs-ryl-check",
                  "dev:check-docs-ryl-format",
                ]

                fast = [
                  "devbase-check",
                  "prek-validate",
                  "dev:check-docs-ryl-check",
                  "dev:check-docs-ryl-format",
                ]

                pre-push = [
                  "devbase-check",
                  "prek-validate",
                  "dev:check-core-license-policy",
                  "dev:check-docs-ryl-check",
                  "dev:check-docs-ryl-format",
                ]

                full = [
                  "devbase-check",
                  "prek-validate",
                  "dev:check-core-license-policy",
                  "dev:check-docs-ryl-check",
                  "dev:check-docs-ryl-format",
                ]

                [profile_checks]
                "core.sync-check" = "devbase-check"
                "core.prek-validate" = "prek-validate"
                "core.license-policy" = "dev:check-core-license-policy"
                "docs.ryl-check" = "dev:check-docs-ryl-check"
                "docs.ryl-format" = "dev:check-docs-ryl-format"
                """
            ).strip()
            + "\n",
            encoding="utf-8",
        )
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "sync",
                "--project",
                ".",
                "--devbase",
                str(ROOT),
                "--remote",
                *target_args(ROOT),
            ],
            cwd=single,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert result.returncode == 0, (
            f"single-component sync failed\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )
        assert not self.network_marker.exists(), "network access attempted during sync"

        manifest = json.loads((single / ".devbase" / "manifest.json").read_text(encoding="utf-8"))
        self.assert_manifest_base_source(manifest, ROOT)
        assert set(manifest.get("components", [])) == (
            {
                "core.sync",
                "core.taskfile",
                "core.prek",
                "core.editorconfig",
                "core.license",
                "core.license-policy",
                "docs.ryl",
            }
        )
        destinations = manifest_destinations(manifest)
        assert "LICENSE" in destinations
        assert ".ryl.toml" in destinations
        assert not any(path.startswith(".devbase/") for path in destinations)
        license_text = (single / "LICENSE").read_text(encoding="utf-8")
        assert "MIT License" in license_text
        assert "Copyright (c) 2026 Example Organization" in license_text
        for absent in (
            "tombi.toml",
            ".markdownlint-cli2.jsonc",
            ".mdformat.toml",
            "ruff.toml",
            "ty.toml",
            ".shellcheckrc",
        ):
            assert absent not in destinations
            assert not (single / absent).exists(), f"unselected artifact leaked: {absent}"
        commands = self.selected_checks(single, manifest)
        assert set(commands) == (
            {
                "dev:check-core-sync-check",
                "dev:check-core-prek-validate",
                "dev:check-core-license-policy",
                "dev:check-docs-ryl-check",
                "dev:check-docs-ryl-format",
            }
        )
        hooks = read(single / ".pre-commit-config.yaml")
        assert "license_policy.py" not in hooks
        assert "license-policy" not in hooks
        assert "devbase.py licenses" not in hooks
        assert "ryl" in hooks
        assert "yamllint" not in hooks
        for absent_job in ("tombi", "markdownlint", "mdformat", "ruff", "ty check"):
            assert absent_job not in hooks

    def test_fixture_source_files_contain_no_secret_material(self):
        for relative, content in PROJECT_OWNED_FILES.items():
            for name, pattern in SECRET_PATTERNS:
                assert pattern.search(content) is None, (
                    f"possible secret ({name}) in fixture {relative}"
                )
        for content in (
            self.config_toml if hasattr(self, "config_toml") else "",
            self.gates_toml if hasattr(self, "gates_toml") else "",
            self.taskfile_yml if hasattr(self, "taskfile_yml") else "",
        ):
            for name, pattern in SECRET_PATTERNS:
                assert pattern.search(content) is None, (
                    f"possible secret ({name}) in documented fixture block"
                )
