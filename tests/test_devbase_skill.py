"""Offline contract tests for the English DevBase skill package and docs exclusion."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO / "skills" / "devbase"
SKILL_PATH = SKILL_DIR / "SKILL.md"
FOUNDATION_PATH = SKILL_DIR / "references" / "foundation.md"
OPTIONAL_PACKS_PATH = SKILL_DIR / "references" / "optional-packs.md"
SKILL_FILES = (SKILL_PATH, FOUNDATION_PATH, OPTIONAL_PACKS_PATH)

CYRILLIC_RE = re.compile(r"[\u0410-\u044f\u0401\u0451]")
PLACEHOLDER_RE = re.compile(r"@@[^@\n]*@@")
ALLOWED_PLACEHOLDERS = ("@@CONFIG:<path>@@",)
TODO_RE = re.compile(r"\b(?:TODO|TBD|FIXME)\b", re.IGNORECASE)
URL_RE = re.compile(r"https?://(?:<SHA>|[^\s`)\]<>\"'])+")
SECRET_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"https?://[^/\s:@]+:[^@\s/]+@"),
)
NEGATION_WORDS = (
    "no ",
    "not ",
    "never",
    "without",
    "excluded",
    "reject",
    "forbid",
    "do not",
    "does not",
    "neither",
    "only",
    "absent",
)


def parse_frontmatter(text: str) -> dict[str, str]:
    """Parse the simple key: value frontmatter used by the skill package."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise AssertionError("SKILL.md must start with --- frontmatter")
    try:
        closing = lines.index("---", 1)
    except ValueError as exc:
        raise AssertionError("SKILL.md frontmatter is not closed with ---") from exc
    fields: dict[str, str] = {}
    for line in lines[1:closing]:
        if not line.strip():
            continue
        match = re.fullmatch(r"([a-z][a-z0-9_-]*):\s*(.*)", line)
        if match is None:
            raise AssertionError(f"invalid frontmatter line: {line!r}")
        key, value = match.groups()
        if key in fields:
            raise AssertionError(f"duplicate frontmatter key: {key}")
        fields[key] = value.strip()
    return fields


class TestSkillPackage:
    def test_skill_file_path_frontmatter_and_english(self) -> None:
        assert SKILL_DIR.name == "devbase"
        assert SKILL_PATH.is_file(), f"missing {SKILL_PATH}"
        text = SKILL_PATH.read_text(encoding="utf-8")
        fields = parse_frontmatter(text)
        assert set(fields) == {"name", "description"}
        assert fields["name"] == "devbase"
        assert fields["description"].strip()
        assert "\n" not in fields["description"]
        body = text.split("---", 2)[2].lstrip("\n")
        assert body.startswith("# "), "SKILL.md body must start with an H1 heading"
        assert CYRILLIC_RE.search(text) is None, "skill must be written in English"
        assert "When to use" in body
        assert "Workflow" in body
        assert "Safety and operator boundaries" in body

    def test_optional_references_are_present_english_and_linked(self, subtests) -> None:
        skill_text = SKILL_PATH.read_text(encoding="utf-8")
        for path, link in (
            (FOUNDATION_PATH, "references/foundation.md"),
            (OPTIONAL_PACKS_PATH, "references/optional-packs.md"),
        ):
            with subtests.test(path=path.name):
                assert path.is_file(), f"missing reference {path}"
                text = path.read_text(encoding="utf-8")
                assert text.strip()
                assert text.startswith("# "), f"{path.name} must start with an H1 heading"
                assert CYRILLIC_RE.search(text) is None, f"{path.name} must be English"
                assert link in skill_text

    def test_skill_package_has_no_secrets_placeholders_or_todos(self, subtests) -> None:
        for path in SKILL_FILES:
            text = path.read_text(encoding="utf-8")
            scan_text = text
            for token in ALLOWED_PLACEHOLDERS:
                scan_text = scan_text.replace(token, "")
            with subtests.test(path=path.relative_to(REPO).as_posix()):
                assert PLACEHOLDER_RE.search(scan_text) is None, f"placeholder token in {path}"
                assert "@@" not in scan_text
                assert TODO_RE.search(text) is None, f"unresolved TODO marker in {path}"
                for pattern in SECRET_PATTERNS:
                    assert pattern.search(text) is None, f"secret-like value in {path}"
                urls = set(URL_RE.findall(text))
                assert urls <= (
                    {
                        "https://github.com/kisev/devbase.git",
                        "https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main",
                        "https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml",
                        "https://github.com/kisev/devbase/blob/main/docs/en/how-to/update-base.md",
                        "https://github.com/kisev/devbase/blob/main/docs/en/reference/stacks.md",
                    }
                ), f"unexpected network URL in {path}: {urls}"

    def test_existing_consumer_update(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        section = text.split("## Update an existing consumer\n")[1].split("\n## ")[0]
        workflow = " ".join(section.split())
        steps = [
            "DEVBASE_COMMIT",
            "git worktree list --porcelain",
            "event ownership",
            "independent clone",
            "Freeze WIP",
            "Identify old scripts",
            "disposable project first",
            "task dev:sync -- --dry-run",
            "run `task dev:sync`",
            "repeat the actual sync",
            ".pre-commit-config.yaml",
            "all owners' approval",
            "lefthook uninstall",
            "prek validate-config",
            "task dev:setup",
            "each migrated check runs once",
            "both partial staging directions",
            "docs/en/reference/stacks.md",
            "Ignored links can be writable",
            "all regression owners'",
            "live Taskfile and CI pins frozen",
            "With authorization",
            "each required final gate once",
            "centralized fixes",
            "agent costs",
            "retries",
            "line counts",
        ]
        positions = [workflow.index(step) for step in steps]
        assert positions == sorted(positions)

    def test_taskfile_adoption_and_coverage(self):
        skill = SKILL_PATH.read_text()
        foundation = FOUNDATION_PATH.read_text()
        for token in (
            "DEVBASE_PROFILES",
            "DEVBASE_PRESETS",
            "DEVBASE_COMPONENTS",
            "DEVBASE_EXCLUDE_COMPONENTS",
            "core.gates",
            "task dev:setup",
            "task --offline dev:check",
            "dev:check-",
            "git status --short",
            "git diff",
            "openspec validate --all",
            "opsx verify",
            "explicit operator",
            "WIP",
            "0.3.0",
            "CI pins frozen",
        ):
            assert token in skill
        for token in (
            "DEVBASE_COMMIT",
            "DEVBASE_PRESETS: []",
            "DEVBASE_COMPONENTS: [python.ruff]",
            "DEVBASE_COMPONENTS: [python.ruff, core.gates]",
            "DEVBASE_EXCLUDE_COMPONENTS: [python.pytest]",
            "dev:check-python-ruff-check",
            "dev:check-python-ruff-format",
            "DEVBASE_TASKFILE_SHA256",
            "DEVBASE_REPO",
            "DEVBASE_REQUIRED_TASKS",
            "project_owned_configs",
            "DEVBASE_OVERRIDES",
            "DEVBASE_LICENSE",
            "required_locks",
            "120-column",
            "core.sync",
            "core.taskfile",
            "pre-commit",
            "pre-push",
            "offline",
            "No changes",
            "TOOL_DRIFT",
            "TOOL_AMBIGUOUS",
            "OSADL",
            "Trivy",
            "jq",
            "CRITICAL",
            "core.license-policy",
        ):
            assert token in foundation
        for text in (skill, foundation, OPTIONAL_PACKS_PATH.read_text()):
            for stale in (
                ".devbase/config.toml",
                ".devbase/gates.toml",
                "--target-commit",
                "[profile_checks]",
                "tier_end",
                "STALE_BASE",
                "dev:fast",
                "dev:full",
            ):
                assert stale not in text

    def test_coverage_is_local_and_requires_a_complete_run(self, subtests) -> None:
        skill = SKILL_PATH.read_text(encoding="utf-8")
        assert "references/foundation.md#closeout" in skill
        closeout = FOUNDATION_PATH.read_text(encoding="utf-8").split("### Closeout", 1)[1]
        closeout = " ".join(closeout.split())
        for rule in (
            "Only in DevBase itself",
            "identical ordered prefix",
            "wrapper failure blocks acceptance",
            "skipped required check",
            "without a separate exit code or time",
            "Git hooks and hosted CI jobs intact",
        ):
            with subtests.test(rule=rule):
                assert rule in closeout

    def test_optional_contracts(self, subtests):
        packs = OPTIONAL_PACKS_PATH.read_text()
        for token in (
            "python.uv",
            "python.pytest",
            "26.15.1",
            "npm",
            "package-lock.json",
            "NOASSERTION",
            "LGPL",
            "typescript",
            "rust.nextest",
            "rust.deny",
            "govulncheck",
            "staticcheck",
            "go",
            "Bun",
            "ci.actionlint",
            "ci.zizmor",
            "ghalint",
            "devbase-setup",
            "ci.github",
            "workflow_call",
            "major.minor.patch",
            "major.minor",
            "main",
            "security.secrets",
            "security.vulnerabilities",
            "gitleaks",
            "--redact",
            "--offline-scan",
            "TRIVY_CACHE_DIR",
            "core.license-policy",
            "bootstrap",
            "Tauri 2",
            "docs-site",
        ):
            with subtests.test(token=token):
                assert token in packs

    def test_foundation_commit_rule_placeholder_and_reference_cross_links(self, subtests) -> None:
        foundation = FOUNDATION_PATH.read_text(encoding="utf-8")
        optional_packs = OPTIONAL_PACKS_PATH.read_text(encoding="utf-8")
        assert "@@CONFIG:<path>@@" in foundation
        assert "[Optional packs reference](optional-packs.md)" in foundation
        assert "[Foundation reference](foundation.md)" in optional_packs
        foundation_lower = " ".join(foundation.lower().split())
        for needle in (
            "conventional commits 1.0.0",
            "`<type>[optional scope]: <description>`",
            "imperative english",
            "`!` and/or a `breaking change:` footer",
            "no secrets",
            "templates/planning-rules/commits.md",
            "no commit-msg hook, validator, ci gate or tool",
        ):
            with subtests.test(needle=needle):
                assert needle in foundation_lower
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
            with subtests.test(commit_type=commit_type):
                assert f"`{commit_type}`" in foundation

    def test_conventional_commits_1_0_0_needles(self, subtests) -> None:
        text = " ".join(
            "\n".join(path.read_text(encoding="utf-8") for path in SKILL_FILES).lower().split()
        )
        needles = (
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
            "english imperative",
            "<type>[optional scope]: <description>",
            "`!`",
            "breaking change:",
            "devbase",
            "generated or launched via devbase",
            "no secrets",
            "no history rewrite",
            "amend",
            "rebase",
            "force-push",
            "explicit operator permission",
            "templates/planning-rules/commits.md",
            "commit-msg hook",
            "never rewritten",
        )
        for needle in needles:
            with subtests.test(needle=needle):
                assert needle in text

    def test_multilingual_changelog_rule_needles_and_references(self, subtests) -> None:
        text = " ".join(
            "\n".join(path.read_text(encoding="utf-8") for path in SKILL_FILES).lower().split()
        )
        needles = (
            "multilingual changelog",
            "changelog/en.md",
            "changelog/ru.md",
            "root `changelog.md`",
            "changelog/<locale>.md",
            "language-switch",
            "keep a changelog",
            "unreleased",
            "added",
            "changed",
            "fixed",
            "removed",
            "security",
            "human-written",
            "user-visible",
            "conventional commits 1.0.0",
            "never auto-generated",
            "templates/planning-rules/changelog.md",
            "bootstrap `_common`",
            "composed `agents.md`",
            "no automatic changelog generator",
            "new required gate",
            "sync does not manage",
            "does not rewrite",
        )
        for needle in needles:
            with subtests.test(needle=needle):
                assert needle in text
        foundation = FOUNDATION_PATH.read_text(encoding="utf-8")
        assert "[changelog.md](../../../templates/planning-rules/changelog.md)" in foundation
        optional_packs = OPTIONAL_PACKS_PATH.read_text(encoding="utf-8")
        for needle in ("CHANGELOG.md", "changelog/en.md", "changelog/ru.md"):
            assert needle in optional_packs

    def test_docs_mdformat_excludes_skills_without_weakening_markdownlint(self) -> None:
        checks = tomllib.loads(
            (REPO / "stacks" / "docs" / "checks.toml").read_text(encoding="utf-8")
        )["checks"]
        by_id = {check["id"]: check for check in checks}
        mdformat = by_id["mdformat"]
        assert mdformat["component"] == "docs.mdformat"
        assert mdformat["tiers"] == ["fast", "full"]
        assert "--exclude 'skills/**'" in mdformat["command"]
        assert "mdformat --check" in mdformat["command"]

        markdownlint = by_id["markdownlint"]
        assert markdownlint["tiers"] == ["fast", "full"]
        assert "skills/**" not in markdownlint["command"]

        hook = (REPO / "templates" / "hooks" / "docs.mdformat.yml").read_text(encoding="utf-8")
        assert "mdformat --check" in hook
        assert "exclude: '^skills/'" in hook
        assert "files:" in hook
        assert "@@" not in hook

        readme = (REPO / "stacks" / "docs" / "README.md").read_text(encoding="utf-8")
        assert "--exclude 'skills/**'" in readme
        assert "mdformat 1.0.0 on Python 3.12" in readme
        assert "markdownlint" in readme
