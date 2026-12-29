import re
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from datetime import date
from pathlib import Path

from scripts import devbase

ROOT = Path(__file__).resolve().parents[1]
FRAGMENT_DIR = ROOT / "templates" / "planning-rules"
EXAMPLE_DIR = ROOT / "templates" / "examples" / "example-change"

REQUIRED_FIELDS = [
    "owned paths",
    "dependencies",
    "contract",
    "acceptance tests",
    "serialization points",
    "verification",
]

EXPECTED_FRAGMENTS = [
    "README.md",
    "owned-paths.md",
    "dependencies.md",
    "contracts.md",
    "acceptance-tests.md",
    "serialization-points.md",
    "vertical-slices.md",
    "ceremony.md",
    "commits.md",
    "changelog.md",
    "task-record.fragment.md",
    "change-record.fragment.md",
]

CONVENTIONAL_COMMIT_TYPES = (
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

NEW_GATE_TERMS = (
    "commitlint",
    "commit-msg",
    "commitmsg",
    "commit lint",
    "commit-lint",
    "commit check",
    "commit-check",
)

CHANGELOG_GENERATOR_TERMS = (
    "git-cliff",
    "git cliff",
    "auto-changelog",
    "conventional-changelog",
    "changelog-cli",
    "generate-changelog",
    "changelog-generator",
    "changelog generator",
)

CHANGELOG_SECTIONS = ("Added", "Changed", "Fixed", "Removed", "Security")

NEGATION_MARKERS = (
    " no ",
    " not ",
    " never ",
    " without ",
    " neither ",
    " does not ",
    " do not ",
    " adds no ",
    " не ",
    " без ",
    " нет ",
)


def read(path):
    return path.read_text(encoding="utf-8")


def flat(text):
    return re.sub(r"\s+", " ", text)


def assert_no_positive_new_gate_claim(test_case, text, context):
    """Reject positive commit-gate claims while allowing accurate negations."""
    for line in text.splitlines():
        padded = f" {line.lower()} "
        for term in NEW_GATE_TERMS:
            if term in padded:
                test_case.assertTrue(
                    any(marker in padded for marker in NEGATION_MARKERS),
                    f"positive new-gate claim ({term!r}) in {context}: {line}",
                )


def task_blocks(tasks_text):
    """Split tasks.md into per-task blocks starting at '- [ ]'."""
    blocks = []
    current = None
    for line in tasks_text.splitlines():
        if re.match(r"^\s*-\s*\[[ xX]\]\s+\d+\.\d+\b", line):
            if current is not None:
                blocks.append("\n".join(current))
            current = [line]
        elif current is not None:
            current.append(line)
    if current is not None:
        blocks.append("\n".join(current))
    return blocks


class PlanningFragmentsTest(unittest.TestCase):
    def test_required_fragments_exist(self):
        for name in EXPECTED_FRAGMENTS:
            path = FRAGMENT_DIR / name
            self.assertTrue(path.is_file(), f"missing planning fragment: {path}")
            self.assertTrue(read(path).strip(), f"empty planning fragment: {path}")

    def test_fragments_mention_all_planning_fields(self):
        combined = "\n".join(read(FRAGMENT_DIR / name) for name in EXPECTED_FRAGMENTS).lower()
        for field in REQUIRED_FIELDS:
            self.assertIn(field, combined, f"planning fragments do not mention {field!r}")
        for concept in ("vertical", "mergeable", "disjoint write sets", "serialization point"):
            self.assertIn(concept, combined, f"planning fragments do not mention {concept!r}")

    def test_copy_pasteable_task_fragment_has_every_field(self):
        fragment = read(FRAGMENT_DIR / "task-record.fragment.md")
        for label in (
            "Owned paths:",
            "Dependencies:",
            "Contract:",
            "Acceptance tests:",
            "Serialization points:",
            "Verification:",
        ):
            self.assertIn(label, fragment, f"task fragment missing {label!r}")
        self.assertIn("- [ ] 1.1", fragment)

    def test_fragments_document_advisory_verify_closeout(self):
        fragment_names = (
            "README.md",
            "ceremony.md",
            "acceptance-tests.md",
            "change-record.fragment.md",
            "task-record.fragment.md",
        )
        for name in fragment_names:
            text = read(FRAGMENT_DIR / name)
            for needle in (
                "openspec-verify-change",
                "opsx verify",
                "CRITICAL",
                "advisory",
                "openspec config profile",
                "openspec update",
                "task full",
                "openspec validate --all",
            ):
                self.assertIn(needle, text, f"{name} missing verify needle {needle!r}")
        combined = "\n".join(read(FRAGMENT_DIR / name) for name in fragment_names)
        for needle in (
            "AGENTS.md",
            "openspec/config.yaml",
            "not a required",
            "copyable",
            "inherited",
        ):
            self.assertIn(needle, combined, f"planning fragments missing {needle!r}")

    def test_apply_tracks_only_the_current_checklist(self):
        config = read(ROOT / "openspec" / "config.yaml")
        apply = config.split("  apply:", 1)[1].split("  archive:", 1)[0]
        self.assertIn("active change", apply)
        self.assertIn("sourcePath", apply)
        self.assertNotIn("openspec/changes/", apply)
        self.assertIn("task full", apply)
        self.assertIn("equivalent prefix", apply)

    def test_config_archive_guidance_and_foundation_spec_cover_advisory_verify(self):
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
            self.assertIn(needle, config, f"openspec config archive guidance missing {needle!r}")

        spec = read(ROOT / "openspec" / "specs" / "governance" / "spec.md")
        for needle in (
            "### Requirement: Changes are verified against artifacts before archiving",
            "openspec-verify-change",
            "opsx verify",
            "CRITICAL",
            "advisory",
            "MUST NOT replace",
            "task fast",
            "task pre-push",
            "task full",
            "openspec validate --all",
            "openspec config profile",
            "openspec update",
            "templates/planning-rules/",
            "AGENTS.md",
            "openspec/config.yaml",
            "operator",
        ):
            self.assertIn(needle, spec, f"foundation governance spec missing {needle!r}")
        self.assertIn("#### Scenario: Advisory verify reports findings before archive", spec)
        self.assertIn("#### Scenario: Verify does not replace required gates", spec)
        self.assertIn("#### Scenario: Verify skill availability is discoverable", spec)
        self.assertIn("#### Scenario: Inherited projects receive copyable guidance", spec)
        self.assertIn("#### Scenario: Archive still requires operator approval", spec)

    def test_minimal_record_allowance_documented(self):
        ceremony = read(FRAGMENT_DIR / "ceremony.md").lower()
        self.assertIn("minimal record", ceremony)
        self.assertIn("small local fix", ceremony)
        self.assertIn("changed paths", ceremony)
        self.assertIn("verification", ceremony)
        self.assertIn("skip_specs", ceremony)
        rules_doc = read(ROOT / "docs" / "en" / "explanation" / "planning-rules.md").lower()
        self.assertIn("minimal record", rules_doc)
        self.assertIn("shared behavior", rules_doc)
        for required in (
            "owned paths",
            "dependencies",
            "contract",
            "acceptance tests",
            "serialization points",
        ):
            self.assertIn(required, rules_doc)

    def test_conventional_commits_rule_is_documented_and_copyable(self):
        fragment = read(FRAGMENT_DIR / "commits.md")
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
            self.assertIn(needle, fragment, f"commits.md missing {needle!r}")
        for commit_type in CONVENTIONAL_COMMIT_TYPES:
            self.assertIn(f"`{commit_type}`", fragment, f"commits.md missing type {commit_type!r}")
        self.assertIn("!`", fragment, "commits.md missing breaking-change ! marker")
        self.assertIn("`BREAKING CHANGE:`", fragment, "commits.md missing breaking footer rule")

        readme = read(FRAGMENT_DIR / "README.md")
        self.assertIn("[commits.md](commits.md)", readme)
        self.assertIn("Conventional Commits 1.0.0", readme)

        agents = flat(read(ROOT / "AGENTS.md"))
        for needle in (
            "Conventional Commits 1.0.0",
            "<type>[optional scope]: <description>",
            "BREAKING CHANGE:",
            "imperative English",
            "no secrets",
            "never rewritten",
            "templates/planning-rules/commits.md",
            "composed agent",
            "not a new required gate, hook or tool",
            "explicit-operator-command only",
        ):
            self.assertIn(needle, agents, f"AGENTS.md missing commits needle {needle!r}")
        for commit_type in CONVENTIONAL_COMMIT_TYPES:
            self.assertIn(f"`{commit_type}`", agents, f"AGENTS.md missing type {commit_type!r}")

        config = read(ROOT / "openspec" / "config.yaml")
        flat_config = flat(config)
        for needle in (
            "Conventional Commits 1.0.0",
            "<type>[optional scope]: <description>",
            "BREAKING CHANGE:",
            "imperative English",
            "no secrets",
            "explicit operator command",
            "not a new required gate, hook or tool",
            "templates/planning-rules/commits.md",
        ):
            self.assertIn(
                needle,
                flat_config,
                f"openspec/config.yaml missing commits needle {needle!r}",
            )
        for commit_type in CONVENTIONAL_COMMIT_TYPES:
            self.assertIn(commit_type, config, f"openspec/config.yaml missing type {commit_type!r}")

        docs = {
            "en-governance": read(ROOT / "docs" / "en" / "explanation" / "governance.md"),
            "ru-governance": read(ROOT / "docs" / "ru" / "explanation" / "governance.md"),
            "en-planning": read(ROOT / "docs" / "en" / "explanation" / "planning-rules.md"),
            "ru-planning": read(ROOT / "docs" / "ru" / "explanation" / "planning-rules.md"),
        }
        flat_docs = {name: flat(text) for name, text in docs.items()}
        for name, text in flat_docs.items():
            self.assertIn("Conventional Commits 1.0.0", text, f"{name} missing convention name")
            self.assertIn(
                "[commits.md](../../../templates/planning-rules/commits.md)",
                text,
                f"{name} missing copyable fragment link",
            )
        for name in ("en-governance", "ru-governance", "en-planning", "ru-planning"):
            text = flat_docs[name]
            self.assertIn("<type>[optional scope]: <description>", text)
            self.assertIn("BREAKING CHANGE:", text)
            self.assertIn("`!`", text)
            for commit_type in CONVENTIONAL_COMMIT_TYPES:
                self.assertIn(f"`{commit_type}`", text, f"{name} missing type {commit_type!r}")
        for needle in (
            "consuming, generated or run-via-devbase projects",
            "imperative english",
            "no secrets",
            "governance.md#commit-conventions",
        ):
            self.assertIn(needle, flat_docs["en-planning"].lower())
        for needle in (
            "потребляющих, сгенерированных или запускаемых через devbase проектах",
            "повелительном наклонении на английском",
            "не содержат секретов",
            'href="governance.md#соглашение-о-коммитах"',  # noqa: RUF001
        ):
            self.assertIn(needle, flat_docs["ru-planning"].lower())
        self.assertIn("## Commit conventions", docs["en-governance"])
        self.assertIn("## Соглашение", docs["ru-governance"])
        self.assertIn("коммитах", docs["ru-governance"])
        for needle in (
            "never rewritten",
            "explicit operator command",
            "not a new required task, hook, CI check or tool",
            "Sync does not manage",
            "generated projects",
        ):
            self.assertIn(needle, flat_docs["en-governance"])
        for needle in (
            "не переписывается",
            "явной команде оператора",
            "не новая обязательная задача, хук, ci-проверка или инструмент",
            "sync не управляет",
            "сгенерированные проекты",
        ):
            self.assertIn(needle, flat_docs["ru-governance"].lower())
        self.assertIn(
            "subsequent commits in DevBase and in consuming, generated or run-via-DevBase projects",
            flat_config,
        )
        self.assertIn(
            "[Commit conventions](governance.md#commit-conventions)",
            flat_docs["en-planning"],
        )
        self.assertIn(
            "governance.md#соглашение-о-коммитах",  # noqa: RUF001
            flat_docs["ru-planning"],
        )
        self.assertIn(
            "commits.md](../../../templates/planning-rules/commits.md)", flat_docs["ru-planning"]
        )
        self.assertIn("no new required gate, hook or tool", flat_docs["en-planning"])
        self.assertIn(
            "не добавляется новый обязательный гейт, хук или инструмент",
            flat_docs["ru-planning"],
        )
        self.assertEqual(docs["en-governance"].count("## Commit conventions"), 1)

        combined = "\n".join([agents, flat_config, fragment, *flat_docs.values()]).lower()
        for stale in (
            "free-form commit",
            "no commit convention",
            "any commit format",
            "commit messages are unrestricted",
            "commit message format is optional",
        ):
            self.assertNotIn(stale, combined, f"stale commit-convention claim: {stale!r}")
        for context, text in (
            ("AGENTS.md", read(ROOT / "AGENTS.md")),
            ("openspec/config.yaml", read(ROOT / "openspec" / "config.yaml")),
            ("templates/planning-rules/commits.md", fragment),
            ("templates/planning-rules/README.md", readme),
            ("docs/en/explanation/governance.md", docs["en-governance"]),
            ("docs/ru/explanation/governance.md", docs["ru-governance"]),
            ("docs/en/explanation/planning-rules.md", docs["en-planning"]),
            ("docs/ru/explanation/planning-rules.md", docs["ru-planning"]),
        ):
            assert_no_positive_new_gate_claim(self, text, context)

    def test_commit_convention_adds_no_gate_task_hook_ci_check_or_tool(self):
        configured_paths = [
            ROOT / ".devbase" / "gates.toml",
            ROOT / "remote" / "taskfile.yml",
            ROOT / "remote" / "lefthook.yml",
            ROOT / "stacks/core/files/.devbase/lefthook.yml.tmpl",
            ROOT / "taskfile.yml",
            ROOT / "lefthook.yml",
            ROOT / "core" / "tools.toml",
            ROOT / "mise.toml",
        ]
        generated_paths = (
            sorted((ROOT / ".github").rglob("*.yml"))
            + sorted((ROOT / ".github").rglob("*.yaml"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("*.yml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("*.yaml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("taskfile.yml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("lefthook.yml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("gates.toml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("config.toml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("mise.toml.tmpl"))
            + sorted((ROOT / "stacks").rglob("*.tmpl"))
            + sorted((ROOT / "stacks").rglob("checks.toml"))
            + sorted((ROOT / "templates" / "hooks").glob("*.yml"))
        )
        for path in (*configured_paths, *generated_paths):
            self.assertTrue(path.is_file(), f"missing config path: {path}")
            lines = [line for line in read(path).splitlines() if not line.lstrip().startswith("#")]
            text = "\n".join(lines).lower()
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                for term in NEW_GATE_TERMS:
                    self.assertNotIn(
                        term,
                        text,
                        f"new commit gate term {term!r} found in {path.relative_to(ROOT)}",
                    )

        gates, _ = devbase._load_gate_context(ROOT, None)
        for key, value in gates.items():
            if key == "profile_checks":
                for check, task in value.items():
                    self.assertNotIn("commit", check.lower())
                    self.assertNotIn("commit", task.lower())
                continue
            for task in value:
                self.assertNotIn("commit", task.lower())

        for path in (ROOT / "core" / "tools.toml", ROOT / "mise.toml"):
            data = tomllib.loads(read(path))
            tool_names = {name.lower() for name in data.get("tools", {})}
            self.assertFalse(
                any("commitlint" in name or "commit-lint" in name for name in tool_names),
                f"commit lint tool pin found in {path.relative_to(ROOT)}",
            )

    def test_multilingual_changelog_rule_is_documented_and_copyable(self):
        fragment = read(FRAGMENT_DIR / "changelog.md")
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
            "### Added",
            "### Changed",
            "### Fixed",
            "### Removed",
            "### Security",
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
            self.assertIn(needle, fragment, f"changelog.md missing {needle!r}")
        for section in CHANGELOG_SECTIONS:
            self.assertIn(f"### {section}", fragment)

        readme = read(FRAGMENT_DIR / "README.md")
        self.assertIn("[changelog.md](changelog.md)", readme)
        self.assertIn("multilingual changelog", readme.lower())
        self.assertIn("Keep a Changelog", readme)
        self.assertIn("no automatic generator", readme.lower())

        root_chooser = read(ROOT / "CHANGELOG.md")
        for needle in (
            "Choose a language",
            "(changelog/en.md)",
            "(changelog/ru.md)",
            "Keep a Changelog",
            "human-written",
            "Conventional Commits 1.0.0",
            "no automatic generator",
            "(templates/planning-rules/changelog.md)",
        ):
            self.assertIn(needle, root_chooser, f"root CHANGELOG.md missing {needle!r}")
        en_changelog = read(ROOT / "changelog" / "en.md")
        ru_changelog = read(ROOT / "changelog" / "ru.md")
        for locale_changelog, switch, other in (
            (en_changelog, "[Русский](ru.md)", "English"),
            (ru_changelog, "[English](en.md)", "Русский"),
        ):
            self.assertIn(switch, locale_changelog)
            self.assertIn(other, locale_changelog)
            self.assertIn("[CHANGELOG.md](../CHANGELOG.md)", locale_changelog)
            self.assertIn("## [Unreleased]", locale_changelog)
            self.assertIn("### Added", locale_changelog)
            self.assertIn("### Changed", locale_changelog)
            self.assertIn("### Security", locale_changelog)
            self.assertIn("Conventional Commits 1.0.0", locale_changelog)
            self.assertIn("(../templates/planning-rules/changelog.md)", locale_changelog)
            headings = re.findall(r"^## (.+)$", locale_changelog, re.MULTILINE)
            self.assertEqual(headings[0], "[Unreleased]")
            self.assertGreater(len(headings), 1)
            versions = set()
            for heading in headings[1:]:
                self.assertRegex(heading, r"^\[\d+\.\d+\.\d+\] - \d{4}-\d{2}-\d{2}$")
                version, released = heading.split(" - ")
                self.assertNotIn(version, versions)
                versions.add(version)
                self.assertEqual(date.fromisoformat(released).isoformat(), released)

        agents = flat(read(ROOT / "AGENTS.md"))
        for needle in (
            "multilingual changelog",
            "changelog/en.md",
            "changelog/ru.md",
            "CHANGELOG.md",
            "docs/README.md",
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
            "bootstrap common skeleton",
            "without invented release tags or versions",
        ):
            self.assertIn(needle, agents, f"AGENTS.md missing changelog needle {needle!r}")

        config = flat(read(ROOT / "openspec" / "config.yaml"))
        for needle in (
            "multilingual changelog",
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
            "human-written",
            "user-visible",
            "never auto-generated",
            "no generator, tool, hook, check or new required gate",
            "templates/planning-rules/changelog.md",
            "bootstrap common skeleton",
            "composed agent instructions",
            "existing history is not rewritten",
        ):
            self.assertIn(
                needle,
                config,
                f"openspec/config.yaml missing changelog needle {needle!r}",
            )

        docs = {
            "en-governance": read(ROOT / "docs" / "en" / "explanation" / "governance.md"),
            "ru-governance": read(ROOT / "docs" / "ru" / "explanation" / "governance.md"),
            "en-planning": read(ROOT / "docs" / "en" / "explanation" / "planning-rules.md"),
            "ru-planning": read(ROOT / "docs" / "ru" / "explanation" / "planning-rules.md"),
            "en-reference": read(ROOT / "docs" / "en" / "reference" / "changelog.md"),
            "ru-reference": read(ROOT / "docs" / "ru" / "reference" / "changelog.md"),
        }
        flat_docs = {name: flat(text) for name, text in docs.items()}
        for name, text in flat_docs.items():
            is_en = name.startswith("en-")
            for needle in (
                "changelog/en.md",
                "changelog/ru.md",
                "CHANGELOG.md",
                "changelog/<locale>.md",
                "language-switch" if is_en else "переключения языка",
                "Keep a Changelog",
                "Unreleased",
                "Added",
                "Changed",
                "Fixed",
                "Removed",
                "Security",
                "Conventional Commits 1.0.0",
                "human-written" if is_en else "написанные вручную",
                "new required gate" if is_en else "новый обязательный гейт",
                "Sync does not manage" if is_en else "Sync не управляет",
            ):
                self.assertIn(
                    needle,
                    text,
                    f"{name} missing changelog needle {needle!r}",
                )
        for name in ("en-governance", "en-planning"):
            self.assertIn(
                "[changelog.md](../../../templates/planning-rules/changelog.md)",
                docs[name],
                f"{name} missing copyable changelog fragment link",
            )
        for name in ("ru-governance", "ru-planning"):
            self.assertIn(
                "[changelog.md](../../../templates/planning-rules/changelog.md)",
                docs[name],
                f"{name} missing copyable changelog fragment link",
            )
        self.assertIn("## Multilingual changelogs", docs["en-governance"])
        self.assertEqual(docs["en-governance"].count("## Multilingual changelogs"), 1)
        self.assertIn("## Мультиязычные журналы изменений", docs["ru-governance"])
        self.assertIn(
            "[Multilingual changelogs](governance.md#multilingual-changelogs)",
            flat_docs["en-planning"],
        )
        self.assertIn(
            "governance.md#мультиязычные-журналы-изменений",
            flat_docs["ru-planning"],
        )
        self.assertIn("never auto-generated", flat_docs["en-governance"])
        self.assertIn("никогда не генерируются автоматически", flat_docs["ru-governance"])
        self.assertIn("invented release", flat_docs["en-governance"])
        self.assertIn("выдуманных тегов или версий", flat_docs["ru-governance"])
        self.assertIn("templates/planning-rules/changelog.md", flat_docs["en-reference"])
        self.assertIn("templates/planning-rules/changelog.md", flat_docs["ru-reference"])
        self.assertIn("bootstrap", flat_docs["en-reference"].lower())
        self.assertIn("bootstrap", flat_docs["ru-reference"].lower())

        for context, text in (
            ("AGENTS.md", read(ROOT / "AGENTS.md")),
            ("openspec/config.yaml", read(ROOT / "openspec" / "config.yaml")),
            ("templates/planning-rules/changelog.md", fragment),
            ("templates/planning-rules/README.md", readme),
            ("CHANGELOG.md", root_chooser),
            ("docs/en/explanation/governance.md", docs["en-governance"]),
            ("docs/ru/explanation/governance.md", docs["ru-governance"]),
            ("docs/en/explanation/planning-rules.md", docs["en-planning"]),
            ("docs/ru/explanation/planning-rules.md", docs["ru-planning"]),
        ):
            for line in text.splitlines():
                lowered = line.lower()
                for term in CHANGELOG_GENERATOR_TERMS:
                    if term in lowered:
                        self.assertTrue(
                            any(marker in f" {lowered} " for marker in NEGATION_MARKERS),
                            f"positive changelog generator claim ({term!r}) in {context}: {line}",
                        )

    def test_changelog_convention_adds_no_gate_task_hook_ci_check_or_tool(self):
        configured_paths = [
            ROOT / ".devbase" / "gates.toml",
            ROOT / "remote" / "taskfile.yml",
            ROOT / "remote" / "lefthook.yml",
            ROOT / "stacks/core/files/.devbase/lefthook.yml.tmpl",
            ROOT / "taskfile.yml",
            ROOT / "lefthook.yml",
            ROOT / "core" / "tools.toml",
            ROOT / "mise.toml",
        ]
        generated_paths = (
            sorted((ROOT / ".github").rglob("*.yml"))
            + sorted((ROOT / ".github").rglob("*.yaml"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("*.yml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("*.yaml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("taskfile.yml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("lefthook.yml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("gates.toml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("config.toml.tmpl"))
            + sorted((ROOT / "templates" / "bootstrap").rglob("mise.toml.tmpl"))
            + sorted((ROOT / "stacks").rglob("*.tmpl"))
            + sorted((ROOT / "stacks").rglob("checks.toml"))
            + sorted((ROOT / "templates" / "hooks").glob("*.yml"))
        )
        for path in (*configured_paths, *generated_paths):
            self.assertTrue(path.is_file(), f"missing config path: {path}")
            lines = [line for line in read(path).splitlines() if not line.lstrip().startswith("#")]
            text = "\n".join(lines).lower()
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                for term in CHANGELOG_GENERATOR_TERMS:
                    self.assertNotIn(
                        term,
                        text,
                        f"changelog generator term {term!r} found in {path.relative_to(ROOT)}",
                    )
                for term in ("changelog", "git-cliff"):
                    self.assertNotIn(
                        term,
                        text,
                        f"changelog tool config found in {path.relative_to(ROOT)}",
                    )

        gates, _ = devbase._load_gate_context(ROOT, None)
        for key, value in gates.items():
            if key == "profile_checks":
                for check, task in value.items():
                    self.assertNotIn("changelog", check.lower())
                    self.assertNotIn("changelog", task.lower())
                continue
            for task in value:
                self.assertNotIn("changelog", task.lower())

        for path in (ROOT / "core" / "tools.toml", ROOT / "mise.toml"):
            data = tomllib.loads(read(path))
            tool_names = {name.lower() for name in data.get("tools", {})}
            self.assertFalse(
                any(
                    "changelog" in name or "git-cliff" in name or "cliff" in name
                    for name in tool_names
                ),
                f"changelog tool pin found in {path.relative_to(ROOT)}",
            )


class ExampleChangeTest(unittest.TestCase):
    def test_example_uses_all_planning_fields(self):
        for name in ("proposal.md", "design.md", "tasks.md"):
            path = EXAMPLE_DIR / name
            self.assertTrue(path.is_file(), f"missing example artifact: {path}")
            self.assertTrue(read(path).strip())

        tasks = read(EXAMPLE_DIR / "tasks.md")
        blocks = task_blocks(tasks)
        self.assertGreaterEqual(
            len(blocks), 2, "example should demonstrate multiple vertical slices"
        )
        for block in blocks:
            lowered = block.lower()
            first_line = block.splitlines()[0]
            for field in REQUIRED_FIELDS:
                self.assertIn(field, lowered, f"task {first_line!r} missing field {field!r}")
            self.assertRegex(
                block,
                r"Owned paths:\s*`[^`]+`",
                f"task {first_line!r} must declare concrete owned paths",
            )

        proposal = read(EXAMPLE_DIR / "proposal.md").lower()
        for heading in ("## why", "## what changes", "## capabilities", "## impact"):
            self.assertIn(heading, proposal)

        design = read(EXAMPLE_DIR / "design.md").lower()
        self.assertIn("## decisions", design)
        self.assertIn("rejected", design)

        combined = "\n".join(
            read(EXAMPLE_DIR / name) for name in ("proposal.md", "design.md", "tasks.md")
        )
        for needle in (
            "openspec-verify-change",
            "opsx verify",
            "CRITICAL",
            "advisory",
            "task fast",
            "task full",
            "openspec validate --all",
            "openspec config profile",
            "openspec update",
            "not a required task gate",
        ):
            self.assertIn(needle, combined, f"example change missing verify needle {needle!r}")

    def test_example_has_delta_spec_with_requirements_and_scenarios(self):
        specs = list((EXAMPLE_DIR / "specs").glob("*/spec.md"))
        self.assertGreaterEqual(len(specs), 1, "example change must include a delta spec")
        for spec in specs:
            text = read(spec)
            self.assertIn("## ADDED Requirements", text)
            self.assertIn("### Requirement:", text)
            self.assertIn("#### Scenario:", text)
            self.assertIn("**WHEN**", text)
            self.assertIn("**THEN**", text)

    @unittest.skipUnless(
        shutil.which("openspec"), "openspec CLI is required to validate the example change"
    )
    def test_example_validates_in_temporary_openspec_project(self):
        with tempfile.TemporaryDirectory(prefix="devbase-example-") as tmp:
            root = Path(tmp)
            (root / "openspec" / "changes").mkdir(parents=True)
            (root / "openspec" / "specs").mkdir(parents=True)
            (root / "openspec" / "config.yaml").write_text(
                "schema: spec-driven\n", encoding="utf-8"
            )
            destination = root / "openspec" / "changes" / "example-change"
            shutil.copytree(EXAMPLE_DIR, destination)
            result = subprocess.run(
                ["openspec", "validate", "--all"],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(
                result.returncode,
                0,
                f"openspec validate --all failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}",
            )
            self.assertIn("example-change", result.stdout)

    def test_repository_changes_are_not_modified_by_example(self):
        active_changes = ROOT / "openspec" / "changes"
        names = {p.name for p in active_changes.iterdir() if p.is_dir()}
        self.assertNotIn("example-change", names)
        archive = ROOT / "openspec" / "changes" / "archive"
        self.assertTrue(
            any(
                path.is_dir() and path.name.endswith("-devbase-foundation")
                for path in archive.iterdir()
            )
        )


if __name__ == "__main__":
    unittest.main()
