"""Offline consuming-project integration test for DevBase."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from scripts import devbase
from tests.test_ci_workflows import extract_step_run, read_template

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"
BASE_SOURCE_URL = "https://github.com/kisev/devbase.git"
FULL_COMMIT_RE = re.compile(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")

TASKFILE = """version: '3'

includes:
  devbase:
    taskfile: '{{.DEVBASE_TASKFILE}}'
    flatten: true

tasks:
  own:
    desc: Project-owned offline task
    cmds:
      - printf 'offline-own-ok\\n'

"""

ROOT_LEFTHOOK = """no_auto_install: true
extends:
  - remote/lefthook.yml
pre-commit:
  jobs:
    - name: devbase-guard
      run: task --offline dev:hook-check
"""


def runtime_tasks(project: Path) -> str:
    config = devbase.load_config(project / ".devbase/config.toml")
    checks = devbase.load_profile_checks(REPO, None, config)
    return "tasks:\n" + devbase.render_profile_check_tasks(checks, "")


def runtime_hooks(project: Path) -> str:
    config = devbase.load_config(project / ".devbase/config.toml")
    return devbase.render_hooks(REPO, devbase.effective_components(config))


def task_block(text: str, task_name: str) -> str:
    pattern = re.compile(rf"(?m)^  {re.escape(task_name)}:\s*$")
    match = pattern.search(text)
    if match is None:
        raise AssertionError(f"task {task_name} not found in taskfile")
    rest = text[match.end() :]
    next_task = re.search(r"(?m)^  \S[^\n]*:\s*$", rest)
    end = next_task.start() if next_task else len(rest)
    return match.group(0) + "\n" + rest[:end]


def command_variants(command: str) -> tuple[str, ...]:
    escaped = json.dumps(command)[1:-1]
    return (command, escaped, json.dumps(command), command.replace("'", "''"))


def write_gates(project: Path, entries: dict[str, tuple[str, list[str]]]) -> None:
    mapping = {key: task for key, (task, _tiers) in entries.items()}
    required = sorted(set(mapping.values()))
    fast = sorted({task for task, tiers in entries.values() if "fast" in tiers})
    prepush = sorted(
        {task for task, tiers in entries.values() if "fast" in tiers or "pre-push" in tiers}
    )
    full = sorted({task for task, tiers in entries.values() if "full" in tiers})
    lines: list[str] = []
    for name, values in (
        ("required", required),
        ("fast", fast),
        ("pre-push", prepush),
        ("full", full),
    ):
        lines.append(f"{name} = [")
        lines.extend(f"  {json.dumps(value)}," for value in values)
        lines.append("]")
        lines.append("")
    lines.append("[profile_checks]")
    for key in sorted(mapping):
        lines.append(f"{json.dumps(key)} = {json.dumps(mapping[key])}")
    (project / ".devbase" / "gates.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_command(
    command: list[str],
    cwd: Path,
    env: dict[str, str],
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout,
    )


class OfflineProjectTests(unittest.TestCase):
    def _offline_env(self) -> dict[str, str]:
        env = os.environ.copy()
        # Make any accidental network access fail fast while keeping local tools usable.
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
        env["NO_PROXY"] = "localhost,127.0.0.1"
        env["no_proxy"] = "localhost,127.0.0.1"
        env.pop("DEVBASE_HOME", None)
        env.pop("CI", None)
        cache = tempfile.TemporaryDirectory()
        self.addCleanup(cache.cleanup)
        env["XDG_CACHE_HOME"] = cache.name
        env["DEVBASE_SOURCE"] = str(REPO)
        env["DEVBASE_TASKFILE"] = str(REPO / "remote/taskfile.yml")
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        return env

    def _assert_ok(self, result: subprocess.CompletedProcess[str], context: str) -> None:
        self.assertEqual(
            result.returncode,
            0,
            f"{context} failed with exit {result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )

    def _source_commit(self, env: dict[str, str]) -> str:
        result = run_command(["git", "-C", str(REPO), "rev-parse", "HEAD"], cwd=REPO, env=env)
        self._assert_ok(result, "resolve DevBase source commit")
        commit = result.stdout.strip()
        self.assertRegex(commit, FULL_COMMIT_RE)
        return commit

    def _assert_manifest_v3(
        self,
        project: Path,
        env: dict[str, str],
        profiles: list[str],
        components: list[str],
    ) -> dict:
        manifest = json.loads((project / ".devbase" / "manifest.json").read_text(encoding="utf-8"))
        commit = self._source_commit(env)
        self.assertEqual(manifest["schema_version"], 3)
        self.assertEqual(
            manifest["base_source"],
            {"url": BASE_SOURCE_URL, "commit": commit},
        )
        self.assertEqual(manifest["base_revision"], commit)
        self.assertRegex(manifest["base_source"]["commit"], FULL_COMMIT_RE)
        self.assertRegex(manifest["base_fingerprint"], r"^[0-9a-f]{64}$")
        self.assertEqual(manifest["profiles"], profiles)
        self.assertEqual(manifest["components"], components)
        return manifest

    def test_license_findings_cannot_replace_the_project_or_security_gate(self) -> None:
        """Run the actual Task include and pack with local scanner and matrix doubles."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        project = Path(tmp.name) / "consumer"
        config = project / ".devbase"
        config.mkdir(parents=True)
        (config / "config.toml").write_text(
            '[devbase]\nprofiles = ["core"]\ncomponents = ["security.secrets"]\n'
            'exclude_components = ["core.license", "core.lefthook"]\n'
            f"source = {json.dumps(str(REPO))}\n"
        )
        (config / "gates.toml").write_text(
            'required = ["dev:check-core-sync-check", "dev:check-core-license-policy", '
            '"product", "dev:check-security-secrets"]\n'
            '[tier_end]\nfast = "dev:check-core-sync-check"\npre-push = "product"\n'
        )
        (project / "taskfile.yml").write_text(
            TASKFILE
            + """  check:
    cmds:
      - task: dev:check
      - task: dev:check-core-license-policy
      - task: product
  pre-push:
    cmds: [task --offline dev:pre-push]
  full:
    cmds: [task --offline dev:full]
  product:
    cmds:
      - echo PRODUCT >> calls
      - test -z "$FAIL_PRODUCT"
"""
        )
        shutil.copyfile(
            REPO / "tests/fixtures/licenses/audit/release.spdx.json.in",
            project / "release.spdx.json",
        )
        env = self._offline_env()
        self._assert_ok(run_command(["task", "--offline", "dev:sync"], project, env), "sync")

        bin_dir = project.parent / "bin"
        bin_dir.mkdir()
        (bin_dir / "python3").symlink_to(sys.executable)
        # Controlled external tools keep this test independent of the host inventory.
        jq = bin_dir / "jq"
        jq.write_text(
            "#!/bin/sh\n"
            'if [ "$1" = "--version" ]; then echo jq-fixture; exit 0; fi\n'
            'test "$4" = MIT || exit 1\n'
            'echo \'{"date":"fixture","pairs":{"GPL-3.0-only":{"compatibility":"No"}}}\'\n'
        )
        jq.chmod(0o755)
        for tool in ("git", "task"):
            (bin_dir / tool).symlink_to(shutil.which(tool) or self.fail(f"missing {tool}"))
        env["PATH"] = str(bin_dir)
        env.pop("FAIL_PRODUCT", None)
        env.pop("FAIL_SECURITY", None)
        scanner = bin_dir / "trivy"
        package = {"Name": "input-b", "Version": "1.0.0", "Licenses": ["GPL-3.0-only"]}
        packages = [package] + [
            {**package, "Name": "repeated", "Platform": f"variant-{i}"} for i in range(30)
        ]
        report = {
            "Results": [
                {"Licenses": [{"FilePath": "LICENSE", "Name": "MIT"}]},
                {"Target": "package-lock.json", "Packages": packages},
            ]
        }
        scanner.write_text(f"#!/bin/sh\necho '{json.dumps(report)}'\n")
        scanner.chmod(0o755)
        security = bin_dir / "gitleaks"
        security.write_text('#!/bin/sh\necho SECURITY >> calls\ntest -z "$FAIL_SECURITY"\n')
        security.chmod(0o755)
        workflow = read_template(".github/workflows/devbase-full.yml")
        # Append a publication marker to the real CI step. No artifacts leave the fixture.
        step = extract_step_run(workflow, "Run full gate") + "\necho PUBLISH >> calls"
        calls = project / "calls"

        def verify(name: str, **flags: str) -> None:
            calls.write_text("")
            command = ["task", "--offline", name]
            if name == "full":
                command = ["/bin/bash", "-c", step]
                flags["CI"] = "true"
            proc = run_command(command, project, {**env, **flags})
            output = proc.stdout + proc.stderr
            if scanner.exists() and not jq.exists():
                self.assertIn("jq unavailable", output)
                self.assertIn("Coverage: incomplete", output)
            elif scanner.exists():
                self.assertIn("STATIC_LINK] conflict", output)
                self.assertEqual(output.count("repeated@1.0.0 GPL-3.0-only"), 1)
                self.assertEqual(output.count("package-lock.json (variant-"), 30)
            else:
                self.assertIn("Trivy unavailable", output)
            failed = "FAIL_PRODUCT" in flags or "FAIL_SECURITY" in flags
            self.assertEqual(proc.returncode != 0, failed, output)
            expected = ["PRODUCT"]
            if name == "full" and "FAIL_PRODUCT" not in flags:
                expected.append("SECURITY")
                if not failed:
                    expected.append("PUBLISH")
            self.assertEqual(calls.read_text().splitlines(), expected, output)

        for name in ("check", "pre-push", "full"):
            with self.subTest(path=name):
                verify(name)
                verify(name, FAIL_PRODUCT="1")
        verify("full", FAIL_SECURITY="1")
        jq.unlink()
        verify("full")
        scanner.unlink()
        for name in ("check", "pre-push", "full"):
            with self.subTest(path=name, scanner="missing"):
                verify(name)

    def test_offline_sync_check_own_task_and_commit(self) -> None:
        self.assertTrue(
            SCRIPT.is_file(), "scripts/devbase.py is required for the offline project integration"
        )
        for binary in ("task", "lefthook", "git"):
            self.assertIsNotNone(
                shutil.which(binary), f"{binary} must be installed for the offline project test"
            )

        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / ".devbase").mkdir()
            config = "\n".join(
                [
                    "[devbase]",
                    'profiles = ["core", "docs", "python"]',
                    f"source = {json.dumps(str(REPO))}",
                    "extensions = []",
                    "",
                    "[license]",
                    'copyright_holder = "DevBase Offline Test"',
                    'copyright_year = "2026"',
                    "",
                    "[overrides]",
                    "exclude = []",
                    "",
                    "[overrides.paths]",
                    "ruff = []",
                    "",
                ]
            )
            (project / ".devbase" / "config.toml").write_text(config, encoding="utf-8")
            (project / "taskfile.yml").write_text(TASKFILE, encoding="utf-8")
            (project / "lefthook.yml").write_text(ROOT_LEFTHOOK, encoding="utf-8")
            entries: dict[str, tuple[str, list[str]]] = {}
            for profile in ("core", "docs", "python"):
                checks = tomllib.loads(
                    (REPO / "stacks" / profile / "checks.toml").read_text(encoding="utf-8")
                )["checks"]
                for check in checks:
                    entries[f"{profile}.{check['id']}"] = (
                        f"dev:check-{profile}-{check['id']}",
                        list(check["tiers"]),
                    )
            write_gates(project, entries)

            bootstrap = run_command(
                [
                    sys.executable,
                    str(SCRIPT),
                    "sync",
                    "--project",
                    str(project),
                ],
                cwd=project,
                env=env,
            )
            self._assert_ok(bootstrap, "bootstrap sync")
            self.assertIn(".devbase/manifest.json", bootstrap.stdout)
            for destination in (
                ".editorconfig",
                ".devbase/manifest.json",
                "LICENSE",
                ".ryl.toml",
                "tombi.toml",
                ".markdownlint-cli2.jsonc",
                ".mdformat.toml",
                "ruff.toml",
                "ty.toml",
            ):
                self.assertTrue(
                    (project / destination).is_file(), f"missing synced file {destination}"
                )
            license_text = (project / "LICENSE").read_text(encoding="utf-8")
            self.assertTrue(license_text.startswith("MIT License\n\n"))
            self.assertIn("Copyright (c) 2026 DevBase Offline Test\n", license_text)
            manifest = self._assert_manifest_v3(
                project,
                env,
                ["core", "docs", "python"],
                [
                    "core.sync",
                    "core.taskfile",
                    "core.lefthook",
                    "core.editorconfig",
                    "core.license",
                    "core.license-policy",
                    "docs.ryl",
                    "docs.tombi",
                    "docs.markdownlint",
                    "docs.mdformat",
                    "python.ruff",
                    "python.ty",
                    "python.uv",
                    "python.pytest",
                ],
            )
            self.assertEqual(
                set(manifest["files"]),
                {
                    ".editorconfig",
                    "LICENSE",
                    ".ryl.toml",
                    "tombi.toml",
                    ".markdownlint-cli2.jsonc",
                    ".mdformat.toml",
                    "ruff.toml",
                    "ty.toml",
                },
            )
            self.assertEqual(manifest["files"]["LICENSE"]["source"], "packs/licenses/LICENSE.tmpl")
            self.assertEqual(manifest["files"]["LICENSE"]["tool"], "devbase-script")
            self.assertFalse(
                (project / ".markdownlint.json").exists(), "obsolete markdownlint config appeared"
            )
            for destination in (
                ".shellcheckrc",
                "rustfmt.toml",
                "clippy.toml",
                ".oxlintrc.json",
                ".oxfmtrc.json",
                ".github/workflows/devbase-fast.yml",
                ".github/actions/devbase-setup/action.yml",
                "deny.toml",
            ):
                self.assertFalse(
                    (project / destination).exists(), f"unselected artifact appeared: {destination}"
                )

            task_sync = run_command(["task", "dev:sync"], cwd=project, env=env)
            self._assert_ok(task_sync, "task dev:sync")
            self.assertIn("No changes", task_sync.stdout)

            task_check = run_command(["task", "dev:check"], cwd=project, env=env)
            self._assert_ok(task_check, "task dev:check")
            self.assertIn("OK", task_check.stdout)

            manifest_path = project / ".devbase" / "manifest.json"
            v3_manifest_text = manifest_path.read_text(encoding="utf-8")
            legacy_manifest = json.loads(v3_manifest_text)
            legacy_manifest["schema_version"] = 2
            legacy_manifest.pop("base_source")
            legacy_manifest_text = json.dumps(legacy_manifest, sort_keys=True, indent=2) + "\n"
            manifest_path.write_text(legacy_manifest_text, encoding="utf-8")
            legacy_check = run_command(["task", "dev:check"], cwd=project, env=env)
            self.assertNotEqual(legacy_check.returncode, 0)
            self.assertIn(
                "OUTDATED .devbase/manifest.json schema_version recorded 2 current 3",
                legacy_check.stdout,
            )
            self.assertIn(
                "OUTDATED .devbase/manifest.json base_source missing",
                legacy_check.stdout,
            )
            self.assertEqual(manifest_path.read_text(encoding="utf-8"), legacy_manifest_text)
            upgrade_sync = run_command(["task", "dev:sync"], cwd=project, env=env)
            self._assert_ok(upgrade_sync, "task dev:sync upgrades legacy v2 manifest")
            self.assertIn("UPDATE .devbase/manifest.json", upgrade_sync.stdout)
            self.assertEqual(manifest_path.read_text(encoding="utf-8"), v3_manifest_text)
            self._assert_manifest_v3(
                project,
                env,
                ["core", "docs", "python"],
                manifest["components"],
            )
            restored_check = run_command(["task", "dev:check"], cwd=project, env=env)
            self._assert_ok(restored_check, "task dev:check after v3 upgrade")
            self.assertIn("OK", restored_check.stdout)

            license_check = run_command(
                ["task", "dev:check-core-license-policy"], cwd=project, env=env
            )
            self._assert_ok(license_check, "task dev:check-core-license-policy")
            self.assertIn("Coverage: incomplete", license_check.stdout)
            self.assertIn("advisory", license_check.stdout)

            gates_result = run_command(
                ["task", "--offline", "dev:gates"],
                cwd=project,
                env=env,
            )
            self._assert_ok(gates_result, "fixture gates validation")
            self.assertEqual(gates_result.stdout.strip(), "ok")
            gates = tomllib.loads((project / ".devbase" / "gates.toml").read_text(encoding="utf-8"))
            self.assertEqual(
                gates["profile_checks"]["core.license-policy"],
                "dev:check-core-license-policy",
            )
            self.assertNotIn("core.secrets", gates["profile_checks"])
            self.assertNotIn("core.vulnerabilities", gates["profile_checks"])
            self.assertNotIn("security.secrets", gates["profile_checks"])
            self.assertNotIn("security.vulnerabilities", gates["profile_checks"])
            self.assertNotIn("dev:check-security-secrets", gates["full"])
            self.assertNotIn("dev:check-security-vulnerabilities", gates["full"])
            self.assertNotIn("dev:check-core-license-policy", gates["fast"])
            self.assertIn("dev:check-core-license-policy", gates["pre-push"])
            self.assertIn("dev:check-core-license-policy", gates["full"])

            task_own = run_command(["task", "own"], cwd=project, env=env)
            self._assert_ok(task_own, "task own")
            self.assertIn("offline-own-ok", task_own.stdout)

            managed_taskfile = runtime_tasks(project)
            license_block = task_block(managed_taskfile, "dev:check-core-license-policy")
            self.assertIn(
                json.dumps(
                    'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .'
                ),
                license_block,
            )
            for profile in ("core", "docs", "python"):
                checks = tomllib.loads(
                    (REPO / "stacks" / profile / "checks.toml").read_text(encoding="utf-8")
                )["checks"]
                for check in checks:
                    task_name = f"dev:check-{profile}-{check['id']}"
                    block = task_block(managed_taskfile, task_name)
                    self.assertTrue(
                        any(variant in block for variant in command_variants(check["command"])),
                        f"{task_name} does not include command {check['command']!r}:\n{block}",
                    )
            for profile in ("shell", "rust", "node", "typescript", "go", "ci", "security"):
                self.assertNotIn(f"dev:check-{profile}-", managed_taskfile)
            managed_lefthook = runtime_hooks(project)
            self.assertNotIn("name: license-policy", managed_lefthook)
            self.assertIn("name: uv-lock", managed_lefthook)
            self.assertIn("run: uv lock --check", managed_lefthook)
            self.assertNotIn("pytest", managed_lefthook.lower())
            self.assertIn("name: ryl-check", managed_lefthook)
            self.assertIn("name: ruff-check", managed_lefthook)
            for text, name in ((managed_taskfile, "taskfile"), (managed_lefthook, "lefthook")):
                self.assertNotIn("http://", text, f"remote URL in {name}")
                self.assertNotIn("https://", text, f"remote URL in {name}")
                self.assertNotIn("@@", text, f"unrendered placeholder in {name}")
            self.assertNotRegex(managed_taskfile, r"(?m)^\s*(includes|remote|remotes):")
            self.assertNotRegex(managed_lefthook, r"(?m)^\s*(extends|remote|remotes):")

            init = run_command(["git", "init", "-q"], cwd=project, env=env)
            self._assert_ok(init, "git init")
            for key, value in (
                ("user.name", "DevBase Offline Test"),
                ("user.email", "devbase-offline@example.invalid"),
                ("commit.gpgsign", "false"),
            ):
                configured = run_command(["git", "config", key, value], cwd=project, env=env)
                self._assert_ok(configured, f"git config {key}")

            (project / "remote").mkdir()
            shutil.copyfile(REPO / "remote/lefthook.yml", project / "remote/lefthook.yml")
            validate = run_command(["lefthook", "validate"], cwd=project, env=env)
            self._assert_ok(validate, "lefthook validate")

            install_hooks = run_command(["task", "dev:setup"], cwd=project, env=env)
            self._assert_ok(install_hooks, "task dev:setup")
            self.assertTrue(
                (project / ".git" / "hooks" / "pre-commit").is_file(),
                "pre-commit hook was not installed",
            )

            neutral = project / "notes.txt"
            neutral.write_text("neutral offline commit file\n", encoding="utf-8")
            add = run_command(["git", "add", "notes.txt"], cwd=project, env=env)
            self._assert_ok(add, "git add")
            commit = run_command(["git", "commit", "-m", "Add neutral file"], cwd=project, env=env)
            self._assert_ok(commit, "offline git commit with hooks")

            log = run_command(["git", "log", "-1", "--pretty=%s"], cwd=project, env=env)
            self._assert_ok(log, "git log")
            self.assertEqual(log.stdout.strip(), "Add neutral file")
            files = run_command(
                ["git", "show", "--pretty=format:", "--name-only", "HEAD"], cwd=project, env=env
            )
            self._assert_ok(files, "git show")
            self.assertIn("notes.txt", files.stdout)

    def test_ci_profile_dogfooding_and_offline_fixture(self) -> None:
        self.assertTrue(
            SCRIPT.is_file(), "scripts/devbase.py is required for the offline project integration"
        )
        for binary in ("task",):
            self.assertIsNotNone(
                shutil.which(binary), f"{binary} must be installed for the offline project test"
            )

        repo_config = tomllib.loads(
            (REPO / ".devbase" / "config.toml").read_text(encoding="utf-8")
        )["devbase"]
        self.assertEqual(repo_config["profiles"], ["core", "ci"])
        self.assertEqual(
            repo_config["components"],
            [
                "docs.ryl",
                "docs.tombi",
                "docs.markdownlint",
                "docs.mdformat",
                "python.ruff",
                "python.ty",
            ],
        )
        self.assertEqual(repo_config["exclude_components"], [])
        repo_gates, checks = devbase._load_gate_context(REPO, None)
        self.assertEqual(devbase.validate_gates_data(repo_gates, checks), [])
        expected_ci_mapping = {
            "ci.actionlint": "dev:check-ci-actionlint",
            "ci.zizmor": "dev:check-ci-zizmor",
        }
        for key, task in expected_ci_mapping.items():
            self.assertEqual(repo_gates["profile_checks"][key], task)
            for tier in ("required", "fast", "pre-push", "full"):
                self.assertIn(task, repo_gates[tier])
        for absent in (
            "core.secrets",
            "core.vulnerabilities",
            "security.secrets",
            "security.vulnerabilities",
        ):
            self.assertNotIn(absent, repo_gates["profile_checks"])
        repo_manifest = json.loads(
            (REPO / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        for component in ("ci.actionlint", "ci.zizmor", "ci.github"):
            self.assertIn(component, repo_manifest["components"])
        for destination in (
            ".github/workflows/devbase-fast.yml",
            ".github/workflows/devbase-pre-push.yml",
            ".github/workflows/devbase-full.yml",
            ".github/workflows/devbase-security.yml",
            ".github/workflows/devbase-docs-site.yml",
            ".github/actions/devbase-setup/action.yml",
        ):
            self.assertIn(destination, repo_manifest["files"])
            self.assertTrue((REPO / destination).is_file(), f"missing managed {destination}")
        self.assertNotIn(".github/workflows/ci.yml", repo_manifest["files"])
        self.assertFalse((REPO / ".github" / "workflows" / "ci.yml").exists())
        for destination in repo_manifest["files"]:
            if not destination.startswith(".github/"):
                continue
            self.assertTrue(
                (REPO / destination)
                .read_text(encoding="utf-8")
                .startswith("# Managed by DevBase (profile: ci)."),
                f"{destination} missing managed header",
            )

        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / ".devbase").mkdir()
            config = "\n".join(
                [
                    "[devbase]",
                    'profiles = ["core", "ci"]',
                    "components = []",
                    "exclude_components = []",
                    f"source = {json.dumps(str(REPO))}",
                    "extensions = []",
                    "",
                    "[license]",
                    'copyright_holder = "DevBase Offline Test"',
                    'copyright_year = "2026"',
                    "",
                    "[overrides]",
                    "exclude = []",
                    "",
                    "[overrides.paths]",
                    "ruff = []",
                    "",
                ]
            )
            (project / ".devbase" / "config.toml").write_text(config, encoding="utf-8")
            (project / "taskfile.yml").write_text(TASKFILE, encoding="utf-8")
            (project / "lefthook.yml").write_text(ROOT_LEFTHOOK, encoding="utf-8")
            caller = project / ".github" / "workflows" / "ci.yml"
            caller.parent.mkdir(parents=True)
            caller_text = "# project-owned caller\nname: Project CI\n"
            caller.write_text(caller_text, encoding="utf-8")
            entries: dict[str, tuple[str, list[str]]] = {}
            for profile in ("core", "ci"):
                checks = tomllib.loads(
                    (REPO / "stacks" / profile / "checks.toml").read_text(encoding="utf-8")
                )["checks"]
                for check in checks:
                    entries[f"{profile}.{check['id']}"] = (
                        f"dev:check-{profile}-{check['id']}",
                        list(check["tiers"]),
                    )
            write_gates(project, entries)

            sync = run_command(
                [sys.executable, str(SCRIPT), "sync", "--project", str(project)],
                cwd=project,
                env=env,
            )
            self._assert_ok(sync, "ci profile sync")
            manifest = json.loads(
                (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
            )
            for component in ("ci.actionlint", "ci.zizmor", "ci.github"):
                self.assertIn(component, manifest["components"])
            for destination in (
                ".github/workflows/devbase-fast.yml",
                ".github/workflows/devbase-pre-push.yml",
                ".github/workflows/devbase-full.yml",
                ".github/workflows/devbase-security.yml",
                ".github/workflows/devbase-docs-site.yml",
                ".github/actions/devbase-setup/action.yml",
            ):
                self.assertIn(destination, manifest["files"])
                self.assertTrue((project / destination).is_file(), destination)
                self.assertTrue(
                    (project / destination)
                    .read_text(encoding="utf-8")
                    .startswith("# Managed by DevBase (profile: ci)."),
                    destination,
                )
            self.assertNotIn(".github/workflows/ci.yml", manifest["files"])
            self.assertEqual(caller.read_text(encoding="utf-8"), caller_text)
            taskfile = runtime_tasks(project)
            for task_name, command in (
                ("dev:check-ci-actionlint", "actionlint -no-color -shellcheck= -pyflakes="),
                (
                    "dev:check-ci-zizmor",
                    "zizmor --offline --format plain --no-progress --color never .github/workflows",
                ),
            ):
                block = task_block(taskfile, task_name)
                self.assertIn(command, block)
            lefthook = runtime_hooks(project)
            for job in ("actionlint", "zizmor-workflows", "zizmor-actions"):
                self.assertIn(f"name: {job}", lefthook)
            self.assertIn("{staged_files}", lefthook)
            for text, name in (
                (taskfile, "taskfile"),
                (lefthook, "lefthook"),
                (
                    (project / ".github" / "actions" / "devbase-setup" / "action.yml").read_text(
                        encoding="utf-8"
                    ),
                    "setup action",
                ),
            ):
                self.assertNotIn("@@", text, f"unrendered placeholder in {name}")
                self.assertNotIn("http://", text, f"insecure URL in {name}")

            dry_run = run_command(["task", "dev:sync", "--", "--dry-run"], cwd=project, env=env)
            self._assert_ok(dry_run, "ci profile dry-run")
            self.assertIn("No changes", dry_run.stdout)
            check = run_command(["task", "dev:check"], cwd=project, env=env)
            self._assert_ok(check, "ci profile check")
            self.assertIn("OK", check.stdout)
            gates = run_command(
                ["task", "--offline", "dev:gates"],
                cwd=project,
                env=env,
            )
            self._assert_ok(gates, "ci profile gates")
            self.assertEqual(gates.stdout.strip(), "ok")

    def test_expanded_stack_profiles_sync_check_and_node_typescript_collision(self) -> None:
        self.assertTrue(
            SCRIPT.is_file(), "scripts/devbase.py is required for the offline project integration"
        )
        for binary in ("task",):
            self.assertIsNotNone(
                shutil.which(binary), f"{binary} must be installed for the offline project test"
            )

        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "expanded"
            (project / ".devbase").mkdir(parents=True)
            profiles = ["core", "typescript", "rust", "go"]
            config = "\n".join(
                [
                    "[devbase]",
                    f"profiles = {json.dumps(profiles)}",
                    "components = []",
                    "exclude_components = []",
                    f"source = {json.dumps(str(REPO))}",
                    "extensions = []",
                    "",
                    "[license]",
                    'copyright_holder = "DevBase Offline Test"',
                    'copyright_year = "2026"',
                    "",
                    "[overrides]",
                    "exclude = []",
                    "",
                    "[overrides.paths]",
                    'oxlint = ["dist/"]',
                    'oxfmt = ["dist/"]',
                    "",
                ]
            )
            (project / ".devbase" / "config.toml").write_text(config, encoding="utf-8")
            (project / "taskfile.yml").write_text(TASKFILE, encoding="utf-8")
            (project / "lefthook.yml").write_text(ROOT_LEFTHOOK, encoding="utf-8")
            entries: dict[str, tuple[str, list[str]]] = {}
            for profile in profiles:
                checks = tomllib.loads(
                    (REPO / "stacks" / profile / "checks.toml").read_text(encoding="utf-8")
                )["checks"]
                for check in checks:
                    entries[f"{profile}.{check['id']}"] = (
                        f"dev:check-{profile}-{check['id']}",
                        list(check["tiers"]),
                    )
            write_gates(project, entries)

            sync = run_command(
                [sys.executable, str(SCRIPT), "sync", "--project", str(project)],
                cwd=project,
                env=env,
            )
            self._assert_ok(sync, "expanded profile sync")
            manifest = json.loads(
                (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
            )
            for component in (
                "typescript.oxlint",
                "typescript.oxfmt",
                "typescript.tsc",
                "typescript.vitest",
                "rust.nextest",
                "rust.deny",
                "go.fmt",
                "go.vet",
                "go.staticcheck",
                "go.govulncheck",
            ):
                self.assertIn(component, manifest["components"])
            for destination in (".oxlintrc.json", ".oxfmtrc.json", "deny.toml"):
                self.assertTrue(
                    (project / destination).is_file(), f"missing rendered {destination}"
                )
            self.assertIn("dist/", (project / ".oxlintrc.json").read_text(encoding="utf-8"))
            deny_text = (project / "deny.toml").read_text(encoding="utf-8")
            self.assertIn("[bans]", deny_text)
            self.assertIn("[sources]", deny_text)
            self.assertNotIn("[licenses]", deny_text)
            self.assertNotIn("[advisories]", deny_text)
            taskfile = runtime_tasks(project)
            for task_name in (
                "dev:check-typescript-oxlint",
                "dev:check-typescript-oxfmt-format",
                "dev:check-typescript-tsc",
                "dev:check-typescript-vitest",
                "dev:check-rust-nextest",
                "dev:check-rust-deny",
                "dev:check-go-gofmt",
                "dev:check-go-vet",
                "dev:check-go-staticcheck",
                "dev:check-go-govulncheck",
            ):
                self.assertIn(f"  {task_name}:\n", taskfile)
            lefthook = runtime_hooks(project)
            self.assertIn("name: oxlint", lefthook)
            self.assertIn("name: gofmt", lefthook)
            self.assertNotIn("vitest", lefthook.lower())
            self.assertNotIn("govulncheck", lefthook.lower())
            self.assertNotIn("nextest", lefthook.lower())
            self.assertNotIn("cargo deny", lefthook.lower())

            dry_run = run_command(["task", "dev:sync", "--", "--dry-run"], cwd=project, env=env)
            self._assert_ok(dry_run, "expanded profile dry-run")
            self.assertIn("No changes", dry_run.stdout)
            check = run_command(["task", "dev:check"], cwd=project, env=env)
            self._assert_ok(check, "expanded profile check")
            self.assertIn("OK", check.stdout)
            gates = run_command(
                ["task", "--offline", "dev:gates"],
                cwd=project,
                env=env,
            )
            self._assert_ok(gates, "expanded profile gates")
            self.assertEqual(gates.stdout.strip(), "ok")

            # node and typescript collide on .oxlintrc.json/.oxfmtrc.json and fail closed.
            collision = root / "collision"
            (collision / ".devbase").mkdir(parents=True)
            collision_config = config.replace(
                f"profiles = {json.dumps(profiles)}",
                'profiles = ["core", "node", "typescript"]',
            )
            (collision / ".devbase" / "config.toml").write_text(collision_config, encoding="utf-8")
            before = sorted(
                path.relative_to(collision).as_posix()
                for path in collision.rglob("*")
                if path.is_file()
            )
            failed = run_command(
                [sys.executable, str(SCRIPT), "sync", "--project", str(collision)],
                cwd=collision,
                env=env,
            )
            self.assertNotEqual(failed.returncode, 0)
            output = failed.stdout + failed.stderr
            self.assertIn("collision", output)
            self.assertIn(".oxlintrc.json", output)
            self.assertIn(".oxfmtrc.json", output)
            self.assertIn("node.oxlint", output)
            self.assertIn("typescript.oxlint", output)
            after = sorted(
                path.relative_to(collision).as_posix()
                for path in collision.rglob("*")
                if path.is_file()
            )
            self.assertEqual(before, after, "collision sync wrote files before failing")

            excluded_config = collision_config.replace(
                "exclude_components = []",
                'exclude_components = ["node.oxlint", "node.oxfmt"]',
            )
            (collision / ".devbase" / "config.toml").write_text(excluded_config, encoding="utf-8")
            resolved = run_command(
                [sys.executable, str(SCRIPT), "sync", "--project", str(collision)],
                cwd=collision,
                env=env,
            )
            self._assert_ok(resolved, "collision resolution sync")
            self.assertTrue((collision / ".oxlintrc.json").is_file())
            self.assertTrue((collision / ".oxfmtrc.json").is_file())

    def test_sync_does_not_manage_agents_docs_or_openspec_config(self) -> None:
        self.assertTrue(
            SCRIPT.is_file(), "scripts/devbase.py is required for the offline project integration"
        )
        self.assertIsNotNone(
            shutil.which("task"), "task must be installed for the offline project test"
        )

        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / ".devbase").mkdir()
            config = "\n".join(
                [
                    "[devbase]",
                    'profiles = ["core"]',
                    "components = []",
                    "exclude_components = []",
                    f"source = {json.dumps(str(REPO))}",
                    "extensions = []",
                    "",
                    "[license]",
                    'copyright_holder = "DevBase Offline Test"',
                    'copyright_year = "2026"',
                    "",
                    "[overrides]",
                    "exclude = []",
                    "",
                ]
            )
            (project / ".devbase" / "config.toml").write_text(config, encoding="utf-8")
            (project / "taskfile.yml").write_text(TASKFILE, encoding="utf-8")
            (project / "lefthook.yml").write_text(ROOT_LEFTHOOK, encoding="utf-8")
            entries: dict[str, tuple[str, list[str]]] = {}
            checks = tomllib.loads(
                (REPO / "stacks" / "core" / "checks.toml").read_text(encoding="utf-8")
            )["checks"]
            for check in checks:
                entries[f"core.{check['id']}"] = (
                    f"dev:check-core-{check['id']}",
                    list(check["tiers"]),
                )
            write_gates(project, entries)

            project_owned = {
                "AGENTS.md": "# Fixture agents\n\nProject-owned agent guidance.\n",
                "openspec/config.yaml": (
                    "schema: spec-driven\ncontext: |\n  Project-owned context.\n"
                ),
                "docs/README.md": "# Fixture docs\n\nProject-owned docs chooser.\n",
                "docs/en/README.md": "# Fixture docs (EN)\n",
                "docs/ru/README.md": "# Fixture docs (RU)\n",
                "docs/en/explanation/governance.md": "# Fixture governance\n",
            }
            for relative, content in project_owned.items():
                path = project / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            before = {relative: (project / relative).read_bytes() for relative in project_owned}

            sync = run_command(
                [sys.executable, str(SCRIPT), "sync", "--project", str(project)],
                cwd=project,
                env=env,
            )
            self._assert_ok(sync, "project-owned fixture sync")
            manifest_path = project / ".devbase" / "manifest.json"
            manifest_text = manifest_path.read_text(encoding="utf-8")
            manifest = json.loads(manifest_text)
            destinations = set(manifest["files"])
            self.assertNotIn("AGENTS.md", destinations)
            self.assertNotIn("openspec/config.yaml", destinations)
            self.assertFalse(
                [
                    destination
                    for destination in destinations
                    if destination == "docs" or destination.startswith("docs/")
                ],
                "docs/** must not be managed by sync",
            )
            self.assertFalse(
                [
                    destination
                    for destination in destinations
                    if destination == "openspec" or destination.startswith("openspec/")
                ],
                "openspec/config.yaml must not be managed by sync",
            )
            for relative in project_owned:
                self.assertEqual(
                    (project / relative).read_bytes(),
                    before[relative],
                    f"sync modified project-owned {relative}",
                )

            task_check = run_command(["task", "dev:check"], cwd=project, env=env)
            self._assert_ok(task_check, "project-owned fixture check")
            self.assertIn("OK", task_check.stdout)
            for relative in project_owned:
                self.assertEqual(
                    (project / relative).read_bytes(),
                    before[relative],
                    f"dev:check modified project-owned {relative}",
                )
            self.assertEqual(manifest_path.read_text(encoding="utf-8"), manifest_text)

    def test_component_selection_materializes_only_selected_component(self) -> None:
        self.assertTrue(
            SCRIPT.is_file(), "scripts/devbase.py is required for the offline project integration"
        )
        for binary in ("task",):
            self.assertIsNotNone(
                shutil.which(binary), f"{binary} must be installed for the offline project test"
            )

        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / ".devbase").mkdir()
            config = "\n".join(
                [
                    "[devbase]",
                    'profiles = ["core"]',
                    'components = ["docs.ryl"]',
                    f"source = {json.dumps(str(REPO))}",
                    "extensions = []",
                    "",
                    "[license]",
                    'copyright_holder = "DevBase Offline Test"',
                    'copyright_year = "2026"',
                    "",
                    "[overrides]",
                    "exclude = []",
                    "",
                ]
            )
            (project / ".devbase" / "config.toml").write_text(config, encoding="utf-8")
            (project / "taskfile.yml").write_text(TASKFILE, encoding="utf-8")
            (project / "lefthook.yml").write_text(ROOT_LEFTHOOK, encoding="utf-8")

            bootstrap = run_command(
                [
                    sys.executable,
                    str(SCRIPT),
                    "sync",
                    "--project",
                    str(project),
                ],
                cwd=project,
                env=env,
            )
            self._assert_ok(bootstrap, "component bootstrap sync")
            fixture_files = {
                ".devbase/config.toml",
                "lefthook.yml",
                "taskfile.yml",
            }
            self.assertEqual(
                sorted(
                    rel
                    for rel in (
                        path.relative_to(project).as_posix()
                        for path in project.rglob("*")
                        if path.is_file()
                    )
                    if rel not in fixture_files
                ),
                sorted(
                    [
                        ".devbase/manifest.json",
                        ".editorconfig",
                        "LICENSE",
                        ".ryl.toml",
                    ]
                ),
            )
            for destination in (
                "tombi.toml",
                ".markdownlint-cli2.jsonc",
                ".mdformat.toml",
                ".shellcheckrc",
                "ruff.toml",
                "ty.toml",
                "rustfmt.toml",
                "clippy.toml",
                ".oxlintrc.json",
                ".oxfmtrc.json",
                ".github/workflows/devbase-fast.yml",
                ".github/actions/devbase-setup/action.yml",
                "deny.toml",
            ):
                self.assertFalse(
                    (project / destination).exists(),
                    f"unselected component artifact appeared: {destination}",
                )

            license_text = (project / "LICENSE").read_text(encoding="utf-8")
            self.assertIn("Copyright (c) 2026 DevBase Offline Test\n", license_text)
            manifest = self._assert_manifest_v3(
                project,
                env,
                ["core"],
                [
                    "core.sync",
                    "core.taskfile",
                    "core.lefthook",
                    "core.editorconfig",
                    "core.license",
                    "core.license-policy",
                    "docs.ryl",
                ],
            )
            self.assertEqual(
                set(manifest["files"]),
                {
                    ".editorconfig",
                    "LICENSE",
                    ".ryl.toml",
                },
            )

            managed_taskfile = runtime_tasks(project)
            for profile, check_id in (
                ("core", "sync-check"),
                ("core", "lefthook-validate"),
                ("core", "license-policy"),
                ("docs", "ryl-check"),
                ("docs", "ryl-format"),
            ):
                checks = tomllib.loads(
                    (REPO / "stacks" / profile / "checks.toml").read_text(encoding="utf-8")
                )["checks"]
                check = next(item for item in checks if item["id"] == check_id)
                task_name = f"dev:check-{profile}-{check_id}"
                block = task_block(managed_taskfile, task_name)
                self.assertTrue(
                    any(variant in block for variant in command_variants(check["command"])),
                    f"{task_name} does not include command {check['command']!r}:\n{block}",
                )
            for task_name in (
                "dev:check-docs-tombi-lint",
                "dev:check-docs-tombi-format",
                "dev:check-docs-markdownlint",
                "dev:check-docs-mdformat",
            ):
                self.assertNotIn(task_name, managed_taskfile)
            for profile in (
                "shell",
                "python",
                "rust",
                "node",
                "typescript",
                "go",
                "ci",
                "security",
            ):
                self.assertNotIn(f"dev:check-{profile}-", managed_taskfile)

            managed_lefthook = runtime_hooks(project)
            self.assertNotIn("name: license-policy", managed_lefthook)
            self.assertIn("name: ryl-check", managed_lefthook)
            self.assertIn("name: ryl-format", managed_lefthook)
            for marker in (
                "name: markdownlint",
                "name: tombi-lint",
                "name: tombi-format",
                "name: mdformat",
                "name: shellcheck",
                "name: shfmt",
                "name: ruff-check",
                "name: ruff-format",
                "name: rustfmt",
                "name: oxlint",
            ):
                self.assertNotIn(marker, managed_lefthook)

            write_gates(
                project,
                {
                    "core.sync-check": (
                        "dev:check-core-sync-check",
                        ["fast", "pre-push", "full"],
                    ),
                    "core.lefthook-validate": (
                        "dev:check-core-lefthook-validate",
                        ["fast", "full"],
                    ),
                    "core.license-policy": (
                        "dev:check-core-license-policy",
                        ["pre-push", "full"],
                    ),
                    "docs.ryl-check": (
                        "dev:check-docs-ryl-check",
                        ["fast", "full"],
                    ),
                    "docs.ryl-format": (
                        "dev:check-docs-ryl-format",
                        ["fast", "full"],
                    ),
                },
            )

            task_sync = run_command(["task", "dev:sync"], cwd=project, env=env)
            self._assert_ok(task_sync, "task dev:sync")
            self.assertIn("No changes", task_sync.stdout)

            task_check = run_command(["task", "dev:check"], cwd=project, env=env)
            self._assert_ok(task_check, "task dev:check")
            self.assertIn("OK", task_check.stdout)

            license_check = run_command(
                ["task", "dev:check-core-license-policy"], cwd=project, env=env
            )
            self._assert_ok(license_check, "task dev:check-core-license-policy")
            self.assertIn("Coverage: incomplete", license_check.stdout)
            self.assertIn("advisory", license_check.stdout)

            gates_result = run_command(
                ["task", "--offline", "dev:gates"],
                cwd=project,
                env=env,
            )
            self._assert_ok(gates_result, "component fixture gates validation")
            self.assertEqual(gates_result.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
