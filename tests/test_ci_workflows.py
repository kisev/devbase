"""Offline contract tests for managed CI workflow and setup action templates."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import textwrap
import tomllib
import unittest
from pathlib import Path
from typing import TypedDict

from scripts import devbase
from tests.remote_target import target_args

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"
TEMPLATE_ROOT = REPO / "stacks" / "ci" / "files"
CANONICAL_URL = "https://github.com/kisev/devbase.git"
MANAGED_HEADER = (
    "# Managed by DevBase (profile: ci). Do not edit by hand; change the\n"
    "# template in DevBase and run `task dev:sync`.\n"
)

DESTINATIONS = {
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
WORKFLOW_SOURCES = {
    destination: source
    for destination, source in DESTINATIONS.items()
    if destination.startswith(".github/workflows/")
}
SETUP_SOURCE = DESTINATIONS[".github/actions/devbase-setup/action.yml"]
LOCAL_SETUP_REF = "./.github/actions/devbase-setup"
LOCAL_REF_COMMENT = "# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support"

ACTION_PINS = {
    "actions/checkout": ("v7.0.1", "3d3c42e5aac5ba805825da76410c181273ba90b1"),
    "jdx/mise-action": ("v5.6.2", "409a78585f16b1cb5a75497118d8054c35839b01"),
    "actions/upload-artifact": ("v7.0.2", "cf430e030ddbb5b0abf93d22962f4752f3646cd9"),
    "actions/cache": ("v6.1.0", "55cc8345863c7cc4c66a329aec7e433d2d1c52a9"),
    "actions/configure-pages": ("v6.0.0", "45bfe0192ca1faeb007ade9deae92b16b8254a0d"),
    "actions/upload-pages-artifact": (
        "v5.0.1",
        "184611a949513b20f61dfa428290541c8711cfdf",
    ),
    "actions/deploy-pages": ("v5.0.1", "368f82528645a54fb793d4d04e342629a3f51346"),
}

EXPECTED_TIMEOUTS = {
    "devbase-fast.yml": {"fast": 15},
    "devbase-pre-push.yml": {"pre-push": 20},
    "devbase-full.yml": {"full": 30},
    "devbase-security.yml": {"security": 25},
    "devbase-docs-site.yml": {"build": 20, "deploy": 10},
}
EXPECTED_CANCEL = {
    "devbase-fast.yml": "true",
    "devbase-pre-push.yml": "true",
    "devbase-full.yml": "false",
    "devbase-security.yml": "true",
    "devbase-docs-site.yml": "false",
}


def read_template(destination: str, *, publish: bool = False) -> str:
    source = DESTINATIONS[destination]
    return devbase.render_template(
        (REPO / source).read_text(encoding="utf-8"), source, {"publish_ci": publish}
    )


def all_template_texts() -> dict[str, str]:
    return {source: read_template(destination) for destination, source in DESTINATIONS.items()}


def top_level_block(text: str, key: str) -> str:
    lines = text.splitlines()
    pattern = re.compile(rf"^{re.escape(key)}:\s*$")
    for index, line in enumerate(lines):
        if pattern.match(line):
            block: list[str] = []
            for subline in lines[index + 1 :]:
                if subline.strip() and not subline.startswith((" ", "\t")):
                    break
                block.append(subline)
            return "\n".join(block).rstrip()
    raise AssertionError(f"top-level block {key!r} not found")


def mapping_from_block(block: str, indent: int) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for line in block.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        actual_indent = len(line) - len(line.lstrip(" "))
        if actual_indent != indent:
            continue
        match = re.match(r"^\s*([A-Za-z0-9_-]+):\s*(.*?)\s*$", line)
        if match:
            mapping[match.group(1)] = match.group(2)
    return mapping


def job_block(text: str, job_name: str) -> str:
    lines = text.splitlines()
    pattern = re.compile(rf"^  {re.escape(job_name)}:\s*$")
    for index, line in enumerate(lines):
        if pattern.match(line):
            block: list[str] = []
            for subline in lines[index + 1 :]:
                if subline.strip():
                    indent = len(subline) - len(subline.lstrip(" "))
                    if indent <= 2:
                        break
                block.append(subline)
            return "\n".join(block).rstrip()
    raise AssertionError(f"job {job_name!r} not found")


def nested_mapping(block: str, key: str, key_indent: int) -> dict[str, str]:
    lines = block.splitlines()
    pattern = re.compile(rf"^{' ' * key_indent}{re.escape(key)}:\s*$")
    for index, line in enumerate(lines):
        if pattern.match(line):
            mapping: dict[str, str] = {}
            for subline in lines[index + 1 :]:
                if not subline.strip():
                    continue
                indent = len(subline) - len(subline.lstrip(" "))
                if indent <= key_indent:
                    break
                match = re.match(r"^\s*([A-Za-z0-9_-]+):\s*(.*?)\s*$", subline)
                if match:
                    mapping[match.group(1)] = match.group(2)
            return mapping
    raise AssertionError(f"nested mapping {key!r} not found")


def extract_step_run(text: str, step_name: str) -> str:
    lines = text.splitlines()
    step_re = re.compile(rf"^(?P<indent>[ ]*)-\s+name:\s*{re.escape(step_name)}\s*$")
    start: int | None = None
    step_indent = ""
    for index, line in enumerate(lines):
        match = step_re.match(line)
        if match:
            start = index + 1
            step_indent = match.group("indent")
            break
    if start is None:
        raise AssertionError(f"step {step_name!r} not found")

    run_index: int | None = None
    run_indent = ""
    next_step_re = re.compile(rf"^{re.escape(step_indent)}-\s+name:")
    for index in range(start, len(lines)):
        line = lines[index]
        if next_step_re.match(line):
            break
        match = re.match(r"^(?P<indent>[ ]*)run:\s*\|\s*$", line)
        if match:
            run_index = index
            run_indent = match.group("indent")
            break
    if run_index is None:
        raise AssertionError(f"block run script for step {step_name!r} not found")

    content: list[str] = []
    for line in lines[run_index + 1 :]:
        if not line.strip():
            content.append("")
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent <= len(run_indent):
            break
        content.append(line)
    script = textwrap.dedent("\n".join(content)).strip("\n")
    return script + "\n"


def find_installed_tool(name: str) -> str | None:
    candidates: list[Path] = []
    mise_root = Path(os.environ.get("MISE_DATA_DIR", Path.home() / ".local" / "share" / "mise"))
    for pattern in (f"installs/{name}/*/{name}", f"installs/*{name}*/*/{name}"):
        candidates.extend(sorted(mise_root.glob(pattern), reverse=True))
    which = shutil.which(name)
    if which and "shims" not in Path(which).parts:
        candidates.append(Path(which))
    seen: set[str] = set()
    for candidate in candidates:
        try:
            resolved = str(candidate.resolve())
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if not candidate.is_file() or not os.access(candidate, os.X_OK):
            continue
        try:
            proc = subprocess.run(
                [str(candidate), "--version"],
                capture_output=True,
                text=True,
                check=False,
                timeout=15,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if proc.returncode == 0:
            return str(candidate)
    return None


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
    env.pop("CI", None)
    env.pop("DEVBASE_SOURCE", None)
    env.pop("DEVBASE_TASKFILE", None)
    env.pop("GIT_DEFAULT_HASH", None)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    if extra:
        env.update(extra)
    return env


def run_command(
    command: list[str],
    cwd: Path,
    env: dict[str, str] | None = None,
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


def combined(proc: subprocess.CompletedProcess[str]) -> str:
    return (proc.stdout or "") + (proc.stderr or "")


CI_EXPECTED_COMMANDS = {
    "actionlint": ["-no-color", "-shellcheck=", "-pyflakes="],
    "zizmor": [
        "--offline",
        "--format",
        "plain",
        "--no-progress",
        "--color",
        "never",
        ".github/workflows",
    ],
}


def write_fake_ci_lint_binaries(bin_dir: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    actionlint = bin_dir / "actionlint"
    actionlint.write_text(
        "#!/bin/sh\n"
        "set -eu\n"
        'if [ -n "${DEVBASE_FAKE_ARGS_LOG:-}" ]; then\n'
        '  for arg in "$@"; do printf \'%s\\n\' "$arg"; done >> "$DEVBASE_FAKE_ARGS_LOG"\n'
        '  printf \'%s\\n\' "---" >> "$DEVBASE_FAKE_ARGS_LOG"\n'
        "fi\n"
        "if [ ! -d .github/workflows ]; then\n"
        '  echo "actionlint: missing .github/workflows" >&2\n'
        "  exit 1\n"
        "fi\n"
        "if ! find .github/workflows -maxdepth 1 -type f \\( -name '*.yml' -o -name '*.yaml' \\)"
        " | grep -q .; then\n"
        '  echo "actionlint: no workflow files" >&2\n'
        "  exit 1\n"
        "fi\n"
        'if [ "${DEVBASE_FAKE_FINDING:-0}" = "1" ]; then\n'
        '  echo "fake actionlint finding" >&2\n'
        "  exit 1\n"
        "fi\n",
        encoding="utf-8",
    )
    actionlint.chmod(0o755)
    zizmor = bin_dir / "zizmor"
    zizmor.write_text(
        "#!/bin/sh\n"
        "set -eu\n"
        'if [ -n "${DEVBASE_FAKE_ARGS_LOG:-}" ]; then\n'
        '  for arg in "$@"; do printf \'%s\\n\' "$arg"; done >> "$DEVBASE_FAKE_ARGS_LOG"\n'
        '  printf \'%s\\n\' "---" >> "$DEVBASE_FAKE_ARGS_LOG"\n'
        "fi\n"
        'target=""\n'
        'for arg in "$@"; do target="$arg"; done\n'
        'if [ ! -d "$target" ]; then\n'
        '  echo "zizmor: missing workflows directory $target" >&2\n'
        "  exit 1\n"
        "fi\n"
        'if [ "${DEVBASE_FAKE_FINDING:-0}" = "1" ]; then\n'
        '  echo "fake zizmor finding" >&2\n'
        "  exit 1\n"
        "fi\n",
        encoding="utf-8",
    )
    zizmor.chmod(0o755)


def read_fake_args_log(path: Path) -> list[list[str]]:
    entries: list[list[str]] = []
    current: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line == "---":
            entries.append(current)
            current = []
        else:
            current.append(line)
    if current:
        entries.append(current)
    return entries


def lint_project_with_fake_binaries(
    project: Path,
    bin_dir: Path,
    args_log: Path,
    *,
    finding: bool = False,
) -> tuple[subprocess.CompletedProcess[str], subprocess.CompletedProcess[str]]:
    env = offline_env(
        {
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "DEVBASE_FAKE_ARGS_LOG": str(args_log),
            "DEVBASE_FAKE_FINDING": "1" if finding else "0",
        }
    )
    actionlint = run_command(
        ["/bin/sh", "-c", "actionlint -no-color -shellcheck= -pyflakes="],
        cwd=project,
        env=env,
    )
    zizmor = run_command(
        [
            "/bin/sh",
            "-c",
            "zizmor --offline --format plain --no-progress --color never .github/workflows",
        ],
        cwd=project,
        env=env,
    )
    return actionlint, zizmor


class TemplatePresenceAndShapeTests(unittest.TestCase):
    def test_exact_managed_templates_exist_with_managed_headers(self) -> None:
        actual = {
            path.relative_to(REPO).as_posix()
            for path in TEMPLATE_ROOT.glob("**/*.tmpl")
            if path.is_file()
        }
        self.assertEqual(actual, set(DESTINATIONS.values()))
        for destination, source in DESTINATIONS.items():
            with self.subTest(destination=destination):
                path = REPO / source
                self.assertTrue(path.is_file())
                text = path.read_text(encoding="utf-8")
                self.assertTrue(text.startswith(MANAGED_HEADER), f"bad header in {source}")
                self.assertTrue(text.strip())
        self.assertNotIn(".github/workflows/ci.yml", DESTINATIONS)
        self.assertFalse(list(TEMPLATE_ROOT.rglob("ci.yml*")))

    def test_rendered_templates_have_no_placeholders(self) -> None:
        for source, text in all_template_texts().items():
            with self.subTest(source=source):
                self.assertNotIn("@@", text)

    def test_published_workflows_change_only_the_setup_reference(self) -> None:
        for destination in WORKFLOW_SOURCES:
            local = read_template(destination)
            published = read_template(destination, publish=True)
            self.assertEqual(published.count("uses: $/.github/actions/devbase-setup\n"), 1)
            self.assertEqual(
                published,
                local.replace(
                    f"{LOCAL_SETUP_REF}  {LOCAL_REF_COMMENT}", "$/.github/actions/devbase-setup"
                ),
            )

    def test_workflow_templates_are_workflow_call_only(self) -> None:
        for destination, source in WORKFLOW_SOURCES.items():
            with self.subTest(destination=destination):
                text = read_template(destination)
                on_keys = [
                    key
                    for key, _value in mapping_from_block(top_level_block(text, "on"), 2).items()
                ]
                self.assertEqual(on_keys, ["workflow_call"], source)
                self.assertNotRegex(
                    text,
                    r"(?m)^\s+(push|pull_request|pull_request_target|schedule|release|"
                    r"workflow_dispatch|workflow_run):",
                )

    def test_workflows_have_no_gate_weakening_controls(self) -> None:
        for destination in WORKFLOW_SOURCES:
            text = read_template(destination)
            with self.subTest(destination=destination):
                lowered = text.lower()
                self.assertNotIn("write-all", lowered)
                self.assertNotIn("continue-on-error", lowered)
                self.assertNotIn("|| true", lowered)
                self.assertNotIn("set +e", lowered)

    def test_templates_contain_no_secret_or_token_references(self) -> None:
        for source, text in all_template_texts().items():
            lowered = text.lower()
            with self.subTest(source=source):
                self.assertNotIn("secrets.", lowered)
                self.assertNotIn("github.token", lowered)
                self.assertNotIn("github_token", lowered)
                self.assertNotRegex(text, r"(?i)\b(password|api_key|access_key)\s*[:=]")
                self.assertNotIn("BEGIN PRIVATE KEY", text)


class PinPermissionAndSetupShapeTests(unittest.TestCase):
    def test_external_actions_are_pinned_to_exact_sha_and_version_comments(self) -> None:
        used: set[tuple[str, str, str]] = set()
        uses_re = re.compile(r"^\s*uses:\s*(?P<value>\S+)(?P<rest>.*)$")
        for source, text in all_template_texts().items():
            for line in text.splitlines():
                match = uses_re.match(line)
                if not match:
                    continue
                value = match.group("value")
                rest = match.group("rest").strip()
                if value.startswith("./"):
                    continue
                with self.subTest(source=source, use=value):
                    action, separator, sha = value.partition("@")
                    self.assertEqual(separator, "@")
                    self.assertRegex(sha, r"^[0-9a-f]{40}$")
                    comment = re.fullmatch(r"# v(\d+\.\d+\.\d+)", rest)
                    self.assertIsNotNone(comment, f"missing exact version comment: {line!r}")
                    assert comment is not None
                    version = f"v{comment.group(1)}"
                    self.assertIn(action, ACTION_PINS)
                    self.assertEqual(ACTION_PINS[action], (version, sha))
                    used.add((action, version, sha))
        self.assertEqual(used, {(name, *pin) for name, pin in ACTION_PINS.items()})

    def test_local_action_references_use_zizmor_ignore_comment(self) -> None:
        local_uses = 0
        uses_re = re.compile(r"^\s*uses:\s*(?P<value>\S+)(?P<rest>.*)$")
        for destination in WORKFLOW_SOURCES:
            text = read_template(destination)
            for line in text.splitlines():
                match = uses_re.match(line)
                if not match or not match.group("value").startswith("./"):
                    continue
                local_uses += 1
                with self.subTest(destination=destination, line=line):
                    self.assertEqual(match.group("value"), LOCAL_SETUP_REF)
                    self.assertEqual(match.group("rest").strip(), LOCAL_REF_COMMENT)
        self.assertEqual(local_uses, len(WORKFLOW_SOURCES))

    def test_workflows_use_least_privilege_permissions(self) -> None:
        for destination in WORKFLOW_SOURCES:
            text = read_template(destination)
            top = mapping_from_block(top_level_block(text, "permissions"), 2)
            with self.subTest(destination=destination):
                self.assertEqual(top, {"contents": "read"})

        docs_site = read_template(".github/workflows/devbase-docs-site.yml")
        build_permissions = nested_mapping(job_block(docs_site, "build"), "permissions", 4)
        deploy_job = job_block(docs_site, "deploy")
        deploy_permissions = nested_mapping(deploy_job, "permissions", 4)
        self.assertEqual(build_permissions, {"contents": "read", "pages": "read"})
        self.assertEqual(deploy_permissions, {"pages": "write", "id-token": "write"})
        self.assertEqual(
            nested_mapping(deploy_job, "environment", 4),
            {
                "name": "github-pages",
                "url": "${{ steps.deployment.outputs.page_url }}",
            },
        )

    def test_concurrency_timeouts_and_checkout_credentials(self) -> None:
        for destination in WORKFLOW_SOURCES:
            filename = Path(destination).name
            text = read_template(destination)
            concurrency = mapping_from_block(top_level_block(text, "concurrency"), 2)
            with self.subTest(destination=destination, setting="concurrency"):
                self.assertIn(filename.removesuffix(".yml"), concurrency["group"])
                self.assertEqual(concurrency["cancel-in-progress"], EXPECTED_CANCEL[filename])

            for job_name, timeout in EXPECTED_TIMEOUTS[filename].items():
                with self.subTest(destination=destination, job=job_name):
                    block = job_block(text, job_name)
                    match = re.search(r"(?m)^    timeout-minutes:\s*(\d+)\s*$", block)
                    self.assertIsNotNone(match)
                    assert match is not None
                    self.assertEqual(int(match.group(1)), timeout)

            checkout_count = len(re.findall(r"(?m)^\s+uses: actions/checkout@", text))
            persist_count = len(re.findall(r"(?m)^\s+persist-credentials: false\s*$", text))
            self.assertEqual(checkout_count, persist_count)
            self.assertGreaterEqual(checkout_count, 1)

    def test_setup_action_installs_pinned_mise_and_states_base_source_checkout(self) -> None:
        text = read_template(".github/actions/devbase-setup/action.yml")
        lower = text.lower()
        self.assertIn(
            "checks out the pinned public DevBase base commit",
            text,
        )
        self.assertNotIn("without fetching", lower)
        self.assertNotIn("no remote fetch", lower)
        self.assertIn("mise-version:", text)
        self.assertIn('default: "2026.12.11"', text)
        self.assertIn("version: ${{ inputs.mise-version }}", text)
        self.assertIn("cache: true", text)
        self.assertIn(f"uses: jdx/mise-action@{ACTION_PINS['jdx/mise-action'][1]}", text)
        self.assertIn("verify-sync:", text)

    def test_setup_action_enforces_public_https_url_commit_and_no_token(self) -> None:
        text = read_template(".github/actions/devbase-setup/action.yml")
        lower = text.lower()
        self.assertIn(CANONICAL_URL, text)
        self.assertNotIn("http://", text)
        self.assertIn(r"[0-9a-f]{40}|[0-9a-f]{64}", text)
        self.assertIn("GIT_TERMINAL_PROMPT=0", text)
        self.assertIn("-c credential.helper=", text)
        self.assertGreaterEqual(text.count("GIT_TERMINAL_PROMPT=0"), 4)
        self.assertGreaterEqual(text.count("-c credential.helper="), 4)
        self.assertNotIn("secrets.", lower)
        self.assertNotIn("github.token", lower)
        self.assertIn('--devbase "$DEVBASE_SOURCE"', text)
        self.assertIn("checkout -q --detach", text)
        self.assertIn("--no-tags", text)
        for forbidden in ("refs/heads", "refs/tags", "origin main", "origin master"):
            self.assertNotIn(forbidden, text)

    def test_setup_action_resolves_exact_cache_key_and_pinned_sync(self) -> None:
        text = read_template(".github/actions/devbase-setup/action.yml")
        resolve = extract_step_run(text, "Resolve pinned public DevBase base source")
        checkout = extract_step_run(text, "Check out pinned public DevBase base commit")
        check = extract_step_run(text, "Check managed DevBase files")
        sync = extract_step_run(text, "Verify pinned DevBase sync is a no-op")
        self.assertIn("hashlib.sha256", resolve)
        self.assertIn('f"{url}\\n{commit}"', resolve)
        self.assertIn("RUNNER_TEMP", resolve)
        self.assertIn("devbase-base", resolve)
        self.assertIn("rev-parse HEAD", checkout)
        self.assertIn("verification failed", checkout)
        self.assertIn(
            'python3 -I -B "$DEVBASE_SOURCE/scripts/devbase.py" check --project . --devbase "$DEVBASE_SOURCE"',
            check,
        )
        self.assertIn(
            'python3 -I -B "$DEVBASE_SOURCE/scripts/devbase.py" sync --project . --devbase "$DEVBASE_SOURCE"',
            sync,
        )
        self.assertIn('"$output" != "No changes"', sync)
        self.assertIn("clean no-op state", sync)


class TierMappingTests(unittest.TestCase):
    def test_fast_pre_push_and_full_map_to_local_tiers(self) -> None:
        fast = read_template(".github/workflows/devbase-fast.yml")
        pre_push = read_template(".github/workflows/devbase-pre-push.yml")
        full = read_template(".github/workflows/devbase-full.yml")
        self.assertIn("task --offline fast", fast)
        self.assertNotIn("task --offline full", fast)
        self.assertIn("task --offline pre-push", pre_push)
        self.assertNotIn("task --offline full", pre_push)
        self.assertIn("task --offline full", full)
        self.assertIn("task --offline dev:check", full)
        self.assertIn("task --offline --silent dev:measure > devbase-measure.json", full)
        self.assertIn("name: devbase-measure", full)
        self.assertIn("path: devbase-measure.json", full)
        self.assertIn("if-no-files-found: error", full)
        self.assertIn("retention-days: 7", full)
        self.assertLess(full.index("task --offline full"), full.index("task --offline dev:check"))
        self.assertLess(
            full.index("task --offline dev:check"),
            full.index("task --offline --silent dev:measure > devbase-measure.json"),
        )
        for text in (fast, pre_push, full):
            self.assertIn("uses: ./.github/actions/devbase-setup", text)

    def test_full_workflow_runs_complete_fail_closed_gate(self) -> None:
        full = read_template(".github/workflows/devbase-full.yml")
        self.assertGreaterEqual(full.count("set -euo pipefail"), 3)
        self.assertIn("task --offline full", full)
        self.assertNotIn("task --offline fast", full)
        self.assertNotIn("|| true", full)
        self.assertNotIn("continue-on-error", full)
        self.assertNotIn("if: always()", full)


class BaseSource(TypedDict):
    url: str
    commit: str


class ValidManifest(TypedDict):
    schema_version: int
    base_source: BaseSource
    runtime_sha256: str


class BaseSourceSetupValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-ci-validation-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.action_text = read_template(".github/actions/devbase-setup/action.yml")
        self.resolve_script = extract_step_run(
            self.action_text, "Resolve pinned public DevBase base source"
        )
        self.real_git = shutil.which("git")
        self.assertIsNotNone(self.real_git, "git must be available for offline fixtures")

    def valid_manifest(self, commit: str | None = None) -> ValidManifest:
        return {
            "schema_version": 3,
            "runtime_sha256": "a" * 64,
            "base_source": {
                "url": CANONICAL_URL,
                "commit": commit or ("0123456789abcdef" * 2 + "01234567"),
            },
        }

    def install_git_wrapper(self, log_path: Path) -> Path:
        assert self.real_git is not None
        wrapper_dir = self.base / "fake-bin"
        wrapper_dir.mkdir(parents=True, exist_ok=True)
        wrapper = wrapper_dir / "git"
        script = (
            "#!/bin/sh\n"
            "set -eu\n"
            'if [ -n "${DEVBASE_TEST_GIT_LOG:-}" ]; then\n'
            '  printf \'%s\\n\' "$*" >> "$DEVBASE_TEST_GIT_LOG"\n'
            "fi\n"
            'if [ -n "${DEVBASE_TEST_FAKE_HEAD:-}" ]; then\n'
            '  last=""\n'
            '  prev=""\n'
            '  for arg in "$@"; do\n'
            '    prev="$last"\n'
            '    last="$arg"\n'
            "  done\n"
            '  if [ "$prev" = "rev-parse" ] && [ "$last" = "HEAD" ]; then\n'
            "    printf '%s\\n' \"$DEVBASE_TEST_FAKE_HEAD\"\n"
            "    exit 0\n"
            "  fi\n"
            "fi\n"
            f'exec {shlex.quote(self.real_git)} "$@"\n'
        )
        wrapper.write_text(script, encoding="utf-8")
        wrapper.chmod(0o755)
        if not log_path.exists():
            log_path.write_text("", encoding="utf-8")
        return wrapper_dir

    def run_resolve(
        self,
        workspace: Path,
        runner_temp: Path,
        env_file: Path,
        wrapper_dir: Path,
        log_path: Path,
    ) -> subprocess.CompletedProcess[str]:
        env = offline_env(
            {
                "RUNNER_TEMP": str(runner_temp),
                "GITHUB_ENV": str(env_file),
                "GIT_CONFIG_GLOBAL": os.devnull,
                "PATH": f"{wrapper_dir}{os.pathsep}{os.environ['PATH']}",
                "DEVBASE_TEST_GIT_LOG": str(log_path),
            }
        )
        return run_command(["bash", "-c", self.resolve_script], cwd=workspace, env=env)

    def snapshot(self, root: Path) -> dict[str, bytes]:
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file() and ".git" not in path.relative_to(root).parts
        }

    def test_valid_base_source_validation_accepts_40_and_64_char_commits(self) -> None:
        commits = (
            "0123456789abcdef" * 2 + "01234567",
            "0123456789abcdef" * 4,
        )
        for index, commit in enumerate(commits):
            with self.subTest(commit_length=len(commit)):
                case = self.base / f"valid-{index}"
                workspace = case / "workspace"
                (workspace / ".devbase").mkdir(parents=True)
                (workspace / ".devbase" / "manifest.json").write_text(
                    json.dumps(self.valid_manifest(commit)), encoding="utf-8"
                )
                runner_temp = case / "runner-temp"
                env_file = case / "github-env"
                env_file.write_text("", encoding="utf-8")
                log_path = case / "git.log"
                wrapper_dir = self.install_git_wrapper(log_path)
                before = self.snapshot(workspace)

                proc = self.run_resolve(workspace, runner_temp, env_file, wrapper_dir, log_path)
                self.assertEqual(proc.returncode, 0, combined(proc))
                self.assertEqual(self.snapshot(workspace), before)
                self.assertEqual(log_path.read_text(encoding="utf-8"), "")

                values = {}
                for line in env_file.read_text(encoding="utf-8").splitlines():
                    key, _sep, value = line.partition("=")
                    values[key] = value
                expected_key = hashlib.sha256(f"{CANONICAL_URL}\n{commit}".encode()).hexdigest()
                checkout = Path(values["DEVBASE_BASE_CHECKOUT"])
                self.assertEqual(values["DEVBASE_BASE_URL"], CANONICAL_URL)
                self.assertEqual(values["DEVBASE_BASE_COMMIT"], commit)
                self.assertEqual(checkout.parent, runner_temp)
                self.assertTrue(checkout.name.startswith(f"devbase-base-{expected_key}-"))
                self.assertNotIn("DEVBASE_SOURCE", values)
                self.assertNotIn("DEVBASE_TASKFILE", values)

    def test_invalid_or_legacy_provenance_fails_before_git_or_writes(self) -> None:
        base_manifest = self.valid_manifest()
        invalid_payloads: list[tuple[str, str | None]] = [
            ("missing", None),
            ("malformed-json", "{not-json"),
            ("root-list", "[]"),
            (
                "schema-v1",
                json.dumps({"schema_version": 1, "profiles": ["core"], "files": {}}),
            ),
            (
                "schema-v2",
                json.dumps({"schema_version": 2, "profiles": ["core"], "files": {}}),
            ),
            ("schema-bool", json.dumps({**base_manifest, "schema_version": True})),
            ("schema-float", json.dumps({**base_manifest, "schema_version": 3.0})),
            ("schema-v4", json.dumps({**base_manifest, "schema_version": 4})),
        ]
        legacy = dict(base_manifest)
        legacy.pop("runtime_sha256")
        invalid_payloads.append(("no-runtime", json.dumps(legacy)))
        for digest in (None, 42, "a" * 63, "a" * 65, "A" * 64, "z" * 64):
            invalid_payloads.append(
                ("bad-runtime", json.dumps({**base_manifest, "runtime_sha256": digest}))
            )
        missing_base_source = dict(base_manifest)
        missing_base_source.pop("base_source")
        invalid_payloads.append(("missing-base-source", json.dumps(missing_base_source)))
        invalid_payloads.append(
            ("base-source-list", json.dumps({**base_manifest, "base_source": []}))
        )

        bad_url_cases = (
            "http://github.com/kisev/devbase.git",
            "https://user@github.com/kisev/devbase.git",
            "https://github.com/other/devbase.git",
            CANONICAL_URL + "?ref=main",
            "",
        )
        for index, url in enumerate(bad_url_cases):
            invalid_payloads.append(
                (
                    f"bad-url-{index}",
                    json.dumps(
                        {
                            **base_manifest,
                            "base_source": {
                                "url": url,
                                "commit": base_manifest["base_source"]["commit"],
                            },
                        }
                    ),
                )
            )
        invalid_payloads.append(
            (
                "missing-url",
                json.dumps(
                    {
                        **base_manifest,
                        "base_source": {"commit": base_manifest["base_source"]["commit"]},
                    }
                ),
            )
        )

        bad_commits = (
            "main",
            "HEAD",
            "v1.2.3",
            "a" * 12,
            "a" * 39,
            "a" * 41,
            "A" * 40,
            "g" * 40,
            "",
            123,
            None,
        )
        for index, commit in enumerate(bad_commits):
            invalid_payloads.append(
                (
                    f"bad-commit-{index}",
                    json.dumps(
                        {
                            **base_manifest,
                            "base_source": {"url": CANONICAL_URL, "commit": commit},
                        }
                    ),
                )
            )
        invalid_payloads.append(
            (
                "missing-commit",
                json.dumps(
                    {
                        **base_manifest,
                        "base_source": {"url": CANONICAL_URL},
                    }
                ),
            )
        )

        for index, (label, payload) in enumerate(invalid_payloads):
            with self.subTest(case=label):
                case = self.base / f"invalid-{index}"
                workspace = case / "workspace"
                (workspace / ".devbase").mkdir(parents=True)
                manifest_path = workspace / ".devbase" / "manifest.json"
                if payload is not None:
                    manifest_path.write_text(payload, encoding="utf-8")
                runner_temp = case / "runner-temp"
                env_file = case / "github-env"
                env_file.write_text("", encoding="utf-8")
                log_path = case / "git.log"
                wrapper_dir = self.install_git_wrapper(log_path)
                before = self.snapshot(workspace)

                proc = self.run_resolve(workspace, runner_temp, env_file, wrapper_dir, log_path)
                self.assertNotEqual(proc.returncode, 0, combined(proc))
                output = combined(proc)
                self.assertIn("explicit local DevBase sync/update", output)
                self.assertIn("manifest", output.lower())
                self.assertEqual(self.snapshot(workspace), before)
                self.assertEqual(log_path.read_text(encoding="utf-8"), "")
                self.assertFalse(runner_temp.exists())

    def test_missing_runner_environment_fails_closed(self) -> None:
        workspace = self.base / "missing-env-workspace"
        (workspace / ".devbase").mkdir(parents=True)
        (workspace / ".devbase" / "manifest.json").write_text(
            json.dumps(self.valid_manifest()), encoding="utf-8"
        )
        wrapper_dir = self.install_git_wrapper(self.base / "missing-env-git.log")
        env = offline_env(
            {
                "RUNNER_TEMP": "",
                "GITHUB_ENV": "",
                "PATH": f"{wrapper_dir}{os.pathsep}{os.environ['PATH']}",
            }
        )
        proc = run_command(["bash", "-c", self.resolve_script], cwd=workspace, env=env)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("RUNNER_TEMP and GITHUB_ENV", combined(proc))
        env_file = self.base / "github-env"
        for separator in ("\r", "\n"):
            env.update(RUNNER_TEMP=f"temp{separator}line", GITHUB_ENV=str(env_file))
            proc = run_command(["bash", "-c", self.resolve_script], cwd=workspace, env=env)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("RUNNER_TEMP must be a single line", combined(proc))
            self.assertFalse(env_file.exists())


class BaseSourceSetupGitFixtureTests(unittest.TestCase):
    upstream_format = "sha1"

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-ci-setup-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.action_text = read_template(".github/actions/devbase-setup/action.yml")
        real_git = shutil.which("git")
        self.assertIsNotNone(real_git, "git must be available for offline fixtures")
        assert real_git is not None
        self.real_git = str(Path(real_git).resolve())

    def _git(self, repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        proc = subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=DevBase CI Test",
                "-c",
                "user.email=devbase-ci-test@example.invalid",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            env=offline_env(),
            capture_output=True,
            text=True,
            check=False,
        )
        if check and proc.returncode != 0:
            raise AssertionError(
                f"git {' '.join(args)} failed in {repo}: {proc.stdout}\n{proc.stderr}"
            )
        return proc

    def head(self, repo: Path) -> str:
        return self._git(repo, "rev-parse", "HEAD").stdout.strip()

    def make_source(self, name: str) -> Path:
        source = self.base / f"{name}-source"
        source.mkdir(parents=True)
        for directory in (
            "scripts",
            "remote",
            "core",
            "stacks",
            "templates/hooks",
            "packs/licenses",
        ):
            shutil.copytree(
                REPO / directory, source / directory, ignore=shutil.ignore_patterns("__pycache__")
            )
        self._git(source, "init", "-q", "-b", "main", f"--object-format={self.upstream_format}")
        self._git(source, "config", "uploadpack.allowAnySHA1InWant", "true")
        self._git(source, "add", "-A")
        self._git(source, "commit", "-q", "-m", "initial fixture")
        return source

    def commit_change(self, source: Path, relative: str, content: str, message: str) -> str:
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        self._git(source, "add", "-A")
        self._git(source, "commit", "-q", "-m", message)
        return self.head(source)

    def make_project(self, source: Path, name: str) -> Path:
        project = self.base / f"{name}-project"
        project.mkdir(parents=True, exist_ok=True)
        config = (
            "[devbase]\n"
            'profiles = ["core"]\n'
            "components = []\n"
            "exclude_components = []\n"
            "extensions = []\n\n"
            "[license]\n"
            'copyright_holder = "CI Workflow Test"\n'
            'copyright_year = "2026"\n\n'
            "[overrides]\n"
            "exclude = []\n"
            "excluded_tools = []\n\n"
            "[overrides.paths]\n"
        )
        config_path = project / ".devbase" / "config.toml"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(config, encoding="utf-8")
        checks = devbase.load_profile_checks(source, None, devbase.load_config(config_path))
        (project / ".devbase/gates.toml").write_text(devbase._default_gates(checks))
        (project / "taskfile.yml").write_text(
            "version: '3'\nincludes:\n  devbase:\n"
            "    taskfile: '{{.DEVBASE_TASKFILE | default "
            '"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main"}}\'\n'
            "    flatten: true\n"
        )
        return project

    def make_fixture(self, name: str) -> tuple[Path, Path, str, dict[str, object]]:
        source = self.make_source(name)
        commit = self.head(source)
        project = self.make_project(source, name)
        sync = run_command(
            [
                sys.executable,
                str(SCRIPT),
                "sync",
                "--project",
                str(project),
                "--devbase",
                str(source),
                "--remote",
                *target_args(source),
            ],
            cwd=project,
            env=offline_env({"XDG_CACHE_HOME": str(self.base / "local-cache")}),
        )
        self.assertEqual(sync.returncode, 0, combined(sync))
        self.assertEqual(
            {path.name for path in (project / ".devbase").iterdir()},
            {"config.toml", "gates.toml", "manifest.json"},
        )
        manifest = json.loads((project / ".devbase" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["base_source"], {"url": CANONICAL_URL, "commit": commit})
        return source, project, commit, manifest

    def write_git_config(self, name: str, source: Path) -> Path:
        config = self.base / f"{name}.gitconfig"
        config.write_text(
            f'[url "{source}"]\n\tinsteadOf = {CANONICAL_URL}\n[safe]\n\tdirectory = *\n',
            encoding="utf-8",
        )
        return config

    def install_git_wrapper(self, name: str, log_path: Path) -> Path:
        wrapper_dir = self.base / f"{name}-fake-bin"
        wrapper_dir.mkdir(parents=True, exist_ok=True)
        wrapper = wrapper_dir / "git"
        script = (
            "#!/bin/sh\n"
            "set -eu\n"
            'if [ -n "${DEVBASE_TEST_GIT_LOG:-}" ]; then\n'
            '  printf \'%s\\n\' "$*" >> "$DEVBASE_TEST_GIT_LOG"\n'
            "fi\n"
            'if [ -n "${DEVBASE_TEST_FAKE_HEAD:-}" ]; then\n'
            '  last=""\n'
            '  prev=""\n'
            '  for arg in "$@"; do\n'
            '    prev="$last"\n'
            '    last="$arg"\n'
            "  done\n"
            '  if [ "$prev" = "rev-parse" ] && [ "$last" = "HEAD" ]; then\n'
            "    printf '%s\\n' \"$DEVBASE_TEST_FAKE_HEAD\"\n"
            "    exit 0\n"
            "  fi\n"
            "fi\n"
            f'exec {shlex.quote(self.real_git)} "$@"\n'
        )
        wrapper.write_text(script, encoding="utf-8")
        wrapper.chmod(0o755)
        log_path.write_text("", encoding="utf-8")
        return wrapper_dir

    def action_env(
        self,
        workspace: Path,
        runner_temp: Path,
        env_file: Path,
        git_config: Path,
        wrapper_dir: Path,
        log_path: Path,
        extra: dict[str, str] | None = None,
    ) -> dict[str, str]:
        environment = {
            "CI": "true",
            "XDG_CACHE_HOME": str(self.base / "cache"),
            "RUNNER_TEMP": str(runner_temp),
            "GITHUB_ENV": str(env_file),
            "GIT_CONFIG_GLOBAL": str(git_config),
            "PATH": f"{wrapper_dir}{os.pathsep}{os.environ['PATH']}",
            "DEVBASE_TEST_GIT_LOG": str(log_path),
        }
        if extra:
            environment.update(extra)
        return offline_env(environment)

    def run_action_script(
        self, step_name: str, workspace: Path, env: dict[str, str]
    ) -> subprocess.CompletedProcess[str]:
        script = extract_step_run(self.action_text, step_name)
        return run_command(["bash", "-c", script], cwd=workspace, env=env)

    def env_file_values(self, env_file: Path) -> dict[str, str]:
        values: dict[str, str] = {}
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator:
                values[key] = value
        return values

    def run_resolve_and_checkout(
        self,
        workspace: Path,
        runner_temp: Path,
        env_file: Path,
        env: dict[str, str],
    ) -> dict[str, str]:
        resolve = self.run_action_script(
            "Resolve pinned public DevBase base source", workspace, env
        )
        self.assertEqual(resolve.returncode, 0, combined(resolve))
        values = self.env_file_values(env_file)
        env.update(values)
        checkout = self.run_action_script(
            "Check out pinned public DevBase base commit", workspace, env
        )
        self.assertEqual(checkout.returncode, 0, combined(checkout))
        env.update(self.env_file_values(env_file))
        return self.env_file_values(env_file)

    def test_setup_checks_out_exact_commit_and_never_reuses_dirty_head(self) -> None:
        source, project, commit, _manifest = self.make_fixture("clean")
        runner_temp = self.base / "runner-temp-clean"
        env_file = self.base / "github-env-clean"
        env_file.write_text("", encoding="utf-8")
        log_path = self.base / "git-clean.log"
        wrapper_dir = self.install_git_wrapper("clean", log_path)
        git_config = self.write_git_config("clean", source)
        env = self.action_env(project, runner_temp, env_file, git_config, wrapper_dir, log_path)
        before = self.snapshot(project)

        values = self.run_resolve_and_checkout(project, runner_temp, env_file, env)
        expected_key = hashlib.sha256(f"{CANONICAL_URL}\n{commit}".encode()).hexdigest()
        checkout = Path(values["DEVBASE_BASE_CHECKOUT"])
        self.assertEqual(checkout.parent, runner_temp)
        self.assertTrue(checkout.name.startswith(f"devbase-base-{expected_key}-"))
        self.assertEqual(values["DEVBASE_SOURCE"], str(checkout))
        self.assertEqual(values["DEVBASE_TASKFILE"], str(checkout / "remote/taskfile.yml"))
        self.assertEqual(self.head(checkout), commit)
        self.assertEqual(
            self._git(checkout, "remote", "get-url", "origin").stdout.strip(),
            CANONICAL_URL,
        )
        fetch_log = log_path.read_text(encoding="utf-8")
        self.assertIn("fetch", fetch_log)
        self.assertIn("credential.helper=", fetch_log)
        self.assertIn("--no-tags", fetch_log)

        check = self.run_action_script("Check managed DevBase files", project, env)
        self.assertEqual(check.returncode, 0, combined(check))
        self.assertIn("OK", check.stdout)
        sync = self.run_action_script("Verify pinned DevBase sync is a no-op", project, env)
        self.assertEqual(sync.returncode, 0, combined(sync))
        self.assertEqual(sync.stdout.strip(), "No changes")
        task = run_command(["task", "--offline", "dev:check"], cwd=project, env=env)
        self.assertEqual(task.returncode, 0, combined(task))
        self.assertIn("OK", task.stdout)
        self.assertEqual(self.snapshot(project), before)

        log_path.write_text("", encoding="utf-8")
        (checkout / "scripts/devbase.py").write_text("raise SystemExit(99)\n")
        (checkout / "remote/taskfile.yml").write_text("dirty\n")
        self.assertEqual(self.head(checkout), commit)
        again = self.run_resolve_and_checkout(project, runner_temp, env_file, env)
        fresh = Path(again["DEVBASE_SOURCE"])
        self.assertNotEqual(fresh, checkout)
        self.assertEqual(again["DEVBASE_TASKFILE"], str(fresh / "remote/taskfile.yml"))
        self.assertIn("fetch", log_path.read_text())
        self.assertEqual(self.head(fresh), commit)
        check_again = self.run_action_script("Check managed DevBase files", project, env)
        self.assertEqual(check_again.returncode, 0, combined(check_again))
        sync_again = self.run_action_script("Verify pinned DevBase sync is a no-op", project, env)
        self.assertEqual(sync_again.returncode, 0, combined(sync_again))
        self.assertEqual(sync_again.stdout.strip(), "No changes")
        self.assertEqual(self.snapshot(project), before)

    def test_setup_recreates_cache_when_head_does_not_match_commit(self) -> None:
        source, project, old_commit, _manifest = self.make_fixture("stale-cache")
        new_commit = self.commit_change(source, "notes.txt", "newer base\n", "newer base")
        self.assertNotEqual(old_commit, new_commit)

        runner_temp = self.base / "runner-temp-stale"
        expected_key = hashlib.sha256(f"{CANONICAL_URL}\n{old_commit}".encode()).hexdigest()
        checkout = runner_temp / "devbase-base" / expected_key
        clone = run_command(
            ["git", "clone", "-q", str(source), str(checkout)],
            cwd=self.base,
            env=offline_env(),
        )
        self.assertEqual(clone.returncode, 0, combined(clone))
        self._git(checkout, "checkout", "-q", "--detach", new_commit)
        self.assertEqual(self.head(checkout), new_commit)
        marker = checkout / "stale-marker.txt"
        marker.write_text("stale\n", encoding="utf-8")

        env_file = self.base / "github-env-stale"
        env_file.write_text("", encoding="utf-8")
        log_path = self.base / "git-stale.log"
        wrapper_dir = self.install_git_wrapper("stale", log_path)
        git_config = self.write_git_config("stale", source)
        env = self.action_env(project, runner_temp, env_file, git_config, wrapper_dir, log_path)
        before = self.snapshot(project)

        values = self.run_resolve_and_checkout(project, runner_temp, env_file, env)
        self.assertNotEqual(values["DEVBASE_SOURCE"], str(checkout))
        self.assertEqual(self.head(Path(values["DEVBASE_SOURCE"])), old_commit)
        self.assertTrue(marker.exists())
        check = self.run_action_script("Check managed DevBase files", project, env)
        self.assertEqual(check.returncode, 0, combined(check))
        self.assertEqual(self.snapshot(project), before)

    def test_setup_fails_closed_when_checked_out_commit_mismatches(self) -> None:
        source, project, commit, _manifest = self.make_fixture("mismatch")
        runner_temp = self.base / "runner-temp-mismatch"
        env_file = self.base / "github-env-mismatch"
        env_file.write_text("", encoding="utf-8")
        log_path = self.base / "git-mismatch.log"
        wrapper_dir = self.install_git_wrapper("mismatch", log_path)
        git_config = self.write_git_config("mismatch", source)
        env = self.action_env(project, runner_temp, env_file, git_config, wrapper_dir, log_path)
        before = self.snapshot(project)
        resolve = self.run_action_script("Resolve pinned public DevBase base source", project, env)
        self.assertEqual(resolve.returncode, 0, combined(resolve))
        env.update(self.env_file_values(env_file))
        wrong_commit = "b" * len(commit)
        self.assertNotEqual(wrong_commit, commit)
        env["DEVBASE_TEST_FAKE_HEAD"] = wrong_commit
        checkout = self.run_action_script(
            "Check out pinned public DevBase base commit", project, env
        )
        self.assertNotEqual(checkout.returncode, 0)
        output = combined(checkout)
        self.assertIn("verification failed", output)
        self.assertIn(commit, output)
        self.assertIn(wrong_commit, output)
        self.assertNotIn("DEVBASE_SOURCE", self.env_file_values(env_file))
        self.assertNotIn("DEVBASE_TASKFILE", self.env_file_values(env_file))
        self.assertEqual(self.snapshot(project), before)

    def test_setup_check_and_pinned_sync_fail_closed_on_drift_and_mismatch(
        self,
    ) -> None:
        source, project, _commit, _manifest = self.make_fixture("drift")
        runner_temp = self.base / "runner-temp-drift"
        env_file = self.base / "github-env-drift"
        env_file.write_text("", encoding="utf-8")
        log_path = self.base / "git-drift.log"
        wrapper_dir = self.install_git_wrapper("drift", log_path)
        git_config = self.write_git_config("drift", source)
        env = self.action_env(project, runner_temp, env_file, git_config, wrapper_dir, log_path)
        self.run_resolve_and_checkout(project, runner_temp, env_file, env)

        managed = project / ".editorconfig"
        original = managed.read_bytes()
        managed.write_text("root = true\n# local drift\n", encoding="utf-8")
        before = self.snapshot(project)
        check = self.run_action_script("Check managed DevBase files", project, env)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("MODIFIED .editorconfig", combined(check))
        self.assertEqual(self.snapshot(project), before)
        sync = self.run_action_script("Verify pinned DevBase sync is a no-op", project, env)
        self.assertNotEqual(sync.returncode, 0)
        self.assertIn("pinned CI sync requires a clean no-op state", combined(sync))
        self.assertEqual(self.snapshot(project), before)

        managed.write_bytes(original)
        manifest_path = project / ".devbase" / "manifest.json"
        original_manifest = manifest_path.read_bytes()
        mutate = json.loads(original_manifest.decode("utf-8"))
        recorded_fingerprint = mutate["base_fingerprint"]
        replacement = "0" * 64 if recorded_fingerprint != "0" * 64 else "1" * 64
        mutate["base_fingerprint"] = replacement
        manifest_path.write_text(
            json.dumps(mutate, sort_keys=True, indent=2) + "\n", encoding="utf-8"
        )
        before_mismatch = self.snapshot(project)
        check_mismatch = self.run_action_script("Check managed DevBase files", project, env)
        self.assertNotEqual(check_mismatch.returncode, 0)
        self.assertIn("STALE_BASE", combined(check_mismatch))
        self.assertEqual(self.snapshot(project), before_mismatch)
        sync_mismatch = self.run_action_script(
            "Verify pinned DevBase sync is a no-op", project, env
        )
        self.assertNotEqual(sync_mismatch.returncode, 0)
        self.assertIn("base fingerprint mismatch", combined(sync_mismatch))
        self.assertEqual(self.snapshot(project), before_mismatch)

        for field, value in (("runtime_sha256", "0" * 64), ("check_keys", [])):
            with self.subTest(field=field):
                manifest_path.write_text(
                    json.dumps({**json.loads(original_manifest), field: value})
                )
                before_mismatch = self.snapshot(project)
                for step in (
                    "Check managed DevBase files",
                    "Verify pinned DevBase sync is a no-op",
                ):
                    rejected = self.run_action_script(step, project, env)
                    self.assertNotEqual(rejected.returncode, 0, combined(rejected))
                    self.assertEqual(self.snapshot(project), before_mismatch)

    def snapshot(self, root: Path) -> dict[str, bytes]:
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file() and ".git" not in path.relative_to(root).parts
        }


class Sha256SetupGitFixtureTests(BaseSourceSetupGitFixtureTests):
    upstream_format = "sha256"


class SecurityWorkflowBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = read_template(".github/workflows/devbase-security.yml")
        self.lower = self.text.lower()

    def test_security_workflow_consumes_optional_tasks_without_license_duplication(
        self,
    ) -> None:
        self.assertIn("task --offline dev:check-security-secrets", self.text)
        self.assertIn("task --offline dev:check-security-vulnerabilities", self.text)
        self.assertNotIn(".devbase/taskfile.yml", self.text)
        self.assertNotIn("core.secrets", self.lower)
        self.assertNotIn("core.vulnerabilities", self.lower)
        for forbidden in (
            "dev:check-core-license-policy",
            "packs/licenses",
            "license_policy",
            "licenses --project",
        ):
            self.assertNotIn(forbidden, self.lower)
        self.assertNotIn("gitleaks", self.lower)
        self.assertNotIn("--scanners", self.text)
        self.assertNotIn("task dev:check-ci-actionlint", self.lower)
        self.assertNotIn("task dev:check-ci-zizmor", self.lower)
        self.assertNotRegex(self.text, r"(?m)^\s+actionlint\s")
        self.assertNotRegex(self.text, r"(?m)^\s+zizmor\s")

    def test_security_prerequisite_fails_closed_when_tasks_are_missing(self) -> None:
        script = extract_step_run(self.text, "Verify optional security profile prerequisite")
        with tempfile.TemporaryDirectory(prefix="devbase-security-prereq-") as tmp:
            project = Path(tmp)
            manifest = project / ".devbase/manifest.json"
            manifest.parent.mkdir()
            selected = ["security.secrets", "security.vulnerabilities"]
            manifest.write_text(json.dumps({"components": selected, "check_keys": []}))
            missing = run_command(["bash", "-c", script], cwd=project, env=offline_env())
            self.assertNotEqual(missing.returncode, 0)
            output = combined(missing)
            self.assertIn("optional security profile prerequisite", output)
            self.assertIn("dev:check-security-secrets", output)
            self.assertIn("dev:check-security-vulnerabilities", output)

            valid = {"components": selected, "check_keys": selected}
            manifest.write_text(json.dumps(valid))
            present = run_command(["bash", "-c", script], cwd=project, env=offline_env())
            self.assertEqual(present.returncode, 0, combined(present))
            for field in valid:
                for bad in ([selected[0]], [selected[1]], None, " ".join(selected)):
                    with self.subTest(field=field, bad=bad):
                        manifest.write_text(json.dumps({**valid, field: bad}))
                        excluded = run_command(
                            ["bash", "-c", script], cwd=project, env=offline_env()
                        )
                        self.assertNotEqual(excluded.returncode, 0)

    def test_full_provisions_only_selected_vulnerabilities_before_gate(self) -> None:
        full = read_template(".github/workflows/devbase-full.yml")
        step = "Provision Trivy database for selected full checks"
        script = extract_step_run(full, step)
        self.assertLess(full.index(step), full.index("task --offline full"))
        with tempfile.TemporaryDirectory(prefix="devbase-full-security-") as tmp:
            project = Path(tmp)
            manifest = project / ".devbase/manifest.json"
            manifest.parent.mkdir()
            github_env = project / "env"
            trivy = project / "trivy"
            trivy.write_text(
                '#!/bin/sh\nset -eu\n[ "$*" = "fs --download-db-only --cache-dir $TRIVY_CACHE_DIR ." ]\n'
                'mkdir -p "$TRIVY_CACHE_DIR"\ntouch "$TRIVY_CACHE_DIR/db"\n'
            )
            trivy.chmod(0o755)
            env = offline_env(
                {"RUNNER_TEMP": tmp, "GITHUB_ENV": str(github_env), "PATH": f"{tmp}:/usr/bin:/bin"}
            )
            manifest.write_text(
                json.dumps({"components": ["security.secrets"], "check_keys": ["security.secrets"]})
            )
            skip = run_command(["bash", "-c", script], cwd=project, env=env)
            self.assertEqual(skip.returncode, 0, combined(skip))
            self.assertFalse(github_env.exists())
            vuln = ["security.vulnerabilities"]
            for components, keys in ((vuln, []), ([], vuln)):
                manifest.write_text(json.dumps({"components": components, "check_keys": keys}))
                mismatch = run_command(["bash", "-c", script], cwd=project, env=env)
                self.assertNotEqual(mismatch.returncode, 0)
                self.assertFalse(github_env.exists())
            manifest.write_text(json.dumps({"components": vuln, "check_keys": vuln}))
            selected = run_command(["bash", "-c", script], cwd=project, env=env)
            self.assertEqual(selected.returncode, 0, combined(selected))
            self.assertEqual(github_env.read_text(), f"TRIVY_CACHE_DIR={tmp}/devbase-trivy\n")
            trivy.write_text("#!/bin/sh\nexit 1\n")
            failed = run_command(["bash", "-c", script], cwd=project, env=env)
            self.assertNotEqual(failed.returncode, 0)

    def test_security_trivy_cache_boundary_is_online_then_offline(self) -> None:
        provisioning = extract_step_run(self.text, "Provision Trivy vulnerability database")
        self.assertIn('trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .', provisioning)
        self.assertIn('"$TRIVY_CACHE_DIR"', provisioning)
        self.assertIn("was not populated", provisioning)
        self.assertIn("set -euo pipefail", provisioning)
        self.assertIn("path: .cache/trivy", self.text)
        self.assertIn("TRIVY_CACHE_DIR: ${{ github.workspace }}/.cache/trivy", self.text)
        self.assertIn(f"uses: actions/cache@{ACTION_PINS['actions/cache'][1]}", self.text)
        self.assertIn(
            f"uses: actions/cache@{ACTION_PINS['actions/cache'][1]}"
            f"  # {ACTION_PINS['actions/cache'][0]}",
            self.text,
        )
        self.assertNotIn("trivy image", self.text)
        security_task = self.text.index("task --offline dev:check-security-secrets")
        vulnerability_task = self.text.index("task --offline dev:check-security-vulnerabilities")
        provisioning_index = self.text.index("trivy fs --download-db-only")
        self.assertLess(
            self.text.index("Verify optional security profile prerequisite"), provisioning_index
        )
        self.assertLess(provisioning_index, security_task)
        self.assertLess(provisioning_index, vulnerability_task)
        self.assertIn("Run vulnerability scanning task offline", self.text)
        vulnerability_step = extract_step_run(self.text, "Run vulnerability scanning task offline")
        self.assertIn("task --offline dev:check-security-vulnerabilities", vulnerability_step)
        self.assertIn("set -euo pipefail", vulnerability_step)


class CiCheckCommandExecutionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-ci-check-commands-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.project = self.base / "project"
        (self.project / ".devbase").mkdir(parents=True)
        config = (
            "[devbase]\n"
            'profiles = ["core", "ci"]\n'
            "components = []\n"
            "exclude_components = []\n"
            f"source = {json.dumps(str(REPO))}\n"
            "extensions = []\n\n"
            "[license]\n"
            'copyright_holder = "DevBase CI Check Test"\n'
            'copyright_year = "2026"\n\n'
            "[overrides]\n"
            "exclude = []\n"
            "excluded_tools = []\n\n"
            "[overrides.paths]\n"
        )
        (self.project / ".devbase" / "config.toml").write_text(config, encoding="utf-8")
        sync = run_command(
            [sys.executable, str(SCRIPT), "sync", "--project", str(self.project)],
            cwd=self.project,
            env=offline_env(),
        )
        self.assertEqual(sync.returncode, 0, combined(sync))
        self.assertFalse((self.project / ".devbase/taskfile.yml").exists())
        self.bin_dir = self.base / "fake-bin"
        write_fake_ci_lint_binaries(self.bin_dir)
        self.args_log = self.base / "args.log"
        self.args_log.write_text("", encoding="utf-8")

    def run_check(
        self,
        name: str,
        *,
        path: str | None = None,
        finding: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        env = offline_env(
            {
                "PATH": path
                if path is not None
                else f"{self.bin_dir}{os.pathsep}{os.environ['PATH']}",
                "DEVBASE_FAKE_ARGS_LOG": str(self.args_log),
                "DEVBASE_FAKE_FINDING": "1" if finding else "0",
            }
        )
        return run_command(
            [
                sys.executable,
                "-I",
                "-B",
                str(SCRIPT),
                "run-check",
                f"dev:check-ci-{name}",
                "--project",
                ".",
                "--devbase",
                str(REPO),
            ],
            cwd=self.project,
            env=env,
        )

    def test_runtime_ci_tasks_execute_exact_commands_with_fake_binaries(self) -> None:
        for name in CI_EXPECTED_COMMANDS:
            with self.subTest(tool=name):
                self.args_log.write_text("", encoding="utf-8")
                proc = self.run_check(name)
                self.assertEqual(proc.returncode, 0, combined(proc))
                self.assertEqual(read_fake_args_log(self.args_log), [CI_EXPECTED_COMMANDS[name]])

    def test_runtime_ci_tasks_fail_closed_on_fake_findings(self) -> None:
        for name in CI_EXPECTED_COMMANDS:
            with self.subTest(tool=name):
                self.args_log.write_text("", encoding="utf-8")
                proc = self.run_check(name, finding=True)
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(read_fake_args_log(self.args_log), [CI_EXPECTED_COMMANDS[name]])
                self.assertIn("fake", combined(proc).lower())
                self.assertIn("finding", combined(proc).lower())

    def test_runtime_ci_tasks_fail_on_missing_tools_and_workflows(self) -> None:
        empty_bin = self.base / "empty-bin"
        empty_bin.mkdir()
        task = shutil.which("task")
        assert task is not None
        (empty_bin / "task").symlink_to(task)
        for name in CI_EXPECTED_COMMANDS:
            with self.subTest(case="missing-tool", tool=name):
                proc = self.run_check(name, path=str(empty_bin))
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(name, combined(proc))
                # Literal commands surface the OS error. Shell commands report Task's lookup error.
                self.assertRegex(combined(proc), r"not found|executable file|\[Errno 2\]")

        shutil.rmtree(self.project / ".github" / "workflows")
        for name in CI_EXPECTED_COMMANDS:
            with self.subTest(case="missing-workflows", tool=name):
                self.args_log.write_text("", encoding="utf-8")
                proc = self.run_check(name)
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(read_fake_args_log(self.args_log), [CI_EXPECTED_COMMANDS[name]])
                self.assertIn(".github/workflows", combined(proc))


class DocsSiteWorkflowBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = read_template(".github/workflows/devbase-docs-site.yml")
        self.lower = self.text.lower()

    def test_docs_site_permissions_outputs_and_static_steps(self) -> None:
        self.assertIn(
            "value: ${{ jobs.deploy.outputs.page_url }}",
            self.text,
        )
        deploy_job = job_block(self.text, "deploy")
        self.assertIn("page_url: ${{ steps.deployment.outputs.page_url }}", deploy_job)
        self.assertIn("name: github-pages", deploy_job)
        for required in (
            "npm ci --no-audit --no-fund",
            "npm run docs:build",
            "VITEPRESS_BASE: ${{ steps.pages.outputs.base_path }}",
            "path: docs/.vitepress/dist",
            "test -d docs/.vitepress/dist",
            "v26.15.1",
        ):
            with self.subTest(required=required):
                self.assertIn(required, self.text)
        self.assertLess(
            self.text.index("npm ci --no-audit --no-fund"), self.text.index("npm run docs:build")
        )
        self.assertLess(
            self.text.index("npm run docs:build"), self.text.index("Upload Pages artifact")
        )
        self.assertIn(
            f"uses: actions/configure-pages@{ACTION_PINS['actions/configure-pages'][1]}", self.text
        )
        self.assertIn(
            f"uses: actions/upload-pages-artifact@{ACTION_PINS['actions/upload-pages-artifact'][1]}",
            self.text,
        )
        self.assertIn(
            f"uses: actions/deploy-pages@{ACTION_PINS['actions/deploy-pages'][1]}",
            self.text,
        )

    def test_docs_site_avoids_bun_server_runtime_and_core_pins(self) -> None:
        self.assertNotRegex(self.lower, r"\bbun(?:x)?\b")
        for forbidden in (
            "vitepress dev",
            "vitepress preview",
            "npm run dev",
            "npm run preview",
            "npx serve",
            "http.server",
            "vite preview",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.lower)

        for relative in ("core/tools.toml", "mise.toml"):
            data = tomllib.loads((REPO / relative).read_text(encoding="utf-8"))
            tools = data["tools"]
            with self.subTest(file=relative):
                self.assertEqual(tools["node"], "26.15.1")
                self.assertEqual(tools["gitleaks"], "8.30.1")
                self.assertEqual(tools["trivy"], "0.77.0")
                for key in tools:
                    self.assertNotIn("vitepress", key.lower())
                    self.assertNotIn("bun", key.lower())
                self.assertNotIn("vitepress", json.dumps(tools).lower())
                self.assertNotIn("bun", json.dumps(tools).lower())


class ReleasePolicyTests(unittest.TestCase):
    def test_no_automatic_release_or_tag_workflow_is_shipped(self) -> None:
        workflow_names = {Path(destination).name for destination in WORKFLOW_SOURCES}
        self.assertEqual(
            workflow_names,
            {
                "devbase-fast.yml",
                "devbase-pre-push.yml",
                "devbase-full.yml",
                "devbase-security.yml",
                "devbase-docs-site.yml",
            },
        )
        forbidden_patterns = (
            r"\bgit\s+tag\b",
            r"\bgit\s+push\b[^\n]*--tags\b",
            r"\bgh\s+release\b",
            r"\bnpm\s+publish\b",
            r"\bcargo\s+publish\b",
            r"\btwine\s+upload\b",
            r"\bpoetry\s+publish\b",
            r"action-gh-release",
            r"actions/create-release",
            r"(?m)^\s+release:\s*$",
            r"(?m)^\s+tags:\s*$",
        )
        for destination, source in WORKFLOW_SOURCES.items():
            text = read_template(destination)
            with self.subTest(destination=destination):
                for pattern in forbidden_patterns:
                    self.assertNotRegex(text, pattern)
                self.assertNotIn("workflow_dispatch", text)
                self.assertNotIn("publish", text.lower())
                on_keys = mapping_from_block(top_level_block(text, "on"), 2)
                self.assertEqual(list(on_keys), ["workflow_call"], source)


class RenderedTemplateValidationTests(unittest.TestCase):
    def test_templates_are_valid_yaml_when_yq_is_available(self) -> None:
        yq = shutil.which("yq")
        if yq is None:
            self.skipTest("yq is not installed")
        for source, text in all_template_texts().items():
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "rendered.yml"
                path.write_text(text)
                proc = run_command(
                    [yq, "eval", ".", str(path)],
                    cwd=REPO,
                    env=offline_env(),
                )
                self.assertEqual(proc.returncode, 0, combined(proc))

    def test_rendered_templates_lint_with_offline_fake_binaries(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-ci-rendered-fake-") as tmp:
            project = Path(tmp)
            init = run_command(["git", "init", "-q", "-b", "main"], cwd=project, env=offline_env())
            self.assertEqual(init.returncode, 0, combined(init))
            for destination in DESTINATIONS:
                path = project / destination
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(read_template(destination), encoding="utf-8")

            bin_dir = project.parent / f"{project.name}-fake-bin"
            self.addCleanup(lambda: shutil.rmtree(bin_dir, ignore_errors=True))
            write_fake_ci_lint_binaries(bin_dir)
            args_log = project.parent / f"{project.name}-args.log"
            self.addCleanup(lambda: args_log.unlink(missing_ok=True))

            actionlint, zizmor = lint_project_with_fake_binaries(project, bin_dir, args_log)
            self.assertEqual(actionlint.returncode, 0, combined(actionlint))
            self.assertEqual(zizmor.returncode, 0, combined(zizmor))
            self.assertEqual(
                read_fake_args_log(args_log),
                [CI_EXPECTED_COMMANDS["actionlint"], CI_EXPECTED_COMMANDS["zizmor"]],
            )

            args_log.write_text("", encoding="utf-8")
            finding_actionlint, finding_zizmor = lint_project_with_fake_binaries(
                project, bin_dir, args_log, finding=True
            )
            self.assertNotEqual(finding_actionlint.returncode, 0)
            self.assertNotEqual(finding_zizmor.returncode, 0)
            self.assertEqual(
                read_fake_args_log(args_log),
                [CI_EXPECTED_COMMANDS["actionlint"], CI_EXPECTED_COMMANDS["zizmor"]],
            )

            shutil.rmtree(project / ".github" / "workflows")
            missing_actionlint, missing_zizmor = lint_project_with_fake_binaries(
                project, bin_dir, args_log
            )
            self.assertNotEqual(missing_actionlint.returncode, 0)
            self.assertIn(".github/workflows", combined(missing_actionlint))
            self.assertNotEqual(missing_zizmor.returncode, 0)
            self.assertIn(".github/workflows", combined(missing_zizmor))

            empty_bin = project.parent / f"{project.name}-empty-bin"
            empty_bin.mkdir()
            self.addCleanup(lambda: shutil.rmtree(empty_bin, ignore_errors=True))
            env = offline_env({"PATH": str(empty_bin)})
            missing_tool = run_command(
                ["/bin/sh", "-c", "actionlint -no-color -shellcheck= -pyflakes="],
                cwd=project,
                env=env,
            )
            self.assertNotEqual(missing_tool.returncode, 0)
            self.assertIn("not found", combined(missing_tool))

    def test_rendered_templates_validate_with_offline_linters_when_installed(self) -> None:
        for publish in (False, True):
            with self.subTest(publish=publish):
                self.check_rendered_linters(publish)

    def test_native_caller_from_docs_lints_without_local_workflows_or_actions(self) -> None:
        actionlint = find_installed_tool("actionlint")
        zizmor = find_installed_tool("zizmor")
        if actionlint is None or zizmor is None:
            self.skipTest("actionlint or zizmor is not installed")
        with tempfile.TemporaryDirectory(prefix="devbase-native-caller-") as tmp:
            project = Path(tmp)
            init = run_command(["git", "init", "-q"], cwd=project, env=offline_env())
            self.assertEqual(init.returncode, 0, combined(init))
            caller = project / ".github/workflows/ci.yml"
            caller.parent.mkdir(parents=True)
            for locale in ("en", "ru"):
                guide = (REPO / f"docs/{locale}/how-to/configure-ci.md").read_text()
                blocks = re.findall(r"```yaml\n(.*?)```", guide, re.DOTALL)
                native = [block for block in blocks if "kisev/devbase/" in block]
                self.assertEqual(len(native), 1)
                self.assertIn(
                    "uses: kisev/devbase/.github/workflows/devbase-full.yml@DEVBASE_SHA", native[0]
                )
                caller.write_text(native[0].replace("DEVBASE_SHA", "a" * 40))
                for tool, name in ((actionlint, "actionlint"), (zizmor, "zizmor")):
                    args = CI_EXPECTED_COMMANDS[name]
                    check = run_command([tool, *args], cwd=project, env=offline_env())
                    self.assertEqual(check.returncode, 0, combined(check))

    def check_rendered_linters(self, publish: bool) -> None:
        actionlint = find_installed_tool("actionlint")
        zizmor = find_installed_tool("zizmor")
        if actionlint is None or zizmor is None:
            self.skipTest("actionlint or zizmor is not installed")
        with tempfile.TemporaryDirectory(prefix="devbase-ci-rendered-") as tmp:
            project = Path(tmp)
            init = run_command(["git", "init", "-q", "-b", "main"], cwd=project, env=offline_env())
            self.assertEqual(init.returncode, 0, combined(init))
            for destination in DESTINATIONS:
                path = project / destination
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(read_template(destination, publish=publish), encoding="utf-8")
            if publish:
                shutil.copyfile(
                    REPO / ".github/actionlint.yaml", project / ".github/actionlint.yaml"
                )

            env = offline_env()
            lint = run_command(
                [actionlint, "-no-color", "-shellcheck=", "-pyflakes="],
                cwd=project,
                env=env,
            )
            self.assertEqual(lint.returncode, 0, combined(lint))
            audit = run_command(
                [
                    zizmor,
                    "--offline",
                    "--format",
                    "plain",
                    "--no-progress",
                    "--color",
                    "never",
                    ".github/workflows",
                ],
                cwd=project,
                env=env,
            )
            self.assertEqual(audit.returncode, 0, combined(audit))

            ryl = find_installed_tool("ryl")
            if ryl is not None:
                shutil.copyfile(REPO / ".ryl.toml", project / ".ryl.toml")
                ryl_result = run_command([ryl, "check", "."], cwd=project, env=env)
                self.assertEqual(ryl_result.returncode, 0, combined(ryl_result))

            if publish:
                fast = project / ".github/workflows/devbase-fast.yml"
                original = fast.read_text()
                staged = run_command([actionlint, str(fast)], cwd=project, env=env)
                self.assertEqual(staged.returncode, 0, combined(staged))
                fast.write_text(original.replace("actions/devbase-setup", "actions/missing"))
                unrelated = run_command([actionlint, str(fast)], cwd=project, env=env)
                self.assertNotEqual(unrelated.returncode, 0)
                self.assertIn("actions/missing", combined(unrelated))
                caller = fast.with_name("ci.yml")
                caller.write_text(original)
                outside = run_command([actionlint, str(caller)], cwd=project, env=env)
                self.assertNotEqual(outside.returncode, 0)
                self.assertIn("actions/devbase-setup", combined(outside))


if __name__ == "__main__":
    unittest.main()
