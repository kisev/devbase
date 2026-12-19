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
    "how-to/choose-license-policy.md",
    "how-to/dogfood-devbase.md",
    "how-to/install-toolchain.md",
    "how-to/manage-drift.md",
    "how-to/measure-gates.md",
    "how-to/update-base.md",
    "reference/baseline.md",
    "reference/cli.md",
    "reference/components.md",
    "reference/config.md",
    "reference/gates.md",
    "reference/license-policy.md",
    "reference/manifest.md",
    "reference/toolchain.md",
    "explanation/architecture.md",
    "explanation/governance.md",
    "explanation/planning-rules.md",
]

REMOVED_EXPANSION_PAGES = [
    "how-to/bootstrap-project.md",
    "how-to/configure-ci.md",
    "reference/bootstrap.md",
    "reference/ci.md",
    "reference/security.md",
    "reference/stacks.md",
]

PROJECT_OWNED_FILES = {
    "README.md": "# Fixture project\n\nThis file is project-owned and must never be rewritten by sync.\n",
    "src/app.py": 'def greet(name: str) -> str:\n    return f"hello {name}"\n',
    "src/app.txt": "project-owned source\n",
    "mise.toml": (
        "[tools]\n"
        'task = "3.55.0"\n'
        'lefthook = "2.3.3"\n'
        'python = "3.12"\n'
        'node = "22.24.0"\n'
        'gitleaks = "8.30.1"\n'
        'trivy = "0.77.0"\n'
        '"aqua:owenlamont/ryl" = "0.30.1"\n'
        'tombi = "1.12.0"\n'
        '"npm:markdownlint-cli2" = "0.24.2"\n'
        '"pipx:mdformat" = "1.0.0"\n'
        'shellcheck = "0.12.0"\n'
        'shfmt = "3.15.0"\n'
        'ruff = "0.17.8"\n'
        'ty = "1.5.0"\n'
        'rust = "1.88.0"\n'
        '"npm:oxlint" = "1.95.0"\n'
        '"npm:oxfmt" = "0.80.0"\n'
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
    "core.lefthook-validate": "lefthook-validate",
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
    "core.lefthook",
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


class DocumentationContentTest(unittest.TestCase):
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
        return targets

    def _assert_local_links_resolve(self, path):
        for target in self._local_links(read(path)):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = target.split("#", 1)[0].strip()
            if not path_part:
                continue
            resolved = (path.parent / path_part).resolve()
            self.assertTrue(
                resolved.exists(),
                f"broken local link in {path.relative_to(ROOT)}: {target!r} -> {resolved}",
            )

    def test_required_docs_exist_and_expansion_pages_removed(self):
        required = [README, AGENTS, DOCS_INDEX, EN_INDEX, RU_INDEX]
        required.extend(EN / relative for relative in LOCALIZED_PAGES)
        required.extend(RU / relative for relative in LOCALIZED_PAGES)
        for path in required:
            self.assertTrue(path.is_file(), f"missing documentation: {path}")
            self.assertTrue(read(path).strip(), f"empty documentation: {path}")
        for old in (
            DOCS / "adoption.md",
            DOCS / "governance.md",
            DOCS / "planning-rules.md",
            DOCS / "baseline.md",
        ):
            self.assertFalse(old.exists(), f"old unlocalized documentation still exists: {old}")
        for removed in REMOVED_EXPANSION_PAGES:
            for locale in (EN, RU):
                path = locale / removed
                self.assertFalse(path.exists(), f"removed expansion docs still exists: {path}")

    def test_root_readme_is_short_localized_entrypoint(self):
        readme = read(README)
        self.assertLessEqual(
            len(readme.splitlines()), 60, "root README must stay a short entrypoint"
        )
        self.assertIn("docs/en/README.md", readme)
        self.assertIn("docs/ru/README.md", readme)
        self.assertIn("docs/README.md", readme)
        self.assertIn("[Русский](docs/ru/README.md)", readme)
        self.assertNotIn("## Add DevBase to a project", readme)
        lower = readme.lower()
        self.assertIn("components", lower)
        self.assertIn("presets", lower)
        self.assertIn("dogfood", lower)
        self.assertIn("taskfile.yml", readme)
        self.assertIn("packs/licenses/", readme)
        for needle in (
            "typescript",
            "bootstrap",
            "docs-site",
            "tauri",
            "actionlint",
            "zizmor",
            "core.secrets",
            "core.vulnerabilities",
        ):
            self.assertNotIn(needle, lower, f"removed expansion needle {needle!r} in README")
        self.assertNotIn("Task" + "file.yml", readme)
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
            self.assertIn(needle, chooser, f"{needle!r} missing from docs/README.md")
        self._assert_local_links_resolve(DOCS_INDEX)

        for index_path, locale_root in ((EN_INDEX, EN), (RU_INDEX, RU)):
            index = read(index_path)
            self.assertIn("tutorials/", index)
            self.assertIn("how-to/", index)
            self.assertIn("reference/", index)
            self.assertIn("explanation/", index)
            resolved_links = {
                (index_path.parent / target.split("#", 1)[0]).resolve()
                for target in self._local_links(index)
                if not target.startswith(("http://", "https://", "mailto:", "#"))
            }
            for relative in LOCALIZED_PAGES:
                expected = (locale_root / relative).resolve()
                self.assertIn(
                    expected,
                    resolved_links,
                    f"index {index_path.relative_to(ROOT)} must link {relative}",
                )
            self._assert_local_links_resolve(index_path)

    def test_all_local_links_and_language_switches_resolve(self):
        for path in self._all_docs():
            self._assert_local_links_resolve(path)

        for source, counterpart in ((EN_INDEX, RU_INDEX), (RU_INDEX, EN_INDEX)):
            expected = Path(os.path.relpath(counterpart, source.parent)).as_posix()
            self.assertIn(
                expected,
                self._local_links(read(source)),
                f"{source.relative_to(ROOT)} missing language switch to {expected}",
            )
        for relative in LOCALIZED_PAGES:
            en_path = EN / relative
            ru_path = RU / relative
            en_to_ru = Path(os.path.relpath(ru_path, en_path.parent)).as_posix()
            ru_to_en = Path(os.path.relpath(en_path, ru_path.parent)).as_posix()
            self.assertIn(
                en_to_ru,
                self._local_links(read(en_path)),
                f"{en_path.relative_to(ROOT)} missing Russian counterpart link {en_to_ru}",
            )
            self.assertIn(
                ru_to_en,
                self._local_links(read(ru_path)),
                f"{ru_path.relative_to(ROOT)} missing English counterpart link {ru_to_en}",
            )

    def test_localized_pages_have_identical_fenced_blocks(self):
        for relative in LOCALIZED_PAGES:
            en_path = EN / relative
            ru_path = RU / relative
            self.assertEqual(
                fenced_blocks(read(en_path)),
                fenced_blocks(read(ru_path)),
                f"localized fenced blocks differ: {en_path.relative_to(ROOT)} vs {ru_path.relative_to(ROOT)}",
            )

    def test_tutorials_contain_matching_runnable_fixture_blocks(self):
        en_text = read(GETTING_STARTED)
        ru_text = read(RU_GETTING_STARTED)
        self.assertEqual(
            fenced_blocks(en_text),
            fenced_blocks(ru_text),
            "tutorial fenced blocks must match exactly between locales",
        )
        parsed_configs = {}
        parsed_gates_by_locale = {}
        for path in (GETTING_STARTED, RU_GETTING_STARTED):
            text = read(path)
            config = find_block(
                text, "toml", "[devbase]", "profiles =", "source =", "extensions =", "overrides"
            )
            self.assertNotIn("spdx", config)
            self.assertIn('ruff = [".devbase"]', config)
            parsed_config = tomllib.loads(config)
            self.assertEqual(parsed_config["devbase"]["profiles"], ["core"])
            self.assertEqual(
                parsed_config["devbase"]["components"],
                [
                    "docs.ryl",
                    "docs.tombi",
                    "docs.markdownlint",
                    "docs.mdformat",
                    "python.ruff",
                    "python.ty",
                ],
            )
            self.assertEqual(parsed_config["devbase"]["exclude_components"], [])
            self.assertEqual(parsed_config["overrides"]["paths"]["ty"], [])
            self.assertNotIn("spdx", parsed_config["license"])
            self.assertEqual(parsed_config["license"]["copyright_holder"], "Example Organization")
            self.assertEqual(parsed_config["license"]["copyright_year"], "2026")
            license_policy = parsed_config["license"].get("policy", {})
            self.assertEqual(license_policy.get("allow", []), [])
            self.assertEqual(license_policy.get("deny", []), [])
            self.assertEqual(license_policy.get("exceptions", []), [])
            parsed_configs[path] = parsed_config

            gates = find_block(
                text, "toml", "required =", "fast =", "pre-push =", "full =", "profile_checks"
            )
            parsed_gates = tomllib.loads(gates)
            parsed_gates_by_locale[path] = parsed_gates
            self.assertIn("test", parsed_gates["required"])
            self.assertEqual(parsed_gates["profile_checks"], EXPECTED_PROFILE_CHECKS)
            self.assertIn("dev:check-core-license-policy", parsed_gates["required"])
            self.assertNotIn("dev:check-core-license-policy", parsed_gates["fast"])
            self.assertIn("dev:check-core-license-policy", parsed_gates["pre-push"])
            self.assertIn("dev:check-core-license-policy", parsed_gates["full"])
            for tier in ("required", "fast", "pre-push", "full"):
                self.assertFalse(
                    [task for task in parsed_gates[tier] if "shell" in task],
                    f"{tier} must not reference unselected shell components",
                )
            for mapped in EXPECTED_PROFILE_CHECKS.values():
                if not mapped.startswith("dev:check-"):
                    continue
                self.assertIn(mapped, parsed_gates["full"])
                if mapped == "dev:check-core-license-policy":
                    self.assertNotIn(mapped, parsed_gates["fast"])
                else:
                    self.assertIn(mapped, parsed_gates["fast"])

            taskfile = find_block(
                text, "yaml", "includes:", "flatten: true", ".devbase/taskfile.yml"
            )
            self.assertIn("version: '3'", taskfile)
            self.assertIn("devbase-check:", taskfile)
            self.assertIn("lefthook-validate:", taskfile)
            lefthook = find_block(text, "yaml", "extends:", ".devbase/lefthook.yml")
            self.assertIn("extends:", lefthook)
            self.assertIn("python3 ../devbase/scripts/devbase.py sync --project .", text)
            self.assertIn("task dev:sync -- --dry-run", text)
            self.assertIn("task dev:sync", text)
            self.assertIn("task dev:check", text)
            self.assertIn("task dev:measure", text)
            self.assertIn("python3 .devbase/devbase.py sync|check|measure|gates", text)
            self.assertIn(
                "python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]",
                text,
            )
            self.assertNotIn("license_policy.py licenses [--project DIR] [--devbase DIR]", text)
            self.assertIn("--project DIR", text)
            self.assertIn("--devbase DIR", text)
            self.assertIn("--policy PATH", text)
            self.assertIn("--resolve overwrite", text)
            self.assertIn("STALE_BASE", text)
            self.assertIn("core.license", text)
            self.assertIn("core.license-policy", text)
            self.assertIn("dev:check-core-license-policy", text)
            self.assertIn("packs/licenses/license_policy.py", text)
            self.assertNotIn("python3 .devbase/devbase.py licenses", text)
            self.assertNotIn("bun install", text)
            for forbidden in (
                "core.secrets",
                "core.vulnerabilities",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
                "ci.actionlint",
                "ci.zizmor",
                "dev:check-ci-actionlint",
                "dev:check-ci-zizmor",
                "typescript",
                "scripts/bootstrap.py",
                "tauri",
                "docs-site",
            ):
                self.assertNotIn(forbidden, text.lower(), f"removed expansion needle {forbidden}")
            self.assertNotIn("Task" + "file.yml", text)
            for forbidden in (
                "python3 scripts/devbase.py",
                "scripts/devbase.py gates",
                "task dev:sync --dry-run",
                "task dev:sync --resolve",
                "--force",
                "--yes",
            ):
                self.assertNotIn(forbidden, text)

        self.assertEqual(
            parsed_configs[GETTING_STARTED],
            parsed_configs[RU_GETTING_STARTED],
        )
        self.assertEqual(
            parsed_gates_by_locale[GETTING_STARTED],
            parsed_gates_by_locale[RU_GETTING_STARTED],
        )
        for blocks in (fenced_blocks(en_text), fenced_blocks(ru_text)):
            self.assertTrue(
                any(lang == "text" and "licenses" in content for lang, content in blocks)
            )

    def test_adopt_components_documents_single_component_and_exclusion_examples(self):
        en_text = read(ADOPT_COMPONENTS)
        ru_text = read(RU_ADOPT_COMPONENTS)
        self.assertEqual(
            fenced_blocks(en_text),
            fenced_blocks(ru_text),
            "adopt-components fenced blocks must match exactly between locales",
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
            self.assertEqual(parsed_single["devbase"]["profiles"], ["core"])
            self.assertEqual(parsed_single["devbase"]["components"], ["docs.ryl"])
            self.assertEqual(parsed_single["devbase"]["exclude_components"], [])
            self.assertNotIn("spdx", parsed_single["license"])
            self.assertEqual(parsed_single["license"]["copyright_holder"], "Example Organization")
            self.assertEqual(parsed_single["license"]["copyright_year"], "2026")

            excluded = find_block(
                text,
                "toml",
                'profiles = ["core", "docs"]',
                'exclude_components = ["docs.tombi"]',
            )
            parsed_excluded = tomllib.loads(excluded)
            self.assertEqual(parsed_excluded["devbase"]["exclude_components"], ["docs.tombi"])
            self.assertNotIn("spdx", parsed_excluded["license"])
            parsed_existing = tomllib.loads(
                find_block(
                    text,
                    "toml",
                    'profiles = ["core"]',
                    'exclude_components = ["core.license"]',
                )
            )
            self.assertEqual(parsed_existing["devbase"]["exclude_components"], ["core.license"])
            self.assertNotIn("license", parsed_existing)
            parsed_by_locale[text] = (parsed_single, parsed_excluded, parsed_existing)

        self.assertEqual(parsed_by_locale[en_text], parsed_by_locale[ru_text])

    def test_documented_content_covers_component_model_and_contracts(self):
        en_docs = [EN / relative for relative in LOCALIZED_PAGES]
        ru_docs = [RU / relative for relative in LOCALIZED_PAGES]
        en_all = "\n".join(read(path) for path in en_docs)
        ru_all = "\n".join(read(path) for path in ru_docs)
        self.assertIn("component", ru_all.lower())

        components = read(EN / "reference" / "components.md")
        ru_components = read(RU / "reference" / "components.md")
        for text in (components, ru_components):
            for component_id in (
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
                "shell.shellcheck",
                "shell.shfmt",
                "python.ruff",
                "python.ty",
                "rust.rustfmt",
                "rust.clippy",
                "node.oxlint",
                "node.oxfmt",
            ):
                self.assertIn(
                    component_id, text, f"component id {component_id!r} must be documented"
                )
            for removed_component in (
                "core.secrets",
                "core.vulnerabilities",
                "python.uv",
                "python.pytest",
                "rust.nextest",
                "rust.deny",
                "typescript.oxlint",
                "go.fmt",
                "ci.actionlint",
                "ci.zizmor",
                "ci.github",
            ):
                self.assertNotIn(removed_component, text)
            self.assertNotIn("node.prettier", text)
            self.assertNotIn("python.mypy", text)
        self.assertIn("required formatter", components.lower())
        self.assertIn("обязательный форматтер", ru_components.lower())
        for text in (components, en_all):
            self.assertIn("exclude_components", text)
            self.assertIn("core.license", text)
            self.assertIn("core.license-policy", text)
            self.assertIn("dev:check-core-license-policy", text)
            self.assertIn("dev:check-docs-ryl-check", text)
            self.assertIn("dev:check-docs-ryl-format", text)
            self.assertIn("dev:check-python-ty", text)
            self.assertIn("packs/licenses/license_policy.py", text)
            self.assertIn(
                "python3 .devbase/packs/licenses/license_policy.py licenses --project .", text
            )
            self.assertNotIn("node.prettier", text)
            self.assertNotIn("npm:prettier", text)
            self.assertNotIn("pypi:mypy", text)

        combined_owned = "\n".join(read(path) for path in self._all_docs())
        self.assertNotIn("mypy", combined_owned.lower())
        self.assertNotIn("pypi:mypy", combined_owned.lower())
        self.assertNotIn("docs.yamllint", combined_owned.lower())
        self.assertNotIn("dev:check-docs-yamllint", combined_owned.lower())
        self.assertNotIn("pypi:yamllint", combined_owned.lower())
        self.assertNotIn("yamllint --config-file", combined_owned.lower())
        self.assertNotIn("yamlfmt", combined_owned.lower())
        self.assertNotIn("node.prettier", combined_owned.lower())
        self.assertNotIn("npm:prettier", combined_owned.lower())
        self.assertNotIn("dev:check-node-prettier", combined_owned.lower())
        self.assertNotIn(".oxfmtrc.json` (optional)", combined_owned.lower())
        self.assertNotIn("Task" + "file.yml", combined_owned)
        for expansion in (
            "core.secrets",
            "core.vulnerabilities",
            "ci.actionlint",
            "ci.zizmor",
            "typescript.oxlint",
            "typescript.oxfmt",
            "typescript.tsc",
            "typescript.vitest",
            "go.fmt",
            "go.vet",
            "go.staticcheck",
            "go.govulncheck",
            "scripts/bootstrap.py",
            "skills/devbase",
        ):
            self.assertNotIn(expansion, combined_owned.lower())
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
            self.assertNotIn(".yamllint.yml", read(path), f"stale yamllint config in {path}")
        for old_path in (
            "docs/adoption.md",
            "docs/governance.md",
            "docs/planning-rules.md",
            "docs/baseline.md",
        ):
            self.assertNotIn(old_path, combined_owned)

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
            "[license.policy]",
            "exceptions",
            "package",
            "reason",
            "UNKNOWN",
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
        ):
            self.assertIn(needle, flat(config_page))
        config_example = tomllib.loads(
            find_block(
                config_page,
                "toml",
                "[devbase]",
                "profiles =",
                "[license]",
                "[license.policy]",
            )
        )
        self.assertNotIn("spdx", config_example["license"])
        for removed in (
            "profile.toml",
            "components/*.toml",
            "core.secrets",
            "core.vulnerabilities",
        ):
            self.assertNotIn(removed, config_page)

        cli_page = read(EN / "reference" / "cli.md")
        for needle in (
            "sync|check|measure|gates",
            "packs/licenses/license_policy.py licenses",
            "licenses [--project DIR] [--policy PATH] [--format text|json]",
            "python3 .devbase/packs/licenses/license_policy.py licenses [--project DIR] [--policy PATH] [--format text|json]",
            "--project DIR",
            "--policy PATH",
            "--devbase DIR",
            "license-policy.toml",
            "no `--devbase` option",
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
            "recorded and current fingerprints",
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
            "unsupported dependency manifest: <file>; license policy cannot verify this ecosystem yet",
            "dependency inventory is empty for manifest: <file>; license policy cannot verify dependencies",
            "OK no dependency manifests found",
            "OK no dependency packages found",
            "dev:check-core-license-policy",
            "uv sync",
            "cargo fetch --locked",
            "unsupported_manifests",
            "inventory_manifests",
        ):
            self.assertIn(needle, flat(cli_page))
        self.assertNotIn("python3 .devbase/devbase.py licenses", cli_page)
        self.assertNotIn("bun install", cli_page)
        for removed in (
            "profile.toml",
            "components/*.toml",
            "core.secrets",
            "core.vulnerabilities",
        ):
            self.assertNotIn(removed, cli_page)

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
            "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
            "not `fast`",
            "pre-commit",
            "license-policy",
            "dev:check-docs-ryl-check",
            "dev:check-docs-ryl-format",
            "dev:check-python-ty",
            "selected component check",
        ):
            self.assertIn(needle, flat(gates_page))
        for removed in (
            "core.secrets",
            "core.vulnerabilities",
            "dev:check-core-secrets",
            "dev:check-core-vulnerabilities",
            "ci.actionlint",
            "ci.zizmor",
            "ghalint",
        ):
            self.assertNotIn(removed, gates_page)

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
            "license-policy.toml",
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
            "never fetch",
            "cache/temp",
            "--devbase <checkout>",
            "no token",
            "future optional CI pack",
            "not shipped by core",
            "auto-sync",
            "STALE_BASE",
            "diagnostic",
            "Pinned CI sync",
            "clean no-op state",
            "manifest change fails before",
            "local explicit `task dev:sync`",
            "writes the updated managed files",
        ):
            self.assertIn(needle, flat(manifest_page))
        manifest_example = json.loads(
            find_block(manifest_page, "json", "schema_version", "base_source")
        )
        self.assertEqual(manifest_example["schema_version"], 3)
        self.assertEqual(
            manifest_example["base_source"],
            {
                "url": "https://github.com/kisev/devbase.git",
                "commit": "<full 40-char lowercase commit SHA>",
            },
        )
        self.assertIn("base_fingerprint", manifest_example)
        self.assertIn("base_revision", manifest_example)
        self.assertNotIn("profile.toml", manifest_page)
        self.assertNotIn("components/*.toml", manifest_page)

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
            "clean environment",
            "binary",
            "ty.toml",
            ".devbase",
            "permissive",
        ):
            self.assertIn(needle, flat(toolchain_page))
        for removed in (
            'uv = "0.14.0"',
            '"pipx:pytest" = "9.2.0"',
            'cargo-nextest = "0.9.154"',
            'cargo-deny = "0.22.3"',
            '"npm:typescript" = "7.1.2"',
            '"npm:vitest" = "5.1.2"',
            '"npm:vitepress" = "1.6.4"',
            'go = "1.27.5"',
            'staticcheck = "2026.2.2"',
            'actionlint = "1.7.12"',
            'zizmor = "1.33.1"',
            '"npm:@tauri-apps/cli" = "2.13.1"',
            "NOASSERTION",
            "LGPL",
            "pypi:mypy",
            "npm:prettier",
        ):
            self.assertNotIn(removed, toolchain_page)

        license_reference = read(EN / "reference" / "license-policy.md")
        ru_license_reference = read(RU / "reference" / "license-policy.md")
        for text in (license_reference, ru_license_reference):
            for needle in (
                "core.license",
                "core.license-policy",
                "LICENSE.tmpl",
                "[license]",
                "spdx",
                "copyright_holder",
                "copyright_year",
                "CONFLICT LICENSE",
                "resolve overwrite",
                "[license.policy]",
                "[[license.policy.exceptions]]",
                "ecosystem:name@version",
                "AND",
                "OR",
                "WITH",
                "allow",
                "deny-strong",
                "deny-weak",
                "unknown",
                "packs/licenses/license_policy.py",
                "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
                "--format text|json",
                "--policy PATH",
                "license-policy.toml",
                "dev:check-core-license-policy",
                "license-policy",
                "fast",
                "pre-push",
                "full",
                "0.77.0",
                "Apache-2.0",
                "uv sync",
                "cargo fetch --locked",
                "deno.lock",
                "composer.json",
                "composer.lock",
                "Gemfile",
                "Gemfile.lock",
                "Package.resolved",
                "mix.lock",
                "go.work",
                "package.json",
                "package-lock.json",
                "unsupported dependency manifest:",
                "unsupported_manifests",
                "OK no dependency manifests found",
                "OK no dependency packages found",
                "dependency inventory is empty for manifest:",
                "inventory_manifests",
                "no_manifest",
            ):
                self.assertIn(
                    needle,
                    text,
                    f"{needle!r} missing from license policy reference {text[:40]!r}",
                )
            self.assertNotIn("python3 .devbase/devbase.py licenses", text)
            self.assertNotIn("bun install", text)
        self.assertNotIn("staged `license-policy`", license_reference)

        for path in (
            EN / "how-to" / "choose-license-policy.md",
            RU / "how-to" / "choose-license-policy.md",
        ):
            choose = read(path)
            for needle in (
                "[license]",
                "[license.policy]",
                "allow",
                "deny",
                "[[license.policy.exceptions]]",
                "reason",
                "Unicode-3.0",
                "Unicode-DFS-2016",
                "npm:example-package@1.2.3",
                "GPL-3.0-only",
                "uv sync",
                "cargo fetch --locked",
                "dev:check-core-license-policy",
                "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
                "--format json",
                "unsupported dependency manifest:",
                "dependency inventory is empty for manifest:",
                "package.json",
                "pre-push",
                "full",
                "fast",
            ):
                self.assertIn(
                    needle, flat(choose), f"{needle!r} missing from {path.relative_to(ROOT)}"
                )
            self.assertNotIn("python3 .devbase/devbase.py licenses", choose)
            self.assertNotIn("bun install", choose)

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
                "[license.policy]",
                "packs/licenses/license_policy.py",
                "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
                "uv sync",
                "cargo fetch --locked",
                "unsupported dependency manifest:",
                "OK no dependency manifests found",
                "OK no dependency packages found",
                "dependency inventory is empty for manifest:",
            ):
                if needle in ("components", "exclude_components"):
                    continue
                self.assertIn(needle, flat(text))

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
                "offline manifest-only check",
                "cache/temp",
                "--devbase <checkout>",
            ):
                self.assertIn(
                    needle, flat(text.lower()), f"{needle!r} missing from localized tutorial"
                )
            self.assertIn(
                "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
                text,
                "tutorial must document the license pack CLI",
            )
            self.assertNotIn("python3 .devbase/devbase.py licenses", text)
        for needle in (
            "full 40-character lowercase commit",
            "moving refs",
            "never fetch",
            "explicit reviewed update flow",
            "auto-sync",
            "future optional CI pack",
        ):
            self.assertIn(needle, flat(read(GETTING_STARTED)), f"{needle!r} missing from tutorial")
        en_tutorial = read(GETTING_STARTED).lower()
        ru_tutorial = read(RU_GETTING_STARTED).lower()
        for needle in ("components", "presets"):
            self.assertIn(needle, flat(en_tutorial))
        for needle in ("компоненты", "пресеты"):
            self.assertIn(needle, flat(ru_tutorial))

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
                'profiles = ["core"]',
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
            ):
                self.assertIn(needle, flat(text))
            for removed in (
                "core.secrets",
                "core.vulnerabilities",
                "ci.actionlint",
                "ci.zizmor",
                "dev:check-core-secrets",
                "dev:check-core-vulnerabilities",
                "dev:check-ci-actionlint",
                "dev:check-ci-zizmor",
                'profiles = ["core", "ci"]',
            ):
                self.assertNotIn(removed, text)
            self.assertNotIn('profiles = ["core", "ci"]', text)
            self.assertNotIn("python3 .devbase/devbase.py licenses", text)
        for needle in (
            "outdated",
            "offline manifest-only check",
            "moving refs",
            "never fetch",
            "explicit reviewed update flow",
            "auto-sync",
            "full 40-character lowercase commit",
        ):
            self.assertIn(needle, flat(dogfood), f"{needle!r} missing from dogfood guide")
        self.assertIn("dogfood", dogfood.lower())
        self.assertIn("source templates", dogfood.lower())
        self.assertIn("materialized", dogfood.lower())
        self.assertIn("dogfood", ru_dogfood.lower())
        self.assertIn("материализованными", ru_dogfood.lower())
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
            self.assertIn(needle, flat(en_all.lower()))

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
            "[license.policy]",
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
            "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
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
            "recorded and current fingerprints",
            'source = "."',
            "cache/temp",
            "--devbase <checkout>",
            "no token",
            "auto-sync",
            "never fetch",
            "openspec-verify-change",
            "opsx verify",
            "CRITICAL",
            "advisory",
            "openspec config profile",
            "openspec update",
            "sync does not manage",
            "pre-push",
            "full",
        ):
            self.assertIn(
                needle, flat(governance), f"{needle!r} missing from governance explanation"
            )
        for removed in (
            "core.secrets",
            "core.vulnerabilities",
            "ci.actionlint",
            "ci.zizmor",
            "dev:check-core-secrets",
            "dev:check-core-vulnerabilities",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
        ):
            self.assertNotIn(removed, governance)
        self.assertNotIn("python3 .devbase/devbase.py licenses", governance)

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
            "../../../templates/planning-rules/",
        ):
            self.assertIn(
                needle,
                planning_lower if needle != "../../../templates/planning-rules/" else planning,
            )

        for path in (GETTING_STARTED, RU_GETTING_STARTED):
            text = read(path)
            self.assertIn("docs.ryl", text)
            self.assertIn("dev:check-docs-ryl-check", text)
            self.assertIn("dev:check-docs-ryl-format", text)
            self.assertIn("ryl check .", text)
            self.assertIn("ryl format --check .", text)
            self.assertNotIn("docs.yamllint", text)
            self.assertNotIn("dev:check-docs-yamllint", text)
            self.assertNotIn("yamllint = []", text)
            self.assertIn("--dry-run", text)
            self.assertIn("--resolve overwrite", text)
            self.assertIn("dev:sync", text)
            self.assertIn("dev:check", text)
            self.assertIn("dev:measure", text)
            self.assertIn("gates", text)
            self.assertIn("base_fingerprint", text)
            self.assertIn("base_revision", text)
            self.assertIn("STALE_BASE", text)
            self.assertIn("core.license", text)
            self.assertIn("core.license-policy", text)
            self.assertIn("dev:check-core-license-policy", text)
            self.assertIn("[license]", text)
            self.assertIn("LICENSE", text)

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
            self.assertIn(needle, agents, f"AGENTS.md missing verify needle {needle!r}")

        readme = read(README)
        for needle in ("openspec-verify-change", "opsx verify", "governance"):
            self.assertIn(needle, readme, f"README.md missing verify needle {needle!r}")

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
            self.assertEqual(
                fenced_blocks(en_text),
                fenced_blocks(ru_text),
                f"verify guidance fenced blocks differ for {relative}",
            )
            en_flat = flat(en_text)
            ru_flat = flat(ru_text)
            for needle in common:
                self.assertIn(needle, en_flat, f"{needle!r} missing from EN {relative}")
                self.assertIn(needle, ru_flat, f"{needle!r} missing from RU {relative}")
            self.assertIn("advisory", en_flat, f"EN {relative} must mark verify advisory")
            self.assertIn("рекоменд", ru_flat.lower(), f"RU {relative} must mark verify advisory")
            self.assertIn(
                "sync does not manage",
                en_flat.lower(),
                f"EN {relative} must state sync ownership boundary",
            )
            self.assertIn(
                "sync не управляет",
                ru_flat.lower(),
                f"RU {relative} must state sync ownership boundary",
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
            self.assertIn(needle, config, f"config archive guidance missing {needle!r}")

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
            self.assertIn(needle, example, f"example change missing verify needle {needle!r}")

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
            self.assertIn(needle, foundation_spec, f"foundation spec missing {needle!r}")

    def test_license_docs_match_generic_placeholders_and_pack_validation(self):
        pages = (
            "reference/config.md",
            "reference/license-policy.md",
            "how-to/manage-drift.md",
            "how-to/choose-license-policy.md",
        )
        en_needles = (
            "@@CONFIG:",
            "copyright_holder",
            "copyright_year",
            "spdx",
            "[license.policy]",
            "packs/licenses/license_policy.py",
            "pre-push",
            "full",
            "fail-closed",
            "not during sync",
            "does not validate",
            "four-digit",
            "non-scalar",
        )
        ru_needles = (
            "@@CONFIG:",
            "copyright_holder",
            "copyright_year",
            "spdx",
            "[license.policy]",
            "packs/licenses/license_policy.py",
            "pre-push",
            "full",
            "fail-closed",
            "не во время sync",
            "не валидирует",
            "четырёх",
            "нескаляр",
        )
        en_stale = (
            "non-empty single-line string",
            "non-empty four-digit",
            "fails validation before",
            "fails before writes and name",
            "invalid exception field",
            "missing key",
            "migration options",
            "migration choices",
            "malformed `[license.policy]`",
        )
        ru_stale = (
            "непустая однострочная строка",
            "строкой года из четырёх цифр",
            "валит валидацию до записи",
            "завершаются ошибкой до записи файлов и называют",
            "неверное поле исключения",
            "отсутствующий ключ",
            "варианты миграции",
            "некорректные переопределения/исключения",
        )
        for relative in pages:
            en_text = read(EN / relative)
            ru_text = read(RU / relative)
            self.assertEqual(
                fenced_blocks(en_text),
                fenced_blocks(ru_text),
                f"license docs fenced blocks differ for {relative}",
            )
            en_flat = flat(en_text)
            ru_flat = flat(ru_text)
            for needle in en_needles:
                self.assertIn(needle, en_flat, f"{needle!r} missing from EN {relative}")
            for needle in ru_needles:
                self.assertIn(needle, ru_flat, f"{needle!r} missing from RU {relative}")
            for stale in en_stale:
                self.assertNotIn(stale, en_flat, f"stale claim {stale!r} in EN {relative}")
            for stale in ru_stale:
                self.assertNotIn(stale, ru_flat, f"stale claim {stale!r} in RU {relative}")

    def test_license_pack_cli_and_base_source_docs_match_actual_behavior(self):
        usage = (
            "python3 .devbase/packs/licenses/license_policy.py licenses "
            "[--project DIR] [--policy PATH] [--format text|json]"
        )
        wrong_usage = "license_policy.py licenses [--project DIR] [--devbase DIR]"
        for relative in (
            "reference/cli.md",
            "reference/license-policy.md",
            "tutorials/getting-started.md",
        ):
            for locale in (EN, RU):
                text = flat(read(locale / relative))
                self.assertIn(usage, text, f"missing pack CLI usage in {locale}/{relative}")
                self.assertIn("--policy PATH", text)
                self.assertIn("license-policy.toml", text)
                self.assertNotIn(wrong_usage, text)
        for path in (
            EN / "reference" / "cli.md",
            EN / "reference" / "license-policy.md",
        ):
            self.assertIn("no `--devbase` option", flat(read(path)))
        for path in (
            RU / "reference" / "cli.md",
            RU / "reference" / "license-policy.md",
        ):
            self.assertIn("нет опции `--devbase`", flat(read(path)))

        manifest_en = flat(read(EN / "reference" / "manifest.md"))
        manifest_ru = flat(read(RU / "reference" / "manifest.md"))
        for text in (manifest_en, manifest_ru):
            for needle in (
                ".devbase/packs/licenses/",
                "license_policy.py",
                "license-policy.toml",
                "packs/licenses/LICENSE.tmpl",
                "LICENSE",
            ):
                self.assertIn(needle, text)
        self.assertIn("`license_policy.py` and `license-policy.toml`", manifest_en)
        self.assertIn("`license_policy.py` и `license-policy.toml`", manifest_ru)
        self.assertIn("renders the root `LICENSE`", manifest_en)
        self.assertIn("рендерит корневое управляемое назначение `LICENSE`", manifest_ru)
        self.assertNotIn("(`LICENSE.tmpl` and the standalone `license_policy.py` CLI)", manifest_en)
        self.assertNotIn("(`LICENSE.tmpl` и standalone CLI `license_policy.py`)", manifest_ru)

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
                self.assertIn(needle, en_text, f"{needle!r} missing from EN {relative}")
                self.assertIn(needle, ru_text, f"{needle!r} missing from RU {relative}")
            self.assertIn("unknown or unsupported", en_text.lower())
            self.assertIn("неизвестные или неподдерживаемые", ru_text.lower())
            self.assertIn("clean no-op state", en_text)
            self.assertIn("чистого no-op состояния", ru_text)
            self.assertIn("writes the updated managed files", en_text)
            self.assertIn("записывает", ru_text)
            self.assertIn("Pinned CI sync", en_text)
            self.assertIn("Закреплённый CI sync", ru_text)
            self.assertIn("manifest change", en_text)
            self.assertIn("изменение манифеста", ru_text)

        for locale in (EN, RU):
            for path in locale.rglob("*.md"):
                if path.name == "baseline.md":
                    continue
                text = flat(read(path))
                self.assertNotIn(wrong_usage, text, f"stale pack CLI usage in {path}")
                self.assertNotIn("older/unknown", text, f"stale schema wording in {path}")
                self.assertNotIn(
                    "более старые/неизвестные", text, f"stale schema wording in {path}"
                )

        for locale in (EN, RU):
            readme_text = read(locale / "README.md")
            for needle in (
                "schema_version = 3",
                "base_source",
                "base_fingerprint",
                "base_revision",
            ):
                self.assertIn(needle, readme_text, f"{needle!r} missing from {locale}/README.md")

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
            self.assertIn(needle, agents, f"{needle!r} missing from AGENTS.md")

    def test_base_source_docs_cover_manifest_and_ci_contract(self):
        manifest_en = read(EN / "reference" / "manifest.md")
        manifest_ru = read(RU / "reference" / "manifest.md")
        self.assertEqual(
            fenced_blocks(manifest_en),
            fenced_blocks(manifest_ru),
            "manifest fenced blocks must match exactly between locales",
        )
        manifest_localized_example = json.loads(
            find_block(manifest_en, "json", "schema_version", "base_source")
        )
        ru_manifest_example = json.loads(
            find_block(manifest_ru, "json", "schema_version", "base_source")
        )
        self.assertEqual(manifest_localized_example, ru_manifest_example)
        self.assertEqual(manifest_localized_example["schema_version"], 3)
        self.assertEqual(
            manifest_localized_example["base_source"],
            {
                "url": "https://github.com/kisev/devbase.git",
                "commit": "<full 40-char lowercase commit SHA>",
            },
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
            "never fetch",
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
            text = re.sub(r"\s+", " ", read(EN / relative))
            for needle in common_needles:
                self.assertIn(
                    needle,
                    text,
                    f"{needle!r} missing from base-source docs page {relative}",
                )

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
                self.assertIn(
                    needle,
                    ru_text,
                    f"{needle!r} missing from Russian base-source page {relative}",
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
            "never fetch",
        ):
            self.assertIn(needle, core_readme, f"{needle!r} missing from core profile README")

    def test_baseline_evidence_reflects_foundation_and_license_pack(self):
        for path in (EN / "reference" / "baseline.md", RU / "reference" / "baseline.md"):
            text = read(path)
            for needle in (
                "2026-12-19",
                "schema_version = 3",
                "base_source",
                "base_fingerprint",
                "base_revision",
                "7432acb4f2f3c49608a6f89a155008b19268dd170078958ea95f05e0cb15a838",
                "93d97c3694a3d638b9c27ad1e5ce896505b50a160cf34c2792a5cbb0e60d9e1e",
                "validate_base_source",
                "test_base_source_validation_rejects_moving_refs_and_non_public_urls",
                'source = "."',
                "STALE_BASE",
                "base fingerprint mismatch",
                "BASE_SOURCE_COMMIT",
                "base_source.commit mismatch",
                "OUTDATED .devbase/manifest.json",
                "unsupported schema_version",
                "manifest-only check",
                "--devbase",
                "CI sync requires an existing manifest",
                "test_ci_setup_contract_local_git_checkout_and_devbase_override",
                "detached checkout",
                "test_hooks_and_engine_do_not_fetch_base_source",
                "test_sync_writes_schema_v3_manifest_with_base_source",
                "test_loader_reads_legacy_v2_as_outdated_and_sync_upgrades",
                "test_unknown_manifest_schema_versions_fail_closed_naming_path_and_version",
                "test_tag_resolves_to_full_commit_and_manifest_stores_commit_only",
                "test_check_reports_fingerprint_mismatch_without_writes",
                "test_pinned_ci_check_sync_fail_closed_on_fingerprint_mismatch_before_writes",
                "test_pinned_checkout_commit_mismatch_fails_closed_even_with_matching_fingerprint",
                "test_pinned_ci_sync_clean_state_is_noop_success",
                "test_pinned_ci_sync_fails_closed_on_drift_without_writes",
                "test_manifest_with_moving_ref_or_token_url_fails_closed_before_writes",
                "test_legacy_v2_manifest_fails_closed_for_pinned_ci_sync",
                "test_local_explicit_sync_updates_fingerprint_and_source_commit",
                "test_local_self_hosted_source_dot_content_fingerprint_semantics",
                "test_offline_manifest_only_check_is_rejected",
                "tests/test_base_source.py",
                "tests/test_pack_license.py",
                "license-policy",
                "core.license",
                "core.license-policy",
                "dev:check-core-license-policy",
                'trivy = "0.77.0"',
                "Apache-2.0",
                "aqua:aquasecurity/trivy",
                "python3 .devbase/devbase.py check --project .",
                "task dev:sync -- --dry-run",
                "task dev:check",
                "task dev:check-core-license-policy",
                "lefthook validate",
                "ryl check .",
                "ryl format --check .",
                "aqua:owenlamont/ryl",
                "0.30.1",
                "tombi lint --offline .",
                "tombi format --check --offline .",
                "markdownlint-cli2",
                "mdformat --check",
                "ruff check .",
                "ruff format --check .",
                "ty check .",
                "python3 -m unittest discover -s tests -p 'test_*.py'",
                "openspec validate --all",
                "git diff --cached --check",
                "task fast",
                "task pre-push",
                "task full",
                "task dev:measure",
                "`task fast` | 0 |",
                "`task pre-push` | 0 |",
                "`task full` | 0 |",
                "`task dev:measure` | 0 |",
                "test_*.py' -q` | 0 |",
                "Ran 145 tests in 54.404s",
                "Ran 25 tests in 4.442s",
                "Ran 17 tests in 8.113s",
                "Ran 25 tests in 10.748s",
                "115 files already formatted",
                "0 issues in 91 files",
                "Totals: 6 passed, 0 failed (6 items)",
                "spec/gates",
                "spec/governance",
                "spec/licenses",
                "spec/planning-rules",
                "spec/profiles",
                "spec/sync",
                "long-requirement WARNINGs",
                "openspec/specs/governance/spec.md",
                "openspec/changes/archive/2026-12-19-devbase-foundation",
                "openspec/changes/archive/2026-12-19-license-policy",
                "openspec/changes/archive/2026-12-19-base-source",
                "`--policy`",
                "tests.test_templates_hooks",
                "ALLOWED npm:mit-lib@1.0.0 MIT tier=allow",
                "DENIED npm:gpl-lib@2.0.0 GPL-3.0-only tier=deny-strong",
                "DENIED npm:mpl-lib@3.0.0 MPL-2.0 tier=deny-weak",
                "UNKNOWN npm:unknown-lib@4.0.0 UNKNOWN tier=unknown",
                "node-project-allow-deny",
                "EXCEPTION npm:gpl-lib@2.0.0 GPL-3.0-only tier=exception",
                "node-compound-exception",
                "EXCEPTION npm:compound-lib@1.0.0 MIT AND GPL-3.0-only tier=exception",
                "ALLOWED pypi:apache-demo@2.0.0 Apache-2.0 tier=allow",
                "ALLOWED pypi:demo@1.0.0 MIT tier=allow",
                "DENIED pypi:gpl-demo@1.0.0 GPL-3.0-only tier=deny-strong",
                "UNKNOWN pypi:unknown-demo@1.0.0 UNKNOWN tier=unknown",
                "python-env-union",
                "DENIED pypi:extra-gpl@1.0.0 GPL-3.0-only tier=deny-strong",
                "UNKNOWN pypi:extra-unknown@1.0.0 UNKNOWN tier=unknown",
                "python-env-missing",
                "run `uv sync` to install Python dependencies before the license check",
                "ALLOWED cargo:demo@1.0.0 MIT OR Apache-2.0 tier=allow selected=MIT",
                "ALLOWED cargo:demo@1.0.0 MIT tier=allow",
                "DENIED cargo:demo@1.0.0 GPL-3.0-only tier=deny-strong",
                "run `cargo fetch --locked` to populate the local crate cache",
                "unsupported dependency manifest: bun.lock; license policy cannot verify this ecosystem yet",
                "unsupported dependency manifest: bun.lockb; license policy cannot verify this ecosystem yet",
                "unsupported dependency manifest: package.json; license policy cannot verify this ecosystem yet",
                "OK no dependency manifests found",
                "go-unknown",
                "UNKNOWN golang:example.invalid/demo@v1.0.0 UNKNOWN tier=unknown",
                "empty-inventory-shrinkwrap",
                "dependency inventory is empty for manifest: npm-shrinkwrap.json; license policy cannot verify dependencies",
                '"inventory_manifests": ["npm-shrinkwrap.json"]',
                "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
                "packs/licenses/",
                "`pre-commit`",
            ):
                self.assertIn(needle, text, f"{needle!r} missing from {path.relative_to(ROOT)}")
            self.assertNotIn('spdx = "MIT"', text)
            self.assertNotIn("python3 .devbase/devbase.py licenses", text)
            self.assertNotIn("licenses --devbase", text)
            self.assertNotIn("declares-no-inventory", text)
            self.assertNotIn("1ddd0cc3", text)
            self.assertNotIn("schema_version = 2", text)
            self.assertNotIn("Ran 134 tests", text)
            self.assertNotIn("49.886s", text)
            self.assertNotIn("21 tests OK", text)
            self.assertNotIn("15 tests OK", text)
            self.assertNotIn("22 tests OK", text)
            self.assertNotIn("21 тест", text)
            self.assertNotIn("15 тестов", text)
            self.assertNotIn("22 теста", text)
            self.assertNotIn("110 files already formatted", text)
            self.assertNotIn("109 files already formatted", text)
            self.assertNotIn("3 passed, 0 failed", text)
            self.assertNotIn("change/base-source", text)
            self.assertNotIn("change/devbase-foundation", text)
            self.assertNotIn("change/license-policy", text)
            self.assertNotIn("INFO notes", text)
            self.assertNotIn("INFO-замет", text)
            self.assertNotIn("cannot archive until foundation specs exist", text)
            self.assertNotIn("MODIFIED deltas", text)
            self.assertNotIn("MODIFIED-дельт", text)
            self.assertNotIn("devbase-foundation/specs/governance/spec.md", text)
            self.assertNotIn("in 85 files", text)
            self.assertNotIn("51.787s", text)
            self.assertNotIn("4.418s", text)
            self.assertNotIn("7.805s", text)
            self.assertNotIn("10.174s", text)
            self.assertNotIn("licenses/spec.md", text)
            self.assertNotIn("staged-manifest `license-policy`", text)
            self.assertNotIn("Bun is supported", text)
            self.assertNotIn("bun.lock is supported", text)
            self.assertNotIn("FAILED (failures=", text)
            self.assertNotIn("| 201 |", text)
            self.assertNotIn("exit `201`", text)
            self.assertNotIn("test_profile_isolation", text)
            self.assertNotIn("test_all_profiles_render_deterministically", text)
            self.assertNotIn("currently fail", text)
            self.assertNotIn("failing run", text)
            self.assertNotIn("сейчас падают", text)
            self.assertNotIn("6 failures", text)
            self.assertNotIn("6 падениями", text)
            self.assertNotIn("6 ошибками", text)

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
            "core.license",
            "core.license-policy",
            "packs/licenses/",
            "license_policy.py",
            "packs/licenses/license_policy.py licenses --project .",
            "pre-push",
            "fast",
        ):
            self.assertIn(needle.lower(), agents.lower(), f"{needle!r} missing from AGENTS.md")
        self.assertIn('ty = "1.5.0"', agents)
        self.assertNotIn("mypy", agents.lower())
        for removed in (
            "typescript",
            "ci.actionlint",
            "ci.zizmor",
            "core.secrets",
            "core.vulnerabilities",
            "tauri",
            "lgpl",
            "noassertion",
            "scripts/bootstrap.py",
            "skills/devbase",
        ):
            self.assertNotIn(
                removed, agents.lower(), f"removed expansion needle {removed} in AGENTS"
            )
        self.assertIn("stay unsupported fail-closed", agents.lower())
        self.assertNotIn("docs/adoption.md", agents)
        self.assertNotIn("docs/baseline.md", agents)
        self.assertNotIn("docs/governance.md", agents)
        self.assertIn("docs/en/explanation/governance.md", agents)
        self.assertIn("docs/ru/explanation/governance.md", agents)
        self._assert_local_links_resolve(AGENTS)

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
                self.assertIsNone(
                    match,
                    f"possible secret material ({name}) found in {path.relative_to(ROOT)}",
                )


class DocumentedExampleTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), f"missing DevBase script: {SCRIPT.relative_to(ROOT)}")
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-docs-")
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.base = base
        self.project = base / "project"
        self.project.mkdir()
        self.devbases = ROOT

        # Build the fixture from the runnable blocks in the localized getting-started tutorial.
        tutorial = read(GETTING_STARTED)
        self.config_toml = find_block(
            tutorial, "toml", "[devbase]", "profiles =", "source =", "extensions =", "overrides"
        )
        self.gates_toml = find_block(
            tutorial, "toml", "required =", "fast =", "pre-push =", "full =", "profile_checks"
        )
        self.taskfile_yml = find_block(
            tutorial, "yaml", "includes:", "flatten: true", ".devbase/taskfile.yml"
        )
        self.lefthook_yml = find_block(tutorial, "yaml", "extends:", ".devbase/lefthook.yml")

        (self.project / ".devbase").mkdir()
        (self.project / "src").mkdir()
        (self.project / ".devbase" / "config.toml").write_text(self.config_toml, encoding="utf-8")
        (self.project / ".devbase" / "gates.toml").write_text(self.gates_toml, encoding="utf-8")
        (self.project / "taskfile.yml").write_text(self.taskfile_yml, encoding="utf-8")
        (self.project / "lefthook.yml").write_text(self.lefthook_yml, encoding="utf-8")
        for relative, content in PROJECT_OWNED_FILES.items():
            path = self.project / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

        # Make "../devbase" relative source resolve to the real local DevBase checkout without any network.
        os.symlink(self.devbases, base / "devbase")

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
            self.assertEqual(
                result.returncode, 0, f"command failed: {' '.join(command)}\n{combined}"
            )
        else:
            self.assertNotEqual(
                result.returncode,
                0,
                f"command unexpectedly succeeded: {' '.join(command)}\n{combined}",
            )
        self.assertFalse(
            self.network_marker.exists(),
            f"network access attempted during {' '.join(command)}: "
            + (
                self.network_marker.read_text(encoding="utf-8")
                if self.network_marker.exists()
                else ""
            ),
        )
        return result

    def run_source_cli(self, *args, expect=0):
        # Documented first sync path from a consuming project; source resolves ../devbase without --devbase.
        command = [sys.executable, "../devbase/scripts/devbase.py", *args, "--project", "."]
        return self.run_command(command, expect=expect)

    def run_project_cli(self, *args, expect=0):
        # Documented post-sync CLI path inside a consuming project.
        self.assertTrue(
            (self.project / ".devbase" / "devbase.py").is_file(),
            "synced .devbase/devbase.py is missing",
        )
        command = [sys.executable, ".devbase/devbase.py", *args, "--project", "."]
        return self.run_command(command, expect=expect)

    def run_pack_cli(self, *args, expect=0):
        pack = self.project / ".devbase" / "packs" / "licenses" / "license_policy.py"
        self.assertTrue(pack.is_file(), "synced license pack CLI is missing")
        command = [sys.executable, str(pack), *args, "--project", "."]
        return self.run_command(command, expect=expect)

    def run_task(self, *args, expect=0):
        command = ["task", *args]
        return self.run_command(command, expect=expect)

    def assert_project_owned_untouched(self, expected_snapshot):
        for relative, content in expected_snapshot.items():
            if relative in {
                ".devbase/config.toml",
                ".devbase/gates.toml",
                "taskfile.yml",
                "lefthook.yml",
                *PROJECT_OWNED_FILES.keys(),
            }:
                path = self.project / relative
                self.assertTrue(path.is_file(), f"project-owned file disappeared: {relative}")
                self.assertEqual(
                    path.read_text(encoding="utf-8"),
                    content,
                    f"project-owned file changed: {relative}",
                )

    def _gates_data(self):
        return tomllib.loads((self.project / ".devbase" / "gates.toml").read_text(encoding="utf-8"))

    def assert_manifest_base_source(self, manifest, source_root=None):
        self.assertEqual(manifest.get("schema_version"), 3)
        base_source = manifest.get("base_source")
        self.assertIsInstance(
            base_source, dict, f"manifest base_source must be an object: {manifest}"
        )
        self.assertEqual(set(base_source), {"url", "commit"})
        self.assertEqual(base_source["url"], "https://github.com/kisev/devbase.git")
        self.assertRegex(base_source["commit"], r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
        if source_root is not None:
            head = subprocess.run(
                ["git", "-C", str(source_root), "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(head.returncode, 0, head.stderr)
            self.assertEqual(base_source["commit"], head.stdout.strip())

    def test_documented_sync_check_measure_flow(self):
        expected_owned = {
            ".devbase/config.toml": self.config_toml,
            ".devbase/gates.toml": self.gates_toml,
            "taskfile.yml": self.taskfile_yml,
            "lefthook.yml": self.lefthook_yml,
            **PROJECT_OWNED_FILES,
        }

        bootstrap = self.run_source_cli("sync")

        manifest_path = self.project / ".devbase" / "manifest.json"
        self.assertTrue(manifest_path.is_file(), "manifest .devbase/manifest.json was not created")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assert_manifest_base_source(manifest, ROOT)
        self.assertTrue(
            str(manifest.get("base_fingerprint", "")).strip(),
            "manifest base_fingerprint must be non-empty",
        )
        self.assertRegex(manifest["base_fingerprint"], r"^[0-9a-f]{64}$")
        self.assertIn("base_revision", manifest)
        self.assertTrue(
            str(manifest["base_revision"]).strip(), "manifest base_revision must be non-empty"
        )
        self.assertEqual(manifest.get("profiles"), ["core"])
        self.assertEqual(set(manifest.get("components", [])), EXPECTED_COMPONENTS)

        self.assertTrue((self.project / ".devbase" / "taskfile.yml").is_file())
        self.assertTrue((self.project / ".devbase" / "lefthook.yml").is_file())

        destinations = manifest_destinations(manifest)
        self.assertGreaterEqual(
            len(destinations), 2, f"manifest records too few managed destinations: {manifest}"
        )
        for destination in destinations:
            path = self.project / destination
            self.assertTrue(path.is_file(), f"managed file from manifest is missing: {destination}")
        self.assertIn(".devbase/taskfile.yml", destinations)
        self.assertIn(".devbase/lefthook.yml", destinations)
        self.assertIn(".editorconfig", destinations)
        self.assertIn(".devbase/packs/licenses/license_policy.py", destinations)
        self.assertIn(".devbase/packs/licenses/license-policy.toml", destinations)
        self.assertIn("LICENSE", destinations)
        license_text = (self.project / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 Example Organization", license_text)
        self.assertIn(".ryl.toml", destinations)
        self.assertNotIn(".yamllint.yml", destinations)
        self.assertFalse((self.project / ".yamllint.yml").exists())
        self.assertIn("tombi.toml", destinations)
        self.assertIn(".markdownlint-cli2.jsonc", destinations)
        self.assertIn(".mdformat.toml", destinations)
        self.assertIn("ruff.toml", destinations)
        self.assertIn("ty.toml", destinations)
        self.assertNotIn(".shellcheckrc", destinations)
        self.assertFalse((self.project / ".shellcheckrc").exists())
        self.assertNotIn(".markdownlint.json", destinations)
        self.assertFalse((self.project / ".markdownlint.json").exists())
        ty_config_text = (self.project / "ty.toml").read_text(encoding="utf-8")
        self.assertIn(".devbase", ty_config_text)
        self.assertIn("3.12", ty_config_text)
        self.assertTrue(bootstrap.stdout.strip() or bootstrap.stderr.strip())

        # Sync generates dev:check-<profile>-<id> tasks for every selected component check only.
        taskfile_text = (self.project / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
        gates = self._gates_data()
        profile_checks = gates.get("profile_checks", {})
        self.assertEqual(profile_checks, EXPECTED_PROFILE_CHECKS)
        for mapped in EXPECTED_PROFILE_CHECKS.values():
            if mapped.startswith("dev:check-"):
                self.assertIn(
                    f"  {mapped}:\n", taskfile_text, f"generated task missing after sync: {mapped}"
                )
        self.assertIn(
            "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
            taskfile_text,
        )
        self.assertNotIn("python3 .devbase/devbase.py licenses", taskfile_text)
        for removed_command in ("gitleaks dir .", "trivy fs --scanners vuln"):
            self.assertNotIn(removed_command, taskfile_text)
        self.assertNotIn("dev:check-shell-", taskfile_text)
        self.assertIn("ryl check .", taskfile_text)
        self.assertIn("ryl format --check .", taskfile_text)
        self.assertNotIn("yamllint", taskfile_text)
        self.assertIn("ruff check .", taskfile_text)
        self.assertIn("ty check .", taskfile_text)
        self.assertNotIn("dev:check-python-mypy", taskfile_text)
        self.assertNotIn("dev:check-core-secrets", taskfile_text)
        self.assertNotIn("dev:check-core-vulnerabilities", taskfile_text)
        self.assertNotIn("dev:check-ci-", taskfile_text)
        lefthook_text = (self.project / ".devbase" / "lefthook.yml").read_text(encoding="utf-8")
        self.assertNotIn("name: license-policy", lefthook_text)
        self.assertNotIn("devbase.py licenses", lefthook_text)
        self.assertIn("secret-scan", lefthook_text)
        self.assertIn("gitleaks protect --staged --redact --no-banner", lefthook_text)
        self.assertIn("ryl", lefthook_text)
        self.assertNotIn("yamllint", lefthook_text)
        self.assertNotIn("shellcheck", lefthook_text)
        self.assertNotIn("shfmt", lefthook_text)
        self.assertNotIn("oxlint", lefthook_text)

        # Project-owned files stay untouched across every documented command.
        self.assert_project_owned_untouched(expected_owned)
        synced_bytes = tree_snapshot(self.project)

        # Documented dry-run writes nothing, both through Task argument forwarding and the synced CLI.
        dry_run = self.run_task("dev:sync", "--", "--dry-run")
        self.assertTrue(dry_run.stdout.strip() or dry_run.stderr.strip())
        after_dry_run = tree_snapshot(self.project)
        self.assertEqual(
            after_dry_run, synced_bytes, "task dev:sync -- --dry-run modified the project tree"
        )

        cli_dry_run = self.run_project_cli("sync", "--dry-run")
        self.assertTrue(cli_dry_run.stdout.strip() or cli_dry_run.stderr.strip())
        self.assertEqual(
            tree_snapshot(self.project),
            synced_bytes,
            ".devbase/devbase.py sync --dry-run modified the project tree",
        )

        # Repeated sync is a no-op.
        repeated = self.run_task("dev:sync")
        self.assertIn("No changes", repeated.stdout)
        self.assertEqual(tree_snapshot(self.project), synced_bytes, "repeated sync changed files")

        check = self.run_project_cli("check")
        self.assertEqual(tree_snapshot(self.project), synced_bytes, "check changed files")
        self.assertIn("OK", check.stdout)
        self.assertNotIn("STALE_BASE", check.stdout + check.stderr)
        self.assert_project_owned_untouched(expected_owned)

        task_check = self.run_task("dev:check")
        self.assertEqual(tree_snapshot(self.project), synced_bytes, "task dev:check changed files")
        self.assertTrue(task_check.stdout.strip() or task_check.stderr.strip())

        license_check = self.run_pack_cli("licenses")
        self.assertEqual(tree_snapshot(self.project), synced_bytes, "licenses changed files")
        self.assertIn("OK no dependency manifests found", license_check.stdout)
        license_json = self.run_pack_cli("licenses", "--format", "json")
        self.assertEqual(
            json.loads(license_json.stdout),
            {"schema_version": 1, "ok": True, "no_manifest": True, "findings": []},
        )
        task_license = self.run_task("dev:check-core-license-policy")
        self.assertEqual(
            tree_snapshot(self.project), synced_bytes, "license policy task changed files"
        )
        self.assertIn("OK no dependency manifests found", task_license.stdout)

        measure = self.run_project_cli("measure")
        self.assertEqual(tree_snapshot(self.project), synced_bytes, "measure changed files")
        try:
            measured = json.loads(measure.stdout)
        except json.JSONDecodeError as exc:
            self.fail(
                f"measure did not emit JSON: {exc}\nSTDOUT:\n{measure.stdout}\nSTDERR:\n{measure.stderr}"
            )
        self.assertTrue(measured, "measure JSON is empty")
        self.assertIn("fast", measure.stdout)
        self.assertIn("full", measure.stdout)
        for tier in measured.get("tiers", []):
            for task in tier.get("tasks", []):
                self.assertEqual(
                    task.get("exit_code"),
                    0,
                    f"measured task failed: {task}\nSTDOUT:\n{measure.stdout}\nSTDERR:\n{measure.stderr}",
                )

        # Gate mapping from the documented fixture is valid through the synced CLI.
        valid_gates = self.run_project_cli("gates")
        self.assertTrue(valid_gates.stdout.strip() or valid_gates.stderr.strip())
        self.assert_project_owned_untouched(expected_owned)

    def test_documented_drift_and_local_edit_resolution(self):
        self.run_source_cli("sync")
        manifest = json.loads(
            (self.project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        destinations = manifest_destinations(manifest)
        self.assertTrue(destinations, f"manifest has no destinations: {manifest}")
        # Pick a managed profile config outside .devbase/ so Task and .devbase/devbase.py stay runnable.
        candidates = [
            destination for destination in destinations if not destination.startswith(".devbase/")
        ]
        self.assertTrue(candidates, f"manifest has no profile config destinations: {manifest}")
        target = self.project / candidates[0]
        original_target = target.read_bytes()
        before = tree_snapshot(self.project)

        # Hand edit a managed file: check reports drift, exits non-zero and changes nothing.
        target.write_text("# local manual edit\n", encoding="utf-8")
        drifted = tree_snapshot(self.project)
        check = self.run_project_cli("check", expect=1)
        combined = (check.stdout + "\n" + check.stderr).lower()
        self.assertIn(str(target.relative_to(self.project)).lower(), combined)
        self.assertEqual(tree_snapshot(self.project), drifted, "check modified drifted files")

        # Sync refuses to clobber the local edit without explicit resolution.
        refused = self.run_project_cli("sync", expect=1)
        refused_output = (refused.stdout + "\n" + refused.stderr).lower()
        self.assertIn(str(target.relative_to(self.project)).lower(), refused_output)
        self.assertEqual(target.read_text(encoding="utf-8"), "# local manual edit\n")

        # Explicit resolution overwrites only the conflicting managed file and restores a clean tree.
        self.run_task("dev:sync", "--", "--resolve", "overwrite")
        self.assertEqual(target.read_bytes(), original_target)
        self.run_project_cli("check")
        after = tree_snapshot(self.project)
        for relative, value in before.items():
            if relative in PROJECT_OWNED_FILES or relative in {
                ".devbase/config.toml",
                ".devbase/gates.toml",
                "taskfile.yml",
                "lefthook.yml",
            }:
                self.assertEqual(after[relative], value, f"project-owned file changed: {relative}")

    def test_existing_license_conflict_and_exclusion_migration(self):
        custom_license = "Existing project license\n"
        (self.project / "LICENSE").write_text(custom_license, encoding="utf-8")
        conflict = self.run_source_cli("sync", expect=1)
        combined = (conflict.stdout + "\n" + conflict.stderr).lower()
        self.assertIn("conflict license", combined)
        self.assertEqual((self.project / "LICENSE").read_text(encoding="utf-8"), custom_license)

        excluded_config = self.config_toml.replace(
            "exclude_components = []", 'exclude_components = ["core.license"]'
        )
        self.assertNotEqual(excluded_config, self.config_toml)
        (self.project / ".devbase" / "config.toml").write_text(excluded_config, encoding="utf-8")
        self.run_source_cli("sync")
        manifest = json.loads(
            (self.project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("core.license", manifest.get("components", []))
        self.assertNotIn("LICENSE", manifest_destinations(manifest))
        self.assertEqual((self.project / "LICENSE").read_text(encoding="utf-8"), custom_license)

        (self.project / ".devbase" / "config.toml").write_text(self.config_toml, encoding="utf-8")
        self.run_task("dev:sync", "--", "--resolve", "overwrite")
        license_text = (self.project / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 Example Organization", license_text)
        manifest = json.loads(
            (self.project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertIn("core.license", manifest.get("components", []))
        self.assertIn("LICENSE", manifest_destinations(manifest))
        self.run_project_cli("check")

    def test_tool_version_drift_is_a_nonfatal_warning(self):
        self.run_source_cli("sync")
        mise = self.project / "mise.toml"
        original = mise.read_text(encoding="utf-8")
        drifted_mise = original.replace(
            '"aqua:owenlamont/ryl" = "0.30.1"', '"aqua:owenlamont/ryl" = "0.0.1"'
        )
        self.assertNotEqual(original, drifted_mise)
        mise.write_text(drifted_mise, encoding="utf-8")
        before = tree_snapshot(self.project)

        check = self.run_project_cli("check", expect=0)
        combined = (check.stdout + "\n" + check.stderr).lower()
        self.assertIn("aqua:owenlamont/ryl", combined)
        self.assertIn("0.0.1", combined)
        self.assertIn("0.30.1", combined)
        self.assertIn("tool_drift", combined)
        self.assertEqual(
            tree_snapshot(self.project), before, "tool drift check rewrote project files"
        )
        self.assertEqual(mise.read_text(encoding="utf-8"), drifted_mise)

    def test_git_revision_difference_alone_is_not_stale(self):
        self.run_source_cli("sync")
        manifest_path = self.project / ".devbase" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        fingerprint = manifest["base_fingerprint"]
        current_revision = manifest["base_revision"]
        other_revision = "0" * 40 if current_revision != "0" * 40 else "1" * 40
        manifest["base_revision"] = other_revision
        manifest_path.write_text(
            json.dumps(manifest, sort_keys=True, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        before = tree_snapshot(self.project)

        # A different diagnostic git HEAD alone is not a stale base content fingerprint.
        check = self.run_project_cli("check", expect=0)
        combined = check.stdout + "\n" + check.stderr
        self.assertNotIn("STALE_BASE", combined)
        self.assertEqual(tree_snapshot(self.project), before, "check rewrote project files")

        # Sync stays a no-op with unchanged content and preserves the diagnostic revision.
        sync = self.run_project_cli("sync")
        self.assertIn("No changes", sync.stdout)
        updated = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(updated["base_fingerprint"], fingerprint)
        self.assertEqual(updated["base_revision"], other_revision)
        self.assertEqual(updated["base_source"], manifest["base_source"])
        self.assertEqual(tree_snapshot(self.project), before, "no-op sync changed files")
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
        self.assertIn("STALE_BASE", combined)
        self.assertIn(stale, combined)
        self.assertIn(current, combined)
        self.assertEqual(
            tree_snapshot(self.project), before, "stale base check rewrote project files"
        )

        # Updating the base content fingerprint requires an explicit sync with a reviewable manifest diff.
        sync = self.run_project_cli("sync")
        self.assertIn(".devbase/manifest.json", sync.stdout)
        updated = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(updated["base_fingerprint"], current)
        self.run_project_cli("check")

    def test_dirty_source_content_changes_fingerprint_and_requires_sync(self):
        source_copy = self.base / "devbase-source"
        for relative in ("scripts", "stacks", "templates", "core", "packs"):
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
            ["git", "-C", str(source_copy), "commit", "-qm", "fixture base"],
            check=True,
        )
        config_path = self.project / ".devbase" / "config.toml"
        config_path.write_text(
            config_path.read_text(encoding="utf-8").replace(
                'source = "../devbase"', f'source = "{source_copy.as_posix()}"'
            ),
            encoding="utf-8",
        )

        def run_with_copy(*args, expect=0):
            command = [
                sys.executable,
                str(SCRIPT),
                *args,
                "--project",
                ".",
            ]
            return self.run_command(command, expect=expect)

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
        self.assertIn("STALE_BASE", combined)
        self.assertIn(original_fingerprint, combined)
        changed_fingerprint = re.search(r"STALE_BASE recorded \S+ current ([0-9a-f]{64})", combined)
        self.assertIsNotNone(changed_fingerprint, combined)
        assert changed_fingerprint is not None
        self.assertNotEqual(changed_fingerprint.group(1), original_fingerprint)
        self.assertEqual(tree_snapshot(self.project), before, "stale check rewrote project files")

        dry_run = run_with_copy("sync", "--dry-run")
        self.assertIn("UPDATE .ryl.toml", dry_run.stdout)
        sync = run_with_copy("sync")
        self.assertIn(".devbase/manifest.json", sync.stdout)
        run_with_copy("check", expect=0)
        updated = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(updated["base_fingerprint"], changed_fingerprint.group(1))

        # Changing selected profile check contracts, tool metadata or license pack inputs requires explicit sync.
        for relative in (
            "stacks/python/checks.toml",
            "core/tools.toml",
            "packs/licenses/license-policy.toml",
        ):
            target = source_copy / relative
            target.write_text(
                target.read_text(encoding="utf-8") + "\n# changed metadata\n", encoding="utf-8"
            )
        metadata_check = run_with_copy("check", expect=1)
        self.assertIn("STALE_BASE", metadata_check.stdout + metadata_check.stderr)
        run_with_copy("sync")
        run_with_copy("check", expect=0)

    def test_invalid_gate_mapping_missing_profile_check_names_it(self):
        self.run_source_cli("sync")
        gates = self.project / ".devbase" / "gates.toml"
        original = gates.read_text(encoding="utf-8")
        missing_line = '"docs.ryl-check" = "dev:check-docs-ryl-check"\n'
        self.assertIn(missing_line, original)
        gates.write_text(original.replace(missing_line, ""), encoding="utf-8")

        result = self.run_project_cli("gates", expect=1)
        combined = (result.stdout + "\n" + result.stderr).lower()
        self.assertIn("docs.ryl-check", combined)
        self.assertIn("profile check", combined)

        license_line = '"core.license-policy" = "dev:check-core-license-policy"\n'
        self.assertIn(license_line, original)
        gates.write_text(original.replace(license_line, ""), encoding="utf-8")
        result = self.run_project_cli("gates", expect=1)
        combined = (result.stdout + "\n" + result.stderr).lower()
        self.assertIn("core.license-policy", combined)
        self.assertIn("profile check", combined)

        # A mapped profile task that does not appear in full is rejected and names the profile check.
        missing_task = '  "dev:check-python-ty",\n'
        self.assertIn(missing_task, original)
        head, full_start = original.split("full = [", 1)
        full_body, profile_start = full_start.split("]\n\n[profile_checks]", 1)
        self.assertIn(missing_task, full_body)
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
        self.assertIn("python.ty", combined)
        self.assertIn("dev:check-python-ty", combined)
        self.assertIn("full", combined)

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
                  "lefthook-validate",
                  "dev:check-core-license-policy",
                  "dev:check-docs-ryl-check",
                  "dev:check-docs-ryl-format",
                ]

                fast = [
                  "devbase-check",
                  "lefthook-validate",
                  "dev:check-docs-ryl-check",
                  "dev:check-docs-ryl-format",
                ]

                pre-push = [
                  "devbase-check",
                  "lefthook-validate",
                  "dev:check-core-license-policy",
                  "dev:check-docs-ryl-check",
                  "dev:check-docs-ryl-format",
                ]

                full = [
                  "devbase-check",
                  "lefthook-validate",
                  "dev:check-core-license-policy",
                  "dev:check-docs-ryl-check",
                  "dev:check-docs-ryl-format",
                ]

                [profile_checks]
                "core.sync-check" = "devbase-check"
                "core.lefthook-validate" = "lefthook-validate"
                "core.license-policy" = "dev:check-core-license-policy"
                "docs.ryl-check" = "dev:check-docs-ryl-check"
                "docs.ryl-format" = "dev:check-docs-ryl-format"
                """
            ).strip()
            + "\n",
            encoding="utf-8",
        )
        result = subprocess.run(
            [sys.executable, "../devbase/scripts/devbase.py", "sync", "--project", "."],
            cwd=single,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"single-component sync failed\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}",
        )
        self.assertFalse(self.network_marker.exists(), "network access attempted during sync")

        manifest = json.loads((single / ".devbase" / "manifest.json").read_text(encoding="utf-8"))
        self.assert_manifest_base_source(manifest, ROOT)
        self.assertEqual(
            set(manifest.get("components", [])),
            {
                "core.sync",
                "core.taskfile",
                "core.lefthook",
                "core.editorconfig",
                "core.license",
                "core.license-policy",
                "docs.ryl",
            },
        )
        destinations = manifest_destinations(manifest)
        self.assertIn("LICENSE", destinations)
        self.assertIn(".ryl.toml", destinations)
        self.assertIn(".devbase/packs/licenses/license_policy.py", destinations)
        self.assertIn(".devbase/packs/licenses/license-policy.toml", destinations)
        license_text = (single / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 Example Organization", license_text)
        for absent in (
            "tombi.toml",
            ".markdownlint-cli2.jsonc",
            ".mdformat.toml",
            "ruff.toml",
            "ty.toml",
            ".shellcheckrc",
        ):
            self.assertNotIn(absent, destinations)
            self.assertFalse((single / absent).exists(), f"unselected artifact leaked: {absent}")
        taskfile_text = (single / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
        self.assertIn("  dev:check-core-license-policy:\n", taskfile_text)
        self.assertIn("  dev:check-docs-ryl-check:\n", taskfile_text)
        self.assertIn("  dev:check-docs-ryl-format:\n", taskfile_text)
        self.assertIn(
            "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
            taskfile_text,
        )
        self.assertNotIn("python3 .devbase/devbase.py licenses", taskfile_text)
        for absent_task in (
            "dev:check-core-secrets",
            "dev:check-core-vulnerabilities",
            "dev:check-docs-tombi",
            "dev:check-docs-markdownlint",
            "dev:check-docs-mdformat",
            "dev:check-python-",
            "dev:check-shell-",
        ):
            self.assertNotIn(absent_task, taskfile_text)
        lefthook_text = (single / ".devbase" / "lefthook.yml").read_text(encoding="utf-8")
        self.assertNotIn("name: license-policy", lefthook_text)
        self.assertNotIn("devbase.py licenses", lefthook_text)
        self.assertIn("ryl", lefthook_text)
        self.assertNotIn("yamllint", lefthook_text)
        for absent_job in ("tombi", "markdownlint", "mdformat", "ruff", "ty check"):
            self.assertNotIn(absent_job, lefthook_text)

    def test_fixture_source_files_contain_no_secret_material(self):
        for relative, content in PROJECT_OWNED_FILES.items():
            for name, pattern in SECRET_PATTERNS:
                self.assertIsNone(
                    pattern.search(content), f"possible secret ({name}) in fixture {relative}"
                )
        for content in (
            self.config_toml if hasattr(self, "config_toml") else "",
            self.gates_toml if hasattr(self, "gates_toml") else "",
            self.taskfile_yml if hasattr(self, "taskfile_yml") else "",
        ):
            for name, pattern in SECRET_PATTERNS:
                self.assertIsNone(
                    pattern.search(content), f"possible secret ({name}) in documented fixture block"
                )


if __name__ == "__main__":
    unittest.main()
