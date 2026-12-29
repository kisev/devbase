"""Offline tests for the expanded Python stack (uv and pytest components)."""

from __future__ import annotations

import hashlib
import importlib.util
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
from typing import TypedDict

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"


def _load_devbase_module():
    spec = importlib.util.spec_from_file_location("devbase_python_stack_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DEVBASE = _load_devbase_module()

PYTHON_COMPONENTS = ("python.ruff", "python.ty", "python.uv", "python.pytest")
EXPECTED_PYTHON_CHECKS = {
    "ruff-check": ("python.ruff", "ruff", "ruff check .", ("fast", "full")),
    "ruff-format": ("python.ruff", "ruff", "ruff format --check .", ("fast", "full")),
    "ty": ("python.ty", "ty", "ty check .", ("fast", "full")),
    "uv-lock": ("python.uv", "uv", "uv lock --check", ("fast", "full")),
    "pytest": ("python.pytest", "pytest", "uv run pytest", ("pre-push", "full")),
}
FORBIDDEN_HOOK_WORDS = re.compile(
    r"\b(llm|ocr|openai|anthropic|claude|gpt|genai|generative|tesseract|curl|wget|http|https|ssh|scp)\b",
    re.IGNORECASE,
)
TASKFILE = """version: '3'

includes:
  devbase:
    taskfile: '{{.DEVBASE_TASKFILE | default "https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main"}}'
    flatten: true
"""
ROOT_LEFTHOOK = """no_auto_install: true
remotes:
  - git_url: https://github.com/kisev/devbase.git
    ref: main
    configs: [remote/lefthook.yml]

pre-commit:
  jobs:
    - name: devbase-guard
      run: task --offline dev:hook-check
"""


def load_checks(profile: str) -> list[dict]:
    data = tomllib.loads((REPO / "stacks" / profile / "checks.toml").read_text(encoding="utf-8"))
    return list(data["checks"])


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


def write_gates_raw(
    project: Path,
    required: list[str],
    fast: list[str],
    prepush: list[str],
    full: list[str],
    mapping: dict[str, str],
) -> None:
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


def write_gates_from_profiles(project: Path, profiles: list[str]) -> dict[str, str]:
    entries: dict[str, tuple[str, list[str]]] = {}
    for profile in profiles:
        for check in load_checks(profile):
            key = f"{profile}.{check['id']}"
            entries[key] = (f"dev:check-{profile}-{check['id']}", list(check["tiers"]))
    mapping = {key: task for key, (task, _tiers) in entries.items()}
    required = sorted(set(mapping.values()))
    fast = sorted({task for task, tiers in entries.values() if "fast" in tiers})
    prepush = sorted(
        {task for task, tiers in entries.values() if "fast" in tiers or "pre-push" in tiers}
    )
    full = sorted({task for task, tiers in entries.values() if "full" in tiers})
    write_gates_raw(project, required, fast, prepush, full, mapping)
    return mapping


class PythonStackTests(unittest.TestCase):
    def _offline_env(self) -> dict[str, str]:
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
        env["NO_PROXY"] = "localhost,127.0.0.1"
        env["no_proxy"] = "localhost,127.0.0.1"
        for key in ("DEVBASE_HOME", "CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
            env.pop(key, None)
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        cache = Path(tempfile.mkdtemp(prefix="devbase-python-cache-"))
        self.addCleanup(shutil.rmtree, cache, ignore_errors=True)
        env["XDG_CACHE_HOME"] = str(cache)
        return env

    def _assert_ok(self, result: subprocess.CompletedProcess[str], context: str) -> None:
        self.assertEqual(
            result.returncode,
            0,
            f"{context} failed with exit {result.returncode}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )

    def _write_config(
        self,
        project: Path,
        profiles: list[str],
        *,
        components: list[str] | None = None,
        exclude_components: list[str] | None = None,
        source: Path = REPO,
    ) -> None:
        (project / ".devbase").mkdir(parents=True, exist_ok=True)
        config = "\n".join(
            [
                "[devbase]",
                f"profiles = {json.dumps(profiles)}",
                f"components = {json.dumps(list(components or []))}",
                f"exclude_components = {json.dumps(list(exclude_components or []))}",
                f"source = {json.dumps(str(source))}",
                "extensions = []",
                "",
                "[license]",
                'copyright_holder = "DevBase Stack Test"',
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

    def _run_cli(
        self, command: str, project: Path, env: dict[str, str], *extra: str
    ) -> subprocess.CompletedProcess[str]:
        if command == "sync" and "--remote" not in extra:
            extra = (*extra, "--remote")
        if (
            command in ("sync", "setup")
            and "--remote" in extra
            and "--expected-commit" not in extra
        ):
            source = None
            if "--devbase" in extra:
                source = Path(extra[extra.index("--devbase") + 1])
            else:
                cfg = project / ".devbase/config.toml"
                if cfg.is_file():
                    import tomllib

                    source = Path(
                        tomllib.loads(cfg.read_text(encoding="utf-8"))["devbase"]["source"]
                    )
            if source is None:
                source = REPO
            commit = subprocess.check_output(
                ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
            ).strip()
            digest = hashlib.sha256((source / "remote/taskfile.yml").read_bytes()).hexdigest()
            extra = (*extra, "--expected-commit", commit, "--expected-include-sha256", digest)
        return run_command(
            [sys.executable, str(SCRIPT), command, "--project", str(project), *extra],
            cwd=project,
            env=env,
        )

    def _run_check(
        self, task_name: str, project: Path, env: dict[str, str]
    ) -> subprocess.CompletedProcess[str]:
        runtime = self._runtime_dir(project, env)
        return run_command(
            [
                sys.executable,
                "-I",
                "-B",
                str(runtime / "scripts" / "devbase.py"),
                "run-check",
                task_name,
                "--project",
                str(project),
                "--devbase",
                str(runtime),
            ],
            cwd=project,
            env=env,
        )

    def _manifest(self, project: Path) -> dict:
        return json.loads((project / ".devbase" / "manifest.json").read_text(encoding="utf-8"))

    def _runtime_dir(self, project: Path, env: dict[str, str]) -> Path:
        manifest = self._manifest(project)
        self.assertEqual(manifest["schema_version"], 3)
        self.assertRegex(manifest["runtime_sha256"], r"^[0-9a-f]{64}$")
        runtime = (
            Path(env["XDG_CACHE_HOME"])
            / "devbase"
            / manifest["base_source"]["commit"]
            / manifest["runtime_sha256"]
        )
        self.assertTrue(runtime.is_dir(), f"missing verified runtime cache {runtime}")
        return runtime

    def _make_fake_tools(
        self, directory: Path, names: tuple[str, ...], log: Path, *, exit_code: int = 0
    ) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            tool = directory / name
            tool.write_text(
                "#!/bin/sh\n"
                f"printf '%s\\n' \"{name} $*\" >> {json.dumps(str(log))}\n"
                f"exit {exit_code}\n",
                encoding="utf-8",
            )
            tool.chmod(0o755)

    def _assert_thin_devbase(self, project: Path) -> None:
        entries = sorted(
            path.relative_to(project / ".devbase").as_posix()
            for path in (project / ".devbase").rglob("*")
            if path.is_file()
        )
        self.assertNotIn("devbase.py", entries)
        self.assertNotIn("taskfile.yml", entries)
        self.assertNotIn("lefthook.yml", entries)
        self.assertFalse((project / ".devbase" / "packs").exists())
        self.assertLessEqual(set(entries), {"config.toml", "gates.toml", "manifest.json"})

    def _snapshot(self, project: Path) -> dict[str, bytes]:
        ignored = {".devbase/config.toml", ".devbase/manifest.json"}
        return {
            path.relative_to(project).as_posix(): path.read_bytes()
            for path in project.rglob("*")
            if path.is_file() and path.relative_to(project).as_posix() not in ignored
        }

    def test_checks_contract_includes_ruff_ty_uv_and_pytest(self) -> None:
        data = tomllib.loads(
            (REPO / "stacks" / "python" / "checks.toml").read_text(encoding="utf-8")
        )
        actual = {
            check["id"]: (
                check["component"],
                check["tool"],
                check["command"],
                tuple(check["tiers"]),
            )
            for check in data["checks"]
        }
        self.assertEqual(actual, EXPECTED_PYTHON_CHECKS)
        self.assertEqual(
            {check["component"] for check in data["checks"]},
            set(PYTHON_COMPONENTS),
        )
        for check in data["checks"]:
            self.assertTrue(check["description"].strip())
        self.assertFalse((REPO / "stacks" / "python" / "profile.toml").exists())
        self.assertFalse((REPO / "stacks" / "python" / "components").exists())

    def test_uv_hook_snippet_scope_and_pytest_has_no_hook(self) -> None:
        hook_path = REPO / "templates" / "hooks" / "python.uv.yml"
        self.assertTrue(hook_path.is_file(), "missing python.uv hook snippet")
        text = hook_path.read_text(encoding="utf-8")
        self.assertIsNone(FORBIDDEN_HOOK_WORDS.search(text))
        self.assertNotIn("@@", text)
        self.assertNotRegex(text, r"(?m)^\s*(extends|remotes?|includes?):")
        self.assertIn("- name: uv-lock", text)
        self.assertIn('glob: "{pyproject.toml,uv.lock}"', text)
        self.assertIn("run: uv lock --check", text)
        self.assertNotIn("{staged_files}", text)
        self.assertFalse(
            (REPO / "templates" / "hooks" / "python.pytest.yml").exists(),
            "pytest must stay tier-only without a hook snippet",
        )

    def test_tool_pins_and_backends_are_consistent(self) -> None:
        canonical = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
        mise = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        canonical_tools = canonical["tools"]
        mise_tools = mise["tools"]
        profile_tools = canonical["profile_tools"]["python"]
        self.assertEqual(profile_tools, ["ruff", "ty", "uv", "pipx:pytest"])
        for tool in profile_tools:
            with self.subTest(tool=tool):
                self.assertIn(tool, canonical_tools)
                self.assertIn(tool, mise_tools)
                self.assertEqual(canonical_tools[tool], mise_tools[tool])
        self.assertEqual(canonical_tools["uv"], "0.14.0")
        self.assertEqual(mise_tools["uv"], "0.14.0")
        self.assertEqual(canonical_tools["pipx:pytest"], "9.2.0")
        self.assertEqual(mise_tools["pipx:pytest"], "9.2.0")
        self.assertIn(":", "pipx:pytest")
        self.assertTrue("pipx:pytest".startswith("pipx:"))
        self.assertEqual(canonical_tools["ruff"], "0.17.8")
        self.assertEqual(canonical_tools["ty"], "1.5.0")

    def test_readme_documents_guidance_selection_and_pytest_tiers(self) -> None:
        text = (REPO / "stacks" / "python" / "README.md").read_text(encoding="utf-8")
        for needle in (
            "python.ruff",
            "python.ty",
            "python.uv",
            "python.pytest",
            'components = ["python.uv"]',
            'exclude_components = ["python.pytest"]',
            "uv lock --check",
            "uv run pytest",
            "`fast`",
            "`pre-push`",
            'uv = "0.14.0"',
            '"pipx:pytest" = "9.2.0"',
            "ruff",
            "ty",
            "pytest",
            "no hook",
            "Rejected higher-sprawl alternatives",
            "avoid duplicate environment/lockfile managers",
            "Poetry",
            "Conda",
            "pip-tools",
            "Black",
            "isort",
            "Flake8",
            "Pylint",
            "mypy",
            "pyright",
            "second test runner",
            "third-party runtime dependencies",
            "argparse",
            "unittest",
            "`uv`/`ruff`/`ty`/`pytest`",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        self.assertNotIn("stacks/python/components", text)
        self.assertNotIn("profile.toml", text)
        self.assertNotIn("spdx", text)

    def test_stack_docs_document_rejected_python_alternatives(self) -> None:
        en = (REPO / "docs" / "en" / "reference" / "stacks.md").read_text(encoding="utf-8")
        ru = (REPO / "docs" / "ru" / "reference" / "stacks.md").read_text(encoding="utf-8")
        for text in (en, ru):
            for needle in (
                "Poetry",
                "Conda",
                "pip-tools",
                "Black",
                "isort",
                "Flake8",
                "Pylint",
                "mypy",
                "pyright",
                "`uv`/`ruff`/`ty`/`pytest`",
                "argparse",
                "unittest",
            ):
                with self.subTest(needle=needle, locale=("en" if text is en else "ru")):
                    self.assertIn(needle, text)
        self.assertIn("Rejected higher-sprawl alternatives", en)
        self.assertIn("avoid third-party", en)
        self.assertIn("second test runner", en)
        self.assertIn("Отклонённые альтернативы", ru)
        self.assertIn("сторонних runtime-зависимостей", ru)
        self.assertIn("второй test runner", ru)

    def test_python_preset_is_equivalent_to_its_components(self) -> None:
        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            preset = root / "preset"
            explicit = root / "explicit"
            self._write_config(preset, ["core", "python"])
            self._write_config(
                explicit,
                ["core"],
                components=list(reversed(PYTHON_COMPONENTS)),
            )

            for name, project in (("preset", preset), ("explicit", explicit)):
                result = self._run_cli("sync", project, env)
                self._assert_ok(result, f"{name} sync")

            self.assertEqual(self._snapshot(preset), self._snapshot(explicit))
            preset_manifest = self._manifest(preset)
            explicit_manifest = self._manifest(explicit)
            self.assertEqual(preset_manifest["profiles"], ["core", "python"])
            self.assertEqual(explicit_manifest["profiles"], ["core"])
            self.assertEqual(preset_manifest["components"], explicit_manifest["components"])
            self.assertEqual(preset_manifest["files"], explicit_manifest["files"])
            self.assertEqual(
                preset_manifest["base_fingerprint"],
                explicit_manifest["base_fingerprint"],
            )
            self.assertEqual(preset_manifest["runtime_sha256"], explicit_manifest["runtime_sha256"])
            self.assertEqual(preset_manifest["check_keys"], explicit_manifest["check_keys"])
            self.assertEqual(preset_manifest["base_source"], explicit_manifest["base_source"])
            for manifest in (preset_manifest, explicit_manifest):
                for absent in (
                    ".devbase/devbase.py",
                    ".devbase/taskfile.yml",
                    ".devbase/lefthook.yml",
                    ".devbase/packs/licenses/license_policy.py",
                    ".devbase/packs/licenses/license-policy.toml",
                ):
                    self.assertNotIn(absent, manifest["files"])
            for project in (preset, explicit):
                self._assert_thin_devbase(project)
                runtime = self._runtime_dir(project, env)
                for runtime_input in (
                    "scripts/devbase.py",
                    "scripts/devbase_hooks.py",
                    "remote/taskfile.yml",
                    "remote/lefthook.yml",
                    "stacks/python/checks.toml",
                    "templates/hooks/python.uv.yml",
                    "packs/licenses/license_policy.py",
                ):
                    self.assertTrue((runtime / runtime_input).is_file(), runtime_input)
                self.assertFalse((runtime / "packs/licenses/license-policy.toml").exists())
            python_components = [
                component
                for component in preset_manifest["components"]
                if component.startswith("python.")
            ]
            self.assertEqual(python_components, list(PYTHON_COMPONENTS))

    def test_generated_tasks_hook_and_gate_mapping(self) -> None:
        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            self._write_config(project, ["core", "python"])
            sync = self._run_cli("sync", project, env)
            self._assert_ok(sync, "python preset sync")
            self._assert_thin_devbase(project)

            manifest = self._manifest(project)
            runtime = self._runtime_dir(project, env)
            self.assertIsInstance(manifest.get("config_fingerprint"), str)
            expected_keys = {f"python.{check_id}" for check_id in EXPECTED_PYTHON_CHECKS}
            self.assertTrue(expected_keys.issubset(set(manifest["check_keys"])))

            fake_bin = root / "bin"
            log = root / "tool-invocations.log"
            self._make_fake_tools(fake_bin, ("ruff", "ty", "uv"), log)
            check_env = env.copy()
            check_env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
            for check_id, (_component, _tool, command, _tiers) in EXPECTED_PYTHON_CHECKS.items():
                task_name = f"dev:check-python-{check_id}"
                with self.subTest(check=task_name):
                    log.unlink(missing_ok=True)
                    result = self._run_check(task_name, project, check_env)
                    self._assert_ok(result, f"{task_name} runtime dispatch")
                    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
                    self.assertIn(command, lines)

            before = log.read_text(encoding="utf-8") if log.exists() else ""
            unknown = self._run_check("dev:check-python-missing", project, check_env)
            self.assertNotEqual(unknown.returncode, 0)
            self.assertIn("dev:check-python-missing", unknown.stdout + unknown.stderr)
            after = log.read_text(encoding="utf-8") if log.exists() else ""
            self.assertEqual(after, before)

            rendered = DEVBASE.render_hooks(runtime, manifest["components"])
            self.assertIn("name: uv-lock", rendered)
            self.assertIn("run: uv lock --check", rendered)
            self.assertIn("pyproject.toml", rendered)
            self.assertIn("uv.lock", rendered)
            self.assertIn("name: ruff-check", rendered)
            self.assertIn("name: ruff-format", rendered)
            self.assertNotIn("pytest", rendered.lower())
            self.assertNotIn("@@", rendered)
            self.assertNotIn("http://", rendered)
            self.assertNotIn("https://", rendered)

            mapping = write_gates_from_profiles(project, ["core", "python"])
            self.assertIn("python.uv-lock", mapping)
            self.assertEqual(mapping["python.uv-lock"], "dev:check-python-uv-lock")
            self.assertEqual(mapping["python.pytest"], "dev:check-python-pytest")
            gates_data = tomllib.loads(
                (project / ".devbase" / "gates.toml").read_text(encoding="utf-8")
            )
            self.assertIn("dev:check-python-uv-lock", gates_data["fast"])
            self.assertIn("dev:check-python-uv-lock", gates_data["full"])
            self.assertNotIn("dev:check-python-pytest", gates_data["fast"])
            self.assertIn("dev:check-python-pytest", gates_data["pre-push"])
            self.assertIn("dev:check-python-pytest", gates_data["full"])

            gates = self._run_cli("gates", project, env)
            self._assert_ok(gates, "python gates validation")
            self.assertEqual(gates.stdout.strip(), "ok")
            check = self._run_cli("check", project, env)
            self._assert_ok(check, "python preset check with gates")
            self.assertIn("OK", check.stdout)
            self._assert_thin_devbase(project)

            missing_mapping = {
                key: value for key, value in mapping.items() if key != "python.pytest"
            }
            write_gates_raw(
                project,
                gates_data["required"],
                gates_data["fast"],
                gates_data["pre-push"],
                gates_data["full"],
                missing_mapping,
            )
            missing = self._run_cli("gates", project, env)
            self.assertNotEqual(missing.returncode, 0)
            output = missing.stdout + missing.stderr
            self.assertIn("python.pytest", output)
            self.assertIn("not mapped", output)

            for key in ("python.uv-lock", "python.pytest"):
                with self.subTest(missing_full=key):
                    task_name = mapping[key]
                    write_gates_raw(
                        project,
                        gates_data["required"],
                        gates_data["fast"],
                        gates_data["pre-push"],
                        [task for task in gates_data["full"] if task != task_name],
                        mapping,
                    )
                    not_full = self._run_cli("gates", project, env)
                    self.assertNotEqual(not_full.returncode, 0)
                    output = not_full.stdout + not_full.stderr
                    self.assertIn(key, output)
                    self.assertIn("missing from full tier", output)

    def test_component_selection_and_exclusion(self) -> None:
        env = self._offline_env()

        class SelectionCase(TypedDict):
            name: str
            profiles: list[str]
            components: list[str]
            exclude_components: list[str]
            selected: list[str]
            present_tasks: tuple[str, ...]
            absent_tasks: tuple[str, ...]
            present_hooks: tuple[str, ...]
            absent_hooks: tuple[str, ...]
            artifacts: bool

        cases: tuple[SelectionCase, ...] = (
            {
                "name": "only-uv",
                "profiles": ["core"],
                "components": ["python.uv"],
                "exclude_components": [],
                "selected": ["python.uv"],
                "present_tasks": ("dev:check-python-uv-lock",),
                "absent_tasks": (
                    "dev:check-python-ruff-check",
                    "dev:check-python-ruff-format",
                    "dev:check-python-ty",
                    "dev:check-python-pytest",
                ),
                "present_hooks": ("name: uv-lock",),
                "absent_hooks": ("name: ruff-check", "name: ruff-format", "pytest"),
                "artifacts": False,
            },
            {
                "name": "exclude-pytest",
                "profiles": ["core", "python"],
                "components": [],
                "exclude_components": ["python.pytest"],
                "selected": ["python.ruff", "python.ty", "python.uv"],
                "present_tasks": (
                    "dev:check-python-ruff-check",
                    "dev:check-python-ruff-format",
                    "dev:check-python-ty",
                    "dev:check-python-uv-lock",
                ),
                "absent_tasks": ("dev:check-python-pytest",),
                "present_hooks": ("name: uv-lock", "name: ruff-check", "name: ruff-format"),
                "absent_hooks": ("pytest",),
                "artifacts": True,
            },
            {
                "name": "exclude-uv",
                "profiles": ["core", "python"],
                "components": [],
                "exclude_components": ["python.uv"],
                "selected": ["python.ruff", "python.ty", "python.pytest"],
                "present_tasks": (
                    "dev:check-python-ruff-check",
                    "dev:check-python-ruff-format",
                    "dev:check-python-ty",
                    "dev:check-python-pytest",
                ),
                "absent_tasks": ("dev:check-python-uv-lock",),
                "present_hooks": ("name: ruff-check", "name: ruff-format"),
                "absent_hooks": ("name: uv-lock", "pytest"),
                "artifacts": True,
            },
            {
                "name": "only-pytest",
                "profiles": ["core"],
                "components": ["python.pytest"],
                "exclude_components": [],
                "selected": ["python.pytest"],
                "present_tasks": ("dev:check-python-pytest",),
                "absent_tasks": (
                    "dev:check-python-ruff-check",
                    "dev:check-python-ruff-format",
                    "dev:check-python-ty",
                    "dev:check-python-uv-lock",
                ),
                "present_hooks": (),
                "absent_hooks": ("name: uv-lock", "name: ruff-check", "pytest"),
                "artifacts": False,
            },
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for case in cases:
                with self.subTest(case=case["name"]):
                    project = root / case["name"]
                    self._write_config(
                        project,
                        case["profiles"],
                        components=case["components"],
                        exclude_components=case["exclude_components"],
                    )
                    sync = self._run_cli("sync", project, env)
                    self._assert_ok(sync, f"{case['name']} sync")
                    self._assert_thin_devbase(project)
                    manifest = self._manifest(project)
                    runtime = self._runtime_dir(project, env)

                    check_keys = set(manifest["check_keys"])
                    for task_name in case["present_tasks"]:
                        rest = task_name.removeprefix("dev:check-")
                        profile, check_id = rest.split("-", 1)
                        self.assertIn(f"{profile}.{check_id}", check_keys)
                    for task_name in case["absent_tasks"]:
                        rest = task_name.removeprefix("dev:check-")
                        profile, check_id = rest.split("-", 1)
                        self.assertNotIn(f"{profile}.{check_id}", check_keys)

                    rendered = DEVBASE.render_hooks(runtime, manifest["components"])
                    for marker in case["present_hooks"]:
                        self.assertIn(marker, rendered)
                    for marker in case["absent_hooks"]:
                        self.assertNotIn(marker, rendered.lower())

                    if case["artifacts"]:
                        self.assertTrue((project / "ruff.toml").is_file())
                        self.assertTrue((project / "ty.toml").is_file())
                    else:
                        self.assertFalse((project / "ruff.toml").exists())
                        self.assertFalse((project / "ty.toml").exists())

                    python_components = [
                        component
                        for component in manifest["components"]
                        if component.startswith("python.")
                    ]
                    self.assertEqual(python_components, case["selected"])

    def test_existing_ruff_and_ty_regression(self) -> None:
        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self._write_config(project, ["core", "python"])
            sync = self._run_cli("sync", project, env)
            self._assert_ok(sync, "python preset sync")

            ruff = tomllib.loads((project / "ruff.toml").read_text(encoding="utf-8"))
            self.assertEqual(ruff["target-version"], "py312")
            self.assertEqual(ruff["line-length"], 100)
            self.assertEqual(ruff["extend-exclude"], [])
            ty = tomllib.loads((project / "ty.toml").read_text(encoding="utf-8"))
            self.assertEqual(ty["environment"]["python-version"], "3.12")
            self.assertEqual(
                ty["src"]["exclude"],
                ["build", "dist", ".venv", "vendor", ".devbase"],
            )

            self._assert_thin_devbase(project)
            manifest = self._manifest(project)
            runtime = self._runtime_dir(project, env)

            fake_bin = project.parent / "bin"
            log = project.parent / "tool-invocations.log"
            self._make_fake_tools(fake_bin, ("ruff", "ty"), log)
            check_env = env.copy()
            check_env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
            for check_id in ("ruff-check", "ruff-format", "ty"):
                _component, _tool, command, _tiers = EXPECTED_PYTHON_CHECKS[check_id]
                task_name = f"dev:check-python-{check_id}"
                with self.subTest(check=task_name):
                    log.unlink(missing_ok=True)
                    result = self._run_check(task_name, project, check_env)
                    self._assert_ok(result, f"{task_name} runtime dispatch")
                    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
                    self.assertIn(command, lines)
            rendered = DEVBASE.render_hooks(runtime, manifest["components"])
            self.assertIn("ruff check --force-exclude {staged_files}", rendered)
            self.assertIn("ruff format --check --force-exclude {staged_files}", rendered)
            self.assertNotIn("name: ty", rendered)

    def test_isolated_offline_fixture_sync_and_check(self) -> None:
        self.assertTrue(SCRIPT.is_file())
        task_binary = shutil.which("task")
        self.assertIsNotNone(task_binary, "task must be installed for the offline fixture")
        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self._write_config(project, ["core", "python"])
            pyproject = (
                '[project]\nname = "fixture"\nversion = "0.1.0"\nrequires-python = ">=3.12"\n'
            )
            lockfile = 'version = 1\nrequires-python = ">=3.12"\n'
            (project / "pyproject.toml").write_text(pyproject, encoding="utf-8")
            (project / "uv.lock").write_text(lockfile, encoding="utf-8")
            (project / "taskfile.yml").write_text(TASKFILE, encoding="utf-8")
            (project / "lefthook.yml").write_text(ROOT_LEFTHOOK, encoding="utf-8")

            bootstrap = self._run_cli("sync", project, env)
            self._assert_ok(bootstrap, "offline fixture bootstrap sync")
            for destination in (
                ".editorconfig",
                ".devbase/manifest.json",
                "LICENSE",
                "ruff.toml",
                "ty.toml",
            ):
                self.assertTrue(
                    (project / destination).is_file(), f"missing synced file {destination}"
                )
            for absent in (
                ".devbase/taskfile.yml",
                ".devbase/lefthook.yml",
                ".devbase/devbase.py",
                ".devbase/packs",
                "tombi.toml",
                ".ryl.toml",
                ".shellcheckrc",
                "rustfmt.toml",
                "clippy.toml",
                ".oxlintrc.json",
                ".oxfmtrc.json",
            ):
                self.assertFalse((project / absent).exists(), absent)
            self.assertEqual((project / "pyproject.toml").read_text(encoding="utf-8"), pyproject)
            self.assertEqual((project / "uv.lock").read_text(encoding="utf-8"), lockfile)

            manifest = self._manifest(project)
            python_components = [
                component for component in manifest["components"] if component.startswith("python.")
            ]
            self.assertEqual(python_components, list(PYTHON_COMPONENTS))
            self.assertNotIn("pyproject.toml", manifest["files"])
            self.assertNotIn("uv.lock", manifest["files"])
            self.assertRegex(manifest["runtime_sha256"], r"^[0-9a-f]{64}$")
            self.assertTrue(self._runtime_dir(project, env).is_dir())

            write_gates_from_profiles(project, ["core", "python"])
            self._assert_thin_devbase(project)
            direct_check = self._run_cli("check", project, env)
            self._assert_ok(direct_check, "direct offline fixture check")
            self.assertIn("OK", direct_check.stdout)

            task_env = env.copy()
            task_env["DEVBASE_TASKFILE"] = str(REPO / "remote" / "taskfile.yml")
            task_env["DEVBASE_SOURCE"] = str(REPO)
            task_sync = run_command(["task", "--offline", "dev:sync"], project, task_env)
            self._assert_ok(task_sync, "task dev:sync")
            self.assertIn("No changes", task_sync.stdout)

            task_check = run_command(["task", "--offline", "dev:check"], project, task_env)
            self._assert_ok(task_check, "task dev:check")
            self.assertIn("OK", task_check.stdout)

            fake_bin = project.parent / "bin"
            log = project.parent / "tool-invocations.log"
            self._make_fake_tools(fake_bin, ("uv",), log)
            task_env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
            task_check_dispatch = run_command(
                ["task", "--offline", "dev:check-python-uv-lock"], project, task_env
            )
            self._assert_ok(task_check_dispatch, "task dev:check-python-uv-lock")
            self.assertIn(
                "uv lock --check",
                log.read_text(encoding="utf-8").splitlines() if log.exists() else [],
            )

    def test_staged_runtime_hooks_run_selected_jobs_offline(self) -> None:
        self.assertIsNotNone(shutil.which("lefthook"), "lefthook must be installed")
        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            self._write_config(project, ["core", "python"])
            (project / "remote").mkdir(parents=True)
            (project / "remote" / "lefthook.yml").write_bytes(
                (REPO / "remote" / "lefthook.yml").read_bytes()
            )
            (project / "lefthook.yml").write_text(
                "no_auto_install: true\n"
                "extends: [remote/lefthook.yml]\n"
                "\n"
                "pre-commit:\n"
                "  jobs:\n"
                "    - name: devbase-guard\n"
                "      run: task --offline dev:hook-check\n",
                encoding="utf-8",
            )
            sync = self._run_cli("sync", project, env)
            self._assert_ok(sync, "staged hook fixture sync")
            runtime = self._runtime_dir(project, env)

            self._assert_ok(
                run_command(["git", "init", "-qb", "main"], project, env),
                "git init",
            )
            self._assert_ok(
                run_command(["git", "config", "user.name", "DevBase Stack Test"], project, env),
                "git config name",
            )
            self._assert_ok(
                run_command(
                    ["git", "config", "user.email", "devbase-test@example.invalid"],
                    project,
                    env,
                ),
                "git config email",
            )
            (project / "sample.py").write_text("print('fixture')\n", encoding="utf-8")
            (project / "pyproject.toml").write_text(
                '[project]\nname = "fixture"\nversion = "0.1.0"\n', encoding="utf-8"
            )
            self._assert_ok(
                run_command(["git", "add", "sample.py", "pyproject.toml"], project, env),
                "git add",
            )

            fake_bin = root / "bin"
            log = root / "hook-invocations.log"
            self._make_fake_tools(fake_bin, ("gitleaks", "ruff", "ty", "uv"), log)
            hook_env = env.copy()
            hook_env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"
            staged = run_command(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(runtime / "scripts" / "devbase.py"),
                    "staged",
                    "--project",
                    str(project),
                    "--devbase",
                    str(runtime),
                ],
                project,
                hook_env,
            )
            self._assert_ok(staged, "staged python runtime hooks")
            lines = log.read_text(encoding="utf-8").splitlines()
            self.assertIn("uv lock --check --offline", lines)
            self.assertTrue(
                any(line.startswith("ruff check --force-exclude ") for line in lines),
                lines,
            )
            self.assertTrue(
                any(line.startswith("ruff format --check --force-exclude ") for line in lines),
                lines,
            )
            self.assertFalse(any("pytest" in line or line.startswith("ty ") for line in lines))

            self._make_fake_tools(fake_bin, ("ruff",), log, exit_code=7)
            log.unlink(missing_ok=True)
            failure = run_command(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(runtime / "scripts" / "devbase.py"),
                    "staged",
                    "--project",
                    str(project),
                    "--devbase",
                    str(runtime),
                ],
                project,
                hook_env,
            )
            self.assertNotEqual(failure.returncode, 0)
            failure_lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
            self.assertTrue(
                any(line.startswith("ruff check --force-exclude ") for line in failure_lines),
                failure_lines,
            )


if __name__ == "__main__":
    unittest.main()
