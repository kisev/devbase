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
from pathlib import Path
from typing import TypedDict

import pytest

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
        assert "checks out the pinned public DevBase base commit" in text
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
        assert "-c credential.helper=" in text
        assert text.count("GIT_TERMINAL_PROMPT=0") >= 4
        assert text.count("-c credential.helper=") >= 4
        assert "secrets." not in lower
        assert "github.token" not in lower
        assert '--devbase "$DEVBASE_SOURCE"' in text
        assert "checkout -q --detach" in text
        assert "--no-tags" in text
        for forbidden in ("refs/heads", "refs/tags", "origin main", "origin master"):
            assert forbidden not in text

    def test_setup_action_resolves_exact_cache_key_and_pinned_sync(self) -> None:
        text = read_template(".github/actions/devbase-setup/action.yml")
        resolve = extract_step_run(text, "Resolve pinned public DevBase base source")
        checkout = extract_step_run(text, "Check out pinned public DevBase base commit")
        check = extract_step_run(text, "Check managed DevBase files")
        sync = extract_step_run(text, "Verify pinned DevBase sync is a no-op")
        assert "hashlib.sha256" in resolve
        assert 'f"{url}\\n{commit}"' in resolve
        assert "RUNNER_TEMP" in resolve
        assert "devbase-base" in resolve
        assert "rev-parse HEAD" in checkout
        assert "verification failed" in checkout
        assert (
            'python3 -I -B "$DEVBASE_SOURCE/scripts/devbase.py" check --project . --devbase "$DEVBASE_SOURCE"'
            in check
        )
        assert (
            'python3 -I -B "$DEVBASE_SOURCE/scripts/devbase.py" sync --project . --devbase "$DEVBASE_SOURCE"'
            in sync
        )
        assert '"$output" != "No changes"' in sync
        assert "clean no-op state" in sync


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


class BaseSource(TypedDict):
    url: str
    commit: str


class ValidManifest(TypedDict):
    schema_version: int
    base_source: BaseSource
    runtime_sha256: str


class TestBaseSourceSetupValidation:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.base = tmp_path
        self.action_text = read_template(".github/actions/devbase-setup/action.yml")
        self.resolve_script = extract_step_run(
            self.action_text, "Resolve pinned public DevBase base source"
        )
        self.real_git = shutil.which("git")
        assert self.real_git is not None, "git must be available for offline fixtures"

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

    def test_valid_base_source_validation_accepts_40_and_64_char_commits(self, subtests) -> None:
        commits = (
            "0123456789abcdef" * 2 + "01234567",
            "0123456789abcdef" * 4,
        )
        for index, commit in enumerate(commits):
            with subtests.test(commit_length=len(commit)):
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
                assert proc.returncode == 0, combined(proc)
                assert self.snapshot(workspace) == before
                assert log_path.read_text(encoding="utf-8") == ""

                values = {}
                for line in env_file.read_text(encoding="utf-8").splitlines():
                    key, _sep, value = line.partition("=")
                    values[key] = value
                expected_key = hashlib.sha256(f"{CANONICAL_URL}\n{commit}".encode()).hexdigest()
                checkout = Path(values["DEVBASE_BASE_CHECKOUT"])
                assert values["DEVBASE_BASE_URL"] == CANONICAL_URL
                assert values["DEVBASE_BASE_COMMIT"] == commit
                assert checkout.parent == runner_temp
                assert checkout.name.startswith(f"devbase-base-{expected_key}-")
                assert "DEVBASE_SOURCE" not in values
                assert "DEVBASE_TASKFILE" not in values

    def test_invalid_or_legacy_provenance_fails_before_git_or_writes(self, subtests) -> None:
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
            with subtests.test(case=label):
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
                assert proc.returncode != 0, combined(proc)
                output = combined(proc)
                assert "explicit local DevBase sync/update" in output
                assert "manifest" in output.lower()
                assert self.snapshot(workspace) == before
                assert log_path.read_text(encoding="utf-8") == ""
                assert not runner_temp.exists()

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
        assert proc.returncode != 0
        assert "RUNNER_TEMP and GITHUB_ENV" in combined(proc)
        env_file = self.base / "github-env"
        for separator in ("\r", "\n"):
            env.update(RUNNER_TEMP=f"temp{separator}line", GITHUB_ENV=str(env_file))
            proc = run_command(["bash", "-c", self.resolve_script], cwd=workspace, env=env)
            assert proc.returncode != 0
            assert "RUNNER_TEMP must be a single line" in combined(proc)
            assert not env_file.exists()


class TestBaseSourceSetupGitFixture:
    upstream_format = "sha1"

    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.base = tmp_path
        self.action_text = read_template(".github/actions/devbase-setup/action.yml")
        real_git = shutil.which("git")
        assert real_git is not None, "git must be available for offline fixtures"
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
        assert sync.returncode == 0, combined(sync)
        assert {path.name for path in (project / ".devbase").iterdir()} == {
            "config.toml",
            "gates.toml",
            "manifest.json",
        }
        manifest = json.loads((project / ".devbase" / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["base_source"] == {"url": CANONICAL_URL, "commit": commit}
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
        assert resolve.returncode == 0, combined(resolve)
        values = self.env_file_values(env_file)
        env.update(values)
        checkout = self.run_action_script(
            "Check out pinned public DevBase base commit", workspace, env
        )
        assert checkout.returncode == 0, combined(checkout)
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
        assert checkout.parent == runner_temp
        assert checkout.name.startswith(f"devbase-base-{expected_key}-")
        assert values["DEVBASE_SOURCE"] == str(checkout)
        assert values["DEVBASE_TASKFILE"] == str(checkout / "remote/taskfile.yml")
        assert self.head(checkout) == commit
        assert self._git(checkout, "remote", "get-url", "origin").stdout.strip() == CANONICAL_URL
        fetch_log = log_path.read_text(encoding="utf-8")
        assert "fetch" in fetch_log
        assert "credential.helper=" in fetch_log
        assert "--no-tags" in fetch_log

        check = self.run_action_script("Check managed DevBase files", project, env)
        assert check.returncode == 0, combined(check)
        assert "OK" in check.stdout
        sync = self.run_action_script("Verify pinned DevBase sync is a no-op", project, env)
        assert sync.returncode == 0, combined(sync)
        assert sync.stdout.strip() == "No changes"
        task = run_command(["task", "--offline", "dev:check"], cwd=project, env=env)
        assert task.returncode == 0, combined(task)
        assert "OK" in task.stdout
        assert self.snapshot(project) == before

        log_path.write_text("", encoding="utf-8")
        (checkout / "scripts/devbase.py").write_text("raise SystemExit(99)\n")
        (checkout / "remote/taskfile.yml").write_text("dirty\n")
        assert self.head(checkout) == commit
        again = self.run_resolve_and_checkout(project, runner_temp, env_file, env)
        fresh = Path(again["DEVBASE_SOURCE"])
        assert fresh != checkout
        assert again["DEVBASE_TASKFILE"] == str(fresh / "remote/taskfile.yml")
        assert "fetch" in log_path.read_text()
        assert self.head(fresh) == commit
        check_again = self.run_action_script("Check managed DevBase files", project, env)
        assert check_again.returncode == 0, combined(check_again)
        sync_again = self.run_action_script("Verify pinned DevBase sync is a no-op", project, env)
        assert sync_again.returncode == 0, combined(sync_again)
        assert sync_again.stdout.strip() == "No changes"
        assert self.snapshot(project) == before

    def test_setup_recreates_cache_when_head_does_not_match_commit(self) -> None:
        source, project, old_commit, _manifest = self.make_fixture("stale-cache")
        new_commit = self.commit_change(source, "notes.txt", "newer base\n", "newer base")
        assert old_commit != new_commit

        runner_temp = self.base / "runner-temp-stale"
        expected_key = hashlib.sha256(f"{CANONICAL_URL}\n{old_commit}".encode()).hexdigest()
        checkout = runner_temp / "devbase-base" / expected_key
        clone = run_command(
            ["git", "clone", "-q", str(source), str(checkout)],
            cwd=self.base,
            env=offline_env(),
        )
        assert clone.returncode == 0, combined(clone)
        self._git(checkout, "checkout", "-q", "--detach", new_commit)
        assert self.head(checkout) == new_commit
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
        assert values["DEVBASE_SOURCE"] != str(checkout)
        assert self.head(Path(values["DEVBASE_SOURCE"])) == old_commit
        assert marker.exists()
        check = self.run_action_script("Check managed DevBase files", project, env)
        assert check.returncode == 0, combined(check)
        assert self.snapshot(project) == before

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
        assert resolve.returncode == 0, combined(resolve)
        env.update(self.env_file_values(env_file))
        wrong_commit = "b" * len(commit)
        assert wrong_commit != commit
        env["DEVBASE_TEST_FAKE_HEAD"] = wrong_commit
        checkout = self.run_action_script(
            "Check out pinned public DevBase base commit", project, env
        )
        assert checkout.returncode != 0
        output = combined(checkout)
        assert "verification failed" in output
        assert commit in output
        assert wrong_commit in output
        assert "DEVBASE_SOURCE" not in self.env_file_values(env_file)
        assert "DEVBASE_TASKFILE" not in self.env_file_values(env_file)
        assert self.snapshot(project) == before

    def test_setup_check_and_pinned_sync_fail_closed_on_drift_and_mismatch(
        self,
        subtests,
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
        assert check.returncode != 0
        assert "MODIFIED .editorconfig" in combined(check)
        assert self.snapshot(project) == before
        sync = self.run_action_script("Verify pinned DevBase sync is a no-op", project, env)
        assert sync.returncode != 0
        assert "pinned CI sync requires a clean no-op state" in combined(sync)
        assert self.snapshot(project) == before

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
        assert check_mismatch.returncode != 0
        assert "STALE_BASE" in combined(check_mismatch)
        assert self.snapshot(project) == before_mismatch
        sync_mismatch = self.run_action_script(
            "Verify pinned DevBase sync is a no-op", project, env
        )
        assert sync_mismatch.returncode != 0
        assert "base fingerprint mismatch" in combined(sync_mismatch)
        assert self.snapshot(project) == before_mismatch

        for field, value in (("runtime_sha256", "0" * 64), ("check_keys", [])):
            with subtests.test(field=field):
                manifest_path.write_text(
                    json.dumps({**json.loads(original_manifest), field: value})
                )
                before_mismatch = self.snapshot(project)
                for step in (
                    "Check managed DevBase files",
                    "Verify pinned DevBase sync is a no-op",
                ):
                    rejected = self.run_action_script(step, project, env)
                    assert rejected.returncode != 0, combined(rejected)
                    assert self.snapshot(project) == before_mismatch

    def snapshot(self, root: Path) -> dict[str, bytes]:
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file() and ".git" not in path.relative_to(root).parts
        }


class TestSha256SetupGitFixture(TestBaseSourceSetupGitFixture):
    upstream_format = "sha256"


class TestSecurityWorkflowBoundary:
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

    def test_security_prerequisite_fails_closed_when_tasks_are_missing(self, subtests) -> None:
        script = extract_step_run(self.text, "Verify optional security profile prerequisite")
        with tempfile.TemporaryDirectory(prefix="devbase-security-prereq-") as tmp:
            project = Path(tmp)
            manifest = project / ".devbase/manifest.json"
            manifest.parent.mkdir()
            selected = ["security.secrets", "security.vulnerabilities"]
            manifest.write_text(json.dumps({"components": selected, "check_keys": []}))
            missing = run_command(["bash", "-c", script], cwd=project, env=offline_env())
            assert missing.returncode != 0
            output = combined(missing)
            assert "optional security profile prerequisite" in output
            assert "dev:check-security-secrets" in output
            assert "dev:check-security-vulnerabilities" in output

            valid = {"components": selected, "check_keys": selected}
            manifest.write_text(json.dumps(valid))
            present = run_command(["bash", "-c", script], cwd=project, env=offline_env())
            assert present.returncode == 0, combined(present)
            for field in valid:
                for bad in ([selected[0]], [selected[1]], None, " ".join(selected)):
                    with subtests.test(field=field, bad=bad):
                        manifest.write_text(json.dumps({**valid, field: bad}))
                        excluded = run_command(
                            ["bash", "-c", script], cwd=project, env=offline_env()
                        )
                        assert excluded.returncode != 0

    def test_full_provisions_only_selected_vulnerabilities_before_gate(self) -> None:
        full = read_template(".github/workflows/devbase-full.yml")
        step = "Provision Trivy database for selected full checks"
        script = extract_step_run(full, step)
        assert full.index(step) < full.index("task --offline full")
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
            assert skip.returncode == 0, combined(skip)
            assert not github_env.exists()
            vuln = ["security.vulnerabilities"]
            for components, keys in ((vuln, []), ([], vuln)):
                manifest.write_text(json.dumps({"components": components, "check_keys": keys}))
                mismatch = run_command(["bash", "-c", script], cwd=project, env=env)
                assert mismatch.returncode != 0
                assert not github_env.exists()
            manifest.write_text(json.dumps({"components": vuln, "check_keys": vuln}))
            selected = run_command(["bash", "-c", script], cwd=project, env=env)
            assert selected.returncode == 0, combined(selected)
            assert github_env.read_text() == f"TRIVY_CACHE_DIR={tmp}/devbase-trivy\n"
            trivy.write_text("#!/bin/sh\nexit 1\n")
            failed = run_command(["bash", "-c", script], cwd=project, env=env)
            assert failed.returncode != 0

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


class TestCiCheckCommandExecution:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.base = tmp_path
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
        assert sync.returncode == 0, combined(sync)
        assert not (self.project / ".devbase/taskfile.yml").exists()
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
