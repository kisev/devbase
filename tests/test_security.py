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
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import TypedDict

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


def task_block(text: str, task_name: str) -> str:
    pattern = re.compile(rf"(?m)^  {re.escape(task_name)}:\s*$")
    match = pattern.search(text)
    if match is None:
        raise AssertionError(f"task {task_name} not found in taskfile")
    rest = text[match.end() :]
    next_task = re.search(r"(?m)^  \S[^\n]*:\s*$", rest)
    end = next_task.start() if next_task else len(rest)
    return match.group(0) + "\n" + rest[:end]


def write_gates(
    project: Path,
    mapping: dict[str, str],
    *,
    full: list[str] | None = None,
) -> None:
    tasks = sorted(set(mapping.values()))
    full_tasks = ["unit-test", *tasks] if full is None else full
    lines = [
        f"required = {json.dumps(['unit-test', *tasks])}",
        'fast = ["unit-test"]',
        'pre-push = ["unit-test"]',
        f"full = {json.dumps(full_tasks)}",
        "",
        "[profile_checks]",
    ]
    for key in sorted(mapping):
        lines.append(f"{json.dumps(key)} = {json.dumps(mapping[key])}")
    path = project / ".devbase" / "gates.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class SecurityTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-security-test-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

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
        (source / "scripts").mkdir(parents=True)
        shutil.copy2(SCRIPT, source / "scripts" / "devbase.py")
        shutil.copytree(REPO / "core", source / "core")
        shutil.copytree(REPO / "stacks" / "core", source / "stacks" / "core")
        shutil.copytree(REPO / "stacks" / "security", source / "stacks" / "security")
        shutil.copytree(REPO / "packs", source / "packs")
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

    def test_static_check_contracts_tools_tiers_and_catalog(self) -> None:
        checks_data = tomllib.loads(
            (REPO / "stacks" / "security" / "checks.toml").read_text(encoding="utf-8")
        )
        self.assertEqual(set(checks_data), {"checks"})
        checks = checks_data["checks"]
        self.assertIsInstance(checks, list)
        self.assertEqual([check["id"] for check in checks], ["secrets", "vulnerabilities"])
        for check in checks:
            expected = EXPECTED_SECURITY_CHECKS[check["id"]]
            with self.subTest(check=check["id"]):
                self.assertEqual(
                    set(check),
                    {"id", "component", "tool", "description", "command", "tiers"},
                )
                self.assertEqual(check["component"], expected["component"])
                self.assertEqual(check["tool"], expected["tool"])
                self.assertEqual(check["command"], expected["command"])
                self.assertEqual(check["tiers"], expected["tiers"])
                self.assertEqual(check["tiers"], ["full"])
                self.assertNotIn("--scanners license", check["command"])
                self.assertNotIn("license_policy", check["command"])
                self.assertNotIn("download", check["command"])
                self.assertNotIn("http", check["command"])

        self.assertEqual(DEVBASE.PROFILES.count("security"), 1)
        self.assertIn("security", DEVBASE.OPTIONAL_PROFILES)
        self.assertIn("security.secrets", DEVBASE.COMPONENTS)
        self.assertIn("security.vulnerabilities", DEVBASE.COMPONENTS)
        self.assertNotIn("core.secrets", DEVBASE.COMPONENTS)
        self.assertNotIn("core.vulnerabilities", DEVBASE.COMPONENTS)
        self.assertEqual(DEVBASE.COMPONENT_PROFILE["security.secrets"], "security")
        self.assertEqual(DEVBASE.COMPONENT_PROFILE["security.vulnerabilities"], "security")
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["security.secrets"], ("gitleaks",))
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["security.vulnerabilities"], ("trivy",))
        self.assertIn("gitleaks", DEVBASE.ALL_TOOLS)
        self.assertIn("gitleaks", DEVBASE.REQUIRED_TOOLS)
        self.assertIn("trivy", DEVBASE.ALL_TOOLS)

        self.assertEqual(
            [
                artifact
                for artifact in DEVBASE.CATALOG
                if artifact.component.startswith("security.")
            ],
            [],
        )
        self.assertFalse((REPO / "stacks" / "security" / "profile.toml").exists())
        self.assertEqual(list((REPO / "stacks" / "security").glob("files/**")), [])
        self.assertEqual(list((REPO / "templates" / "hooks").glob("security.*.yml")), [])
        self.assertFalse((REPO / "templates" / "hooks" / "security.secrets.yml").exists())
        self.assertFalse((REPO / "templates" / "hooks" / "security.vulnerabilities.yml").exists())

        core_checks = tomllib.loads(
            (REPO / "stacks" / "core" / "checks.toml").read_text(encoding="utf-8")
        )["checks"]
        self.assertEqual(
            [check["id"] for check in core_checks],
            ["sync-check", "lefthook-validate", "license-policy"],
        )
        self.assertIn("core.license-policy", DEVBASE.COMPONENT_TOOLS)
        self.assertEqual(
            DEVBASE.COMPONENT_TOOLS["core.license-policy"], ("devbase-script", "trivy")
        )

        canonical = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
        mise_data = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        self.assertEqual(canonical["profile_tools"]["security"], ["gitleaks", "trivy"])
        self.assertEqual(canonical["tools"]["gitleaks"], "8.30.1")
        self.assertEqual(canonical["tools"]["trivy"], "0.77.0")
        self.assertEqual(mise_data["tools"]["gitleaks"], "8.30.1")
        self.assertEqual(mise_data["tools"]["trivy"], "0.77.0")
        for forbidden in ("grant", "syft", "grype", "osv-scanner"):
            with self.subTest(forbidden_scanner=forbidden):
                self.assertNotIn(forbidden, canonical["tools"])
                self.assertNotIn(forbidden, mise_data["tools"])
                self.assertFalse(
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
            with self.subTest(readme_needle=needle):
                self.assertIn(needle, flat_readme)

    # -- generated tasks and gates --------------------------------------

    def test_generated_tasks_mapping_and_gate_rejection_name_security_keys(self) -> None:
        source = self.make_source()
        project = self.make_project(source, profiles=["core", "security"])
        sync = self.run_cli("sync", project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))

        taskfile = (project / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
        for check_id, expected in EXPECTED_SECURITY_CHECKS.items():
            task_name = f"dev:check-security-{check_id}"
            block = task_block(taskfile, task_name)
            with self.subTest(check=check_id):
                self.assertIn(f"      - {json.dumps(expected['command'])}", block)
                self.assertIn('    dir: "{{.ROOT_DIR}}"', block)
        for absent in ("dev:check-core-secrets", "dev:check-core-vulnerabilities"):
            self.assertNotIn(absent, taskfile)

        mapping = self.check_mapping(source, project)
        self.assertEqual(mapping["security.secrets"], "dev:check-security-secrets")
        self.assertEqual(mapping["security.vulnerabilities"], "dev:check-security-vulnerabilities")
        self.assertEqual(mapping["core.license-policy"], "dev:check-core-license-policy")
        self.assertIn("core.sync-check", mapping)

        write_gates(project, mapping)
        ok = self.run_cli("gates", project)
        self.assertEqual(ok.returncode, 0, self.combined(ok))
        self.assertEqual(ok.stdout.strip(), "ok")

        all_tasks = ["unit-test", *mapping.values()]
        for key in ("security.secrets", "security.vulnerabilities"):
            task_name = mapping[key]
            with self.subTest(key=key, case="missing-mapping"):
                missing_mapping = {k: v for k, v in mapping.items() if k != key}
                write_gates(project, missing_mapping)
                missing = self.run_cli("gates", project)
                self.assertNotEqual(missing.returncode, 0)
                self.assertIn(key, self.combined(missing))
                self.assertIn("not mapped", self.combined(missing))

            with self.subTest(key=key, case="missing-full"):
                bad_full = [task for task in all_tasks if task != task_name]
                write_gates(project, mapping, full=bad_full)
                not_full = self.run_cli("gates", project)
                self.assertNotEqual(not_full.returncode, 0)
                self.assertIn(key, self.combined(not_full))
                self.assertIn("missing from full tier", self.combined(not_full))

        write_gates(project, mapping)
        check = self.run_cli("check", project)
        self.assertEqual(check.returncode, 0, self.combined(check))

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
            self.assertEqual(proc.returncode, 0, self.combined(proc))

        excluded = {".devbase/manifest.json", ".devbase/config.toml"}
        preset_files = {k: v for k, v in self.snapshot(preset).items() if k not in excluded}
        explicit_files = {k: v for k, v in self.snapshot(explicit).items() if k not in excluded}
        self.assertEqual(preset_files, explicit_files)
        self.assertIn(".devbase/taskfile.yml", preset_files)
        self.assertIn(b"dev:check-security-secrets:", preset_files[".devbase/taskfile.yml"])
        self.assertIn(b"dev:check-security-vulnerabilities:", preset_files[".devbase/taskfile.yml"])

        preset_manifest = json.loads(
            (preset / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        explicit_manifest = json.loads(
            (explicit / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(preset_manifest["profiles"], ["core", "security"])
        self.assertEqual(explicit_manifest["profiles"], ["core"])
        self.assertEqual(preset_manifest["components"], explicit_manifest["components"])
        self.assertEqual(preset_manifest["files"], explicit_manifest["files"])
        self.assertEqual(preset_manifest["base_fingerprint"], explicit_manifest["base_fingerprint"])
        self.assertEqual(self.check_mapping(source, preset), self.check_mapping(source, explicit))

    def test_core_only_is_free_of_security_and_security_adds_no_artifacts(self) -> None:
        source = self.make_source()
        core_only = self.make_project(source, name="core-only", profiles=["core"])
        security = self.make_project(source, name="with-security", profiles=["core", "security"])
        for project in (core_only, security):
            proc = self.run_cli("sync", project)
            self.assertEqual(proc.returncode, 0, self.combined(proc))

        core_manifest = json.loads(
            (core_only / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        security_manifest = json.loads(
            (security / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(core_manifest["profiles"], ["core"])
        for component in ("security.secrets", "security.vulnerabilities"):
            self.assertNotIn(component, core_manifest["components"])
            self.assertIn(component, security_manifest["components"])

        core_taskfile = (core_only / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
        security_taskfile = (security / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
        self.assertNotIn("dev:check-security-", core_taskfile)
        self.assertIn("dev:check-security-secrets:", security_taskfile)
        self.assertIn("dev:check-security-vulnerabilities:", security_taskfile)
        core_mapping = self.check_mapping(source, core_only)
        self.assertFalse(any(key.startswith("security.") for key in core_mapping))
        security_mapping = self.check_mapping(source, security)
        self.assertEqual(
            [key for key in security_mapping if key.startswith("security.")],
            ["security.secrets", "security.vulnerabilities"],
        )
        self.assertEqual(security_mapping["core.license-policy"], "dev:check-core-license-policy")

        self.assertEqual(set(core_manifest["files"]), set(security_manifest["files"]))
        for destination, entry in security_manifest["files"].items():
            with self.subTest(destination=destination):
                self.assertFalse(entry["source"].startswith("stacks/security/"))
                self.assertNotIn("security", destination)

        core_lefthook = (core_only / ".devbase" / "lefthook.yml").read_text(encoding="utf-8")
        security_lefthook = (security / ".devbase" / "lefthook.yml").read_text(encoding="utf-8")
        self.assertEqual(core_lefthook, security_lefthook)
        self.assertEqual(security_lefthook.count("name: secret-scan"), 1)
        self.assertIn("gitleaks protect --staged --redact --no-banner", security_lefthook)
        self.assertNotIn("gitleaks dir", security_lefthook)
        self.assertNotIn("security.secrets", security_lefthook)
        self.assertNotIn("security.vulnerabilities", security_lefthook)

    def test_excluding_security_component_removes_only_own_task_and_gate(self) -> None:
        source = self.make_source()
        for excluded, present in (
            ("security.secrets", "security.vulnerabilities"),
            ("security.vulnerabilities", "security.secrets"),
        ):
            with self.subTest(excluded=excluded):
                project = self.make_project(
                    source,
                    name=f"exclude-{excluded.replace('.', '-')}",
                    profiles=["core", "security"],
                    exclude_components=[excluded],
                )
                proc = self.run_cli("sync", project)
                self.assertEqual(proc.returncode, 0, self.combined(proc))
                taskfile = (project / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
                excluded_task = f"dev:check-{excluded.replace('.', '-')}:"
                present_task = f"dev:check-{present.replace('.', '-')}:"
                self.assertNotIn(excluded_task, taskfile)
                self.assertIn(present_task, taskfile)
                self.assertIn("dev:check-core-license-policy:", taskfile)
                manifest = json.loads(
                    (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
                )
                self.assertNotIn(excluded, manifest["components"])
                self.assertIn(present, manifest["components"])
                self.assertIn("core.license-policy", manifest["components"])
                mapping = self.check_mapping(source, project)
                self.assertNotIn(excluded, mapping)
                self.assertIn(present, mapping)
                self.assertEqual(mapping["core.license-policy"], "dev:check-core-license-policy")
                write_gates(project, mapping)
                gates = self.run_cli("gates", project)
                self.assertEqual(gates.returncode, 0, self.combined(gates))

        secrets_only = self.make_project(
            source,
            name="secrets-only",
            profiles=["core"],
            components=["security.secrets"],
        )
        proc = self.run_cli("sync", project=secrets_only)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        taskfile = (secrets_only / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
        self.assertIn("dev:check-security-secrets:", taskfile)
        self.assertNotIn("dev:check-security-vulnerabilities:", taskfile)
        mapping = self.check_mapping(source, secrets_only)
        self.assertIn("security.secrets", mapping)
        self.assertNotIn("security.vulnerabilities", mapping)

    def test_fixture_sync_check_and_security_checks_fingerprint(self) -> None:
        source = self.make_source()
        project = self.make_project(source, profiles=["core", "security"])
        sync = self.run_cli("sync", project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        check = self.run_cli("check", project)
        self.assertEqual(check.returncode, 0, self.combined(check))
        manifest_path = project / ".devbase" / "manifest.json"
        old_fingerprint = json.loads(manifest_path.read_text(encoding="utf-8"))["base_fingerprint"]

        checks_path = source / "stacks" / "security" / "checks.toml"
        checks_path.write_text(
            checks_path.read_text(encoding="utf-8") + "# security checks change\n",
            encoding="utf-8",
        )
        stale = self.run_cli("check", project)
        self.assertNotEqual(stale.returncode, 0)
        self.assertIn("STALE_BASE", stale.stdout)
        resync = self.run_cli("sync", project)
        self.assertEqual(resync.returncode, 0, self.combined(resync))
        new_fingerprint = json.loads(manifest_path.read_text(encoding="utf-8"))["base_fingerprint"]
        self.assertNotEqual(new_fingerprint, old_fingerprint)
        final_check = self.run_cli("check", project)
        self.assertEqual(final_check.returncode, 0, self.combined(final_check))

    # -- fake scanner binaries ------------------------------------------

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
        project = self.base / "gitleaks-project"
        project.mkdir()
        (project / "neutral.txt").write_text("offline fixture without secrets\n", encoding="utf-8")
        bin_dir = self.base / "fake-bin-gitleaks"
        self._write_executable(bin_dir / "gitleaks", self._fake_gitleaks_body())
        argv_log = self.base / "gitleaks-argv.json"
        marker = "synthetic-" + hashlib.sha256(b"offline-marker").hexdigest()[:16]
        command = EXPECTED_SECURITY_CHECKS["secrets"]["command"]
        argv = shlex.split(command)
        self.assertEqual(argv, ["gitleaks", *GITLEAKS_ARGV])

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
        self.assertEqual(finding.returncode, 1)
        output = (finding.stdout or "") + (finding.stderr or "")
        self.assertNotIn(marker, output)
        self.assertTrue(finding.stdout.strip())
        self.assertEqual(self._read_arg_log(argv_log), GITLEAKS_ARGV)
        self.assertIn("--redact", self._read_arg_log(argv_log))
        self.assertIn("--no-banner", self._read_arg_log(argv_log))
        self.assertEqual(self._read_arg_log(argv_log)[-2:], ["--exit-code", "1"])
        self.assertIn("dir", self._read_arg_log(argv_log))
        self.assertIn(".", self._read_arg_log(argv_log))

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
        self.assertEqual(clean.returncode, 0, clean.stderr)
        self.assertEqual(self._read_arg_log(argv_log), GITLEAKS_ARGV)

    def test_fake_trivy_argv_missing_db_fails_closed_and_cached_db_passes(self) -> None:
        project = self.base / "trivy-project"
        project.mkdir()
        (project / "neutral.txt").write_text("offline fixture without dependencies\n", "utf-8")
        bin_dir = self.base / "fake-bin-trivy"
        self._write_executable(bin_dir / "trivy", self._fake_trivy_body())
        argv_log = self.base / "trivy-argv.json"
        command = EXPECTED_SECURITY_CHECKS["vulnerabilities"]["command"]
        argv = shlex.split(command)
        self.assertEqual(argv, ["trivy", *TRIVY_ARGV])
        self.assertNotIn("--download-db-only", argv)
        self.assertFalse(any("license" in token.lower() for token in argv))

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
        self.assertNotEqual(missing.returncode, 0)
        missing_output = ((missing.stdout or "") + (missing.stderr or "")).lower()
        self.assertIn("database", missing_output)
        self.assertIn("cache", missing_output)
        self.assertNotIn("0 vulnerabilities", missing_output)
        self.assertEqual(self._read_arg_log(argv_log), TRIVY_ARGV)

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
        self.assertNotEqual(empty.returncode, 0)
        self.assertIn("database", ((empty.stdout or "") + (empty.stderr or "")).lower())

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
        self.assertEqual(cached.returncode, 0, cached.stderr)
        self.assertIn("0 vulnerabilities", cached.stdout)
        self.assertEqual(self._read_arg_log(argv_log), TRIVY_ARGV)
        self.assertEqual(
            self._read_arg_log(argv_log),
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
            ],
        )
        logged = self._read_arg_log(argv_log)
        self.assertFalse(any(token.startswith("--download") for token in logged))
        self.assertFalse(any("license" in token.lower() for token in logged))
        self.assertNotIn("--cache-dir", logged)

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
        self.assertEqual(finding.returncode, 1)
        self.assertNotIn("0 vulnerabilities", finding.stdout)
        self.assertIn("finding", finding.stdout.lower())

    # -- no secret material ---------------------------------------------

    def test_security_files_contain_no_secret_material(self) -> None:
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
            with self.subTest(path=path.relative_to(REPO).as_posix()):
                for pattern in patterns:
                    self.assertIsNone(pattern.search(text), f"secret-like material in {path}")


if __name__ == "__main__":
    unittest.main()
