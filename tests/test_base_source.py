"""Manifest base_source, fingerprint fail-closed and CI setup contract tests."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"
BASE_SOURCE_URL = "https://github.com/kisev/devbase.git"
FULL_COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")

CHECK_FILE = """# DevBase executable check contract for the core profile.

[[checks]]
id = "sync-check"
component = "core.sync"
tool = "devbase-script"
description = "Check managed files, base fingerprint and gates"
command = "python3 .devbase/devbase.py check --project ."
tiers = ["fast", "pre-push", "full"]

[[checks]]
id = "lefthook-validate"
component = "core.lefthook"
tool = "lefthook"
description = "Validate local lefthook configuration"
command = "lefthook validate"
tiers = ["fast", "full"]

[[checks]]
id = "license-policy"
component = "core.license-policy"
tool = "devbase-script"
description = "Report license compatibility and coverage gaps offline"
command = 'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .'
tiers = ["pre-push", "full"]
"""

SOURCE_TEXT_FILES = {
    "stacks/core/files/.editorconfig.tmpl": "root = true\n",
    "stacks/core/files/.devbase/taskfile.yml.tmpl": (
        "version: '3'\n\ntasks:\n@@PROFILE_CHECK_TASKS@@\n"
    ),
    "stacks/core/files/.devbase/lefthook.yml.tmpl": (
        "pre-commit:\n  parallel: true\n  jobs:\n@@HOOK_JOBS@@\n"
    ),
    "stacks/core/checks.toml": CHECK_FILE,
    "core/tools.toml": (
        "schema_version = 1\n\n"
        "[tools]\n"
        'task = "3.55.0"\n'
        'lefthook = "2.3.3"\n'
        'python = "3.12"\n'
        'gitleaks = "8.30.1"\n'
        'trivy = "0.77.0"\n'
    ),
    "packs/licenses/LICENSE.tmpl": (
        "MIT License\n\n"
        "Copyright (c) @@CONFIG:license.copyright_year@@ "
        "@@CONFIG:license.copyright_holder@@\n"
    ),
    "packs/licenses/matrixseqexpl.json.gz": "opaque test snapshot",
    "packs/licenses/license_policy.py": "#!/usr/bin/env python3\n# fixture license pack\n",
}


def _load_devbase_module():
    spec = importlib.util.spec_from_file_location("devbase_base_source_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DEVBASE = _load_devbase_module()


class BaseSourceTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-base-source-test-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    # -- fixture helpers -------------------------------------------------

    def _git(self, repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        proc = subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=DevBase Test",
                "-c",
                "user.email=devbase-test@example.invalid",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if check and proc.returncode != 0:
            raise AssertionError(
                f"git {' '.join(args)} failed in {repo}: {proc.stdout}\n{proc.stderr}"
            )
        return proc

    def _offline_env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        unreachable = "http://127.0.0.1:9"
        for key in (
            "http_proxy",
            "https_proxy",
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "all_proxy",
            "ALL_PROXY",
        ):
            env[key] = unreachable
        env["NO_PROXY"] = ""
        for key in ("DEVBASE_HOME", "CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
            env.pop(key, None)
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        return env

    def make_source(self, branch: str = "main") -> Path:
        source = Path(tempfile.mkdtemp(prefix="source-", dir=self.base))
        (source / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SCRIPT, source / "scripts" / "devbase.py")
        shutil.copyfile(REPO / "scripts/devbase_hooks.py", source / "scripts/devbase_hooks.py")
        shutil.copytree(REPO / "remote", source / "remote")
        for relative, content in SOURCE_TEXT_FILES.items():
            path = source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        self._git(source, "init", "-q", "-b", branch)
        self._git(source, "add", "-A")
        self._git(source, "commit", "-q", "-m", "initial fixture")
        return source

    def commit_change(
        self,
        source: Path,
        relative: str,
        content: str,
        message: str = "change source",
    ) -> str:
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        self._git(source, "add", "-A")
        self._git(source, "commit", "-q", "-m", message)
        return self._git(source, "rev-parse", "HEAD").stdout.strip()

    def head(self, repo: Path) -> str:
        return self._git(repo, "rev-parse", "HEAD").stdout.strip()

    def make_config(self, source_value: str) -> dict:
        return {
            "devbase": {
                "profiles": ["core"],
                "components": [],
                "exclude_components": [],
                "source": source_value,
                "extensions": [],
            },
            "license": {
                "copyright_holder": "Base Source Test",
                "copyright_year": "2026",
            },
            "overrides": {
                "exclude": [],
                "excluded_tools": [],
                "paths": {},
            },
        }

    def make_project(
        self, source: Path, name: str = "project", source_value: str | None = None
    ) -> Path:
        project = self.base / name
        project.mkdir(parents=True, exist_ok=True)
        DEVBASE.dump_config(
            self.make_config(str(source) if source_value is None else source_value),
            project / ".devbase" / "config.toml",
        )
        checks = DEVBASE.load_profile_checks(source, None, self.make_config(str(source)))
        (project / DEVBASE.GATES_REL).write_text(DEVBASE._default_gates(checks))
        return project

    def run_cli(
        self,
        command: str,
        *extra: str,
        project: Path,
        devbase: Path | None = None,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        cmd = [sys.executable, str(SCRIPT), command, "--project", str(project)]
        if devbase is not None:
            cmd += ["--devbase", str(devbase)]
        cmd += list(extra)
        run_env = self._offline_env()
        if env:
            run_env.update(env)
        return subprocess.run(
            cmd,
            cwd=str(project),
            env=run_env,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )

    def combined(self, proc: subprocess.CompletedProcess[str]) -> str:
        return (proc.stdout or "") + (proc.stderr or "")

    def snapshot(self, root: Path) -> dict[str, bytes]:
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file() and ".git" not in path.relative_to(root).parts
        }

    def sync_local(self, project: Path) -> None:
        proc = self.run_cli("sync", project=project)
        self.assertEqual(proc.returncode, 0, self.combined(proc))

    def manifest(self, project: Path) -> dict:
        return json.loads((project / ".devbase" / "manifest.json").read_text(encoding="utf-8"))

    def ci_checkout(self, source_repo: Path, manifest: dict, name: str) -> Path:
        """Local stand-in for the CI composite/setup exact-commit checkout contract."""
        base_source = manifest["base_source"]
        self.assertEqual(base_source["url"], BASE_SOURCE_URL)
        self.assertTrue(base_source["url"].startswith("https://"))
        self.assertNotIn("@", base_source["url"])
        self.assertNotIn("token", base_source["url"].lower())
        commit = base_source["commit"]
        self.assertRegex(commit, FULL_COMMIT_RE)
        checkout = self.base / name
        clone = subprocess.run(
            ["git", "clone", "-q", "--no-hardlinks", str(source_repo), str(checkout)],
            env=self._offline_env(),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(clone.returncode, 0, clone.stdout + clone.stderr)
        checkout_proc = self._git(checkout, "checkout", "-q", "--detach", commit)
        self.assertEqual(checkout_proc.returncode, 0, checkout_proc.stdout + checkout_proc.stderr)
        self.assertEqual(self.head(checkout), commit)
        return checkout

    # -- manifest schema and loader tests --------------------------------

    def test_sync_writes_schema_v3_manifest_with_base_source(self) -> None:
        source = self.make_source()
        commit = self.head(source)
        project = self.make_project(source)
        self.sync_local(project)

        manifest_text = (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        manifest = json.loads(manifest_text)
        self.assertEqual(manifest["schema_version"], 3)
        self.assertEqual(
            manifest["base_source"],
            {"url": BASE_SOURCE_URL, "commit": commit},
        )
        self.assertEqual(manifest["base_revision"], commit)
        self.assertRegex(manifest["base_source"]["commit"], FULL_COMMIT_RE)
        self.assertRegex(manifest["base_fingerprint"], r"^[0-9a-f]{64}$")
        self.assertEqual(DEVBASE.serialize_manifest(manifest), manifest_text)
        loaded = DEVBASE.load_manifest(project)
        self.assertEqual(loaded["schema_version"], 3)
        self.assertEqual(loaded["base_source"], manifest["base_source"])
        check = self.run_cli("check", project=project)
        self.assertEqual(check.returncode, 0, self.combined(check))
        self.assertIn("OK", check.stdout)

    def test_loader_reads_legacy_v2_as_outdated_and_sync_upgrades(self) -> None:
        source = self.make_source()
        commit = self.head(source)
        project = self.make_project(source)
        self.sync_local(project)
        manifest_path = project / ".devbase" / "manifest.json"
        manifest = self.manifest(project)
        manifest["schema_version"] = 2
        manifest.pop("base_source")
        manifest_path.write_text(DEVBASE.serialize_manifest(manifest), encoding="utf-8")
        before = self.snapshot(project)

        loaded = DEVBASE.load_manifest(project)
        self.assertEqual(loaded["schema_version"], 2)
        self.assertNotIn("base_source", loaded)

        check = self.run_cli("check", project=project)
        self.assertNotEqual(check.returncode, 0)
        output = self.combined(check)
        self.assertIn("OUTDATED .devbase/manifest.json", output)
        self.assertIn("base_source", output)
        self.assertIn("3", output)
        self.assertEqual(self.snapshot(project), before)

        sync = self.run_cli("sync", project=project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        upgraded = self.manifest(project)
        self.assertEqual(upgraded["schema_version"], 3)
        self.assertEqual(upgraded["base_source"], {"url": BASE_SOURCE_URL, "commit": commit})
        ok = self.run_cli("check", project=project)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

    def test_legacy_v2_manifest_fails_closed_for_pinned_ci_sync(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest_path = project / ".devbase" / "manifest.json"
        manifest = self.manifest(project)
        manifest["schema_version"] = 2
        manifest.pop("base_source")
        manifest_path.write_text(DEVBASE.serialize_manifest(manifest), encoding="utf-8")
        checkout = self.ci_checkout(
            source, {"base_source": {"url": BASE_SOURCE_URL, "commit": self.head(source)}}, "ci-v2"
        )
        before = self.snapshot(project)

        for command in ("check", "sync"):
            proc = self.run_cli(command, project=project, devbase=checkout)
            self.assertNotEqual(proc.returncode, 0)
            output = self.combined(proc)
            self.assertIn("base_source", output)
            self.assertEqual(self.snapshot(project), before)

    def test_unknown_manifest_schema_versions_fail_closed_naming_path_and_version(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest_path = project / ".devbase" / "manifest.json"
        original = manifest_path.read_text(encoding="utf-8")
        for version in (0, 4, 99, "3", None):
            with self.subTest(version=version):
                manifest = json.loads(original)
                manifest["schema_version"] = version
                manifest_path.write_text(DEVBASE.serialize_manifest(manifest), encoding="utf-8")
                before = self.snapshot(project)
                with self.assertRaises(DEVBASE.DevbaseError) as context:
                    DEVBASE.load_manifest(project)
                message = str(context.exception)
                self.assertIn(str(manifest_path), message)
                self.assertIn("unsupported schema_version", message)
                self.assertIn(repr(version), message)
                check = self.run_cli("check", project=project)
                self.assertNotEqual(check.returncode, 0)
                self.assertIn("unsupported schema_version", self.combined(check))
                sync = self.run_cli("sync", project=project)
                self.assertNotEqual(sync.returncode, 0)
                self.assertIn("unsupported schema_version", self.combined(sync))
                self.assertEqual(self.snapshot(project), before)
        manifest_path.write_text(original, encoding="utf-8")

    def test_base_source_validation_rejects_moving_refs_and_non_public_urls(self) -> None:
        valid = {"url": BASE_SOURCE_URL, "commit": "a" * 40}
        self.assertEqual(DEVBASE.validate_base_source(valid, "manifest"), valid)
        self.assertEqual(
            DEVBASE.validate_base_source(
                {"url": valid["url"], "commit": "0123456789abcdef" * 2 + "01234567"}, "manifest"
            ),
            {"url": valid["url"], "commit": "0123456789abcdef" * 2 + "01234567"},
        )
        invalid_commits = (
            "main",
            "HEAD",
            "v1.2.3",
            "a" * 39,
            "a" * 41,
            "A" * 40,
            "g" * 40,
            "",
            None,
        )
        for commit in invalid_commits:
            with self.subTest(commit=commit):
                with self.assertRaises(DEVBASE.DevbaseError) as context:
                    DEVBASE.validate_base_source(
                        {"url": BASE_SOURCE_URL, "commit": commit}, "manifest"
                    )
                message = str(context.exception)
                self.assertIn("base_source.commit", message)
                self.assertIn("40-character lowercase", message)
        token_url = "https://x-access-" + "token:placeholder@github.com/kisev/devbase.git"
        invalid_urls = (
            token_url,
            "http://github.com/kisev/devbase.git",
            "git@github.com:kisev/devbase.git",
            "https://github.com/other/devbase.git",
            "",
        )
        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(DEVBASE.DevbaseError) as context:
                    DEVBASE.validate_base_source({"url": url, "commit": "a" * 40}, "manifest")
                self.assertIn("base_source.url", str(context.exception))

    def test_manifest_with_moving_ref_or_token_url_fails_closed_before_writes(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest_path = project / ".devbase" / "manifest.json"
        original = manifest_path.read_text(encoding="utf-8")
        for label, patch in (
            ("branch", {"commit": "main"}),
            ("tag", {"commit": "v1.2.3"}),
            ("short", {"commit": "abcdef012345"}),
            ("uppercase", {"commit": "A" * 40}),
            ("token-url", {"url": "https://user:pass@github.com/kisev/devbase.git"}),
        ):
            with self.subTest(case=label):
                manifest = json.loads(original)
                manifest["base_source"].update(patch)
                manifest_path.write_text(DEVBASE.serialize_manifest(manifest), encoding="utf-8")
                before = self.snapshot(project)
                with self.assertRaises(DEVBASE.DevbaseError) as context:
                    DEVBASE.load_manifest(project)
                self.assertIn(str(manifest_path), str(context.exception))
                for command in ("check", "sync"):
                    proc = self.run_cli(command, project=project)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn("invalid manifest", self.combined(proc))
                    self.assertEqual(self.snapshot(project), before)
        manifest_path.write_text(original, encoding="utf-8")

    # -- tag resolution and moving refs ----------------------------------

    def test_tag_resolves_to_full_commit_and_manifest_stores_commit_only(self) -> None:
        source = self.make_source()
        first = self.head(source)
        self._git(source, "tag", "-a", "-m", "release 1.2.3", "1.2.3")
        self.assertEqual(DEVBASE.resolve_source_commit(source, "1.2.3"), first)
        second = self.commit_change(
            source,
            "stacks/core/files/.editorconfig.tmpl",
            "root = true\n# second\n",
            "second commit",
        )
        self._git(source, "tag", "-f", "-a", "-m", "moved tag", "1.2.3", second)
        self.assertEqual(DEVBASE.resolve_source_commit(source, "1.2.3"), second)

        self._git(source, "checkout", "-q", "--detach", "1.2.3")
        project = self.make_project(source)
        self.sync_local(project)
        manifest_text = (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        manifest = json.loads(manifest_text)
        self.assertEqual(manifest["base_source"]["commit"], second)
        self.assertNotIn("1.2.3", manifest_text)
        self.assertNotIn("main", manifest["base_source"]["commit"])

        third = self.commit_change(source, "notes.txt", "moving tag target\n", "third commit")
        self._git(source, "tag", "-f", "-a", "-m", "moved tag again", "1.2.3", third)
        self.assertEqual(DEVBASE.resolve_source_commit(source, "1.2.3"), third)
        unchanged = self.manifest(project)
        self.assertEqual(unchanged["base_source"]["commit"], second)

    # -- fingerprint verification and fail-closed behavior ----------------

    def test_check_reports_fingerprint_mismatch_without_writes(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest_before = self.manifest(project)
        recorded = manifest_before["base_fingerprint"]
        self.commit_change(
            source,
            "stacks/core/files/.editorconfig.tmpl",
            "root = true\n# changed\n",
            "change template",
        )
        before = self.snapshot(project)

        check = self.run_cli("check", project=project)
        self.assertNotEqual(check.returncode, 0)
        output = self.combined(check)
        self.assertIn("STALE_BASE recorded", output)
        self.assertIn(recorded, output)
        match = re.search(r"STALE_BASE recorded [0-9a-f]{64} current ([0-9a-f]{64})", output)
        self.assertIsNotNone(match, output)
        assert match is not None
        self.assertNotEqual(match.group(1), recorded)
        self.assertEqual(self.snapshot(project), before)

    def test_pinned_ci_check_sync_fail_closed_on_fingerprint_mismatch_before_writes(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest = self.manifest(project)
        old_commit = manifest["base_source"]["commit"]
        old_fingerprint = manifest["base_fingerprint"]
        old_checkout = self.ci_checkout(source, manifest, "ci-old")
        self.assertEqual(self.run_cli("check", project=project, devbase=old_checkout).returncode, 0)
        self.assertEqual(self.run_cli("sync", project=project, devbase=old_checkout).returncode, 0)

        new_commit = self.commit_change(
            source,
            "stacks/core/files/.editorconfig.tmpl",
            "root = true\n# newer base\n",
            "newer base",
        )
        self.assertNotEqual(new_commit, old_commit)
        newer_manifest = {
            "base_source": {"url": BASE_SOURCE_URL, "commit": new_commit},
        }
        newer_checkout = self.ci_checkout(source, newer_manifest, "ci-newer")
        before = self.snapshot(project)

        check = self.run_cli("check", project=project, devbase=newer_checkout)
        self.assertNotEqual(check.returncode, 0)
        check_output = self.combined(check)
        self.assertIn(f"STALE_BASE recorded {old_fingerprint} current ", check_output)
        current_match = re.search(
            r"STALE_BASE recorded [0-9a-f]{64} current ([0-9a-f]{64})", check_output
        )
        self.assertIsNotNone(current_match, check_output)
        assert current_match is not None
        new_fingerprint = current_match.group(1)
        self.assertNotEqual(new_fingerprint, old_fingerprint)
        self.assertEqual(self.snapshot(project), before)

        sync = self.run_cli("sync", project=project, devbase=newer_checkout)
        self.assertNotEqual(sync.returncode, 0)
        sync_output = self.combined(sync)
        self.assertIn("base fingerprint mismatch", sync_output)
        self.assertIn(old_fingerprint, sync_output)
        self.assertIn(new_fingerprint, sync_output)
        self.assertEqual(self.snapshot(project), before)

        # Local explicit sync applies the reviewed update; then the exact new CI checkout matches.
        local_sync = self.run_cli("sync", project=project)
        self.assertEqual(local_sync.returncode, 0, self.combined(local_sync))
        updated = self.manifest(project)
        self.assertEqual(updated["base_source"]["commit"], new_commit)
        self.assertEqual(updated["base_fingerprint"], new_fingerprint)
        before_new = self.snapshot(project)
        check_new = self.run_cli("check", project=project, devbase=newer_checkout)
        self.assertEqual(check_new.returncode, 0, self.combined(check_new))
        sync_new = self.run_cli("sync", project=project, devbase=newer_checkout)
        self.assertEqual(sync_new.returncode, 0, self.combined(sync_new))
        self.assertIn("No changes", sync_new.stdout)
        self.assertEqual(self.snapshot(project), before_new)
        stale_check = self.run_cli("check", project=project, devbase=old_checkout)
        self.assertNotEqual(stale_check.returncode, 0)
        self.assertIn("STALE_BASE", self.combined(stale_check))

    def test_pinned_checkout_commit_mismatch_fails_closed_even_with_matching_fingerprint(
        self,
    ) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest = self.manifest(project)
        old_commit = manifest["base_source"]["commit"]
        new_commit = self.commit_change(source, "notes.txt", "same content inputs\n", "head only")
        self.assertNotEqual(new_commit, old_commit)
        checkout = self.ci_checkout(source, manifest, "ci-head-only")
        # The checkout is at the new commit, but the manifest pins the old commit.
        self._git(checkout, "checkout", "-q", "--detach", new_commit)
        before = self.snapshot(project)

        check = self.run_cli("check", project=project, devbase=checkout)
        self.assertNotEqual(check.returncode, 0)
        output = self.combined(check)
        self.assertIn("BASE_SOURCE_COMMIT", output)
        self.assertIn(old_commit, output)
        self.assertIn(new_commit, output)
        self.assertEqual(self.snapshot(project), before)

        sync = self.run_cli("sync", project=project, devbase=checkout)
        self.assertNotEqual(sync.returncode, 0)
        output = self.combined(sync)
        self.assertIn("base_source.commit mismatch", output)
        self.assertIn(old_commit, output)
        self.assertIn(new_commit, output)
        self.assertEqual(self.snapshot(project), before)

        # Local explicit sync may keep the old pin with unchanged content (no-op).
        local_check = self.run_cli("check", project=project)
        self.assertEqual(local_check.returncode, 0, self.combined(local_check))
        local_sync = self.run_cli("sync", project=project)
        self.assertEqual(local_sync.returncode, 0, self.combined(local_sync))
        self.assertIn("No changes", local_sync.stdout)
        self.assertEqual(self.snapshot(project), before)

    def test_pinned_ci_sync_clean_state_is_noop_success(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest = self.manifest(project)
        checkout = self.ci_checkout(source, manifest, "ci-clean")
        before = self.snapshot(project)

        sync = self.run_cli("sync", project=project, devbase=checkout)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        self.assertIn("No changes", sync.stdout)
        self.assertEqual(self.snapshot(project), before)

    def test_pinned_ci_sync_fails_closed_on_drift_without_writes(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest = self.manifest(project)
        checkout = self.ci_checkout(source, manifest, "ci-drift")
        managed = project / ".editorconfig"
        clean_content = managed.read_bytes()
        error = "pinned CI sync requires a clean no-op state"

        managed.write_text("root = true\n# hand edit\n", encoding="utf-8")
        before = self.snapshot(project)
        for extra in ((), ("--dry-run",)):
            with self.subTest(case="modified", extra=extra):
                sync = self.run_cli("sync", *extra, project=project, devbase=checkout)
                self.assertNotEqual(sync.returncode, 0)
                output = self.combined(sync)
                self.assertIn(error, output)
                self.assertIn("run dev:check and fix drift", output)
                self.assertIn("explicit local sync/update flow", output)
                self.assertEqual(self.snapshot(project), before)

        managed.write_bytes(clean_content)
        managed.unlink()
        before = self.snapshot(project)
        sync = self.run_cli("sync", project=project, devbase=checkout)
        self.assertNotEqual(sync.returncode, 0)
        self.assertIn(error, self.combined(sync))
        self.assertEqual(self.snapshot(project), before)

        managed.write_bytes(clean_content)
        manifest_path = project / ".devbase" / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=4) + "\n", encoding="utf-8")
        before = self.snapshot(project)
        sync = self.run_cli("sync", project=project, devbase=checkout)
        self.assertNotEqual(sync.returncode, 0)
        self.assertIn(error, self.combined(sync))
        self.assertEqual(self.snapshot(project), before)

        local_sync = self.run_cli("sync", project=project)
        self.assertEqual(local_sync.returncode, 0, self.combined(local_sync))
        self.assertIn("UPDATE .devbase/manifest.json", local_sync.stdout)

    def test_local_explicit_sync_updates_fingerprint_and_source_commit(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        old = self.manifest(project)
        new_commit = self.commit_change(
            source,
            "stacks/core/files/.editorconfig.tmpl",
            "root = true\n# explicit update\n",
            "content update",
        )
        self.assertNotEqual(new_commit, old["base_source"]["commit"])
        check = self.run_cli("check", project=project)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("STALE_BASE", self.combined(check))
        sync = self.run_cli("sync", project=project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        updated = self.manifest(project)
        self.assertEqual(updated["base_source"]["commit"], new_commit)
        self.assertEqual(updated["base_revision"], new_commit)
        self.assertNotEqual(updated["base_fingerprint"], old["base_fingerprint"])
        self.assertEqual(
            (project / ".editorconfig").read_text(encoding="utf-8"),
            "root = true\n# explicit update\n",
        )
        ok = self.run_cli("check", project=project)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

    def test_local_self_hosted_source_dot_content_fingerprint_semantics(self) -> None:
        source = self.make_source()
        config = self.make_config(".")
        DEVBASE.dump_config(config, source / ".devbase" / "config.toml")
        first_commit = self.head(source)
        sync = self.run_cli("sync", project=source)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        manifest_path = source / ".devbase" / "manifest.json"
        manifest_before = manifest_path.read_bytes()
        manifest = self.manifest(source)
        self.assertEqual(manifest["base_source"]["commit"], first_commit)
        self.assertEqual(manifest["base_revision"], first_commit)

        self._git(source, "add", "-A")
        self._git(source, "commit", "-q", "-m", "commit generated files")
        second_commit = self.head(source)
        self.assertNotEqual(first_commit, second_commit)
        check = self.run_cli("check", project=source)
        self.assertEqual(check.returncode, 0, self.combined(check))
        self.assertNotIn("STALE_BASE", check.stdout)
        self.assertEqual(manifest_path.read_bytes(), manifest_before)
        repeat = self.run_cli("sync", project=source)
        self.assertEqual(repeat.returncode, 0, self.combined(repeat))
        self.assertIn("No changes", repeat.stdout)
        self.assertEqual(manifest_path.read_bytes(), manifest_before)

    def test_offline_manifest_only_check_is_rejected(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        missing_source = self.base / "missing-source-checkout"
        config = self.make_config(str(missing_source))
        DEVBASE.dump_config(config, project / ".devbase" / "config.toml")
        before = self.snapshot(project)

        check = self.run_cli("check", project=project)
        self.assertNotEqual(check.returncode, 0)
        output = self.combined(check).lower()
        self.assertIn("devbase source not found", output)
        self.assertIn("base drift", output)
        self.assertIn("fingerprint verification", output)
        self.assertIn("local base checkout", output)
        self.assertIn("manifest-only check", output)
        self.assertEqual(self.snapshot(project), before)

    # -- CI setup contract and hooks -------------------------------------

    def test_ci_setup_contract_local_git_checkout_and_devbase_override(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest = self.manifest(project)
        base_source = manifest["base_source"]
        self.assertEqual(base_source["url"], BASE_SOURCE_URL)
        self.assertTrue(base_source["url"].startswith("https://"))
        self.assertNotIn("@", base_source["url"])
        self.assertNotRegex(base_source["url"], r"(?i)token|password|secret")
        self.assertRegex(base_source["commit"], FULL_COMMIT_RE)

        # Configure an unreachable network remote on the local fixture; CI/local checkout
        # operations in the fixture must still work without any network access.
        self._git(source, "remote", "add", "origin", "https://127.0.0.1:9/devbase.git")
        old_checkout = self.ci_checkout(source, manifest, "ci-cache-old")
        new_commit = self.commit_change(
            source,
            "stacks/core/files/.editorconfig.tmpl",
            "root = true\n# ci new commit\n",
            "ci second commit",
        )
        # The config source now points at the newer source, while --devbase points at exact old commit.
        old_check = self.run_cli("check", project=project, devbase=old_checkout)
        self.assertEqual(old_check.returncode, 0, self.combined(old_check))
        old_sync = self.run_cli("sync", project=project, devbase=old_checkout)
        self.assertEqual(old_sync.returncode, 0, self.combined(old_sync))
        self.assertIn("No changes", old_sync.stdout)
        # Without --devbase (local source at the newer commit), check reports drift and explicit sync updates.
        local_check = self.run_cli("check", project=project)
        self.assertNotEqual(local_check.returncode, 0)
        self.assertIn("STALE_BASE", self.combined(local_check))
        local_sync = self.run_cli("sync", project=project)
        self.assertEqual(local_sync.returncode, 0, self.combined(local_sync))
        updated = self.manifest(project)
        self.assertEqual(updated["base_source"]["commit"], new_commit)

        new_checkout = self.ci_checkout(source, updated, "ci-cache-new")
        self.assertEqual(self.head(new_checkout), new_commit)
        check = self.run_cli("check", project=project, devbase=new_checkout)
        self.assertEqual(check.returncode, 0, self.combined(check))
        sync = self.run_cli("sync", project=project, devbase=new_checkout)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        self.assertIn("No changes", sync.stdout)

    def test_ci_direct_cli_rejects_missing_incomplete_foreign_pair_before_source_or_writes(
        self,
    ) -> None:
        source = self.make_source()
        project = self.make_project(source, source_value=f"../{source.name}")
        self.sync_local(project)
        template = source / "stacks" / "core" / "files" / ".editorconfig.tmpl"
        template.write_text(template.read_text(encoding="utf-8") + "# changed template\n")
        before = self.snapshot(project)
        pair = {
            "DEVBASE_SOURCE": str(source),
            "DEVBASE_TASKFILE": str(source / "remote" / "taskfile.yml"),
        }
        outside = self.base / "outside-taskfile.yml"
        shutil.copyfile(source / "remote" / "taskfile.yml", outside)
        foreign = self.make_source()
        missing = "CI requires a verified DEVBASE_SOURCE and DEVBASE_TASKFILE pair"
        mismatch = "DEVBASE_TASKFILE must match DEVBASE_SOURCE/remote/taskfile.yml"
        cases = (
            ("missing", {}, None, (), missing),
            ("missing-with-devbase", {}, source, (), missing),
            ("source-only", {"DEVBASE_SOURCE": str(source)}, source, (), missing),
            (
                "taskfile-only",
                {"DEVBASE_TASKFILE": str(source / "remote" / "taskfile.yml")},
                source,
                (),
                missing,
            ),
            (
                "taskfile-mismatch",
                {"DEVBASE_SOURCE": str(source), "DEVBASE_TASKFILE": str(outside)},
                source,
                (),
                mismatch,
            ),
            (
                "foreign-pair",
                {
                    "DEVBASE_SOURCE": str(foreign),
                    "DEVBASE_TASKFILE": str(foreign / "remote" / "taskfile.yml"),
                },
                source,
                (),
                "--devbase must match DEVBASE_SOURCE in CI",
            ),
            (
                "missing-devbase",
                pair,
                None,
                (),
                "CI requires --devbase matching DEVBASE_SOURCE",
            ),
            (
                "remote-option",
                pair,
                source,
                ("--remote",),
                "CI does not allow --remote",
            ),
        )
        for label, env, devbase, extra, error in cases:
            with self.subTest(label=label):
                proc = self.run_cli(
                    "sync", *extra, project=project, devbase=devbase, env={"CI": "true", **env}
                )
                self.assertNotEqual(proc.returncode, 0, self.combined(proc))
                self.assertIn(error, self.combined(proc))
                self.assertEqual(self.snapshot(project), before)

    def test_ci_direct_cli_pinned_sync_clean_noop_drift_and_template_change_no_writes(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        pair = {
            "CI": "true",
            "DEVBASE_SOURCE": str(source),
            "DEVBASE_TASKFILE": str(source / "remote" / "taskfile.yml"),
        }
        before = self.snapshot(project)
        for extra in ((), ("--resolve", "overwrite"), ("--dry-run",)):
            with self.subTest(clean_extra=extra):
                sync = self.run_cli("sync", *extra, project=project, devbase=source, env=pair)
                self.assertEqual(sync.returncode, 0, self.combined(sync))
                self.assertEqual(sync.stdout, "No changes\n")
                self.assertEqual(self.snapshot(project), before)
        check = self.run_cli("check", project=project, devbase=source, env=pair)
        self.assertEqual(check.returncode, 0, self.combined(check))
        self.assertIn("OK", check.stdout)
        self.assertEqual(self.snapshot(project), before)

        managed = project / ".editorconfig"
        managed.write_text("root = true\n# local drift\n", encoding="utf-8")
        drift_before = self.snapshot(project)
        for extra in ((), ("--resolve", "overwrite"), ("--dry-run",)):
            with self.subTest(extra=extra):
                sync = self.run_cli("sync", *extra, project=project, devbase=source, env=pair)
                self.assertNotEqual(sync.returncode, 0, self.combined(sync))
                self.assertIn("pinned CI sync requires a clean no-op state", self.combined(sync))
                self.assertEqual(self.snapshot(project), drift_before)

        managed.write_bytes(before[".editorconfig"])
        template = source / "stacks" / "core" / "files" / ".editorconfig.tmpl"
        template.write_text(template.read_text(encoding="utf-8") + "# changed template\n")
        template_before = self.snapshot(project)
        sync = self.run_cli("sync", project=project, devbase=source, env=pair)
        self.assertNotEqual(sync.returncode, 0, self.combined(sync))
        self.assertIn("base fingerprint mismatch", self.combined(sync))
        self.assertEqual(self.snapshot(project), template_before)

    def test_ci_direct_cli_setup_is_rejected_without_writes(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        pair = {
            "CI": "true",
            "DEVBASE_SOURCE": str(source),
            "DEVBASE_TASKFILE": str(source / "remote" / "taskfile.yml"),
        }
        before = self.snapshot(project)
        setup = self.run_cli("setup", project=project, devbase=source, env=pair)
        self.assertNotEqual(setup.returncode, 0, self.combined(setup))
        self.assertIn("CI setup is disabled; run dev:setup locally", self.combined(setup))
        self.assertEqual(self.snapshot(project), before)

        fresh = self.base / "ci-setup-fresh"
        fresh.mkdir()
        fresh_before = self.snapshot(fresh)
        for label, env in (
            ("missing-pair", {"CI": "true"}),
            ("verified-pair", pair),
        ):
            with self.subTest(label=label):
                setup = self.run_cli("setup", project=fresh, devbase=source, env=env)
                self.assertNotEqual(setup.returncode, 0, self.combined(setup))
                self.assertEqual(self.snapshot(fresh), fresh_before)

    def test_hooks_and_engine_do_not_fetch_base_source(self) -> None:
        source = self.make_source()
        self._git(source, "remote", "add", "origin", BASE_SOURCE_URL)
        project = self.make_project(source)
        self.sync_local(project)
        lefthook = DEVBASE.render_hooks(source, ["core.lefthook"])
        for forbidden in (
            "base_source",
            "git fetch",
            "git clone",
            "curl",
            "wget",
            "http://",
            "https://",
            "remotes:",
        ):
            self.assertNotIn(forbidden, lefthook)
        before = self.snapshot(project)
        check = self.run_cli("check", project=project)
        self.assertEqual(check.returncode, 0, self.combined(check))
        sync = self.run_cli("sync", project=project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        self.assertIn("No changes", sync.stdout)
        self.assertEqual(self.snapshot(project), before)
        # No git remote fetch is triggered by the engine; remote stays unchanged/unfetched.
        remotes = self._git(source, "remote", "-v").stdout
        self.assertIn(BASE_SOURCE_URL, remotes)


if __name__ == "__main__":
    unittest.main()
