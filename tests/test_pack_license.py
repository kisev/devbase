"""Offline tests for the standalone DevBase license policy pack."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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

    def test_overrides_allow_deny_exception_and_precedence(self) -> None:
        allow_config = self.make_config(allow=["Unicode-3.0"])
        package = DEVBASE.LicensePackage("npm", "demo", "1.0.0", ("Unicode-3.0",))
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

    def test_node_trivy_fixture_allow_deny_unknown_and_json(self) -> None:
        project = self.project("node-project")
        (project / "package-lock.json").write_text("{}\n", encoding="utf-8")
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
        (project / "package-lock.json").write_text(
            '{"name": "fixture", "version": "1.0.0", "lockfileVersion": 3, "packages": {}}\n',
            encoding="utf-8",
        )
        bin_dir = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "npm",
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
        (project / "package-lock.json").write_text("{}\n", encoding="utf-8")
        bin_dir = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "npm",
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
        (project / "package-lock.json").write_text("{}\n", encoding="utf-8")
        bin_dir = self.fake_trivy(
            {
                "Results": [
                    {
                        "Class": "lang-pkgs",
                        "Type": "npm",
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

    def test_pack_script_is_standalone_stdlib_only(self) -> None:
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("scripts/devbase", text)
        self.assertNotIn("from devbase", text)
        self.assertNotIn("import devbase", text)


if __name__ == "__main__":
    unittest.main()
