import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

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
    "task-record.fragment.md",
    "change-record.fragment.md",
]


def read(path):
    return path.read_text(encoding="utf-8")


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
