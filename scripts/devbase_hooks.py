"""Install and run the offline Lefthook entrypoint against a verified runtime."""

import ctypes
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from contextlib import suppress
from pathlib import Path

REMOTE = "remote/lefthook.yml"
URL = "https://github.com/kisev/devbase.git"
HOOK = b"#!/bin/sh\nexec task --offline dev:hook\n"
ACTIVE = "DEVBASE_ACTIVE_HOOK"
MIGRATION = "DEVBASE_HOOK_MIGRATION"
MAINTENANCE = "DEVBASE_HOOK_MAINTENANCE"
MAINTENANCE_WINDOW = "all-git-stopped"
# Lefthook 2.3.3 Linux/mise template with the two identical executable paths
# and the final hook name substituted. Match no other shell fragments.
STOCK = "98368b7a6b6962c6d95bc2c3c737f09864b55757727c4125a1ccadea769e9e44"
# Only filesystem types verified for same-directory atomic hook replacement.
LOCAL_HOOK_FILESYSTEMS = {
    0xEF53: "ext4-family",
    0x01021994: "tmpfs",
}


MAX_WRAPPER_BYTES = 128 * 1024
SNAPSHOT_MARKER = ".devbase-snapshot.json"


def _stock_data(path: Path, data: bytes, *, trusted_binary: bytes | None = None) -> bool:
    binaries = re.findall(
        rb"/[a-zA-Z0-9_./+-]+/installs/(?:aqua-evilmartians-)?lefthook/"
        rb"2\.3\.3/lefthook_2\.3\.3_Linux_x86_64",
        data,
    )
    if len(binaries) != 2 or binaries[0] != binaries[1] or b"/../" in binaries[0]:
        return False
    if trusted_binary is not None and binaries[0] != trusted_binary:
        return False
    trailer = b'call_lefthook run "' + path.name.encode() + b'" "$@"\n'
    if not data.endswith(trailer):
        return False
    normalized = data.removesuffix(trailer).replace(binaries[0], b"PATH")
    return hashlib.sha256(normalized + b'call_lefthook run "HOOK" "$@"\n').hexdigest() == STOCK


def _stock(path: Path, *, trusted_binary: bytes | None = None) -> bool:
    if path.is_symlink() or not path.is_file() or not os.access(path, os.X_OK):
        return False
    try:
        if path.stat().st_size > MAX_WRAPPER_BYTES:
            return False
        data = path.read_bytes()
    except OSError:
        return False
    return _stock_data(path, data, trusted_binary=trusted_binary)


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


GIT_BINDINGS = (
    "GIT_DIR",
    "GIT_COMMON_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_PREFIX",
)


def _anchored_path(project: Path) -> str:
    raw = os.environ.get("PATH")
    if raw is None:
        return os.defpath
    base = project.resolve()
    entries = []
    for entry in raw.split(os.pathsep):
        if entry == "":
            entries.append(str(base))
        elif os.path.isabs(entry):
            entries.append(entry)
        else:
            entries.append(str((base / entry).resolve()))
    return os.pathsep.join(entries)


def _safe_env(project: Path, *, clear_bindings: bool) -> dict[str, str]:
    env = os.environ.copy()
    if clear_bindings:
        for name in GIT_BINDINGS:
            env.pop(name, None)
    env.update(GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")
    env["PATH"] = _anchored_path(project)
    return env


def _git_env(project: Path) -> dict[str, str]:
    return _safe_env(project, clear_bindings=True)


def _hooks_config(tree: Path, project: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "config", "--show-origin", "--show-scope", "--get-all", "core.hooksPath"],
            cwd=tree,
            env=_git_env(project),
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        return f"core.hooksPath unreadable ({exc})"
    if result.returncode not in (0, 1):
        reason = result.stderr.strip() or "git config failed"
        return f"core.hooksPath unreadable ({reason})"
    entries = []
    for line in result.stdout.splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3:
            scope, origin, value = parts
            entries.append(f"{value} ({scope} {origin})")
        else:
            entries.append(line)
    return "core.hooksPath " + ("; ".join(entries) if entries else "unset")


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
        env=_safe_env(project, clear_bindings=False),
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        reason = result.stderr.strip() or "git rev-parse failed"
        raise ValueError(f"DevBase hooks require a Git worktree: {reason}")
    common, hooks, root = map(Path, result.stdout.splitlines())
    if root != project.resolve() or hooks != common / "hooks" or common.resolve() != common:
        raise ValueError(
            f"Expected local Git hooks directory and project worktree: {hooks}; "
            f"{_hooks_config(project, project)}"
        )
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
    conflict = (
        path.is_symlink() or not path.is_file() or (executable and not os.access(path, os.X_OK))
    )
    if not conflict:
        try:
            conflict = path.stat().st_size != len(expected) or path.read_bytes() != expected
        except OSError:
            conflict = True
    if conflict:
        raise ValueError(f"Missing or conflicting {path}; review it and run task dev:setup")


def _lefthook_ref_key(ref: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9._-]*", ref):
        raise ValueError("Invalid Lefthook ref")
    return ref.replace("-", "--")


def _remote_target(common: Path, source: Path, ref: str) -> tuple[Path, bytes]:
    """Resolve Lefthook 2.3.3's <repository>-<escaped ref> common info cache."""
    cache = common / "info/lefthook-remotes" / f"devbase-{_lefthook_ref_key(ref)}"
    target = cache / REMOTE
    for directory in (common / "info", cache.parent, cache, target.parent):
        if directory.is_symlink():
            raise ValueError(f"Refusing linked Lefthook cache: {directory}")
    if cache.exists() and any(p != target.parent for p in cache.iterdir()):
        raise ValueError(
            f"Refusing existing Lefthook checkout: {cache}; preserve it for owner review "
            "and use an independent clone"
        )
    return target, (source / REMOTE).read_bytes()


def _verify_remote(common: Path, source: Path, ref: str, *, allow_missing: bool) -> Path:
    target, expected = _remote_target(common, source, ref)
    if allow_missing and not target.exists() and not target.is_symlink():
        return target
    _check_file(target, expected, install=False)
    return target


def _remote(common: Path, source: Path, ref: str, install: bool) -> None:
    target, expected = _remote_target(common, source, ref)
    _check_file(target, expected, install=install)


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


def _dump(project: Path, *, offline: bool = False, path_base: Path | None = None) -> dict:
    # Lefthook 2.3.3 writes verbose Git traces to stdout before the JSON.
    env = _git_env(path_base or project)
    env.pop("LEFTHOOK_VERBOSE", None)
    # Ambient LEFTHOOK_EXCLUDE is checked at run() entry and cleared for the
    # tagged staged dispatch; it is not project configuration for inventory.
    env.pop("LEFTHOOK_EXCLUDE", None)
    if offline:
        env["GIT_ALLOW_PROTOCOL"] = "none"
        env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        result = subprocess.run(
            ["lefthook", "dump", "--format", "json"],
            cwd=project,
            env=env,
            stdout=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        raise ValueError(f"Cannot load project Lefthook configuration: {exc}") from None
    if result.returncode:
        raise ValueError("Cannot load project Lefthook configuration")
    try:
        data = json.loads(result.stdout)
    except (ValueError, RecursionError):
        raise ValueError("Invalid JSON from lefthook dump --format json") from None
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object from lefthook dump --format json")
    return data


def _launcher_config(
    data: dict,
    ref: str,
    *,
    require_staged: bool = True,
    forbidden_excludes: set[str] | None = None,
) -> tuple[str, bool, list[str], bool]:
    if data.get("no_auto_install") is not True:
        raise ValueError("Lefthook requires no_auto_install: true")
    if ref:
        expected = {"git_url": URL, "ref": ref, "configs": [REMOTE]}
        if expected not in data.get("remotes", []):
            raise ValueError("Expected matching DevBase Lefthook remote and ref")
    elif REMOTE not in data.get("extends", []):
        raise ValueError("Expected local DevBase Lefthook extension")
    group = data.get("pre-commit", {})
    if not isinstance(group, dict) or any(
        group.get(key) for key in ("skip", "only", "exclude", "files")
    ):
        raise ValueError("Scope Lefthook filters to project jobs instead of pre-commit")
    excluded = group.get("exclude_tags", [])
    if not isinstance(excluded, list) or any(not isinstance(tag, str) for tag in excluded):
        raise ValueError("Invalid Lefthook pre-commit exclude_tags")
    forbidden = {"devbase-guard", "devbase-staged"}
    if forbidden_excludes is not None:
        forbidden.update(forbidden_excludes)
    if forbidden & set(excluded):
        raise ValueError("Lefthook cannot exclude mandatory DevBase pre-commit jobs")
    for name, task in (("devbase-guard", "hook-check"), ("devbase-staged", "staged")):
        jobs = [job for job in group.get("jobs", []) if job.get("name") == name]
        if name == "devbase-staged" and not require_staged and not jobs:
            continue
        if jobs != [{"name": name, "run": f"task --offline dev:{task}"}]:
            raise ValueError(f"Missing or invalid Lefthook job {name}; run task dev:setup")
    names = ["pre-commit", *(n for n in ("commit-msg", "pre-push") if n in data)]
    force_push = _unconditional_push(data.get("pre-push", {}))
    return data.get("glob_matcher", ""), _stage_fixed(group), names, force_push


def _launcher(
    project: Path,
    ref: str,
    *,
    path_base: Path | None = None,
    forbidden_excludes: set[str] | None = None,
) -> tuple[str, bool, list[str], bool]:
    return _launcher_config(
        _dump(project, path_base=path_base),
        ref,
        forbidden_excludes=forbidden_excludes,
    )


def _forbidden_exclude_values(project: Path, source: Path) -> set[str]:
    forbidden = {"devbase-guard", "devbase-staged", "devbase-runtime"}
    manifest = project / ".devbase/manifest.json"
    components: list[str] = []
    if manifest.is_file():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            components = data.get("components", [])
        except (OSError, ValueError, AttributeError) as exc:
            raise ValueError(f"Cannot read DevBase manifest {manifest}: {exc}") from None
        if not isinstance(components, list) or any(
            not isinstance(component, str) for component in components
        ):
            raise ValueError(f"Invalid DevBase manifest components in {manifest}")
    templates = []
    if "core.lefthook" in components:
        templates.append(source / "stacks/core/files/.devbase/lefthook.yml.tmpl")
    for component in components:
        hook = source / "templates/hooks" / f"{component}.yml"
        if hook.is_file():
            templates.append(hook)
    for template in templates:
        try:
            text = template.read_text(encoding="utf-8")
        except OSError as exc:
            raise ValueError(f"Cannot read hook template {template}: {exc}") from None
        for match in re.finditer(r"^\s*-\s*name:\s*([A-Za-z0-9_.-]+)\s*$", text, re.M):
            forbidden.add(match.group(1))
    return forbidden


def _siblings(project: Path) -> None:
    records = subprocess.check_output(
        ["git", "worktree", "list", "--porcelain", "-z"],
        cwd=project,
        env=_safe_env(project, clear_bindings=False),
    )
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


def _worktree_paths(project: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "worktree", "list", "--porcelain", "-z"],
        cwd=project,
        env=_git_env(project),
        capture_output=True,
        check=False,
    )
    if result.returncode:
        reason = result.stderr.decode(errors="replace").strip() or "git worktree list failed"
        raise ValueError(f"Cannot inventory Git worktrees: {reason}")
    trees = []
    for record in result.stdout.split(b"\0\0"):
        if not record.startswith(b"worktree "):
            continue
        tree = Path(os.fsdecode(record.split(b"\0", 1)[0][9:]))
        if tree not in trees:
            trees.append(tree)
    if not trees:
        raise ValueError(f"Cannot inventory any Git worktree: {project}")
    return trees


def _check_tree_paths(tree: Path, project: Path, common: Path, hooks: Path) -> tuple[Path, Path]:
    config = _hooks_config(tree, project)
    try:
        result = subprocess.run(
            [
                "git",
                "rev-parse",
                "--path-format=absolute",
                "--absolute-git-dir",
                "--git-common-dir",
                "--git-path",
                "hooks",
                "--git-path",
                "index",
                "--show-toplevel",
            ],
            cwd=tree,
            env=_git_env(project),
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        raise ValueError(
            f"Incompatible shared worktree {tree}: cannot resolve Git hooks directory with "
            f"{config}: {exc}; use an independent clone or restore local hooks configuration"
        ) from None
    if result.returncode:
        detail = result.stderr.strip().splitlines()
        reason = detail[-1] if detail else "git rev-parse failed"
        raise ValueError(
            f"Incompatible shared worktree {tree}: cannot resolve Git hooks directory with {config}: "
            f"{reason}; use an independent clone or restore local hooks configuration"
        )
    lines = result.stdout.splitlines()
    if len(lines) != 5:
        raise ValueError(
            f"Incompatible shared worktree {tree}: unexpected Git path output with {config}"
        )
    tree_gitdir, tree_common, tree_hooks, tree_index, root = map(Path, lines)
    if root != tree.resolve():
        raise ValueError(
            f"Incompatible shared worktree {tree}: recorded root {root} differs from worktree with {config}"
        )
    if tree_common != common or tree_common.resolve() != common:
        raise ValueError(
            f"Incompatible shared worktree {tree}: common Git directory {tree_common} differs from "
            f"{common} with {config}; use an independent clone"
        )
    if tree_hooks != hooks:
        raise ValueError(
            f"Incompatible shared worktree {tree}: actual Git hooks directory {tree_hooks} differs "
            f"from {hooks} with {config}; use an independent clone or restore local hooks configuration"
        )
    if hooks.is_symlink():
        raise ValueError(f"Refusing linked hooks directory: {hooks}")
    return tree_gitdir, tree_index


def _local_config_detail(tree: Path) -> str:
    paths = []
    for base in (tree, tree / ".config"):
        for prefix in ("lefthook-local", ".lefthook-local"):
            for suffix in (".yml", ".yaml", ".toml", ".json", ".jsonc"):
                path = base / f"{prefix}{suffix}"
                if path.exists() or path.is_symlink():
                    paths.append(str(path))
    return f"; personal Lefthook configuration: {', '.join(paths)}" if paths else ""


MANAGED_HOOKS = ("pre-commit", "commit-msg", "pre-push")


def _read_wrapper_candidate(path: Path) -> bytes | None:
    try:
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ValueError(
                f"Refusing linked Git hook for managed event: {path}; preserve it for owner review "
                "(DevBase does not follow or remove foreign hooks)"
            )
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_WRAPPER_BYTES:
            return None
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        with os.fdopen(descriptor, "rb") as stream:
            data = stream.read(MAX_WRAPPER_BYTES + 1)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError(f"Cannot inspect managed Git hook {path}: {exc}") from None
    return data if len(data) <= MAX_WRAPPER_BYTES else None


def _check_extra_known_wrappers(hooks: Path, names: list[str]) -> None:
    expected = set(names)
    for name in MANAGED_HOOKS:
        if name in expected:
            continue
        path = hooks / name
        data = _read_wrapper_candidate(path)
        if data is None:
            continue
        if data == _wrapper(name):
            kind = "DevBase"
        elif _stock_data(path, data):
            kind = "stock Lefthook"
        else:
            continue
        raise ValueError(
            f"Unexpected known {kind} Git hook wrapper: {path}; no affected worktree configures "
            f"{name!r}; preserve it for owner review (DevBase does not remove foreign hooks)"
        )


def _snapshot_source(project: Path, infos: dict[Path, tuple[Path, Path]]) -> Path:
    parent = project.parent
    try:
        parent_info = parent.lstat()
        marker_info = (parent / SNAPSHOT_MARKER).lstat()
    except OSError as exc:
        raise ValueError(f"Cannot inventory current Git worktree: {project}: {exc}") from None
    if (
        not stat.S_ISDIR(parent_info.st_mode)
        or parent_info.st_uid != os.getuid()
        or parent_info.st_mode & 0o077
        or not stat.S_ISREG(marker_info.st_mode)
        or marker_info.st_uid != os.getuid()
        or marker_info.st_mode & 0o077
        or marker_info.st_size > 4096
    ):
        raise ValueError(
            f"Incompatible shared worktree {project}: unverified staged snapshot context; "
            "run from a registered worktree or use an independent clone"
        )
    try:
        marker = json.loads((parent / SNAPSHOT_MARKER).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"Incompatible shared worktree {project}: invalid staged snapshot context: {exc}"
        ) from None
    if (
        not isinstance(marker, dict)
        or marker.get("view") != str(project.resolve())
        or marker.get("parent_dev") != parent_info.st_dev
        or marker.get("parent_ino") != parent_info.st_ino
    ):
        raise ValueError(
            f"Incompatible shared worktree {project}: staged snapshot context does not match"
        )
    gitfile = project / ".git"
    try:
        info = gitfile.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Cannot inventory current Git worktree: {project}")
        data = gitfile.read_bytes()
    except OSError as exc:
        raise ValueError(f"Cannot inventory current Git worktree: {project}: {exc}") from None
    matches = [
        tree
        for tree, (gitdir, _) in infos.items()
        if data == b"gitdir: " + os.fsencode(str(gitdir)) + b"\n"
        and marker.get("gitdir") == str(gitdir)
        and marker.get("source") == str(tree.resolve())
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Incompatible shared worktree {project}: cannot identify a unique staged snapshot source; "
            "run from a registered worktree or use an independent clone"
        )
    index_value = os.environ.get("GIT_INDEX_FILE")
    if not index_value or index_value != marker.get("index"):
        raise ValueError(
            f"Incompatible shared worktree {project}: staged snapshot index context does not match"
        )
    try:
        index_info = Path(index_value).lstat()
    except OSError as exc:
        raise ValueError(
            f"Incompatible shared worktree {project}: staged snapshot index is unavailable: {exc}"
        ) from None
    if (
        not stat.S_ISREG(index_info.st_mode)
        or index_info.st_dev != marker.get("index_dev")
        or index_info.st_ino != marker.get("index_ino")
    ):
        raise ValueError(
            f"Incompatible shared worktree {project}: staged snapshot index identity does not match"
        )
    return matches[0]


def _shared_compatibility(
    project: Path,
    common: Path,
    hooks: Path,
    source: Path,
    ref: str,
    *,
    current_names: list[str] | None = None,
    mode: str | None = None,
    allow_snapshot: bool = False,
) -> list[str]:
    trees = _worktree_paths(project)
    infos: dict[Path, tuple[Path, Path]] = {}
    seen_roots: dict[Path, Path] = {}
    seen_paths: dict[tuple[str, Path], Path] = {}
    seen_ids: dict[tuple[str, int, int], Path] = {}
    for tree in trees:
        root = tree.resolve()
        if root in seen_roots:
            raise ValueError(
                f"Incompatible shared worktree {tree}: same actual worktree root as {seen_roots[root]}; "
                "use independent clones"
            )
        seen_roots[root] = tree
        gitdir, index = _check_tree_paths(tree, project, common, hooks)
        for label, path in (("Git directory", gitdir), ("index", index)):
            normalized = path.resolve()
            key = (label, normalized)
            if key in seen_paths:
                raise ValueError(
                    f"Incompatible shared worktree {tree}: shares actual {label} {normalized} with "
                    f"{seen_paths[key]}; use independent clones"
                )
            seen_paths[key] = tree
            try:
                info = path.stat()
            except FileNotFoundError:
                continue
            except OSError as exc:
                raise ValueError(
                    f"Incompatible shared worktree {tree}: cannot inspect actual {label} {normalized}: "
                    f"{exc}"
                ) from None
            identity = (label, info.st_dev, info.st_ino)
            if identity in seen_ids:
                raise ValueError(
                    f"Incompatible shared worktree {tree}: shares actual {label} {normalized} with "
                    f"{seen_ids[identity]}; use independent clones"
                )
            seen_ids[identity] = tree
        infos[tree] = (gitdir, index)
    project_root = project.resolve()
    current_tree = next((tree for tree in trees if tree.resolve() == project_root), None)
    snapshot = False
    if current_tree is None:
        if not allow_snapshot:
            raise ValueError(f"Cannot inventory current Git worktree: {project}")
        current_tree = _snapshot_source(project, infos)
        snapshot = True
    target = _verify_remote(common, source, ref, allow_missing=True) if ref else None
    require_staged = not ref or (target is not None and target.exists())
    expected = current_names
    config_trees = [*trees, project] if snapshot else trees
    if expected is None or len(trees) > 1 or snapshot:
        base_names = None
        base_meta = None
        base_tree = None
        forbidden_excludes = _forbidden_exclude_values(project, source)
        for tree in config_trees:
            try:
                data = _dump(tree, offline=True, path_base=project)
                _, _, names, _ = _launcher_config(
                    data,
                    ref,
                    require_staged=require_staged,
                    forbidden_excludes=forbidden_excludes,
                )
                meta = (data.get("remotes", []), data.get("extends", []))
            except ValueError as exc:
                raise ValueError(
                    f"Incompatible shared worktree {tree}: {exc}; review its Lefthook configuration"
                ) from None
            if base_names is None:
                base_names, base_meta, base_tree = names, meta, tree
                continue
            if base_tree is None:
                raise ValueError(f"Cannot determine base worktree for {project}")
            details = []
            for candidate in dict.fromkeys((base_tree, tree)):
                detail = _local_config_detail(candidate)
                if detail:
                    details.append(detail.removeprefix("; "))
            detail = f"; {'; '.join(details)}" if details else ""
            if names != base_names:
                raise ValueError(
                    f"Incompatible shared worktree {tree}: expected hook groups {', '.join(names)} "
                    f"differ from {base_tree}: {', '.join(base_names)}{detail}; coordinate personal "
                    "configuration or use an independent clone"
                )
            if meta != base_meta:
                raise ValueError(
                    f"Incompatible shared worktree {tree}: effective Lefthook remotes or extends "
                    f"differ from {base_tree}{detail}; coordinate personal configuration or use an "
                    "independent clone"
                )
        expected = base_names
    if expected is None:
        raise ValueError(f"Cannot determine expected hook groups for {project}")
    _check_extra_known_wrappers(hooks, expected)
    if mode is not None:
        _migration_old(hooks, expected, mode, project)
    return expected


def _acquire_lock(common: Path) -> Path:
    lock = common / "devbase-setup.lock"
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError(f"Review concurrent hook installation: {lock}") from exc
    return lock


def _trusted_lefthook_binary(project: Path) -> bytes:
    try:
        found = shutil.which("lefthook", path=_anchored_path(project))
        if not found:
            raise ValueError("lefthook is not available on the anchored PATH")
        binary = Path(found).resolve(strict=True)
        if not re.fullmatch(
            r"/[a-zA-Z0-9_./+-]+/installs/(?:aqua-evilmartians-)?lefthook/"
            r"2\.3\.3/lefthook_2\.3\.3_Linux_x86_64",
            str(binary),
        ):
            raise ValueError(f"resolved binary is not pinned Lefthook 2.3.3 Linux x86-64: {binary}")
        if not binary.is_file() or not os.access(binary, os.X_OK):
            raise ValueError(f"trusted Lefthook binary is missing or not executable: {binary}")
        result = subprocess.run(
            [str(binary), "version"],
            cwd=project,
            env=_git_env(project),
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"Cannot verify trusted pinned Lefthook 2.3.3 binary path for stock migration: {exc}; "
            "preserve the current hooks for owner review"
        ) from None
    if result.returncode or result.stdout.strip() != "2.3.3":
        raise ValueError(
            "Cannot verify trusted pinned Lefthook 2.3.3 binary path for stock migration: "
            f"unexpected version {result.stdout.strip()!r}; preserve the current hooks for owner review"
        )
    return os.fsencode(str(binary))


def _filesystem_magic(descriptor: int) -> int:
    libc = ctypes.CDLL(None, use_errno=True)
    fstatfs = libc.fstatfs
    fstatfs.argtypes = [ctypes.c_int, ctypes.c_void_p]
    fstatfs.restype = ctypes.c_int
    buffer = ctypes.create_string_buffer(256)
    if fstatfs(descriptor, ctypes.byref(buffer)) != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))
    return int(ctypes.c_long.from_buffer(buffer).value)


def _require_supported_hooks_filesystem(hooks: Path) -> None:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(hooks, flags)
    except OSError as exc:
        raise ValueError(
            f"Cannot inspect filesystem for Git hooks {hooks}: {exc}; preserve it for owner review"
        ) from None
    try:
        magic = _filesystem_magic(descriptor)
    except (AttributeError, OSError) as exc:
        raise ValueError(
            f"Cannot inspect filesystem for Git hooks {hooks}: {exc}; preserve it for owner review"
        ) from None
    finally:
        os.close(descriptor)
    if magic not in LOCAL_HOOK_FILESYSTEMS:
        raise ValueError(
            f"Refusing hook migration on unverified filesystem for {hooks}: f_type {magic:#x}; "
            "supported only tested local ext4-family and tmpfs; preserve the current hooks for owner review"
        )


def _migration_candidate(path: Path, project: Path) -> bool:
    """Only an exact trusted stock wrapper may be replaced during setup."""
    if _stock(path):
        _require_supported_replacement()
        trusted = _trusted_lefthook_binary(project)
        if not _stock(path, trusted_binary=trusted):
            raise ValueError(
                f"Stock Lefthook wrapper {path} does not reference the verified pinned Lefthook "
                "2.3.3 binary path; preserve it for owner review and use an independent clone"
            )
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


def _migration_old(hooks: Path, names: list[str], mode: str, project: Path) -> list[Path]:
    old = []
    for name in names:
        path = hooks / name
        if _migration_candidate(path, project):
            old.append(path)
    if old and mode not in ("preview", "approve"):
        raise ValueError(
            f"Stock Lefthook wrapper {old[0]}; review with {MIGRATION}=preview task dev:setup"
        )
    if old and mode == "approve" and os.environ.get(MAINTENANCE) != MAINTENANCE_WINDOW:
        raise ValueError(
            "Replacing active Git hooks requires a confirmed maintenance window: stop all Git "
            "operations in every affected worktree, then run "
            f"{MIGRATION}=approve {MAINTENANCE}={MAINTENANCE_WINDOW} task dev:setup"
        )
    return old


def _require_supported_replacement() -> None:
    if sys.platform != "linux":
        platform = sys.platform
    elif os.uname().machine != "x86_64":
        platform = f"{sys.platform} {os.uname().machine}"
    else:
        return
    raise ValueError(
        f"Continuous Git hook migration requires tested Linux x86-64 atomic replacement on "
        f"{platform}; preserve the current hooks for owner review"
    )


def _require_owned_hooks_directory(hooks: Path) -> None:
    try:
        info = hooks.lstat()
    except OSError as exc:
        raise ValueError(
            f"Unsafe Git hooks directory {hooks}: {exc}; preserve it for owner review"
        ) from None
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.geteuid()
        or stat.S_IMODE(info.st_mode) & 0o022
    ):
        raise ValueError(
            f"Unsafe Git hooks directory {hooks}: expected a real directory owned by the current "
            "user and not writable by group or other users; preserve it for owner review"
        )


def _hook_identity(info: os.stat_result) -> tuple[int, int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_size,
        info.st_mtime_ns,
        info.st_mode,
        info.st_uid,
        info.st_nlink,
    )


def _read_owned_hook_file(path: Path, *, executable: bool) -> tuple[bytes, int, tuple[int, ...]]:
    try:
        before = path.lstat()
        if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
            raise ValueError(
                f"Unsafe Git hook {path}: expected a regular file, not a link or directory"
            )
        if before.st_uid != os.geteuid():
            raise ValueError(f"Unsafe Git hook {path}: owner differs from the current user")
        if before.st_nlink != 1:
            raise ValueError(f"Unsafe Git hook {path}: expected exactly one hard link")
        mode = stat.S_IMODE(before.st_mode)
        if mode & 0o022:
            raise ValueError(f"Unsafe Git hook {path}: group or other users can write the file")
        if executable and not mode & stat.S_IXUSR:
            raise ValueError(f"Unsafe Git hook {path}: expected an owner-executable file")
        if before.st_size > MAX_WRAPPER_BYTES:
            raise ValueError(
                f"Unsafe Git hook {path}: file is larger than {MAX_WRAPPER_BYTES} bytes"
            )
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        try:
            opened = os.fstat(descriptor)
            if _hook_identity(opened) != _hook_identity(before):
                raise ValueError(
                    f"Hook changed while reading: {path}; preserve it for owner review"
                )
            chunks = []
            size = 0
            while chunk := os.read(descriptor, 64 * 1024):
                chunks.append(chunk)
                size += len(chunk)
                if size > MAX_WRAPPER_BYTES:
                    raise ValueError(
                        f"Unsafe Git hook {path}: file grew beyond {MAX_WRAPPER_BYTES} bytes"
                    )
            after = os.fstat(descriptor)
            current = path.lstat()
        finally:
            os.close(descriptor)
    except OSError as exc:
        raise ValueError(
            f"Cannot inspect Git hook {path}: {exc}; preserve it for owner review"
        ) from None
    if _hook_identity(opened) != _hook_identity(after) or _hook_identity(after) != _hook_identity(
        current
    ):
        raise ValueError(f"Hook changed while reading: {path}; preserve it for owner review")
    return b"".join(chunks), mode, _hook_identity(after)


def _read_owned_stock_hook(path: Path, project: Path) -> tuple[bytes, int, tuple[int, ...]]:
    data, mode, identity = _read_owned_hook_file(path, executable=True)
    trusted = _trusted_lefthook_binary(project)
    if not _stock_data(path, data, trusted_binary=trusted):
        raise ValueError(
            f"Hook changed during migration or references unverified Lefthook path: {path}; "
            "preserve it for owner review"
        )
    return data, mode, identity


def _finish_file(descriptor: int, data: bytes, mode: int) -> None:
    view = memoryview(data)
    while view:
        written = os.write(descriptor, view)
        view = view[written:]
    os.fchmod(descriptor, mode)
    os.fsync(descriptor)


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _backup_stock_hook(backup: Path, path: Path, data: bytes, mode: int) -> None:
    saved = backup / path.name
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(saved, flags, 0o600)
    try:
        _finish_file(descriptor, data, mode)
    finally:
        os.close(descriptor)
    saved_data, saved_mode, _ = _read_owned_hook_file(saved, executable=bool(mode & stat.S_IXUSR))
    if saved_data != data or saved_mode != mode:
        raise ValueError(f"Backup verification failed for {saved}; original hook remains at {path}")
    _fsync_directory(backup)


def _verify_unchanged(
    path: Path, old_data: bytes, old_mode: int, old_identity: tuple[int, ...]
) -> None:
    data, mode, identity = _read_owned_hook_file(path, executable=True)
    if data != old_data or mode != old_mode or identity != old_identity:
        raise ValueError(
            f"Hook changed during migration: {path}; preserve it and its backup for owner review"
        )


def _atomic_replace_hook(
    path: Path,
    expected: bytes,
    old_data: bytes,
    old_mode: int,
    old_identity: tuple[int, ...],
) -> None:
    _require_supported_replacement()
    _require_supported_hooks_filesystem(path.parent)
    descriptor, temporary_name = tempfile.mkstemp(prefix=".devbase-hook-", dir=path.parent)
    temporary = Path(temporary_name)
    switched = False
    try:
        try:
            _finish_file(descriptor, expected, 0o755)
        finally:
            os.close(descriptor)
        prepared, prepared_mode, _ = _read_owned_hook_file(temporary, executable=True)
        if prepared != expected or prepared_mode != 0o755:
            raise ValueError(f"Prepared Git hook verification failed for {path}")
        _verify_unchanged(path, old_data, old_mode, old_identity)
        os.replace(temporary, path)
        switched = True
        _fsync_directory(path.parent)
        _check_file(path, expected, install=False, executable=True)
    finally:
        if not switched:
            with suppress(FileNotFoundError):
                temporary.unlink()


def _install(
    hooks: Path,
    names: list[str],
    mode: str,
    project: Path,
    state: dict[str, bool],
) -> None:
    old = _migration_old(hooks, names, mode, project)
    if mode == "preview":
        for name in names:
            path = hooks / name
            action = "migrate" if path in old else "keep" if path.exists() else "install"
            print(f"{action} {path}")
        return
    if old:
        _require_supported_replacement()
        _require_supported_hooks_filesystem(hooks)
        _require_owned_hooks_directory(hooks)
        records = [(path, *_read_owned_stock_hook(path, project)) for path in old]
        backup = Path(tempfile.mkdtemp(dir=hooks, prefix="devbase-previous-"))
        state["started"] = True
        try:
            backup_info = backup.lstat()
        except OSError as exc:
            raise ValueError(f"Cannot inspect Git hook backup {backup}: {exc}") from None
        if (
            not stat.S_ISDIR(backup_info.st_mode)
            or backup_info.st_uid != os.geteuid()
            or stat.S_IMODE(backup_info.st_mode) & 0o077
        ):
            raise ValueError(f"Unsafe Git hook backup directory: {backup}")
        for path, data, old_mode, _ in records:
            _backup_stock_hook(backup, path, data, old_mode)
        print(f"Previous Git hooks: {backup}")
        for path, data, old_mode, identity in records:
            _atomic_replace_hook(path, _wrapper(path.name), data, old_mode, identity)
    for name in names:
        _check_file(hooks / name, _wrapper(name), install=True, executable=True)


def _setup(project: Path, common: Path, hooks: Path, source: Path, ref: str) -> None:
    mode = os.environ.get(MIGRATION, "")
    if mode not in ("", "preview", "approve"):
        raise ValueError(f"Expected {MIGRATION}=preview or approve")
    _migration_candidate(hooks / "pre-commit", project)
    _siblings(project)
    _shared_compatibility(project, common, hooks, source, ref, mode=mode)
    lock = _acquire_lock(common)
    state = {"started": False}
    retain_lock = False
    try:
        _siblings(project)
        _shared_compatibility(project, common, hooks, source, ref, mode=mode)
        if ref:
            _remote(common, source, ref, True)
        forbidden_excludes = _forbidden_exclude_values(project, source)
        _install(
            hooks,
            _launcher(project, ref, forbidden_excludes=forbidden_excludes)[2],
            mode,
            project,
            state,
        )
    except BaseException as exc:
        if state["started"]:
            retain_lock = True
            raise ValueError(
                f"Hook migration failed after backups or replacements began: {exc}. "
                f"The setup lock is retained at {lock}. Have every worktree owner verify that no "
                "hook installer or Git operation is active, inspect hook paths and preserved "
                "backups, then remove the empty lock explicitly and repeat "
                f"{MIGRATION}=approve {MAINTENANCE}={MAINTENANCE_WINDOW} task dev:setup"
            ) from exc
        raise
    finally:
        if not retain_lock:
            lock.rmdir()


def _git(project: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", *args],
        cwd=project,
        env=_safe_env(project, clear_bindings=False),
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
                env=_safe_env(project, clear_bindings=False),
            )
        dst.chmod(permissions)
    return private


def _write_snapshot_marker(project: Path, view: Path, index: Path) -> None:
    parent = view.parent.stat()
    info = index.stat()
    gitdir = (
        _git(
            project,
            "rev-parse",
            "--path-format=absolute",
            "--absolute-git-dir",
        )
        .decode()
        .strip()
    )
    marker = view.parent / SNAPSHOT_MARKER
    payload = {
        "source": str(project.resolve()),
        "view": str(view.resolve()),
        "gitdir": gitdir,
        "index": str(index.resolve()),
        "index_dev": info.st_dev,
        "index_ino": info.st_ino,
        "parent_dev": parent.st_dev,
        "parent_ino": parent.st_ino,
    }
    marker.write_text(json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8")
    marker.chmod(0o600)


def _pre_commit(
    project: Path,
    args: list[str],
    env: dict[str, str],
    ref: str,
    forbidden_excludes: set[str],
) -> int:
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
        _write_snapshot_marker(project, view, index)
        env.update(GIT_INDEX_FILE=str(index), PWD=str(view))
        if "--tag" not in args:
            _launcher(
                view,
                ref,
                path_base=project,
                forbidden_excludes=forbidden_excludes,
            )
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
    if os.environ.get("LEFTHOOK_CONFIG") is not None:
        raise ValueError(
            "Refusing LEFTHOOK_CONFIG override for DevBase hooks; unset it and use project configuration"
        )
    common, hooks = _paths(project)
    if command == "install":
        _setup(project, common, hooks, source, ref)
        return 0
    if ref:
        _remote(common, source, ref, False)
    forbidden_excludes = _forbidden_exclude_values(project, source)
    matcher, stage_fixed, names, force_push = _launcher(
        project, ref, forbidden_excludes=forbidden_excludes
    )
    # The standalone staged runner also serves isolated component checks before Git setup.
    if command != "staged":
        for name in names:
            _check_file(hooks / name, _wrapper(name), install=False, executable=True)
    if command == "hook-check":
        _shared_compatibility(
            project,
            common,
            hooks,
            source,
            ref,
            current_names=names,
            mode=None,
            allow_snapshot=True,
        )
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
        return _pre_commit(project, args, env, ref, forbidden_excludes)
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
        return _pre_commit(project, [*args, "--skip-lfs"], env, ref, forbidden_excludes)
