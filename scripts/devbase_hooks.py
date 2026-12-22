"""Install and run the offline Lefthook entrypoint against a verified runtime."""

import hashlib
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
ACTIVE = "DEVBASE_ACTIVE_HOOK"
MIGRATION = "DEVBASE_HOOK_MIGRATION"
# Lefthook 2.3.3 Linux/mise template with the two identical executable paths
# and the final hook name substituted. Match no other shell fragments.
STOCK = "98368b7a6b6962c6d95bc2c3c737f09864b55757727c4125a1ccadea769e9e44"


def _stock(path: Path) -> bool:
    if path.is_symlink() or not path.is_file() or not os.access(path, os.X_OK):
        return False
    data = path.read_bytes()
    binaries = re.findall(
        rb"/[a-zA-Z0-9_./+-]+/installs/(?:aqua-evilmartians-)?lefthook/"
        rb"2\.3\.3/lefthook_2\.3\.3_Linux_x86_64",
        data,
    )
    if len(binaries) != 2 or binaries[0] != binaries[1] or b"/../" in binaries[0]:
        return False
    trailer = b'call_lefthook run "' + path.name.encode() + b'" "$@"\n'
    if not data.endswith(trailer):
        return False
    normalized = data.removesuffix(trailer).replace(binaries[0], b"PATH")
    return hashlib.sha256(normalized + b'call_lefthook run "HOOK" "$@"\n').hexdigest() == STOCK


def _wrapper(name: str) -> bytes:
    if name == "pre-commit":
        return HOOK
    return f"""#!/bin/sh
if [ -n "${{DEVBASE_ACTIVE_HOOK:-}}" ]; then
  echo "Recursive DevBase hook: {name}" >&2
  exit 1
fi
export DEVBASE_ACTIVE_HOOK={name}
unset GIT_DIR GIT_COMMON_DIR GIT_WORK_TREE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
flags=$(unset GIT_INDEX_FILE; exec task --offline dev:hook-check </dev/null) || exit 1
case "$flags" in
  --force) exec lefthook run {name} --no-auto-install --force -- "$@" ;;
  "") exec lefthook run {name} --no-auto-install -- "$@" ;;
  *) echo "Unexpected DevBase preflight output" >&2; exit 1 ;;
esac
""".encode()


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
        raise ValueError(f"Expected local Git hooks directory and project worktree: {hooks}")
    if hooks.is_symlink():
        raise ValueError(f"Refusing linked hooks directory: {hooks}")
    return common, hooks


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


def _unfiltered_push(group: dict) -> bool:
    # Lefthook otherwise skips even unconditional jobs when HEAD matches upstream.
    # Never force a group with project filters, file templates or unknown options.
    jobs = group.get("jobs", [])
    return (
        bool(jobs)
        and not group.keys() - {"jobs", "parallel", "piped"}
        and all(
            not job.keys() - {"name", "run", "use_stdin", "env", "fail_text"}
            and not re.search(r"\{[^}]*files[^}]*\}", job.get("run", ""))
            for job in jobs
        )
    )


def _launcher(project: Path, ref: str) -> tuple[str, bool, list[str], bool]:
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
    names = ["pre-commit", *(n for n in ("commit-msg", "pre-push") if n in data)]
    force_push = _unfiltered_push(data.get("pre-push", {}))
    return data.get("glob_matcher", ""), _stage_fixed(group), names, force_push


def _siblings(project: Path) -> None:
    records = subprocess.check_output(["git", "worktree", "list", "--porcelain", "-z"], cwd=project)
    for record in records.split(b"\0\0"):
        if not record.startswith(b"worktree "):
            continue
        sibling = Path(os.fsdecode(record.split(b"\0", 1)[0][9:]))
        if sibling == project.resolve():
            continue
        for name in (
            "taskfile.yml",
            "lefthook.yml",
            ".devbase/manifest.json",
            ".devbase/config.toml",
        ):
            path = sibling / name
            if (
                path.parent.is_symlink()
                or path.is_symlink()
                or not path.is_file()
                or not (project / name).is_file()
                or path.read_bytes() != (project / name).read_bytes()
            ):
                raise ValueError(f"Incompatible shared worktree: {path}; use an independent clone")


def _install(hooks: Path, names: list[str], mode: str) -> None:
    old = []
    for name in names:
        path = hooks / name
        if _stock(path):
            old.append(path)
        elif path.exists() or path.is_symlink():
            _check_file(path, _wrapper(name), install=False, executable=True)
    if mode == "preview":
        for name in names:
            path = hooks / name
            action = "migrate" if path in old else "keep" if path.exists() else "install"
            print(f"{action} {path}")
        return
    if old and mode != "approve":
        raise ValueError(
            f"Stock Lefthook wrapper {old[0]}; review with {MIGRATION}=preview task dev:setup"
        )
    if old:
        backup = Path(tempfile.mkdtemp(dir=hooks, prefix="devbase-previous-"))
        print(f"Previous Git hooks: {backup}")
        for path in old:
            saved = path.rename(backup / path.name)
            if not _stock(saved):
                with suppress(FileExistsError):
                    os.link(saved, path, follow_symlinks=False)
                raise ValueError(f"Hook changed during migration: {path}; review {backup}")
            _check_file(path, _wrapper(path.name), install=True, executable=True)
    for name in names:
        _check_file(hooks / name, _wrapper(name), install=True, executable=True)


def _setup(project: Path, common: Path, hooks: Path, source: Path, ref: str) -> None:
    mode = os.environ.get(MIGRATION, "")
    if mode not in ("", "preview", "approve"):
        raise ValueError(f"Expected {MIGRATION}=preview or approve")
    hook = hooks / "pre-commit"
    if (hook.exists() or hook.is_symlink()) and not _stock(hook):
        _check_file(hook, HOOK, install=False, executable=True)
    _siblings(project)
    lock = common / "devbase-setup.lock"
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError(f"Review concurrent hook installation: {lock}") from exc
    try:
        if ref:
            _remote(common, source, ref, True)
        _install(hooks, _launcher(project, ref)[2], mode)
    finally:
        lock.rmdir()


def run(command: str, project: Path, source: Path, ref: str, config: str) -> int:
    """Preserve the active Git index through both Task calls and the nested staged run."""
    if command not in {"install", "hook", "hook-check", "staged"}:
        raise ValueError(f"Unknown hook command: {command}")
    if os.environ.get("LEFTHOOK", "").lower() in {"0", "false"}:
        raise ValueError("DevBase requires Lefthook to be enabled")
    if "devbase-" in os.environ.get("LEFTHOOK_EXCLUDE", ""):
        raise ValueError("Do not exclude the DevBase launcher from Lefthook")
    common, hooks = _paths(project)
    if command == "install":
        _setup(project, common, hooks, source, ref)
        return 0
    if ref:
        _remote(common, source, ref, False)
    matcher, stage_fixed, names, force_push = _launcher(project, ref)
    # The standalone staged runner also serves isolated component checks before Git setup.
    if command != "staged":
        for name in names:
            _check_file(hooks / name, _wrapper(name), install=False, executable=True)
    if command == "hook-check":
        active = os.environ.get(ACTIVE)
        if active and active not in names:
            raise ValueError(f"No configured Lefthook group for installed hook: {active}")
        if active == "pre-push" and force_push:
            print("--force")
        return 0
    args = ["lefthook", "run", "pre-commit", "--no-auto-install"]
    # Lefthook otherwise stashes partial changes even for read-only jobs, which
    # fails on an unborn branch. Preserve explicit project stage_fixed jobs.
    if command == "staged" or not stage_fixed:
        args.append("--no-stage-fixed")
    if command == "hook":
        if os.environ.get(ACTIVE):
            raise ValueError("Recursive DevBase hook: pre-commit")
        env = dict(os.environ, DEVBASE_ACTIVE_HOOK="pre-commit")
        return subprocess.run(args, cwd=project, env=env, check=False).returncode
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
