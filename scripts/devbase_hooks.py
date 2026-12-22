"""Install and run the offline Lefthook entrypoint against a verified runtime."""

import json
import os
import re
import subprocess
import tempfile
from contextlib import suppress
from pathlib import Path

REMOTE = "remote/lefthook.yml"
URL = "https://github.com/kisev/devbase.git"
HOOK = b"#!/bin/sh\nexec task --offline dev:hook\n"


def _paths(project: Path) -> tuple[Path, Path]:
    result = subprocess.run(
        [
            "git",
            "rev-parse",
            "--path-format=absolute",
            "--git-common-dir",
            "--git-path",
            "hooks",
            "--show-toplevel",
        ],
        cwd=project,
        text=True,
        stdout=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        raise ValueError("DevBase hooks require a Git worktree")
    common, hooks, root = map(Path, result.stdout.splitlines())
    if root != project.resolve() or hooks != common / "hooks" or common.resolve() != common:
        raise ValueError("Expected local Git hooks directory and project worktree")
    if hooks.is_symlink():
        raise ValueError("Refusing linked hooks directory")
    return common, hooks / "pre-commit"


def _check_file(path: Path, expected: bytes, *, install: bool, executable: bool = False) -> None:
    if install and not path.is_symlink() and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        # Publish complete bytes without clobbering another worktree's installation.
        with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
            tmp.write(expected)
            tmp.flush()
            if executable:
                os.fchmod(tmp.fileno(), 0o755)
            with suppress(FileExistsError):
                os.link(tmp.name, path)
    if (
        path.is_symlink()
        or not path.is_file()
        or path.read_bytes() != expected
        or (executable and not os.access(path, os.X_OK))
    ):
        raise ValueError(f"Missing or conflicting {path}; review it and run task dev:setup")


def _remote(common: Path, source: Path, ref: str, install: bool) -> None:
    """Lefthook 2.3.3 resolves <repository>-<ref> in Git's common info directory."""
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9._-]*", ref):
        raise ValueError("Invalid Lefthook ref")
    cache = common / "info/lefthook-remotes" / f"devbase-{ref}"
    target = cache / REMOTE
    for directory in (common / "info", cache.parent, cache, target.parent):
        if directory.is_symlink():
            raise ValueError(f"Refusing linked Lefthook cache: {directory}")
    if cache.exists() and any(p != target.parent for p in cache.iterdir()):
        raise ValueError(f"Refusing existing Lefthook checkout: {cache}")
    _check_file(target, (source / REMOTE).read_bytes(), install=install)


def _stage_fixed(value: object) -> bool:
    if isinstance(value, dict):
        return bool(value.get("stage_fixed")) or any(_stage_fixed(v) for v in value.values())
    return isinstance(value, list) and any(_stage_fixed(v) for v in value)


def _launcher(project: Path, ref: str) -> tuple[str, bool]:
    result = subprocess.run(
        ["lefthook", "dump", "--format", "json"],
        cwd=project,
        text=True,
        stdout=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        raise ValueError("Cannot load project Lefthook configuration")
    data = json.loads(result.stdout)
    if data.get("no_auto_install") is not True:
        raise ValueError("Lefthook requires no_auto_install: true")
    if ref:
        expected = {"git_url": URL, "ref": ref, "configs": [REMOTE]}
        if expected not in data.get("remotes", []):
            raise ValueError("Expected matching DevBase Lefthook remote and ref")
    elif REMOTE not in data.get("extends", []):
        raise ValueError("Expected local DevBase Lefthook extension")
    group = data.get("pre-commit", {})
    if any(group.get(key) for key in ("skip", "only", "exclude", "files")):
        raise ValueError("Scope Lefthook filters to project jobs instead of pre-commit")
    for name, task in (("devbase-guard", "hook-check"), ("devbase-staged", "staged")):
        jobs = [job for job in group.get("jobs", []) if job.get("name") == name]
        if jobs != [{"name": name, "run": f"task --offline dev:{task}"}]:
            raise ValueError(f"Missing or invalid Lefthook job {name}; run task dev:setup")
    return data.get("glob_matcher", ""), _stage_fixed(group)


def run(command: str, project: Path, source: Path, ref: str, config: str) -> int:
    """Preserve the active Git index through both Task calls and the nested staged run."""
    if command not in {"install", "hook", "hook-check", "staged"}:
        raise ValueError(f"Unknown hook command: {command}")
    if os.environ.get("LEFTHOOK", "").lower() in {"0", "false"}:
        raise ValueError("DevBase requires Lefthook to be enabled")
    if "devbase-" in os.environ.get("LEFTHOOK_EXCLUDE", ""):
        raise ValueError("Do not exclude the DevBase launcher from Lefthook")
    common, hook = _paths(project)
    install = command == "install"
    if install and (hook.exists() or hook.is_symlink()):
        _check_file(hook, HOOK, install=False, executable=True)
    if ref:
        _remote(common, source, ref, install)
    matcher, stage_fixed = _launcher(project, ref)
    if install:
        _check_file(hook, HOOK, install=True, executable=True)
        return 0
    if command == "hook-check":
        return 0
    args = ["lefthook", "run", "pre-commit", "--no-auto-install"]
    # Lefthook otherwise stashes partial changes even for read-only jobs, which
    # fails on an unborn branch. Preserve explicit project stage_fixed jobs.
    if command == "staged" or not stage_fixed:
        args.append("--no-stage-fixed")
    if command == "hook":
        return subprocess.run(args, cwd=project, check=False).returncode
    # LEFTHOOK_CONFIG still merges lefthook-local.yml. Tag the rendered
    # jobs to avoid replaying personal jobs. --job fails on unmatched globs.
    config, count = re.subn(
        r"^    - name: ", "    - tags: devbase-runtime\n      name: ", config, flags=re.MULTILINE
    )
    if "  jobs:" not in config or count != config.count("      run:"):
        raise ValueError("Invalid rendered Lefthook jobs")
    if not count:
        return 0
    args.extend(["--tag", "devbase-runtime"])
    with tempfile.TemporaryDirectory(prefix="devbase-hooks-") as directory:
        path = Path(directory) / "lefthook.yml"
        if matcher:
            config = f"glob_matcher: {json.dumps(matcher)}\n" + config
        path.write_text(config, encoding="utf-8")
        env = dict(os.environ, LEFTHOOK_CONFIG=str(path), DEVBASE_RUNTIME=str(source.resolve()))
        env.pop("LEFTHOOK_EXCLUDE", None)
        return subprocess.run([*args, "--skip-lfs"], cwd=project, env=env, check=False).returncode
