"""Executable documentation, localization and current contract regressions."""

import hashlib
import os
import re
import shlex
import textwrap
from pathlib import Path

import pytest

from tests.test_remote_includes import GitConsumerFixture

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

SECRET_PATTERNS = [
    ("aws_access_key", re.compile("AKIA" + r"[0-9A-Z]{16}")),
    ("github_token", re.compile("gh" + "[pousr]_" + r"[A-Za-z0-9]{20,}")),
    ("gitlab_token", re.compile("glpat" + "-" + r"[A-Za-z0-9_-]{20,}")),
    ("openai_style_key", re.compile("sk" + "-" + r"[A-Za-z0-9]{20,}")),
    ("slack_token", re.compile("xox" + "[baprs]" + "-" + r"[A-Za-z0-9-]{10,}")),
    ("npm_token", re.compile("npm" + "_" + r"[A-Za-z0-9]{20,}")),
    ("private_key", re.compile("-----BEGIN " + r"[A-Z ]*PRIVATE KEY-----")),
]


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


class TestDocumentationContent:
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

    def test_root_readme_is_a_short_localized_entrypoint(self):
        text = read(README)
        assert len(text.splitlines()) <= 60
        for name in ("docs/en/README.md", "docs/ru/README.md", "docs/README.md", "taskfile.yml"):
            assert name in text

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

    @pytest.mark.parametrize("locale", [EN, RU])
    def test_current_contracts(self, locale):
        pages = {name: read(locale / name) for name in LOCALIZED_PAGES}
        for name, tokens in {
            "tutorials/getting-started.md": [
                "DEVBASE_COMMIT",
                "DEVBASE_TASKFILE_SHA256",
                "DEVBASE_REPO",
                "DEVBASE_PRESETS: []",
                "core.gates",
                "dev:setup",
                "dev:check",
            ],
            "how-to/update-base.md": ["0.3.0", "git diff", "git status", "--dry-run", "prek"],
            "reference/gates.md": [
                "fast",
                "pre-push",
                "full",
                "core.gates",
                "dev:measure",
                "dev:check-",
            ],
            "reference/ci.md": [
                "actionlint",
                "zizmor",
                "DEVBASE_SOURCE",
                "DEVBASE_TASKFILE",
                "workflow_call",
            ],
            "reference/license-policy.md": ["Trivy", "jq", "OSADL"],
            "reference/security.md": ["--redact", "--offline-scan", "TRIVY_CACHE_DIR"],
            "reference/stacks.md": [
                "python.pytest",
                "rust.nextest",
                "typescript",
                "govulncheck",
                "Bun",
            ],
            "reference/bootstrap.md": ["scripts/bootstrap.py", "pytest", "uv", "tauri-rust-gui"],
            "reference/skill.md": ["npx skills", "SKILL.md"],
            "reference/changelog.md": ["changelog/en.md", "changelog/ru.md"],
            "reference/baseline.md": [
                "actionlint",
                "zizmor",
                "task full",
                "openspec validate --all",
                "task dev:measure",
            ],
        }.items():
            for token in tokens:
                assert token in pages[name], (name, token)
        for name, text in pages.items():
            if name in ("reference/baseline.md", "reference/manifest.md"):
                continue
            for lang, block in fenced_blocks(text):
                if lang in {"yaml", "yml", "bash", "sh"}:
                    for command in ("--target-commit", "dev:fast", "dev:full", "dev:pre-push"):
                        assert command not in block, (name, command)
        combined = " ".join(pages.values())
        for token in (
            "templates/planning-rules/",
            "openspec-verify-change",
            "opsx verify",
            "Conventional Commits 1.0.0",
            "DEVBASE_PROFILES",
            "DEVBASE_COMPONENTS",
            "DEVBASE_EXCLUDE_COMPONENTS",
            "DEVBASE_REQUIRED_TASKS",
            "DEVBASE_OVERRIDES",
            "DEVBASE_LICENSE",
            "project_owned_configs",
            "tombi_uv",
            "required_locks",
            "major.minor.patch",
            "Gitleaks",
            "0.77.0",
            "sha256",
            "--locked",
            "prek validate-config",
        ):
            assert token in combined, token


class TestExamples(GitConsumerFixture):
    def test_documented_ruff_project(self):
        tutorial = read(GETTING_STARTED)
        block = find_block(tutorial, "yaml", "DEVBASE_COMMIT")
        checksum = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        self.taskfile.write_text(block.replace("<SHA>", self.main).replace("<SHA256>", checksum))
        (self.project / "sample.py").write_text("print(42)\n")
        commands = find_block(tutorial, "bash", "task dev:setup", "dev:check-python-ruff-format")
        for line in commands.splitlines():
            args = shlex.split(line)
            if args and args[0] == "task":
                self.run_tool(*args, env=self.pair)
        assert not (self.project / ".devbase").exists()
        assert (self.project / "ruff.toml").is_file()
        assert (self.project / ".git/hooks/pre-commit").is_file()
        assert not (self.project / "LICENSE").exists()
        preview = self.run_tool("task", "--offline", "dev:sync", "--", "--dry-run", env=self.pair)
        assert preview.endswith("No changes")
        assert "Tools: git prek python3 ruff task" in preview
        assert not (self.project / ".editorconfig").exists()

    def test_documented_bootstrap(self):
        guide = read(EN / "how-to/bootstrap-project.md")
        block = find_block(guide, "bash", "scripts/bootstrap.py render python")
        args = shlex.split(block.replace(chr(92) + "\n", " "))
        assert args[:4] == ["python3", "scripts/bootstrap.py", "render", "python"]
        output = self.project / "demo"
        args[args.index("--output") + 1] = str(output)
        self.run_tool(*args, cwd=self.base)
        assert "Conventional Commits 1.0.0" in read(output / "AGENTS.md")
        assert "DEVBASE_COMMIT" in read(output / "taskfile.yml")
        assert not (output / ".devbase").exists()

    def test_documented_tiers_validate_and_execute(self):
        fragment = find_block(read(EN / "reference/gates.md"), "yaml", "DEVBASE_REQUIRED_TASKS")
        variables, tasks = fragment.split("tasks:\n")
        self.write_root(
            exclude=[],
            extra="tasks:\n" + tasks + "  test:\n    cmds:\n      - echo tested >> calls\n",
        )
        self.taskfile.write_text(self.taskfile.read_text().replace("vars:\n", variables, 1))
        self.run_tool("task", "--offline", "dev:setup", env=self.pair)
        self.run_tool("task", "--offline", "dev:gates", env=self.pair)
        self.run_tool("task", "--offline", "full", env=self.pair)
        assert (self.project / "calls").read_text() == "tested\n"
