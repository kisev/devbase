"""Declared hook expectations and an out-of-band runner used by synthetic fixtures."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HOOK_GROUPS = frozenset({"pre-commit", "commit-msg", "pre-push"})
GIT_BINDINGS = (
    "GIT_DIR",
    "GIT_COMMON_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_PREFIX",
    "GIT_GRAFT_FILE",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_CONFIG",
    "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT",
)


@dataclass(frozen=True)
class HookExpectation:
    group: str
    hook_id: str
    command: tuple[str, ...]
    condition: str = "always"
    mandatory: bool = True


@dataclass(frozen=True)
class HookResult:
    group: str
    hook_id: str
    command: tuple[str, ...]
    outcome: str
    exit_code: int | None = None


@dataclass(frozen=True)
class Verification:
    declared: bool
    complete: bool
    results: tuple[HookResult, ...] = ()
    errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class Preflight:
    declared: bool
    accepted: bool
    errors: tuple[str, ...] = ()


def preflight(
    expectations: list[HookExpectation] | None,
    *,
    supported_conditions: dict[str, set[str]] | None = None,
) -> Preflight:
    """Validate all declarations before a fixture launches any hook command."""
    if expectations is None:
        return Preflight(declared=False, accepted=True)
    if supported_conditions is None:
        supported_conditions = {group: {"always", "matching-files"} for group in HOOK_GROUPS}
    errors: list[str] = []
    seen: set[tuple[str, str]] = set()
    by_group: dict[str, list[HookExpectation]] = {}
    for item in expectations:
        key = (item.group, item.hook_id)
        if item.group not in HOOK_GROUPS:
            errors.append(f"unknown hook group: {item.group}")
        if not item.hook_id or not item.command or any(not part for part in item.command):
            errors.append(f"invalid expectation: {item.group}/{item.hook_id}")
        if key in seen:
            errors.append(f"duplicate expectation: {item.group}/{item.hook_id}")
        seen.add(key)
        by_group.setdefault(item.group, []).append(item)

    for group, items in by_group.items():
        supported = supported_conditions.get(group, set())
        conditions = {item.condition for item in items}
        mixed = len(conditions) > 1
        unsupported = [item for item in items if item.condition not in supported]
        if mixed and unsupported and any(item.mandatory for item in items):
            errors.append(
                f"unsupported mandatory mixed group {group}: "
                + ", ".join(item.hook_id for item in unsupported)
            )
        elif unsupported:
            errors.append(
                f"unsupported condition in {group}: "
                + ", ".join(item.condition for item in unsupported)
            )
    return Preflight(declared=True, accepted=not errors, errors=tuple(errors))


def verify(
    expectations: list[HookExpectation] | None,
    events: list[dict[str, Any]],
) -> Verification:
    """Require exact, ordered lifecycle sequences for every declared command."""
    checked = preflight(expectations)
    if not checked.declared:
        return Verification(declared=False, complete=False, errors=("expectations undeclared",))
    if not expectations:
        return Verification(declared=True, complete=False, errors=("expectations empty",))
    if not checked.accepted:
        return Verification(declared=True, complete=False, errors=checked.errors)

    declarations = {(item.group, item.hook_id): item for item in expectations or []}
    grouped: dict[tuple[Any, Any], list[dict[str, Any]]] = {}
    errors: list[str] = []
    for event in events:
        group, hook_id = event.get("group"), event.get("id")
        key = (group, hook_id)
        if key not in declarations:
            errors.append(f"unknown execution: {group}/{hook_id}")
        if event.get("event") not in {"start", "finish", "exec-failure", "skip"}:
            errors.append(f"unknown event: {event.get('event')!r}")
        grouped.setdefault(key, []).append(event)

    results: list[HookResult] = []
    for key, expectation in declarations.items():
        records = grouped.get(key, [])
        if any(tuple(item.get("command", ())) != expectation.command for item in records):
            outcome = "command-mismatch"
        else:
            kinds = [item.get("event") for item in records]
            if not records:
                outcome = "missing-start"
            elif kinds == ["skip"]:
                outcome = "skip" if not expectation.mandatory else "unexpected-skip"
            elif "skip" in kinds:
                outcome = "invalid-sequence"
            elif kinds == ["start", "finish"]:
                exit_code = records[-1].get("exit_code")
                outcome = "success" if exit_code == 0 else "body-failure"
            elif kinds == ["start", "exec-failure"]:
                outcome = "exec-failure"
            elif kinds.count("start") > 1 or kinds.count("finish") > 1 or len(kinds) > 2:
                outcome = "duplicate"
            elif "start" not in kinds:
                outcome = "missing-start"
            elif "finish" not in kinds and "exec-failure" not in kinds:
                outcome = "missing-finish"
            else:
                outcome = "invalid-sequence"
        exit_code = (
            records[-1].get("exit_code")
            if records and records[-1].get("event") == "finish"
            else None
        )
        results.append(
            HookResult(
                expectation.group, expectation.hook_id, expectation.command, outcome, exit_code
            )
        )
        allowed = outcome == "success" or (outcome == "skip" and not expectation.mandatory)
        if not allowed:
            errors.append(f"{expectation.group}/{expectation.hook_id}: {outcome}")
    return Verification(
        declared=True,
        complete=not errors and len(results) == len(declarations),
        results=tuple(results),
        errors=tuple(errors),
    )


def clean_git_env(env: dict[str, str] | None = None) -> dict[str, str]:
    result = dict(os.environ if env is None else env)
    for name in GIT_BINDINGS:
        result.pop(name, None)
    for name in tuple(result):
        if name.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")):
            result.pop(name, None)
    result.pop("GIT_CONFIG_GLOBAL", None)
    result.pop("GIT_CONFIG_SYSTEM", None)
    return result


def _append_event(event_file: Path, event: dict[str, Any]) -> None:
    with event_file.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(event, sort_keys=True) + "\n")


def _execute(args: argparse.Namespace) -> int:
    if not args.command:
        raise SystemExit("run requires a command after --")
    trace = os.environ.get("DEVBASE_HOOK_EXPECTATIONS_TRACE")
    if not trace:
        raise SystemExit("DEVBASE_HOOK_EXPECTATIONS_TRACE is required")
    event_file = Path(trace)
    base = {
        "group": args.group,
        "id": args.hook_id,
        "command": args.command,
    }
    _append_event(event_file, {"event": "start", **base})
    env = clean_git_env() if args.isolate_git else dict(os.environ)
    try:
        result = subprocess.run(args.command, env=env, check=False)
    except OSError as exc:
        _append_event(event_file, {"event": "exec-failure", **base, "error": str(exc)})
        return 127
    _append_event(event_file, {"event": "finish", **base, "exit_code": result.returncode})
    return result.returncode


def _skip(args: argparse.Namespace) -> int:
    trace = os.environ.get("DEVBASE_HOOK_EXPECTATIONS_TRACE")
    if not trace:
        raise SystemExit("DEVBASE_HOOK_EXPECTATIONS_TRACE is required")
    _append_event(
        Path(trace),
        {
            "event": "skip",
            "group": args.group,
            "id": args.hook_id,
            "command": args.command,
        },
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="action", required=True)
    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--group", required=True)
    run_parser.add_argument("--id", dest="hook_id", required=True)
    run_parser.add_argument("--isolate-git", action="store_true")
    run_parser.add_argument("command", nargs=argparse.REMAINDER)
    skip_parser = subparsers.add_parser("skip")
    skip_parser.add_argument("--group", required=True)
    skip_parser.add_argument("--id", dest="hook_id", required=True)
    skip_parser.add_argument("--command", nargs="+", required=True)
    args = parser.parse_args(argv)
    if args.action == "run":
        args.command = args.command[1:] if args.command[:1] == ["--"] else args.command
        return _execute(args)
    args.command = tuple(args.command)
    return _skip(args)


if __name__ == "__main__":
    sys.exit(main())
