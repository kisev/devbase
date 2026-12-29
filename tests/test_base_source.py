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
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"
BASE_SOURCE_URL = "https://github.com/kisev/devbase.git"
FULL_COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")

SOURCE_TEXT_FILES = {
    "stacks/core/files/.editorconfig.tmpl": "root = true\n",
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


class TestBaseSource:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.base = tmp_path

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
            env=self._offline_env(),
            check=False,
        )
        if check and proc.returncode != 0:
            raise AssertionError(
                f"git {' '.join(args)} failed in {repo}: {proc.stdout}\n{proc.stderr}"
            )
        return proc

    def _offline_env(self) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["HOME"] = str(self.base)
        env["XDG_CACHE_HOME"] = str(self.base / "cache")
        env["GIT_ALLOW_PROTOCOL"] = "file"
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
        for name in (
            "scripts/devbase.py",
            "core/tools.toml",
            "stacks/core/checks.toml",
            "templates/hooks/core.prek.yml",
        ):
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / name, target)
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
        assert proc.returncode == 0, self.combined(proc)

    def manifest(self, project: Path) -> dict:
        return json.loads((project / ".devbase" / "manifest.json").read_text(encoding="utf-8"))

    def ci_checkout(self, source_repo: Path, manifest: dict, name: str) -> Path:
        """Local stand-in for the CI composite/setup exact-commit checkout contract."""
        base_source = manifest["base_source"]
        assert base_source["url"] == BASE_SOURCE_URL
        assert base_source["url"].startswith("https://")
        assert "@" not in base_source["url"]
        assert "token" not in base_source["url"].lower()
        commit = base_source["commit"]
        assert re.search(FULL_COMMIT_RE, commit) is not None
        checkout = self.base / name
        clone = subprocess.run(
            ["git", "clone", "-q", "--no-hardlinks", str(source_repo), str(checkout)],
            env=self._offline_env(),
            capture_output=True,
            text=True,
            check=False,
        )
        assert clone.returncode == 0, clone.stdout + clone.stderr
        checkout_proc = self._git(checkout, "checkout", "-q", "--detach", commit)
        assert checkout_proc.returncode == 0, checkout_proc.stdout + checkout_proc.stderr
        assert self.head(checkout) == commit
        return checkout

    # -- manifest schema and loader tests --------------------------------

    def test_sync_writes_schema_v3_manifest_with_base_source(self) -> None:
        source = self.make_source()
        commit = self.head(source)
        project = self.make_project(source)
        self.sync_local(project)

        manifest_text = (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        manifest = json.loads(manifest_text)
        assert manifest["schema_version"] == 3
        assert manifest["base_source"] == {"url": BASE_SOURCE_URL, "commit": commit}
        assert manifest["base_revision"] == commit
        assert re.search(FULL_COMMIT_RE, manifest["base_source"]["commit"]) is not None
        assert re.search(r"^[0-9a-f]{64}$", manifest["base_fingerprint"]) is not None
        assert DEVBASE.serialize_manifest(manifest) == manifest_text
        loaded = DEVBASE.load_manifest(project)
        assert loaded["schema_version"] == 3
        assert loaded["base_source"] == manifest["base_source"]
        check = self.run_cli("check", project=project)
        assert check.returncode == 0, self.combined(check)
        assert "OK" in check.stdout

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
        assert loaded["schema_version"] == 2
        assert "base_source" not in loaded

        check = self.run_cli("check", project=project)
        assert check.returncode != 0
        output = self.combined(check)
        assert "OUTDATED .devbase/manifest.json" in output
        assert "base_source" in output
        assert "3" in output
        assert self.snapshot(project) == before

        sync = self.run_cli("sync", project=project)
        assert sync.returncode == 0, self.combined(sync)
        upgraded = self.manifest(project)
        assert upgraded["schema_version"] == 3
        assert upgraded["base_source"] == {"url": BASE_SOURCE_URL, "commit": commit}
        ok = self.run_cli("check", project=project)
        assert ok.returncode == 0, self.combined(ok)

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
            assert proc.returncode != 0
            output = self.combined(proc)
            assert "base_source" in output
            assert self.snapshot(project) == before

    def test_unknown_manifest_schema_versions_fail_closed_naming_path_and_version(
        self, subtests
    ) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest_path = project / ".devbase" / "manifest.json"
        original = manifest_path.read_text(encoding="utf-8")
        for version in (0, 4, 99, "3", None):
            with subtests.test(version=version):
                manifest = json.loads(original)
                manifest["schema_version"] = version
                manifest_path.write_text(DEVBASE.serialize_manifest(manifest), encoding="utf-8")
                before = self.snapshot(project)
                with pytest.raises(DEVBASE.DevbaseError) as context:
                    DEVBASE.load_manifest(project)
                message = str(context.value)
                assert str(manifest_path) in message
                assert "unsupported schema_version" in message
                assert repr(version) in message
                check = self.run_cli("check", project=project)
                assert check.returncode != 0
                assert "unsupported schema_version" in self.combined(check)
                sync = self.run_cli("sync", project=project)
                assert sync.returncode != 0
                assert "unsupported schema_version" in self.combined(sync)
                assert self.snapshot(project) == before
        manifest_path.write_text(original, encoding="utf-8")

    def test_base_source_validation_rejects_moving_refs_and_non_public_urls(self, subtests) -> None:
        valid = {"url": BASE_SOURCE_URL, "commit": "a" * 40}
        assert DEVBASE.validate_base_source(valid, "manifest") == valid
        assert (
            DEVBASE.validate_base_source(
                {"url": valid["url"], "commit": "0123456789abcdef" * 2 + "01234567"}, "manifest"
            )
        ) == {"url": valid["url"], "commit": "0123456789abcdef" * 2 + "01234567"}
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
            with subtests.test(commit=commit):
                with pytest.raises(DEVBASE.DevbaseError) as context:
                    DEVBASE.validate_base_source(
                        {"url": BASE_SOURCE_URL, "commit": commit}, "manifest"
                    )
                message = str(context.value)
                assert "base_source.commit" in message
                assert "40-character lowercase" in message
        token_url = "https://x-access-" + "token:placeholder@github.com/kisev/devbase.git"
        invalid_urls = (
            token_url,
            "http://github.com/kisev/devbase.git",
            "git@github.com:kisev/devbase.git",
            "https://github.com/other/devbase.git",
            "",
        )
        for url in invalid_urls:
            with subtests.test(url=url):
                with pytest.raises(DEVBASE.DevbaseError) as context:
                    DEVBASE.validate_base_source({"url": url, "commit": "a" * 40}, "manifest")
                assert "base_source.url" in str(context.value)

    def test_manifest_with_moving_ref_or_token_url_fails_closed_before_writes(
        self, subtests
    ) -> None:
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
            with subtests.test(case=label):
                manifest = json.loads(original)
                manifest["base_source"].update(patch)
                manifest_path.write_text(DEVBASE.serialize_manifest(manifest), encoding="utf-8")
                before = self.snapshot(project)
                with pytest.raises(DEVBASE.DevbaseError) as context:
                    DEVBASE.load_manifest(project)
                assert str(manifest_path) in str(context.value)
                for command in ("check", "sync"):
                    proc = self.run_cli(command, project=project)
                    assert proc.returncode != 0
                    assert "invalid manifest" in self.combined(proc)
                    assert self.snapshot(project) == before
        manifest_path.write_text(original, encoding="utf-8")

    # -- tag resolution and moving refs ----------------------------------

    def test_tag_resolves_to_full_commit_and_manifest_stores_commit_only(self) -> None:
        source = self.make_source()
        first = self.head(source)
        self._git(source, "tag", "-a", "-m", "release 1.2.3", "1.2.3")
        assert DEVBASE.resolve_source_commit(source, "1.2.3") == first
        second = self.commit_change(
            source,
            "stacks/core/files/.editorconfig.tmpl",
            "root = true\n# second\n",
            "second commit",
        )
        self._git(source, "tag", "-f", "-a", "-m", "moved tag", "1.2.3", second)
        assert DEVBASE.resolve_source_commit(source, "1.2.3") == second

        self._git(source, "checkout", "-q", "--detach", "1.2.3")
        project = self.make_project(source)
        self.sync_local(project)
        manifest_text = (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        manifest = json.loads(manifest_text)
        assert manifest["base_source"]["commit"] == second
        assert "1.2.3" not in manifest_text
        assert "main" not in manifest["base_source"]["commit"]

        third = self.commit_change(source, "notes.txt", "moving tag target\n", "third commit")
        self._git(source, "tag", "-f", "-a", "-m", "moved tag again", "1.2.3", third)
        assert DEVBASE.resolve_source_commit(source, "1.2.3") == third
        unchanged = self.manifest(project)
        assert unchanged["base_source"]["commit"] == second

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
        assert check.returncode != 0
        output = self.combined(check)
        assert "STALE_BASE recorded" in output
        assert recorded in output
        match = re.search(r"STALE_BASE recorded [0-9a-f]{64} current ([0-9a-f]{64})", output)
        assert match is not None, output
        assert match is not None
        assert match.group(1) != recorded
        assert self.snapshot(project) == before

    def test_pinned_ci_check_sync_fail_closed_on_fingerprint_mismatch_before_writes(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest = self.manifest(project)
        old_commit = manifest["base_source"]["commit"]
        old_fingerprint = manifest["base_fingerprint"]
        old_checkout = self.ci_checkout(source, manifest, "ci-old")
        assert self.run_cli("check", project=project, devbase=old_checkout).returncode == 0
        assert self.run_cli("sync", project=project, devbase=old_checkout).returncode == 0

        new_commit = self.commit_change(
            source,
            "stacks/core/files/.editorconfig.tmpl",
            "root = true\n# newer base\n",
            "newer base",
        )
        assert new_commit != old_commit
        newer_manifest = {
            "base_source": {"url": BASE_SOURCE_URL, "commit": new_commit},
        }
        newer_checkout = self.ci_checkout(source, newer_manifest, "ci-newer")
        before = self.snapshot(project)

        check = self.run_cli("check", project=project, devbase=newer_checkout)
        assert check.returncode != 0
        check_output = self.combined(check)
        assert f"STALE_BASE recorded {old_fingerprint} current " in check_output
        current_match = re.search(
            r"STALE_BASE recorded [0-9a-f]{64} current ([0-9a-f]{64})", check_output
        )
        assert current_match is not None, check_output
        assert current_match is not None
        new_fingerprint = current_match.group(1)
        assert new_fingerprint != old_fingerprint
        assert self.snapshot(project) == before

        sync = self.run_cli("sync", project=project, devbase=newer_checkout)
        assert sync.returncode != 0
        sync_output = self.combined(sync)
        assert "base fingerprint mismatch" in sync_output
        assert old_fingerprint in sync_output
        assert new_fingerprint in sync_output
        assert self.snapshot(project) == before

        # Local explicit sync applies the reviewed update; then the exact new CI checkout matches.
        local_sync = self.run_cli("sync", project=project)
        assert local_sync.returncode == 0, self.combined(local_sync)
        updated = self.manifest(project)
        assert updated["base_source"]["commit"] == new_commit
        assert updated["base_fingerprint"] == new_fingerprint
        before_new = self.snapshot(project)
        check_new = self.run_cli("check", project=project, devbase=newer_checkout)
        assert check_new.returncode == 0, self.combined(check_new)
        sync_new = self.run_cli("sync", project=project, devbase=newer_checkout)
        assert sync_new.returncode == 0, self.combined(sync_new)
        assert "No changes" in sync_new.stdout
        assert self.snapshot(project) == before_new
        stale_check = self.run_cli("check", project=project, devbase=old_checkout)
        assert stale_check.returncode != 0
        assert "STALE_BASE" in self.combined(stale_check)

    def test_pinned_checkout_commit_mismatch_fails_closed_even_with_matching_fingerprint(
        self,
    ) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest = self.manifest(project)
        old_commit = manifest["base_source"]["commit"]
        new_commit = self.commit_change(source, "notes.txt", "same content inputs\n", "head only")
        assert new_commit != old_commit
        checkout = self.ci_checkout(source, manifest, "ci-head-only")
        # The checkout is at the new commit, but the manifest pins the old commit.
        self._git(checkout, "checkout", "-q", "--detach", new_commit)
        before = self.snapshot(project)

        check = self.run_cli("check", project=project, devbase=checkout)
        assert check.returncode != 0
        output = self.combined(check)
        assert "BASE_SOURCE_COMMIT" in output
        assert old_commit in output
        assert new_commit in output
        assert self.snapshot(project) == before

        sync = self.run_cli("sync", project=project, devbase=checkout)
        assert sync.returncode != 0
        output = self.combined(sync)
        assert "base_source.commit mismatch" in output
        assert old_commit in output
        assert new_commit in output
        assert self.snapshot(project) == before

        # Local explicit sync may keep the old pin with unchanged content (no-op).
        local_check = self.run_cli("check", project=project)
        assert local_check.returncode == 0, self.combined(local_check)
        local_sync = self.run_cli("sync", project=project)
        assert local_sync.returncode == 0, self.combined(local_sync)
        assert "No changes" in local_sync.stdout
        assert self.snapshot(project) == before

    def test_pinned_ci_sync_clean_state_is_noop_success(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest = self.manifest(project)
        checkout = self.ci_checkout(source, manifest, "ci-clean")
        before = self.snapshot(project)

        sync = self.run_cli("sync", project=project, devbase=checkout)
        assert sync.returncode == 0, self.combined(sync)
        assert "No changes" in sync.stdout
        assert self.snapshot(project) == before

    def test_pinned_ci_sync_fails_closed_on_drift_without_writes(self, subtests) -> None:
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
            with subtests.test(case="modified", extra=extra):
                sync = self.run_cli("sync", *extra, project=project, devbase=checkout)
                assert sync.returncode != 0
                output = self.combined(sync)
                assert error in output
                assert "run dev:check and fix drift" in output
                assert "explicit local sync/update flow" in output
                assert self.snapshot(project) == before

        managed.write_bytes(clean_content)
        managed.unlink()
        before = self.snapshot(project)
        sync = self.run_cli("sync", project=project, devbase=checkout)
        assert sync.returncode != 0
        assert error in self.combined(sync)
        assert self.snapshot(project) == before

        managed.write_bytes(clean_content)
        manifest_path = project / ".devbase" / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=4) + "\n", encoding="utf-8")
        before = self.snapshot(project)
        sync = self.run_cli("sync", project=project, devbase=checkout)
        assert sync.returncode != 0
        assert error in self.combined(sync)
        assert self.snapshot(project) == before

        local_sync = self.run_cli("sync", project=project)
        assert local_sync.returncode == 0, self.combined(local_sync)
        assert "UPDATE .devbase/manifest.json" in local_sync.stdout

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
        assert new_commit != old["base_source"]["commit"]
        check = self.run_cli("check", project=project)
        assert check.returncode != 0
        assert "STALE_BASE" in self.combined(check)
        sync = self.run_cli("sync", project=project)
        assert sync.returncode == 0, self.combined(sync)
        updated = self.manifest(project)
        assert updated["base_source"]["commit"] == new_commit
        assert updated["base_revision"] == new_commit
        assert updated["base_fingerprint"] != old["base_fingerprint"]
        assert (project / ".editorconfig").read_text(
            encoding="utf-8"
        ) == "root = true\n# explicit update\n"
        ok = self.run_cli("check", project=project)
        assert ok.returncode == 0, self.combined(ok)

    def test_local_self_hosted_source_dot_content_fingerprint_semantics(self) -> None:
        source = self.make_source()
        config = self.make_config(".")
        DEVBASE.dump_config(config, source / ".devbase" / "config.toml")
        first_commit = self.head(source)
        sync = self.run_cli("sync", project=source)
        assert sync.returncode == 0, self.combined(sync)
        manifest_path = source / ".devbase" / "manifest.json"
        manifest_before = manifest_path.read_bytes()
        manifest = self.manifest(source)
        assert manifest["base_source"]["commit"] == first_commit
        assert manifest["base_revision"] == first_commit

        self._git(source, "add", "-A")
        self._git(source, "commit", "-q", "-m", "commit generated files")
        second_commit = self.head(source)
        assert first_commit != second_commit
        check = self.run_cli("check", project=source)
        assert check.returncode == 0, self.combined(check)
        assert "STALE_BASE" not in check.stdout
        assert manifest_path.read_bytes() == manifest_before
        repeat = self.run_cli("sync", project=source)
        assert repeat.returncode == 0, self.combined(repeat)
        assert "No changes" in repeat.stdout
        assert manifest_path.read_bytes() == manifest_before

    def test_offline_manifest_only_check_is_rejected(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        missing_source = self.base / "missing-source-checkout"
        config = self.make_config(str(missing_source))
        DEVBASE.dump_config(config, project / ".devbase" / "config.toml")
        before = self.snapshot(project)

        check = self.run_cli("check", project=project)
        assert check.returncode != 0
        output = self.combined(check).lower()
        assert "devbase source not found" in output
        assert "base drift" in output
        assert "fingerprint verification" in output
        assert "local base checkout" in output
        assert "manifest-only check" in output
        assert self.snapshot(project) == before

    # -- CI setup contract and hooks -------------------------------------

    def test_ci_setup_contract_local_git_checkout_and_devbase_override(self) -> None:
        source = self.make_source()
        project = self.make_project(source)
        self.sync_local(project)
        manifest = self.manifest(project)
        base_source = manifest["base_source"]
        assert base_source["url"] == BASE_SOURCE_URL
        assert base_source["url"].startswith("https://")
        assert "@" not in base_source["url"]
        assert re.search(r"(?i)token|password|secret", base_source["url"]) is None
        assert re.search(FULL_COMMIT_RE, base_source["commit"]) is not None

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
        assert old_check.returncode == 0, self.combined(old_check)
        old_sync = self.run_cli("sync", project=project, devbase=old_checkout)
        assert old_sync.returncode == 0, self.combined(old_sync)
        assert "No changes" in old_sync.stdout
        # Without --devbase (local source at the newer commit), check reports drift and explicit sync updates.
        local_check = self.run_cli("check", project=project)
        assert local_check.returncode != 0
        assert "STALE_BASE" in self.combined(local_check)
        local_sync = self.run_cli("sync", project=project)
        assert local_sync.returncode == 0, self.combined(local_sync)
        updated = self.manifest(project)
        assert updated["base_source"]["commit"] == new_commit

        new_checkout = self.ci_checkout(source, updated, "ci-cache-new")
        assert self.head(new_checkout) == new_commit
        check = self.run_cli("check", project=project, devbase=new_checkout)
        assert check.returncode == 0, self.combined(check)
        sync = self.run_cli("sync", project=project, devbase=new_checkout)
        assert sync.returncode == 0, self.combined(sync)
        assert "No changes" in sync.stdout

    def test_ci_direct_cli_rejects_missing_incomplete_foreign_pair_before_source_or_writes(
        self,
        subtests,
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
            with subtests.test(label=label):
                proc = self.run_cli(
                    "sync", *extra, project=project, devbase=devbase, env={"CI": "true", **env}
                )
                assert proc.returncode != 0, self.combined(proc)
                assert error in self.combined(proc)
                assert self.snapshot(project) == before

    def test_ci_direct_cli_pinned_sync_clean_noop_drift_and_template_change_no_writes(
        self, subtests
    ) -> None:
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
            with subtests.test(clean_extra=extra):
                sync = self.run_cli("sync", *extra, project=project, devbase=source, env=pair)
                assert sync.returncode == 0, self.combined(sync)
                assert sync.stdout == "No changes\n"
                assert self.snapshot(project) == before
        check = self.run_cli("check", project=project, devbase=source, env=pair)
        assert check.returncode == 0, self.combined(check)
        assert "OK" in check.stdout
        assert self.snapshot(project) == before

        managed = project / ".editorconfig"
        managed.write_text("root = true\n# local drift\n", encoding="utf-8")
        drift_before = self.snapshot(project)
        for extra in ((), ("--resolve", "overwrite"), ("--dry-run",)):
            with subtests.test(extra=extra):
                sync = self.run_cli("sync", *extra, project=project, devbase=source, env=pair)
                assert sync.returncode != 0, self.combined(sync)
                assert "pinned CI sync requires a clean no-op state" in self.combined(sync)
                assert self.snapshot(project) == drift_before

        managed.write_bytes(before[".editorconfig"])
        template = source / "stacks" / "core" / "files" / ".editorconfig.tmpl"
        template.write_text(template.read_text(encoding="utf-8") + "# changed template\n")
        template_before = self.snapshot(project)
        sync = self.run_cli("sync", project=project, devbase=source, env=pair)
        assert sync.returncode != 0, self.combined(sync)
        assert "base fingerprint mismatch" in self.combined(sync)
        assert self.snapshot(project) == template_before

    def test_ci_direct_cli_setup_is_rejected_without_writes(self, subtests) -> None:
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
        assert setup.returncode != 0, self.combined(setup)
        assert "CI setup is disabled; run dev:setup locally" in self.combined(setup)
        assert self.snapshot(project) == before

        fresh = self.base / "ci-setup-fresh"
        fresh.mkdir()
        fresh_before = self.snapshot(fresh)
        for label, env in (
            ("missing-pair", {"CI": "true"}),
            ("verified-pair", pair),
        ):
            with subtests.test(label=label):
                setup = self.run_cli("setup", project=fresh, devbase=source, env=env)
                assert setup.returncode != 0, self.combined(setup)
                assert self.snapshot(fresh) == fresh_before

    def test_hooks_and_engine_do_not_fetch_base_source(self) -> None:
        source = self.make_source()
        self._git(source, "remote", "add", "origin", BASE_SOURCE_URL)
        project = self.make_project(source)
        self.sync_local(project)
        hooks = (project / ".pre-commit-config.yaml").read_text()
        assert "repo: local" in hooks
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
            assert forbidden not in hooks
        before = self.snapshot(project)
        check = self.run_cli("check", project=project)
        assert check.returncode == 0, self.combined(check)
        sync = self.run_cli("sync", project=project)
        assert sync.returncode == 0, self.combined(sync)
        assert "No changes" in sync.stdout
        assert self.snapshot(project) == before
        # No git remote fetch is triggered by the engine; remote stays unchanged/unfetched.
        remotes = self._git(source, "remote", "-v").stdout
        assert BASE_SOURCE_URL in remotes
