"""Offline tests for the standalone DevBase license policy pack."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tests.remote_target import target_args

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "packs" / "licenses" / "license_policy.py"


def _load_devbase_module():
    spec = importlib.util.spec_from_file_location("pack_license_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DEVBASE = _load_devbase_module()


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / ".devbase/config.toml"
        self.config.parent.mkdir()
        self.config.write_text("")
        self.source = self.root / "src"
        self.source.mkdir()
        (self.source / "main.js").write_text("export default 1\n")
        self.license = self.root / "LICENSE"
        self.license.write_text(
            SCRIPT.with_name("LICENSE.tmpl")
            .read_text()
            .replace("@@CONFIG:license.copyright_holder@@", "Example")
            .replace("@@CONFIG:license.copyright_year@@", "2026")
        )
        self.dist = self.root / "dist"
        self.policy = DEVBASE.load_license_policy(SCRIPT.with_name("license-policy.toml"))
        self.packages = []

    def assess(self, prepare=False):
        stream = io.StringIO()
        with (
            redirect_stdout(stream),
            patch.object(DEVBASE, "_build_license_inventory", return_value=self.packages),
        ):
            code = DEVBASE.main(
                [
                    "licenses",
                    "--project",
                    str(self.root),
                    "--format",
                    "json",
                    *(["--prepare"] if prepare else []),
                ]
            )
        report = json.loads(stream.getvalue())
        self.assertEqual(code, int(not report["ok"]))
        return report

    def review(self):
        preview = self.assess(True)
        self.assertFalse(preview["ok"])
        self.assertEqual(preview["project_license"], "MIT")
        self.assertIn("candidate", preview, preview["gaps"])
        self.config.write_text(
            "[license.compatibility]\n"
            + "".join(f"{k} = {json.dumps(v)}\n" for k, v in preview["candidate"].items())
        )

    def build(self):
        shutil.copytree(self.source, self.dist)
        shutil.copyfile(self.license, self.dist / "LICENSE")

    def test_project_and_delivery_are_independent(self):
        self.review()
        self.assertIn("missing_evidence", self.assess()["gaps"][0])
        self.build()
        self.assertTrue(self.assess()["ok"])
        (self.dist / "extra").write_text("unexpected")
        self.assertFalse(self.assess()["ok"])
        (self.dist / "extra").unlink()
        (self.dist / "main.js").write_text("changed")
        self.assertFalse(self.assess()["ok"])
        shutil.copyfile(self.source / "main.js", self.dist / "main.js")
        (self.dist / "LICENSE").unlink()
        self.assertEqual(self.assess()["delivery"], "ACTION_REQUIRED")
        self.assertEqual(self.assess(True)["delivery"], "REVIEW_REQUIRED")
        self.license.write_text("MIT License\n")
        self.assertEqual(self.assess()["project_license"], "UNKNOWN")

    def test_no_default_or_implicit_migration(self):
        self.build()
        self.assertEqual(self.assess()["schema_version"], 1)
        self.review()
        self.config.write_text(self.config.read_text().replace("mit-v1", "other"))
        self.assertFalse(self.assess()["ok"])
        self.review()
        (self.root / "pyproject.toml").write_text('[project]\nlicense = "GPL-3.0-only"\n')
        self.assertIn("conflicting", str(self.assess()["gaps"]))
        self.config.write_text(
            '[license.inventory]\nrequired_locks = ["sub/uv.lock"]\n[license.compatibility]\n'
        )
        self.assertIn("sub/uv.lock", str(self.assess()["gaps"]))

    def test_independent_spdx_decisions(self):
        config = DEVBASE.load_project_config(self.root)

        def find(expression, use="PRIVATE_CHECK"):
            p = DEVBASE.LicensePackage("npm", "tool", "1", (expression,))
            return DEVBASE._finding(p, config, self.policy, use, True, "SATISFIED")

        for token in ("GPL-3.0-only", "LGPL-2.1-or-later", "LGPL-3.0-or-later", "MPL-2.0 AND MIT"):
            self.assertEqual(find(token)["decision"], "SATISFIED")
            self.assertEqual(find(token)["selected_license"], token)
        self.assertEqual(find("GPL-3.0-only", "GPL_COMBINATION_MIT_ONLY")["decision"], "CONFLICT")
        self.assertEqual(find("MIT OR GPL-3.0-only")["selected_license"], "MIT")
        self.assertEqual(find("MIT AND Unlisted")["decision"], "UNKNOWN")
        self.assertEqual(find("MIT WITH Unlisted")["decision"], "UNKNOWN")
        self.assertEqual(find("MIT OR")["decision"], "UNKNOWN")
        self.assertIn("network", find("AGPL-3.0-only", "SERVICE")["reason"])
        self.assertIn("relinking", find("LGPL-2.1-or-later", "EXECUTABLE")["reason"])
        self.assertIn("unsupported_rule", find("Apache-2.0", "SOURCE")["reason"])
        config["license"]["policy"]["deny"] = ["GPL-3.0-only"]
        self.assertEqual(find("MIT OR GPL-3.0-only")["decision"], "POLICY_BLOCKED")
        config["license"]["policy"]["exceptions"] = [
            {"package": "npm:tool@1", "license": "UNKNOWN", "reason": "legacy"}
        ]
        self.assertEqual(find("UNKNOWN")["decision"], "UNKNOWN")

    def test_explicit_source_grants_are_not_inherited_from_root(self):
        self.review()
        source = self.source / "main.js"
        source.write_text("// SPDX-License-Identifier: GPL-3.0-only\n")
        self.build()
        for prepare in (False, True):
            report = self.assess(prepare)
            self.assertNotIn("candidate", report)
            self.assertEqual(report["delivery"], "REVIEW_REQUIRED")
            self.assertIn("src/main.js", str(report["gaps"]))
        source.write_text("/* SPDX-License-Identifier: MIT */\n")
        self.review()
        nested = self.source / "nested"
        nested.mkdir()
        (nested / "LICENSE.txt").write_text("Separate grant")
        self.assertIn("src/nested/LICENSE.txt", str(self.assess(True)["gaps"]))

    def test_unknown_precedence_does_not_depend_on_operand_order(self):
        config = DEVBASE.load_project_config(self.root)

        def result(term, use="UNRESOLVED"):
            package = DEVBASE.LicensePackage("npm", "check", "1", (term,))
            return DEVBASE._finding(package, config, self.policy, use, True, "SATISFIED")[
                "decision"
            ]

        for term in (
            "MIT AND OtherLicense",
            "OtherLicense AND MIT",
            "(MIT OR Apache-2.0) AND OtherLicense",
            "(OtherLicense OR OtherLicense2) AND MIT",
            "(MIT AND OtherLicense) OR (OtherLicense2 AND ISC)",
        ):
            self.assertEqual(result(term), "UNKNOWN", term)
        for term in ("(MIT AND OtherLicense) OR ISC", "ISC OR (OtherLicense AND MIT)"):
            self.assertEqual(result(term), "REVIEW_REQUIRED")
            self.assertEqual(result(term, "PRIVATE_CHECK"), "SATISFIED")

    def test_mixed_owner_advice_and_nested_private_npm(self):
        self.npm(["MIT"])
        site = self.root / "site"
        site.mkdir()
        for path in ("package.json", "package-lock.json", "node_modules", "compliance"):
            (self.root / path).rename(site / path)
        (self.root / "pyproject.toml").write_text('[project]\nname = "sample"\nlicense = "MIT"\n')
        self.packages = [
            DEVBASE.LicensePackage("npm", "check", "1.0.0", ("MIT",), lock="site/package-lock.json")
        ]
        self.review()
        self.build()
        result = self.assess()
        self.assertTrue(result["ok"], result["gaps"])
        self.assertEqual(result["findings"][0]["use"], "NO_CONVEYANCE")
        self.packages.append(
            DEVBASE.LicensePackage(
                "pypi", "tool", "1", ("MIT",), source="python-env", lock="uv.lock"
            )
        )
        (self.root / "uv.lock").write_text("version = 1\n")
        self.review()
        result = self.assess()
        self.assertFalse(result["ok"])
        self.assertIn("unsupported_rule: uv.lock", str(result["gaps"]))
        self.assertIn("deployed wheels", str(result["groups"]))
        self.assertEqual(result["owners"]["uv.lock"]["sources"], ["python-env"])
        shutil.rmtree(self.source)
        shutil.rmtree(self.dist)
        report = self.assess(True)
        self.assertNotIn("candidate", report)
        self.assertIn("site/package-lock.json", str(report["groups"]))
        self.assertNotIn("provide a regular directory", str(report["gaps"]))
        self.assertNotIn("CONFLICT", str(report))

    def test_pins_links_and_embedded_assets(self):
        self.review()
        self.build()
        (self.source / "main.js").write_text("changed")
        (self.dist / "main.js").write_text("changed")
        self.assertFalse(self.assess()["ok"])
        (self.dist / "main.js").unlink()
        (self.dist / "main.js").symlink_to(self.source / "main.js")
        self.review()
        self.assertFalse(self.assess()["ok"])
        for name in ("Inter.woff2", "libsndfile.so.1"):
            (self.source / name).write_bytes(b"asset")
        result = self.assess()
        self.assertFalse(result["ok"])
        for name in ("Inter.woff2", "libsndfile.so.1"):
            self.assertIn(name, str(result["gaps"]))

    def test_owners_and_targets_cannot_share_clearance(self):
        self.npm(["GPL-3.0-only"])
        self.review()
        self.build()
        self.assertTrue(self.assess()["ok"])
        for lock in ("android/a/Cargo.lock", "android/b/Cargo.lock", "desktop/Cargo.lock"):
            self.packages.append(
                DEVBASE.LicensePackage("cargo", "option-ext", "0.2.0", ("MPL-2.0",), lock=lock)
            )
        self.packages.append(
            DEVBASE.LicensePackage(
                "npm", "check", "1.0.0", ("GPL-3.0-only",), lock="site/package-lock.json"
            )
        )
        self.review()
        result = self.assess()
        self.assertFalse(result["ok"])
        self.assertEqual(
            [f["decision"] for f in result["findings"]], ["SATISFIED"] + ["REVIEW_REQUIRED"] * 4
        )

    def test_tool_requires_observed_run(self):
        self.npm(["GPL-3.0-only"])
        self.review()
        self.build()
        (self.root / "compliance/tool.log").unlink()
        self.assertFalse(self.assess()["ok"])

    def npm(self, terms, android=False):
        # Substitute a compact fixture reference instead of vendoring MPL text.
        reference = patch.object(DEVBASE, "_MPL_TEXT", DEVBASE._digest(b"fixture MPL"))
        reference.start()
        self.addCleanup(reference.stop)
        entries = {"": {"devDependencies": {"check": "1.0.0"}}}
        deps = {f"dep{i}": "1.0.0" for i in range(1, len(terms))}
        (self.root / "package.json").write_text(
            json.dumps({**entries[""], "scripts": {"check": "check src"}})
        )
        (self.root / "compliance").mkdir()
        (self.root / "compliance/tool.log").write_text("> check src\n")
        cache = patch.dict(os.environ, NPM_CONFIG_CACHE=str(self.root / "cache"))
        cache.start()
        self.addCleanup(cache.stop)
        for i, term in enumerate(terms):
            name = f"dep{i}" if i else "check"
            manifest = {"name": name, "version": "1.0.0", "license": term}
            if not i:
                manifest.update(bin={"check": "index.js"})
                manifest["optionalDependencies" if android else "dependencies"] = deps
            elif android:
                manifest["os"] = ["android"]
            path = "node_modules/" + name
            folder = self.root / path
            folder.mkdir(parents=True)
            buffer = io.BytesIO()
            with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
                files = {
                    "package.json": json.dumps(manifest),
                    "LICENSE": "fixture MPL" if "MPL-2.0" in term else f"original {term} terms",
                    "index.js": "export default 1",
                }
                if "MIT" in term:
                    files["LICENSE-MIT"] = self.license.read_text()
                for file, content in files.items():
                    (folder / file).write_text(content)
                    member = tarfile.TarInfo("package/" + file)
                    member.size = len(content)
                    archive.addfile(member, io.BytesIO(content.encode()))
            raw = buffer.getvalue()
            digest = hashlib.sha512(raw).digest()
            h = digest.hex()
            dest = self.root / "cache/_cacache/content-v2/sha512" / h[:2] / h[2:4] / h[4:]
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
            entries[path] = {
                **manifest,
                "dev": True,
                "integrity": "sha512-" + base64.b64encode(digest).decode(),
            }
            self.packages.append(
                DEVBASE.LicensePackage("npm", name, "1.0.0", (term,), lock="package-lock.json")
            )
        (self.root / "package-lock.json").write_text(
            json.dumps({"lockfileVersion": 3, "packages": entries})
        )

    def test_site_bulk_preparation(self):
        permissive = [
            "Apache-2.0",
            "BSD-2-Clause",
            "BSD-3-Clause",
            "ISC",
            "BlueOak-1.0.0",
            "CC0-1.0",
            "0BSD",
        ]
        self.npm((permissive * 6)[:41] + ["LGPL-3.0-or-later"] * 14)
        self.review()
        preview = self.assess(True)
        self.assertEqual(list(preview["groups"].values()), [55])
        self.build()
        final = self.assess()
        self.assertTrue(final["ok"], final["gaps"])
        self.assertEqual(len(final["findings"]), 55)
        self.assertTrue(all(f["use"] == "NO_CONVEYANCE" for f in final["findings"]))
        (self.root / "node_modules/dep2/LICENSE").write_text("different")
        self.assertFalse(self.assess()["ok"])

    def test_excluded_target_and_expansion(self):
        self.npm(["MIT", "LGPL-3.0-or-later"], android=True)
        path = self.root / "package-lock.json"
        doc = json.loads(path.read_text())
        doc["packages"]["node_modules/dep1"].update(optional=True, os=["android"])
        path.write_text(json.dumps(doc))
        shutil.rmtree(self.root / "node_modules/dep1")
        self.config.write_text('[license.compatibility]\ntargets = ["linux-x64"]\n')
        self.review()
        self.build()
        result = self.assess()
        self.assertTrue(result["ok"])
        self.assertEqual(result["findings"][1]["use"], "NOT_APPLICABLE")
        self.config.write_text(
            self.config.read_text().replace('["linux-x64"]', '["linux-x64","android-arm64"]')
        )
        self.assertFalse(self.assess()["ok"])

    def test_mpl_binary_requires_matching_source_and_notices(self):
        self.npm(["MPL-2.0"])
        self.ship("EXECUTABLE")
        self.assertNotIn("candidate", self.assess(True))
        pair = self.approve_binary()
        self.review()
        self.build()
        build = self.root / "build"
        build.mkdir()
        (build / "check").write_bytes(b"fixture")
        origin = self.root / "node_modules/check"
        (build / "check.json").write_text(
            json.dumps({"source": DEVBASE._file_map(origin), "binary": DEVBASE._digest(b"fixture")})
        )
        target = self.root / "dist/vendor/check"
        shutil.copytree(origin, target / "source")
        (target / "binary").write_bytes(b"fixture")
        (target / "SOURCE").write_text(
            "Corresponding source and terms are in source/ at no additional charge.\n"
        )

        def inspect():
            return DEVBASE._component_delivery(
                self.root, "check", "EXECUTABLE", DEVBASE._file_map(self.dist), pair
            )

        self.assertEqual(inspect()["status"], "SATISFIED")
        self.assertTrue(self.assess()["ok"])
        original_record = (build / "check.json").read_bytes()
        (build / "check").write_bytes(b"replacement")
        (target / "binary").write_bytes(b"replacement")
        (build / "check.json").write_text(
            json.dumps(
                {"source": DEVBASE._file_map(origin), "binary": DEVBASE._digest(b"replacement")}
            )
        )
        report = self.assess()
        self.assertEqual(report["delivery"], "REVIEW_REQUIRED")
        self.assertIn("verify build provenance", str(report["gaps"]))
        self.approve_binary(b"replacement")
        self.assertFalse(self.assess()["ok"])
        self.approve_binary()
        (build / "check").write_bytes(b"fixture")
        (target / "binary").write_bytes(b"fixture")
        (build / "check.json").write_bytes(original_record)
        (target / "source/index.js").write_text("modified")
        with self.assertRaises(DEVBASE.DevbaseError):
            inspect()
        self.assertEqual(self.assess()["delivery"], "REVIEW_REQUIRED")
        shutil.copyfile(origin / "index.js", target / "source/index.js")
        (target / "source/LICENSE").unlink()
        self.assertEqual(inspect()["status"], "ACTION_REQUIRED")
        self.assertEqual(self.assess()["delivery"], "ACTION_REQUIRED")
        shutil.rmtree(target / "source")
        self.assertEqual(inspect()["status"], "ACTION_REQUIRED")

    def approve_binary(self, binary=b"fixture"):
        pair = {
            "source_sha256": DEVBASE._fingerprint(
                DEVBASE._file_map(self.root / "node_modules/check")
            ),
            "binary_sha256": DEVBASE._digest(binary),
        }
        (self.root / "compliance/binaries.json").write_text(json.dumps({"check": pair}))
        return pair

    def ship(self, kind):
        lock = self.root / "package-lock.json"
        doc = json.loads(lock.read_text())
        root = {"dependencies": {"check": "1.0.0"}}
        doc["packages"][""] = root
        doc["packages"]["node_modules/check"].pop("dev")
        lock.write_text(json.dumps(doc))
        (self.root / "package.json").write_text(json.dumps(root))
        (self.root / "compliance/components.json").write_text(json.dumps({"check": kind}))

    def test_separate_source_copy(self):
        self.npm(["MPL-2.0 AND MIT"])
        self.ship("SOURCE")
        self.review()
        self.build()
        target = self.dist / "vendor/check/source"
        shutil.copytree(self.root / "node_modules/check", target)
        self.assertTrue(self.assess()["ok"])
        (target / "LICENSE").unlink()
        self.assertEqual(self.assess()["delivery"], "ACTION_REQUIRED")

    def test_gpl_conflict_requires_actual_exclusive_terms(self):
        self.npm(["GPL-3.0-only"])
        self.ship("GPL_COMBINATION_MIT_ONLY")
        self.approve_binary()
        self.review()
        self.build()
        build = self.root / "build"
        build.mkdir()
        (build / "check").write_bytes(b"fixture")
        (build / "check.json").write_text(
            json.dumps(
                {
                    "source": DEVBASE._file_map(self.root / "node_modules/check"),
                    "binary": DEVBASE._digest(b"fixture"),
                }
            )
        )
        target = self.dist / "vendor/check"
        target.mkdir(parents=True)
        (target / "binary").write_bytes(b"fixture")
        self.assertEqual(self.assess()["delivery"], "REVIEW_REQUIRED")
        (target / "TERMS").write_text("This entire work is licensed solely under MIT.\n")
        self.assertEqual(self.assess()["delivery"], "CONFLICT")


class LicensePolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-pack-license-test-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.policy_path = self.base / "license-policy.toml"
        shutil.copyfile(
            REPO_ROOT / "packs" / "licenses" / "license-policy.toml",
            self.policy_path,
        )
        self.policy = DEVBASE.load_license_policy(self.policy_path)
        self.config = self.make_config()

    def make_config(
        self,
        *,
        allow: list[str] | None = None,
        deny: list[str] | None = None,
        exceptions: list[dict[str, str]] | None = None,
    ) -> dict:
        return {
            "license": {
                "policy": {
                    "allow": list(allow or []),
                    "deny": list(deny or []),
                    "exceptions": [dict(item) for item in (exceptions or [])],
                },
            },
        }

    def write_config(self, config: dict, path: Path) -> None:
        policy = config["license"]["policy"]
        lines = [
            "[license.policy]",
            f"allow = {json.dumps(policy['allow'])}",
            f"deny = {json.dumps(policy['deny'])}",
        ]
        for exception in policy["exceptions"]:
            lines.extend(
                [
                    "",
                    "[[license.policy.exceptions]]",
                    f"package = {json.dumps(exception['package'])}",
                    f"license = {json.dumps(exception['license'])}",
                    f"reason = {json.dumps(exception['reason'])}",
                ]
            )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def project(self, name: str, config: dict | None = None) -> Path:
        project = self.base / name
        project.mkdir(parents=True, exist_ok=True)
        self.write_config(config or self.config, project / ".devbase" / "config.toml")
        return project

    def make_fake_tool(self, name: str, body: str) -> Path:
        directory = self.base / f"bin-{name}-{os.getpid()}-{len(list(self.base.iterdir()))}"
        directory.mkdir(parents=True)
        tool = directory / name
        tool.write_text("#!/bin/sh\n" + body, encoding="utf-8")
        tool.chmod(0o755)
        return directory

    def fake_trivy(self, report: dict) -> Path:
        payload = json.dumps(report)
        script = f"cat <<'EOF'\n{payload}\nEOF\nexit 0\n"
        return self.make_fake_tool("trivy", script)

    def run_license_check(
        self,
        project: Path,
        *,
        extra_env: dict[str, str] | None = None,
        extra: tuple[str, ...] = (),
    ) -> subprocess.CompletedProcess[str]:
        cmd = [
            sys.executable,
            str(SCRIPT),
            "licenses",
            "--project",
            str(project),
            *extra,
        ]
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            cmd, cwd=str(project), capture_output=True, text=True, env=env, check=False
        )

    def combined(self, proc: subprocess.CompletedProcess[str]) -> str:
        return (proc.stdout or "") + (proc.stderr or "")

    def assert_decision(
        self,
        license_id: str,
        decision: str,
        tier: str,
        *,
        package_id: str = "npm:demo@1.0.0",
        config: dict | None = None,
    ) -> None:
        package = DEVBASE.LicensePackage("npm", "demo", "1.0.0", (license_id,))
        result = DEVBASE.evaluate_license_package(package, self.policy, config or self.config)
        self.assertEqual(result.decision, decision, license_id)
        self.assertEqual(result.tier, tier, license_id)
        self.assertEqual(result.package, package_id)

    # -- pure policy tests ----------------------------------------------

    def test_permissive_licenses_are_allowed(self) -> None:
        for license_id in (
            "MIT",
            "MIT-0",
            "Apache-2.0",
            "Apache-2.0 WITH LLVM-exception",
            "BSD-2-Clause",
            "BSD-3-Clause",
            "ISC",
            "0BSD",
            "Zlib",
            "Unlicense",
            "CC0-1.0",
        ):
            with self.subTest(license=license_id):
                self.assert_decision(license_id, "ALLOWED", "allow")

    def test_strong_and_weak_copyleft_are_denied_by_default(self) -> None:
        for license_id in ("GPL-3.0-only", "AGPL-3.0-only", "SSPL-1.0"):
            with self.subTest(license=license_id):
                self.assert_decision(license_id, "DENIED", "deny-strong")
        for license_id in ("LGPL-3.0-only", "MPL-2.0", "EPL-2.0", "EUPL-1.2"):
            with self.subTest(license=license_id):
                self.assert_decision(license_id, "DENIED", "deny-weak")

    def test_blue_oak_exact_version_and_existing_denials(self) -> None:
        self.assert_decision("BlueOak-1.0.0", "ALLOWED", "allow")
        for value in ("BlueOak", "BlueOak-1.0.1", "BlueOak-2.0.0", "blueoak-1.0.0"):
            self.assert_decision(value, "UNKNOWN", "unknown")
        self.assert_decision("BlueOak-1.0.0 AND MPL-2.0", "DENIED", "deny-weak")
        self.assert_decision(
            "BlueOak-1.0.0",
            "DENIED",
            "project-deny",
            config=self.make_config(deny=["BlueOak-1.0.0"]),
        )
        # Replay the reported distribution of six Python and 26 npm denials.
        expressions = (
            ["MPL-2.0"] * 5
            + ["GPL-3.0-or-later"]
            + ["LGPL-3.0-or-later"] * 10
            + ["Apache-2.0 AND LGPL-3.0-or-later"] * 3
            + ["Apache-2.0 AND LGPL-3.0-or-later AND MIT"]
            + ["MPL-2.0"] * 12
        )
        self.assertEqual(len(expressions), 32)
        for expression in expressions:
            tier = "deny-strong" if expression.startswith("GPL-") else "deny-weak"
            self.assert_decision(expression, "DENIED", tier)

    def test_unknown_and_missing_licenses_fail_closed(self) -> None:
        self.assert_decision("Unlisted-1.0", "UNKNOWN", "unknown")
        missing = DEVBASE.LicensePackage("npm", "demo", "1.0.0", ())
        result = DEVBASE.evaluate_license_package(missing, self.policy, self.config)
        self.assertEqual(result.decision, "UNKNOWN")
        self.assertEqual(result.tier, "unknown")
        self.assertEqual(result.license_expression, "UNKNOWN")

    def test_project_allow_cannot_override_canonical_deny_tiers(self) -> None:
        for license_id, tier in (
            ("GPL-3.0-only", "deny-strong"),
            ("MPL-2.0", "deny-weak"),
        ):
            with self.subTest(license=license_id):
                allow_config = self.make_config(allow=[license_id])
                package = DEVBASE.LicensePackage("npm", "demo", "1.0.0", (license_id,))
                result = DEVBASE.evaluate_license_package(package, self.policy, allow_config)
                self.assertEqual(result.decision, "DENIED")
                self.assertEqual(result.tier, tier)

    def test_spdx_expression_semantics(self) -> None:
        cases = (
            ("MIT OR GPL-3.0-only", "ALLOWED", "allow"),
            ("(MIT OR Apache-2.0) AND BSD-3-Clause", "ALLOWED", "allow"),
            ("MIT AND GPL-3.0-only", "DENIED", "deny-strong"),
            ("MIT AND MPL-2.0", "DENIED", "deny-weak"),
            ("Apache-2.0 WITH LLVM-exception", "ALLOWED", "allow"),
            ("Apache-2.0 WITH Unknown-exception", "UNKNOWN", "unknown"),
            ("MIT AND (", "UNKNOWN", "unknown"),
        )
        for expression, decision, tier in cases:
            with self.subTest(expression=expression):
                package = DEVBASE.LicensePackage("npm", "demo", "1.0.0", (expression,))
                result = DEVBASE.evaluate_license_package(package, self.policy, self.config)
                self.assertEqual(result.decision, decision)
                self.assertEqual(result.tier, tier)

    def test_unicode_exact_version_and_conjunctions(self) -> None:
        self.assert_decision("Unicode-3.0", "ALLOWED", "allow")
        for value in ("Unicode", "Unicode-3.1", "Unicode-3.0.0", "Unicode-DFS-2016", "unicode-3.0"):
            self.assert_decision(value, "UNKNOWN", "unknown")
        conjunction = "(MIT OR Apache-2.0) AND Unicode-3.0"
        self.assert_decision(conjunction, "ALLOWED", "allow")
        self.assert_decision(
            conjunction, "DENIED", "project-deny", config=self.make_config(deny=["Unicode-3.0"])
        )
        self.assert_decision("Unicode-3.0 AND MPL-2.0", "DENIED", "deny-weak")
        self.assert_decision("MIT AND Unicode-3.1", "UNKNOWN", "unknown")

    def test_overrides_allow_deny_exception_and_precedence(self) -> None:
        allow_config = self.make_config(allow=["Unicode-DFS-2016"])
        package = DEVBASE.LicensePackage("npm", "demo", "1.0.0", ("Unicode-DFS-2016",))
        result = DEVBASE.evaluate_license_package(package, self.policy, allow_config)
        self.assertEqual(result.decision, "ALLOWED")

        deny_config = self.make_config(deny=["CC0-1.0"])
        package = DEVBASE.LicensePackage("npm", "demo", "1.0.0", ("CC0-1.0",))
        result = DEVBASE.evaluate_license_package(package, self.policy, deny_config)
        self.assertEqual(result.decision, "DENIED")
        self.assertEqual(result.tier, "project-deny")

        exception_config = self.make_config(
            exceptions=[
                {
                    "package": "npm:demo@1.0.0",
                    "license": "GPL-3.0-only",
                    "reason": "Reviewed internal exception",
                }
            ]
        )
        package = DEVBASE.LicensePackage("npm", "demo", "1.0.0", ("GPL-3.0-only",))
        result = DEVBASE.evaluate_license_package(package, self.policy, exception_config)
        self.assertEqual(result.decision, "EXCEPTION")
        self.assertEqual(result.tier, "exception")
        self.assertEqual(result.detail, "Reviewed internal exception")

        unknown_exception = self.make_config(
            exceptions=[
                {
                    "package": "npm:demo@1.0.0",
                    "license": "UNKNOWN",
                    "reason": "Confirmed manually",
                }
            ]
        )
        missing = DEVBASE.LicensePackage("npm", "demo", "1.0.0", ())
        result = DEVBASE.evaluate_license_package(missing, self.policy, unknown_exception)
        self.assertEqual(result.decision, "EXCEPTION")

        deny_wins = self.make_config(
            deny=["GPL-3.0-only"],
            exceptions=[
                {
                    "package": "npm:demo@1.0.0",
                    "license": "GPL-3.0-only",
                    "reason": "Should not override project deny",
                }
            ],
        )
        result = DEVBASE.evaluate_license_package(package, self.policy, deny_wins)
        self.assertEqual(result.decision, "DENIED")
        self.assertEqual(result.tier, "project-deny")

        compound_exception = self.make_config(
            exceptions=[
                {
                    "package": "npm:demo@1.0.0",
                    "license": "MIT  AND   GPL-3.0-only",
                    "reason": "Reviewed compound expression",
                }
            ]
        )
        compound_package = DEVBASE.LicensePackage("npm", "demo", "1.0.0", ("MIT AND GPL-3.0-only",))
        result = DEVBASE.evaluate_license_package(compound_package, self.policy, compound_exception)
        self.assertEqual(result.decision, "EXCEPTION")
        self.assertEqual(result.tier, "exception")
        self.assertEqual(result.detail, "Reviewed compound expression")

        compound_deny_wins = self.make_config(
            deny=["GPL-3.0-only"],
            exceptions=[
                {
                    "package": "npm:demo@1.0.0",
                    "license": "MIT AND GPL-3.0-only",
                    "reason": "Should not override project deny",
                }
            ],
        )
        denied_compound = DEVBASE.evaluate_license_package(
            compound_package, self.policy, compound_deny_wins
        )
        self.assertEqual(denied_compound.decision, "DENIED")
        self.assertEqual(denied_compound.tier, "project-deny")

    def test_python_metadata_license_mapping(self) -> None:
        import email.parser

        cases = (
            (
                "Metadata-Version: 2.4\nName: demo\nVersion: 1.0\n"
                "License-Expression: MIT OR Apache-2.0\n",
                "MIT OR Apache-2.0",
            ),
            (
                "Metadata-Version: 2.1\nName: demo\nVersion: 1.0\nLicense: MIT License\n",
                "MIT",
            ),
            (
                "Metadata-Version: 2.1\nName: demo\nVersion: 1.0\n"
                "Classifier: License :: OSI Approved :: Apache Software License\n",
                "Apache-2.0",
            ),
            (
                "Metadata-Version: 2.4\nName: demo\nVersion: 1.0\n"
                "License-Expression: MPL-2.0\n"
                "Classifier: License :: OSI Approved :: MIT License\n",
                "MPL-2.0",
            ),
            ("Metadata-Version: 2.1\nName: demo\nVersion: 1.0\n", ""),
        )
        for metadata, expected in cases:
            with self.subTest(expected=expected, metadata=metadata):
                message = email.parser.Parser().parsestr(metadata)
                self.assertEqual(DEVBASE._license_from_python_metadata(message), expected)

    # -- CLI Python tests ------------------------------------------------

    def test_verified_distribution_grants(self) -> None:
        fixtures = REPO_ROOT / "tests/fixtures/license-grants"
        for sample, label, classifiers, relative, expected in (
            ("psf-2", "PSFL", ["Python Software Foundation License"], "LICENSE", "PSF-2.0"),
            (
                "bsd-all",
                "Dual License",
                ["Apache Software License", "BSD License"],
                "LICENSE",
                "BSD-3-Clause",
            ),
            (
                "modified-bsd",
                "Modified BSD License",
                ["BSD License"],
                "licenses/LICENSE.txt",
                "BSD-3-Clause",
            ),
        ):
            owner = self.project(sample)
            dist = owner / ".venv/Lib/site-packages/httpx-2.dist-info"
            license_file = dist / relative
            license_file.parent.mkdir(parents=True)
            data = (fixtures / f"{sample}.txt").read_bytes()
            headers = f"License: {label}\n" + "".join(
                f"Classifier: License :: OSI Approved :: {c}\n" for c in classifiers
            )
            if relative.startswith("licenses/"):
                headers += "License-File: LICENSE.txt\nLicense-File: AUTHORS\n"
                (license_file.parent / "AUTHORS").write_text("Contributors\n")
            elif sample == "bsd-all":
                headers += "License-File: LICENSE\n"
            metadata = dist / "METADATA"
            metadata.write_text(f"Name: HTTPX\nVersion: 2\n{headers}")
            license_file.write_bytes(data)
            record = dist / "RECORD"
            rows = []
            for path in (metadata, license_file):
                raw = path.read_bytes()
                digest = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip("=")
                rows.append(f"{path.relative_to(dist.parent)},sha256={digest},{len(raw)}\n")

            def installed(owner=owner):
                return DEVBASE._read_python_environment_packages(owner)[("httpx", "2")]

            def wheel(content, extra=None, *, relative=relative, owner=owner, headers=headers):
                files = {relative: content}
                if extra:
                    files[extra] = content
                path = self.cached_wheel(owner, headers, files=files)
                return DEVBASE._wheel_package(path.parent, path.stem)

            for invalid in (
                "",
                rows[1],
                rows[0],
                "".join(rows) * 2,
                "".join(rows).replace("sha256=", "sha512="),
                "".join(rows).rstrip().rsplit(",", 1)[0] + ",0\n",
            ):
                record.write_text(invalid)
                self.assertTrue(
                    DEVBASE.evaluate_license_package(installed(), self.policy, self.config).failed
                )
            record.write_text("".join(rows))
            for package, proof in ((installed(), "RECORD"), (wheel(data), "wheel")):
                self.assertEqual(package.licenses, (expected,))
                self.assertIn(proof + " SHA-256", package.evidence[-1])
                self.assertFalse(
                    DEVBASE.evaluate_license_package(package, self.policy, self.config).failed
                )
            metadata.write_bytes(metadata.read_bytes() + b"\n")
            self.assertNotEqual(installed().licenses, (expected,))
            metadata.write_bytes(metadata.read_bytes()[:-1])
            license_file.write_bytes(data + b" ")
            self.assertNotEqual(installed().licenses, (expected,))
            license_file.unlink()
            license_file.symlink_to(fixtures / f"{sample}.txt")
            self.assertNotEqual(installed().licenses, (expected,))
            for package in (
                wheel(data[:-100]),
                wheel(data + b" GPL"),
                wheel(data, "COPYING"),
                wheel(data, "licenses/other"),
            ):
                self.assertNotEqual(package.licenses, (expected,))
            denied = self.cached_wheel(
                owner, headers + "License-Expression: MPL-2.0", files={relative: data}
            )
            self.assertEqual(
                DEVBASE._wheel_package(denied.parent, denied.stem).licenses, ("MPL-2.0",)
            )

    def test_colorama_verified_grant_per_owner(self) -> None:
        project = self.project("colorama")
        data = (REPO_ROOT / "tests/fixtures/license-grants/colorama.txt").read_bytes()
        grant = "licenses/LICENSE.txt"
        headers = "License-File: LICENSE.txt\nClassifier: License :: OSI Approved :: BSD License"
        locks = []
        for folder in (".", "a", "b", "c"):
            owner = project / folder
            (owner / ".venv/Lib/site-packages").mkdir(parents=True)
            path = self.cached_wheel(owner, headers, files={grant: data}, dist="colorama-0.4.6")
            (owner / "uv.lock").write_text(
                '[[package]]\nname="colorama"\nversion="0.4.6"\nsource={ registry="https://example.invalid" }\n'
                f'wheels=[{{hash="sha256:{path.stem}"}}]\n'
            )
            locks.append((Path(folder) / "uv.lock").as_posix())
        env = {"PATH": f"{self.fake_trivy({'Results': []})}:{os.environ['PATH']}"}

        def verify(proof):
            proc = self.run_license_check(project, extra_env=env, extra=("--format", "json"))
            self.assertEqual(proc.returncode, 0, self.combined(proc))
            rows = json.loads(proc.stdout)["findings"]
            self.assertCountEqual([row["lock"] for row in rows], locks)
            for row in rows:
                self.assertEqual(row["license"], "BSD-3-Clause")
                self.assertIn(proof + " SHA-256", row["evidence"][-1])

        verify("wheel")
        for lock in locks:
            owner = (project / lock).parent
            shutil.rmtree(owner / ".venv/devbase-wheels")
            dist = owner / ".venv/win32/Lib/site-packages/colorama-0.4.6.dist-info"
            (dist / "licenses").mkdir(parents=True)
            (dist / "METADATA").write_text(f"Name: colorama\nVersion: 0.4.6\n{headers}\n")
            (dist / grant).write_bytes(data)
            rows = []
            for name in ("METADATA", grant):
                raw = (dist / name).read_bytes()
                digest = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip("=")
                rows.append(f"{dist.name}/{name},sha256={digest},{len(raw)}\n")
            (dist / "RECORD").write_text("".join(rows))
        verify("RECORD")
        (project / "c/.venv/win32/Lib/site-packages/colorama-0.4.6.dist-info/RECORD").write_text("")
        failure = self.run_license_check(project, extra_env=env)
        self.assertEqual(failure.returncode, 1)
        self.assertEqual(failure.stdout.count("UNKNOWN pypi:colorama"), 1)
        self.assertIn("lock=c/uv.lock", failure.stdout)

        for identity, fields, files in (
            ("other-0.4.6", headers, {grant: data}),
            ("colorama-0.4.7", headers, {grant: data}),
            ("colorama-0.4.6", headers, {grant: data[:-100]}),
            ("colorama-0.4.6", headers, {"LICENSE.txt": data}),
            ("colorama-0.4.6", headers, {grant: data, "NOTICE": data}),
            ("colorama-0.4.6", headers.splitlines()[1], {grant: data}),
            ("colorama-0.4.6", headers.splitlines()[0], {grant: data}),
            ("colorama-0.4.6", headers + "\nLicense:", {grant: data}),
            ("colorama-0.4.6", headers + "\nLicense-Expression: MPL-2.0", {grant: data}),
            ("colorama-0.4.6", headers + "\nClassifier: License :: Other", {grant: data}),
        ):
            path = self.cached_wheel(project, fields, files=files, dist=identity)
            package = DEVBASE._wheel_package(path.parent, path.stem)
            self.assertNotEqual(package.licenses, ("BSD-3-Clause",))

    def test_ambiguous_python_classifiers_do_not_grant_alternatives(self) -> None:
        prefix = "Classifier: License :: OSI Approved :: "
        for value in (
            "License: BSD License",
            "License: Dual License",
            prefix + "BSD License",
            prefix + "MIT License\n" + prefix + "Apache Software License",
            prefix + "MIT License\n" + prefix + "GNU General Public License v3 (GPLv3)",
        ):
            package = DEVBASE._python_package(
                "Name: demo\nVersion: 1\n" + value, self.base, "python-env"
            )
            self.assertEqual(package.licenses, ("UNKNOWN",))

    def test_python_grants_and_bundled_notices(self) -> None:
        project = self.project("notices")
        classifier = "Classifier: License :: OSI Approved :: BSD License\n"
        for header, expected in (
            (
                "License: BSD 3-Clause License\n Redistribution and use in source and binary forms\n"
                " Python Software Foundation License Version 2\n"
                " previously distributed under the GNU General Public License (GPL)",
                "UNKNOWN",
            ),
            (
                "License: Redistribution and use in source and binary forms\n"
                " License: GPL-3.0-or-later WITH GCC-exception-3.1\n"
                " License: LGPL-2.1-or-later\n"
                " 13. Use with the GNU Affero General Public License Version 3",
                "UNKNOWN",
            ),
            (
                "License: GNU General Public License\n Version 3, 29 June 2007\n"
                " 13. Use with the GNU Affero General Public License",
                "GPL-3.0-only",
            ),
            ("License: MPL-2.0 AND MIT", "MPL-2.0 AND MIT"),
            ("License-Expression: GPL-3.0-only", "GPL-3.0-only"),
        ):
            headers = classifier + header
            wheel = self.cached_wheel(project, headers)
            installed = DEVBASE._python_package(
                "Name: HTTPX\nVersion: 2\n" + headers, project, "python-env"
            )
            for package in (installed, DEVBASE._wheel_package(wheel.parent, wheel.stem)):
                self.assertEqual(package.licenses, (expected,))
                decision = DEVBASE.evaluate_license_package(package, self.policy, self.config)
                self.assertTrue(decision.failed)
                self.assertIn(
                    "classifier: License :: OSI Approved :: BSD License", package.evidence
                )
                if "GCC-exception" in header:
                    self.assertIn(
                        "bundled License: GPL-3.0-or-later WITH GCC-exception-3.1", package.evidence
                    )
                    self.assertIn("bundled License: LGPL-2.1-or-later", package.evidence)

    def test_python_offline_mit_and_apache_metadata_pass(self) -> None:
        project = self.project("python-pass")
        (project / "requirements.txt").write_text("demo==1.0.0\napache-demo==2.0.0\n", "utf-8")
        site = project / ".venv/lib/python3.12/site-packages"
        for name, version, metadata in (
            (
                "demo",
                "1.0.0",
                "Metadata-Version: 2.4\nName: demo\nVersion: 1.0.0\nLicense-Expression: MIT\n",
            ),
            (
                "apache-demo",
                "2.0.0",
                "Metadata-Version: 2.1\nName: apache-demo\nVersion: 2.0.0\n"
                "Classifier: License :: OSI Approved :: Apache Software License\n",
            ),
        ):
            dist = site / f"{name.replace('-', '_')}-{version}.dist-info"
            dist.mkdir(parents=True)
            (dist / "METADATA").write_text(metadata, encoding="utf-8")
        # Trivy inventory reports missing metadata / conflicting GPL token; the
        # installed environment metadata is authoritative for Python packages.
        report = {
            "Results": [
                {
                    "Target": "requirements.txt",
                    "Class": "lang-pkgs",
                    "Type": "pip",
                    "Packages": [
                        {
                            "Name": "demo",
                            "Version": "1.0.0",
                            "Licenses": ["GPL-3.0-only"],
                        },
                        {"Name": "apache-demo", "Version": "2.0.0"},
                    ],
                }
            ]
        }
        bin_dir = self.fake_trivy(report)
        env = {"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        proc = self.run_license_check(project, extra_env=env)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertIn("ALLOWED pypi:demo@1.0.0", proc.stdout)
        self.assertIn("ALLOWED pypi:apache-demo@2.0.0", proc.stdout)

    def test_python_offline_gpl_denied_and_missing_metadata_unknown(self) -> None:
        project = self.project("python-gpl")
        (project / "requirements.txt").write_text("gpl-demo==1.0.0\n", "utf-8")
        site = project / ".venv/lib/python3.12/site-packages"
        dist = site / "gpl_demo-1.0.0.dist-info"
        dist.mkdir(parents=True)
        (dist / "METADATA").write_text(
            "Metadata-Version: 2.4\nName: gpl-demo\nVersion: 1.0.0\n"
            "License-Expression: GPL-3.0-only\n",
            encoding="utf-8",
        )
        bin_dir = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "pip",
                        "Packages": [{"Name": "gpl-demo", "Version": "1.0.0"}],
                    }
                ]
            }
        )
        proc = self.run_license_check(
            project, extra_env={"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("DENIED pypi:gpl-demo@1.0.0", proc.stdout)
        self.assertIn("deny-strong", proc.stdout)

        unknown_project = self.project("python-unknown")
        (unknown_project / "requirements.txt").write_text("unknown-demo==1.0.0\n", "utf-8")
        unknown_site = unknown_project / ".venv/lib/python3.12/site-packages"
        unknown_dist = unknown_site / "unknown_demo-1.0.0.dist-info"
        unknown_dist.mkdir(parents=True)
        (unknown_dist / "METADATA").write_text(
            "Metadata-Version: 2.1\nName: unknown-demo\nVersion: 1.0.0\n",
            encoding="utf-8",
        )
        bin_dir2 = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "pip",
                        "Packages": [{"Name": "unknown-demo", "Version": "1.0.0"}],
                    }
                ]
            }
        )
        unknown = self.run_license_check(
            unknown_project, extra_env={"PATH": f"{bin_dir2}:{os.environ['PATH']}"}
        )
        self.assertNotEqual(unknown.returncode, 0)
        self.assertIn("UNKNOWN pypi:unknown-demo@1.0.0", unknown.stdout)

    def test_python_missing_environment_names_uv_sync(self) -> None:
        project = self.project("python-not-installed")
        (project / "requirements.txt").write_text("demo==1.0.0\n", "utf-8")
        bin_dir = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "pip",
                        "Packages": [{"Name": "demo", "Version": "1.0.0"}],
                    }
                ]
            }
        )
        proc = self.run_license_check(
            project, extra_env={"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("uv sync", self.combined(proc))
        self.assertIn("demo", self.combined(proc))

    def test_python_environment_union_and_missing_validation(self) -> None:
        project = self.project("python-env-union")
        (project / "requirements.txt").write_text("demo==1.0.0\n", "utf-8")
        site = project / ".venv/lib/python3.12/site-packages"
        for name, version, metadata in (
            (
                "demo",
                "1.0.0",
                "Metadata-Version: 2.4\nName: demo\nVersion: 1.0.0\nLicense-Expression: MIT\n",
            ),
            (
                "extra-gpl",
                "1.0.0",
                "Metadata-Version: 2.4\nName: extra-gpl\nVersion: 1.0.0\n"
                "License-Expression: GPL-3.0-only\n",
            ),
            (
                "extra-unknown",
                "1.0.0",
                "Metadata-Version: 2.1\nName: extra-unknown\nVersion: 1.0.0\n",
            ),
        ):
            dist = site / f"{name.replace('-', '_')}-{version}.dist-info"
            dist.mkdir(parents=True)
            (dist / "METADATA").write_text(metadata, encoding="utf-8")
        bin_dir = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "pip",
                        "Packages": [{"Name": "demo", "Version": "1.0.0"}],
                    }
                ]
            }
        )
        env = {"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        proc = self.run_license_check(project, extra_env=env)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("ALLOWED pypi:demo@1.0.0", proc.stdout)
        self.assertIn("DENIED pypi:extra-gpl@1.0.0", proc.stdout)
        self.assertIn("deny-strong", proc.stdout)
        self.assertIn("UNKNOWN pypi:extra-unknown@1.0.0", proc.stdout)

        missing_project = self.project("python-env-missing")
        (missing_project / "requirements.txt").write_text(
            "demo==1.0.0\nmissing-demo==2.0.0\n", "utf-8"
        )
        missing_site = missing_project / ".venv/lib/python3.12/site-packages"
        missing_dist = missing_site / "demo-1.0.0.dist-info"
        missing_dist.mkdir(parents=True)
        (missing_dist / "METADATA").write_text(
            "Metadata-Version: 2.4\nName: demo\nVersion: 1.0.0\nLicense-Expression: MIT\n",
            encoding="utf-8",
        )
        missing_bin = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "pip",
                        "Packages": [
                            {"Name": "demo", "Version": "1.0.0"},
                            {"Name": "missing-demo", "Version": "2.0.0"},
                        ],
                    }
                ]
            }
        )
        missing = self.run_license_check(
            missing_project, extra_env={"PATH": f"{missing_bin}:{os.environ['PATH']}"}
        )
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("uv sync", self.combined(missing))
        self.assertIn("missing-demo", self.combined(missing))

    # -- CLI Rust tests --------------------------------------------------

    def install_metadata(
        self, owner: Path, version: str, license_id: str = "MIT", target: str = ""
    ) -> Path:
        site = owner / ".venv" / target / "lib/python3.12/site-packages"
        metadata = site / f"httpx-{version}.dist-info/METADATA"
        metadata.parent.mkdir(parents=True, exist_ok=True)
        metadata.write_text(
            f"Name: HTTPX\nVersion: {version}\nLicense-Expression: {license_id}\n",
            encoding="utf-8",
        )
        return metadata

    def uv_project(self, project: Path, path: str, version: str) -> dict:
        owner = project / path
        owner.mkdir(parents=True, exist_ok=True)
        (owner / "uv.lock").write_text(
            'version = 1\n[[package]]\nname = "app"\nversion = "1"\nsource = { virtual = "." }\n'
            f'[[package]]\nname = "httpx"\nversion = "{version}"\n'
            'source = { registry = "https://pypi.org/simple" }\n',
            encoding="utf-8",
        )
        return {
            "Class": "lang-pkgs",
            "Target": (Path(path) / "uv.lock").as_posix(),
            "Type": "uv",
            "Packages": [{"Name": "httpx", "Version": version, "Licenses": ["MIT"]}],
        }

    def cached_wheel(
        self,
        owner: Path,
        headers: str = "License-Expression: MIT",
        *,
        duplicate: bool = False,
        files: dict[str, bytes] | None = None,
        dist: str = "httpx-2",
    ) -> Path:
        cache = owner / ".venv/devbase-wheels"
        cache.mkdir(parents=True, exist_ok=True)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            package, _, version = dist.rpartition("-")
            text = f"Name: {package.upper()}\nVersion: {version}\n{headers}\n"
            archive.writestr(f"{dist}.dist-info/METADATA", text)
            for name, content in (files or {}).items():
                archive.writestr(f"{dist}.dist-info/" + name, content)
            if duplicate:
                archive.writestr("other-2.dist-info/METADATA", text)
            archive.writestr("setup.py", "raise RuntimeError('must never execute')")
        path = cache / f"{hashlib.sha256(buf.getvalue()).hexdigest()}.whl"
        path.write_bytes(buf.getvalue())
        return path

    def lock_wheels(self, owner: Path, *wheels: Path) -> None:
        records = ", ".join(f'{{ hash = "sha256:{wheel.stem}" }}' for wheel in wheels)
        with (owner / "uv.lock").open("a", encoding="utf-8") as lock:
            lock.write(
                '[[package]]\nname = "httpx"\nversion = "2"\n'
                'source = { registry = "https://pypi.org/simple" }\n'
                """resolution-markers = ["sys_platform == 'win32'"]\n"""
                f"wheels = [{records}]\n"
            )

    def test_setuptools_fixture_proof_precedes_deduplication(self) -> None:
        project = self.project("eggs")
        owner = project / "scripts"
        result = self.uv_project(project, "scripts", "1")
        site = self.install_metadata(owner, "1").parents[1]
        dist = site / "setuptools-81.0.0.dist-info"
        dist.mkdir()
        metadata = dist / "METADATA"
        declaration = "Name: setuptools\nVersion: 81.0.0\nLicense-Expression: MIT\n"
        metadata.write_text(declaration)
        egg = (
            site
            / "pkg_resources/tests/data/my-test-package_zipped-egg/my_test_package-1.0-py3.7.egg"
        )
        egg.parent.mkdir(parents=True)
        egg.write_bytes(b"fixture")
        digest = (
            base64.urlsafe_b64encode(hashlib.sha256(egg.read_bytes()).digest()).decode().rstrip("=")
        )
        record = dist / "RECORD"
        row = f"{egg.relative_to(site)},sha256={digest},7\n"
        record.write_text(row)
        item = {
            "Name": "my-test-package",
            "Version": "1.0",
            "FilePath": egg.relative_to(project).as_posix(),
            "Identifier": {"PURL": "pkg:pypi/my-test-package@1.0"},
        }
        eggs = [item]

        def check():
            tool = self.fake_trivy(
                {
                    "Results": [
                        result,
                        {
                            "Class": "lang-pkgs",
                            "Type": "python-pkg",
                            "Target": "Python",
                            "Packages": eggs,
                        },
                    ]
                }
            )
            proc = self.run_license_check(
                project,
                extra_env={"PATH": f"{tool}:{os.environ['PATH']}"},
                extra=("--format", "json"),
            )
            return json.loads(proc.stdout)

        payload = check()
        self.assertTrue(payload["ok"])
        (proof,) = payload["bundled_fixtures"]
        self.assertEqual(proof["path"], item["FilePath"])
        self.assertEqual(proof["owner"], "pypi:setuptools@81.0.0")
        self.assertEqual(proof["digest"], "sha256=" + digest)
        eggs.append({**item, "FilePath": "other/my_test_package-1.0-py3.7.egg"})
        self.assertFalse(check()["ok"])
        eggs.pop()
        extra = site / "my_test_package-1.0.dist-info"
        extra.mkdir()
        (extra / "METADATA").write_text(
            "Name: my-test-package\nVersion: 1.0\nLicense: GPL-3.0-only\n"
        )
        self.assertIn("DENIED", [r["decision"] for r in check()["findings"]])
        shutil.rmtree(extra)
        for invalid in (
            "",
            row + row,
            row.replace(",7", ",8"),
            row.replace("sha256=", "sha1="),
            row.replace("pkg_resources", "../pkg_resources"),
        ):
            record.write_text(invalid)
            self.assertFalse(check()["ok"])
        record.write_text(row)
        metadata.write_text(declaration.replace("setuptools", "another"))
        self.assertFalse(check()["ok"])
        metadata.write_text(declaration)
        egg.write_bytes(b"altered")
        self.assertFalse(check()["ok"])
        egg.unlink()
        copied = project / "copy"
        copied.write_bytes(b"fixture")
        egg.symlink_to(copied)
        self.assertFalse(check()["ok"])

    def test_uv_missing_edges_without_cache(self) -> None:
        project = self.project("markers")
        self.uv_project(project, ".", "1")
        self.install_metadata(project, "1")
        self.lock_wheels(project)
        with (project / "uv.lock").open("a") as stream:
            stream.write("""[[package]]
name = "torch"
source = { virtual = "." }
dependencies = [
 { name = "httpx", version = "2", marker = "platform_system == 'Linux' and sys_platform == 'darwin'" },
 { name = "httpx", version = "1", marker = "other_version" },
]
[[package]]
name = "example"
source = { virtual = "." }
[package.optional-dependencies]
extra = [{ name = "httpx", marker = "sys_platform == 'linux' or sys_platform == 'darwin'" }]
""")
        with self.assertRaises(DEVBASE.DevbaseError) as error:
            DEVBASE._supplement_python(project, [])
        detail = str(error.exception)
        for fragment in (
            "httpx@2: no locked wheels",
            "incoming torch",
            "incoming example",
            "Linux",
            "darwin",
            "win32",
            " or ",
        ):
            self.assertIn(fragment, detail)
        self.assertNotIn("other_version", detail)
        lock = project / "uv.lock"
        lock.write_text(
            lock.read_text().replace("wheels = []", 'wheels = [{hash = "sha256:' + "a" * 64 + '"}]')
        )
        with self.assertRaisesRegex(
            DEVBASE.DevbaseError, "missing or linked wheel.*incoming torch"
        ):
            DEVBASE._supplement_python(project, [])

    def test_uv_distinct_wheel_errors(self) -> None:
        project = self.project("wheel-errors")
        (project / ".venv/Lib/site-packages").mkdir(parents=True)
        lock = project / "uv.lock"
        lock.write_text(
            "".join(
                f'[[package]]\nname="{name}"\nversion="1"\nsource={{registry="https://example.invalid"}}\n{wheel}\n'
                for name, wheel in (
                    ("absent", ""),
                    ("empty", "wheels=[]"),
                    ("bad", "wheels=false"),
                    ("invalid", "wheels=[{}]"),
                    ("uncached", 'wheels=[{hash="sha256:' + "a" * 64 + '"}]'),
                )
            )
        )
        with self.assertRaises(DEVBASE.DevbaseError) as error:
            DEVBASE._supplement_python(project, [])
        for message in (
            "absent@1: no locked wheels",
            "empty@1: no locked wheels",
            "bad@1: invalid locked wheel list",
            "invalid@1: missing or invalid locked wheel",
            "uncached@1: missing or linked wheel",
        ):
            self.assertIn(message, str(error.exception))

    def test_uv_wheels_cover_all_target_files_per_owner(self) -> None:
        project = self.project("owners")
        nested = project / "nested"
        results = [self.uv_project(project, path, "1") for path in (".", "nested")]
        env = {"PATH": f"{self.fake_trivy({'Results': results})}:{os.environ['PATH']}"}
        a = self.cached_wheel(project)
        b = self.cached_wheel(project, "License: MIT License")
        for owner in (project, nested):
            self.install_metadata(owner, "1")
            self.lock_wheels(owner, a, b)
        cache = nested / ".venv/devbase-wheels"
        cache.mkdir()
        shutil.copy(a, cache)
        missing = self.run_license_check(project, extra_env=env)
        self.assertEqual(missing.returncode, 1)
        self.assertIn("nested/uv.lock", missing.stderr)
        self.assertIn(b.name, missing.stderr)
        (cache / b.name).symlink_to(b)
        linked = self.run_license_check(project, extra_env=env)
        self.assertEqual(linked.returncode, 1)
        self.assertIn("linked wheel", linked.stderr)
        (cache / b.name).unlink()
        shutil.copy(b, cache)
        ok = self.run_license_check(project, extra_env=env)
        self.assertEqual(ok.returncode, 0, self.combined(ok))
        self.assertEqual(ok.stdout.count("httpx@2"), 2)
        self.assertEqual(ok.stdout.count("lock=nested/uv.lock"), 2)
        self.assertFalse((project / "setup.py").exists())
        results[1]["Packages"].append({"Name": "httpx", "Version": "3"})
        env = {"PATH": f"{self.fake_trivy({'Results': results})}:{os.environ['PATH']}"}
        invalid = self.run_license_check(project, extra_env=env)
        self.assertEqual(invalid.returncode, 1)
        self.assertIn("absent from uv.lock", invalid.stderr)

    def test_uv_wheel_requires_primary_and_cannot_replace_installed_evidence(self) -> None:
        project = self.project("primary")
        result = self.uv_project(project, ".", "1")
        env = {"PATH": f"{self.fake_trivy({'Results': [result]})}:{os.environ['PATH']}"}
        self.lock_wheels(project, self.cached_wheel(project))
        self.install_metadata(project, "1", target="target")
        missing = self.run_license_check(project, extra_env=env)
        self.assertEqual(missing.returncode, 1)
        self.assertIn("uv sync", missing.stderr)
        self.install_metadata(project, "1")
        for license_id, reason in (("GPL-3.0-only", "deny-strong"), ("", "UNKNOWN")):
            self.install_metadata(project, "2", license_id)
            proc = self.run_license_check(project, extra_env=env)
            self.assertEqual(proc.returncode, 1)
            self.assertIn(reason, self.combined(proc))

    def test_uv_wheel_failures_and_policy(self) -> None:
        project = self.project("bad")
        self.install_metadata(project, "1")
        for case, reason in (
            ("duplicate", "ambiguous"),
            ("header", "ambiguous"),
            ("large", "oversized"),
            ("corrupt", "unreadable"),
            ("tamper", "SHA-256 mismatch"),
            ("unhashed", "invalid locked wheel"),
            ("name", "name or version mismatch"),
            ("version", "name or version mismatch"),
            ("conflict", "conflicting wheel"),
            ("deny", "deny-strong"),
            ("unknown", "UNKNOWN"),
        ):
            with self.subTest(case=case):
                result = self.uv_project(project, ".", "1")
                env = {"PATH": f"{self.fake_trivy({'Results': [result]})}:{os.environ['PATH']}"}
                headers = {
                    "header": "Version: 2",
                    "large": "License: " + "x" * 1048576,
                    "deny": "License-Expression: GPL-3.0-only",
                    "unknown": "",
                }.get(case, "License-Expression: MIT")
                wheel = self.cached_wheel(project, headers, duplicate=case == "duplicate")
                if case in ("corrupt", "tamper"):
                    wheel.write_bytes(b"invalid archive")
                    if case == "corrupt":
                        digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
                        wheel = wheel.rename(wheel.with_name(digest + ".whl"))
                if case == "unhashed":
                    wheel = Path("invalid.whl")
                others = (
                    [self.cached_wheel(project, "License: Apache-2.0")]
                    if case == "conflict"
                    else []
                )
                self.lock_wheels(project, wheel, *others)
                if case in ("name", "version"):
                    lock = project / "uv.lock"
                    text = lock.read_text()
                    field = 'name = "httpx"' if case == "name" else 'version = "2"'
                    before, _, after = text.rpartition(field)
                    lock.write_text(before + f'{case} = "other"' + after)
                proc = self.run_license_check(project, extra_env=env)
                self.assertEqual(proc.returncode, 1, self.combined(proc))
                self.assertIn(reason, self.combined(proc))
                self.assertIn("uv.lock", self.combined(proc))

    def test_uv_independent_environments_and_shared_package_identities(self) -> None:
        project = self.project("multi")
        a = "server/crates/nemotron-rs/scripts"
        b = "server/crates/parakeet-rs/scripts"
        results = [
            self.uv_project(project, ".", "0.29.0"),
            self.uv_project(project, a, "0.28.1"),
            self.uv_project(project, b, "0.28.1"),
        ]
        env = {"PATH": f"{self.fake_trivy({'Results': results})}:{os.environ['PATH']}"}
        self.install_metadata(project, "0.29.0")
        self.install_metadata(project / a, "0.28.1")
        self.install_metadata(project / b, "0.29.0")
        missing = self.run_license_check(project, extra_env=env)
        self.assertEqual(missing.returncode, 1)
        for value in (f"{b}/uv.lock", "httpx@0.28.1", "uv sync"):
            self.assertIn(value, missing.stderr)
        self.install_metadata(project / b, "0.28.1")
        ok = self.run_license_check(project, extra_env=env)
        self.assertEqual(ok.returncode, 0, self.combined(ok))
        self.assertEqual(ok.stdout.count("ALLOWED pypi:httpx@0.28.1"), 2)
        self.assertIn(f"lock={a}/uv.lock", ok.stdout)
        self.install_metadata(project / b, "0.28.1", "GPL-3.0-only")
        denied = self.run_license_check(project, extra_env=env, extra=("--format", "json"))
        self.assertEqual(denied.returncode, 1)
        findings = json.loads(denied.stdout)["findings"]
        self.assertEqual(
            [x["lock"] for x in findings if x["decision"] == "DENIED"], [f"{b}/uv.lock"]
        )

    def test_nested_uv_workspace_platform_forks_and_conflicting_evidence(self) -> None:
        project = self.project("workspace")
        result = self.uv_project(project, "ws", "0.29.0")
        owner = project / "ws"
        with (owner / "uv.lock").open("a", encoding="utf-8") as lock:
            lock.write(
                '[[package]]\nname = "member"\nversion = "1"\nsource = { editable = "member" }\n'
                '[[package]]\nname = "httpx"\nversion = "0.28.1"\n'
                'source = { registry = "https://pypi.org/simple" }\n'
                """resolution-markers = ["sys_platform == 'win32'"]\n"""
            )
        result["Packages"].append({"Name": "member", "Version": "1"})
        env = {"PATH": f"{self.fake_trivy({'Results': [result]})}:{os.environ['PATH']}"}
        self.install_metadata(owner, "0.29.0")
        missing = self.run_license_check(project, extra_env=env)
        self.assertEqual(missing.returncode, 1)
        self.assertIn("ws/uv.lock", missing.stderr)
        self.assertIn("httpx@0.28.1", missing.stderr)
        self.install_metadata(owner, "0.28.1", target="win32")
        ok = self.run_license_check(project, extra_env=env)
        self.assertEqual(ok.returncode, 0, self.combined(ok))
        self.assertEqual(ok.stdout.count("lock=ws/uv.lock"), 2)
        self.install_metadata(owner, "0.29.0", "GPL-3.0-only", target="darwin")
        conflict = self.run_license_check(project, extra_env=env)
        self.assertEqual(conflict.returncode, 1)
        self.assertIn("conflicting metadata", conflict.stderr)
        self.assertIn("darwin", conflict.stderr)

    def test_uv_rejects_unowned_results_and_sibling_metadata(self) -> None:
        project = self.project("owners")
        result = self.uv_project(project, "nested", "1")
        self.install_metadata(project, "1")
        (project / "nested/.venv").symlink_to(project / ".venv", target_is_directory=True)
        for target in ("", "../uv.lock", "nested/uv.lock"):
            with self.subTest(target=target):
                result["Target"] = target
                tool = self.fake_trivy({"Results": [result]})
                proc = self.run_license_check(
                    project, extra_env={"PATH": f"{tool}:{os.environ['PATH']}"}
                )
                self.assertEqual(proc.returncode, 1)
                self.assertIn("uv.lock", proc.stderr)
                self.assertIn(
                    "outside owner" if target == "nested/uv.lock" else "unresolved", proc.stderr
                )

    @unittest.skipUnless(shutil.which("trivy"), "requires pinned offline Trivy")
    def test_pnpm_development_only_with_trivy(self) -> None:
        project = self.project("development")
        (project / "pnpm-lock.yaml").write_text("""lockfileVersion: '9.0'
importers:
  .:
    devDependencies:
      prettier:
        specifier: 3.10.1
        version: 3.10.1
packages:
  prettier@3.10.1: {}
snapshots:
  prettier@3.10.1: {}
""")
        proc = self.run_license_check(project, extra_env={"TRIVY_INCLUDE_DEV_DEPS": "false"})
        self.assertIn("UNKNOWN npm:prettier@3.10.1", proc.stdout, proc.stderr)
        self.assertEqual(proc.returncode, 1)

    def pnpm_archive(
        self, owner, raw, *, extra=None, kind=tarfile.REGTYPE, manifest="package/package.json"
    ):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as archive:
            for name in [manifest] + ([extra] if extra else []):
                entry = tarfile.TarInfo(name)
                entry.type = kind
                entry.size = len(raw)
                archive.addfile(entry, io.BytesIO(raw))
        digest = hashlib.sha512(buf.getvalue())
        path = owner / "node_modules/.devbase-archives" / f"{digest.hexdigest()}.tgz"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(buf.getvalue())
        return path, "sha512-" + base64.b64encode(digest.digest()).decode()

    def test_pnpm_archive_scopes_and_owners(self) -> None:
        project = self.project("archives")
        manager, m_pin = self.pnpm_archive(
            project, b'{"name":"demo","version":"1.0.0","license":"MIT"}'
        )
        platform, p_pin = self.pnpm_archive(
            project, b'{"name":"demo","version":"1.0.0","license":"MPL-2.0"}'
        )

        def doc(group, pin):
            return f"""---
lockfileVersion: '9.0'
importers:
  .:
    {group}:
      demo:
        specifier: 1.0.0
        version: 1.0.0
packages:
  demo@1.0.0:
    resolution: {{integrity: {pin}}}
snapshots:
  demo@1.0.0: {{}}
"""

        lock = project / "pnpm-lock.yaml"
        lock.write_text(
            doc("packageManagerDependencies", m_pin) + doc("optionalDependencies", p_pin)
        )
        (project / "web").mkdir()
        shutil.copyfile(lock, project / "web" / lock.name)
        results = [
            {
                "Class": "lang-pkgs",
                "Type": "pnpm",
                "Target": target,
                "Packages": [{"Name": "demo", "Version": "1.0.0"}],
            }
            for target in (lock.name, "web/pnpm-lock.yaml")
        ]
        tool = self.fake_trivy({"Results": results})
        proc = self.run_license_check(
            project, extra_env={"PATH": f"{tool}:{os.environ['PATH']}"}, extra=("--format", "json")
        )
        self.assertEqual(proc.returncode, 1, self.combined(proc))
        rows = json.loads(proc.stdout)["findings"]
        self.assertEqual(len(rows), 4)
        for row in rows:
            if row["lock"] != lock.name:
                self.assertEqual(row["decision"], "UNKNOWN")
                continue
            is_manager = row["scope"] == "package-manager"
            self.assertEqual(row["decision"], "ALLOWED" if is_manager else "DENIED")
            self.assertEqual(row["source"], "pnpm-archive")
            self.assertIn((manager if is_manager else platform).stem, row["evidence"][0])
        with self.assertRaisesRegex(DEVBASE.DevbaseError, "Trivy inventory mismatch"):
            DEVBASE._pnpm_inventory(lock, [])
        row = DEVBASE.LicensePackage("npm", "demo", "1.0.0", ("MIT",))
        with self.assertRaisesRegex(DEVBASE.DevbaseError, "invalid pnpm archive"):
            DEVBASE._pnpm_inventory(lock, [row])
        for invalid in (
            doc("dependencies", "sha512-too-short"),
            doc("dependencies", p_pin).replace(
                "snapshots:", f"    resolution: {{integrity: {m_pin}}}\nsnapshots:"
            ),
            doc("dependencies", p_pin).replace(
                "snapshots:", "  demo@1.0.0(peer@1.0.0): {}\nsnapshots:"
            ),
        ):
            lock.write_text(invalid)
            with self.assertRaises(DEVBASE.DevbaseError):
                DEVBASE._pnpm_documents(lock)

    def test_pnpm_archive_single_directory(self) -> None:
        owner = self.project("archive-root")
        row = DEVBASE.LicensePackage("npm", "@types/unist", "2.0.11", (), scope="project")
        raw = b'{"name":"@types/unist","version":"2.0.11","license":"MIT"}'
        manifest = "unist v2.0/package.json"
        path, _ = self.pnpm_archive(owner, raw, manifest=manifest, extra="unist v2.0/index.d.ts")
        result = DEVBASE._pnpm_archive(owner, row, path.stem)
        self.assertEqual(result.licenses, ("MIT",))
        self.assertIn(manifest, result.evidence[0])
        for name, extra in (
            ("package.json", None),
            ("lib/nested/package.json", None),
            ("lib/package.json", "other/README"),
            ("lib/package.json", "other/package.json"),
            ("lib/package.json", "lib/package.json"),
            ("lib/README", "lib/README"),
            ("C:/package.json", None),
            ("../package.json", None),
            ("./package.json", None),
            ("lib//package.json", None),
            ("lib\\nested/package.json", None),
            ("lib\nunsafe/package.json", None),
        ):
            path, _ = self.pnpm_archive(owner, raw, manifest=name, extra=extra)
            with self.assertRaises(DEVBASE.DevbaseError):
                DEVBASE._pnpm_archive(owner, row, path.stem)

    def test_pnpm_archive_evidence_failures(self) -> None:
        project = self.project("archive-errors")
        row = DEVBASE.LicensePackage("npm", "demo", "1.0.0", (), scope="project")
        root = b'{"name":"demo","version":"1.0.0"'
        valid = root + b',"license":"MIT"}'

        def read(path):
            return DEVBASE._pnpm_archive(project, row, path.stem)

        for suffix, terms in (
            (b"}", ()),
            (b',"licenses":[{"type":"MIT","url":"https://example.invalid"}]}', ("MIT",)),
            (b',"license":"Apache-2.0 WITH LLVM-exception"}', ("Apache-2.0 WITH LLVM-exception",)),
            (b',"license":"Apache-2.0 OR MIT"}', ("Apache-2.0 OR MIT",)),
        ):
            path, _ = self.pnpm_archive(project, root + suffix)
            self.assertEqual(read(path).licenses, terms)
        for bad in (
            b"{}",
            b"{",
            valid.replace(b"demo", b"other"),
            valid.replace(b"1.0.0", b"2.0.0"),
            root + b',"license":"MIT","license":"GPL-3.0-only"}',
            root + b',"licenses":[{"type":"MIT"},{"type":"MPL-2.0"}]}',
            root + b',"license":"MIT","licenses":[{"type":"MIT"}]}',
            root + b',"license":{"type":"MIT"}}',
        ):
            path, _ = self.pnpm_archive(project, bad)
            with self.assertRaises(DEVBASE.DevbaseError):
                read(path)
        for extra in (
            "package/package.json",
            "package/../outside",
            "/absolute",
            "package/./package.json",
        ):
            path, _ = self.pnpm_archive(project, valid, extra=extra)
            with self.assertRaises(DEVBASE.DevbaseError):
                read(path)
        for kind in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE):
            path, _ = self.pnpm_archive(project, valid, kind=kind)
            with self.assertRaises(DEVBASE.DevbaseError):
                read(path)
        path, _ = self.pnpm_archive(project, valid)
        for key in ("_TAR_LIMIT", "_TGZ_LIMIT", "_METADATA_LIMIT", "_TAR_ENTRIES"):
            with patch.object(DEVBASE, key, 0), self.assertRaises(DEVBASE.DevbaseError):
                read(path)
        target = project / "outside.tgz"
        path.rename(target)
        path.symlink_to(target)
        with self.assertRaises(DEVBASE.DevbaseError):
            read(path)
        path.unlink()
        path.hardlink_to(target)
        with self.assertRaises(DEVBASE.DevbaseError):
            read(path)
        path.unlink()
        path.write_bytes(b"corrupt")
        with (
            patch.object(DEVBASE, "_pnpm_manifest", side_effect=AssertionError),
            self.assertRaises(DEVBASE.DevbaseError),
        ):
            read(path)

    def test_pnpm_documents_and_partial_inventory(self) -> None:
        project = self.project("scopes")
        lock = project / "pnpm-lock.yaml"
        manager = """---
lockfileVersion: '9.0'
importers:
  .:
    packageManagerDependencies:
      pnpm:
        specifier: 12.30.1
        version: 12.30.1
packages:
  pnpm@12.30.1: {}
snapshots:
  pnpm@12.30.1: {}
"""
        app = """---
lockfileVersion: '9.0'
importers:
  .:
    dependencies:
      alias:
        specifier: npm:demo@1
        version: demo@1.0.0
    devDependencies:
      dev:
        specifier: 2
        version: 2.0.0
packages:
  demo@1.0.0: {}
  dev@2.0.0: {}
  '@os/linux@3.0.0': {}
snapshots:
  demo@1.0.0(dev@2.0.0): {}
  demo@1.0.0: {}
  dev@2.0.0:
    optionalDependencies:
      '@os/linux': 3.0.0
  '@os/linux@3.0.0': {}
"""
        lock.write_text(manager + app)
        packages = [
            {"Name": n, "Version": f"{i}.0.0", "Licenses": ["MIT"]}
            for i, n in enumerate(("demo", "dev", "@os/linux"), 1)
        ]
        result = {"Class": "lang-pkgs", "Type": "pnpm", "Target": lock.name, "Packages": packages}

        def run():
            tool = self.fake_trivy({"Results": [result]})
            return self.run_license_check(
                project,
                extra_env={"PATH": f"{tool}:{os.environ['PATH']}"},
                extra=("--format", "json"),
            )

        proc = run()
        self.assertEqual(proc.returncode, 1, proc.stderr)
        rows = json.loads(proc.stdout)["findings"]
        self.assertEqual(len(rows), 4)
        (manager_row,) = [r for r in rows if r["scope"] == "package-manager"]
        self.assertEqual(manager_row["decision"], "UNKNOWN")
        self.assertEqual(manager_row["package"], "npm:pnpm@12.30.1")
        packages.pop()
        self.assertIn("@os/linux@3.0.0", run().stderr)
        for bad in (
            app + app,
            app.replace("snapshots:", "snapshots: {}"),
            app.replace("  dev@2.0.0: {}", ""),
            app.replace("packages:", "packages: &anchor"),
        ):
            lock.write_text(bad)
            self.assertRaises(DEVBASE.DevbaseError, DEVBASE._pnpm_documents, lock)
        packages.clear()
        lock.write_text("lockfileVersion: '9.0'\nimporters:\n  .: {}\n")
        self.assertEqual(run().returncode, 0)

    def test_pnpm_preserves_unknown_and_detects_empty_sibling_inventory(self) -> None:
        project = self.project("pnpm")
        results = []
        for directory, licenses in (("app", ["MIT"]), ("web", [])):
            (project / directory).mkdir()
            lock = f"{directory}/pnpm-lock.yaml"
            (project / lock).write_text(
                "lockfileVersion: '9.0'\npackages:\n  demo@1.0.0: {}\nsnapshots:\n  demo@1.0.0: {}\n",
                encoding="utf-8",
            )
            results.append(
                {
                    "Target": lock,
                    "Type": "pnpm",
                    "Class": "lang-pkgs",
                    "Packages": [{"Name": "demo", "Version": "1.0.0", "Licenses": licenses}],
                }
            )
        tool = self.fake_trivy({"Results": results})
        proc = self.run_license_check(project, extra_env={"PATH": f"{tool}:{os.environ['PATH']}"})
        self.assertEqual(proc.returncode, 1)
        self.assertIn(
            "UNKNOWN npm:demo@1.0.0 UNKNOWN tier=unknown lock=web/pnpm-lock.yaml", proc.stdout
        )
        self.assertIn("lock=app/pnpm-lock.yaml", proc.stdout)
        tool = self.fake_trivy({"Results": results[:1]})
        empty = self.run_license_check(project, extra_env={"PATH": f"{tool}:{os.environ['PATH']}"})
        self.assertEqual(empty.returncode, 1)
        self.assertIn("web/pnpm-lock.yaml", empty.stderr)
        self.assertIn("pnpm install", empty.stderr)

    def test_cargo_legacy_alternative_is_local(self) -> None:
        for value in ("MIT/Apache-2.0", "Apache-2.0 / MIT", "Unlicense/MIT", "BSD-3-Clause/MIT"):
            tokens = DEVBASE._cargo_license_tokens(value, None, None)
            self.assertEqual(tokens, (value.replace(" ", "").replace("/", " OR "),))
            for ecosystem in ("npm", "pypi"):
                package = DEVBASE.LicensePackage(ecosystem, "demo", "1", (value,))
                self.assertEqual(
                    DEVBASE.evaluate_license_package(package, self.policy, self.config).decision,
                    "UNKNOWN",
                )
        for value, expected in (
            ("MIT/Apache-2.0", "ALLOWED"),
            ("Apache-2.0/MIT", "ALLOWED"),
            ("Apache-2.0 / MIT", "ALLOWED"),
            ("Unlicense/MIT", "ALLOWED"),
            ("BSD-3-Clause\t/ MIT", "ALLOWED"),
            ("MIT/Unlicense", "UNKNOWN"),
            ("MIT/BSD-3-Clause", "UNKNOWN"),
            ("BSD-3-Clause/MIT AND MIT", "UNKNOWN"),
            ("Unlicense/MIT/Apache-2.0", "UNKNOWN"),
            ("Apache-2.0\n/ MIT", "UNKNOWN"),
            ("MIT/Unicode-3.0", "UNKNOWN"),
            ("MIT AND MPL-2.0", "DENIED"),
            ("MIT OR GPL-3.0-only", "ALLOWED"),
            ("Apache-2.0 WITH Unknown-exception", "UNKNOWN"),
            ("MIT/Apache-2.0 AND MIT", "UNKNOWN"),
            ("MIT/GPL-3.0-only", "UNKNOWN"),
        ):
            tokens = DEVBASE._cargo_license_tokens(value, None, None)
            package = DEVBASE.LicensePackage("cargo", "bitflags", "1.3.2", tokens)
            result = DEVBASE.evaluate_license_package(package, self.policy, self.config)
            self.assertEqual(result.decision, expected, value)

    def test_cargo_workspace_uses_own_manifest_and_cache(self) -> None:
        project = self.make_cargo_project("workspaces")
        server = self.make_cargo_project("workspaces/server")
        for file in ("Cargo.toml", "Cargo.lock"):
            path = server / file
            path.write_text(path.read_text().replace("1.0.0", "2.0.0"), encoding="utf-8")
        results = [
            {
                "Target": target,
                "Class": "lang-pkgs",
                "Type": "cargo",
                "Packages": [{"Name": "demo", "Version": version}],
            }
            for target, version in (("Cargo.lock", "1.0.0"), ("server/Cargo.lock", "2.0.0"))
        ]
        trivy = self.fake_trivy({"Results": results})
        root = json.dumps(self.cargo_metadata_payload("MIT"))
        nested = json.dumps(self.cargo_metadata_payload("GPL-3.0-only")).replace("1.0.0", "2.0.0")
        cargo = self.make_fake_tool(
            "cargo",
            'case "$*" in\n'
            f'  *"--offline --locked"*"server/Cargo.toml") echo \'{nested}\' ;;\n'
            f"  *) echo '{root}' ;;\nesac\n",
        )
        env = {
            "PATH": f"{cargo}:{trivy}:{os.environ['PATH']}",
            "CARGO_HOME": str(self.base / "cache"),
        }
        proc = self.run_license_check(project, extra_env=env)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("ALLOWED cargo:demo@1.0.0", proc.stdout)
        self.assertIn(
            "DENIED cargo:demo@2.0.0 GPL-3.0-only tier=deny-strong lock=server/Cargo.lock",
            proc.stdout,
        )
        env["PATH"] = (
            f"{self.fake_cargo(self.cargo_metadata_payload('MIT'))}:{trivy}:{os.environ['PATH']}"
        )
        missing = self.run_license_check(project, extra_env=env)
        self.assertEqual(missing.returncode, 1)
        self.assertIn("server/Cargo.lock", missing.stderr)
        self.assertIn("cargo fetch --locked", missing.stderr)

    def make_cargo_project(self, name: str, lock_external: bool = True) -> Path:
        project = self.project(name)
        (project / "src").mkdir()
        (project / "src/lib.rs").write_text("pub fn fixture() {}\n", encoding="utf-8")
        (project / "Cargo.toml").write_text(
            '[package]\nname = "fixture"\nversion = "0.1.0"\nedition = "2021"\n'
            '[dependencies]\ndemo = "1.0.0"\n',
            encoding="utf-8",
        )
        lock = 'version = 3\n\n[[package]]\nname = "fixture"\nversion = "0.1.0"\n'
        if lock_external:
            lock += (
                '\n[[package]]\nname = "demo"\nversion = "1.0.0"\n'
                'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
                'checksum = "0000000000000000000000000000000000000000000000000000000000000000"\n'
            )
        (project / "Cargo.lock").write_text(lock, encoding="utf-8")
        return project

    def cargo_metadata_payload(self, license_value: str | None) -> dict:
        package = {
            "id": "registry+https://github.com/rust-lang/crates.io-index#demo@1.0.0",
            "name": "demo",
            "version": "1.0.0",
            "source": "registry+https://github.com/rust-lang/crates.io-index",
            "manifest_path": "/tmp/demo/Cargo.toml",
        }
        if license_value is not None:
            package["license"] = license_value
        return {
            "workspace_members": ["path+file:///tmp/fixture#0.1.0"],
            "packages": [
                {
                    "id": "path+file:///tmp/fixture#0.1.0",
                    "name": "fixture",
                    "version": "0.1.0",
                    "source": None,
                    "manifest_path": "/tmp/fixture/Cargo.toml",
                },
                package,
            ],
        }

    def fake_cargo(self, payload: dict | None) -> Path:
        if payload is None:
            return self.make_fake_tool("cargo", "echo 'no cache' >&2\nexit 1\n")
        text = json.dumps(payload)
        return self.make_fake_tool("cargo", f"cat <<'EOF'\n{text}\nEOF\nexit 0\n")

    def test_rust_offline_metadata_mit_apache_pass_and_workspace_skipped(self) -> None:
        project = self.make_cargo_project("rust-pass")
        cargo_bin = self.fake_cargo(self.cargo_metadata_payload("MIT OR Apache-2.0"))
        trivy_bin = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "cargo",
                        "Target": "Cargo.lock",
                        "Packages": [
                            {"Name": "fixture", "Version": "0.1.0"},
                            {"Name": "demo", "Version": "1.0.0"},
                        ],
                    }
                ]
            }
        )
        env = {"PATH": f"{cargo_bin}:{trivy_bin}:{os.environ['PATH']}"}
        proc = self.run_license_check(project, extra_env=env)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertIn("ALLOWED cargo:demo@1.0.0", proc.stdout)
        self.assertNotIn("cargo:fixture@0.1.0", proc.stdout)

    def test_rust_offline_gpl_denied_unknown_and_missing_cache_prerequisite(self) -> None:
        project = self.make_cargo_project("rust-gpl")
        cargo_bin = self.fake_cargo(self.cargo_metadata_payload("GPL-3.0-only"))
        trivy_bin = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "cargo",
                        "Target": "Cargo.lock",
                        "Packages": [{"Name": "demo", "Version": "1.0.0"}],
                    }
                ]
            }
        )
        proc = self.run_license_check(
            project,
            extra_env={"PATH": f"{cargo_bin}:{trivy_bin}:{os.environ['PATH']}"},
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("DENIED cargo:demo@1.0.0", proc.stdout)
        self.assertIn("deny-strong", proc.stdout)

        unknown_project = self.make_cargo_project("rust-unknown")
        unknown_cargo = self.fake_cargo(self.cargo_metadata_payload(None))
        unknown = self.run_license_check(
            unknown_project,
            extra_env={"PATH": f"{unknown_cargo}:{trivy_bin}:{os.environ['PATH']}"},
        )
        self.assertNotEqual(unknown.returncode, 0)
        self.assertIn("UNKNOWN cargo:demo@1.0.0", unknown.stdout)

        missing_project = self.make_cargo_project("rust-missing-cache")
        missing_cargo = self.fake_cargo(None)
        empty_home = self.base / "empty-cargo-home"
        empty_home.mkdir()
        missing = self.run_license_check(
            missing_project,
            extra_env={
                "PATH": f"{missing_cargo}:{trivy_bin}:{os.environ['PATH']}",
                "CARGO_HOME": str(empty_home),
            },
        )
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("cargo fetch", self.combined(missing))
        self.assertIn("demo", self.combined(missing))

    def test_rust_registry_cache_fallback_and_license_file(self) -> None:
        project = self.make_cargo_project("rust-cache")
        cargo_bin = self.fake_cargo(None)
        trivy_bin = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "cargo",
                        "Target": "Cargo.lock",
                        "Packages": [{"Name": "demo", "Version": "1.0.0"}],
                    }
                ]
            }
        )
        cargo_home = self.base / "cargo-home"
        crate_dir = cargo_home / "registry/src/index.crates.io-123/demo-1.0.0"
        crate_dir.mkdir(parents=True)
        (crate_dir / "Cargo.toml").write_text(
            '[package]\nname = "demo"\nversion = "1.0.0"\nlicense-file = "LICENSE"\n',
            encoding="utf-8",
        )
        (crate_dir / "LICENSE").write_text(
            "MIT License\n\nPermission is hereby granted, free of charge, to any person "
            "obtaining a copy of this software\n",
            encoding="utf-8",
        )
        proc = self.run_license_check(
            project,
            extra_env={
                "PATH": f"{cargo_bin}:{trivy_bin}:{os.environ['PATH']}",
                "CARGO_HOME": str(cargo_home),
            },
        )
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertIn("ALLOWED cargo:demo@1.0.0", proc.stdout)

    # -- Node / other Trivy tests ---------------------------------------

    def npm_lock(self, project: Path, **versions: str) -> None:
        packages = {f"node_modules/{k}": {"version": v} for k, v in versions.items()}
        (project / "package-lock.json").write_text(
            json.dumps({"lockfileVersion": 3, "packages": packages})
        )

    def test_required_locks_config_and_empty_inventory(self) -> None:
        project = self.project("required")
        config = project / ".devbase/config.toml"
        self.assertEqual(self.run_license_check(project).returncode, 0)
        for value in (True, "uv.lock", [], [7], ["uv.lock", "uv.lock"]):
            with self.subTest(value=value), self.assertRaises(DEVBASE.DevbaseError):
                DEVBASE._required_locks({"inventory": {"required_locks": value}})
        for bad in ([], {}, {"locks": ["uv.lock"]}, {"required_locks": ["uv.lock"], "skip": []}):
            with self.subTest(bad=bad), self.assertRaises(DEVBASE.DevbaseError):
                DEVBASE._required_locks({"inventory": bad})
        for path in (
            "",
            "/uv.lock",
            "./uv.lock",
            "a/../uv.lock",
            "a//uv.lock",
            "a/uv.lock/",
            "a\\uv.lock",
            "C:/uv.lock",
            "a\nb/uv.lock",
            " */uv.lock",
            "*/uv.lock",
            "app /uv.lock",
            "app/package.json",
            "uv.lock ",
        ):
            with self.subTest(path=path), self.assertRaises(DEVBASE.DevbaseError):
                DEVBASE._required_locks({"inventory": {"required_locks": [path]}})
        for path in (
            "app/uv.lock",
            "app/Cargo.lock",
            "app/pnpm-lock.yaml",
            "app/package-lock.json",
        ):
            config.write_text(f'[license.inventory]\nrequired_locks = ["{path}"]\n')
            proc = self.run_license_check(project)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn(path, self.combined(proc))
        target = self.base / "package-lock.json"
        target.write_text('{"lockfileVersion":3,"packages":{}}')
        (project / "app").symlink_to(self.base, target_is_directory=True)
        self.assertNotEqual(self.run_license_check(project).returncode, 0)
        (project / "app").unlink()
        (project / "app").mkdir()
        lock = project / "app/package-lock.json"
        lock.symlink_to(target)
        self.assertNotEqual(self.run_license_check(project).returncode, 0)
        lock.unlink()
        shutil.copyfile(target, lock)
        tool = self.fake_trivy({"Results": []})
        env = {"PATH": f"{tool}:{os.environ['PATH']}"}
        proc = self.run_license_check(project, extra_env=env, extra=("--format", "json"))
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout)["inventory_manifests"], ["app/package-lock.json"])
        config.write_text("")
        self.assertEqual(self.run_license_check(project, extra_env=env).returncode, 0)

    def test_required_locks_empty_and_local_siblings(self) -> None:
        project = self.project("empty-siblings")
        (project / "web").mkdir()
        (project / "web/package-lock.json").write_text('{"lockfileVersion":3,"packages":{}}')
        (project / "package-lock.json").write_text(
            '{"lockfileVersion":3,"packages":{"node_modules/demo":{"version":"1.0.0"}}}'
        )
        (project / "uv.lock").write_text('[[package]]\nname="app"\nsource={virtual="."}\n')
        self.install_metadata(project, "1")
        result = {
            "Class": "lang-pkgs",
            "Type": "npm",
            "Target": "package-lock.json",
            "Packages": [{"Name": "demo", "Version": "1.0.0", "Licenses": ["MIT"]}],
        }
        env = {"PATH": f"{self.fake_trivy({'Results': [result]})}:{os.environ['PATH']}"}
        config = project / ".devbase/config.toml"
        empty = ["uv.lock", "web/package-lock.json"]
        config.write_text(
            '[license.inventory]\nrequired_locks=["web/package-lock.json","package-lock.json","uv.lock"]'
        )
        for extra in ((), ("--format", "json")):
            proc = self.run_license_check(project, extra_env=env, extra=extra)
            self.assertEqual(proc.returncode, 1, self.combined(proc))
            if extra:
                self.assertEqual(json.loads(proc.stdout)["inventory_manifests"], empty)
            else:
                for lock in empty:
                    self.assertIn(f"manifest: {lock};", proc.stdout)
        config.write_text("")
        self.assertEqual(self.run_license_check(project, extra_env=env).returncode, 0)

    def test_required_locks_reconcile_each_owner(self) -> None:
        project = self.project("owners")
        results = []
        expected = []
        for owner in (".", "apps/a", "apps/b", "apps/c"):
            result = self.uv_project(project, owner, "1")
            results.append(result)
            self.install_metadata(project / owner, "1")
            expected.append((result["Target"], "pypi:httpx@1"))

        def add_npm(path: str) -> None:
            lock = project / path
            lock.parent.mkdir(parents=True, exist_ok=True)
            packages = {}
            rows = []
            for name, flag in (("demo", "dev"), ("platform", "optional")):
                packages[f"node_modules/{name}"] = {"version": "1.0.0", flag: True}
                rows.append({"Name": name, "Version": "1.0.0", "Licenses": ["MIT"]})
                expected.append((path, f"npm:{name}@1.0.0"))
            lock.write_text(json.dumps({"lockfileVersion": 3, "packages": packages}))
            results.append({"Class": "lang-pkgs", "Type": "npm", "Target": path, "Packages": rows})

        def scan():
            tool = self.fake_trivy({"Results": results})
            return self.run_license_check(
                project,
                extra_env={"PATH": f"{tool}:{os.environ['PATH']}"},
                extra=("--format", "json"),
            )

        add_npm("package-lock.json")
        add_npm("apps/site/package-lock.json")
        required = [row["Target"] for row in results]
        (project / ".devbase/config.toml").write_text(
            f"[license.inventory]\nrequired_locks = {json.dumps(required)}\n"
        )
        proc = scan()
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        findings = json.loads(proc.stdout)["findings"]
        self.assertCountEqual([(f["lock"], f["package"]) for f in findings], expected)
        for path in required:
            lock = project / path
            contents = lock.read_bytes()
            lock.unlink()
            proc = scan()
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn(f"missing required locks: {path}", self.combined(proc))
            lock.write_bytes(contents)
        for index in (0, 1):
            rows = results[-1]["Packages"]
            removed = rows.pop(index)
            proc = scan()
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn(removed["Name"], self.combined(proc))
            rows.insert(index, removed)
        shutil.rmtree(project / "apps/b/.venv")
        proc = scan()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("apps/b/uv.lock", self.combined(proc))
        self.install_metadata(project / "apps/b", "1")
        add_npm("extra/package-lock.json")
        for licenses, decision in ((["GPL-3.0-only"], "DENIED"), ([], "UNKNOWN")):
            results[-1]["Packages"][0]["Licenses"] = licenses
            proc = scan()
            self.assertNotEqual(proc.returncode, 0)
            findings = json.loads(proc.stdout)["findings"]
            self.assertCountEqual([(f["lock"], f["package"]) for f in findings], expected)
            self.assertEqual(
                [f["lock"] for f in findings if f["decision"] == decision],
                ["extra/package-lock.json"],
            )

    def test_required_locks_mixed_uv_sources_fail_even_without_opt_in(self) -> None:
        project = self.project("mixed")
        self.uv_project(project, "app", "1")
        lock = project / "app/uv.lock"
        text = lock.read_text()
        tool = self.fake_trivy({"Results": []})
        for local in ("editable", "virtual", "directory"):
            lock.write_text(text.replace("registry =", f'{local} = ".", registry ='))
            proc = self.run_license_check(
                project, extra_env={"PATH": f"{tool}:{os.environ['PATH']}"}
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("app/uv.lock: ambiguous uv.lock source", self.combined(proc))

    def test_npm_targets_and_workspace(self) -> None:
        project = self.project("npm")
        packages = {
            "": {
                "name": "@@PROJECT_NAME@@",
                "version": "0.1.0",
                "workspaces": ["apps/*"],
                "devDependencies": {"demo": "1.0.0"},
            },
            "apps/lib": {"name": "@test/lib", "version": "1.0.0"},
            "node_modules/@test/lib": {"resolved": "apps/lib", "link": True},
            "node_modules/demo": {"version": "1.0.0", "dev": True, "license": "MIT"},
            "node_modules/@test/platform": {
                "version": "2.0.0",
                "optional": True,
                "license": "MPL-2.0",
            },
        }
        targets = ["package-lock.json", "site/package-lock.json"]
        for target in targets:
            path = project / target
            path.parent.mkdir(exist_ok=True)
            path.write_text(json.dumps({"lockfileVersion": 3, "packages": packages}))
        real = self.run_license_check(project)
        self.assertEqual(real.stdout.count("ALLOWED npm:demo@1.0.0"), 2, self.combined(real))
        self.assertEqual(real.stdout.count("DENIED npm:@test/platform@2.0.0"), 2)
        self.assertNotIn("npm:@test/lib", real.stdout)
        rows = [
            {"Name": "demo", "Version": "1.0.0"},
            {"Name": "@test/platform", "Version": "2.0.0", "Licenses": ["MIT"]},
            {"Name": "@test/lib", "Version": "1.0.0"},
        ]
        results = [
            {"Class": "lang-pkgs", "Type": "npm", "Target": t, "Packages": rows} for t in targets
        ]

        def scan():
            tool = self.fake_trivy({"Results": results})
            return self.run_license_check(
                project,
                extra_env={"PATH": f"{tool}:{os.environ['PATH']}"},
                extra=("--format", "json"),
            )

        proc = scan()
        findings = json.loads(proc.stdout)["findings"]
        self.assertEqual(sorted(f["lock"] for f in findings if f["decision"] == "UNKNOWN"), targets)
        self.assertEqual(len(findings), 4)
        results[1]["Packages"] = rows[:1]
        self.assertIn("@test/platform@2.0.0", scan().stderr)
        results.pop()
        self.assertIn(targets[1], scan().stderr)

    def test_npm_ambiguous_workspace_and_malformed_lock(self) -> None:
        lock = self.base / "package-lock.json"
        for target in ("../lib", "apps/lib", "apps/missing"):
            packages = {
                "": {"workspaces": ["apps/*"]},
                "apps/lib": {"version": "1.0.0"},
                "node_modules/lib": {"link": True, "resolved": target},
                "node_modules/demo/node_modules/lib": {"version": "1.0.0"},
            }
            lock.write_text(json.dumps({"lockfileVersion": 3, "packages": packages}))
            self.assertRaises(DEVBASE.DevbaseError, DEVBASE._npm_identities, lock)
        member = {"name": "demo", "version": "1.0.0"}
        graph = {
            "": {"workspaces": ["apps/*"]},
            "apps/demo": member,
            "node_modules/demo": {"link": True, "resolved": "apps/demo"},
        }
        lock.write_text(json.dumps({"lockfileVersion": 3, "packages": graph}))
        self.assertEqual(DEVBASE._npm_identities(lock), (set(), {("demo", "1.0.0")}))
        graph["apps/demo"] = {**member, "devDependencies": {"missing": "1"}}
        lock.write_text(json.dumps({"lockfileVersion": 3, "packages": graph}))
        self.assertRaises(DEVBASE.DevbaseError, DEVBASE._npm_identities, lock)
        for text in ("{}", '{"lockfileVersion":3,"packages":{},"packages":{}}', "{"):
            lock.write_text(text)
            self.assertRaises(DEVBASE.DevbaseError, DEVBASE._npm_identities, lock)

    def test_node_trivy_fixture_allow_deny_unknown_and_json(self) -> None:
        project = self.project("node-project")
        self.npm_lock(
            project,
            **{"mit-lib": "1.0.0", "gpl-lib": "2.0.0", "dual-lib": "3.0.0", "unknown-lib": "4.0.0"},
        )
        report = {
            "Results": [
                {
                    "Target": "package-lock.json",
                    "Class": "lang-pkgs",
                    "Type": "npm",
                    "Packages": [
                        {
                            "Name": "mit-lib",
                            "Version": "1.0.0",
                            "Licenses": ["MIT"],
                            "Relationship": "indirect",
                        },
                        {
                            "Name": "gpl-lib",
                            "Version": "2.0.0",
                            "Licenses": ["GPL-3.0-only"],
                            "Relationship": "indirect",
                        },
                        {
                            "Name": "dual-lib",
                            "Version": "3.0.0",
                            "Licenses": ["MIT OR GPL-3.0-only"],
                        },
                        {"Name": "unknown-lib", "Version": "4.0.0"},
                        {"Name": "root", "Version": "1.0.0", "Relationship": "root"},
                    ],
                }
            ]
        }
        bin_dir = self.fake_trivy(report)
        env = {"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        proc = self.run_license_check(project, extra_env=env)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("ALLOWED npm:mit-lib@1.0.0", proc.stdout)
        self.assertIn("ALLOWED npm:dual-lib@3.0.0", proc.stdout)
        self.assertIn("DENIED npm:gpl-lib@2.0.0", proc.stdout)
        self.assertIn("UNKNOWN npm:unknown-lib@4.0.0", proc.stdout)
        self.assertNotIn("npm:root@1.0.0", proc.stdout)

        json_proc = self.run_license_check(project, extra_env=env, extra=("--format", "json"))
        self.assertNotEqual(json_proc.returncode, 0)
        payload = json.loads(json_proc.stdout)
        self.assertEqual(payload["schema_version"], 1)
        self.assertFalse(payload["ok"])
        by_package = {item["package"]: item for item in payload["findings"]}
        self.assertEqual(by_package["npm:mit-lib@1.0.0"]["decision"], "ALLOWED")
        self.assertEqual(by_package["npm:gpl-lib@2.0.0"]["tier"], "deny-strong")
        self.assertEqual(by_package["npm:unknown-lib@4.0.0"]["decision"], "UNKNOWN")

    def test_absent_manifests_and_scanner_failure(self) -> None:
        project = self.project("empty-project")
        empty = self.run_license_check(project)
        self.assertEqual(empty.returncode, 0, self.combined(empty))
        self.assertIn("no dependency manifests", empty.stdout)

        manifest_project = self.project("scan-failure")
        (manifest_project / "package-lock.json").write_text("{}\n", encoding="utf-8")
        failing_bin = self.make_fake_tool("trivy", "echo 'scanner exploded' >&2\nexit 2\n")
        failure = self.run_license_check(
            manifest_project,
            extra_env={"PATH": f"{failing_bin}:{os.environ['PATH']}"},
        )
        self.assertNotEqual(failure.returncode, 0)
        self.assertIn("trivy license scan failed", self.combined(failure))

    def test_trivy_missing_and_invalid_json_fail_closed(self) -> None:
        project = self.project("scanner-contracts")
        (project / "package-lock.json").write_text("{}\n", encoding="utf-8")

        empty_path = self.base / "empty-path"
        empty_path.mkdir()
        missing = self.run_license_check(project, extra_env={"PATH": str(empty_path)})
        self.assertNotEqual(missing.returncode, 0)
        combined_missing = self.combined(missing)
        self.assertIn("trivy executable not found", combined_missing)
        self.assertIn("trivy 0.77.0", combined_missing)

        invalid_json_bin = self.make_fake_tool("trivy", "echo 'not-json'\nexit 0\n")
        invalid_json = self.run_license_check(
            project, extra_env={"PATH": f"{invalid_json_bin}:{os.environ['PATH']}"}
        )
        self.assertNotEqual(invalid_json.returncode, 0)
        self.assertIn("trivy license scan returned invalid JSON", self.combined(invalid_json))

    def test_go_manifest_trivy_missing_license_metadata_fails_closed_unknown(self) -> None:
        project = self.project("go-unknown")
        (project / "go.mod").write_text(
            "module example.invalid/fixture\n\ngo 1.22\n\nrequire example.invalid/demo v1.0.0\n",
            encoding="utf-8",
        )
        bin_dir = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "gomod",
                        "Packages": [{"Name": "example.invalid/demo", "Version": "v1.0.0"}],
                    }
                ]
            }
        )
        proc = self.run_license_check(
            project, extra_env={"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("UNKNOWN golang:example.invalid/demo@v1.0.0", proc.stdout)
        self.assertIn("tier=unknown", proc.stdout)

    def test_unsupported_manifests_fail_closed_text_and_json(self) -> None:
        unsupported_files = (
            "bun.lock",
            "bun.lockb",
            "deno.lock",
            "composer.json",
            "composer.lock",
            "Gemfile",
            "Gemfile.lock",
            "Package.resolved",
            "mix.lock",
            "go.work",
        )
        for index, name in enumerate(unsupported_files):
            with self.subTest(file=name):
                project = self.project(f"unsupported-{index}")
                (project / name).write_text("fixture\n", encoding="utf-8")
                proc = self.run_license_check(project)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(
                    f"unsupported dependency manifest: {name}; "
                    "license policy cannot verify this ecosystem yet",
                    proc.stdout,
                )

        package_only = self.project("package-only")
        (package_only / "package.json").write_text(
            '{"name": "fixture", "version": "1.0.0"}\n', encoding="utf-8"
        )
        proc = self.run_license_check(package_only)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn(
            "unsupported dependency manifest: package.json; "
            "license policy cannot verify this ecosystem yet",
            proc.stdout,
        )

        both = self.project("bun-package")
        (both / "package.json").write_text('{"name": "fixture"}\n', encoding="utf-8")
        (both / "bun.lock").write_text(
            '{"lockfileVersion": 1, "packages": {"mit-lib": ["mit-lib@1.0.0"]}}\n',
            encoding="utf-8",
        )
        json_proc = self.run_license_check(both, extra=("--format", "json"))
        self.assertNotEqual(json_proc.returncode, 0)
        payload = json.loads(json_proc.stdout)
        self.assertEqual(payload["schema_version"], 1)
        self.assertFalse(payload["ok"])
        self.assertFalse(payload["no_manifest"])
        self.assertEqual(payload["error"], "unsupported dependency manifests")
        self.assertEqual(payload["unsupported_manifests"], ["bun.lock", "package.json"])
        self.assertEqual(payload["findings"], [])
        text_both = self.run_license_check(both)
        self.assertNotEqual(text_both.returncode, 0)
        self.assertLess(text_both.stdout.index("bun.lock"), text_both.stdout.index("package.json"))

        bun_lockb = self.project("bun-lockb")
        (bun_lockb / "bun.lockb").write_bytes(b"binary-lock-fixture")
        lockb_proc = self.run_license_check(bun_lockb, extra=("--format", "json"))
        self.assertNotEqual(lockb_proc.returncode, 0)
        lockb_payload = json.loads(lockb_proc.stdout)
        self.assertEqual(lockb_payload["unsupported_manifests"], ["bun.lockb"])

    def test_package_json_alongside_supported_lockfile_is_valid(self) -> None:
        project = self.project("node-supported")
        (project / "package.json").write_text(
            '{"name": "fixture", "version": "1.0.0"}\n', encoding="utf-8"
        )
        self.npm_lock(project, **{"mit-lib": "1.0.0"})
        bin_dir = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "npm",
                        "Target": "package-lock.json",
                        "Packages": [
                            {
                                "Name": "mit-lib",
                                "Version": "1.0.0",
                                "Licenses": ["MIT"],
                            }
                        ],
                    }
                ]
            }
        )
        proc = self.run_license_check(
            project, extra_env={"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        )
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertIn("ALLOWED npm:mit-lib@1.0.0", proc.stdout)
        self.assertNotIn("npm:fixture@1.0.0", proc.stdout)

    def test_empty_recognized_manifest_is_clean_but_missing_inventory_fails_closed(self) -> None:
        project = self.project("empty-lockfile")
        (project / "package-lock.json").write_text(
            '{"name": "fixture", "version": "1.0.0", "lockfileVersion": 3, "packages": {}}\n',
            encoding="utf-8",
        )
        empty_bin = self.fake_trivy({"Results": []})
        empty = self.run_license_check(
            project, extra_env={"PATH": f"{empty_bin}:{os.environ['PATH']}"}
        )
        self.assertEqual(empty.returncode, 0, self.combined(empty))
        self.assertIn("OK no dependency packages found", empty.stdout)

        empty_json = self.run_license_check(
            project,
            extra_env={"PATH": f"{empty_bin}:{os.environ['PATH']}"},
            extra=("--format", "json"),
        )
        self.assertEqual(empty_json.returncode, 0, self.combined(empty_json))
        payload = json.loads(empty_json.stdout)
        self.assertTrue(payload["ok"])
        self.assertFalse(payload["no_manifest"])
        self.assertEqual(payload["findings"], [])

        declares_project = self.project("declares-no-inventory")
        (declares_project / "go.mod").write_text(
            "module example.invalid/fixture\n\ngo 1.22\n\nrequire example.invalid/demo v1.0.0\n",
            encoding="utf-8",
        )
        declares = self.run_license_check(
            declares_project,
            extra_env={"PATH": f"{empty_bin}:{os.environ['PATH']}"},
        )
        self.assertNotEqual(declares.returncode, 0)
        self.assertIn(
            "dependency inventory is empty for manifest: go.mod; "
            "license policy cannot verify dependencies",
            declares.stdout,
        )
        declares_json = self.run_license_check(
            declares_project,
            extra_env={"PATH": f"{empty_bin}:{os.environ['PATH']}"},
            extra=("--format", "json"),
        )
        self.assertNotEqual(declares_json.returncode, 0)
        declares_payload = json.loads(declares_json.stdout)
        self.assertFalse(declares_payload["ok"])
        self.assertEqual(declares_payload["error"], "dependency inventory is empty")
        self.assertEqual(declares_payload["inventory_manifests"], ["go.mod"])

    def test_cli_override_exception_passes_and_reports_reason(self) -> None:
        project = self.project(
            "node-exception",
            config=self.make_config(
                exceptions=[
                    {
                        "package": "npm:gpl-lib@2.0.0",
                        "license": "GPL-3.0-only",
                        "reason": "Approved exception",
                    }
                ]
            ),
        )
        self.npm_lock(project, **{"gpl-lib": "2.0.0"})
        bin_dir = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "npm",
                        "Target": "package-lock.json",
                        "Packages": [
                            {
                                "Name": "gpl-lib",
                                "Version": "2.0.0",
                                "Licenses": ["GPL-3.0-only"],
                            }
                        ],
                    }
                ]
            }
        )
        proc = self.run_license_check(
            project, extra_env={"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        )
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertIn("EXCEPTION npm:gpl-lib@2.0.0", proc.stdout)
        self.assertIn("Approved exception", proc.stdout)

    def test_policy_path_override_and_policy_errors(self) -> None:
        project = self.project("custom-policy")
        self.npm_lock(project, **{"custom-lib": "1.0.0"})
        bin_dir = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "npm",
                        "Target": "package-lock.json",
                        "Packages": [
                            {
                                "Name": "custom-lib",
                                "Version": "1.0.0",
                                "Licenses": ["Custom-1.0"],
                            }
                        ],
                    }
                ]
            }
        )
        env = {"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        default_proc = self.run_license_check(project, extra_env=env)
        self.assertNotEqual(default_proc.returncode, 0)
        self.assertIn("UNKNOWN npm:custom-lib@1.0.0", default_proc.stdout)

        custom_policy = self.base / "custom-policy.toml"
        custom_policy.write_text(
            'schema_version = 1\nallow = ["Custom-1.0"]\ndeny_strong = []\ndeny_weak = []\n',
            encoding="utf-8",
        )
        overridden = self.run_license_check(
            project,
            extra_env=env,
            extra=("--policy", str(custom_policy)),
        )
        self.assertEqual(overridden.returncode, 0, self.combined(overridden))
        self.assertIn("ALLOWED npm:custom-lib@1.0.0", overridden.stdout)

        missing_policy = self.run_license_check(
            project,
            extra_env=env,
            extra=("--policy", str(self.base / "missing-policy.toml")),
        )
        self.assertNotEqual(missing_policy.returncode, 0)
        self.assertIn("missing license policy table", self.combined(missing_policy))

        invalid_policy = self.base / "invalid-policy.toml"
        invalid_policy.write_text(
            "schema_version = 2\nallow = []\ndeny_strong = []\ndeny_weak = []\n",
            encoding="utf-8",
        )
        invalid = self.run_license_check(
            project,
            extra_env=env,
            extra=("--policy", str(invalid_policy)),
        )
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn("schema_version must be 1", self.combined(invalid))

    def test_invalid_project_license_policy_config_fails_closed(self) -> None:
        project = self.project("invalid-config")
        (project / "package-lock.json").write_text("{}\n", encoding="utf-8")
        (project / ".devbase" / "config.toml").write_text(
            '[license.policy]\nallow = [""]\ndeny = []\n',
            encoding="utf-8",
        )
        bin_dir = self.fake_trivy({"Results": []})
        invalid_allow = self.run_license_check(
            project, extra_env={"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        )
        self.assertNotEqual(invalid_allow.returncode, 0)
        self.assertIn("license.policy.allow", self.combined(invalid_allow))

        (project / ".devbase" / "config.toml").write_text(
            "[license.policy]\n"
            "allow = []\n"
            "deny = []\n"
            "\n"
            "[[license.policy.exceptions]]\n"
            'package = "npm:demo@1.0.0"\n'
            'license = "GPL-3.0-only"\n'
            'reason = ""\n',
            encoding="utf-8",
        )
        invalid_exception = self.run_license_check(
            project, extra_env={"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        )
        self.assertNotEqual(invalid_exception.returncode, 0)
        self.assertIn("reason", self.combined(invalid_exception))

        (project / ".devbase" / "config.toml").unlink()
        missing_config = self.run_license_check(
            project, extra_env={"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        )
        self.assertNotEqual(missing_config.returncode, 0)
        self.assertIn("config not found", self.combined(missing_config))

    def test_reserved_unknown_marker_rejected_before_scanning_in_both_modes(self) -> None:
        project = self.project("unknown-allow")
        self.npm_lock(project, **{"demo-lib": "1.0.0"})
        sentinel = self.base / "trivy-called"
        bin_dir = self.make_fake_tool("trivy", f'echo called > "{sentinel}"\nexit 1\n')
        env = {"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        config_path = project / ".devbase" / "config.toml"
        compatibility = '\n[license.compatibility]\ntargets = ["linux-x64"]\n'
        modes = (
            ((), ""),
            (("--format", "json"), ""),
            ((), compatibility),
            (("--format", "json"), compatibility),
            (("--prepare",), ""),
        )
        for allow in (["UNKNOWN"], [" UNKNOWN "], ["\tUNKNOWN\n"]):
            for extra, suffix in modes:
                config_path.write_text(
                    f"[license.policy]\nallow = {json.dumps(allow)}\ndeny = []" + suffix,
                    encoding="utf-8",
                )
                proc = self.run_license_check(project, extra_env=env, extra=extra)
                self.assertNotEqual(proc.returncode, 0, allow)
                self.assertIn("license.policy.allow", proc.stderr)
                self.assertIn("UNKNOWN", proc.stderr)
                self.assertEqual(proc.stdout, "")
        self.assertFalse(sentinel.exists())
        config_path.write_text(
            '[license.policy]\nallow = ["UNKNOWN-1.0"]\ndeny = []\n',
            encoding="utf-8",
        )
        loaded = DEVBASE.load_project_config(project)
        self.assertEqual(loaded["license"]["policy"]["allow"], ["UNKNOWN-1.0"])

    def test_reserved_unknown_marker_rejected_in_policy_table_allow(self) -> None:
        project = self.project("unknown-policy-allow")
        self.npm_lock(project, **{"demo-lib": "1.0.0"})
        sentinel = self.base / "trivy-called-policy"
        bin_dir = self.make_fake_tool("trivy", f'echo called > "{sentinel}"\nexit 1\n')
        env = {"PATH": f"{bin_dir}:{os.environ['PATH']}"}
        custom_policy = self.base / "reserved-allow.toml"
        for allow in (["UNKNOWN"], [" UNKNOWN "], ["\tUNKNOWN\n"]):
            custom_policy.write_text(
                "schema_version = 1\n"
                f"allow = {json.dumps(allow)}\n"
                "deny_strong = []\n"
                "deny_weak = []\n",
                encoding="utf-8",
            )
            proc = self.run_license_check(
                project,
                extra_env=env,
                extra=("--policy", str(custom_policy), "--format", "json"),
            )
            self.assertNotEqual(proc.returncode, 0, allow)
            self.assertIn("'allow'", proc.stderr)
            self.assertIn("UNKNOWN", proc.stderr)
            self.assertEqual(proc.stdout, "")
        self.assertFalse(sentinel.exists())
        custom_policy.write_text(
            'schema_version = 1\nallow = ["Custom-1.0"]\ndeny_strong = []\ndeny_weak = []\n',
            encoding="utf-8",
        )
        policy = DEVBASE.load_license_policy(custom_policy)
        self.assertEqual(policy["allow"], frozenset({"Custom-1.0"}))

    def test_unknown_decisions_exceptions_and_precedence_are_preserved(self) -> None:
        def demo(expression: str) -> DEVBASE.LicensePackage:
            return DEVBASE.LicensePackage("npm", "demo", "1.0.0", (expression,))

        missing = DEVBASE.LicensePackage("npm", "demo", "1.0.0", ())
        for expression in (
            "UNKNOWN",
            "MIT AND UNKNOWN",
            "MIT AND (",
            "Unlisted-1.0",
            "Apache-2.0 WITH Unknown-exception",
        ):
            result = DEVBASE.evaluate_license_package(demo(expression), self.policy, self.config)
            self.assertEqual(result.decision, "UNKNOWN", expression)
        missing_result = DEVBASE.evaluate_license_package(missing, self.policy, self.config)
        self.assertEqual(
            (missing_result.decision, missing_result.tier, missing_result.license_expression),
            ("UNKNOWN", "unknown", "UNKNOWN"),
        )
        for expression in ("MIT OR UNKNOWN", "UNKNOWN OR MIT"):
            result = DEVBASE.evaluate_license_package(demo(expression), self.policy, self.config)
            self.assertEqual((result.decision, result.tier), ("ALLOWED", "allow"), expression)

        exception = {
            "package": "npm:demo@1.0.0",
            "license": "UNKNOWN",
            "reason": "Reviewed missing metadata",
        }
        exception_config = self.make_config(exceptions=[exception])
        for package in (
            missing,
            demo("UNKNOWN"),
            demo("MIT AND UNKNOWN"),
            demo("MIT AND ("),
        ):
            result = DEVBASE.evaluate_license_package(package, self.policy, exception_config)
            self.assertEqual(result.decision, "EXCEPTION")
            self.assertEqual(result.tier, "exception")
            self.assertEqual(result.detail, "Reviewed missing metadata")
        self.assertEqual(
            DEVBASE.evaluate_license_package(
                demo("Unlisted-1.0"), self.policy, exception_config
            ).decision,
            "UNKNOWN",
        )
        other = DEVBASE.LicensePackage("npm", "other", "1.0.0", ())
        self.assertEqual(
            DEVBASE.evaluate_license_package(other, self.policy, exception_config).decision,
            "UNKNOWN",
        )
        deny_config = self.make_config(deny=["UNKNOWN"], exceptions=[exception])
        denied = DEVBASE.evaluate_license_package(missing, self.policy, deny_config)
        self.assertEqual((denied.decision, denied.tier), ("DENIED", "project-deny"))

        allow_config = self.make_config(allow=["Unicode-DFS-2016"])
        project = self.project("additional-allow", config=allow_config)
        loaded = DEVBASE.load_project_config(project)
        self.assertEqual(loaded["license"]["policy"]["allow"], ["Unicode-DFS-2016"])
        allowed = DEVBASE.evaluate_license_package(demo("Unicode-DFS-2016"), self.policy, loaded)
        self.assertEqual((allowed.decision, allowed.tier), ("ALLOWED", "allow"))

    def test_synced_runtime_runs_standalone_policy_without_project_copy(self) -> None:
        project = self.project("runtime-license")
        config_path = project / ".devbase" / "config.toml"
        config_path.write_text(
            "\n".join(
                [
                    "[devbase]",
                    'profiles = ["core"]',
                    "components = []",
                    "exclude_components = []",
                    f"source = {json.dumps(str(REPO_ROOT))}",
                    "extensions = []",
                    "",
                    "[license]",
                    'copyright_holder = "Runtime License Test"',
                    'copyright_year = "2026"',
                    "",
                    "[license.policy]",
                    "allow = []",
                    "deny = []",
                    "",
                    "[overrides]",
                    "exclude = []",
                    "",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        cache = self.base / "cache"
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        for key in ("CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
            env.pop(key, None)
        env["XDG_CACHE_HOME"] = str(cache)
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        sync = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "devbase.py"),
                "sync",
                "--project",
                str(project),
                "--remote",
                *target_args(REPO_ROOT),
            ],
            cwd=str(project),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(sync.returncode, 0, self.combined(sync))

        entries = {
            path.relative_to(project / ".devbase").as_posix()
            for path in (project / ".devbase").rglob("*")
            if path.is_file()
        }
        self.assertLessEqual(entries, {"config.toml", "manifest.json"})
        self.assertFalse((project / ".devbase" / "packs").exists())

        manifest = json.loads((project / ".devbase" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema_version"], 3)
        self.assertRegex(manifest["runtime_sha256"], r"^[0-9a-f]{64}$")
        self.assertNotIn(".devbase/packs/licenses/license_policy.py", manifest["files"])
        self.assertNotIn(".devbase/packs/licenses/license-policy.toml", manifest["files"])
        runtime = cache / "devbase" / manifest["base_source"]["commit"] / manifest["runtime_sha256"]
        policy_script = runtime / "packs" / "licenses" / "license_policy.py"
        policy_table = runtime / "packs" / "licenses" / "license-policy.toml"
        self.assertTrue(policy_script.is_file(), runtime)
        self.assertTrue(policy_table.is_file(), runtime)
        self.assertEqual(
            policy_script.read_bytes(),
            (REPO_ROOT / "packs" / "licenses" / "license_policy.py").read_bytes(),
        )
        self.assertEqual(
            policy_table.read_bytes(),
            (REPO_ROOT / "packs" / "licenses" / "license-policy.toml").read_bytes(),
        )

        standalone = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(policy_script),
                "licenses",
                "--project",
                str(project),
            ],
            cwd=str(project),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(standalone.returncode, 0, self.combined(standalone))
        self.assertIn("no dependency manifests", standalone.stdout)

        run_check = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(REPO_ROOT / "scripts" / "devbase.py"),
                "run-check",
                "dev:check-core-license-policy",
                "--project",
                str(project),
                "--devbase",
                str(REPO_ROOT),
            ],
            cwd=str(project),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(run_check.returncode, 0, self.combined(run_check))
        self.assertIn("no dependency manifests", run_check.stdout)

        isolated = self.base / "isolated-pack"
        isolated.mkdir()
        orphan = isolated / "license_policy.py"
        orphan.write_bytes(policy_script.read_bytes())
        missing_policy = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(orphan),
                "licenses",
                "--project",
                str(project),
            ],
            cwd=str(project),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(missing_policy.returncode, 0)
        self.assertIn("missing license policy table", self.combined(missing_policy))

    def test_pack_script_is_standalone_stdlib_only(self) -> None:
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("scripts/devbase", text)
        self.assertNotIn("from devbase", text)
        self.assertNotIn("import devbase", text)


if __name__ == "__main__":
    unittest.main()
