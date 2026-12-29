"""Offline contract tests for managed CI workflow and setup action templates."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import tomllib
from pathlib import Path

import pytest

from scripts import devbase
from tests.test_remote_includes import GitConsumerFixture

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"
TEMPLATE_ROOT = REPO / "stacks" / "ci" / "files"
CANONICAL_URL = "https://github.com/kisev/devbase.git"
MANAGED_HEADER = "# Managed by DevBase (profile: ci). Review explicit updates with git diff.\n"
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


class TestTemplatePresenceAndShape:
    def test_exact_managed_templates_exist_with_managed_headers(self, subtests) -> None:
        actual = {
            path.relative_to(REPO).as_posix()
            for path in TEMPLATE_ROOT.glob("**/*.tmpl")
            if path.is_file()
        }
        assert actual == set(DESTINATIONS.values())
        for destination, source in DESTINATIONS.items():
            with subtests.test(destination=destination):
                path = REPO / source
                assert path.is_file()
                text = path.read_text(encoding="utf-8")
                assert text.startswith(MANAGED_HEADER), f"bad header in {source}"
                assert text.strip()
        assert ".github/workflows/ci.yml" not in DESTINATIONS
        assert not list(TEMPLATE_ROOT.rglob("ci.yml*"))

    def test_rendered_templates_have_no_placeholders(self, subtests) -> None:
        for source, text in all_template_texts().items():
            with subtests.test(source=source):
                assert "@@" not in text

    def test_published_workflows_change_only_the_setup_reference(self) -> None:
        for destination in WORKFLOW_SOURCES:
            local = read_template(destination)
            published = read_template(destination, publish=True)
            assert published.count("uses: $/.github/actions/devbase-setup\n") == 1
            assert published == (
                local.replace(
                    f"{LOCAL_SETUP_REF}  {LOCAL_REF_COMMENT}", "$/.github/actions/devbase-setup"
                )
            )

    def test_workflow_templates_are_workflow_call_only(self, subtests) -> None:
        for destination, source in WORKFLOW_SOURCES.items():
            with subtests.test(destination=destination):
                text = read_template(destination)
                on_keys = [
                    key
                    for key, _value in mapping_from_block(top_level_block(text, "on"), 2).items()
                ]
                assert on_keys == ["workflow_call"], source
                assert (
                    re.search(
                        (
                            r"(?m)^\s+(push|pull_request|pull_request_target|schedule|release|"
                            r"workflow_dispatch|workflow_run):"
                        ),
                        text,
                    )
                    is None
                )

    def test_workflows_have_no_gate_weakening_controls(self, subtests) -> None:
        for destination in WORKFLOW_SOURCES:
            text = read_template(destination)
            with subtests.test(destination=destination):
                lowered = text.lower()
                assert "write-all" not in lowered
                assert "continue-on-error" not in lowered
                assert "|| true" not in lowered
                assert "set +e" not in lowered

    def test_templates_contain_no_secret_or_token_references(self, subtests) -> None:
        for source, text in all_template_texts().items():
            lowered = text.lower()
            with subtests.test(source=source):
                assert "secrets." not in lowered
                assert "github.token" not in lowered
                assert "github_token" not in lowered
                assert re.search(r"(?i)\b(password|api_key|access_key)\s*[:=]", text) is None
                assert "BEGIN PRIVATE KEY" not in text


class TestPinPermissionAndSetupShape:
    def test_external_actions_are_pinned_to_exact_sha_and_version_comments(self, subtests) -> None:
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
                with subtests.test(source=source, use=value):
                    action, separator, sha = value.partition("@")
                    assert separator == "@"
                    assert re.search(r"^[0-9a-f]{40}$", sha) is not None
                    comment = re.fullmatch(r"# v(\d+\.\d+\.\d+)", rest)
                    assert comment is not None, f"missing exact version comment: {line!r}"
                    assert comment is not None
                    version = f"v{comment.group(1)}"
                    assert action in ACTION_PINS
                    assert ACTION_PINS[action] == ((version, sha))
                    used.add((action, version, sha))
        assert used == {(name, *pin) for name, pin in ACTION_PINS.items()}

    def test_local_action_references_use_zizmor_ignore_comment(self, subtests) -> None:
        local_uses = 0
        uses_re = re.compile(r"^\s*uses:\s*(?P<value>\S+)(?P<rest>.*)$")
        for destination in WORKFLOW_SOURCES:
            text = read_template(destination)
            for line in text.splitlines():
                match = uses_re.match(line)
                if not match or not match.group("value").startswith("./"):
                    continue
                local_uses += 1
                with subtests.test(destination=destination, line=line):
                    assert match.group("value") == LOCAL_SETUP_REF
                    assert match.group("rest").strip() == LOCAL_REF_COMMENT
        assert local_uses == len(WORKFLOW_SOURCES)

    def test_workflows_use_least_privilege_permissions(self, subtests) -> None:
        for destination in WORKFLOW_SOURCES:
            text = read_template(destination)
            top = mapping_from_block(top_level_block(text, "permissions"), 2)
            with subtests.test(destination=destination):
                assert top == {"contents": "read"}

        docs_site = read_template(".github/workflows/devbase-docs-site.yml")
        build_permissions = nested_mapping(job_block(docs_site, "build"), "permissions", 4)
        deploy_job = job_block(docs_site, "deploy")
        deploy_permissions = nested_mapping(deploy_job, "permissions", 4)
        assert build_permissions == {"contents": "read", "pages": "read"}
        assert deploy_permissions == {"pages": "write", "id-token": "write"}
        assert nested_mapping(deploy_job, "environment", 4) == (
            {
                "name": "github-pages",
                "url": "${{ steps.deployment.outputs.page_url }}",
            }
        )

    def test_concurrency_timeouts_and_checkout_credentials(self, subtests) -> None:
        for destination in WORKFLOW_SOURCES:
            filename = Path(destination).name
            text = read_template(destination)
            concurrency = mapping_from_block(top_level_block(text, "concurrency"), 2)
            with subtests.test(destination=destination, setting="concurrency"):
                assert filename.removesuffix(".yml") in concurrency["group"]
                assert concurrency["cancel-in-progress"] == EXPECTED_CANCEL[filename]

            for job_name, timeout in EXPECTED_TIMEOUTS[filename].items():
                with subtests.test(destination=destination, job=job_name):
                    block = job_block(text, job_name)
                    match = re.search(r"(?m)^    timeout-minutes:\s*(\d+)\s*$", block)
                    assert match is not None
                    assert match is not None
                    assert int(match.group(1)) == timeout

            checkout_count = len(re.findall(r"(?m)^\s+uses: actions/checkout@", text))
            persist_count = len(re.findall(r"(?m)^\s+persist-credentials: false\s*$", text))
            assert checkout_count == persist_count
            assert checkout_count >= 1

    def test_setup_action_installs_pinned_mise_and_states_base_source_checkout(self) -> None:
        text = read_template(".github/actions/devbase-setup/action.yml")
        lower = text.lower()
        assert "Taskfile-pinned DevBase checkout" in text
        assert "without fetching" not in lower
        assert "no remote fetch" not in lower
        assert "mise-version:" in text
        assert 'default: "2026.12.11"' in text
        assert "version: ${{ inputs.mise-version }}" in text
        assert "cache: true" in text
        assert f"uses: jdx/mise-action@{ACTION_PINS['jdx/mise-action'][1]}" in text
        assert "verify-sync:" in text

    def test_setup_action_enforces_public_https_url_commit_and_no_token(self) -> None:
        text = read_template(".github/actions/devbase-setup/action.yml")
        lower = text.lower()
        assert CANONICAL_URL in text
        assert "http://" not in text
        assert r"[0-9a-f]{40}|[0-9a-f]{64}" in text
        assert "GIT_TERMINAL_PROMPT=0" in text
        assert '"-c", "credential.helper="' in text
        assert "secrets." not in lower
        assert "github.token" not in lower
        assert '--devbase "$DEVBASE_SOURCE"' in text
        assert '"checkout", "-q", "--detach"' in text
        assert "--no-tags" in text
        for forbidden in ("refs/heads", "refs/tags", "origin main", "origin master"):
            assert forbidden not in text

    def test_setup_action_resolves_exact_cache_key_and_pinned_sync(self) -> None:
        text = read_template(".github/actions/devbase-setup/action.yml")
        checkout = extract_step_run(text, "Verify the Taskfile and check out the pinned source")
        assert "fromYaml" in checkout
        assert "RUNNER_TEMP" in checkout
        assert "DEVBASE_TASKFILE_SHA256" in checkout
        assert "hashlib.sha256" in checkout
        assert "DEVBASE_COMMIT" in checkout
        assert "DEVBASE_REPO" in checkout
        assert ".devbase/" not in checkout
        sync = extract_step_run(text, "Verify pinned DevBase sync is a no-op")
        assert '"$output" != "No changes"' in sync


class TestTierMapping:
    def test_locked_test_preparation_is_project_specific(self) -> None:
        action = read_template(".github/actions/devbase-setup/action.yml")
        step = "Prepare locked Python test dependencies"
        assert action.index("Verify pinned DevBase sync is a no-op") < action.index(step)
        assert "inputs.prepare-tests == 'true'" in action
        command = ["bash", "-c", extract_step_run(action, step)]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = offline_env(
                {
                    "UV_CACHE_DIR": str(root / "cache"),
                    "UV_PROJECT_ENVIRONMENT": str(root / ".venv"),
                    "UV_PYTHON": sys.executable,
                    "UV_PYTHON_DOWNLOADS": "never",
                    "UV_OFFLINE": "1",
                    "VIRTUAL_ENV": "",
                }
            )
            project = root / "pyproject.toml"
            lock = root / "uv.lock"
            for content in (None, '[dependency-groups]\ndev = ["pytest"]\n'):
                if content:
                    project.write_text(content)
                result = run_command(command, root, env)
                assert result.returncode == 0, combined(result)
                assert not (root / ".venv").exists()
                assert not lock.exists()

            project.write_text(
                '[project]\nname = "sample"\nversion = "1"\nrequires-python = ">=3.12"\n'
                '[dependency-groups]\ndev = [{ include-group = "devbase-tests" }]\ndevbase-tests = []\n'
            )
            assert run_command(command, root, env).returncode != 0
            assert not lock.exists()
            locked = run_command(["uv", "lock"], root, env)
            assert locked.returncode == 0, combined(locked)
            original = lock.read_bytes()
            prepared = run_command(command, root, env)
            assert prepared.returncode == 0, combined(prepared)
            assert (root / ".venv" / "pyvenv.cfg").is_file()
            project.write_text(project.read_text().replace('version = "1"', 'version = "2"'))
            assert run_command(command, root, env).returncode != 0
            assert lock.read_bytes() == original

    def test_fast_pre_push_and_full_map_to_local_tiers(self) -> None:
        fast = read_template(".github/workflows/devbase-fast.yml")
        pre_push = read_template(".github/workflows/devbase-pre-push.yml")
        full = read_template(".github/workflows/devbase-full.yml")
        assert "task --offline fast" in fast
        assert "task --offline full" not in fast
        assert "task --offline pre-push" in pre_push
        assert "task --offline full" not in pre_push
        assert "task --offline full" in full
        assert "task --offline dev:check" in full
        assert "task --offline --silent dev:measure > devbase-measure.json" in full
        assert "name: devbase-measure" in full
        assert "path: devbase-measure.json" in full
        assert "if-no-files-found: error" in full
        assert "retention-days: 7" in full
        assert full.index("task --offline full") < full.index("task --offline dev:check")
        assert full.index("task --offline dev:check") < full.index(
            "task --offline --silent dev:measure > devbase-measure.json"
        )
        for text in (fast, pre_push, full):
            assert "uses: ./.github/actions/devbase-setup" in text
            assert text.index('prepare-tests: "true"') < text.index("task --offline")
        for tier in ("security", "docs-site"):
            assert "prepare-tests:" not in read_template(f".github/workflows/devbase-{tier}.yml")

    def test_full_workflow_runs_complete_fail_closed_gate(self) -> None:
        full = read_template(".github/workflows/devbase-full.yml")
        assert full.count("set -euo pipefail") >= 3
        assert "task --offline full" in full
        assert "task --offline fast" not in full
        assert "|| true" not in full
        assert "continue-on-error" not in full
        assert "if: always()" not in full


class TestSetupAction(GitConsumerFixture):
    @pytest.fixture(autouse=True)
    def runner(self, git_consumer):
        self.runner_dir = self.project.parent / "runner"
        self.runner_dir.mkdir()
        self.output = self.runner_dir / "env"
        self.env.update(
            CI="true",
            RUNNER_TEMP=str(self.runner_dir),
            GITHUB_ENV=str(self.output),
            GITHUB_REPOSITORY="example/project",
            GIT_DEFAULT_HASH="sha1",
        )
        self.action = read_template(".github/actions/devbase-setup/action.yml")
        self.checkout_step = "Verify the Taskfile and check out the pinned source"

    def run_step(self, name, **kwargs):
        return self.run_tool("bash", "-c", extract_step_run(self.action, name), **kwargs)

    def checkout(self, **kwargs):
        self.output.write_text("")
        self.run_step(self.checkout_step, **kwargs)
        values = dict(line.split("=", 1) for line in self.output.read_text().splitlines())
        assert set(values) == {"DEVBASE_SOURCE", "DEVBASE_TASKFILE"}
        source = Path(values["DEVBASE_SOURCE"])
        assert values["DEVBASE_TASKFILE"] == str(source / "remote/taskfile.yml")
        return source, values

    def test_ci_and_task_read_the_same_root(self):
        self.write_root()
        replacement = self.taskfile.with_name("Taskfile.yaml")
        replacement.write_bytes(self.taskfile.read_bytes())
        self.run_step(self.checkout_step, fail=True, error="Expected one regular root Taskfile")
        self.taskfile.unlink()
        self.run_tool("task", "--offline", "dev:sync", env={**self.pair, "CI": ""})
        _, pair = self.checkout()
        self.run_step("Check selected DevBase settings", env=pair)
        self.run_tool("task", "--offline", "dev:check", env=pair)

    def test_exact_clean_public_checkout_and_read_only_verification(self):
        self.write_root(components=["python.ruff"], commit=self.sha)
        # Fill initial settings from the exact adopted revision, then customize in the project.
        self.run_tool("task", "-y", "dev:sync", env={"CI": ""})
        ruff = self.project / "ruff.toml"
        ruff.write_text(ruff.read_text().replace("line-length = 100", "line-length = 120"))
        before = self.snapshot()
        trace = self.runner_dir / "trace"
        source, pair = self.checkout(env={"GIT_TRACE": str(trace)})
        assert source.parent == self.runner_dir
        key = hashlib.sha256(f"{CANONICAL_URL}\n{self.sha}".encode()).hexdigest()
        assert key in source.name
        assert self.run_tool("git", "rev-parse", "HEAD", cwd=source) == self.sha
        assert (
            self.run_tool("git", "rev-parse", "--show-object-format", cwd=source)
            == self.upstream_format
        )
        assert f"--no-tags {CANONICAL_URL} {self.sha}" in trace.read_text()
        assert not self.run_tool("git", "status", "--porcelain", "--ignored", cwd=source)
        self.env["GIT_ALLOW_PROTOCOL"] = "none"
        self.run_step("Check selected DevBase settings", env=pair)
        assert self.run_step("Verify pinned DevBase sync is a no-op", env=pair) == "No changes"
        self.run_tool("task", "--offline", "dev:check", env=pair)
        assert self.snapshot() == before
        tampered = source / "stacks/python/files/ruff.toml.tmpl"
        tampered.write_text("changed")
        for step in ("Check selected DevBase settings", "Verify pinned DevBase sync is a no-op"):
            self.run_step(step, env=pair, fail=True)
            assert self.snapshot() == before
        self.env["GIT_ALLOW_PROTOCOL"] = "file"
        second, _ = self.checkout()
        assert source != second
        assert tampered.read_text() == "changed"
        assert not self.run_tool("git", "status", "--porcelain", "--ignored", cwd=second)

    def test_wrong_include_digest_does_not_export_the_pair(self):
        self.write_root()
        digest = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        self.taskfile.write_text(self.taskfile.read_text().replace(digest, "0" * 64))
        before = self.snapshot()
        self.run_step(self.checkout_step, fail=True, error="Wrong DevBase include checksum")
        assert self.snapshot() == before
        assert not self.output.exists()

    def test_wrong_revision_and_dirty_checkout_do_not_export_the_pair(self):
        self.write_root()
        bin_dir = self.runner_dir / "bin"
        bin_dir.mkdir()
        wrapper = bin_dir / "git"
        real = shutil.which("git") or pytest.fail("missing git")
        wrapper.write_text(
            "#!/bin/sh\nset -eu\n"
            'if [ "$6" = fetch ] && [ "$MODE" = revision ]; then exec "$REAL" -C "$5" fetch -q --depth=1 --no-tags "${10}" "$ALT"; fi\nif [ "$6" = checkout ]; then\n'
            '  if [ "$MODE" = dirty ]; then touch "$5/untracked"; else\n'
            '    exec "$REAL" -C "$5" -c advice.detachedHead=false checkout -q --detach FETCH_HEAD\n'
            "  fi\n"
            'fi\nexec "$REAL" "$@"\n'
        )
        wrapper.chmod(0o755)
        before = self.snapshot()
        for mode, error in (
            ("revision", "Wrong DevBase checkout revision"),
            ("dirty", "Dirty DevBase checkout"),
        ):
            env = {
                "PATH": f"{bin_dir}:{self.env['PATH']}",
                "REAL": real,
                "MODE": mode,
                "ALT": self.sha,
            }
            self.run_step(self.checkout_step, env=env, fail=True, error=error)
            assert not self.output.exists()
            assert self.snapshot() == before

    def test_invalid_inputs_fail_before_git_or_writes(self, subtests):
        self.write_root()
        original = self.taskfile.read_text()
        trace = self.project.parent / "trace"
        for old, new in (
            (self.main, "main"),
            (self.main, "1" * 41),
            (self.main, "F" * 40),
            (CANONICAL_URL, "https://example.org/devbase.git"),
            ("    checksum: *digest\n", ""),
            ("flatten: true", "flatten: false"),
            ("ref=main", f"ref={self.sha}"),
            ("{{.DEVBASE_TASKFILE", "{{.WRONG_TASKFILE"),
        ):
            with subtests.test(value=new):
                self.taskfile.write_text(original.replace(old, new))
                before = self.snapshot()
                self.run_step(self.checkout_step, env={"GIT_TRACE": str(trace)}, fail=True)
                assert self.snapshot() == before
                assert not trace.exists()
                assert not list(self.runner_dir.iterdir())
        self.taskfile.write_text(original)
        self.run_step(self.checkout_step, env={"GITHUB_ENV": ""}, fail=True)
        assert not list(self.runner_dir.iterdir())

    def test_self_hosted_checkout_must_match_runner_commit(self):
        (self.base / "taskfile.yml").write_text(
            "version: '3'\nincludes:\n  devbase:\n"
            "    taskfile: '{{.DEVBASE_TASKFILE | default \"remote/taskfile.yml\"}}'\n"
            "    flatten: true\n"
            "vars:\n  DEVBASE_EXCLUDE_COMPONENTS: [core.gates, core.license, core.prek]\n"
        )
        self.run_tool("task", "--offline", "dev:sync", cwd=self.base, env={"CI": ""})
        self.run_tool("git", "add", ".", cwd=self.base)
        self.run_tool("git", "commit", "-qm", "test: self-hosted source", cwd=self.base)
        self.env.update(
            GITHUB_REPOSITORY="kisev/devbase", GIT_ALLOW_PROTOCOL="none", GITHUB_SHA=self.main
        )
        self.run_step(
            self.checkout_step, cwd=self.base, fail=True, error="Wrong DevBase checkout revision"
        )
        assert not self.output.exists()
        self.env["GITHUB_SHA"] = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        source, pair = self.checkout(cwd=self.base)
        assert source == self.base
        self.run_step("Check selected DevBase settings", cwd=self.base, env=pair)
        assert (
            self.run_step("Verify pinned DevBase sync is a no-op", cwd=self.base, env=pair)
            == "No changes"
        )
        self.run_tool("task", "--offline", "dev:check", cwd=self.base, env=pair)


class TestSha256SetupAction(TestSetupAction):
    upstream_format = "sha256"


class TestSecurityWorkflowBoundary(GitConsumerFixture):
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.text = read_template(".github/workflows/devbase-security.yml")
        self.lower = self.text.lower()

    def test_security_workflow_consumes_optional_tasks_without_license_duplication(
        self,
    ) -> None:
        assert "task --offline dev:check-security-secrets" in self.text
        assert "task --offline dev:check-security-vulnerabilities" in self.text
        assert ".devbase/taskfile.yml" not in self.text
        assert "core.secrets" not in self.lower
        assert "core.vulnerabilities" not in self.lower
        for forbidden in (
            "dev:check-core-license-policy",
            "packs/licenses",
            "license_policy",
            "licenses --project",
        ):
            assert forbidden not in self.lower
        assert "gitleaks" not in self.lower
        assert "--scanners" not in self.text
        assert "task dev:check-ci-actionlint" not in self.lower
        assert "task dev:check-ci-zizmor" not in self.lower
        assert re.search(r"(?m)^\s+actionlint\s", self.text) is None
        assert re.search(r"(?m)^\s+zizmor\s", self.text) is None

    def test_security_prerequisite_fails_closed_when_tasks_are_missing(self):
        script = extract_step_run(self.text, "Verify optional security profile prerequisite")
        for excluded in ("security.vulnerabilities", "security.secrets"):
            self.write_root(profiles=["security"], exclude=["core.gates", excluded])
            self.run_tool("bash", "-c", script, env=self.pair, fail=True, error=excluded)
        self.write_root(profiles=["security"])
        self.run_tool("bash", "-c", script, env=self.pair)

    def test_full_provisions_only_selected_vulnerabilities_before_gate(self):
        full = read_template(".github/workflows/devbase-full.yml")
        step = "Provision Trivy database for selected full checks"
        script = extract_step_run(full, step)
        assert full.index(step) < full.index("task --offline full")
        runner = self.project.parent / "runner"
        runner.mkdir()
        github_env = runner / "env"
        trivy = runner / "trivy"
        trivy.write_text(
            '#!/bin/sh\nset -eu\n[ "$*" = "fs --download-db-only --cache-dir $TRIVY_CACHE_DIR ." ]\n'
            'mkdir -p "$TRIVY_CACHE_DIR"\ntouch "$TRIVY_CACHE_DIR/db"\n'
        )
        trivy.chmod(0o755)
        env = {
            **self.pair,
            "RUNNER_TEMP": str(runner),
            "GITHUB_ENV": str(github_env),
            "PATH": f"{runner}:{self.env['PATH']}",
        }
        self.write_root(components=["security.secrets"])
        self.run_tool("bash", "-c", script, env=env)
        assert not github_env.exists()
        self.write_root(components=["security.unknown"])
        self.run_tool("bash", "-c", script, env=env, fail=True)
        assert not github_env.exists()
        self.write_root(components=["security.vulnerabilities"])
        self.run_tool("bash", "-c", script, env=env)
        assert github_env.read_text() == f"TRIVY_CACHE_DIR={runner}/devbase-trivy\n"
        trivy.write_text("#!/bin/sh\nexit 1\n")
        self.run_tool("bash", "-c", script, env=env, fail=True)

    def test_full_publishes_measurements_only_for_tier_adopters(self):
        full = read_template(".github/workflows/devbase-full.yml")
        script = extract_step_run(full, "Measure verification tiers")
        assert "if: steps.measure.outputs.report == 'true'" in full
        report = self.project / "devbase-measure.json"
        output = self.project.parent / "outputs"
        env = {**self.pair, "GITHUB_OUTPUT": str(output)}
        self.write_root()
        self.run_tool("bash", "-c", script, env=env)
        assert not report.exists()
        assert not output.exists()
        self.write_root(
            exclude=["core.license", "core.license-policy", "core.prek"],
            extra="""tasks:
  fast:
    cmds:
      - task: dev:check
  pre-push:
    cmds:
      - task: fast
  full:
    cmds:
      - task: pre-push
""",
        )
        self.run_tool("task", "--offline", "dev:sync", env=env)
        self.run_tool("bash", "-c", script, env=env)
        assert report.is_file() and json.loads(report.read_bytes())
        assert output.read_text() == "report=true\n"

    def test_security_trivy_cache_boundary_is_online_then_offline(self) -> None:
        provisioning = extract_step_run(self.text, "Provision Trivy vulnerability database")
        assert 'trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .' in provisioning
        assert '"$TRIVY_CACHE_DIR"' in provisioning
        assert "was not populated" in provisioning
        assert "set -euo pipefail" in provisioning
        assert "path: .cache/trivy" in self.text
        assert "TRIVY_CACHE_DIR: ${{ github.workspace }}/.cache/trivy" in self.text
        assert f"uses: actions/cache@{ACTION_PINS['actions/cache'][1]}" in self.text
        assert (
            f"uses: actions/cache@{ACTION_PINS['actions/cache'][1]}"
            f"  # {ACTION_PINS['actions/cache'][0]}"
        ) in self.text
        assert "trivy image" not in self.text
        security_task = self.text.index("task --offline dev:check-security-secrets")
        vulnerability_task = self.text.index("task --offline dev:check-security-vulnerabilities")
        provisioning_index = self.text.index("trivy fs --download-db-only")
        assert self.text.index("Verify optional security profile prerequisite") < provisioning_index
        assert provisioning_index < security_task
        assert provisioning_index < vulnerability_task
        assert "Run vulnerability scanning task offline" in self.text
        vulnerability_step = extract_step_run(self.text, "Run vulnerability scanning task offline")
        assert "task --offline dev:check-security-vulnerabilities" in vulnerability_step
        assert "set -euo pipefail" in vulnerability_step


class TestCiCheckCommandExecution(GitConsumerFixture):
    @pytest.fixture(autouse=True)
    def prepare(self, git_consumer, tmp_path):
        self.write_root(components=["ci.actionlint", "ci.zizmor"])
        self.run_tool("task", "-y", "dev:setup")
        workflows = self.project / ".github/workflows"
        workflows.mkdir(parents=True)
        (workflows / "project.yml").write_text(read_template(".github/workflows/devbase-fast.yml"))
        self.bin_dir = tmp_path / "fake-bin"
        write_fake_ci_lint_binaries(self.bin_dir)
        self.args_log = tmp_path / "args.log"
        self.args_log.write_text("")

    def run_check(self, name, *, path=None, finding=False):
        env = {
            **self.env,
            "PATH": path or f"{self.bin_dir}:{self.env['PATH']}",
            "DEVBASE_FAKE_ARGS_LOG": str(self.args_log),
            "DEVBASE_FAKE_FINDING": "1" if finding else "0",
            "GIT_ALLOW_PROTOCOL": "none",
        }
        return run_command(["task", "--offline", f"dev:check-ci-{name}"], cwd=self.project, env=env)

    def test_runtime_ci_tasks_execute_exact_commands_with_fake_binaries(self, subtests) -> None:
        for name in CI_EXPECTED_COMMANDS:
            with subtests.test(tool=name):
                self.args_log.write_text("", encoding="utf-8")
                proc = self.run_check(name)
                assert proc.returncode == 0, combined(proc)
                assert read_fake_args_log(self.args_log) == [CI_EXPECTED_COMMANDS[name]]

    def test_runtime_ci_tasks_fail_closed_on_fake_findings(self, subtests) -> None:
        for name in CI_EXPECTED_COMMANDS:
            with subtests.test(tool=name):
                self.args_log.write_text("", encoding="utf-8")
                proc = self.run_check(name, finding=True)
                assert proc.returncode != 0
                assert read_fake_args_log(self.args_log) == [CI_EXPECTED_COMMANDS[name]]
                assert "fake" in combined(proc).lower()
                assert "finding" in combined(proc).lower()

    def test_runtime_ci_tasks_fail_on_missing_tools_and_workflows(self, subtests) -> None:
        empty_bin = self.base / "empty-bin"
        empty_bin.mkdir()
        task = shutil.which("task")
        assert task is not None
        (empty_bin / "task").symlink_to(task)
        for binary in ("cat", "git", "python3"):
            (empty_bin / binary).symlink_to(shutil.which(binary) or pytest.fail(binary))
        for name in CI_EXPECTED_COMMANDS:
            with subtests.test(case="missing-tool", tool=name):
                proc = self.run_check(name, path=str(empty_bin))
                assert proc.returncode != 0
                assert name in combined(proc)
                # Literal commands surface the OS error. Shell commands report Task's lookup error.
                assert (
                    re.search(r"not found|executable file|\[Errno 2\]", combined(proc)) is not None
                )

        shutil.rmtree(self.project / ".github" / "workflows")
        for name in CI_EXPECTED_COMMANDS:
            with subtests.test(case="missing-workflows", tool=name):
                self.args_log.write_text("", encoding="utf-8")
                proc = self.run_check(name)
                assert proc.returncode != 0
                assert read_fake_args_log(self.args_log) == [CI_EXPECTED_COMMANDS[name]]
                assert ".github/workflows" in combined(proc)


class TestDocsSiteWorkflowBoundary:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.text = read_template(".github/workflows/devbase-docs-site.yml")
        self.lower = self.text.lower()

    def test_docs_site_permissions_outputs_and_static_steps(self, subtests) -> None:
        assert "value: ${{ jobs.deploy.outputs.page_url }}" in self.text
        deploy_job = job_block(self.text, "deploy")
        assert "page_url: ${{ steps.deployment.outputs.page_url }}" in deploy_job
        assert "name: github-pages" in deploy_job
        for required in (
            "npm ci --no-audit --no-fund",
            "npm run docs:build",
            "VITEPRESS_BASE: ${{ steps.pages.outputs.base_path }}",
            "path: docs/.vitepress/dist",
            "test -d docs/.vitepress/dist",
            "v26.15.1",
        ):
            with subtests.test(required=required):
                assert required in self.text
        assert self.text.index("npm ci --no-audit --no-fund") < self.text.index(
            "npm run docs:build"
        )
        assert self.text.index("npm run docs:build") < self.text.index("Upload Pages artifact")
        assert (
            f"uses: actions/configure-pages@{ACTION_PINS['actions/configure-pages'][1]}"
            in self.text
        )
        assert (
            f"uses: actions/upload-pages-artifact@{ACTION_PINS['actions/upload-pages-artifact'][1]}"
            in self.text
        )
        assert f"uses: actions/deploy-pages@{ACTION_PINS['actions/deploy-pages'][1]}" in self.text

    def test_docs_site_avoids_bun_server_runtime_and_core_pins(self, subtests) -> None:
        assert re.search(r"\bbun(?:x)?\b", self.lower) is None
        for forbidden in (
            "vitepress dev",
            "vitepress preview",
            "npm run dev",
            "npm run preview",
            "npx serve",
            "http.server",
            "vite preview",
        ):
            with subtests.test(forbidden=forbidden):
                assert forbidden not in self.lower

        for relative in ("core/tools.toml", "mise.toml"):
            data = tomllib.loads((REPO / relative).read_text(encoding="utf-8"))
            tools = data["tools"]
            with subtests.test(file=relative):
                assert tools["node"] == "26.15.1"
                assert tools["gitleaks"] == "8.30.1"
                assert tools["trivy"] == "0.77.0"
                for key in tools:
                    assert "vitepress" not in key.lower()
                    assert "bun" not in key.lower()
                assert "vitepress" not in json.dumps(tools).lower()
                assert "bun" not in json.dumps(tools).lower()


class TestReleasePolicy:
    def test_no_automatic_release_or_tag_workflow_is_shipped(self, subtests) -> None:
        workflow_names = {Path(destination).name for destination in WORKFLOW_SOURCES}
        assert workflow_names == (
            {
                "devbase-fast.yml",
                "devbase-pre-push.yml",
                "devbase-full.yml",
                "devbase-security.yml",
                "devbase-docs-site.yml",
            }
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
            with subtests.test(destination=destination):
                for pattern in forbidden_patterns:
                    assert re.search(pattern, text) is None
                assert "workflow_dispatch" not in text
                assert "publish" not in text.lower()
                on_keys = mapping_from_block(top_level_block(text, "on"), 2)
                assert list(on_keys) == ["workflow_call"], source


class TestRenderedTemplateValidation:
    def test_templates_are_valid_yaml_when_yq_is_available(self, subtests) -> None:
        yq = shutil.which("yq")
        if yq is None:
            pytest.skip("yq is not installed")
        for source, text in all_template_texts().items():
            with subtests.test(source=source), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "rendered.yml"
                path.write_text(text)
                proc = run_command(
                    [yq, "eval", ".", str(path)],
                    cwd=REPO,
                    env=offline_env(),
                )
                assert proc.returncode == 0, combined(proc)

    def test_rendered_templates_lint_with_offline_fake_binaries(self, tmp_path) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-ci-rendered-fake-") as tmp:
            project = Path(tmp)
            init = run_command(["git", "init", "-q", "-b", "main"], cwd=project, env=offline_env())
            assert init.returncode == 0, combined(init)
            for destination in DESTINATIONS:
                path = project / destination
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(read_template(destination), encoding="utf-8")

            bin_dir = tmp_path / "fake-bin"
            write_fake_ci_lint_binaries(bin_dir)
            args_log = tmp_path / "args.log"

            actionlint, zizmor = lint_project_with_fake_binaries(project, bin_dir, args_log)
            assert actionlint.returncode == 0, combined(actionlint)
            assert zizmor.returncode == 0, combined(zizmor)
            assert read_fake_args_log(args_log) == [
                CI_EXPECTED_COMMANDS["actionlint"],
                CI_EXPECTED_COMMANDS["zizmor"],
            ]

            args_log.write_text("", encoding="utf-8")
            finding_actionlint, finding_zizmor = lint_project_with_fake_binaries(
                project, bin_dir, args_log, finding=True
            )
            assert finding_actionlint.returncode != 0
            assert finding_zizmor.returncode != 0
            assert read_fake_args_log(args_log) == [
                CI_EXPECTED_COMMANDS["actionlint"],
                CI_EXPECTED_COMMANDS["zizmor"],
            ]

            shutil.rmtree(project / ".github" / "workflows")
            missing_actionlint, missing_zizmor = lint_project_with_fake_binaries(
                project, bin_dir, args_log
            )
            assert missing_actionlint.returncode != 0
            assert ".github/workflows" in combined(missing_actionlint)
            assert missing_zizmor.returncode != 0
            assert ".github/workflows" in combined(missing_zizmor)

            empty_bin = tmp_path / "empty-bin"
            empty_bin.mkdir()
            env = offline_env({"PATH": str(empty_bin)})
            missing_tool = run_command(
                ["/bin/sh", "-c", "actionlint -no-color -shellcheck= -pyflakes="],
                cwd=project,
                env=env,
            )
            assert missing_tool.returncode != 0
            assert "not found" in combined(missing_tool)

    def test_rendered_templates_validate_with_offline_linters_when_installed(
        self, subtests
    ) -> None:
        for publish in (False, True):
            with subtests.test(publish=publish):
                self.check_rendered_linters(publish)

    def test_native_caller_from_docs_lints_without_local_workflows_or_actions(self) -> None:
        actionlint = find_installed_tool("actionlint")
        zizmor = find_installed_tool("zizmor")
        if actionlint is None or zizmor is None:
            pytest.skip("actionlint or zizmor is not installed")
        with tempfile.TemporaryDirectory(prefix="devbase-native-caller-") as tmp:
            project = Path(tmp)
            init = run_command(["git", "init", "-q"], cwd=project, env=offline_env())
            assert init.returncode == 0, combined(init)
            caller = project / ".github/workflows/ci.yml"
            caller.parent.mkdir(parents=True)
            for locale in ("en", "ru"):
                guide = (REPO / f"docs/{locale}/how-to/configure-ci.md").read_text()
                blocks = re.findall(r"```yaml\n(.*?)```", guide, re.DOTALL)
                native = [block for block in blocks if "kisev/devbase/" in block]
                assert len(native) == 1
                assert (
                    "uses: kisev/devbase/.github/workflows/devbase-full.yml@DEVBASE_SHA"
                    in native[0]
                )
                caller.write_text(native[0].replace("DEVBASE_SHA", "a" * 40))
                for tool, name in ((actionlint, "actionlint"), (zizmor, "zizmor")):
                    args = CI_EXPECTED_COMMANDS[name]
                    check = run_command([tool, *args], cwd=project, env=offline_env())
                    assert check.returncode == 0, combined(check)

    def check_rendered_linters(self, publish: bool) -> None:
        actionlint = find_installed_tool("actionlint")
        zizmor = find_installed_tool("zizmor")
        if actionlint is None or zizmor is None:
            pytest.skip("actionlint or zizmor is not installed")
        with tempfile.TemporaryDirectory(prefix="devbase-ci-rendered-") as tmp:
            project = Path(tmp)
            init = run_command(["git", "init", "-q", "-b", "main"], cwd=project, env=offline_env())
            assert init.returncode == 0, combined(init)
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
            assert lint.returncode == 0, combined(lint)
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
            assert audit.returncode == 0, combined(audit)

            ryl = find_installed_tool("ryl")
            if ryl is not None:
                shutil.copyfile(REPO / ".ryl.toml", project / ".ryl.toml")
                ryl_result = run_command([ryl, "check", "."], cwd=project, env=env)
                assert ryl_result.returncode == 0, combined(ryl_result)

            if publish:
                fast = project / ".github/workflows/devbase-fast.yml"
                original = fast.read_text()
                staged = run_command([actionlint, str(fast)], cwd=project, env=env)
                assert staged.returncode == 0, combined(staged)
                fast.write_text(original.replace("actions/devbase-setup", "actions/missing"))
                unrelated = run_command([actionlint, str(fast)], cwd=project, env=env)
                assert unrelated.returncode != 0
                assert "actions/missing" in combined(unrelated)
                caller = fast.with_name("ci.yml")
                caller.write_text(original)
                outside = run_command([actionlint, str(caller)], cwd=project, env=env)
                assert outside.returncode != 0
                assert "actions/devbase-setup" in combined(outside)
