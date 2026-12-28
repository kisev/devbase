"""Strict external-caller protocol checks for diagnose JSON v1."""

from __future__ import annotations

import copy
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, cast

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "diagnose.py"

SCHEMA_VERSION = 1
OPERATION = "diagnose"
PRODUCER = "devbase-diagnose"
CAPABILITIES = ["diagnose.known-files", "diagnose.neighbor-compatibility"]
STATUSES = ("ok", "issues", "unknown", "invalid_request", "internal_error")
PHASES = (
    "request",
    "project",
    "files",
    "config",
    "manifest",
    "gates",
    "tools",
    "neighbor",
    "internal",
)
CLASSES = ("project", "environment", "tool", "evidence", "unknown")
FILE_STATES = ("regular", "missing", "unreadable", "unsafe", "invalid", "unknown")
TOOL_STATES = ("found", "missing", "unknown")
CHECK_ORDER = ("taskfile", "config", "manifest", "gates", "tools", "neighbor")
CHECK_STATES = ("passed", "failed", "unknown", "skipped")
KNOWN_FILES = (
    ".devbase/config.toml",
    ".devbase/gates.toml",
    ".devbase/manifest.json",
    "lefthook.yml",
    "taskfile.yml",
)
UNKNOWN_CODES = {"NEIGHBOR_UNKNOWN", "UNKNOWN_FACT"}
INCOMPLETE_CODES = UNKNOWN_CODES | {"FILE_UNREADABLE", "FILE_TOO_LARGE", "UNSAFE_PATH"}


class ProtocolError(ValueError):
    """Sanitized external validation failure without raw response values."""


def _require_object(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ProtocolError(f"{where}: expected object")
    return value


def _require_keys(value: dict[str, Any], keys: tuple[str, ...], where: str) -> None:
    for key in keys:
        if key not in value:
            raise ProtocolError(f"{where}: missing required field {key}")


def _require_string(value: Any, where: str, *, allow_none: bool = False) -> str | None:
    if allow_none and value is None:
        return None
    if not isinstance(value, str) or not value:
        raise ProtocolError(f"{where}: expected non-empty string")
    return value


def _require_bool(value: Any, where: str) -> bool:
    if type(value) is not bool:
        raise ProtocolError(f"{where}: expected boolean")
    return value


def _require_int(value: Any, where: str) -> int:
    if type(value) is not int:
        raise ProtocolError(f"{where}: expected integer")
    return value


def _require_list(value: Any, where: str) -> list[Any]:
    if not isinstance(value, list):
        raise ProtocolError(f"{where}: expected array")
    return value


def _require_string_array(value: Any, where: str, *, sorted_unique: bool = False) -> list[str]:
    items = _require_list(value, where)
    if any(not isinstance(item, str) or not item for item in items):
        raise ProtocolError(f"{where}: expected non-empty strings")
    result = list(items)
    if sorted_unique and result != sorted(set(result)):
        raise ProtocolError(f"{where}: expected sorted unique strings")
    return result


def _reject_constant(_value: str) -> Any:
    raise ProtocolError("stdout: non-finite JSON constant")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolError("stdout: duplicate JSON object key")
        result[key] = value
    return result


def parse_single_document(raw: bytes | str) -> dict[str, Any]:
    if isinstance(raw, bytes):
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ProtocolError("stdout: not valid UTF-8") from exc
    elif isinstance(raw, str):
        text = raw
    else:
        raise ProtocolError("stdout: expected text or bytes")
    if not text.strip():
        raise ProtocolError("stdout: empty document")
    try:
        document = json.loads(
            text,
            parse_constant=_reject_constant,
            object_pairs_hook=_unique_object,
        )
    except ProtocolError:
        raise
    except (json.JSONDecodeError, ValueError) as exc:
        raise ProtocolError("stdout: not one valid JSON document") from exc
    return _require_object(document, "document")


def _validate_diagnostic(diagnostic: Any, *, verbose: bool) -> dict[str, Any]:
    item = _require_object(diagnostic, "diagnostic")
    _require_keys(
        item,
        (
            "code",
            "phase",
            "class",
            "fact",
            "action",
            "retryable",
            "safe_to_continue",
            "requires_user",
        ),
        "diagnostic",
    )
    _require_string(item["code"], "diagnostic.code")
    if item["phase"] not in PHASES:
        raise ProtocolError("diagnostic.phase: unsupported phase")
    if item["class"] not in CLASSES:
        raise ProtocolError("diagnostic.class: unsupported class")
    _require_string(item["fact"], "diagnostic.fact")
    _require_string(item["action"], "diagnostic.action")
    _require_bool(item["retryable"], "diagnostic.retryable")
    _require_bool(item["requires_user"], "diagnostic.requires_user")
    continuation = _require_object(item["safe_to_continue"], "diagnostic.safe_to_continue")
    _require_keys(continuation, ("allowed", "scope"), "diagnostic.safe_to_continue")
    _require_bool(continuation["allowed"], "diagnostic.safe_to_continue.allowed")
    if continuation["scope"] not in ("none", "diagnose"):
        raise ProtocolError("diagnostic.safe_to_continue.scope: unsupported scope")
    if "detail" in item:
        if not verbose:
            raise ProtocolError("diagnostic.detail: only allowed with verbose")
        if not isinstance(item["detail"], str):
            raise ProtocolError("diagnostic.detail: expected string")
    return item


def validate_document(
    document: Any,
    request_id: str | None,
    *,
    project_input: str | None = None,
    project_resolved: str | None = None,
    verbose: bool = False,
    returncode: int | None = None,
) -> dict[str, Any]:
    doc = _require_object(document, "document")
    _require_keys(
        doc,
        (
            "schema_version",
            "operation",
            "producer",
            "capabilities",
            "request_id",
            "scope",
            "status",
            "complete",
            "data",
            "diagnostics",
        ),
        "document",
    )
    if _require_int(doc["schema_version"], "schema_version") != SCHEMA_VERSION:
        raise ProtocolError("schema_version: unsupported major version")
    if doc["operation"] != OPERATION:
        raise ProtocolError("operation: unsupported operation")
    if doc["producer"] != PRODUCER:
        raise ProtocolError("producer: mismatched producer")
    capabilities = _require_string_array(doc["capabilities"], "capabilities")
    if capabilities != CAPABILITIES:
        raise ProtocolError("capabilities: unsupported capability set")

    if request_id is None:
        if doc["request_id"] is not None:
            raise ProtocolError("request_id: expected null for invalid request id")
    else:
        if not isinstance(doc["request_id"], str) or doc["request_id"] != request_id:
            raise ProtocolError("request_id: foreign or missing request id")

    scope = _require_object(doc["scope"], "scope")
    _require_keys(scope, ("project", "format", "verbose"), "scope")
    _require_string(scope["project"], "scope.project", allow_none=True)
    if scope["format"] != "0.2.0":
        raise ProtocolError("scope.format: unsupported format")
    scope_verbose = _require_bool(scope["verbose"], "scope.verbose")
    if project_resolved is not None and scope["project"] != project_resolved:
        raise ProtocolError("scope.project: mismatched resolved project")

    status = doc["status"]
    if not isinstance(status, str) or status not in STATUSES:
        raise ProtocolError("status: unsupported status")
    complete = _require_bool(doc["complete"], "complete")

    data = _require_object(doc["data"], "data")
    _require_keys(data, ("required", "requested", "available", "checked"), "data")
    required = _require_object(data["required"], "data.required")
    _require_keys(
        required,
        ("files", "components", "tools", "checks"),
        "data.required",
    )
    for key in ("files", "components", "tools", "checks"):
        _require_string_array(required[key], f"data.required.{key}", sorted_unique=True)

    requested = _require_object(data["requested"], "data.requested")
    _require_keys(requested, ("project", "verbose"), "data.requested")
    _require_string(requested["project"], "data.requested.project", allow_none=True)
    if project_input is not None and requested["project"] != project_input:
        raise ProtocolError("data.requested.project: mismatched input project")
    requested_verbose = _require_bool(requested["verbose"], "data.requested.verbose")
    if scope_verbose != requested_verbose or scope_verbose != verbose:
        raise ProtocolError("verbose: scope/requested/flag mismatch")

    available = _require_object(data["available"], "data.available")
    _require_keys(available, ("files", "tools"), "data.available")
    available_files = _require_list(available["files"], "data.available.files")
    seen_paths: set[str] = set()
    for entry in available_files:
        item = _require_object(entry, "data.available.files[]")
        _require_keys(item, ("path", "state"), "data.available.files[]")
        path = _require_string(item["path"], "data.available.files[].path")
        assert path is not None
        if path in seen_paths:
            raise ProtocolError("data.available.files: duplicate path")
        seen_paths.add(path)
        if os.path.isabs(path) or ".." in Path(path).parts:
            raise ProtocolError("data.available.files[].path: expected relative safe path")
        if item["state"] not in FILE_STATES:
            raise ProtocolError("data.available.files[].state: unsupported file state")
    available_tools = _require_list(available["tools"], "data.available.tools")
    seen_tools: set[str] = set()
    for entry in available_tools:
        item = _require_object(entry, "data.available.tools[]")
        _require_keys(item, ("name", "state"), "data.available.tools[]")
        name = _require_string(item["name"], "data.available.tools[].name")
        assert name is not None
        if name in seen_tools:
            raise ProtocolError("data.available.tools: duplicate name")
        seen_tools.add(name)
        if item["state"] not in TOOL_STATES:
            raise ProtocolError("data.available.tools[].state: unsupported tool state")

    checked = _require_list(data["checked"], "data.checked")
    last_index = -1
    seen_checks: set[str] = set()
    for entry in checked:
        item = _require_object(entry, "data.checked[]")
        _require_keys(item, ("name", "state"), "data.checked[]")
        name = item["name"]
        if not isinstance(name, str) or name not in CHECK_ORDER:
            raise ProtocolError("data.checked[].name: unsupported check name")
        if name in seen_checks:
            raise ProtocolError("data.checked: duplicate check name")
        seen_checks.add(name)
        index = CHECK_ORDER.index(name)
        if index <= last_index:
            raise ProtocolError("data.checked: checks are out of order")
        last_index = index
        if item["state"] not in CHECK_STATES:
            raise ProtocolError("data.checked[].state: unsupported check state")

    diagnostics = _require_list(doc["diagnostics"], "diagnostics")
    validated = [_validate_diagnostic(item, verbose=scope_verbose) for item in diagnostics]
    sort_keys = [(PHASES.index(item["phase"]), item["code"], item["fact"]) for item in validated]
    if sort_keys != sorted(sort_keys):
        raise ProtocolError("diagnostics: not sorted by phase, code and fact")

    codes = [item["code"] for item in validated]
    check_states = {item["state"] for item in checked}
    tool_states = {item["state"] for item in available_tools}
    file_states = {item["state"] for item in available_files}
    unknown_evidence = (
        bool(check_states & {"unknown", "skipped"})
        or "unknown" in tool_states
        or bool(file_states & {"unreadable", "unsafe", "unknown"})
        or bool(set(codes) & INCOMPLETE_CODES)
    )

    if status == "ok":
        if complete is not True or diagnostics or codes:
            raise ProtocolError("status ok: inconsistent complete or diagnostics")
        if (
            len(checked) != len(CHECK_ORDER)
            or [item["name"] for item in checked] != list(CHECK_ORDER)
            or any(item["state"] != "passed" for item in checked)
        ):
            raise ProtocolError("status ok: checks are not a complete passing set")
        if required["files"] != list(KNOWN_FILES):
            raise ProtocolError("status ok: required files are incomplete")
        if not required["components"] or not required["tools"]:
            raise ProtocolError("status ok: required components or tools are empty")
        file_map = {item["path"]: item["state"] for item in available_files}
        if set(file_map) != set(KNOWN_FILES):
            raise ProtocolError("status ok: available files are incomplete")
        if any(state != "regular" for state in file_map.values()):
            raise ProtocolError("status ok: non-regular available file")
        tool_map = {item["name"]: item["state"] for item in available_tools}
        if any(state != "found" for state in tool_map.values()):
            raise ProtocolError("status ok: non-found available tool")
        if not set(required["tools"]).issubset(tool_map):
            raise ProtocolError("status ok: required tool is missing from available tools")
        if not tool_map:
            raise ProtocolError("status ok: available tools are empty")
    elif status == "issues":
        if not diagnostics:
            raise ProtocolError("status issues: missing diagnostic")
        if not any(item["class"] != "unknown" for item in validated):
            raise ProtocolError("status issues: no proven non-unknown diagnostic")
        if complete and unknown_evidence:
            raise ProtocolError("status issues: complete true with unknown evidence")
        if not complete and not unknown_evidence:
            raise ProtocolError("status issues: complete false without unknown evidence")
    elif status == "unknown":
        if complete is not False or not diagnostics:
            raise ProtocolError("status unknown: inconsistent complete or diagnostics")
        if any(item["class"] != "unknown" for item in validated):
            raise ProtocolError("status unknown: proven non-unknown diagnostic present")
        if not unknown_evidence:
            raise ProtocolError("status unknown: no unknown evidence")
    elif status == "invalid_request":
        if complete is not False or len(validated) != 1 or codes[0] != "INVALID_REQUEST":
            raise ProtocolError("status invalid_request: invalid diagnostic or complete")
        if check_states - {"unknown", "skipped"}:
            raise ProtocolError("status invalid_request: checks must be skipped or unknown")
    elif status == "internal_error" and (
        complete is not False or len(validated) != 1 or codes[0] != "INTERNAL_ERROR"
    ):
        raise ProtocolError("status internal_error: invalid diagnostic or complete")

    _require_int(returncode, "returncode")
    expected_exit = 0 if status == "ok" else 1 if status in ("issues", "unknown") else 2
    if returncode != expected_exit:
        raise ProtocolError("returncode: disagrees with status")
    if returncode == 0 and not complete:
        raise ProtocolError("returncode: success with complete false")
    return doc


def validate_response(
    returncode: int,
    stdout: bytes | str,
    request_id: str | None,
    *,
    project_input: str | None = None,
    project_resolved: str | None = None,
    verbose: bool = False,
) -> dict[str, Any]:
    document = parse_single_document(stdout)
    return validate_document(
        document,
        request_id,
        project_input=project_input,
        project_resolved=project_resolved,
        verbose=verbose,
        returncode=returncode,
    )


def create_diagnose_fixture(base: Path, *, include_gofmt: bool = True) -> dict[str, Any]:
    project = base / "project"
    project.mkdir(parents=True)
    devbase = project / ".devbase"
    devbase.mkdir()
    (project / ".git").mkdir()
    (project / "taskfile.yml").write_text("version: '3'\n", encoding="utf-8")
    (project / "lefthook.yml").write_text("no_auto_install: true\n", encoding="utf-8")
    (devbase / "config.toml").write_text(
        "[devbase]\n"
        'profiles = ["core"]\n'
        'components = ["go.fmt"]\n'
        'exclude_components = ["core.lefthook", "core.license-policy"]\n'
        'source = "."\n'
        "extensions = []\n",
        encoding="utf-8",
    )
    (devbase / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 3,
                "base_source": {
                    "url": "https://github.com/kisev/devbase.git",
                    "commit": "a" * 40,
                },
                "base_fingerprint": "b" * 64,
                "base_revision": "a" * 40,
                "profiles": ["core"],
                "components": ["core.sync", "core.taskfile", "go.fmt"],
                "files": {},
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (devbase / "gates.toml").write_text(
        'required = ["dev:check-go-gofmt"]\n'
        'fast = ["dev:check-go-gofmt"]\n'
        'pre-push = ["dev:check-go-gofmt"]\n'
        'full = ["dev:check-go-gofmt"]\n'
        "\n"
        "[profile_checks]\n"
        '"go.gofmt" = "dev:check-go-gofmt"\n',
        encoding="utf-8",
    )
    trap_bin = base / "trap-bin"
    trap_bin.mkdir()
    marker = base / "trap-ran"
    trap_names = ["task", "go", "mise", "lefthook", "git"]
    if include_gofmt:
        trap_names.append("gofmt")
    for name in trap_names:
        executable = trap_bin / name
        executable.write_text(
            f"#!/bin/sh\nprintf '%s\\n' {shlex.quote(name)} >> {shlex.quote(str(marker))}\nexit 99\n",
            encoding="utf-8",
        )
        executable.chmod(0o755)
    directories = {name: base / name for name in ("home", "cache", "config", "state", "temp")}
    for directory in directories.values():
        directory.mkdir()
    env = {
        "PATH": str(trap_bin),
        "HOME": str(directories["home"]),
        "TMPDIR": str(directories["temp"]),
        "XDG_CACHE_HOME": str(directories["cache"]),
        "XDG_CONFIG_HOME": str(directories["config"]),
        "XDG_STATE_HOME": str(directories["state"]),
        "LANG": "C.UTF-8",
    }
    return {
        "project": project,
        "env": env,
        "marker": marker,
        "trap_bin": trap_bin,
    }


def run_diagnose_cli(
    fixture: dict[str, Any], request_id: str, *, verbose: bool = False
) -> subprocess.CompletedProcess[bytes]:
    command = [
        sys.executable,
        "-I",
        "-B",
        str(CLI),
        "--project",
        str(fixture["project"]),
        "--request-id",
        request_id,
    ]
    if verbose:
        command.append("--verbose")
    return subprocess.run(
        command,
        cwd=fixture["project"],
        env=fixture["env"],
        capture_output=True,
        timeout=30,
        check=False,
    )


def normalize_document(
    document: dict[str, Any], *, project: Path, request_id: str
) -> dict[str, Any]:
    normalized = copy.deepcopy(document)
    normalized["request_id"] = request_id
    paths = {str(project), str(project.resolve())}
    placeholder = "/workspace/example-project"
    if normalized["scope"]["project"] in paths:
        normalized["scope"]["project"] = placeholder
    if normalized["data"]["requested"]["project"] in paths:
        normalized["data"]["requested"]["project"] = placeholder
    return normalized


def _ok_document() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "operation": "diagnose",
        "producer": "devbase-diagnose",
        "capabilities": list(CAPABILITIES),
        "request_id": "req-1",
        "scope": {"project": "/work/example", "format": "0.2.0", "verbose": False},
        "status": "ok",
        "complete": True,
        "data": {
            "required": {
                "files": list(KNOWN_FILES),
                "components": [
                    "core.editorconfig",
                    "core.license",
                    "core.sync",
                    "core.taskfile",
                    "go.fmt",
                ],
                "tools": ["gofmt", "task"],
                "checks": ["core.sync-check", "go.gofmt"],
            },
            "requested": {"project": "/work/example", "verbose": False},
            "available": {
                "files": [{"path": path, "state": "regular"} for path in KNOWN_FILES],
                "tools": [
                    {"name": "gofmt", "state": "found"},
                    {"name": "task", "state": "found"},
                ],
            },
            "checked": [
                {"name": "taskfile", "state": "passed"},
                {"name": "config", "state": "passed"},
                {"name": "manifest", "state": "passed"},
                {"name": "gates", "state": "passed"},
                {"name": "tools", "state": "passed"},
                {"name": "neighbor", "state": "passed"},
            ],
        },
        "diagnostics": [],
    }


def _diagnostic(code: str, *, phase: str = "tools", detail: str | None = None) -> dict[str, Any]:
    if code == "TOOL_MISSING":
        item: dict[str, Any] = {
            "code": code,
            "phase": phase,
            "class": "tool",
            "fact": "tool:gofmt:missing",
            "action": "make gofmt available on PATH without executing it during diagnosis",
            "retryable": False,
            "safe_to_continue": {"allowed": True, "scope": "diagnose"},
            "requires_user": True,
        }
    elif code in ("NEIGHBOR_UNKNOWN", "UNKNOWN_FACT"):
        item = {
            "code": code,
            "phase": phase,
            "class": "unknown",
            "fact": "neighbor:git:opaque" if code == "NEIGHBOR_UNKNOWN" else "fact:unknown_fact",
            "action": (
                "verify sibling hook compatibility with the full reviewed hook inventory"
                if code == "NEIGHBOR_UNKNOWN"
                else "inspect the unknown fact without executing project tools"
            ),
            "retryable": False,
            "safe_to_continue": {"allowed": True, "scope": "diagnose"},
            "requires_user": True,
        }
    elif code == "INVALID_REQUEST":
        item = {
            "code": code,
            "phase": phase,
            "class": "environment",
            "fact": "arg:--project",
            "action": "use --project PATH --request-id ID with optional --verbose",
            "retryable": False,
            "safe_to_continue": {"allowed": False, "scope": "none"},
            "requires_user": True,
        }
    else:
        item = {
            "code": code,
            "phase": phase,
            "class": "environment",
            "fact": "internal:error",
            "action": "inspect the diagnostic and retry without executing project code",
            "retryable": True,
            "safe_to_continue": {"allowed": False, "scope": "none"},
            "requires_user": True,
        }
    if detail is not None:
        item["detail"] = detail
    return item


def _issues_document() -> dict[str, Any]:
    document = _ok_document()
    document["status"] = "issues"
    document["complete"] = False
    document["data"]["checked"][4] = {"name": "tools", "state": "failed"}
    document["data"]["checked"][5] = {"name": "neighbor", "state": "unknown"}
    document["data"]["available"]["tools"][0] = {"name": "gofmt", "state": "missing"}
    document["diagnostics"] = [
        _diagnostic("TOOL_MISSING", phase="tools"),
        _diagnostic("NEIGHBOR_UNKNOWN", phase="neighbor"),
    ]
    return document


def _unknown_document() -> dict[str, Any]:
    document = _issues_document()
    document["status"] = "unknown"
    document["diagnostics"] = [_diagnostic("NEIGHBOR_UNKNOWN", phase="neighbor")]
    document["data"]["checked"][4] = {"name": "tools", "state": "passed"}
    document["data"]["available"]["tools"][0] = {"name": "gofmt", "state": "found"}
    return document


def _invalid_document() -> dict[str, Any]:
    document = _ok_document()
    document["status"] = "invalid_request"
    document["complete"] = False
    document["request_id"] = None
    document["diagnostics"] = [_diagnostic("INVALID_REQUEST", phase="request")]
    for entry in document["data"]["checked"]:
        entry["state"] = "skipped"
    return document


class DiagnoseProtocolTests(unittest.TestCase):
    def assert_rejected(
        self,
        returncode: int,
        stdout: bytes | str,
        request_id: str | None = "req-1",
        *,
        verbose: bool = False,
        needle: str | None = None,
    ) -> None:
        with self.assertRaises(ProtocolError) as caught:
            validate_response(returncode, stdout, request_id, verbose=verbose)
        if needle is not None:
            self.assertIn(needle, str(caught.exception))

    def test_accepts_valid_documents_and_additive_fields(self) -> None:
        document = validate_response(0, json.dumps(_ok_document()), "req-1")
        self.assertEqual(document["status"], "ok")
        document = validate_response(1, json.dumps(_issues_document()), "req-1")
        self.assertEqual(document["status"], "issues")
        document = validate_response(1, json.dumps(_unknown_document()), "req-1")
        self.assertEqual(document["status"], "unknown")
        document = validate_response(2, json.dumps(_invalid_document()), None)
        self.assertEqual(document["status"], "invalid_request")
        internal = copy.deepcopy(_invalid_document())
        internal["status"] = "internal_error"
        internal["request_id"] = "req-1"
        internal["diagnostics"] = [_diagnostic("INTERNAL_ERROR", phase="internal")]
        document = validate_response(2, json.dumps(internal), "req-1")
        self.assertEqual(document["status"], "internal_error")

        additive = _ok_document()
        additive["future_top_level"] = {"ignored": "yes"}
        additive["data"]["future_data"] = True
        additive["data"]["available"]["files"][0]["future"] = 1
        additive["diagnostics"] = []
        validate_response(0, json.dumps(additive), "req-1")

    def test_rejects_false_success_with_incomplete_or_unsafe_positive_facts(self) -> None:
        cases: list[tuple[str, dict[str, Any]]] = []

        document = _ok_document()
        document["data"]["checked"] = []
        cases.append(("empty-checks", document))

        document = _ok_document()
        document["data"]["checked"] = document["data"]["checked"][:-1]
        cases.append(("missing-check", document))

        for state in ("failed", "unknown", "skipped"):
            document = _ok_document()
            document["data"]["checked"][4]["state"] = state
            cases.append((f"check-{state}", document))

        document = _ok_document()
        del document["data"]["available"]["tools"][1]
        cases.append(("available-tool-missing-entry", document))

        for state in ("missing", "unknown"):
            document = _ok_document()
            document["data"]["available"]["tools"][1]["state"] = state
            cases.append((f"tool-{state}", document))

        for state in ("missing", "unreadable", "unsafe", "invalid", "unknown"):
            document = _ok_document()
            document["data"]["available"]["files"][0]["state"] = state
            cases.append((f"file-{state}", document))

        for key, value in (
            ("files", []),
            ("components", []),
            ("tools", []),
        ):
            document = _ok_document()
            document["data"]["required"][key] = value
            cases.append((f"required-{key}-empty", document))

        document = _ok_document()
        document["data"]["required"]["files"] = document["data"]["required"]["files"][:-1]
        cases.append(("required-files-partial", document))

        document = _ok_document()
        document["data"]["available"]["files"] = document["data"]["available"]["files"][:-1]
        cases.append(("available-files-partial", document))

        document = _ok_document()
        document["data"]["available"]["tools"] = []
        cases.append(("available-tools-empty", document))

        for label, document in cases:
            with self.subTest(label=label):
                self.assert_rejected(0, json.dumps(document))

        valid = json.dumps(_ok_document())
        with self.assertRaises(ProtocolError):
            validate_response(cast(int, None), valid, "req-1")
        with self.assertRaises(ProtocolError):
            validate_document(_ok_document(), "req-1")

    def test_rejects_unknown_status_with_proven_non_unknown_diagnostic(self) -> None:
        document = _issues_document()
        document["status"] = "unknown"
        self.assert_rejected(1, json.dumps(document), needle="unknown")
        document = _unknown_document()
        document["diagnostics"].append(_diagnostic("TOOL_MISSING", phase="tools"))
        document["diagnostics"].sort(
            key=lambda item: (PHASES.index(item["phase"]), item["code"], item["fact"])
        )
        self.assert_rejected(1, json.dumps(document), needle="unknown")
        document = _unknown_document()
        document["diagnostics"] = [_diagnostic("TOOL_MISSING", phase="tools")]
        self.assert_rejected(1, json.dumps(document), needle="unknown")

    def test_accepts_ok_without_selected_profile_checks(self) -> None:
        document = _ok_document()
        document["data"]["required"]["checks"] = []
        validate_response(0, json.dumps(document), "req-1")

    def test_accepts_verbose_document_and_rejects_detail_without_verbose(self) -> None:
        document = _issues_document()
        document["scope"]["verbose"] = True
        document["data"]["requested"]["verbose"] = True
        document["diagnostics"][0]["detail"] = "Sanitized verbose explanation."
        validate_response(1, json.dumps(document), "req-1", verbose=True)

        self.assert_rejected(
            1,
            json.dumps(document),
            verbose=False,
            needle="verbose",
        )
        nonverbose = _issues_document()
        nonverbose["diagnostics"][0]["detail"] = "Sanitized verbose explanation."
        self.assert_rejected(1, json.dumps(nonverbose), needle="detail")
        for key in ("detail",):
            wrong = copy.deepcopy(document)
            wrong["diagnostics"][0][key] = 7
            with self.assertRaises(ProtocolError):
                validate_response(1, json.dumps(wrong), "req-1", verbose=True)

    def test_rejects_interrupted_missing_truncated_and_duplicate_outputs(self) -> None:
        valid = json.dumps(_ok_document())
        self.assert_rejected(-15, valid, needle="returncode")
        self.assert_rejected(-9, b"", needle="empty")
        self.assert_rejected(0, b"", needle="empty")
        self.assert_rejected(0, b"\xff\xfe", needle="UTF-8")
        self.assert_rejected(0, valid[: len(valid) // 2], needle="JSON")
        self.assert_rejected(0, valid + "\n" + valid, needle="JSON")
        self.assert_rejected(0, "log line\n" + valid, needle="JSON")
        self.assert_rejected(0, valid + "\ntrailing text", needle="JSON")
        self.assert_rejected(0, "[]", needle="object")
        self.assert_rejected(0, '{"a":1,"a":2}', needle="duplicate")

    def test_rejects_producer_and_operation_substitution(self) -> None:
        for key, value in (
            ("producer", "other-diagnose"),
            ("producer", ""),
            ("producer", None),
            ("operation", "measure"),
            ("operation", ""),
            ("capabilities", ["diagnose.known-files"]),
            ("capabilities", "diagnose.known-files"),
            ("capabilities", ["diagnose.known-files", 3]),
        ):
            with self.subTest(key=key, value=value):
                document = _ok_document()
                document[key] = value
                self.assert_rejected(0, json.dumps(document))
        missing = _ok_document()
        del missing["producer"]
        self.assert_rejected(0, json.dumps(missing), needle="producer")

    def test_rejects_foreign_missing_or_wrong_request_id(self) -> None:
        document = _ok_document()
        document["request_id"] = "req-other"
        self.assert_rejected(0, json.dumps(document), "req-1", needle="request_id")
        for request_id in (None, [], {}, 12, "", False):
            with self.subTest(request_id=request_id):
                document = _ok_document()
                document["request_id"] = request_id
                self.assert_rejected(0, json.dumps(document), "req-1", needle="request_id")
        missing = _ok_document()
        del missing["request_id"]
        self.assert_rejected(0, json.dumps(missing), "req-1", needle="request_id")
        wrong_null = _ok_document()
        wrong_null["request_id"] = None
        self.assert_rejected(2, json.dumps(_invalid_document()), "req-1", needle="request_id")
        self.assert_rejected(0, json.dumps(wrong_null), "req-1", needle="request_id")
        invalid_with_id = _invalid_document()
        invalid_with_id["request_id"] = "req-1"
        self.assert_rejected(2, json.dumps(invalid_with_id), None, needle="request_id")

    def test_rejects_exit_status_complete_and_diagnostics_inconsistency(self) -> None:
        cases = (
            (0, _ok_document()),
            (1, _issues_document()),
            (1, _unknown_document()),
            (2, _invalid_document()),
        )
        for returncode, document in cases:
            with self.subTest(returncode=returncode, status=document["status"]):
                wrong = copy.deepcopy(document)
                wrong["complete"] = not wrong["complete"]
                self.assert_rejected(
                    0 if wrong["status"] == "ok" else returncode,
                    json.dumps(wrong),
                    "req-1" if document["status"] != "invalid_request" else None,
                )
        ok = _ok_document()
        self.assert_rejected(1, json.dumps(ok), needle="returncode")
        issues = _issues_document()
        self.assert_rejected(0, json.dumps(issues), needle="returncode")
        self.assert_rejected(2, json.dumps(issues), needle="returncode")
        invalid = _invalid_document()
        self.assert_rejected(0, json.dumps(invalid), None, needle="returncode")
        unknown = _unknown_document()
        unknown["complete"] = True
        self.assert_rejected(1, json.dumps(unknown), needle="complete")
        for status in ("issues", "unknown", "invalid_request", "internal_error"):
            document = copy.deepcopy(_ok_document())
            document["status"] = status
            document["complete"] = False
            document["diagnostics"] = []
            returncode = 2 if status in ("invalid_request", "internal_error") else 1
            self.assert_rejected(returncode, json.dumps(document), needle="diagnostic")
        internal = copy.deepcopy(_invalid_document())
        internal["status"] = "internal_error"
        internal["request_id"] = "req-1"
        internal["diagnostics"] = [
            _diagnostic("INTERNAL_ERROR", phase="internal"),
            _diagnostic("UNKNOWN_FACT", phase="internal"),
        ]
        self.assert_rejected(2, json.dumps(internal), needle="internal_error")

    def test_rejects_incomplete_documents(self) -> None:
        for key in (
            "schema_version",
            "operation",
            "producer",
            "capabilities",
            "request_id",
            "scope",
            "status",
            "complete",
            "data",
            "diagnostics",
        ):
            with self.subTest(top=key):
                document = _ok_document()
                del document[key]
                self.assert_rejected(0, json.dumps(document), needle=key)
        for key in ("project", "format", "verbose"):
            with self.subTest(scope=key):
                document = _ok_document()
                del document["scope"][key]
                self.assert_rejected(0, json.dumps(document), needle="scope")
        for key in ("files", "components", "tools", "checks"):
            with self.subTest(required=key):
                document = _ok_document()
                del document["data"]["required"][key]
                self.assert_rejected(0, json.dumps(document), needle="required")
        for key in ("project", "verbose"):
            with self.subTest(requested=key):
                document = _ok_document()
                del document["data"]["requested"][key]
                self.assert_rejected(0, json.dumps(document), needle="requested")
        for key in ("files", "tools"):
            with self.subTest(available=key):
                document = _ok_document()
                del document["data"]["available"][key]
                self.assert_rejected(0, json.dumps(document), needle="available")
        for list_name, key in (("files", "state"), ("tools", "name")):
            with self.subTest(available_list=list_name):
                document = _ok_document()
                entry = copy.deepcopy(document["data"]["available"][list_name][0])
                del entry[key]
                document["data"]["available"][list_name][0] = entry
                self.assert_rejected(0, json.dumps(document))
        document = _ok_document()
        del document["data"]["checked"][0]["state"]
        self.assert_rejected(0, json.dumps(document))
        for key in (
            "code",
            "phase",
            "class",
            "fact",
            "action",
            "retryable",
            "safe_to_continue",
            "requires_user",
        ):
            with self.subTest(diagnostic=key):
                document = _issues_document()
                del document["diagnostics"][0][key]
                self.assert_rejected(1, json.dumps(document), needle="diagnostic")

    def test_rejects_wrong_types_and_enums(self) -> None:
        wrong_values = (
            ("schema_version", "1"),
            ("schema_version", True),
            ("schema_version", 2),
            ("schema_version", 1.0),
            ("operation", 1),
            ("capabilities", None),
            ("scope", []),
            ("status", "success"),
            ("status", None),
            ("complete", 1),
            ("complete", "true"),
            ("data", []),
            ("diagnostics", {}),
        )
        for key, value in wrong_values:
            with self.subTest(field=key, value=value):
                document = _ok_document()
                document[key] = value
                self.assert_rejected(0, json.dumps(document))
        mutations = (
            lambda d: d["scope"].__setitem__("format", "0.1.0"),
            lambda d: d["scope"].__setitem__("project", 3),
            lambda d: d["scope"].__setitem__("verbose", 0),
            lambda d: d["data"]["requested"].__setitem__("verbose", 1),
            lambda d: d["data"]["required"].__setitem__("tools", ["task", "git"]),
            lambda d: d["data"]["required"].__setitem__("files", ["taskfile.yml", 1]),
            lambda d: d["data"]["available"]["files"].__setitem__(
                0, {"path": "/abs", "state": "regular"}
            ),
            lambda d: d["data"]["available"]["files"].__setitem__(
                0, {"path": "../escape", "state": "regular"}
            ),
            lambda d: d["data"]["available"]["files"].__setitem__(0, {"path": "x", "state": "ok"}),
            lambda d: d["data"]["available"]["tools"].__setitem__(
                0, {"name": "git", "state": "present"}
            ),
            lambda d: d["data"]["checked"].__setitem__(0, {"name": "unknown", "state": "passed"}),
            lambda d: d["data"]["checked"].__setitem__(0, {"name": "config", "state": "passed"}),
            lambda d: d["data"]["checked"].__setitem__(0, {"name": "taskfile", "state": "ok"}),
            lambda d: d["diagnostics"].append(
                {
                    **_diagnostic("TOOL_MISSING"),
                    "retryable": 1,
                }
            ),
            lambda d: d["diagnostics"].append(
                {
                    **_diagnostic("TOOL_MISSING"),
                    "safe_to_continue": {"allowed": True, "scope": "task"},
                }
            ),
            lambda d: d["diagnostics"].append(
                {
                    **_diagnostic("TOOL_MISSING"),
                    "requires_user": "yes",
                }
            ),
        )
        for index, mutate in enumerate(mutations):
            with self.subTest(mutation=index):
                document = _issues_document()
                mutate(document)
                returncode = 1
                request_id = "req-1"
                if index == 11:
                    document = _ok_document()
                    mutate(document)
                    returncode = 0
                self.assert_rejected(returncode, json.dumps(document), request_id)

    def test_validation_errors_do_not_echo_raw_values_or_secrets(self) -> None:
        sentinel = "secret-value-do-not-echo"
        cases = []
        bad_producer = _ok_document()
        bad_producer["producer"] = sentinel
        cases.append((0, json.dumps(bad_producer)))
        bad_request = _ok_document()
        bad_request["request_id"] = sentinel
        cases.append((0, json.dumps(bad_request)))
        bad_status = _ok_document()
        bad_status["status"] = sentinel
        cases.append((0, json.dumps(bad_status)))
        bad_extra = json.dumps(_ok_document()) + "\n" + sentinel
        cases.append((0, bad_extra))
        bad_detail = _issues_document()
        bad_detail["diagnostics"][0]["detail"] = sentinel
        cases.append((1, json.dumps(bad_detail)))
        for returncode, payload in cases:
            with self.subTest(returncode=returncode):
                with self.assertRaises(ProtocolError) as caught:
                    validate_response(returncode, payload, "req-1")
                self.assertNotIn(sentinel, str(caught.exception))


class DiagnoseCliProtocolTests(unittest.TestCase):
    @unittest.skipUnless(CLI.is_file(), "scripts/diagnose.py is not present yet")
    def test_shared_fixture_ok_and_verbose_issues_with_mutations(self) -> None:
        with tempfile.TemporaryDirectory(prefix="devbase-diagnose-protocol-") as raw:
            base = Path(raw)
            ok_fixture = create_diagnose_fixture(base / "ok", include_gofmt=True)
            ok_result = run_diagnose_cli(ok_fixture, "req-real-ok", verbose=False)
            ok_doc = validate_response(
                ok_result.returncode,
                ok_result.stdout,
                "req-real-ok",
                project_input=str(ok_fixture["project"]),
                project_resolved=str(ok_fixture["project"].resolve()),
                verbose=False,
            )
            self.assertEqual(ok_result.returncode, 0)
            self.assertEqual(ok_doc["status"], "ok")
            self.assertIs(ok_doc["complete"], True)
            self.assertIn(
                {"name": "gofmt", "state": "found"},
                ok_doc["data"]["available"]["tools"],
            )
            self.assertFalse(ok_fixture["marker"].exists())

            issue_fixture = create_diagnose_fixture(base / "issues", include_gofmt=False)
            self.assertTrue((issue_fixture["trap_bin"] / "go").is_file())
            self.assertFalse((issue_fixture["trap_bin"] / "gofmt").exists())
            issue_result = run_diagnose_cli(issue_fixture, "req-real-issues", verbose=True)
            issue_doc = validate_response(
                issue_result.returncode,
                issue_result.stdout,
                "req-real-issues",
                project_input=str(issue_fixture["project"]),
                project_resolved=str(issue_fixture["project"].resolve()),
                verbose=True,
            )
            self.assertEqual(issue_result.returncode, 1)
            self.assertEqual(issue_doc["status"], "issues")
            self.assertIs(issue_doc["complete"], True)
            self.assertIn(
                {"name": "gofmt", "state": "missing"},
                issue_doc["data"]["available"]["tools"],
            )
            self.assertIn(
                {"name": "task", "state": "found"},
                issue_doc["data"]["available"]["tools"],
            )
            facts = [item["fact"] for item in issue_doc["diagnostics"]]
            self.assertIn("tool:gofmt:missing", facts)
            self.assertNotIn("tool:go:missing", facts)
            self.assertFalse(issue_fixture["marker"].exists())

            for fixture, result, request_id, verbose, document in (
                (ok_fixture, ok_result, "req-real-ok", False, ok_doc),
                (issue_fixture, issue_result, "req-real-issues", True, issue_doc),
            ):
                with self.subTest(verbose=verbose):
                    project = fixture["project"]
                    project_args = {
                        "project_input": str(project),
                        "project_resolved": str(project.resolve()),
                        "verbose": verbose,
                    }
                    duplicate_cases = (
                        ("files", "path", "unsafe"),
                        ("tools", "name", "missing"),
                        ("checked", "name", "unknown"),
                    )
                    for list_name, _key, conflict_state in duplicate_cases:
                        if list_name == "checked":
                            candidates = document["data"]["checked"]
                        else:
                            candidates = document["data"]["available"][list_name]
                        original = copy.deepcopy(
                            next(entry for entry in candidates if entry["state"] != conflict_state)
                        )
                        self.assertNotEqual(original["state"], conflict_state)
                        duplicates = (
                            ("same", copy.deepcopy(original)),
                            (
                                "conflicting",
                                {**copy.deepcopy(original), "state": conflict_state},
                            ),
                        )
                        self.assertNotEqual(duplicates[0][1]["state"], duplicates[1][1]["state"])
                        for duplicate_label, duplicate in duplicates:
                            for position in ("before", "after"):
                                mutated = copy.deepcopy(document)
                                if list_name == "checked":
                                    entries = mutated["data"]["checked"]
                                else:
                                    entries = mutated["data"]["available"][list_name]
                                index = 0 if position == "before" else len(entries)
                                entries.insert(index, copy.deepcopy(duplicate))
                                with (
                                    self.subTest(
                                        status=document["status"],
                                        list=list_name,
                                        duplicate=duplicate_label,
                                        position=position,
                                    ),
                                    self.assertRaises(ProtocolError),
                                ):
                                    validate_response(
                                        result.returncode,
                                        json.dumps(mutated),
                                        request_id,
                                        **project_args,
                                    )

                    corrupted_documents = []
                    bad_producer = copy.deepcopy(document)
                    bad_producer["producer"] = "other-producer"
                    corrupted_documents.append(json.dumps(bad_producer))
                    foreign_id = copy.deepcopy(document)
                    foreign_id["request_id"] = "req-foreign"
                    corrupted_documents.append(json.dumps(foreign_id))
                    incomplete = copy.deepcopy(document)
                    del incomplete["producer"]
                    corrupted_documents.append(json.dumps(incomplete))
                    wrong_type = copy.deepcopy(document)
                    wrong_type["complete"] = "yes"
                    corrupted_documents.append(json.dumps(wrong_type))
                    corrupted_documents.append(result.stdout.decode("utf-8") * 2)
                    for corrupted in corrupted_documents:
                        with self.assertRaises(ProtocolError):
                            validate_response(
                                result.returncode,
                                corrupted,
                                request_id,
                                **project_args,
                            )
                    wrong_exit = 0 if result.returncode != 0 else 1
                    with self.assertRaises(ProtocolError):
                        validate_response(
                            wrong_exit,
                            result.stdout,
                            request_id,
                            **project_args,
                        )
                    with self.assertRaises(ProtocolError):
                        validate_response(
                            -9,
                            b"",
                            request_id,
                            **project_args,
                        )
                    self.assertFalse(fixture["marker"].exists())
                    self.assertNotIn(b"Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
