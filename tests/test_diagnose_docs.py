"""Localized documentation checks for diagnose guides and JSON examples."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from tests.test_diagnose_protocol import (
    create_diagnose_fixture,
    normalize_document,
    run_diagnose_cli,
    validate_response,
)

ROOT = Path(__file__).resolve().parents[1]
EN_HOWTO = ROOT / "docs" / "en" / "how-to" / "diagnose.md"
RU_HOWTO = ROOT / "docs" / "ru" / "how-to" / "diagnose.md"
EN_REFERENCE = ROOT / "docs" / "en" / "reference" / "diagnostics.md"
RU_REFERENCE = ROOT / "docs" / "ru" / "reference" / "diagnostics.md"
PAGES = (EN_HOWTO, RU_HOWTO, EN_REFERENCE, RU_REFERENCE)


def _fenced_blocks(text: str) -> list[str]:
    return re.findall(r"```[^\n]*\n(.*?)\n```", text, flags=re.DOTALL)


def _links(text: str) -> list[str]:
    return re.findall(r"\[[^\]]+\]\(([^)]+)\)", text)


class DiagnoseDocsTests(unittest.TestCase):
    def test_pages_exist_and_have_language_switches(self) -> None:
        for path in PAGES:
            self.assertTrue(path.is_file(), path)
            self.assertTrue(path.read_text(encoding="utf-8").strip(), path)
        en_howto = EN_HOWTO.read_text(encoding="utf-8")
        ru_howto = RU_HOWTO.read_text(encoding="utf-8")
        en_reference = EN_REFERENCE.read_text(encoding="utf-8")
        ru_reference = RU_REFERENCE.read_text(encoding="utf-8")
        self.assertIn("[Русский](../../ru/how-to/diagnose.md)", en_howto)
        self.assertIn("[English](../../en/how-to/diagnose.md)", ru_howto)
        self.assertIn("[Русский](../../ru/reference/diagnostics.md)", en_reference)
        self.assertIn("[English](../../en/reference/diagnostics.md)", ru_reference)

    def test_localized_fenced_blocks_match(self) -> None:
        for en_path, ru_path in ((EN_HOWTO, RU_HOWTO), (EN_REFERENCE, RU_REFERENCE)):
            self.assertEqual(
                _fenced_blocks(en_path.read_text(encoding="utf-8")),
                _fenced_blocks(ru_path.read_text(encoding="utf-8")),
                f"fenced blocks differ: {en_path.name}/{ru_path.name}",
            )

    def test_local_links_resolve(self) -> None:
        for path in PAGES:
            text = path.read_text(encoding="utf-8")
            for target in _links(text):
                if "://" in target or target.startswith("mailto:"):
                    continue
                relative = target.split("#", 1)[0]
                if not relative:
                    continue
                linked = (path.parent / relative).resolve()
                self.assertTrue(linked.is_file(), f"{path}: broken link {target}")

    def test_documented_content_and_boundaries(self) -> None:
        common_tokens = (
            "scripts/diagnose.py",
            "--project",
            "--request-id",
            "--verbose",
            "schema_version",
            "operation",
            "producer",
            "devbase-diagnose",
            "capabilities",
            "request_id",
            "status",
            "complete",
            "diagnostics",
            "NEIGHBOR_INCOMPATIBLE",
            "NEIGHBOR_UNKNOWN",
            "core.hooksPath",
            "gofmt",
            "unknown",
            "safe_to_continue",
        )
        for path in PAGES:
            text = path.read_text(encoding="utf-8")
            for token in common_tokens:
                self.assertIn(token, text, f"{path}: missing {token}")
        for path in (EN_REFERENCE, RU_REFERENCE):
            text = path.read_text(encoding="utf-8")
            for token in ("scope", "data", "retryable", "requires_user"):
                self.assertIn(token, text, f"{path}: missing {token}")
        for path in (EN_HOWTO, EN_REFERENCE):
            text = path.read_text(encoding="utf-8")
            self.assertIn("Task", text)
            self.assertIn("exit", text.lower())
        for path in (RU_HOWTO, RU_REFERENCE):
            text = path.read_text(encoding="utf-8")
            self.assertIn("Task", text)
            self.assertIn("код", text.lower())
        for path in (EN_REFERENCE, RU_REFERENCE):
            text = path.read_text(encoding="utf-8")
            for token in (
                "TASKFILE_MISSING",
                "MANIFEST_INVALID",
                "TOOL_MISSING",
                "NEIGHBOR_INCOMPATIBLE",
                "UNKNOWN_FACT",
                "INVALID_REQUEST",
                "INTERNAL_ERROR",
                "taskfile",
                "config",
                "manifest",
                "gates",
                "tools",
                "neighbor",
            ):
                self.assertIn(token, text, f"{path}: missing {token}")

    def test_json_examples_match_real_cli_output_and_locations(self) -> None:
        self.assertTrue((ROOT / "scripts" / "diagnose.py").is_file())
        with tempfile.TemporaryDirectory(prefix="devbase-diagnose-docs-") as raw:
            base = Path(raw)
            ok_fixture = create_diagnose_fixture(base / "ok", include_gofmt=True)
            ok_result = run_diagnose_cli(ok_fixture, "req-cli-ok", verbose=False)
            ok_doc = validate_response(
                ok_result.returncode,
                ok_result.stdout,
                "req-cli-ok",
                project_input=str(ok_fixture["project"]),
                project_resolved=str(ok_fixture["project"].resolve()),
                verbose=False,
            )
            self.assertEqual(ok_result.returncode, 0)
            self.assertEqual(ok_doc["status"], "ok")
            self.assertIs(ok_doc["complete"], True)
            self.assertIn(
                {"name": "gofmt", "state": "found"},
                ok_doc["data"]["available"]["tools"],
            )
            self.assertFalse(ok_fixture["marker"].exists())

            issue_fixture = create_diagnose_fixture(base / "issues", include_gofmt=False)
            self.assertTrue((issue_fixture["trap_bin"] / "go").is_file())
            self.assertFalse((issue_fixture["trap_bin"] / "gofmt").exists())
            issue_result = run_diagnose_cli(issue_fixture, "req-cli-issues", verbose=True)
            issue_doc = validate_response(
                issue_result.returncode,
                issue_result.stdout,
                "req-cli-issues",
                project_input=str(issue_fixture["project"]),
                project_resolved=str(issue_fixture["project"].resolve()),
                verbose=True,
            )
            self.assertEqual(issue_result.returncode, 1)
            self.assertEqual(issue_doc["status"], "issues")
            self.assertIs(issue_doc["complete"], True)
            self.assertIn(
                {"name": "gofmt", "state": "missing"},
                issue_doc["data"]["available"]["tools"],
            )
            self.assertIn(
                {"name": "task", "state": "found"},
                issue_doc["data"]["available"]["tools"],
            )
            self.assertIn(
                "tool:gofmt:missing",
                [item["fact"] for item in issue_doc["diagnostics"]],
            )
            self.assertNotIn(
                "tool:go:missing",
                [item["fact"] for item in issue_doc["diagnostics"]],
            )
            self.assertFalse(issue_fixture["marker"].exists())

            expected = [
                normalize_document(
                    ok_doc, project=ok_fixture["project"], request_id="req-accept-001"
                ),
                normalize_document(
                    issue_doc,
                    project=issue_fixture["project"],
                    request_id="req-accept-002",
                ),
            ]
            for path in (EN_REFERENCE, RU_REFERENCE):
                text = path.read_text(encoding="utf-8")
                blocks = re.findall(r"```json\n(.*?)\n```", text, flags=re.DOTALL)
                self.assertEqual(len(blocks), 2, path)
                documents = [json.loads(block) for block in blocks]
                self.assertEqual(documents, expected, f"documented examples diverged: {path}")
                for block, document in zip(blocks, documents, strict=True):
                    returncode = 1 if document["status"] in ("issues", "unknown") else 0
                    validate_response(
                        returncode,
                        block,
                        document["request_id"],
                        project_input=document["data"]["requested"]["project"],
                        project_resolved=document["scope"]["project"],
                        verbose=document["scope"]["verbose"],
                    )
        en_blocks = re.findall(
            r"```json\n(.*?)\n```", EN_REFERENCE.read_text(encoding="utf-8"), flags=re.DOTALL
        )
        ru_blocks = re.findall(
            r"```json\n(.*?)\n```", RU_REFERENCE.read_text(encoding="utf-8"), flags=re.DOTALL
        )
        self.assertEqual(en_blocks, ru_blocks)


if __name__ == "__main__":
    unittest.main()
