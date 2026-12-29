"""Project-owned settings, refresh and selected commands through the native Task include."""

import json
import os
import shutil
import subprocess
import sys
import tomllib

import pytest

from scripts import devbase
from tests.test_ci_workflows import extract_step_run, read_template
from tests.test_remote_includes import ROOT, GitConsumerFixture


@pytest.mark.parametrize(
    ("component", "missing"),
    [
        ("docs.markdownlint", "node"),
        ("typescript.oxlint", "node"),
        ("typescript.oxfmt", "node"),
        ("typescript.tsc", "node"),
        ("typescript.vitest", "node"),
        ("go.staticcheck", "go"),
        ("go.govulncheck", "go"),
        ("rust.rustfmt", "cargo-fmt"),
    ],
)
def test_explicit_checks_need_their_backend(tmp_path, monkeypatch, component, missing):
    config = devbase.taskfile_config(
        {"vars": {"DEVBASE_PRESETS": [], "DEVBASE_COMPONENTS": [component]}}
    )
    monkeypatch.setattr(shutil, "which", lambda tool: None if tool == missing else tool)
    with pytest.raises(devbase.DevbaseError, match=f"missing required tools: {missing}$"):
        devbase.cmd_check(tmp_path, ROOT, config)


class TestOfflineProject(GitConsumerFixture):
    def ruff_only(self, components=("python.ruff",), extra=""):
        self.write_root(components=components, exclude=[], extra=extra)
        self.taskfile.write_text(
            self.taskfile.read_text().replace("DEVBASE_PROFILES:", "DEVBASE_PRESETS:")
        )

    @pytest.mark.skipif(os.name != "posix", reason="POSIX file creation masks")
    def test_repeat_setup_upgrades_native_hooks_and_respects_the_active_index(self):
        self.ruff_only()
        self.run_tool("task", "-y", "dev:sync")
        self.run_tool("prek", "install", "--config", devbase.HOOK_CONFIG)  # 0.4.0
        notes = self.project / "notes.txt"
        notes.write_text("base\n")
        self.run_tool("git", "add", devbase.HOOK_CONFIG, notes.name)
        self.run_tool("git", "commit", "-qm", "test: original hooks")
        config = self.snapshot()
        self.run_tool("task", "dev:setup")
        self.run_tool("task", "dev:setup")
        assert self.snapshot() == config

        alternate = {"GIT_INDEX_FILE": str(self.project.parent / "alternate index")}
        self.run_tool("git", "read-tree", "HEAD", env=alternate)
        notes.write_text("pending\n")
        notes.chmod(0o600)
        self.run_tool("git", "add", notes.name)  # Unstaged only in the alternate index.
        sample = self.project / "sample.py"
        sample.write_text("print(1)\n")
        self.run_tool("git", "add", sample.name, env=alternate)
        self.env["GIT_ALLOW_PROTOCOL"] = "none"
        commit = ("sh", "-c", 'umask 022 && exec git commit -qm "test: alternate index"')
        self.run_tool(*commit, env=alternate, fail=True, error="notes.txt")
        assert notes.stat().st_mode & 0o777 == 0o600
        notes.chmod(0o644)
        self.run_tool(*commit, env=alternate)
        assert self.run_tool("git", "show", "HEAD:notes.txt") == "base"
        assert self.run_tool("git", "show", ":notes.txt") == "pending"
        assert self.run_tool("git", "show", "HEAD:sample.py") == "print(1)"
        assert notes.read_text() == "pending\n"

    def test_explicit_ruff_offline_from_first_setup_through_deselection(self):
        self.ruff_only()
        self.run_tool("task", "-y", "dev:setup")
        assert self.run_tool("task", "dev:sync") == "No changes"
        assert set(self.snapshot()) == {"taskfile.yml", "ruff.toml", devbase.HOOK_CONFIG}
        assert (self.project / ".git/hooks/pre-commit").is_file()
        assert not (self.project / ".git/hooks/pre-push").exists()
        hooks = self.project / devbase.HOOK_CONFIG
        assert hooks.read_text().count("- id:") == 2
        settings = self.project / "ruff.toml"
        settings.write_text(settings.read_text().replace("line-length = 100", "line-length = 120"))
        hooks.write_text(
            hooks.read_text()
            + """
      - id: local-check
        name: local-check
        language: unsupported
        entry: git diff --cached --check
        pass_filenames: false
"""
        )
        before = self.snapshot()
        self.run_tool("task", "dev:setup")
        assert self.snapshot() == before
        self.run_tool("task", "--offline", "dev:check")
        self.run_tool(
            "task", "--offline", "dev:check-core-license-policy", fail=True, error="unselected"
        )
        tools = self.project.parent / "without-ruff"
        tools.mkdir()
        for name in ("task", "git", "python3", "cat", "prek"):
            (tools / name).symlink_to(shutil.which(name) or pytest.fail(name))
        self.run_tool(
            "task",
            "--offline",
            "dev:check",
            env={"PATH": str(tools)},
            fail=True,
            error="missing required tools: ruff",
        )
        sample = self.project / "sample.py"
        for code, fails in (("import os\nx=1\n", True), ("x = 1\n", False)):
            sample.write_text(code)
            self.run_tool(
                "git", "add", "taskfile.yml", "ruff.toml", devbase.HOOK_CONFIG, "sample.py"
            )
            for job in ("ruff-check", "ruff-format"):
                self.run_tool("task", "--offline", "dev:check-python-" + job, fail=fails)
                self.run_tool("prek", "run", job, fail=fails)
            self.run_tool("git", "commit", "-qm", "test: review project settings", fail=fails)

        self.ruff_only(components=[])
        preview = self.run_tool("task", "dev:sync", "--", "--dry-run")
        assert "ruff" not in preview and "No changes" in preview
        self.run_tool("task", "dev:sync")
        self.run_tool(
            "task", "--offline", "dev:check-python-ruff-check", fail=True, error="unselected"
        )
        assert self.run_tool("git", "diff", "--name-only") == "taskfile.yml"
        assert "local-check" in hooks.read_text() and "line-length = 120" in settings.read_text()
        self.ruff_only(
            components=[],
            extra="""tasks:
  full:
    cmds:
      - task: dev:check-local
  dev:check-local:
    cmds:
      - task --offline dev:check-python-ruff-check
""",
        )
        self.run_tool(
            "task", "--offline", "dev:check", fail=True, error="dev:check-python-ruff-check"
        )

    def test_explicit_tiers_require_native_coverage_without_a_push_hook(self):
        tiers = """tasks:
  fast:
    cmds:
      - task: dev:check
      - task: dev:check-python-ruff-check
      - task: dev:check-python-ruff-format
  pre-push:
    cmds:
      - task: fast
  full:
    cmds:
      - task: pre-push
"""
        self.ruff_only(("python.ruff", "core.gates"), tiers)
        original = self.taskfile.read_text()
        for tier in devbase.TIERS:
            self.taskfile.write_text(original.replace(f"  {tier}:", "  other:"))
            self.run_tool("task", "-y", "dev:setup", fail=True, error=tier)
        self.taskfile.write_text(
            original.replace("      - task: dev:check-python-ruff-format\n", "")
        )
        self.run_tool("task", "dev:setup", fail=True, error="dev:check-python-ruff-format")
        assert set(self.snapshot()) == {"taskfile.yml"}
        self.taskfile.write_text(original)
        self.run_tool("task", "dev:setup")
        self.run_tool("task", "--offline", "full")
        assert not (self.project / ".git/hooks/pre-push").exists()
        assert set(self.snapshot()) == {"taskfile.yml", "ruff.toml", devbase.HOOK_CONFIG}

    @pytest.mark.parametrize(
        "selector", ["", "  DEVBASE_PROFILES: []\n", "  DEVBASE_PRESETS: [core]\n"]
    )
    def test_migrated_profile_defaults_survive_remote_include(self, selector):
        # A migrated 0.3.0 project retains its previous license exclusion and project gate.
        self.write_root(
            components=["python.ruff"],
            exclude=["core.gates", "core.license"],
            extra="""tasks:
  full:
    cmds:
      - task: dev:check-local
  dev:check-local:
    cmds: [echo product]
""",
        )
        self.taskfile.write_text(
            self.taskfile.read_text().replace("  DEVBASE_PROFILES: []\n", selector)
        )
        self.run_tool("task", "-y", "dev:setup")
        assert set(self.snapshot()) == {
            "taskfile.yml",
            "ruff.toml",
            ".editorconfig",
            devbase.HOOK_CONFIG,
        }
        assert "id: secret-scan" in (self.project / devbase.HOOK_CONFIG).read_text()
        assert "product" in self.run_tool("task", "--offline", "full")
        self.run_tool("task", "--offline", "dev:check")

    def test_mixed_selectors_rejected_even_when_empty(self):
        self.ruff_only()
        self.taskfile.write_text(
            self.taskfile.read_text().replace("vars:\n", "vars:\n  DEVBASE_PROFILES: []\n")
        )
        before = self.snapshot()
        self.run_tool("task", "-y", "dev:setup", fail=True, error="DEVBASE_PRESETS")
        assert self.snapshot() == before

    def test_customize_ruff_then_reconcile_a_new_reviewed_target_in_git(self):
        def publish(target):
            template = self.base / "stacks/python/files/ruff.toml.tmpl"
            loader = self.base / "remote/taskfile.yml"
            prior = devbase.runtime_fingerprint(self.base)
            old_target = tomllib.loads(template.read_text().replace("@@IGNORE_TOML:ruff@@", ""))[
                "target-version"
            ]
            template.write_text(template.read_text().replace(old_target, target))
            loader.write_text(
                loader.read_text().replace(prior, devbase.runtime_fingerprint(self.base))
            )
            self.run_tool(
                "git", "commit", "--allow-empty", "-qam", f"test: target {target}", cwd=self.base
            )
            self.write_root(components=["python.ruff"], exclude=["core.gates", "core.prek"])

        def commit():
            self.run_tool("git", "add", "taskfile.yml", "ruff.toml")
            self.run_tool("git", "commit", "-qm", "test: review project settings")

        publish("py312")
        ruff = self.project / "ruff.toml"
        before = self.snapshot()
        preview = self.run_tool("task", "-y", "dev:sync", "--", "--dry-run")
        assert "CREATE ruff.toml" in preview
        assert self.snapshot() == before
        self.run_tool("task", "dev:setup")
        assert 'target-version = "py312"' in ruff.read_text()
        assert "line-length = 100" in ruff.read_text()
        assert not (self.project / ".devbase").exists()
        ruff.write_text(ruff.read_text().replace("line-length = 100", "line-length = 120"))
        commit()
        # A real Ruff format invocation only accepts this line at the project limit.
        sample = self.project / "sample.py"
        sample.write_text("answer = function(" + ", ".join(["parameter"] * 9) + ")\n")
        assert 100 < len(sample.read_text().strip()) < 120
        self.run_tool("task", "--offline", "dev:check-python-ruff-format")
        before = self.snapshot()
        self.run_tool("task", "dev:setup")
        self.run_tool("task", "--offline", "dev:check")
        assert self.snapshot() == before

        publish("py313")
        before = self.snapshot()
        preview = self.run_tool("task", "--download", "-y", "dev:sync", "--", "--dry-run")
        assert preview == "UPDATE ruff.toml"
        assert self.snapshot() == before
        assert self.run_tool("task", "dev:sync") == preview
        assert 'target-version = "py313"' in ruff.read_text()
        assert "line-length = 100" in ruff.read_text()
        self.run_tool("task", "--offline", "dev:check-python-ruff-format", fail=True)
        assert not self.run_tool("git", "diff", "--cached", "--name-only")
        untouched = ruff.stat()
        assert self.run_tool("task", "dev:sync") == "No changes"
        assert ruff.stat().st_mtime_ns == untouched.st_mtime_ns
        old = self.run_tool("git", "show", "HEAD:ruff.toml")
        assert old.replace("py312", "py313") == ruff.read_text().strip().replace(
            "line-length = 100", "line-length = 120"
        )
        ruff.write_text(old.replace("py312", "py313") + "\n")
        commit()
        before = self.snapshot()
        self.run_tool("task", "--offline", "dev:check")
        self.run_tool("task", "--offline", "dev:check-python-ruff-format")
        assert self.run_tool("task", "dev:sync", "--", "--dry-run") == preview
        assert self.snapshot() == before

    def test_unrelated_project_files_and_commit_hooks_remain_offline(self):
        for name in (
            "AGENTS.md",
            "docs/index.md",
            "openspec/config.yaml",
            ".github/workflows/ci.yml",
        ):
            path = self.project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# Project-owned\n")
        before = self.snapshot()
        self.include(
            components=["docs.ryl"],
            extra="tasks:\n  own:\n    cmds: [echo offline-own-ok]\n",
        )
        self.env["GIT_ALLOW_PROTOCOL"] = "none"
        assert before.items() <= self.snapshot().items()
        assert "offline-own-ok" in self.run_tool("task", "--offline", "own")
        self.run_tool(
            "task", "--offline", "dev:check-docs-tombi-lint", fail=True, error="unselected"
        )
        assert (self.project / ".ryl.toml").is_file()
        assert "Copyright (c) 2026 Fixture" in (self.project / "LICENSE").read_text()
        hooks = (self.project / ".pre-commit-config.yaml").read_text()
        assert "name: ryl-check" in hooks and "name: ryl-format" in hooks
        assert not any(word in hooks for word in ("tombi", "ruff", "license-policy", "pytest"))
        (self.project / "notes.txt").write_text("notes\n")
        self.run_tool("git", "add", "notes.txt")
        self.run_tool("git", "commit", "-qm", "test: commit offline")
        assert self.run_tool("git", "show", "HEAD:notes.txt") == "notes"

    def test_selected_profiles_and_destination_collision(self):
        self.write_root(profiles=["node", "typescript"])
        before = self.snapshot()
        self.run_tool("task", "-y", "dev:sync", fail=True, error="collision")
        assert self.snapshot() == before
        self.include(
            profiles=["typescript", "rust", "go"],
            overrides={"paths": {"oxlint": ["dist/"], "oxfmt": ["dist/"]}},
        )
        assert "dist/" in (self.project / ".oxlintrc.json").read_text()
        assert (self.project / ".oxfmtrc.json").is_file()
        assert set(tomllib.loads((self.project / "deny.toml").read_text())) == {"bans", "sources"}
        hooks = (self.project / ".pre-commit-config.yaml").read_text()
        assert "name: oxlint" in hooks and "name: gofmt" in hooks
        assert not any(word in hooks for word in ("vitest", "govulncheck", "nextest", "cargo deny"))
        self.run_tool("task", "--offline", "dev:check")
        assert self.run_tool("task", "dev:sync", "--", "--dry-run") == "No changes"

    def test_markdown_commands_preserve_globs_and_pipeline_failures(self):
        self.include(components=("docs.markdownlint", "docs.mdformat"))
        (self.project / "file with spaces.md").touch()
        hidden = self.project / ".agents"
        hidden.mkdir()
        (hidden / "ignored.md").touch()
        tools = self.project.parent / "tools"
        tools.mkdir()
        trace = tools / "args"
        for name in ("markdownlint-cli2", "mdformat"):
            tool = tools / name
            tool.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$TRACE"\nexit "$TOOL_STATUS"\n')
            tool.chmod(0o755)
        self.env.update(
            PATH=f"{tools}{os.pathsep}{self.env['PATH']}", TRACE=str(trace), TOOL_STATUS="0"
        )
        self.run_tool("task", "--offline", "dev:check-docs-markdownlint")
        assert trace.read_text().splitlines()[:3] == ["**/*.md", "#.agents/**", "#.git/**"]
        self.env["TOOL_STATUS"] = "23"
        self.run_tool("task", "--offline", "dev:check-docs-mdformat", fail=True)
        assert trace.read_text().splitlines() == [
            "--check",
            "--exclude",
            "skills/**",
            "./file with spaces.md",
        ]

    def test_license_findings_cannot_replace_the_project_or_security_gate(self, subtests):
        """Use project-owned verification with a real report and local scanner doubles."""
        project = self.project
        self.write_root(
            components=["security.secrets"],
            exclude=["core.gates", "core.license", "core.prek"],
            extra="""tasks:
  check:
    cmds:
      - task: dev:check
      - task: dev:check-core-license-policy
      - task: product
  pre-push:
    cmds:
      - task: check
  full:
    cmds:
      - task: pre-push
      - task: dev:check-security-secrets
  product:
    cmds:
      - echo PRODUCT >> calls
      - test -z "$FAIL_PRODUCT"
""",
        )
        shutil.copyfile(
            ROOT / "tests/fixtures/licenses/audit/release.spdx.json.in",
            project / "release.spdx.json",
        )
        env = {**self.env, **self.pair, "GIT_ALLOW_PROTOCOL": "none"}
        self.run_tool("task", "--offline", "dev:sync", env=env)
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
        for tool in ("git", "task", "cat"):
            (bin_dir / tool).symlink_to(shutil.which(tool) or pytest.fail(f"missing {tool}"))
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
            proc = subprocess.run(
                command,
                cwd=project,
                env={**env, **flags},
                text=True,
                capture_output=True,
                timeout=30,
            )
            output = proc.stdout + proc.stderr
            if scanner.exists() and not jq.exists():
                assert "jq unavailable" in output
                assert "Coverage: incomplete" in output
            elif scanner.exists():
                assert "STATIC_LINK] conflict" in output
                assert output.count("repeated@1.0.0 GPL-3.0-only") == 1
                assert output.count("package-lock.json (variant-") == 30
            else:
                assert "Trivy unavailable" in output
            failed = "FAIL_PRODUCT" in flags or "FAIL_SECURITY" in flags
            assert (proc.returncode != 0) == failed, output
            expected = ["PRODUCT"]
            if name == "full" and "FAIL_PRODUCT" not in flags:
                expected.append("SECURITY")
                if not failed:
                    expected.append("PUBLISH")
            assert calls.read_text().splitlines() == expected, output

        for name in ("check", "pre-push", "full"):
            with subtests.test(path=name):
                verify(name)
                verify(name, FAIL_PRODUCT="1")
        verify("full", FAIL_SECURITY="1")
        jq.unlink()
        verify("full")
        scanner.unlink()
        for name in ("check", "pre-push", "full"):
            with subtests.test(path=name, scanner="missing"):
                verify(name)
