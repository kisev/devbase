"""Offline contract tests for the optional security profile and checks.

Uses only the standard library, isolated temporary fixtures and fake gitleaks/trivy
executables. No real scans, network access or secret material are used.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import TypedDict

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"


class SecurityCheckExpectation(TypedDict):
    component: str
    tool: str
    command: str
    tiers: list[str]


EXPECTED_SECURITY_CHECKS: dict[str, SecurityCheckExpectation] = {
    "secrets": {
        "component": "security.secrets",
        "tool": "gitleaks",
        "command": "gitleaks dir . --redact --no-banner --exit-code 1",
        "tiers": ["full"],
    },
    "vulnerabilities": {
        "component": "security.vulnerabilities",
        "tool": "trivy",
        "command": (
            "trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update "
            "--skip-version-check --exit-code 1 ."
        ),
        "tiers": ["full"],
    },
}

GITLEAKS_ARGV = ["dir", ".", "--redact", "--no-banner", "--exit-code", "1"]
TRIVY_ARGV = [
    "fs",
    "--scanners",
    "vuln",
    "--offline-scan",
    "--skip-db-update",
    "--skip-check-update",
    "--skip-version-check",
    "--exit-code",
    "1",
    ".",
]


def _load_devbase_module():
    spec = importlib.util.spec_from_file_location("devbase_security_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DEVBASE = _load_devbase_module()


def write_gates(
    project: Path,
    mapping: dict[str, str],
    *,
    full: list[str] | None = None,
) -> None:
    tasks = sorted(set(mapping.values()))
    full_tasks = ["unit-test", *tasks] if full is None else full
    prepush = ["unit-test"]
    license_task = mapping.get("core.license-policy")
    if license_task and license_task in full_tasks:
        prepush.append(license_task)
    lines = [
        f"required = {json.dumps(['unit-test', *tasks])}",
        'fast = ["unit-test"]',
        f"pre-push = {json.dumps(prepush)}",
        f"full = {json.dumps(full_tasks)}",
        "",
        "[profile_checks]",
    ]
    for key in sorted(mapping):
        lines.append(f"{json.dumps(key)} = {json.dumps(mapping[key])}")
    path = project / ".devbase" / "gates.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class TestSecurity:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.base = tmp_path

    # -- fixture helpers -------------------------------------------------

    def _offline_env(self, **extra: str) -> dict[str, str]:
        env = os.environ.copy()
        unreachable_proxy = "http://127.0.0.1:9"
        for key in (
            "http_proxy",
            "https_proxy",
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "ALL_PROXY",
            "all_proxy",
        ):
            env[key] = unreachable_proxy
        env["NO_PROXY"] = ""
        env["no_proxy"] = ""
        env.pop("DEVBASE_HOME", None)
        env.pop("CI", None)
        env.pop("DEVBASE_SOURCE", None)
        env.pop("DEVBASE_TASKFILE", None)
        env["XDG_CACHE_HOME"] = str(self.base / "cache")
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env.update(extra)
        return env

    def _git(self, repo: Path, *args: str) -> str:
        proc = subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=DevBase Test",
                "-c",
                "user.email=devbase-test@example.invalid",
                *args,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout.strip()

    def make_source(self) -> Path:
        source = self.base / "source"
        for directory in (
            "scripts",
            "remote",
            "core",
            "stacks",
            "templates/hooks",
            "packs/licenses",
        ):
            shutil.copytree(
                REPO / directory, source / directory, ignore=shutil.ignore_patterns("__pycache__")
            )
        self._git(source, "init")
        self._git(source, "add", "-A")
        self._git(source, "commit", "-m", "initial security fixture")
        return source

    def make_project(
        self,
        source: Path,
        *,
        name: str = "project",
        profiles: list[str] | None = None,
        components: list[str] | None = None,
        exclude_components: list[str] | None = None,
    ) -> Path:
        project = self.base / name
        project.mkdir(parents=True, exist_ok=True)
        config = {
            "devbase": {
                "profiles": list(profiles if profiles is not None else ["core"]),
                "components": list(components or []),
                "exclude_components": list(exclude_components or []),
                "source": str(source),
                "extensions": [],
            },
            "license": {
                "copyright_holder": "DevBase Security Test",
                "copyright_year": "2026",
                "policy": {"allow": [], "deny": [], "exceptions": []},
            },
            "overrides": {"exclude": [], "excluded_tools": [], "paths": {}},
        }
        DEVBASE.dump_config(config, project / ".devbase" / "config.toml")
        return project

    def run_cli(
        self,
        command: str,
        project: Path,
        *extra: str,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        run_env = self._offline_env()
        if env:
            run_env.update(env)
        return subprocess.run(
            [sys.executable, str(SCRIPT), command, "--project", str(project), *extra],
            cwd=str(project),
            env=run_env,
            capture_output=True,
            text=True,
            check=False,
        )

    def combined(self, proc: subprocess.CompletedProcess[str]) -> str:
        return (proc.stdout or "") + (proc.stderr or "")

    def check_mapping(self, source: Path, project: Path) -> dict[str, str]:
        config = DEVBASE.load_config(project / ".devbase" / "config.toml")
        profiles = DEVBASE.canonical_profiles(config)
        checks = DEVBASE.load_profile_checks(source, profiles, config)
        return {check.key: check.task_name for check in checks}

    def snapshot(self, root: Path) -> dict[str, bytes]:
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file()
        }

    # -- static contracts ------------------------------------------------

    def test_static_check_contracts_tools_tiers_and_catalog(self, subtests) -> None:
        checks_data = tomllib.loads(
            (REPO / "stacks" / "security" / "checks.toml").read_text(encoding="utf-8")
        )
        assert set(checks_data) == {"checks"}
        checks = checks_data["checks"]
        assert isinstance(checks, list)
        assert [check["id"] for check in checks] == ["secrets", "vulnerabilities"]
        for check in checks:
            expected = EXPECTED_SECURITY_CHECKS[check["id"]]
            with subtests.test(check=check["id"]):
                assert set(check) == {"id", "component", "tool", "description", "command", "tiers"}
                assert check["component"] == expected["component"]
                assert check["tool"] == expected["tool"]
                assert check["command"] == expected["command"]
                assert check["tiers"] == expected["tiers"]
                assert check["tiers"] == ["full"]
                assert "--scanners license" not in check["command"]
                assert "license_policy" not in check["command"]
                assert "download" not in check["command"]
                assert "http" not in check["command"]

        assert DEVBASE.PROFILES.count("security") == 1
        assert "security" in DEVBASE.OPTIONAL_PROFILES
        assert "security.secrets" in DEVBASE.COMPONENTS
        assert "security.vulnerabilities" in DEVBASE.COMPONENTS
        assert "core.secrets" not in DEVBASE.COMPONENTS
        assert "core.vulnerabilities" not in DEVBASE.COMPONENTS
        assert DEVBASE.COMPONENT_PROFILE["security.secrets"] == "security"
        assert DEVBASE.COMPONENT_PROFILE["security.vulnerabilities"] == "security"
        assert DEVBASE.COMPONENT_TOOLS["security.secrets"] == (("gitleaks",))
        assert DEVBASE.COMPONENT_TOOLS["security.vulnerabilities"] == (("trivy",))
        assert "gitleaks" in DEVBASE.ALL_TOOLS
        assert "gitleaks" in DEVBASE.REQUIRED_TOOLS
        assert "trivy" in DEVBASE.ALL_TOOLS

        assert (
            [artifact for artifact in DEVBASE.CATALOG if artifact.component.startswith("security.")]
        ) == []
        assert not (REPO / "stacks" / "security" / "profile.toml").exists()
        assert list((REPO / "stacks" / "security").glob("files/**")) == []
        assert list((REPO / "templates" / "hooks").glob("security.*.yml")) == []
        assert not (REPO / "templates" / "hooks" / "security.secrets.yml").exists()
        assert not (REPO / "templates" / "hooks" / "security.vulnerabilities.yml").exists()

        core_checks = tomllib.loads(
            (REPO / "stacks" / "core" / "checks.toml").read_text(encoding="utf-8")
        )["checks"]
        assert [check["id"] for check in core_checks] == [
            "sync-check",
            "prek-validate",
            "license-policy",
        ]
        assert "core.license-policy" in DEVBASE.COMPONENT_TOOLS
        assert DEVBASE.COMPONENT_TOOLS["core.license-policy"] == (("devbase-script",))

        canonical = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
        mise_data = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        assert canonical["profile_tools"]["security"] == ["gitleaks", "trivy"]
        assert canonical["tools"]["gitleaks"] == "8.30.1"
        assert canonical["tools"]["trivy"] == "0.77.0"
        assert mise_data["tools"]["gitleaks"] == "8.30.1"
        assert mise_data["tools"]["trivy"] == "0.77.0"
        for forbidden in ("grant", "syft", "grype", "osv-scanner"):
            with subtests.test(forbidden_scanner=forbidden):
                assert forbidden not in canonical["tools"]
                assert forbidden not in mise_data["tools"]
                assert not (
                    any(
                        forbidden in tool.lower()
                        for tools in canonical["profile_tools"].values()
                        for tool in tools
                    )
                )

        readme = (REPO / "stacks" / "security" / "README.md").read_text(encoding="utf-8")
        flat_readme = " ".join(readme.split())
        for needle in (
            "optional",
            "opt-in",
            "full",
            "--redact",
            "no duplicate hook",
            "TRIVY_CACHE_DIR",
            'trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .',
            "fails closed",
            "core.license-policy",
            "--scanners license",
            "ci-pack",
            "stack-expansion",
        ):
            with subtests.test(readme_needle=needle):
                assert needle in flat_readme

    # -- generated tasks and gates --------------------------------------

    def test_runtime_tasks_mapping_and_gate_rejection_name_security_keys(self, subtests) -> None:
        source = self.make_source()
        project = self.make_project(source, profiles=["core", "security"])
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, self.combined(sync)

        manifest = json.loads((project / ".devbase/manifest.json").read_text())
        mapping = self.check_mapping(source, project)
        assert set(manifest["check_keys"]) == set(mapping)
        for absent in ("dev:check-core-secrets", "dev:check-core-vulnerabilities"):
            assert absent not in mapping.values()
        assert mapping["security.secrets"] == "dev:check-security-secrets"
        assert mapping["security.vulnerabilities"] == "dev:check-security-vulnerabilities"
        assert mapping["core.license-policy"] == "dev:check-core-license-policy"
        assert "core.sync-check" in mapping

        write_gates(project, mapping)
        ok = self.run_cli("gates", project)
        assert ok.returncode == 0, self.combined(ok)
        assert ok.stdout.strip() == "ok"

        all_tasks = ["unit-test", *mapping.values()]
        for key in ("security.secrets", "security.vulnerabilities"):
            task_name = mapping[key]
            with subtests.test(key=key, case="missing-mapping"):
                missing_mapping = {k: v for k, v in mapping.items() if k != key}
                write_gates(project, missing_mapping)
                missing = self.run_cli("gates", project)
                assert missing.returncode != 0
                assert key in self.combined(missing)
                assert "not mapped" in self.combined(missing)

            with subtests.test(key=key, case="missing-full"):
                bad_full = [task for task in all_tasks if task != task_name]
                write_gates(project, mapping, full=bad_full)
                not_full = self.run_cli("gates", project)
                assert not_full.returncode != 0
                assert key in self.combined(not_full)
                assert "missing from full tier" in self.combined(not_full)

        write_gates(project, mapping)
        check = self.run_cli("check", project)
        assert check.returncode == 0, self.combined(check)

    def test_security_preset_equals_explicit_components(self) -> None:
        source = self.make_source()
        preset = self.make_project(source, name="preset", profiles=["core", "security"])
        explicit = self.make_project(
            source,
            name="explicit",
            profiles=["core"],
            components=["security.vulnerabilities", "security.secrets"],
        )
        for project in (preset, explicit):
            proc = self.run_cli("sync", project)
            assert proc.returncode == 0, self.combined(proc)

        excluded = {".devbase/manifest.json", ".devbase/config.toml"}
        preset_files = {k: v for k, v in self.snapshot(preset).items() if k not in excluded}
        explicit_files = {k: v for k, v in self.snapshot(explicit).items() if k not in excluded}
        assert preset_files == explicit_files
        assert ".devbase/taskfile.yml" not in preset_files

        preset_manifest = json.loads(
            (preset / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        explicit_manifest = json.loads(
            (explicit / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        assert preset_manifest["profiles"] == ["core", "security"]
        assert explicit_manifest["profiles"] == ["core"]
        assert preset_manifest["components"] == explicit_manifest["components"]
        assert preset_manifest["check_keys"] == explicit_manifest["check_keys"]
        assert preset_manifest["files"] == explicit_manifest["files"]
        assert preset_manifest["base_fingerprint"] == explicit_manifest["base_fingerprint"]
        assert self.check_mapping(source, preset) == self.check_mapping(source, explicit)

    def test_core_only_is_free_of_security_and_security_adds_no_artifacts(self, subtests) -> None:
        source = self.make_source()
        core_only = self.make_project(source, name="core-only", profiles=["core"])
        security = self.make_project(source, name="with-security", profiles=["core", "security"])
        for project in (core_only, security):
            proc = self.run_cli("sync", project)
            assert proc.returncode == 0, self.combined(proc)

        core_manifest = json.loads(
            (core_only / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        security_manifest = json.loads(
            (security / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        assert core_manifest["profiles"] == ["core"]
        for component in ("security.secrets", "security.vulnerabilities"):
            assert component not in core_manifest["components"]
            assert component in security_manifest["components"]

        for key in ("security.secrets", "security.vulnerabilities"):
            assert key not in core_manifest["check_keys"]
            assert key in security_manifest["check_keys"]
        core_mapping = self.check_mapping(source, core_only)
        assert not any(key.startswith("security.") for key in core_mapping)
        security_mapping = self.check_mapping(source, security)
        assert [key for key in security_mapping if key.startswith("security.")] == [
            "security.secrets",
            "security.vulnerabilities",
        ]
        assert security_mapping["core.license-policy"] == "dev:check-core-license-policy"

        assert set(core_manifest["files"]) == set(security_manifest["files"])
        for destination, entry in security_manifest["files"].items():
            with subtests.test(destination=destination):
                assert not entry["source"].startswith("stacks/security/")
                assert "security" not in destination

        core_hooks = DEVBASE.render_hooks(source, core_manifest["components"])
        security_hooks = DEVBASE.render_hooks(source, security_manifest["components"])
        assert core_hooks == security_hooks
        assert security_hooks.count("name: secret-scan") == 1
        assert "gitleaks protect --staged --redact --no-banner" in security_hooks
        assert "gitleaks dir" not in security_hooks
        assert "security.secrets" not in security_hooks
        assert "security.vulnerabilities" not in security_hooks

    def test_excluding_security_component_removes_only_own_task_and_gate(self, subtests) -> None:
        source = self.make_source()
        for excluded, present in (
            ("security.secrets", "security.vulnerabilities"),
            ("security.vulnerabilities", "security.secrets"),
        ):
            with subtests.test(excluded=excluded):
                project = self.make_project(
                    source,
                    name=f"exclude-{excluded.replace('.', '-')}",
                    profiles=["core", "security"],
                    exclude_components=[excluded],
                )
                proc = self.run_cli("sync", project)
                assert proc.returncode == 0, self.combined(proc)
                manifest = json.loads(
                    (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
                )
                assert excluded not in manifest["check_keys"]
                assert present in manifest["check_keys"]
                assert "core.license-policy" in manifest["check_keys"]
                assert excluded not in manifest["components"]
                assert present in manifest["components"]
                assert "core.license-policy" in manifest["components"]
                mapping = self.check_mapping(source, project)
                assert excluded not in mapping
                assert present in mapping
                assert mapping["core.license-policy"] == "dev:check-core-license-policy"
                write_gates(project, mapping)
                gates = self.run_cli("gates", project)
                assert gates.returncode == 0, self.combined(gates)

        secrets_only = self.make_project(
            source,
            name="secrets-only",
            profiles=["core"],
            components=["security.secrets"],
        )
        proc = self.run_cli("sync", project=secrets_only)
        assert proc.returncode == 0, self.combined(proc)
        keys = json.loads((secrets_only / ".devbase/manifest.json").read_text())["check_keys"]
        assert "security.secrets" in keys
        assert "security.vulnerabilities" not in keys
        mapping = self.check_mapping(source, secrets_only)
        assert "security.secrets" in mapping
        assert "security.vulnerabilities" not in mapping

    def test_fixture_sync_check_and_security_checks_fingerprint(self) -> None:
        source = self.make_source()
        project = self.make_project(source, profiles=["core", "security"])
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, self.combined(sync)
        check = self.run_cli("check", project)
        assert check.returncode == 0, self.combined(check)
        manifest_path = project / ".devbase" / "manifest.json"
        old_fingerprint = json.loads(manifest_path.read_text(encoding="utf-8"))["base_fingerprint"]

        checks_path = source / "stacks" / "security" / "checks.toml"
        checks_path.write_text(
            checks_path.read_text(encoding="utf-8") + "# security checks change\n",
            encoding="utf-8",
        )
        stale = self.run_cli("check", project)
        assert stale.returncode != 0
        assert "STALE_BASE" in stale.stdout
        resync = self.run_cli("sync", project)
        assert resync.returncode == 0, self.combined(resync)
        new_fingerprint = json.loads(manifest_path.read_text(encoding="utf-8"))["base_fingerprint"]
        assert new_fingerprint != old_fingerprint
        final_check = self.run_cli("check", project)
        assert final_check.returncode == 0, self.combined(final_check)

    # -- fake scanner binaries ------------------------------------------

    def scanner_fixture(self, check: str) -> tuple[Path, list[str]]:
        source = self.make_source()
        project = self.make_project(source, profiles=["core", "security"])
        write_gates(project, self.check_mapping(source, project))
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, self.combined(sync)
        assert {path.name for path in (project / ".devbase").iterdir()} == {
            "config.toml",
            "gates.toml",
            "manifest.json",
        }
        return project, [
            sys.executable,
            "-I",
            "-B",
            str(source / "scripts/devbase.py"),
            "run-check",
            f"dev:check-security-{check}",
            "--project",
            ".",
            "--devbase",
            str(source),
        ]

    def _write_executable(self, path: Path, body: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
        path.chmod(0o755)

    def _fake_gitleaks_body(self) -> str:
        return (
            "import json\n"
            "import os\n"
            "import sys\n"
            "from pathlib import Path\n"
            "argv = sys.argv[1:]\n"
            'Path(os.environ["FAKE_ARGV_LOG"]).write_text(json.dumps(argv), encoding="utf-8")\n'
            'if os.environ.get("FAKE_GITLEAKS_FINDING") == "1":\n'
            '    marker = os.environ.get("DEVBASE_SYNTHETIC_MARKER", "")\n'
            '    if "--redact" in argv:\n'
            '        print("finding: synthetic test marker [REDACTED]")\n'
            "    else:\n"
            '        print("finding: " + marker)\n'
            "    sys.exit(1)\n"
            'print("no leaks found")\n'
            "sys.exit(0)\n"
        )

    def _fake_trivy_body(self) -> str:
        return (
            "import json\n"
            "import os\n"
            "import sys\n"
            "from pathlib import Path\n"
            "argv = sys.argv[1:]\n"
            'Path(os.environ["FAKE_ARGV_LOG"]).write_text(json.dumps(argv), encoding="utf-8")\n'
            'if any(arg.startswith("--download") for arg in argv):\n'
            '    print("error: unexpected download flag", file=sys.stderr)\n'
            "    sys.exit(64)\n"
            'if "--scanners" in argv:\n'
            '    idx = argv.index("--scanners")\n'
            '    if idx + 1 < len(argv) and argv[idx + 1] != "vuln":\n'
            '        print("error: unexpected scanner", file=sys.stderr)\n'
            "        sys.exit(65)\n"
            'cache = Path(os.environ.get("TRIVY_CACHE_DIR", ""))\n'
            'has_db = cache.is_dir() and any(path.is_file() for path in cache.rglob("*"))\n'
            "if not has_db:\n"
            '    print("FATAL: vulnerability database not found in cache; update disabled", '
            "file=sys.stderr)\n"
            "    sys.exit(1)\n"
            'if os.environ.get("FAKE_TRIVY_FINDING") == "1":\n'
            '    print("Detected vulnerability finding in fixture")\n'
            "    sys.exit(1)\n"
            'print("0 vulnerabilities")\n'
            "sys.exit(0)\n"
        )

    def _read_arg_log(self, path: Path) -> list[str]:
        data = json.loads(path.read_text(encoding="utf-8"))
        assert isinstance(data, list)
        return [str(item) for item in data]

    def test_fake_gitleaks_argv_redaction_findings_and_no_marker_leak(self) -> None:
        project, argv = self.scanner_fixture("secrets")
        (project / "neutral.txt").write_text("offline fixture without secrets\n", encoding="utf-8")
        bin_dir = self.base / "fake-bin-gitleaks"
        self._write_executable(bin_dir / "gitleaks", self._fake_gitleaks_body())
        argv_log = self.base / "gitleaks-argv.json"
        marker = "synthetic-" + hashlib.sha256(b"offline-marker").hexdigest()[:16]
        command = EXPECTED_SECURITY_CHECKS["secrets"]["command"]
        assert shlex.split(command) == ["gitleaks", *GITLEAKS_ARGV]

        env = self._offline_env(
            PATH=str(bin_dir) + os.pathsep + os.environ.get("PATH", ""),
            FAKE_ARGV_LOG=str(argv_log),
            FAKE_GITLEAKS_FINDING="1",
            DEVBASE_SYNTHETIC_MARKER=marker,
        )
        finding = subprocess.run(
            argv,
            cwd=str(project),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert finding.returncode != 0
        output = (finding.stdout or "") + (finding.stderr or "")
        assert marker not in output
        assert finding.stdout.strip()
        assert self._read_arg_log(argv_log) == GITLEAKS_ARGV
        assert "--redact" in self._read_arg_log(argv_log)
        assert "--no-banner" in self._read_arg_log(argv_log)
        assert self._read_arg_log(argv_log)[-2:] == ["--exit-code", "1"]
        assert "dir" in self._read_arg_log(argv_log)
        assert "." in self._read_arg_log(argv_log)

        clean_env = dict(env)
        clean_env["FAKE_GITLEAKS_FINDING"] = "0"
        clean = subprocess.run(
            argv,
            cwd=str(project),
            env=clean_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert clean.returncode == 0, clean.stderr
        assert self._read_arg_log(argv_log) == GITLEAKS_ARGV

    def test_fake_trivy_argv_missing_db_fails_closed_and_cached_db_passes(self) -> None:
        project, argv = self.scanner_fixture("vulnerabilities")
        (project / "neutral.txt").write_text("offline fixture without dependencies\n", "utf-8")
        bin_dir = self.base / "fake-bin-trivy"
        self._write_executable(bin_dir / "trivy", self._fake_trivy_body())
        argv_log = self.base / "trivy-argv.json"
        command = EXPECTED_SECURITY_CHECKS["vulnerabilities"]["command"]
        assert shlex.split(command) == ["trivy", *TRIVY_ARGV]

        base_env = self._offline_env(
            PATH=str(bin_dir) + os.pathsep + os.environ.get("PATH", ""),
            FAKE_ARGV_LOG=str(argv_log),
            FAKE_TRIVY_FINDING="0",
        )
        missing_cache = self.base / "missing-trivy-cache"
        missing_env = dict(base_env)
        missing_env["TRIVY_CACHE_DIR"] = str(missing_cache)
        missing = subprocess.run(
            argv,
            cwd=str(project),
            env=missing_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert missing.returncode != 0
        missing_output = ((missing.stdout or "") + (missing.stderr or "")).lower()
        assert "database" in missing_output
        assert "cache" in missing_output
        assert "0 vulnerabilities" not in missing_output
        assert self._read_arg_log(argv_log) == TRIVY_ARGV

        empty_cache = self.base / "empty-trivy-cache"
        empty_cache.mkdir()
        empty_env = dict(base_env)
        empty_env["TRIVY_CACHE_DIR"] = str(empty_cache)
        empty = subprocess.run(
            argv,
            cwd=str(project),
            env=empty_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert empty.returncode != 0
        assert "database" in ((empty.stdout or "") + (empty.stderr or "")).lower()

        cached_cache = self.base / "cached-trivy-cache"
        cached_cache.mkdir()
        (cached_cache / "trivy.db").write_text("synthetic offline database fixture\n", "utf-8")
        cached_env = dict(base_env)
        cached_env["TRIVY_CACHE_DIR"] = str(cached_cache)
        cached = subprocess.run(
            argv,
            cwd=str(project),
            env=cached_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert cached.returncode == 0, cached.stderr
        assert "0 vulnerabilities" in cached.stdout
        assert self._read_arg_log(argv_log) == TRIVY_ARGV
        assert self._read_arg_log(argv_log) == (
            [
                "fs",
                "--scanners",
                "vuln",
                "--offline-scan",
                "--skip-db-update",
                "--skip-check-update",
                "--skip-version-check",
                "--exit-code",
                "1",
                ".",
            ]
        )
        logged = self._read_arg_log(argv_log)
        assert not any(token.startswith("--download") for token in logged)
        assert not any("license" in token.lower() for token in logged)
        assert "--cache-dir" not in logged

        finding_env = dict(cached_env)
        finding_env["FAKE_TRIVY_FINDING"] = "1"
        finding = subprocess.run(
            argv,
            cwd=str(project),
            env=finding_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert finding.returncode != 0
        assert "0 vulnerabilities" not in finding.stdout
        assert "finding" in finding.stdout.lower()

    # -- no secret material ---------------------------------------------

    def test_security_files_contain_no_secret_material(self, subtests) -> None:
        patterns = (
            re.compile(r"AKIA[0-9A-Z]{16}"),
            re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
            re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
            re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
        )
        paths = [
            REPO / "stacks" / "security" / "README.md",
            REPO / "stacks" / "security" / "checks.toml",
            REPO / "tests" / "test_security.py",
        ]
        for path in paths:
            text = path.read_text(encoding="utf-8")
            with subtests.test(path=path.relative_to(REPO).as_posix()):
                for pattern in patterns:
                    assert pattern.search(text) is None, f"secret-like material in {path}"
