"""Offline behavior checks for the advisory license adapter."""

import gzip
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "packs/licenses/license_policy.py"
spec = importlib.util.spec_from_file_location("license_adapter", SCRIPT)
assert spec and spec.loader
pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)


def populate_demo(root):
    for path in (REPO_ROOT / "tests/fixtures/licenses/audit").glob("*.in"):
        shutil.copyfile(path, root / path.stem)
    template = SCRIPT.with_name("LICENSE.tmpl").read_text()
    (root / "LICENSE").write_text(
        template.replace("@@CONFIG:license.copyright_holder@@", "Example").replace(
            "@@CONFIG:license.copyright_year@@", "2026"
        )
    )


class TestInventoryProbe:
    def test_inventory_and_release_evidence_are_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            populate_demo(root)
            evidence = json.loads((root / "release.spdx.json").read_text())
            packages = {p["SPDXID"]: p for p in evidence["packages"]}
            assert (
                packages["SPDXRef-B"]["licenseConcluded"]
                == packages["SPDXRef-Tool"]["licenseConcluded"]
            )
            assert {r["relationshipType"] for r in evidence["relationships"]} == {
                "STATIC_LINK",
                "BUILD_TOOL_OF",
            }
            assert "ruff" in (root / "mise.toml").read_text()
            assert "ruff" not in (root / "package-lock.json").read_text()


def result(*pkgs, source="package-lock.json"):
    return {
        "Target": source,
        "Packages": [
            {"Name": name, "Version": "1.0.0", "Licenses": [grant]} for name, grant in pkgs
        ],
    }


class TestAdvisory:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path):
        self.root = tmp_path
        populate_demo(self.root)
        self.data: dict[str, Any] = {
            "Trivy": {"Version": "0.77.0"},
            "Results": [
                {"Target": "loose", "Licenses": [{"Name": "MIT", "FilePath": "LICENSE"}]},
                result(
                    ("input-b", "GPL-3.0-only"),
                    ("input-a", "MIT"),
                    ("private-test-tool", "GPL-3.0-only"),
                    ("input-c", "LicenseRef-Probe"),
                ),
            ],
        }
        self.release = self.root / "release.spdx.json"

    def report(self):
        stream = io.StringIO()
        with redirect_stdout(stream):
            assert pack.main(["licenses", "--project", str(self.root)]) == 0
        return stream.getvalue()

    def sample(self):
        def row(project, _problems):
            if not project:
                return {}
            assert project == "MIT"
            return {
                "MIT": {"compatibility": "Same"},
                "GPL-3.0-only": {"compatibility": "No"},
                "BlueOak-1.0.0": {"compatibility": "Yes"},
                "GPL-2.0-only WITH Classpath-exception-2.0": {"compatibility": "No"},
                "Apache-2.0 OR MIT": {"compatibility": "Yes"},
                "GPL-3.0-only AND MIT": {"compatibility": "No"},
            }

        with (
            patch.object(pack, "scan", return_value=self.data),
            patch.object(pack, "matrix_row", row),
        ):
            return self.report()

    def test_expressions_are_unknown_even_for_an_exact_matrix_key(self, subtests):
        for expression in (
            "Apache-2.0 OR MIT",
            "GPL-3.0-only AND MIT",
            "GPL-2.0-only WITH Classpath-exception-2.0",
        ):
            with subtests.test(expression=expression):
                self.data["Results"][1] = result(("probe", expression))
                report = self.sample()
                assert "distribution unknown] unknown" in report
                assert "Coverage: incomplete" in report
                assert pack.matrix_row(expression, set()) == {}
        self.data["Results"][1] = result(("probe", "BlueOak-1.0.0"))
        assert "if combined: compatible" in self.sample()

    def test_snapshot_identity_and_direction(self):
        data = gzip.decompress(pack.MATRIX.read_bytes())
        assert hashlib.sha256(data).hexdigest() == pack.MATRIX_SHA256
        rows = {r["name"]: r["compatibilities"] for r in json.loads(data)["licenses"]}
        assert next(p["compatibility"] for p in rows["MIT"] if p["name"] == "GPL-3.0-only") == "No"
        assert next(p["compatibility"] for p in rows["GPL-3.0-only"] if p["name"] == "MIT") == "Yes"

    def test_scoped_report_and_ignored_legacy_settings(self, monkeypatch):
        monkeypatch.setenv(
            "DEVBASE_LICENSE_JSON",
            json.dumps(
                {
                    "policy": {"deny": ["MIT"]},
                    "compatibility": {"mode": "mit-v1"},
                    "inventory": {"required_locks": ["absent/uv.lock"]},
                }
            ),
        )
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        text = self.sample()
        for value in (
            "Project: MIT",
            "Release: audit-demo 0.0.1",
            "input-b@1.0.0",
            "STATIC_LINK] conflict",
            "BUILD_TOOL_OF] tool use",
            "compatible",
            "distribution unknown] unknown",
            "license.policy",
            "license.compatibility",
            "absent/uv.lock",
            "development tool ruff",
            "Coverage: incomplete",
        ):
            assert value in text
        assert "DENIED" not in text
        assert before == {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_same_input_reclassified_as_build_tool(self):
        data = json.loads(self.release.read_text())
        data["relationships"][1] = {
            "spdxElementId": "SPDXRef-B",
            "relationshipType": "BUILD_TOOL_OF",
            "relatedSpdxElement": "SPDXRef-Application",
        }
        self.release.write_text(json.dumps(data))
        text = self.sample()
        assert "conflict" not in text
        assert text.count("BUILD_TOOL_OF] tool use") == 2

    def test_build_tool_role_does_not_hide_unassessed_expression(self):
        expression = "GPL-2.0-only WITH Classpath-exception-2.0"
        data = json.loads(self.release.read_text())
        data["packages"] = [
            p for p in data["packages"] if p["SPDXID"] in {"SPDXRef-Tool", "SPDXRef-Application"}
        ]
        data["packages"][1]["licenseConcluded"] = expression
        data["relationships"] = [
            r for r in data["relationships"] if r["relationshipType"] == "BUILD_TOOL_OF"
        ]
        self.release.write_text(json.dumps(data))
        (self.root / "mise.toml").unlink()
        self.data["Results"][1] = result(("private-test-tool", expression))
        report = self.sample()
        assert "BUILD_TOOL_OF] unknown" in report
        assert "Coverage: incomplete" in report

    def test_invalid_release_identity_cannot_establish_a_conflict(self):
        data = json.loads(self.release.read_text())
        data["packages"][0]["name"] = None
        self.release.write_text(json.dumps(data))
        report = self.sample()
        assert "invalid release.spdx.json" in report
        assert "STATIC_LINK] conflict" not in report

    def test_tool_can_also_have_an_unsupported_release_role(self):
        data = json.loads(self.release.read_text())
        data["relationships"].append(
            {
                "spdxElementId": "SPDXRef-Application",
                "relationshipType": "DYNAMIC_LINK",
                "relatedSpdxElement": "SPDXRef-Tool",
            }
        )
        self.release.write_text(json.dumps(data))
        report = self.sample()
        assert "unsupported release relationship: DYNAMIC_LINK" in report
        assert "tool use documented; distribution unverified" in report
        assert "Coverage: incomplete" in report

    def test_stale_release_or_unobserved_terms_do_not_decide_distribution(self):
        data = json.loads(self.release.read_text())
        data["packages"][0]["licenseConcluded"] = "Apache-2.0"
        self.release.write_text(json.dumps(data))
        text = self.sample()
        assert "grant mismatch" in text
        assert "if combined: conflict" in text
        self.data["Results"].pop(0)
        text = self.sample()
        assert "missing or ambiguous project grant" in text
        assert "conflict" not in text

    def test_duplicates_keep_paths_and_targets_without_assuming_release(self):
        records = []
        for i in range(31):
            row = result(("input-b", "GPL-3.0-only"), source=f"owner{i // 2}/package-lock.json")
            row["Packages"][0]["Platform"] = "x64" if i % 2 else "arm64"
            records.append(row)
        self.data["Results"][1:] = records
        text = self.sample()
        assert text.count("if combined: conflict") == 1
        assert text.count("/package-lock.json (") == 31
        assert "arm64" in text
        assert "x64" in text
        assert "ambiguous release mapping" in text

    def test_invalid_packages_keep_valid_findings(self):
        self.data["Results"] += [None, {"Target": "bad", "Packages": [None]}]
        (self.root / "bun.lock").touch()
        text = self.sample()
        assert "invalid package record" in text
        assert "unsupported Bun" in text
        assert "STATIC_LINK] conflict" in text

    def test_missing_or_damaged_snapshot_preserves_inventory(self, subtests):
        damaged = self.root / "bad.gz"
        for raw in (None, b"broken", gzip.compress(b'{"licenses":[]}')):
            if raw is not None:
                damaged.write_bytes(raw)
            with (
                subtests.test(raw=raw),
                patch.object(pack, "MATRIX", damaged),
                patch.object(pack, "scan", return_value=self.data),
            ):
                text = self.report()
                assert "OSADL snapshot missing or invalid" in text
                assert "input-b@1.0.0" in text
                assert "Coverage: incomplete" in text

    def test_missing_or_failed_jq_does_not_veto_or_leak_output(self, subtests):
        with (
            patch.object(pack, "scan", return_value=self.data),
            patch.dict(os.environ, PATH=str(self.root)),
            patch.object(pack, "TIMEOUT", 0.5),
        ):
            tool = self.root / "jq"
            for body in (None, "echo private >&2; exit 9", "echo invalid", "exec /bin/sleep 3"):
                if body:
                    tool.write_text(
                        '#!/bin/sh\nif [ "$1" = "--version" ]; then echo jq-test; exit 0; fi\n'
                        + body
                        + "\n"
                    )
                    tool.chmod(0o755)
                with subtests.test(body=body):
                    text = self.report()
                    assert "jq unavailable" in text
                    assert "input-b@1.0.0" in text
                    assert "private\n" not in text
                    assert "Coverage: incomplete" in text
                    assert "] conflict" not in text

    def test_scanner_errors_stay_visible_without_leaking_diagnostics(self, subtests):
        with patch.dict(
            os.environ, PATH=str(self.root), TRIVY_SERVER="invalid", TRIVY_CONFIG="invalid"
        ):
            assert "Trivy unavailable" in self.report()
            tool = self.root / "trivy"
            for body, reason in [
                ("echo private >&2; exit 7", "Trivy exited 7"),
                ("echo private", "invalid or oversized"),
                ('echo "0123456789"', "invalid or oversized"),
                ("exec /bin/sleep 3", "Trivy timeout"),
            ]:
                with (
                    subtests.test(reason=reason),
                    patch.object(pack, "TIMEOUT", 0.5),
                    patch.object(pack, "MAX_JSON", 8),
                ):
                    tool.write_text(
                        '#!/bin/sh\n[ -z "$TRIVY_SERVER$TRIVY_CONFIG" ] || exit 8\n' + body + "\n"
                    )
                    tool.chmod(0o755)
                    text = self.report()
                    assert reason in text
                    assert "private" not in text
                    assert "missing inventory: package-lock.json" in text
                    assert "incomplete" in text

    def test_cancellation_is_not_an_audit_warning(self):
        with (
            patch.object(pack, "scan", side_effect=KeyboardInterrupt),
            pytest.raises(KeyboardInterrupt),
        ):
            self.report()

    def test_public_cli_returns_success_even_without_scanner(self):
        proc = subprocess.run(
            [sys.executable, "-I", "-B", SCRIPT, "licenses", "--project", self.root],
            env={"PATH": str(self.root)},
            text=True,
            capture_output=True,
            check=True,
        )
        assert "Trivy unavailable" in proc.stdout
        assert "advisory" in proc.stdout
