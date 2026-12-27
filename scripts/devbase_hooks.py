"""Install and run the offline Lefthook entrypoint against a verified runtime."""

import hashlib
import json
import os
import re
import shutil
import stat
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
        raise ValueError(
            f"Refusing existing Lefthook checkout: {cache}; preserve it for owner review "
            "and use an independent clone"
        )
    _check_file(target, (source / REMOTE).read_bytes(), install=install)


def _stage_fixed(value: object) -> bool:
    if isinstance(value, dict):
        return bool(value.get("stage_fixed")) or any(_stage_fixed(v) for v in value.values())
    return isinstance(value, list) and any(_stage_fixed(v) for v in value)


# Lefthook 2.3.3 config.Sub{Files,AllFiles,StagedFiles,PushFiles}. It replaces
# these exact substrings even inside shell variables, quotes or quoted tokens.
PUSH_FILE_TEMPLATES = ("{files}", "{all_files}", "{staged_files}", "{push_files}")


def _push_entry(entry: object, *, command: bool) -> bool:
    if not isinstance(entry, dict):
        return False
    allowed = {"run", "use_stdin", "env", "fail_text", "tags"}
    if not command:
        allowed.add("name")
    if entry.keys() - allowed:
        return False
    run = entry.get("run")
    if not isinstance(run, str) or not run or any(t in run for t in PUSH_FILE_TEMPLATES):
        return False
    if "name" in entry and (not isinstance(entry["name"], str) or not entry["name"]):
        return False
    if "use_stdin" in entry and not isinstance(entry["use_stdin"], bool):
        return False
    if "fail_text" in entry and not isinstance(entry["fail_text"], str):
        return False
    if "env" in entry and (
        not isinstance(entry["env"], dict)
        or any(not isinstance(k, str) or not isinstance(v, str) for k, v in entry["env"].items())
    ):
        return False
    return "tags" not in entry or (
        isinstance(entry["tags"], list)
        and all(isinstance(tag, str) and tag for tag in entry["tags"])
    )


def _unconditional_push(group: object) -> bool:
    # Lefthook skips unconditional entries when the pushed tree has no changed files.
    # Force only a group made entirely of simple unconditional commands and/or jobs.
    if not isinstance(group, dict) or group.keys() - {"commands", "jobs", "parallel", "piped"}:
        return False
    for option in ("parallel", "piped"):
        if option in group and not isinstance(group[option], bool):
            return False
    commands = group.get("commands", {})
    jobs = group.get("jobs", [])
    if not isinstance(commands, dict) or not isinstance(jobs, list):
        return False
    if not commands and not jobs:
        return False
    return all(
        isinstance(name, str) and bool(name) and _push_entry(entry, command=True)
        for name, entry in commands.items()
    ) and all(_push_entry(job, command=False) for job in jobs)


def _launcher(project: Path, ref: str) -> tuple[str, bool, list[str], bool]:
    # Lefthook 2.3.3 writes verbose Git traces to stdout before the JSON.
    env = os.environ.copy()
    env.pop("LEFTHOOK_VERBOSE", None)
    result = subprocess.run(
        ["lefthook", "dump", "--format", "json"],
        cwd=project,
        env=env,
        stdout=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        raise ValueError("Cannot load project Lefthook configuration")
    try:
        data = json.loads(result.stdout)
    except (ValueError, RecursionError):
        raise ValueError("Invalid JSON from lefthook dump --format json") from None
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object from lefthook dump --format json")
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
    force_push = _unconditional_push(data.get("pre-push", {}))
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
            local, other = project / name, sibling / name
            for path in (other, local):
                if (
                    path.parent.is_symlink()
                    or path.is_symlink()
                    or not path.is_file()
                    or path.stat().st_nlink != 1
                ):
                    raise ValueError(
                        f"Incompatible shared worktree: {path} is missing, linked or not a file; "
                        "use an independent clone"
                    )
            if other.read_bytes() != local.read_bytes():
                raise ValueError(
                    f"Incompatible shared worktree: {other} differs from {local}; "
                    "coordinate with all owners or use an independent clone"
                )


def _migration_candidate(path: Path) -> bool:
    """Only a reviewed stock wrapper may be moved during setup."""
    if _stock(path):
        return True
    if path.exists() or path.is_symlink():
        try:
            _check_file(path, _wrapper(path.name), install=False, executable=True)
        except ValueError:
            raise ValueError(
                f"Unrecognized or unsafe Git hook: {path}; approval cannot replace it. "
                "Preserve the file for owner review and use an independent clone"
            ) from None
    return False


def _install(hooks: Path, names: list[str], mode: str) -> None:
    old = []
    for name in names:
        path = hooks / name
        if _migration_candidate(path):
            old.append(path)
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
    _migration_candidate(hooks / "pre-commit")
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


def _git(project: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", *args],
        cwd=project,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"),
    )


def _split_paths(project: Path) -> dict[Path, tuple[str, int]]:
    """Check every destination before Lefthook can drop missing paths."""
    raw = _git(
        project,
        "diff",
        "--cached",
        "--raw",
        "--no-abbrev",
        "--no-renames",
        "--no-ext-diff",
        "--no-textconv",
        "--diff-filter=d",
        "-z",
        "--",
    )
    fields = iter(raw.split(b"\0")[:-1])
    split = {}
    problems = []
    for header, filename in zip(fields, fields, strict=True):
        _, mode, _, oid, status = header.split()
        name = Path(os.fsdecode(filename))
        path = project / name
        if status == b"U" or path.parent.resolve() != path.parent:
            problems.append(f"Unsafe or unmerged staged path: {name}")
            continue
        try:
            info = path.lstat()
        except (FileNotFoundError, NotADirectoryError):
            problems.append(f"Missing staged working copy: {name}")
            continue
        if mode == b"160000" and stat.S_ISDIR(info.st_mode):
            continue
        if mode == b"120000" and stat.S_ISLNK(info.st_mode):
            continue
        if mode not in (b"100644", b"100755") or not stat.S_ISREG(info.st_mode):
            problems.append(f"Unexpected staged file type: {name}")
            continue
        # Compare actual bytes, including files with clean filters or stale stat data.
        digest = hashlib.new("sha1" if len(oid) == 40 else "sha256", usedforsecurity=False)
        digest.update(f"blob {info.st_size}\0".encode())
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
        permissions = int(mode, 8) & 0o777
        if digest.hexdigest() != oid.decode() or (info.st_mode ^ permissions) & stat.S_IXUSR:
            split[name] = (oid.decode(), permissions)
    if problems:
        raise ValueError("\n".join(problems))
    return split


def _snapshot(project: Path, view: Path, split: dict[Path, tuple[str, int]]) -> Path:
    """Expose the current project context and replace only split destinations."""
    gitdir, index = _git(
        project, "rev-parse", "--path-format=absolute", "--absolute-git-dir", "--git-path", "index"
    ).splitlines()
    (view / ".git").write_bytes(b"gitdir: " + gitdir + b"\n")
    private = view.parent / "index"
    shutil.copyfile(os.fsdecode(index), private)
    names = _git(project, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    for raw in names.split(b"\0")[:-1]:
        name = Path(os.fsdecode(raw))
        src, dst = project / name, view / name
        if name in split or src.parent.resolve() != src.parent:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_symlink():
            dst.symlink_to(os.readlink(src))
        elif src.is_file():
            shutil.copy2(src, dst)
        elif src.is_dir():
            dst.mkdir(exist_ok=True)
    # Keep ignored local tools and configuration available without copying dependency trees.
    ignored = _git(
        project, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory"
    )
    protected = {parent for name in split for parent in name.parents}
    for raw in ignored.split(b"\0")[:-1]:
        name = Path(os.fsdecode(raw))
        dst = view / name
        if name not in protected and not dst.exists() and not dst.is_symlink():
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.symlink_to(project / name)
    for name, (oid, permissions) in split.items():
        dst = view / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        with dst.open("xb") as stream:
            subprocess.run(
                ["git", "cat-file", "blob", oid],
                cwd=project,
                stdout=stream,
                check=True,
                env=dict(os.environ, GIT_NO_LAZY_FETCH="1"),
            )
        dst.chmod(permissions)
    return private


def _pre_commit(project: Path, args: list[str], env: dict[str, str], ref: str) -> int:
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1")
    split = _split_paths(project)
    # Explicit project fixers own their native stash and re-stage transaction.
    if not split or "--no-stage-fixed" not in args:
        return subprocess.run(args, cwd=project, env=env, check=False).returncode
    with tempfile.TemporaryDirectory(prefix="devbase-index-") as directory:
        view = Path(directory).resolve() / "project"
        if view.is_relative_to(project):
            raise ValueError("Set TMPDIR outside the project for partially staged files")
        view.mkdir()
        index = _snapshot(project, view, split)
        env.update(GIT_INDEX_FILE=str(index), PWD=str(view))
        if "--tag" not in args:
            _launcher(view, ref)
        before = _git(project, "ls-files", "--stage", "-z")
        result = subprocess.run(args, cwd=view, env=env, check=False)
        after = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=view, env=env)
        if before != after:
            raise ValueError(
                "Project hook changed the isolated index; apply fixes and stage them explicitly"
            )
        return result.returncode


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
    # Read-only jobs need no stash, even before the first commit.
    if command == "staged" or not stage_fixed:
        args.append("--no-stage-fixed")
    if command == "hook":
        if os.environ.get(ACTIVE):
            raise ValueError("Recursive DevBase hook: pre-commit")
        env = dict(os.environ, DEVBASE_ACTIVE_HOOK="pre-commit")
        return _pre_commit(project, args, env, ref)
    # LEFTHOOK_CONFIG still merges lefthook-local.yml. Tag the rendered
    # jobs to avoid replaying personal jobs. --job fails on unmatched globs.
    config, count = re.subn(
        r"^    - name: ", "    - tags: devbase-runtime\n      name: ", config, flags=re.MULTILINE
    )
    if "  jobs:" not in config or count != config.count("      run:"):
        raise ValueError("Invalid rendered Lefthook jobs")
    if not count:
        _split_paths(project)
        return 0
    args.extend(["--tag", "devbase-runtime"])
    with tempfile.TemporaryDirectory(prefix="devbase-hooks-") as directory:
        path = Path(directory) / "lefthook.yml"
        if matcher:
            config = f"glob_matcher: {json.dumps(matcher)}\n" + config
        path.write_text(config, encoding="utf-8")
        env = dict(os.environ, LEFTHOOK_CONFIG=str(path), DEVBASE_RUNTIME=str(source.resolve()))
        env.pop("LEFTHOOK_EXCLUDE", None)
        return _pre_commit(project, [*args, "--skip-lfs"], env, ref)
