"""Isolated protocol and negative-control tests for scripts/diagnose.py."""

from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "diagnose.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("devbase_diagnose_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DIAGNOSE = _load_module()


class DiagnoseTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-diagnose-test-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.home = self.base / "home"
        self.xdg_cache = self.home / "cache"
        self.xdg_config = self.home / "config"
        self.xdg_data = self.home / "data"
        self.tmp = self.base / "tmp"
        for directory in (self.home, self.xdg_cache, self.xdg_config, self.xdg_data, self.tmp):
            directory.mkdir(parents=True)
        self.trap_bin = self.base / "trap-bin"
        self.trap_bin.mkdir()
        self.markers = self.base / "trap-markers"
        self.markers.mkdir()

    def _diagnostic_env(self, *, path: str | None = None) -> dict[str, str]:
        return {
            "HOME": str(self.home),
            "XDG_CACHE_HOME": str(self.xdg_cache),
            "XDG_CONFIG_HOME": str(self.xdg_config),
            "XDG_DATA_HOME": str(self.xdg_data),
            "TMPDIR": str(self.tmp),
            "PATH": str(self.trap_bin) if path is None else path,
            "PYTHONDONTWRITEBYTECODE": "1",
            "LANG": "C.UTF-8",
        }

    def _write_trap_tools(self, names: tuple[str, ...]) -> None:
        for name in names:
            script = self.trap_bin / name
            marker = self.markers / f"{name}.marker"
            script.write_text(
                f"#!{sys.executable}\n"
                "from pathlib import Path\n"
                "import sys\n"
                f"Path({str(marker)!r}).write_text(' '.join(sys.argv[1:]), encoding='utf-8')\n"
                "sys.exit(97)\n",
                encoding="utf-8",
            )
            script.chmod(0o755)

    def _remove_trap_tool(self, name: str) -> None:
        (self.trap_bin / name).unlink(missing_ok=True)
        (self.markers / f"{name}.marker").unlink(missing_ok=True)

    def _reset_trap_tools(self, names: tuple[str, ...]) -> None:
        for path in self.trap_bin.iterdir():
            if path.is_file():
                path.unlink()
        self._clear_markers()
        self._write_trap_tools(names)

    def _clear_markers(self) -> None:
        for path in self.markers.iterdir():
            if path.is_file():
                path.unlink()

    def _run_cli(
        self,
        args: list[str],
        *,
        env: dict[str, str] | None = None,
        timeout: int = 30,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-I", "-B", str(SCRIPT), *args],
            cwd=str(self.base),
            env=self._diagnostic_env() if env is None else env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=timeout,
            check=False,
        )

    def _json(self, result: subprocess.CompletedProcess[str]) -> dict:
        self.assertEqual(result.stderr, "", result.stderr)
        try:
            document = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            self.fail(f"stdout is not exactly one JSON document: {exc}: {result.stdout!r}")
        self.assertIsInstance(document, dict)
        return document

    def _assert_envelope(
        self, document: dict, *, status: str, complete: bool, request_id: str | None
    ) -> None:
        self.assertEqual(document["schema_version"], 1)
        self.assertEqual(document["operation"], "diagnose")
        self.assertEqual(document["producer"], "devbase-diagnose")
        self.assertEqual(
            document["capabilities"],
            ["diagnose.known-files", "diagnose.neighbor-compatibility"],
        )
        self.assertEqual(document["request_id"], request_id)
        self.assertEqual(document["scope"]["format"], "0.2.0")
        self.assertEqual(document["status"], status)
        self.assertIs(document["complete"], complete)
        self.assertEqual(list(document["data"]), ["required", "requested", "available", "checked"])
        self.assertEqual(
            list(document["data"]["required"]), ["files", "components", "tools", "checks"]
        )
        self.assertEqual(
            [item["name"] for item in document["data"]["checked"]],
            ["taskfile", "config", "manifest", "gates", "tools", "neighbor"],
        )

    def _git(self, project: Path, *args: str) -> str:
        env = os.environ.copy()
        env.update(
            {
                "HOME": str(self.home),
                "XDG_CACHE_HOME": str(self.xdg_cache),
                "XDG_CONFIG_HOME": str(self.xdg_config),
                "XDG_DATA_HOME": str(self.xdg_data),
                "TMPDIR": str(self.tmp),
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_AUTHOR_NAME": "Diagnose Test",
                "GIT_AUTHOR_EMAIL": "diagnose@example.invalid",
                "GIT_COMMITTER_NAME": "Diagnose Test",
                "GIT_COMMITTER_EMAIL": "diagnose@example.invalid",
            }
        )
        result = subprocess.run(
            ["git", "-C", str(project), *args],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def _init_git(self, project: Path) -> None:
        self._git(project, "init", "-q", "-b", "main")
        self._git(project, "config", "user.name", "Diagnose Test")
        self._git(project, "config", "user.email", "diagnose@example.invalid")

    def _valid_files(self, project: Path, *, components: tuple[str, ...] = ("go.fmt",)) -> None:
        project.mkdir(parents=True, exist_ok=True)
        devbase = project / ".devbase"
        devbase.mkdir(exist_ok=True)
        component_text = ", ".join(json.dumps(item) for item in components)
        excluded = ["core.lefthook"]
        if "core.license-policy" not in components:
            excluded.append("core.license-policy")
        (devbase / "config.toml").write_text(
            "[devbase]\n"
            'profiles = ["core"]\n'
            f"components = [{component_text}]\n"
            f"exclude_components = {json.dumps(excluded)}\n"
            'source = "."\n'
            "extensions = []\n",
            encoding="utf-8",
        )
        (devbase / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": 3,
                    "base_source": {
                        "url": "https://github.com/kisev/devbase.git",
                        "commit": "a" * 40,
                    },
                    "base_fingerprint": "b" * 64,
                    "base_revision": "a" * 40,
                    "profiles": ["core"],
                    "components": ["core.sync", "core.taskfile", *components],
                    "files": {},
                },
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        (devbase / "gates.toml").write_text(
            'required = ["dev:check-go-gofmt"]\n'
            'fast = ["dev:check-go-gofmt"]\n'
            'pre-push = ["dev:check-go-gofmt"]\n'
            'full = ["dev:check-go-gofmt"]\n'
            "\n"
            "[profile_checks]\n"
            '"go.gofmt" = "dev:check-go-gofmt"\n',
            encoding="utf-8",
        )
        (project / "taskfile.yml").write_text("version: '3'\n", encoding="utf-8")
        (project / "lefthook.yml").write_text("no_auto_install: true\n", encoding="utf-8")

    def _make_valid_project(self, name: str = "project") -> Path:
        project = self.base / name
        self._valid_files(project)
        self._init_git(project)
        return project

    def _make_component_project(self, name: str, components: tuple[str, ...]) -> Path:
        project = self.base / name
        self._valid_files(project, components=components)
        self._init_git(project)
        return project

    def _snapshot(self, *roots: Path) -> dict[str, tuple]:
        snapshot: dict[str, tuple] = {}

        def record(path: Path, key: str) -> None:
            info = path.lstat()
            mode = stat.S_IMODE(info.st_mode)
            if stat.S_ISLNK(info.st_mode):
                snapshot[key] = ("link", os.readlink(path))
            elif stat.S_ISDIR(info.st_mode):
                snapshot[key] = ("dir", mode, info.st_ino, info.st_mtime_ns)
            elif stat.S_ISREG(info.st_mode):
                snapshot[key] = (
                    "file",
                    path.read_bytes(),
                    mode,
                    info.st_ino,
                    info.st_nlink,
                    info.st_mtime_ns,
                )
            else:
                snapshot[key] = (
                    "special",
                    stat.S_IFMT(info.st_mode),
                    info.st_ino,
                    info.st_mtime_ns,
                )

        for root in roots:
            key = str(root.absolute())
            record(root, key)
            if not root.is_dir():
                continue
            for current, dirs, files in os.walk(root, followlinks=False):
                dirs.sort()
                files.sort()
                current_path = Path(current)
                for name in dirs:
                    path = current_path / name
                    record(path, str(path))
                for name in files:
                    path = current_path / name
                    record(path, str(path))
        return snapshot

    def test_valid_project_ok_contract_and_verbose_single_document(self) -> None:
        project = self._make_valid_project()
        self._write_trap_tools(("task", "gofmt", "go", "mise", "lefthook", "git"))
        result = self._run_cli(
            ["--project", str(project), "--request-id", "req-ok"], env=self._diagnostic_env()
        )
        document = self._json(result)
        self.assertEqual(result.returncode, 0)
        self._assert_envelope(document, status="ok", complete=True, request_id="req-ok")
        self.assertEqual(document["scope"]["project"], str(project.resolve()))
        self.assertEqual(document["data"]["requested"], {"project": str(project), "verbose": False})
        self.assertEqual(document["diagnostics"], [])
        self.assertIn("go.fmt", document["data"]["required"]["components"])
        self.assertEqual(document["data"]["required"]["tools"], ["gofmt", "task"])
        self.assertEqual(document["data"]["required"]["checks"], ["core.sync-check", "go.gofmt"])
        self.assertEqual(
            document["data"]["available"]["tools"],
            [{"name": "gofmt", "state": "found"}, {"name": "task", "state": "found"}],
        )
        self.assertTrue(
            all(item["state"] == "regular" for item in document["data"]["available"]["files"])
        )
        self.assertTrue(all(item["state"] == "passed" for item in document["data"]["checked"]))
        self.assertEqual(list(self.markers.iterdir()), [])

        before = self._snapshot(project, self.home, self.trap_bin, self.markers)
        verbose = self._run_cli(
            ["--project", str(project), "--request-id", "req-verbose", "--verbose"],
            env=self._diagnostic_env(),
        )
        verbose_doc = self._json(verbose)
        self.assertEqual(verbose.returncode, 0)
        self.assertTrue(verbose_doc["scope"]["verbose"])
        self.assertTrue(verbose_doc["data"]["requested"]["verbose"])
        self.assertEqual(verbose_doc["diagnostics"], [])
        self.assertEqual(before, self._snapshot(project, self.home, self.trap_bin, self.markers))

    def test_handled_invalid_requests_always_return_one_json_and_exit_two(self) -> None:
        project = self._make_valid_project()
        cases = (
            ([], "null", "arg:--project"),
            (["--project", str(project)], "null", "arg:--request-id"),
            (["--project", str(project), "--request-id", "bad\nid"], "null", "arg:--request-id"),
            (
                ["--project", str(project), "--request-id", "req-unknown", "--secret", "TOPSECRET"],
                "req-unknown",
                "arg:unknown",
            ),
            (
                [
                    "--project",
                    str(project),
                    "--request-id",
                    "one",
                    "--request-id",
                    "two",
                ],
                "null",
                "arg:--request-id",
            ),
            (
                ["--project", str(self.base / "missing"), "--request-id", "req-missing"],
                "req-missing",
                "arg:--project",
            ),
        )
        for args, request_id, fact in cases:
            with self.subTest(args=args):
                result = self._run_cli(args, env=self._diagnostic_env())
                document = self._json(result)
                self.assertEqual(result.returncode, 2)
                expected_id = None if request_id == "null" else request_id
                self._assert_envelope(
                    document, status="invalid_request", complete=False, request_id=expected_id
                )
                self.assertEqual(len(document["diagnostics"]), 1)
                diagnostic = document["diagnostics"][0]
                self.assertEqual(diagnostic["code"], "INVALID_REQUEST")
                self.assertEqual(diagnostic["phase"], "request")
                self.assertEqual(diagnostic["fact"], fact)
                self.assertFalse(diagnostic["safe_to_continue"]["allowed"])
                self.assertEqual(diagnostic["safe_to_continue"]["scope"], "none")
                self.assertTrue(
                    all(item["state"] == "skipped" for item in document["data"]["checked"])
                )
                self.assertNotIn("TOPSECRET", result.stdout)
                self.assertEqual(result.stderr, "")

    def test_invalid_utf8_arguments_return_safe_invalid_request_json(self) -> None:
        project = self._make_valid_project("utf8-project")
        self._write_trap_tools(("task", "gofmt"))
        bad_path = os.fsdecode(b"\xff")
        bad_result = self._run_cli(
            ["--request-id", "req-utf8", "--project", bad_path],
            env=self._diagnostic_env(),
        )
        bad_doc = self._json(bad_result)
        self.assertEqual(bad_result.returncode, 2)
        self.assertNotIn("\udcff", bad_result.stdout)
        self.assertNotIn("\ufffd", bad_result.stdout)
        self._assert_envelope(
            bad_doc, status="invalid_request", complete=False, request_id="req-utf8"
        )
        self.assertIsNone(bad_doc["scope"]["project"])
        self.assertIsNone(bad_doc["data"]["requested"]["project"])
        self.assertEqual(bad_doc["diagnostics"][0]["fact"], "arg:invalid_utf8")
        self.assertNotIn("Traceback", bad_result.stderr)
        self.assertEqual(bad_result.stderr, "")

        bad_id = os.fsdecode(b"req-\xff")
        id_result = self._run_cli(
            ["--project", str(project), "--request-id", bad_id],
            env=self._diagnostic_env(),
        )
        id_doc = self._json(id_result)
        self.assertEqual(id_result.returncode, 2)
        self._assert_envelope(id_doc, status="invalid_request", complete=False, request_id=None)
        self.assertEqual(id_doc["diagnostics"][0]["fact"], "arg:invalid_utf8")
        self.assertNotIn("\udcff", id_result.stdout)
        self.assertEqual(id_result.stderr, "")

    def test_compact_and_explicit_gates_use_catalog_checks_without_arbitrary_keys(self) -> None:
        project = self._make_valid_project("compact-gates")
        (project / ".devbase" / "gates.toml").write_text(
            'required = ["dev:check-go-gofmt"]\n\n'
            "[tier_end]\n"
            'fast = "dev:check-go-gofmt"\n'
            'pre-push = "dev:check-go-gofmt"\n',
            encoding="utf-8",
        )
        self._write_trap_tools(("task", "gofmt"))
        compact = self._run_cli(
            ["--project", str(project), "--request-id", "req-compact"],
            env=self._diagnostic_env(),
        )
        compact_doc = self._json(compact)
        self.assertEqual(compact.returncode, 0)
        self._assert_envelope(compact_doc, status="ok", complete=True, request_id="req-compact")
        self.assertEqual(compact_doc["data"]["required"]["checks"], ["core.sync-check", "go.gofmt"])
        self.assertEqual(compact_doc["data"]["checked"][3], {"name": "gates", "state": "passed"})

        explicit = project / ".devbase" / "gates.toml"
        explicit.write_text(
            'required = ["dev:check-go-gofmt"]\n'
            'fast = ["dev:check-go-gofmt"]\n'
            'pre-push = ["dev:check-go-gofmt"]\n'
            'full = ["dev:check-go-gofmt"]\n\n'
            "[profile_checks]\n"
            '"go.gofmt" = "dev:check-go-gofmt"\n'
            '"arbitrary.secret_key" = "dev:do-not-echo"\n',
            encoding="utf-8",
        )
        explicit_result = self._run_cli(
            ["--project", str(project), "--request-id", "req-explicit"],
            env=self._diagnostic_env(),
        )
        explicit_doc = self._json(explicit_result)
        self.assertEqual(explicit_result.returncode, 0)
        self._assert_envelope(explicit_doc, status="ok", complete=True, request_id="req-explicit")
        self.assertEqual(
            explicit_doc["data"]["required"]["checks"], ["core.sync-check", "go.gofmt"]
        )
        self.assertNotIn("arbitrary.secret_key", explicit_result.stdout)
        self.assertNotIn("dev:do-not-echo", explicit_result.stdout)

    def test_required_executables_follow_check_commands_not_tool_labels(self) -> None:
        cases = (
            ("core.license-policy", ("task",), (), ("task",)),
            ("security.vulnerabilities", ("task",), ("trivy",), ()),
            ("go.fmt", ("task", "go"), ("gofmt",), ()),
            (
                "go.fmt",
                ("task", "gofmt"),
                (),
                ("gofmt", "task"),
            ),
            ("python.pytest", ("task", "pytest"), ("uv",), ()),
            ("rust.rustfmt", ("task", "rustfmt"), ("cargo",), ()),
            ("rust.nextest", ("task", "cargo"), ("cargo-nextest",), ()),
            (
                "rust.nextest",
                ("task", "cargo", "cargo-nextest"),
                (),
                ("cargo", "cargo-nextest", "task"),
            ),
            ("rust.deny", ("task", "cargo"), ("cargo-deny",), ()),
            ("docs.markdownlint", ("task", "markdownlint"), ("markdownlint-cli2",), ()),
        )
        for index, (component, traps, missing, expected_tools) in enumerate(cases):
            with self.subTest(component=component, traps=traps):
                project = self._make_component_project(f"binary-case-{index}", (component,))
                self._reset_trap_tools(traps)
                result = self._run_cli(
                    ["--project", str(project), "--request-id", f"req-binary-{index}"],
                    env=self._diagnostic_env(),
                )
                document = self._json(result)
                if missing:
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(document["status"], "issues")
                    facts = {
                        item["fact"]
                        for item in document["diagnostics"]
                        if item["code"] == "TOOL_MISSING"
                    }
                    self.assertEqual(facts, {f"tool:{name}:missing" for name in missing})
                else:
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(document["status"], "ok")
                    self.assertEqual(document["data"]["required"]["tools"], list(expected_tools))
                self.assertEqual(list(self.markers.iterdir()), [])

    def test_git_pointer_hardlink_to_index_is_never_opened(self) -> None:
        project = self._make_valid_project("pointer-hardlink")
        (project / "seed.txt").write_text("seed\n", encoding="utf-8")
        self._git(project, "add", "seed.txt")
        self._git(project, "commit", "-qm", "seed")
        self._git(project, "update-index", "--split-index")
        index = project / ".git" / "index"
        evil = project / ".git" / "worktrees" / "evil"
        evil.mkdir(parents=True)
        pointer = evil / "gitdir"
        os.link(index, pointer)
        self.assertGreater(pointer.stat().st_nlink, 1)
        self._write_trap_tools(("task", "gofmt"))

        opened: list[str] = []
        active = [False]

        def audit_hook(event: str, args: tuple) -> None:
            if active[0] and event == "open":
                path = args[0]
                opened.append(
                    os.fsdecode(path) if isinstance(path, (bytes, os.PathLike)) else str(path)
                )

        sys.addaudithook(audit_hook)
        buffer = io.BytesIO()
        stream = io.TextIOWrapper(buffer, encoding="utf-8", write_through=True)
        active[0] = True
        try:
            with (
                patch.dict(os.environ, self._diagnostic_env(), clear=False),
                redirect_stdout(stream),
            ):
                rc = DIAGNOSE.main(["--project", str(project), "--request-id", "req-pointer"])
            stream.flush()
        finally:
            active[0] = False
        document = json.loads(buffer.getvalue().decode("utf-8"))
        self.assertEqual(rc, 1)
        self.assertEqual(document["status"], "unknown")
        self.assertFalse(document["complete"])
        self.assertIn("NEIGHBOR_UNKNOWN", {item["code"] for item in document["diagnostics"]})
        self.assertFalse(
            any(
                path.endswith("/.git/index") or path.endswith("/worktrees/evil/gitdir")
                for path in opened
            ),
            opened,
        )
        self.assertGreater(pointer.stat().st_nlink, 1)

    def test_four_simultaneous_causes_are_all_reported(self) -> None:
        project = self.base / "four-causes"
        self._valid_files(project)
        (project / "taskfile.yml").unlink()
        (project / ".devbase/manifest.json").write_text(
            '{"schema_version": 3, "base_', encoding="utf-8"
        )
        self._init_git(project)
        (project / "seed.txt").write_text("seed\n", encoding="utf-8")
        self._git(project, "add", "seed.txt")
        self._git(project, "commit", "-qm", "seed")
        nested = project / "nested"
        self._git(project, "worktree", "add", "-q", str(nested))
        worktrees = project / ".git" / "worktrees"
        entries = sorted(path for path in worktrees.iterdir() if path.is_dir())
        self.assertEqual(len(entries), 1)
        config = project / ".git" / "config"
        config.write_text(
            config.read_text(encoding="utf-8") + "\n[extensions]\n\tworktreeConfig = true\n",
            encoding="utf-8",
        )
        (entries[0] / "config.worktree").write_text(
            "[core]\n\thooksPath = local-hooks\n", encoding="utf-8"
        )
        self._remove_trap_tool("gofmt")
        self._write_trap_tools(("task", "go", "lefthook", "mise", "git"))

        result = self._run_cli(
            ["--project", str(project), "--request-id", "req-four"],
            env=self._diagnostic_env(),
        )
        document = self._json(result)
        self.assertEqual(result.returncode, 1)
        self._assert_envelope(document, status="issues", complete=True, request_id="req-four")
        codes = {item["code"] for item in document["diagnostics"]}
        self.assertTrue(
            {"TASKFILE_MISSING", "MANIFEST_INVALID", "TOOL_MISSING", "NEIGHBOR_INCOMPATIBLE"}
            <= codes,
            document["diagnostics"],
        )
        checked = {item["name"]: item["state"] for item in document["data"]["checked"]}
        self.assertEqual(checked["taskfile"], "failed")
        self.assertEqual(checked["manifest"], "failed")
        self.assertEqual(checked["tools"], "failed")
        self.assertEqual(checked["neighbor"], "failed")
        tool = next(item for item in document["diagnostics"] if item["code"] == "TOOL_MISSING")
        self.assertEqual(tool["fact"], "tool:gofmt:missing")
        neighbor = next(
            item for item in document["diagnostics"] if item["code"] == "NEIGHBOR_INCOMPATIBLE"
        )
        self.assertEqual(neighbor["fact"], "git:core.hooksPath")
        self.assertEqual(list(self.markers.iterdir()), [])

    def test_real_registered_nested_sibling_reciprocal_proof_and_byte_difference_unknown(
        self,
    ) -> None:
        project = self._make_valid_project("real-neighbor")
        (project / "seed.txt").write_text("seed\n", encoding="utf-8")
        self._git(project, "add", "seed.txt")
        self._git(project, "commit", "-qm", "seed")
        nested = project / "nested"
        self._git(project, "worktree", "add", "-q", str(nested))
        # Real registered nested worktree with no static conflict: bytes differ, but that is not proof.
        (nested / "taskfile.yml").write_text("version: '4'\n", encoding="utf-8")
        self._write_trap_tools(("task", "gofmt", "go", "mise", "lefthook", "git"))
        byte_diff = self._run_cli(
            ["--project", str(project), "--request-id", "req-bytes"],
            env=self._diagnostic_env(),
        )
        byte_doc = self._json(byte_diff)
        self.assertEqual(byte_diff.returncode, 1)
        self._assert_envelope(byte_doc, status="unknown", complete=False, request_id="req-bytes")
        codes = {item["code"] for item in byte_doc["diagnostics"]}
        self.assertIn("NEIGHBOR_UNKNOWN", codes)
        self.assertNotIn("NEIGHBOR_INCOMPATIBLE", codes)
        neighbor = next(
            item for item in byte_doc["diagnostics"] if item["code"] == "NEIGHBOR_UNKNOWN"
        )
        self.assertEqual(neighbor["class"], "unknown")
        self.assertTrue(any(item["state"] == "unknown" for item in byte_doc["data"]["checked"]))

        # [core "other"] hooksPath is core.other.hooksPath, not top-level core.hooksPath.
        config = project / ".git" / "config"
        original_config = config.read_text(encoding="utf-8")
        config.write_text(
            original_config + '\n[core "other"]\n\thooksPath = local-hooks\n',
            encoding="utf-8",
        )
        subsection = self._run_cli(
            ["--project", str(project), "--request-id", "req-subsection"],
            env=self._diagnostic_env(),
        )
        subsection_doc = self._json(subsection)
        self.assertEqual(subsection.returncode, 1)
        self._assert_envelope(
            subsection_doc, status="unknown", complete=False, request_id="req-subsection"
        )
        subsection_codes = {item["code"] for item in subsection_doc["diagnostics"]}
        self.assertNotIn("NEIGHBOR_INCOMPATIBLE", subsection_codes)
        self.assertIn("NEIGHBOR_UNKNOWN", subsection_codes)

        # A direct config proof on the real linked worktree is incompatible evidence.
        config.write_text(
            original_config + "\n[extensions]\n\tworktreeConfig = true\n",
            encoding="utf-8",
        )
        entries = sorted(
            path for path in (project / ".git" / "worktrees").iterdir() if path.is_dir()
        )
        self.assertEqual(len(entries), 1)
        (entries[0] / "config.worktree").write_text(
            "[core]\n\thooksPath = local-hooks\n", encoding="utf-8"
        )
        conflict = self._run_cli(
            ["--project", str(project), "--request-id", "req-conflict"],
            env=self._diagnostic_env(),
        )
        conflict_doc = self._json(conflict)
        self.assertEqual(conflict.returncode, 1)
        self._assert_envelope(
            conflict_doc, status="issues", complete=True, request_id="req-conflict"
        )
        conflict_codes = {item["code"] for item in conflict_doc["diagnostics"]}
        self.assertIn("NEIGHBOR_INCOMPATIBLE", conflict_codes)
        self.assertNotIn("NEIGHBOR_UNKNOWN", conflict_codes)

        # Reciprocity is required: a registration pointing at another inside-root gitdir is opaque.
        (nested / ".git").write_text(
            f"gitdir: {project / '.git' / 'worktrees' / 'other'}\n", encoding="utf-8"
        )
        reciprocal = self._run_cli(
            ["--project", str(project), "--request-id", "req-reciprocal"],
            env=self._diagnostic_env(),
        )
        reciprocal_doc = self._json(reciprocal)
        self.assertEqual(reciprocal.returncode, 1)
        self._assert_envelope(
            reciprocal_doc, status="unknown", complete=False, request_id="req-reciprocal"
        )
        reciprocal_codes = {item["code"] for item in reciprocal_doc["diagnostics"]}
        self.assertIn("NEIGHBOR_UNKNOWN", reciprocal_codes)
        self.assertNotIn("NEIGHBOR_INCOMPATIBLE", reciprocal_codes)

    def test_external_opaque_git_metadata_unknown_without_following(self) -> None:
        project = self._make_valid_project("external-neighbor")
        outside = self.base / "outside-repo"
        outside.mkdir()
        (outside / "config").write_text("secret = EXTERNAL_SECRET\n", encoding="utf-8")
        shutil.rmtree(project / ".git")
        (project / ".git").write_text(f"gitdir: {outside}\n", encoding="utf-8")
        self._write_trap_tools(("task", "gofmt", "go", "mise", "lefthook", "git"))
        result = self._run_cli(
            ["--project", str(project), "--request-id", "req-external"],
            env=self._diagnostic_env(),
        )
        document = self._json(result)
        self.assertEqual(result.returncode, 1)
        self._assert_envelope(document, status="unknown", complete=False, request_id="req-external")
        codes = {item["code"] for item in document["diagnostics"]}
        self.assertIn("NEIGHBOR_UNKNOWN", codes)
        self.assertNotIn("NEIGHBOR_INCOMPATIBLE", codes)
        self.assertNotIn("EXTERNAL_SECRET", result.stdout)
        self.assertNotIn("EXTERNAL_SECRET", result.stderr)
        self.assertEqual(
            (outside / "config").read_text(encoding="utf-8"), "secret = EXTERNAL_SECRET\n"
        )

        opaque = self._make_valid_project("opaque-neighbor")
        (opaque / ".git" / "config").write_text(
            "[include]\n\tpath = /tmp/secret-extra-config\n", encoding="utf-8"
        )
        opaque_result = self._run_cli(
            ["--project", str(opaque), "--request-id", "req-opaque"],
            env=self._diagnostic_env(),
        )
        opaque_doc = self._json(opaque_result)
        self.assertEqual(opaque_result.returncode, 1)
        self._assert_envelope(opaque_doc, status="unknown", complete=False, request_id="req-opaque")
        self.assertIn("NEIGHBOR_UNKNOWN", {item["code"] for item in opaque_doc["diagnostics"]})

        core_subsection = self._make_valid_project("core-subsection")
        config = core_subsection / ".git" / "config"
        config.write_text(
            config.read_text(encoding="utf-8") + '\n[core "other"]\n\thooksPath = local-hooks\n',
            encoding="utf-8",
        )
        subsection_result = self._run_cli(
            ["--project", str(core_subsection), "--request-id", "req-core-subsection"],
            env=self._diagnostic_env(),
        )
        subsection_doc = self._json(subsection_result)
        self.assertEqual(subsection_result.returncode, 1)
        self._assert_envelope(
            subsection_doc,
            status="unknown",
            complete=False,
            request_id="req-core-subsection",
        )
        subsection_codes = {item["code"] for item in subsection_doc["diagnostics"]}
        self.assertIn("NEIGHBOR_UNKNOWN", subsection_codes)
        self.assertNotIn("NEIGHBOR_INCOMPATIBLE", subsection_codes)

    def test_unsafe_paths_special_files_oversize_and_secret_redaction(self) -> None:
        project = self._make_valid_project("unsafe-paths")
        secret = "SUPER_SECRET_DO_NOT_PRINT"
        outside = self.base / "outside-secret"
        outside.mkdir()
        (outside / "config.toml").write_text(f'secret = "{secret}"\n', encoding="utf-8")
        (project / ".devbase" / "config.toml").unlink()
        (project / ".devbase" / "config.toml").symlink_to(outside / "config.toml")
        self._write_trap_tools(("task", "gofmt", "go"))
        result = self._run_cli(
            ["--project", str(project), "--request-id", "req-unsafe", "--verbose"],
            env=self._diagnostic_env(),
        )
        document = self._json(result)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(document["status"], "issues")
        self.assertFalse(document["complete"])
        self.assertIn("UNSAFE_PATH", {item["code"] for item in document["diagnostics"]})
        self.assertNotIn(secret, result.stdout)
        self.assertNotIn(secret, result.stderr)
        self.assertEqual((project / ".devbase" / "config.toml").is_symlink(), True)

        fifo_project = self._make_valid_project("fifo-project")
        fifo = fifo_project / ".devbase" / "config.toml"
        fifo.unlink()
        os.mkfifo(fifo)
        fifo_result = self._run_cli(
            ["--project", str(fifo_project), "--request-id", "req-fifo"],
            env=self._diagnostic_env(),
            timeout=10,
        )
        fifo_doc = self._json(fifo_result)
        self.assertEqual(fifo_result.returncode, 1)
        self.assertEqual(fifo_doc["status"], "issues")
        self.assertFalse(fifo_doc["complete"])
        self.assertIn("UNSAFE_PATH", {item["code"] for item in fifo_doc["diagnostics"]})
        self.assertEqual(stat.S_ISFIFO(fifo.lstat().st_mode), True)

        large_project = self._make_valid_project("large-project")
        (large_project / "taskfile.yml").write_bytes(b"x" * (1024 * 1024 + 1))
        large_result = self._run_cli(
            ["--project", str(large_project), "--request-id", "req-large"],
            env=self._diagnostic_env(),
        )
        large_doc = self._json(large_result)
        self.assertEqual(large_result.returncode, 1)
        self.assertIn("FILE_TOO_LARGE", {item["code"] for item in large_doc["diagnostics"]})
        self.assertNotIn(secret, large_result.stdout)
        self.assertNotIn(secret, large_result.stderr)

        bad_toml = self._make_valid_project("secret-toml")
        (bad_toml / ".devbase" / "config.toml").write_text(
            f'token = "{secret}"\n[devbase\n', encoding="utf-8"
        )
        bad_result = self._run_cli(
            ["--project", str(bad_toml), "--request-id", "req-secret", "--verbose"],
            env=self._diagnostic_env(),
        )
        bad_doc = self._json(bad_result)
        self.assertEqual(bad_result.returncode, 1)
        self.assertIn("CONFIG_INVALID", {item["code"] for item in bad_doc["diagnostics"]})
        self.assertNotIn(secret, bad_result.stdout)
        self.assertNotIn(secret, bad_result.stderr)
        self.assertTrue(all("detail" in item for item in bad_doc["diagnostics"]))

    def test_real_negative_controls_write_network_execution_and_split_index(self) -> None:
        project = self._make_valid_project("negative-controls")
        (project / "seed.txt").write_text("seed\n", encoding="utf-8")
        self._git(project, "add", "seed.txt")
        self._git(project, "commit", "-qm", "seed")
        self._git(project, "update-index", "--split-index")
        shared = list((project / ".git").glob("sharedindex.*"))
        self.assertTrue(shared, "Git must create a real split-index base")
        self._write_trap_tools(("task", "gofmt", "go", "mise", "lefthook", "git"))

        # Self-test controls: traps and snapshots really notice mutations.
        self._clear_markers()
        trap_run = subprocess.run(
            [str(self.trap_bin / "task")],
            env=self._diagnostic_env(),
            capture_output=True,
            check=False,
        )
        self.assertEqual(trap_run.returncode, 97)
        self.assertTrue((self.markers / "task.marker").is_file())
        self._clear_markers()
        control_file = self.base / "snapshot-control.txt"
        control_file.write_text("before\n", encoding="utf-8")
        before_control = self._snapshot(control_file)
        control_file.write_text("after\n", encoding="utf-8")
        self.assertNotEqual(before_control, self._snapshot(control_file))

        before = self._snapshot(project, self.home, self.trap_bin, self.markers)
        result = self._run_cli(
            ["--project", str(project), "--request-id", "req-negative"],
            env=self._diagnostic_env(),
        )
        document = self._json(result)
        self.assertEqual(result.returncode, 0)
        self._assert_envelope(document, status="ok", complete=True, request_id="req-negative")
        self.assertEqual(list(self.markers.iterdir()), [])
        self.assertEqual(before, self._snapshot(project, self.home, self.trap_bin, self.markers))
        self.assertTrue(all(path.exists() for path in shared))

        # In-process audit hook self-test and diagnostic run: no write, socket, subprocess or index open.
        violations: list[tuple[str, str]] = []
        active = [False]

        def audit_hook(event: str, args: tuple) -> None:
            if not active[0]:
                return
            if event == "open":
                path, mode, flags = args
                path_text = (
                    os.fsdecode(path) if isinstance(path, (str, bytes, os.PathLike)) else str(path)
                )
                if "/.git/index" in path_text or "/.git/sharedindex." in path_text:
                    violations.append((event, "index"))
                    raise RuntimeError("index access blocked")
                write_mode = isinstance(mode, str) and any(char in mode for char in "wax+")
                write_flags = isinstance(flags, int) and bool(
                    flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
                )
                if write_mode or write_flags:
                    violations.append((event, "write"))
                    raise RuntimeError("write blocked")
            elif event.startswith("socket."):
                violations.append((event, "network"))
                raise RuntimeError("network blocked")
            elif event in {
                "subprocess.Popen",
                "os.system",
                "os.exec",
                "os.spawn",
                "os.posix_spawn",
                "os.fork",
                "pty.spawn",
            }:
                violations.append((event, "execution"))
                raise RuntimeError("execution blocked")
            elif event in {
                "os.mkdir",
                "os.rmdir",
                "os.remove",
                "os.rename",
                "os.link",
                "os.symlink",
                "os.truncate",
                "os.chmod",
                "os.chown",
                "os.utime",
            }:
                violations.append((event, "mutation"))
                raise RuntimeError("mutation blocked")

        sys.addaudithook(audit_hook)
        active[0] = True
        try:
            with self.assertRaises(RuntimeError):
                (self.markers / "audit-write.marker").write_text("x", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                socket.socket()
            with self.assertRaises(RuntimeError):
                subprocess.run([str(self.trap_bin / "task")], check=False)
            with self.assertRaises(RuntimeError):
                (project / ".git" / "index").read_bytes()
        finally:
            active[0] = False
        self.assertTrue(
            any(kind == "write" for _, kind in violations)
            and any(kind == "network" for _, kind in violations)
            and any(kind == "execution" for _, kind in violations)
            and any(kind == "index" for _, kind in violations)
        )
        self.assertFalse((self.markers / "audit-write.marker").exists())

        violations.clear()
        buffer = io.BytesIO()
        stream = io.TextIOWrapper(buffer, encoding="utf-8", write_through=True)
        before_inproc = self._snapshot(project, self.home, self.trap_bin, self.markers)
        active[0] = True
        try:
            with (
                patch.dict(os.environ, self._diagnostic_env(), clear=False),
                redirect_stdout(stream),
            ):
                rc = DIAGNOSE.main(["--project", str(project), "--request-id", "req-audit"])
            stream.flush()
        finally:
            active[0] = False
        inproc_doc = json.loads(buffer.getvalue().decode("utf-8"))
        self.assertEqual(rc, 0)
        self._assert_envelope(inproc_doc, status="ok", complete=True, request_id="req-audit")
        self.assertEqual(violations, [])
        self.assertEqual(
            before_inproc, self._snapshot(project, self.home, self.trap_bin, self.markers)
        )
        self.assertEqual(list(self.markers.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
