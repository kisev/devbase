"""Runtime publication and offline verification with native Task includes."""

import os
import shutil
import stat
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest

from tests import test_remote_includes as fixtures


class TestRuntime(fixtures.GitConsumerFixture):
    def test_literal_tools_run_directly_after_runtime_checks(self):
        self.project = self.project.rename(self.project.with_name("consumer with spaces"))
        self.taskfile = self.project / "taskfile.yml"
        self.include(
            components=("python.ruff", "docs.tombi"), exclude=("core.gates", "core.license")
        )
        task = shutil.which("task") or pytest.fail("missing task")
        tools = self.project.parent / "bin"
        tools.mkdir()
        for name in ("python3", "git", "cat"):
            (tools / name).symlink_to(shutil.which(name) or pytest.fail(name))
        for name in ("task", "ruff", "tombi"):
            tool = tools / name
            tool.write_text(
                "#!/bin/sh\n"
                'echo "$0 $* $PWD $MARKER" >> "$TRACE"\n'
                'echo "tool stdout"\necho "tool stderr" >&2\nexit "$STATUS"\n'
            )
            tool.chmod(0o755)
        trace = self.project.parent / "calls"

        def invoke(name, status=0, error=False):
            trace.write_text("")
            result = subprocess.run(
                [task, "--offline", f"dev:check-{name}"],
                cwd=self.project,
                env=dict(
                    self.env,
                    PATH=str(tools),
                    MARKER="sentinel",
                    STATUS=str(status),
                    TRACE=str(trace),
                ),
                capture_output=True,
                text=True,
                timeout=30,
            )
            assert bool(result.returncode) == error, result.stderr
            return result

        for name, args in (
            ("python-ruff-check", "ruff check ."),
            ("docs-tombi-format", "tombi format --check --offline ."),
        ):
            result = invoke(name)
            assert "tool stdout" in result.stdout
            assert "tool stderr" in result.stderr
            assert trace.read_text() == f"{tools}/{args} {self.project} sentinel\n"
        assert "tool stderr" in invoke("python-ruff-check", 17, True).stderr
        assert "unselected" in invoke("python-ty", error=True).stderr
        assert trace.read_text() == ""
        (tools / "ruff").unlink()
        assert "ruff" in invoke("python-ruff-check", error=True).stderr
        assert trace.read_text() == ""
        (self.runtime_path() / "stacks/docs/checks.toml").write_text("broken")
        assert "dev:setup" in invoke("docs-tombi-format", error=True).stderr
        assert trace.read_text() == ""

    def test_restore_exact_revision_and_reject_corruption_before_execution(self):
        self.include()
        root = self.runtime_path()
        taskfile = self.project / "taskfile.yml"
        pin = taskfile.read_bytes()
        marker = self.project / "executed"
        engine = root / "scripts/devbase.py"
        engine.write_text("open('executed', 'w').close()\n")
        self.run_tool("task", "--offline", "dev:check", fail=True, error="task dev:setup")
        assert not marker.exists()
        with (self.base / "packs/licenses/LICENSE.tmpl").open("a") as out:
            out.write("Upstream changed\n")
        self.run_tool("git", "commit", "-qam", "test: advance main again", cwd=self.base)
        self.run_tool("task", "dev:setup")
        self.run_tool("task", "--offline", "dev:check")
        adapter = root / "packs/licenses/license_policy.py"
        adapter_bytes = adapter.read_bytes()
        adapter_target = self.base / "packs/licenses/license_policy.py"
        adapter_target_bytes = adapter_target.read_bytes()
        adapter.unlink()
        adapter.symlink_to(adapter_target)
        self.run_tool(
            "task", "--offline", "dev:check-core-license-policy", fail=True, error="task dev:setup"
        )
        self.run_tool(
            "task",
            "dev:setup",
            fail=True,
            error="refusing to replace DevBase runtime with unknown or unsafe content",
        )
        assert adapter.is_symlink()
        assert adapter.resolve() == adapter_target.resolve()
        assert adapter_target.read_bytes() == adapter_target_bytes
        assert taskfile.read_bytes() == pin
        assert not marker.exists()

        # The fixture acts as the cache owner: remove the known-path symlink explicitly, then retry.
        adapter.unlink()
        self.run_tool("task", "dev:setup")
        assert not adapter.is_symlink()
        assert stat.S_ISREG(adapter.lstat().st_mode)
        assert adapter.read_bytes() == adapter_bytes
        assert taskfile.read_bytes() == pin
        assert not marker.exists()
        extra = root / "unexpected.py"
        extra.symlink_to(engine)
        extra_target_bytes = engine.read_bytes()
        self.run_tool("task", "--offline", "dev:gates", fail=True, error="task dev:setup")
        self.run_tool(
            "task",
            "dev:setup",
            fail=True,
            error="refusing to replace DevBase runtime with unknown or unsafe content",
        )
        assert extra.is_symlink()
        assert extra.resolve() == engine.resolve()
        assert engine.read_bytes() == extra_target_bytes
        assert taskfile.read_bytes() == pin
        assert not marker.exists()
        shutil.rmtree(root)
        self.run_tool("task", "--offline", "dev:check", fail=True, error="task dev:setup")
        self.env["GIT_ALLOW_PROTOCOL"] = ""
        self.run_tool("task", "--offline", "dev:setup", fail=True)
        assert not root.exists()
        assert taskfile.read_bytes() == pin
        self.env["GIT_ALLOW_PROTOCOL"] = "file"
        self.run_tool("task", "dev:setup")
        assert engine.is_file()
        assert taskfile.read_bytes() == pin
        assert not (self.project / ".devbase").exists()
        self.run_tool("task", "--offline", "dev:check-core-license-policy")
        self.run_tool("task", "--offline", "dev:check-python-ty", fail=True, error="unselected")

    def test_concurrent_publication(self):
        self.include()
        root = self.runtime_path()
        shutil.rmtree(root)
        projects = []
        for i in range(4):
            project = self.project.parent / f"project-{i}"
            self.run_tool("git", "init", "-qb", "main", project)
            shutil.copyfile(self.project / "taskfile.yml", project / "taskfile.yml")
            projects.append(project)

        def publish(project):
            # Share only the runtime cache. Each Task process resolves its own Git include.
            cache = project.with_name(project.name + "-cache")
            env = {
                "DEVBASE_ORIGINAL_CACHE_HOME": self.env["XDG_CACHE_HOME"],
                "XDG_CACHE_HOME": str(cache),
                "TASK_REMOTE_CACHE_DIR": str(cache / "remote"),
            }
            self.run_tool("task", "-y", "dev:sync", cwd=project, env=env)
            self.run_tool("task", "--offline", "dev:check", cwd=project, env=env)
            assert not (project / ".devbase").exists()

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(publish, projects))
        lock = root.parent / f".{root.name}.lock"
        lock_info = lock.lstat()
        assert stat.S_ISREG(lock_info.st_mode)
        assert lock_info.st_nlink == 1
        if hasattr(os, "getuid"):
            assert lock_info.st_uid == os.getuid()
        assert not lock_info.st_mode & 0o077
        assert {path.name for path in root.parent.iterdir()} == {root.name, lock.name}
        self.run_tool("task", "--offline", "dev:check")

    def test_legacy_state_requires_explicit_migration_even_with_overwrite(self):
        self.write_root(components=("python.ruff",))
        legacy = self.project / ".devbase"
        legacy.mkdir()
        files = {
            "manifest.json": b'{"schema_version": 3}',
            "config.toml": b'[devbase]\nprofiles = ["docs"]\n',
            "devbase.py": b"open('executed', 'w').close()\n",
            "local": b"mine",
        }
        for name, content in files.items():
            (legacy / name).write_bytes(content)
        for args in (("dev:setup",), ("dev:sync", "--", "--resolve", "overwrite")):
            self.run_tool("task", "-y", *args, fail=True, error="legacy .devbase")
            assert {p.name: p.read_bytes() for p in legacy.iterdir()} == files
            assert not (self.project / "executed").exists()
            assert not (self.project / "ruff.toml").exists()

    def test_native_tombi_checks_on_first_commit(self):
        self.include(
            components=("docs.tombi",), exclude=("core.gates", "core.prek", "core.license")
        )
        self.run_tool("task", "--offline", "dev:check-docs-tombi-format")
        self.run_tool("git", "add", ".")
        self.run_tool("git", "commit", "-qm", "test: adopt DevBase")
