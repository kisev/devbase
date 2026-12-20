"""Offline tests for the expanded Python stack (uv and pytest components)."""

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
from typing import TypedDict

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"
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
    taskfile: .devbase/taskfile.yml
    flatten: true
"""
ROOT_LEFTHOOK = """extends:
  - .devbase/lefthook.yml
"""


def load_checks(profile: str) -> list[dict]:
    data = tomllib.loads((REPO / "stacks" / profile / "checks.toml").read_text(encoding="utf-8"))
    return list(data["checks"])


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
        env.pop("DEVBASE_HOME", None)
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        env["GIT_CONFIG_NOSYSTEM"] = "1"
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
        return run_command(
            [sys.executable, str(SCRIPT), command, "--project", str(project), *extra],
            cwd=project,
            env=env,
        )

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
            preset_manifest = json.loads(
                (preset / ".devbase" / "manifest.json").read_text(encoding="utf-8")
            )
            explicit_manifest = json.loads(
                (explicit / ".devbase" / "manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(preset_manifest["profiles"], ["core", "python"])
            self.assertEqual(explicit_manifest["profiles"], ["core"])
            self.assertEqual(preset_manifest["components"], explicit_manifest["components"])
            self.assertEqual(preset_manifest["files"], explicit_manifest["files"])
            self.assertEqual(
                preset_manifest["base_fingerprint"],
                explicit_manifest["base_fingerprint"],
            )
            python_components = [
                component
                for component in preset_manifest["components"]
                if component.startswith("python.")
            ]
            self.assertEqual(python_components, list(PYTHON_COMPONENTS))

    def test_generated_tasks_hook_and_gate_mapping(self) -> None:
        env = self._offline_env()
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self._write_config(project, ["core", "python"])
            sync = self._run_cli("sync", project, env)
            self._assert_ok(sync, "python preset sync")

            taskfile = (project / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
            for check_id, (_component, _tool, command, _tiers) in EXPECTED_PYTHON_CHECKS.items():
                task_name = f"dev:check-python-{check_id}"
                block = task_block(taskfile, task_name)
                self.assertTrue(
                    any(variant in block for variant in command_variants(command)),
                    f"{task_name} does not include command {command!r}:\n{block}",
                )

            lefthook = (project / ".devbase" / "lefthook.yml").read_text(encoding="utf-8")
            self.assertIn("name: uv-lock", lefthook)
            self.assertIn("run: uv lock --check", lefthook)
            self.assertIn("pyproject.toml", lefthook)
            self.assertIn("uv.lock", lefthook)
            self.assertIn("name: ruff-check", lefthook)
            self.assertIn("name: ruff-format", lefthook)
            self.assertNotIn("pytest", lefthook.lower())
            self.assertNotIn("@@", lefthook)
            self.assertNotIn("http://", lefthook)
            self.assertNotIn("https://", lefthook)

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

                    taskfile = (project / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
                    for task_name in case["present_tasks"]:
                        self.assertIn(f"\n  {task_name}:\n", taskfile)
                    for task_name in case["absent_tasks"]:
                        self.assertNotIn(f"{task_name}:", taskfile)

                    lefthook = (project / ".devbase" / "lefthook.yml").read_text(encoding="utf-8")
                    for marker in case["present_hooks"]:
                        self.assertIn(marker, lefthook)
                    for marker in case["absent_hooks"]:
                        self.assertNotIn(marker, lefthook.lower())

                    if case["artifacts"]:
                        self.assertTrue((project / "ruff.toml").is_file())
                        self.assertTrue((project / "ty.toml").is_file())
                    else:
                        self.assertFalse((project / "ruff.toml").exists())
                        self.assertFalse((project / "ty.toml").exists())

                    manifest = json.loads(
                        (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
                    )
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

            taskfile = (project / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
            for check_id in ("ruff-check", "ruff-format", "ty"):
                _component, _tool, command, _tiers = EXPECTED_PYTHON_CHECKS[check_id]
                task_name = f"dev:check-python-{check_id}"
                block = task_block(taskfile, task_name)
                self.assertTrue(
                    any(variant in block for variant in command_variants(command)),
                    f"{task_name} does not include command {command!r}:\n{block}",
                )
            lefthook = (project / ".devbase" / "lefthook.yml").read_text(encoding="utf-8")
            self.assertIn("ruff check --force-exclude {staged_files}", lefthook)
            self.assertIn("ruff format --check --force-exclude {staged_files}", lefthook)
            self.assertNotIn("name: ty", lefthook)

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
                ".devbase/taskfile.yml",
                ".devbase/lefthook.yml",
                ".devbase/devbase.py",
                ".devbase/manifest.json",
                "LICENSE",
                "ruff.toml",
                "ty.toml",
            ):
                self.assertTrue(
                    (project / destination).is_file(), f"missing synced file {destination}"
                )
            self.assertEqual((project / "pyproject.toml").read_text(encoding="utf-8"), pyproject)
            self.assertEqual((project / "uv.lock").read_text(encoding="utf-8"), lockfile)
            for absent in (
                "tombi.toml",
                ".ryl.toml",
                ".shellcheckrc",
                "rustfmt.toml",
                "clippy.toml",
                ".oxlintrc.json",
                ".oxfmtrc.json",
            ):
                self.assertFalse((project / absent).exists(), absent)

            manifest = json.loads(
                (project / ".devbase" / "manifest.json").read_text(encoding="utf-8")
            )
            python_components = [
                component for component in manifest["components"] if component.startswith("python.")
            ]
            self.assertEqual(python_components, list(PYTHON_COMPONENTS))
            self.assertNotIn("pyproject.toml", manifest["files"])
            self.assertNotIn("uv.lock", manifest["files"])

            write_gates_from_profiles(project, ["core", "python"])
            direct_check = self._run_cli("check", project, env)
            self._assert_ok(direct_check, "direct offline fixture check")
            self.assertIn("OK", direct_check.stdout)

            task_sync = run_command(["task", "dev:sync"], project, env)
            self._assert_ok(task_sync, "task dev:sync")
            self.assertIn("No changes", task_sync.stdout)

            task_check = run_command(["task", "dev:check"], project, env)
            self._assert_ok(task_check, "task dev:check")
            self.assertIn("OK", task_check.stdout)


if __name__ == "__main__":
    unittest.main()
