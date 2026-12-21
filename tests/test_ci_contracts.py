"""Offline contract tests for the optional CI profile and its managed contract."""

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

from scripts import devbase as DEVBASE

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"

CI_COMPONENTS = ("ci.actionlint", "ci.zizmor", "ci.github")
CI_DESTINATIONS = {
    ".github/workflows/devbase-fast.yml": (
        "stacks/ci/files/.github/workflows/devbase-fast.yml.tmpl"
    ),
    ".github/workflows/devbase-pre-push.yml": (
        "stacks/ci/files/.github/workflows/devbase-pre-push.yml.tmpl"
    ),
    ".github/workflows/devbase-full.yml": (
        "stacks/ci/files/.github/workflows/devbase-full.yml.tmpl"
    ),
    ".github/workflows/devbase-security.yml": (
        "stacks/ci/files/.github/workflows/devbase-security.yml.tmpl"
    ),
    ".github/workflows/devbase-docs-site.yml": (
        "stacks/ci/files/.github/workflows/devbase-docs-site.yml.tmpl"
    ),
    ".github/actions/devbase-setup/action.yml": (
        "stacks/ci/files/.github/actions/devbase-setup/action.yml.tmpl"
    ),
}
CI_CHECKS = {
    "actionlint": {
        "component": "ci.actionlint",
        "tool": "actionlint",
        "command": "actionlint -no-color -shellcheck= -pyflakes=",
        "tiers": ["fast", "full"],
    },
    "zizmor": {
        "component": "ci.zizmor",
        "tool": "zizmor",
        "command": "zizmor --offline --format plain --no-progress --color never .github/workflows",
        "tiers": ["fast", "full"],
    },
}
MANAGED_HEADER = (
    "# Managed by DevBase (profile: ci). Do not edit by hand; change the\n"
    "# template in DevBase and run `task dev:sync`.\n"
)
FORBIDDEN_HOOK_WORDS = re.compile(
    r"\b(llm|ocr|openai|anthropic|claude|gpt|genai|generative|tesseract|curl|wget|http|https|"
    r"network|ssh|scp)\b",
    re.IGNORECASE,
)


def offline_env(extra: dict[str, str] | None = None) -> dict[str, str]:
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
    env.pop("DEVBASE_HOME", None)
    env["GIT_TERMINAL_PROMPT"] = "0"
    if extra:
        env.update(extra)
    return env


def task_block(text: str, task_name: str) -> str:
    pattern = re.compile(rf"(?m)^  {re.escape(task_name)}:\s*$")
    match = pattern.search(text)
    if match is None:
        raise AssertionError(f"task {task_name} not found in taskfile")
    rest = text[match.end() :]
    next_task = re.search(r"(?m)^  \S[^\n]*:\s*$", rest)
    end = next_task.start() if next_task else len(rest)
    return match.group(0) + "\n" + rest[:end]


def combined(proc: subprocess.CompletedProcess[str]) -> str:
    return (proc.stdout or "") + (proc.stderr or "")


class CiContractsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-ci-contracts-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.source = self.make_source()

    def make_source(self) -> Path:
        source = self.base / "fixture-source"
        source.mkdir()
        (source / "scripts").mkdir()
        shutil.copyfile(SCRIPT, source / "scripts" / "devbase.py")
        shutil.copytree(
            REPO / "stacks" / "core",
            source / "stacks" / "core",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        shutil.copytree(
            REPO / "stacks" / "ci",
            source / "stacks" / "ci",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        shutil.copytree(
            REPO / "packs" / "licenses",
            source / "packs" / "licenses",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        (source / "templates" / "hooks").mkdir(parents=True)
        for name in ("ci.actionlint.yml", "ci.zizmor.yml"):
            shutil.copyfile(
                REPO / "templates" / "hooks" / name, source / "templates" / "hooks" / name
            )
        (source / "core").mkdir()
        shutil.copyfile(REPO / "core" / "tools.toml", source / "core" / "tools.toml")
        self._git(source, "init")
        self._git(source, "add", "-A")
        self._git(source, "commit", "-m", "ci fixture source")
        return source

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

    def make_config(
        self,
        profiles: list[str] | None = None,
        components: list[str] | None = None,
        exclude_components: list[str] | None = None,
        excluded_tools: list[str] | None = None,
    ) -> dict:
        return {
            "devbase": {
                "profiles": list(profiles if profiles is not None else ["core"]),
                "components": list(components or []),
                "exclude_components": list(exclude_components or []),
                "source": str(self.source),
                "extensions": [],
            },
            "license": {
                "copyright_holder": "DevBase Test",
                "copyright_year": "2026",
                "policy": {"allow": [], "deny": [], "exceptions": []},
            },
            "overrides": {
                "exclude": [],
                "excluded_tools": list(excluded_tools or []),
                "paths": {},
            },
        }

    def make_project(self, name: str, **config_args) -> Path:
        project = self.base / name
        project.mkdir(parents=True, exist_ok=True)
        DEVBASE.dump_config(self.make_config(**config_args), project / ".devbase" / "config.toml")
        return project

    def run_cli(self, command: str, project: Path, *extra: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                command,
                "--project",
                str(project),
                *extra,
            ],
            cwd=str(project),
            env=offline_env(),
            capture_output=True,
            text=True,
            check=False,
        )

    def snapshot(self, project: Path) -> dict[str, bytes]:
        ignored = {".devbase/config.toml", ".devbase/manifest.json"}
        return {
            path.relative_to(project).as_posix(): path.read_bytes()
            for path in project.rglob("*")
            if path.is_file() and path.relative_to(project).as_posix() not in ignored
        }

    def write_gates(
        self,
        project: Path,
        required: list[str],
        fast: list[str],
        prepush: list[str],
        full: list[str],
        profile_checks: dict[str, str],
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
        for key in sorted(profile_checks):
            lines.append(f"{json.dumps(key)} = {json.dumps(profile_checks[key])}")
        (project / ".devbase" / "gates.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def mapping_for(self, config: dict) -> dict[str, str]:
        canonical = DEVBASE.canonical_profiles(config)
        checks = DEVBASE.load_profile_checks(self.source, canonical, config)
        return {check.key: check.task_name for check in checks}

    # -- profile and component selection --------------------------------

    def test_ci_profile_preset_equals_explicit_components(self) -> None:
        preset = self.make_project("ci-preset", profiles=["core", "ci"])
        explicit = self.make_project(
            "ci-explicit",
            profiles=["core"],
            components=list(reversed(CI_COMPONENTS)),
        )
        for project in (preset, explicit):
            proc = self.run_cli("sync", project)
            self.assertEqual(proc.returncode, 0, combined(proc))

        self.assertEqual(self.snapshot(preset), self.snapshot(explicit))
        preset_manifest = json.loads(
            (preset / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        explicit_manifest = json.loads(
            (explicit / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(preset_manifest["components"], explicit_manifest["components"])
        self.assertEqual(preset_manifest["files"], explicit_manifest["files"])
        self.assertEqual(
            preset_manifest["base_fingerprint"],
            explicit_manifest["base_fingerprint"],
        )
        ci_components = [
            component for component in preset_manifest["components"] if component.startswith("ci.")
        ]
        self.assertEqual(ci_components, list(CI_COMPONENTS))
        self.assertEqual(
            self.mapping_for(self.make_config(profiles=["core", "ci"])),
            self.mapping_for(self.make_config(profiles=["core"], components=list(CI_COMPONENTS))),
        )

    def test_ci_components_are_selectable_and_excludable(self) -> None:
        exclude_github = self.make_project(
            "exclude-ci-github",
            profiles=["core", "ci"],
            exclude_components=["ci.github"],
        )
        sync = self.run_cli("sync", exclude_github)
        self.assertEqual(sync.returncode, 0, combined(sync))
        for destination in CI_DESTINATIONS:
            self.assertFalse((exclude_github / destination).exists(), destination)
        taskfile = (exclude_github / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assertIn("dev:check-ci-actionlint:", taskfile)
        self.assertIn("dev:check-ci-zizmor:", taskfile)
        lefthook = (exclude_github / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        for hook_name in ("actionlint", "zizmor-workflows", "zizmor-actions"):
            self.assertIn(f"name: {hook_name}", lefthook)
        manifest = json.loads(
            (exclude_github / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("ci.github", manifest["components"])
        self.assertIn("ci.actionlint", manifest["components"])
        self.assertIn("ci.zizmor", manifest["components"])
        self.assertFalse(any(path.startswith(".github/") for path in manifest["files"]))
        self.assertEqual(self.run_cli("check", exclude_github).returncode, 0)

        exclude_checks = self.make_project(
            "exclude-ci-checks",
            profiles=["core", "ci"],
            exclude_components=["ci.actionlint", "ci.zizmor"],
        )
        sync = self.run_cli("sync", exclude_checks)
        self.assertEqual(sync.returncode, 0, combined(sync))
        for destination in CI_DESTINATIONS:
            self.assertTrue((exclude_checks / destination).is_file(), destination)
        taskfile = (exclude_checks / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assertNotIn("dev:check-ci-actionlint:", taskfile)
        self.assertNotIn("dev:check-ci-zizmor:", taskfile)
        lefthook = (exclude_checks / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        for hook_name in ("actionlint", "zizmor-workflows", "zizmor-actions"):
            self.assertNotIn(hook_name, lefthook)
        manifest = json.loads(
            (exclude_checks / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            [component for component in manifest["components"] if component.startswith("ci.")],
            ["ci.github"],
        )
        self.assertEqual(self.run_cli("check", exclude_checks).returncode, 0)

        only_actionlint = self.make_project(
            "ci-actionlint-only",
            profiles=["core"],
            components=["ci.actionlint"],
        )
        sync = self.run_cli("sync", only_actionlint)
        self.assertEqual(sync.returncode, 0, combined(sync))
        for destination in CI_DESTINATIONS:
            self.assertFalse((only_actionlint / destination).exists(), destination)
        taskfile = (only_actionlint / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assertIn("dev:check-ci-actionlint:", taskfile)
        self.assertNotIn("dev:check-ci-zizmor:", taskfile)
        lefthook = (only_actionlint / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertIn("name: actionlint", lefthook)
        self.assertNotIn("zizmor", lefthook)
        manifest = json.loads(
            (only_actionlint / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            [component for component in manifest["components"] if component.startswith("ci.")],
            ["ci.actionlint"],
        )

        only_github = self.make_project(
            "ci-github-only",
            profiles=["core"],
            components=["ci.github"],
        )
        sync = self.run_cli("sync", only_github)
        self.assertEqual(sync.returncode, 0, combined(sync))
        manifest = json.loads((only_github / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(
            [component for component in manifest["components"] if component.startswith("ci.")],
            ["ci.github"],
        )
        self.assertEqual(
            {path for path in manifest["files"] if path.startswith(".github/")},
            set(CI_DESTINATIONS),
        )
        taskfile = (only_github / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assertNotIn("dev:check-ci-", taskfile)
        lefthook = (only_github / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertNotIn("actionlint", lefthook)
        self.assertNotIn("zizmor", lefthook)
        self.assertEqual(self.run_cli("check", only_github).returncode, 0)

    def test_ci_profile_is_optional_and_unknown_profile_fails_before_writes(self) -> None:
        project = self.make_project("no-ci", profiles=["core"])
        sync = self.run_cli("sync", project)
        self.assertEqual(sync.returncode, 0, combined(sync))
        for destination in CI_DESTINATIONS:
            self.assertFalse((project / destination).exists(), destination)
        taskfile = (project / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assertNotIn("dev:check-ci-", taskfile)
        lefthook = (project / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertNotIn("actionlint", lefthook)
        self.assertNotIn("zizmor", lefthook)
        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertFalse(any(component.startswith("ci.") for component in manifest["components"]))

        unknown = self.make_project("unknown-ci", profiles=["core", "bogus"])
        rejected = self.run_cli("sync", unknown)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("bogus", combined(rejected))
        self.assertFalse((unknown / ".editorconfig").exists())
        self.assertFalse((unknown / ".devbase/devbase.py").exists())
        self.assertFalse((unknown / ".devbase/manifest.json").exists())

    # -- centralized catalog, checks, hooks and pins --------------------

    def test_ci_catalog_is_centralized_and_artifact_destinations_are_exact(self) -> None:
        self.assertIn("ci", DEVBASE.PROFILES)
        self.assertIn("ci", DEVBASE.OPTIONAL_PROFILES)
        for component in CI_COMPONENTS:
            self.assertIn(component, DEVBASE.COMPONENTS)
            self.assertIn(component, DEVBASE.COMPONENT_TOOLS)
            self.assertEqual(DEVBASE.COMPONENT_PROFILE[component], "ci")
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["ci.actionlint"], ("actionlint",))
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["ci.zizmor"], ("zizmor",))
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["ci.github"], ("github-actions",))

        artifacts = [artifact for artifact in DEVBASE.CATALOG if artifact.component == "ci.github"]
        self.assertEqual(
            {
                (
                    artifact.profile,
                    artifact.source,
                    artifact.destination,
                    artifact.tool,
                    artifact.raw,
                )
                for artifact in artifacts
            },
            {
                ("ci", source, destination, "github-actions", False)
                for destination, source in CI_DESTINATIONS.items()
            },
        )
        self.assertEqual(len(artifacts), len(CI_DESTINATIONS))
        self.assertNotIn(".github/workflows/ci.yml", CI_DESTINATIONS)
        self.assertFalse(
            any(artifact.destination.endswith("/ci.yml") for artifact in DEVBASE.CATALOG)
        )
        for destination, source in CI_DESTINATIONS.items():
            with self.subTest(destination=destination):
                self.assertTrue((REPO / source).is_file(), source)
                self.assertTrue(
                    (REPO / source).read_text(encoding="utf-8").startswith(MANAGED_HEADER),
                    source,
                )
        self.assertFalse(list((REPO / "stacks" / "ci" / "files").rglob("ci.yml*")))
        self.assertFalse((REPO / "stacks" / "ci" / "profile.toml").exists())
        self.assertFalse((REPO / "stacks" / "ci" / "components").exists())
        self.assertNotIn("load_catalog", dir(DEVBASE))

        for forbidden in ("core.secrets", "core.vulnerabilities"):
            self.assertNotIn(forbidden, DEVBASE.COMPONENTS)
        self.assertNotIn("ghalint", DEVBASE.COMPONENTS)
        for relative in ("scripts/devbase.py", "core/tools.toml", "mise.toml"):
            lowered = (REPO / relative).read_text(encoding="utf-8").lower()
            self.assertNotIn("ghalint", lowered, relative)
            self.assertNotIn("core.secrets", lowered, relative)
            self.assertNotIn("core.vulnerabilities", lowered, relative)

    def test_ci_checks_render_exact_tasks_commands_and_tiers(self) -> None:
        data = tomllib.loads((REPO / "stacks/ci/checks.toml").read_text(encoding="utf-8"))
        self.assertEqual(set(data), {"checks"})
        actual = {check["id"]: check for check in data["checks"]}
        self.assertEqual(set(actual), set(CI_CHECKS))
        for check_id, expected in CI_CHECKS.items():
            with self.subTest(check=check_id):
                check = actual[check_id]
                self.assertEqual(
                    set(check),
                    {"id", "component", "tool", "description", "command", "tiers"},
                )
                for key in ("component", "tool", "command", "tiers"):
                    expected_value = expected[key]
                    self.assertEqual(check[key], expected_value)
                self.assertTrue(check["description"].strip())

        project = self.make_project("ci-tasks", profiles=["core", "ci"])
        sync = self.run_cli("sync", project)
        self.assertEqual(sync.returncode, 0, combined(sync))
        taskfile = (project / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        config = self.make_config(profiles=["core", "ci"])
        checks = {
            check.key: check for check in DEVBASE.load_profile_checks(self.source, None, config)
        }
        for check_id, expected in CI_CHECKS.items():
            with self.subTest(check=check_id):
                key = f"ci.{check_id}"
                check = checks[key]
                self.assertEqual(check.tiers, tuple(expected["tiers"]))
                self.assertEqual(check.task_name, f"dev:check-ci-{check_id}")
                block = task_block(taskfile, f"dev:check-ci-{check_id}")
                self.assertIn(f"desc: {json.dumps(check.description)}", block)
                self.assertIn('dir: "{{.ROOT_DIR}}"', block)
                self.assertIn(f"- {json.dumps(expected['command'])}", block)
        self.assertNotIn("ghalint", taskfile.lower())

    def test_ci_hook_snippets_are_file_scoped_deterministic_and_offline(self) -> None:
        actionlint_text = (REPO / "templates/hooks/ci.actionlint.yml").read_text(encoding="utf-8")
        zizmor_text = (REPO / "templates/hooks/ci.zizmor.yml").read_text(encoding="utf-8")
        for name, text in (
            ("ci.actionlint.yml", actionlint_text),
            ("ci.zizmor.yml", zizmor_text),
        ):
            with self.subTest(hook=name):
                self.assertIsNone(FORBIDDEN_HOOK_WORDS.search(text))
                self.assertNotIn("@@", text)
                self.assertNotRegex(text, r"(?m)^\s*(extends|remotes?|includes?):")
        self.assertIn("- name: actionlint", actionlint_text)
        self.assertIn('glob: ".github/workflows/*.{yml,yaml}"', actionlint_text)
        self.assertIn(
            "run: actionlint -no-color -shellcheck= -pyflakes= {staged_files}",
            actionlint_text,
        )
        self.assertIn("- name: zizmor-workflows", zizmor_text)
        self.assertIn("- name: zizmor-actions", zizmor_text)
        self.assertIn('glob: ".github/workflows/*.{yml,yaml}"', zizmor_text)
        self.assertIn('glob: ".github/actions/*/action.yml"', zizmor_text)
        self.assertEqual(
            zizmor_text.count(
                "run: zizmor --offline --format plain --no-progress --color never {staged_files}"
            ),
            2,
        )

        project = self.make_project("ci-hooks", profiles=["core", "ci"])
        sync = self.run_cli("sync", project)
        self.assertEqual(sync.returncode, 0, combined(sync))
        lefthook = (project / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        positions = [
            lefthook.index(f"name: {job}")
            for job in ("actionlint", "zizmor-workflows", "zizmor-actions")
        ]
        self.assertEqual(positions, sorted(positions))
        for name in ("actionlint", "zizmor-workflows", "zizmor-actions"):
            with self.subTest(job=name):
                match = re.search(rf"(?m)^    - name: {re.escape(name)}\n(?:      .*\n)+", lefthook)
                self.assertIsNotNone(match, name)
                assert match is not None
                block = match.group(0)
                self.assertIn("{staged_files}", block)
                self.assertRegex(block, r"glob: \"\.github/(workflows|actions)/")
        self.assertNotIn("name: ruff", lefthook)

    def test_ci_gate_mapping_fast_full_and_rejections_name_ci_keys(self) -> None:
        project = self.make_project("ci-gates", profiles=["core", "ci"])
        self.assertEqual(self.run_cli("sync", project).returncode, 0)
        config = self.make_config(profiles=["core", "ci"])
        mapping = self.mapping_for(config)
        expected = {
            "ci.actionlint": "dev:check-ci-actionlint",
            "ci.zizmor": "dev:check-ci-zizmor",
        }
        for key, task in expected.items():
            self.assertEqual(mapping[key], task)
        ci_tasks = sorted(expected.values())
        required = ["unit-test", *ci_tasks]
        fast = ["unit-test", *ci_tasks]
        prepush = ["unit-test"]
        full = ["unit-test", *mapping.values()]
        self.write_gates(project, required, fast, prepush, full, mapping)
        ok = self.run_cli("gates", project)
        self.assertEqual(ok.returncode, 0, combined(ok))
        self.assertEqual(ok.stdout.strip(), "ok")

        for key, task in expected.items():
            with self.subTest(missing_mapping=key):
                missing_mapping = {k: v for k, v in mapping.items() if k != key}
                self.write_gates(
                    project,
                    required,
                    fast,
                    prepush,
                    full,
                    missing_mapping,
                )
                missing = self.run_cli("gates", project)
                self.assertNotEqual(missing.returncode, 0)
                self.assertIn(key, combined(missing))
                self.assertIn("not mapped", combined(missing))

            with self.subTest(missing_full=key):
                bad_full = [item for item in full if item != task]
                self.write_gates(project, required, fast, prepush, bad_full, mapping)
                not_full = self.run_cli("gates", project)
                self.assertNotEqual(not_full.returncode, 0)
                self.assertIn(key, combined(not_full))
                self.assertIn("missing from full tier", combined(not_full))

        for check_id, expected_check in CI_CHECKS.items():
            self.assertEqual(expected_check["tiers"], ["fast", "full"], check_id)

    def test_ci_pins_backends_profile_tools_and_required_tools(self) -> None:
        canonical = tomllib.loads((REPO / "core/tools.toml").read_text(encoding="utf-8"))
        mise = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        canonical_tools = canonical["tools"]
        mise_tools = mise["tools"]
        profile_tools = canonical["profile_tools"]
        expected_pins = {
            "aqua:rhysd/actionlint": "1.7.12",
            "aqua:zizmorcore/zizmor": "1.33.1",
        }
        for tool, version in expected_pins.items():
            with self.subTest(tool=tool):
                self.assertEqual(canonical_tools[tool], version)
                self.assertEqual(mise_tools[tool], version)
                self.assertTrue(tool.startswith("aqua:"))
        self.assertEqual(
            profile_tools["ci"],
            ["aqua:rhysd/actionlint", "aqua:zizmorcore/zizmor"],
        )
        self.assertEqual(
            profile_tools["core"],
            ["task", "lefthook", "python", "gitleaks", "trivy"],
        )
        for plain_key in ("actionlint", "zizmor"):
            self.assertNotIn(plain_key, canonical_tools)
            self.assertNotIn(plain_key, mise_tools)
        profile_tool_names = {tool for tools in profile_tools.values() for tool in tools}
        for forbidden in ("ghalint", "bun", "npm:vitepress"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, canonical_tools)
                self.assertNotIn(forbidden, mise_tools)
                self.assertNotIn(forbidden, profile_tool_names)
        for tool in canonical_tools:
            lowered = tool.lower()
            self.assertNotIn("ghalint", lowered)
            self.assertNotIn("vitepress", lowered)
            self.assertNotIn("bun", lowered)

        for tool in ("actionlint", "zizmor", "github-actions"):
            with self.subTest(required_tool=tool):
                self.assertIn(tool, DEVBASE.REQUIRED_TOOLS)
                self.assertNotIn(tool, DEVBASE.OPTIONAL_TOOLS)
                config = self.make_config(profiles=["core", "ci"], excluded_tools=[tool])
                with self.assertRaises(DEVBASE.DevbaseError) as raised:
                    DEVBASE.validate_config(config)
                self.assertIn(tool, str(raised.exception))

        rejected = self.make_project(
            "required-actionlint",
            profiles=["core", "ci"],
            excluded_tools=["actionlint"],
        )
        proc = self.run_cli("sync", rejected)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("actionlint", combined(proc))
        self.assertFalse((rejected / ".editorconfig").exists())
        self.assertFalse((rejected / ".devbase/manifest.json").exists())
        self.assertFalse((rejected / ".github/workflows/devbase-fast.yml").exists())

        self.assertEqual(
            DEVBASE.COMPONENT_TOOLS["core.license-policy"],
            ("devbase-script", "trivy"),
        )
        core_checks = tomllib.loads((REPO / "stacks/core/checks.toml").read_text(encoding="utf-8"))[
            "checks"
        ]
        license_check = next(check for check in core_checks if check["id"] == "license-policy")
        self.assertEqual(license_check["tiers"], ["pre-push", "full"])

    # -- offline sync/check fixture and template consistency ------------

    def test_publication_requires_explicit_boolean_and_survives_normalization(self) -> None:
        self.assertIs(DEVBASE.load_config(REPO / ".devbase/config.toml")["publish_ci"], True)
        project = self.make_project("publication", profiles=["core", "ci"])
        config_path = project / ".devbase/config.toml"
        for value in (True, False, "true", 1, "other/action@main"):
            with self.subTest(value=value):
                config = self.make_config(profiles=["core", "ci"])
                config["publish_ci"] = value
                DEVBASE.dump_config(config, config_path)
                normalized = DEVBASE.load_config(config_path)
                self.assertEqual(normalized["publish_ci"], value)
                sync = self.run_cli("sync", project)
                self.assertEqual(sync.returncode, 0, combined(sync))
                prefix = "$/" if value is True else "./"
                for path in (project / ".github/workflows").glob("devbase-*.yml"):
                    self.assertIn(f"uses: {prefix}.github/actions/devbase-setup", path.read_text())
                self.assertEqual(self.run_cli("check", project).returncode, 0)

    def test_isolated_fixture_sync_check_is_offline_and_matches_task_1_1_sources(self) -> None:
        project = self.make_project("ci-sync", profiles=["core", "ci"])
        sync = self.run_cli("sync", project)
        self.assertEqual(sync.returncode, 0, combined(sync))
        for destination, source in CI_DESTINATIONS.items():
            with self.subTest(destination=destination):
                path = project / destination
                self.assertTrue(path.is_file(), destination)
                content = path.read_text(encoding="utf-8")
                expected = (
                    (REPO / source)
                    .read_text(encoding="utf-8")
                    .replace(
                        "@@CI_SETUP@@",
                        "./.github/actions/devbase-setup  # zizmor: ignore[self-repository] "
                        "actionlint 1.7.12 lacks $/ support",
                    )
                )
                self.assertEqual(content, expected)
                self.assertTrue(content.startswith(MANAGED_HEADER))
        self.assertFalse((project / ".github/workflows/ci.yml").exists())

        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema_version"], 3)
        self.assertEqual(
            manifest["base_source"],
            {
                "url": DEVBASE.BASE_SOURCE_URL,
                "commit": self._git(self.source, "rev-parse", "HEAD"),
            },
        )
        self.assertEqual(
            {path for path in manifest["files"] if path.startswith(".github/")},
            set(CI_DESTINATIONS),
        )
        for destination, source in CI_DESTINATIONS.items():
            entry = manifest["files"][destination]
            self.assertEqual(entry["source"], source)
            self.assertEqual(entry["profile"], "ci")
            self.assertEqual(entry["tool"], "github-actions")

        check = self.run_cli("check", project)
        self.assertEqual(check.returncode, 0, combined(check))
        self.assertEqual(check.stdout.strip(), "OK")
        second = self.run_cli("sync", project)
        self.assertEqual(second.returncode, 0, combined(second))
        self.assertIn("No changes", second.stdout)

        managed_outputs = [project / destination for destination in CI_DESTINATIONS] + [
            project / ".devbase/taskfile.yml",
            project / ".devbase/lefthook.yml",
        ]
        for path in managed_outputs:
            text = path.read_text(encoding="utf-8")
            for forbidden in (
                "secrets.",
                "github.token",
                "GITHUB_TOKEN",
                "ghp_",
                "AKIA",
                "BEGIN PRIVATE KEY",
            ):
                self.assertNotIn(forbidden, text, f"{path.name}: {forbidden}")

    def test_excluding_ci_github_after_sync_removes_managed_outputs_and_preserves_callers(
        self,
    ) -> None:
        project = self.make_project("exclude-ci-github-after-sync", profiles=["core", "ci"])
        sync = self.run_cli("sync", project)
        self.assertEqual(sync.returncode, 0, combined(sync))
        for destination in CI_DESTINATIONS:
            self.assertTrue((project / destination).is_file(), destination)

        caller = project / ".github/workflows/ci.yml"
        docs_caller = project / ".github/workflows/docs.yml"
        caller_text = (
            "name: CI\non:\n  pull_request:\n\npermissions:\n  contents: read\n\n"
            "jobs:\n  fast:\n    uses: kisev/devbase/.github/workflows/devbase-fast.yml@"
            + self._git(self.source, "rev-parse", "HEAD")
            + "\n"
        )
        docs_text = (
            "name: Docs\non:\n  push:\n\npermissions:\n  contents: read\n\n"
            "jobs:\n  docs:\n    uses: kisev/devbase/.github/workflows/devbase-docs-site.yml@"
            + self._git(self.source, "rev-parse", "HEAD")
            + "\n"
        )
        caller.write_text(caller_text, encoding="utf-8")
        docs_caller.write_text(docs_text, encoding="utf-8")

        updated = self.make_config(profiles=["core", "ci"], exclude_components=["ci.github"])
        DEVBASE.dump_config(updated, project / ".devbase" / "config.toml")
        resync = self.run_cli("sync", project)
        self.assertEqual(resync.returncode, 0, combined(resync))

        for destination in CI_DESTINATIONS:
            self.assertFalse((project / destination).exists(), destination)
        self.assertEqual(caller.read_text(encoding="utf-8"), caller_text)
        self.assertEqual(docs_caller.read_text(encoding="utf-8"), docs_text)

        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertNotIn("ci.github", manifest["components"])
        self.assertFalse(any(path.startswith(".github/") for path in manifest["files"]))
        taskfile = (project / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assertIn("dev:check-ci-actionlint:", taskfile)
        self.assertIn("dev:check-ci-zizmor:", taskfile)
        self.assertEqual(self.run_cli("check", project).returncode, 0)

    def test_dogfooded_and_bootstrap_gates_map_ci_tasks_in_fast_and_full(self) -> None:
        root_tasks = (REPO / "taskfile.yml").read_text()
        for tool in CI_CHECKS:
            self.assertIn(f"- task dev:check-ci-{tool}", task_block(root_tasks, "fast"))
        for tier in ("pre-push", "full"):
            self.assertIn("- task fast", task_block(root_tasks, tier))
        expected_mapping = {
            "ci.actionlint": "dev:check-ci-actionlint",
            "ci.zizmor": "dev:check-ci-zizmor",
        }
        expected_tasks = set(expected_mapping.values())

        def assert_ci_gates(gates: dict, where: str) -> None:
            for tier in ("required", "fast", "full"):
                with self.subTest(where=where, tier=tier):
                    self.assertTrue(
                        expected_tasks.issubset(set(gates[tier])),
                        f"{where} {tier} missing CI tasks",
                    )
            with self.subTest(where=where, mapping=True):
                profile_checks = gates["profile_checks"]
                for key, task in expected_mapping.items():
                    self.assertEqual(profile_checks.get(key), task, f"{where}: {key}")

        dogfood = tomllib.loads((REPO / ".devbase/gates.toml").read_text(encoding="utf-8"))
        assert_ci_gates(dogfood, ".devbase/gates.toml")

        bootstrap_templates = sorted(
            (REPO / "templates/bootstrap").glob("*/.devbase/gates.toml.tmpl")
        )
        self.assertIn(
            REPO / "templates/bootstrap/_common/.devbase/gates.toml.tmpl",
            bootstrap_templates,
        )
        checked: list[str] = []
        for path in bootstrap_templates:
            gates = tomllib.loads(path.read_text(encoding="utf-8"))
            if "ci.actionlint" not in gates.get("profile_checks", {}):
                continue
            checked.append(path.relative_to(REPO).as_posix())
            assert_ci_gates(gates, path.relative_to(REPO).as_posix())
        self.assertIn("templates/bootstrap/_common/.devbase/gates.toml.tmpl", checked)
        self.assertGreaterEqual(len(checked), 6)


if __name__ == "__main__":
    unittest.main()
