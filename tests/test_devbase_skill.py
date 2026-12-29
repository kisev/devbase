"""Offline contract tests for the English DevBase skill package and docs exclusion."""

from __future__ import annotations

import re
import tomllib
import unittest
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


class SkillPackageTests(unittest.TestCase):
    def test_skill_file_path_frontmatter_and_english(self) -> None:
        self.assertEqual(SKILL_DIR.name, "devbase")
        self.assertTrue(SKILL_PATH.is_file(), f"missing {SKILL_PATH}")
        text = SKILL_PATH.read_text(encoding="utf-8")
        fields = parse_frontmatter(text)
        self.assertEqual(set(fields), {"name", "description"})
        self.assertEqual(fields["name"], "devbase")
        self.assertTrue(fields["description"].strip())
        self.assertNotIn("\n", fields["description"])
        body = text.split("---", 2)[2].lstrip("\n")
        self.assertTrue(body.startswith("# "), "SKILL.md body must start with an H1 heading")
        self.assertIsNone(CYRILLIC_RE.search(text), "skill must be written in English")
        self.assertIn("When to use", body)
        self.assertIn("Workflow", body)
        self.assertIn("Safety and operator boundaries", body)

    def test_optional_references_are_present_english_and_linked(self) -> None:
        skill_text = SKILL_PATH.read_text(encoding="utf-8")
        for path, link in (
            (FOUNDATION_PATH, "references/foundation.md"),
            (OPTIONAL_PACKS_PATH, "references/optional-packs.md"),
        ):
            with self.subTest(path=path.name):
                self.assertTrue(path.is_file(), f"missing reference {path}")
                text = path.read_text(encoding="utf-8")
                self.assertTrue(text.strip())
                self.assertTrue(text.startswith("# "), f"{path.name} must start with an H1 heading")
                self.assertIsNone(CYRILLIC_RE.search(text), f"{path.name} must be English")
                self.assertIn(link, skill_text)

    def test_skill_package_has_no_secrets_placeholders_or_todos(self) -> None:
        for path in SKILL_FILES:
            text = path.read_text(encoding="utf-8")
            scan_text = text
            for token in ALLOWED_PLACEHOLDERS:
                scan_text = scan_text.replace(token, "")
            with self.subTest(path=path.relative_to(REPO).as_posix()):
                self.assertIsNone(PLACEHOLDER_RE.search(scan_text), f"placeholder token in {path}")
                self.assertNotIn("@@", scan_text)
                self.assertIsNone(TODO_RE.search(text), f"unresolved TODO marker in {path}")
                for pattern in SECRET_PATTERNS:
                    self.assertIsNone(pattern.search(text), f"secret-like value in {path}")
                urls = set(URL_RE.findall(text))
                self.assertLessEqual(
                    urls,
                    {
                        "https://github.com/kisev/devbase.git",
                        "https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main",
                        "https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml",
                        "https://github.com/kisev/devbase/blob/main/docs/en/how-to/update-base.md",
                        "https://github.com/kisev/devbase/blob/main/docs/en/reference/stacks.md",
                    },
                    f"unexpected network URL in {path}: {urls}",
                )

    def test_existing_consumer_update(self) -> None:
        text = SKILL_PATH.read_text(encoding="utf-8")
        section = text.split("## Update an existing consumer\n")[1].split("\n## ")[0]
        workflow = " ".join(section.split())
        steps = [
            "base_source.commit",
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
            "live manifest and CI pins frozen",
            "With authorization",
            "each required final gate once",
            "centralized fixes",
            "agent costs",
            "retries",
            "line counts",
        ]
        positions = [workflow.index(step) for step in steps]
        self.assertEqual(positions, sorted(positions))

    def test_foundation_content_needles(self) -> None:
        text = " ".join(
            "\n".join(path.read_text(encoding="utf-8") for path in SKILL_FILES).lower().split()
        )
        needles = (
            "profiles",
            "profiles are additive (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci`, `security`)",
            "optional profiles are `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci` and `security`",
            "components",
            "exclude_components",
            "core always applies",
            "additive",
            "core.sync",
            "core.taskfile",
            "mandatory",
            "unselected",
            "centralized",
            "scripts/devbase.py",
            "stacks/<profile>/checks.toml",
            "task dev:sync",
            "task dev:check",
            "stale_base",
            "manifest-only check is rejected",
            "schema_version = 3",
            "base_source",
            'url = "https://github.com/kisev/devbase.git"',
            "public https",
            "exact full commit",
            "base_fingerprint",
            "base_revision",
            "diagnostic",
            "v1/v2",
            "outdated",
            "fails closed",
            "no changes",
            "--devbase",
            "clean no-op",
            "packs/licenses/",
            "license_policy.py",
            "license.tmpl",
            "standard-library",
            "generic config placeholders",
            "@@config:<path>@@",
            "config:<path>",
            "license-specific logic",
            "core.license",
            "copyright_holder",
            "copyright_year",
            "mit",
            "no separate spdx identifier field",
            "core.license-policy",
            "dev:check-core-license-policy",
            'python3 -i -b "$devbase_runtime/packs/licenses/license_policy.py" licenses --project .',
            "pre-push",
            "full",
            "pre-push` and `full` (not `fast`)",
            "no commit hook",
            "advisory through release",
            "incomplete coverage",
            "release.spdx.json",
            "osadl",
            "jq",
            "required_locks",
            "trivy",
            "0.77.0",
            "package-lock.json",
            "bun.lock",
            "bun.lockb",
            "lockfile-less",
            "permissive",
            "allow-tier",
            "baseline",
            "binary start",
            "unit tests alone",
        )
        for needle in needles:
            with self.subTest(needle=needle):
                self.assertIn(needle, text)

    def test_license_migration_keeps_legacy_rules_out_of_new_examples(self) -> None:
        text = FOUNDATION_PATH.read_text(encoding="utf-8")
        examples = re.findall(r"```toml\n(.*?)\n```", text, re.DOTALL)
        self.assertTrue(examples)
        for example in examples:
            self.assertNotIn("policy", tomllib.loads(example).get("license", {}))
        for path in SKILL_FILES:
            with self.subTest(path=path):
                self.assertNotRegex(
                    path.read_text(encoding="utf-8"),
                    r"license-policy\.toml|licenses --prepare|deny-strong|deny-weak",
                )

    def test_thin_consumer_entrypoints_and_recovery(self) -> None:
        foundation = FOUNDATION_PATH.read_text(encoding="utf-8")
        blocks = re.findall(r"```yaml\n(.*?)\n```", foundation, re.DOTALL)
        common = REPO / "templates/bootstrap/_common"
        template = (common / "taskfile.yml.tmpl").read_text(encoding="utf-8")
        entry = template.split("\ntasks:", 1)[0]
        expected = "\n".join(line for line in entry.splitlines() if not line.startswith("#"))
        expected = expected.replace(
            "@@DEVBASE_TASKFILE_SHA256@@", "<sha256-of-reviewed-remote-taskfile>"
        )
        self.assertIn(expected.strip(), blocks)
        text = " ".join(foundation.split())
        for needle in (
            "https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml",
            "restores the exact manifest commit",
            "$XDG_CACHE_HOME/devbase/<commit>/<runtime_sha256>",
            "config_fingerprint",
            "check_keys",
            "schema 3 without runtime evidence",
            "Only `task dev:setup` installs hooks via `prek install`",
            "prek validate-config .pre-commit-config.yaml",
            "default_install_hook_types",
            "always_run: true",
            "pass_filenames: false",
            "empty commits",
            "linked worktrees",
            "existing `pre-commit`",
            "even with `--resolve overwrite`",
            "`config.toml`, `gates.toml` and `manifest.json`",
        ):
            self.assertIn(needle, text)
        for path in SKILL_FILES:
            content = path.read_text(encoding="utf-8")
            self.assertIn("DEVBASE_SOURCE", content)
            self.assertIn("DEVBASE_TASKFILE", content)
            self.assertIn(".pre-commit-config.yaml", content)
            self.assertIn("prek install", content)

    def test_coverage_is_local_and_requires_a_complete_run(self) -> None:
        skill = SKILL_PATH.read_text(encoding="utf-8")
        self.assertIn("references/foundation.md#closeout", skill)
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
            with self.subTest(rule=rule):
                self.assertIn(rule, closeout)

    def test_gates_planning_and_safety_needles(self) -> None:
        text = " ".join(
            "\n".join(path.read_text(encoding="utf-8") for path in SKILL_FILES).lower().split()
        )
        needles = (
            "fast",
            "pre-push",
            "full",
            "mandatory merge gate",
            "[profile_checks]",
            "dev:check-",
            "owned paths",
            "dependencies",
            "contracts",
            "acceptance tests",
            "serialization points",
            "templates/planning-rules/",
            "vertical",
            "independently mergeable",
            "openspec-verify-change",
            "opsx verify",
            "critical",
            "advisory",
            "not a required gate",
            "task full",
            "openspec validate --all",
            "explicit operator permission",
            "operator approval",
            "task dev:sync",
            "--resolve overwrite",
            "--force",
            "npx skills",
            "commit",
            "push",
            "tag",
            "archive",
            "vibe",
            "gitlaw",
            "consuming repositories",
            "environment variables",
            "no secrets",
            "pre-commit",
            "deterministic",
            "file-scoped",
            "generative",
            "llm/ocr",
            "remote/taskfile.yml",
            ".pre-commit-config.yaml",
            "task dev:setup",
            "flatten: true",
            "core.prek-validate",
            "no local devbase checkout",
            "default ref is `main`",
            "release tags",
            "full commit sha",
            "without fetching `base_source`",
            "do not weaken",
        )
        for needle in needles:
            with self.subTest(needle=needle):
                self.assertIn(needle, text)

    def test_optional_pack_content_needles(self) -> None:
        text = " ".join(OPTIONAL_PACKS_PATH.read_text(encoding="utf-8").lower().split())
        skill_text = " ".join(SKILL_PATH.read_text(encoding="utf-8").lower().split())
        needles = (
            "stack expansion",
            "python.uv",
            "python.pytest",
            "uv lock --check",
            "uv run pytest",
            "typescript",
            "typescript.oxlint",
            "typescript.oxfmt",
            "typescript.tsc",
            "typescript.vitest",
            "rust.nextest",
            "rust.deny",
            "cargo nextest run",
            "cargo deny --offline check bans sources",
            "deny.toml",
            "[bans]",
            "[sources]",
            "go.fmt",
            "go.vet",
            "go.staticcheck",
            "go.govulncheck",
            "govulncheck",
            "staticcheck",
            "node lts `26.15.1`",
            "npm",
            "package-lock.json",
            "bun",
            "user-installed",
            "not pinned",
            "noassertion",
            "lgpl",
            "bun.lock",
            "bun.lockb",
            "ci.actionlint",
            "ci.zizmor",
            "ci.github",
            "both mandatory",
            "actionlint",
            "zizmor",
            "managed",
            "devbase-fast.yml",
            "devbase-pre-push.yml",
            "devbase-full.yml",
            "devbase-security.yml",
            "devbase-docs-site.yml",
            "devbase-setup",
            "ci.yml",
            "sha",
            "ghalint",
            "optional guidance only",
            "immutable full `major.minor.patch` tags are created only after a green `full` gate",
            "the moving `major.minor` tag moves on each patch release",
            "`main` tracks the latest release",
            "tags have no `v` prefix",
            "consumer sha pinning is allowed without weakening gates",
            "manual checklist with no automatic tag, release or publishing workflow",
            "node-based templates (`typescript`, `docs-site` and `tauri-rust-gui`)",
            "not for `python`, `rust` or `go` templates",
            "selects `core` and `ci` by default",
            "the final tauri template selects `core`, `ci`, `rust` and `typescript`",
            "security.secrets",
            "security.vulnerabilities",
            "gitleaks",
            "8.30.1",
            "trivy",
            "0.77.0",
            "--redact",
            "--no-banner",
            "--exit-code 1",
            "offline-scan",
            "--skip-db-update",
            "--skip-check-update",
            "--skip-version-check",
            "trivy_cache_dir",
            "redaction",
            "no duplicate secret hook",
            "secret-scan",
            "never reports a clean scan",
            "scripts/bootstrap.py",
            "list",
            "render",
            "--force",
            "templates/bootstrap/",
            "_common",
            "agents.md",
            "templates/agents/core.md",
            "deterministic placeholders",
            "offline",
            "python",
            "rust",
            "go",
            "docs-site",
            "tauri-rust-gui",
            "vitepress `1.6.4`",
            "docs/en/",
            "docs/ru/",
            "diátaxis",
            "language-switch",
            "github pages",
            "static",
            "llms.txt",
            "tauri 2",
            "minimal typescript + vite",
            "no electron dependency",
            "electron",
            "rune",
            "future stack",
            "not shipped now",
            "skills/devbase/skill.md",
            "references/foundation.md",
            "references/optional-packs.md",
            "npx skills",
            "skills/**",
            "mdformat",
            "frontmatter",
        )
        for needle in needles:
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        for needle in (
            "node lts `26.15.1`",
            "package-lock.json",
            "node-based templates (`typescript`, `docs-site` and `tauri-rust-gui`)",
            "not for the python, rust or go templates",
            "the `_common` skeleton selects `core` and `ci`",
            "the final tauri template selects `core`, `ci`, `rust` and `typescript`",
            "tauri 2",
            "no electron",
            "rune",
            "future stack",
            "noassertion",
            "lgpl",
            "bun is optional",
            "user-installed",
            "never the default",
            "not pinned",
            "skills/devbase/skill.md",
            "npx skills",
        ):
            with self.subTest(skill_needle=needle):
                self.assertIn(needle, skill_text)

    def test_foundation_commit_rule_placeholder_and_reference_cross_links(self) -> None:
        foundation = FOUNDATION_PATH.read_text(encoding="utf-8")
        optional_packs = OPTIONAL_PACKS_PATH.read_text(encoding="utf-8")
        self.assertIn("@@CONFIG:<path>@@", foundation)
        self.assertIn("[Optional packs reference](optional-packs.md)", foundation)
        self.assertIn("[Foundation reference](foundation.md)", optional_packs)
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
            with self.subTest(needle=needle):
                self.assertIn(needle, foundation_lower)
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
            with self.subTest(commit_type=commit_type):
                self.assertIn(f"`{commit_type}`", foundation)

    def test_conventional_commits_1_0_0_needles(self) -> None:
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
            with self.subTest(needle=needle):
                self.assertIn(needle, text)

    def test_multilingual_changelog_rule_needles_and_references(self) -> None:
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
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        foundation = FOUNDATION_PATH.read_text(encoding="utf-8")
        self.assertIn(
            "[changelog.md](../../../templates/planning-rules/changelog.md)",
            foundation,
        )
        optional_packs = OPTIONAL_PACKS_PATH.read_text(encoding="utf-8")
        for needle in ("CHANGELOG.md", "changelog/en.md", "changelog/ru.md"):
            self.assertIn(needle, optional_packs)

    def test_no_stale_or_conflicting_claims(self) -> None:
        for path in SKILL_FILES:
            text = path.read_text(encoding="utf-8")
            lowered = text.lower()
            with self.subTest(path=path.relative_to(REPO).as_posix()):
                for forbidden in (
                    "lefthook install",
                    "remote/lefthook.yml",
                    "dev:hook",
                    "dev:staged",
                    "devbase_hook_migration",
                    ".devbase/lefthook.yml",
                    ".devbase/taskfile.yml",
                    ".devbase/devbase.py",
                    ".devbase/packs/",
                    "profile.toml",
                    "core.secrets",
                    "core.vulnerabilities",
                    "bun = ",
                    'bun = "',
                    "bun default",
                    "default runtime is bun",
                    "default package manager is bun",
                    "includes electron",
                    "electron dependency is included",
                    "ship electron",
                    "when implemented",
                    "[license] spdx",
                    'source = "../devbase"',
                    "no remote include",
                    "there are no remote includes",
                    "never fetches the network",
                    "never fetch the network",
                    "hooks never fetch",
                    "engine and hooks never fetch",
                ):
                    self.assertNotIn(forbidden, lowered, f"stale token {forbidden!r} in {path}")
                self.assertIsNone(
                    re.search(r"(?i)\bspdx\s*=", text),
                    f"spdx field assignment in {path}",
                )
                for line in text.splitlines():
                    line_lower = line.lower()
                    if "declarative" in line_lower:
                        self.assertTrue(
                            any(word in line_lower for word in NEGATION_WORDS),
                            f"unqualified declarative manifest claim in {path}: {line}",
                        )
                    if "electron" in line_lower:
                        self.assertTrue(
                            any(word in line_lower for word in NEGATION_WORDS),
                            f"unqualified Electron claim in {path}: {line}",
                        )
                    if "bun" in line_lower and any(
                        word in line_lower for word in ("default", "pin")
                    ):
                        self.assertTrue(
                            any(
                                word in line_lower
                                for word in (
                                    "never",
                                    "not ",
                                    "no ",
                                    "do not pin",
                                    "does not pin",
                                    "outside",
                                )
                            ),
                            f"unqualified Bun default/pin claim in {path}: {line}",
                        )
                    if (
                        "license-policy" in line_lower
                        or "license policy" in line_lower
                        or "dev:check-core-license-policy" in line_lower
                    ):
                        claims_pre_commit_hook = (
                            "pre-commit" in line_lower and "no " not in line_lower
                        )
                        self.assertFalse(
                            claims_pre_commit_hook,
                            f"unqualified license hook claim in {path}: {line}",
                        )
                        self.assertNotRegex(
                            line_lower,
                            r"(license[- ]policy|dev:check-core-license-policy).{0,40}\bfast\b",
                        )

    def test_skill_reference_docs_state_release_policy_and_node_template_scope(self) -> None:
        en = " ".join(
            (REPO / "docs" / "en" / "reference" / "skill.md")
            .read_text(encoding="utf-8")
            .lower()
            .split()
        )
        ru = " ".join(
            (REPO / "docs" / "ru" / "reference" / "skill.md")
            .read_text(encoding="utf-8")
            .lower()
            .split()
        )
        for needle in (
            "immutable full `major.minor.patch` tags only after a green `full` gate",
            "moving `major.minor` on each patch release",
            "`main` as latest",
            "no `v` prefix",
            "consumer sha pinning allowed without weakening gates",
            "manual checklist with no automatic tag, release or publishing workflow",
            "the `_common` skeleton selects `core` and `ci`",
            "node-based templates (`typescript`, `docs-site`, `tauri-rust-gui`)",
            "not for `python`, `rust` or `go`",
            "the final tauri template selects `core`, `ci`, `rust` and `typescript`",
        ):
            with self.subTest(locale="en", needle=needle):
                self.assertIn(needle, en)
        for needle in (
            "неизменяемые полные теги `major.minor.patch` только после зелёного гейта `full`",
            "перемещаемый `major.minor` при каждом патч-релизе",
            "`main` как последний",
            "без префикса `v`",
            "sha-пиннинг потребителей без ослабления гейтов",
            "ручной чек-лист без автоматического создания тега, релиза или публикации",
            "скелет `_common` выбирает `core` и `ci`",
            "шаблонов на node (`typescript`, `docs-site`, `tauri-rust-gui`)",
            "не для `python`, `rust` или `go`",
            "итоговый шаблон tauri выбирает `core`, `ci`, `rust` и `typescript`",
        ):
            with self.subTest(locale="ru", needle=needle):
                self.assertIn(needle, ru)

    def test_docs_mdformat_excludes_skills_without_weakening_markdownlint(self) -> None:
        checks = tomllib.loads(
            (REPO / "stacks" / "docs" / "checks.toml").read_text(encoding="utf-8")
        )["checks"]
        by_id = {check["id"]: check for check in checks}
        mdformat = by_id["mdformat"]
        self.assertEqual(mdformat["component"], "docs.mdformat")
        self.assertEqual(mdformat["tiers"], ["fast", "full"])
        self.assertIn("--exclude 'skills/**'", mdformat["command"])
        self.assertIn("mdformat --check", mdformat["command"])

        markdownlint = by_id["markdownlint"]
        self.assertEqual(markdownlint["tiers"], ["fast", "full"])
        self.assertNotIn("skills/**", markdownlint["command"])

        hook = (REPO / "templates" / "hooks" / "docs.mdformat.yml").read_text(encoding="utf-8")
        self.assertIn("mdformat --check", hook)
        self.assertIn("exclude: '^skills/'", hook)
        self.assertIn("files:", hook)
        self.assertNotIn("@@", hook)

        readme = (REPO / "stacks" / "docs" / "README.md").read_text(encoding="utf-8")
        self.assertIn("--exclude 'skills/**'", readme)
        self.assertIn("mdformat 1.0.0 on Python 3.12", readme)
        self.assertIn("markdownlint", readme)


if __name__ == "__main__":
    unittest.main()
