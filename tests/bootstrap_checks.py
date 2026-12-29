"""Common checks and isolated commands for rendered DevBase projects."""

import atexit
import os
import re
import shutil
import subprocess
import sys
import tempfile
from functools import cache
from pathlib import Path

from scripts import devbase

CONVENTIONAL_TYPES = (
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "revert",
)


SECRET_PATTERNS = [
    ("aws_access_key", re.compile("AKIA" + r"[0-9A-Z]{16}")),
    ("github_token", re.compile("gh" + "[pousr]_" + r"[A-Za-z0-9]{20,}")),
    ("gitlab_token", re.compile("glpat" + "-" + r"[A-Za-z0-9_-]{20,}")),
    ("openai_style_key", re.compile("sk" + "-" + r"[A-Za-z0-9]{20,}")),
    ("slack_token", re.compile("xox" + "[baprs]" + "-" + r"[A-Za-z0-9-]{10,}")),
    ("npm_token", re.compile("npm" + "_" + r"[A-Za-z0-9]{20,}")),
    ("private_key", re.compile("-----BEGIN " + r"[A-Z ]*PRIVATE KEY-----")),
]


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
    env["no_proxy"] = ""
    for key in ("DEVBASE_HOME", "DEVBASE_ROOT_JSON", "CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
        env.pop(key, None)
    for key in ("VITEPRESS_BASE", "DOCS_BASE", "DOCS_ORIGIN"):
        env.pop(key, None)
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
        env=env or offline_env(),
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout,
    )


def combined(proc: subprocess.CompletedProcess[str]) -> str:
    return (proc.stdout or "") + (proc.stderr or "")


def snapshot_tree(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def task_block(taskfile_text: str, task_name: str) -> str:
    pattern = re.compile(rf"(?m)^  {re.escape(task_name)}:\s*$")
    match = pattern.search(taskfile_text)
    if match is None:
        raise AssertionError(f"task {task_name} not found in taskfile")
    rest = taskfile_text[match.end() :]
    next_task = re.search(r"(?m)^  \S[^\n]*:\s*$", rest)
    end = next_task.start() if next_task else len(rest)
    return match.group(0) + "\n" + rest[:end]


def task_calls(block: str) -> set[str]:
    return set(re.findall(r"(?m)^\s*-\s+task\s+--offline\s+(\S+)\s*$", block))


def expand_tasks(taskfile_text: str, task_name: str, seen: set[str] | None = None) -> set[str]:
    visited = set() if seen is None else seen
    if task_name in visited:
        return visited
    visited.add(task_name)
    try:
        block = task_block(taskfile_text, task_name)
    except AssertionError:
        return visited
    for called in task_calls(block):
        if re.search(rf"(?m)^  {re.escape(called)}:\s*$", taskfile_text):
            expand_tasks(taskfile_text, called, visited)
        else:
            visited.add(called)
    return visited


def assert_commit_rule(text: str, path: Path) -> None:
    flat = re.sub(r"\s+", " ", text).lower()
    assert "conventional commits 1.0.0" in flat, f"missing rule in {path}"
    assert "<type>[optional scope]: <description>" in text, f"missing header in {path}"
    for commit_type in CONVENTIONAL_TYPES:
        assert f"`{commit_type}`" in text, f"missing commit type {commit_type!r} in {path}"
    for needle in (
        "optional scope",
        "imperative",
        "english",
        "optional body",
        "footer",
        "breaking change",
        "secrets",
        "history rewriting",
        "documented convention",
    ):
        assert needle in flat, f"missing {needle!r} in {path}"
    assert "`!`" in text, f"missing ! breaking marker in {path}"
    assert "`BREAKING CHANGE:`" in text, f"missing BREAKING CHANGE footer in {path}"
    assert "operator" in flat or "оператор" in flat, f"missing operator-command rule in {path}"


def assert_yaml_structure(path: Path, root_keys: tuple[str, ...] = ()) -> None:
    """Assert standard-library structural validity of the YAML subset used by templates."""
    text = path.read_text(encoding="utf-8")
    assert text.strip(), f"empty YAML file: {path}"
    assert text.endswith("\n"), f"YAML file must end with a newline: {path}"
    root_seen: list[str] = []
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip(" ")
        assert "\t" not in line[: len(line) - len(stripped)], f"tab indentation in {path}:{number}"
        assert line == line.rstrip(), f"trailing whitespace in {path}:{number}"
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(stripped)
        assert indent % 2 == 0, f"invalid YAML indentation in {path}:{number}"
        if indent == 0:
            match = re.match(r"^([A-Za-z0-9_.-]+):(?:\s|$)", stripped)
            assert match is not None, f"invalid top-level YAML key in {path}:{number}"
            root_seen.append(match.group(1))
        else:
            assert (
                stripped.startswith("- ")
                or stripped.startswith('"https://raw.githubusercontent.com/kisev/devbase/')
                or re.match(r"^[A-Za-z0-9_.-]+:(?:\s|$)", stripped) is not None
            ), f"invalid indented YAML entry in {path}:{number}: {line!r}"
    for key in root_keys:
        assert key in root_seen, f"missing top-level YAML key {key!r} in {path}"
    assert len(root_seen) == len(set(root_seen)), f"duplicate top-level YAML key in {path}"


def assert_no_secrets(path: Path, text: str) -> None:
    for name, pattern in SECRET_PATTERNS:
        assert pattern.search(text) is None, f"secret pattern {name} matched in {path}"


def commit_candidate(root: Path) -> None:
    for args in (
        ["init", "-q", "--object-format=sha256"],
        ["add", "."],
        ["commit", "-qm", "test: freeze bootstrap inputs"],
    ):
        result = run_command(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args],
            root,
        )
        assert result.returncode == 0, combined(result)


def snapshot_source(path: Path) -> Path:
    """Commit this candidate in disposable Git storage, independently of the live HEAD."""
    for directory in ("scripts", "templates", "core", "remote", "stacks", "packs"):
        shutil.copytree(
            Path(__file__).resolve().parents[1] / directory,
            path / directory,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
    commit_candidate(path)
    return path


@cache
def reviewed_source() -> Path:
    """One read-only source fixture per pytest worker."""
    directory = tempfile.TemporaryDirectory(prefix="devbase-reviewed-")
    atexit.register(directory.cleanup)
    return snapshot_source(Path(directory.name))


def render_template(template: str, project: Path, *, source: Path | None = None) -> None:
    source = source or reviewed_source()
    render = run_command(
        [
            sys.executable,
            "-B",
            str(source / "scripts/bootstrap.py"),
            "render",
            template,
            "--project",
            "example-cli",
            "--holder",
            "Example Holder",
            "--year",
            "2026",
            "--output",
            str(project),
        ],
        source,
    )
    assert render.returncode == 0, combined(render)


def project_env(project: Path) -> dict[str, str]:
    source = reviewed_source()
    env = offline_env(
        {
            "DEVBASE_SOURCE": str(source),
            "DEVBASE_TASKFILE": str(source / "remote/taskfile.yml"),
            "XDG_CACHE_HOME": str(project.parent / "cache"),
            "PREK_HOME": str(project.parent / "prek"),
        }
    )
    git = run_command(["git", "init", "-q"], project, env)
    assert git.returncode == 0, combined(git)
    return env


def run_task(project: Path, env: dict[str, str], *args: str, fails: bool = False) -> str:
    result = run_command(["task", "--offline", *args], project, env)
    assert (result.returncode != 0) == fails, combined(result)
    return combined(result)


def assert_tiers(project: Path, expected: dict[str, str]) -> dict[str, list[str]]:
    """Inspect the native tasks while checking the independently specified bindings."""
    path = project / "taskfile.yml"
    root = devbase.taskfile_data(path)
    config = devbase.load_config(path)
    checks = devbase.load_profile_checks(reviewed_source(), None, config)
    assert {check.key for check in checks} == set(expected)
    assert root["vars"]["DEVBASE_REQUIRED_TASKS"] == ["test"]
    tiers = devbase.native_tiers(root, config, checks)
    for check in checks:
        assert expected[check.key] in tiers["full"]
    for tier, names in tiers.items():
        assert len(names) == len(set(names))
        for name in (
            "devbase-check",
            "prek-validate",
            "dev:check-ci-actionlint",
            "dev:check-ci-zizmor",
        ):
            assert name in names
        for name in ("test", "dev:check-core-license-policy"):
            assert (name in names) == (tier != "fast")
    return tiers
