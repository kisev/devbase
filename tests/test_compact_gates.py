import io
import json
import os
import shutil
import subprocess
import sys
import tomllib
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from scripts import devbase as db

BASE = Path(__file__).resolve().parents[1]


def isolated_env(**extra: str) -> dict[str, str]:
    env = os.environ.copy()
    for key in ("CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
        env.pop(key, None)
    env.update(extra)
    return env


TASKS = [
    "dev:check-core-sync-check",
    "dev:check-core-prek-validate",
    "dev:check-python-uv-lock",
    "lint:checks",
    "format:check",
    "rust:fmt-check",
    "dev:check-core-license-policy",
    "test",
    "i18n:audit",
    "docs:models:check",
    "server:clippy",
    "security:deny",
    "server:machete",
    "website:build",
    "ci:e2e",
    "rust:clippy",
]
ENDS = '[tier_end]\nfast = "rust:fmt-check"\npre-push = "docs:models:check"\n'
PREFIXES = {"fast": TASKS[:6], "pre-push": TASKS[:10], "full": TASKS}


class TestCompactGates:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path):
        self.project = tmp_path / "project"
        self.project.mkdir()
        self.gates = self.project / db.GATES_REL
        self.gates.parent.mkdir()
        self.config = self.project / db.CONFIG_REL
        self.config.write_text(
            '[devbase]\nprofiles = ["core"]\ncomponents = ["python.uv"]\n'
            'exclude_components = ["core.editorconfig", "core.license"]\n'
        )
        self.compact = f"required = {json.dumps(TASKS)}\n{ENDS}"
        self.gates.write_text(self.compact)

    def context(self):
        return db._load_gate_context(self.project, str(BASE))

    def test_equivalent_to_explicit(self):
        compact, checks = self.context()
        assert len(checks) == 4
        assert db.validate_gates_data(compact, checks) == []
        arrays = {"required": TASKS, **PREFIXES}
        assert sum(map(len, arrays.values())) == 48
        assert len(compact["required"]) == 16
        self.gates.write_text(
            "".join(f"{key} = {json.dumps(tasks)}\n" for key, tasks in arrays.items())
            + "[profile_checks]\n"
            + "".join(f'"{c.key}" = "{c.task_name}"\n' for c in checks)
        )
        assert compact == self.context()[0]

    def test_explicit_arrays_still_require_mapping_and_allow_independent_tiers(self):
        prepush = ["test", "dev:check-core-license-policy"]
        self.gates.write_text(
            f'required = ["test"]\nfast = ["lint:checks"]\n'
            f"pre-push = {json.dumps(prepush)}\nfull = {json.dumps(TASKS)}\n"
        )
        data, checks = self.context()
        assert len(db.validate_gates_data(data, checks)) == 4
        data["profile_checks"] = {c.key: c.task_name for c in checks}
        assert db.validate_gates_data(data, checks) == []
        assert data["pre-push"] == prepush

    def test_foreign_generated_mapping_rejected_in_compact_with_path_and_no_dispatch(self):
        self.gates.write_text(
            self.compact + '\n[profile_checks]\n"python.uv-lock" = "dev:check-core-sync-check"\n'
        )
        with patch.object(db.subprocess, "run") as run:
            with redirect_stdout(io.StringIO()) as output:
                assert db.cmd_gates(self.project, str(BASE)) == 1
            text = output.getvalue()
            assert str(self.project / db.GATES_REL) in text
            assert "'python.uv-lock' cannot use another generated check" in text
            with redirect_stderr(io.StringIO()) as error:
                assert db.cmd_measure(self.project, str(BASE)) == 1
            assert "'python.uv-lock' cannot use another generated check" in error.getvalue()
            for tier in db.TIERS:
                with pytest.raises(db.DevbaseError) as raised:
                    db.cmd_tier(self.project, str(BASE), tier)
                assert "cannot use another generated check" in str(raised.value)
            with redirect_stdout(io.StringIO()) as check_output:
                assert db.cmd_check(self.project, str(BASE)) == 1
            check_text = check_output.getvalue()
            assert "GATES:" in check_text
            assert str(self.project / db.GATES_REL) in check_text
            assert "'python.uv-lock' cannot use another generated check" in check_text
            run.assert_not_called()

    def test_compact_placement_diagnostics_and_foreign_mapping_outside_required(self):
        gates_path = str(self.project / db.GATES_REL)
        missing = "dev:check-core-license-policy-other"
        self.gates.write_text(
            self.compact + f'\n[profile_checks]\n"python.uv-lock" = "{missing}"\n'
        )
        with redirect_stdout(io.StringIO()) as output:
            assert db.cmd_gates(self.project, str(BASE)) == 1
        text = output.getvalue()
        assert gates_path in text
        assert "python.uv-lock" in text
        assert missing not in text

        wrapper_in_fast = list(TASKS)
        wrapper_in_fast[3] = "license-wrapper"
        wrapper_in_fast[6] = "other-full"
        self.gates.write_text(
            f"required = {json.dumps(wrapper_in_fast)}\n{ENDS}"
            '\n[profile_checks]\n"core.license-policy" = "license-wrapper"\n'
        )
        with redirect_stdout(io.StringIO()) as output:
            assert db.cmd_gates(self.project, str(BASE)) == 1
        text = output.getvalue()
        assert (
            f"gates: {gates_path}: 'core.license-policy' mapped task 'license-wrapper' "
            "must run in pre-push, full only"
        ) in text

        own_in_fast = list(TASKS)
        own_in_fast[3] = "dev:check-core-license-policy"
        own_in_fast[6] = "license-wrapper"
        self.gates.write_text(
            f"required = {json.dumps(own_in_fast)}\n{ENDS}"
            '\n[profile_checks]\n"core.license-policy" = "license-wrapper"\n'
        )
        with redirect_stdout(io.StringIO()) as output:
            assert db.cmd_gates(self.project, str(BASE)) == 1
        text = output.getvalue()
        assert (
            f"gates: {gates_path}: 'core.license-policy' generated task "
            "'dev:check-core-license-policy' must run in pre-push, full only"
        ) in text

        both = list(TASKS)
        both[3] = "dev:check-core-license-policy"
        both[6] = "other-full"
        both[11] = "license-wrapper"
        self.gates.write_text(
            f"required = {json.dumps(both)}\n{ENDS}"
            '\n[profile_checks]\n"core.license-policy" = "license-wrapper"\n'
        )
        with redirect_stdout(io.StringIO()) as output:
            assert db.cmd_gates(self.project, str(BASE)) == 1
        text = output.getvalue()
        mapped_line = (
            f"gates: {gates_path}: 'core.license-policy' mapped task 'license-wrapper' "
            "must run in pre-push, full only"
        )
        generated_line = (
            f"gates: {gates_path}: 'core.license-policy' generated task "
            "'dev:check-core-license-policy' must run in pre-push, full only"
        )
        assert mapped_line in text
        assert generated_line in text
        assert text.index(mapped_line) < text.index(generated_line)

    def test_default_gates_strict_tiers_do_not_add_legacy_pre_push(self):
        strict = db.ProfileCheck(
            profile="core",
            check_id="strict-fast",
            tool="tool",
            description="strict",
            command="true",
            tiers=("fast", "full"),
            component="core.taskfile",
            strict_tiers=True,
        )
        legacy = db.ProfileCheck(
            profile="core",
            check_id="legacy-fast",
            tool="tool",
            description="legacy",
            command="true",
            tiers=("fast", "full"),
            component="core.taskfile",
            strict_tiers=False,
        )
        data = tomllib.loads(db._default_gates([strict, legacy]))
        assert "dev:check-core-strict-fast" in data["required"]
        assert "dev:check-core-strict-fast" in data["fast"]
        assert "dev:check-core-strict-fast" in data["full"]
        assert "dev:check-core-strict-fast" not in data["pre-push"]
        assert "dev:check-core-legacy-fast" in data["pre-push"]
        assert (
            db.validate_gates_data(
                data,
                [strict, legacy],
                gates_path=self.project / db.GATES_REL,
            )
        ) == []

        _, checks = self.context()
        selected_data = tomllib.loads(db._default_gates(checks))
        assert "dev:check-core-license-policy" in selected_data["pre-push"]
        assert "dev:check-core-license-policy" in selected_data["full"]
        assert "dev:check-core-license-policy" not in selected_data["fast"]
        assert (
            db.validate_gates_data(
                selected_data,
                checks,
                gates_path=self.project / db.GATES_REL,
            )
        ) == []

    def test_explicit_wrapper_and_selected_only(self):
        for replacement in ("project:sync", "dev:check-core-sync-check"):
            self.gates.write_text(
                self.compact.replace(TASKS[0], replacement).replace(
                    "server:clippy", "dev:check-python-pytest"
                )
                + f'\n[profile_checks]\n"core.sync-check" = "{replacement}"\n'
                + '"python.uv-lock" = "lint:checks"\n'
            )
            data, checks = self.context()
            assert db.validate_gates_data(data, checks) == []
            assert data["profile_checks"]["core.sync-check"] == replacement
            assert data["profile_checks"]["python.uv-lock"] == "lint:checks"
            assert "python.pytest" not in data["profile_checks"]

    def test_invalid_before_dispatch(self, subtests):
        invalid = [
            ENDS,
            "required = []\n" + ENDS,
            self.compact.replace(ENDS, "tier_end = 3"),
            self.compact.replace(ENDS, '[tier_end]\nfast = "test"'),
            self.compact + 'full = "test"',
            self.compact.replace('fast = "rust:fmt-check"', "fast = []"),
            self.compact.replace('fast = "rust:fmt-check"', 'fast = "unknown"'),
            self.compact.replace('fast = "rust:fmt-check"', 'fast = "ci:e2e"'),
            self.compact.replace('fast = "rust:fmt-check"', 'fast = "test"'),
            self.compact.replace('pre-push = "docs:models:check"', 'pre-push = "rust:fmt-check"'),
            "profile_checks = 1\n" + self.compact,
            self.compact + '\n[profile_checks]\n"python.uv-lock" = "absent"',
            self.compact + '\n[profile_checks]\n"python.uv-lock" = "dev:check-core-sync-check"',
            self.compact + '\n[profile_checks]\n"core.license-policy" = "lint:checks"',
            self.compact.replace(TASKS[2], "dev:check-python-uv-lock-other"),
            self.compact.replace(TASKS[6], "other"),
            self.compact.replace('"test"', "42"),
            *(f"{tier} = []\n" + self.compact for tier in db.TIERS),
            *(
                self.compact.replace('"test"', json.dumps(name))
                for name in (
                    "",
                    " ",
                    "a b",
                    "ci:e2e",
                    "fast",
                    "dev:full",
                    "dev:measure",
                    "--list",
                    "X=1",
                )
            ),
        ]
        with patch.object(db.subprocess, "run") as run:
            for value in invalid:
                with subtests.test(value=value):
                    self.gates.write_text(value)
                    with pytest.raises(db.DevbaseError):
                        db.cmd_tier(self.project, str(BASE), "fast")
            run.assert_not_called()

    def test_full_only_and_equal_boundaries(self):
        self.config.write_text(
            '[devbase]\nprofiles = ["core"]\ncomponents = ["security.secrets"]\n'
            'exclude_components = ["core.license-policy"]\n'
        )
        self.gates.write_text(
            'required = ["dev:check-core-sync-check", "dev:check-core-prek-validate", '
            '"dev:check-security-secrets"]\n[tier_end]\n'
            'fast = "dev:check-core-prek-validate"\npre-push = "dev:check-core-prek-validate"'
        )
        data, checks = self.context()
        assert db.validate_gates_data(data, checks) == []
        assert data["fast"] == data["pre-push"]
        self.gates.write_text(
            self.gates.read_text().replace(
                'pre-push = "dev:check-core-prek-validate"',
                'pre-push = "dev:check-security-secrets"',
            )
        )
        with pytest.raises(db.DevbaseError, match=r"security.secrets"):
            self.context()

    def test_check_diagnoses_missing_mapping(self):
        self.gates.write_text(self.compact.replace(TASKS[2], "other"))
        with redirect_stdout(io.StringIO()) as output:
            assert db.cmd_gates(self.project, str(BASE)) == 1
            assert db.cmd_check(self.project, str(BASE)) == 1
        assert "GATES: profile check 'python.uv-lock'" in output.getvalue()

    def test_moving_a_boundary_changes_only_the_requested_prefix(self):
        def trace(tier):
            with patch.object(db.subprocess, "run") as run:
                run.return_value.returncode = 0
                assert db.cmd_tier(self.project, str(BASE), tier) == 0
                for call in run.call_args_list:
                    assert call.kwargs["cwd"] == self.project
                return [call.args[0] for call in run.call_args_list]

        full = trace("full")
        assert trace("pre-push") == full[:10]
        self.gates.write_text(
            self.compact.replace('pre-push = "docs:models:check"', 'pre-push = "test"')
        )
        assert trace("pre-push") == full[:8]
        assert trace("fast") == full[:6]
        assert trace("full") == full

    def test_tier_stops_and_measure_continues(self):
        with patch.object(db.subprocess, "run") as run:
            run.return_value.returncode = 0
            for tier, tasks in PREFIXES.items():
                run.reset_mock()
                assert db.cmd_tier(self.project, str(BASE), tier) == 0
                assert [c.args[0] for c in run.call_args_list] == [
                    ["task", "--offline", name] for name in tasks
                ]
            run.reset_mock()
            run.return_value.returncode = 201
            assert db.cmd_tier(self.project, str(BASE), "full") == 201
            assert run.call_count == 1
            run.reset_mock()
            with redirect_stdout(io.StringIO()) as output:
                assert db.cmd_measure(self.project, str(BASE)) == 1
            assert [c.args[0] for c in run.call_args_list] == [
                ["task", "--offline", name] for name in TASKS
            ]
            for tier in json.loads(output.getvalue())["tiers"]:
                assert tier["first_failure"]["position"] == 1
                assert [t["task"] for t in tier["tasks"]] == PREFIXES[tier["tier"]]
                assert all(t["exit_code"] == 201 for t in tier["tasks"])

    def write_tasks(self, fail=0):
        (self.project / "taskfile.yml").write_text(
            "version: '3'\ntasks:\n"
            + "".join(
                f"  {name}:\n    cmds:\n      - echo {name} >> calls\n"
                + ("      - exit 9\n" if i == fail else "")
                for i, name in enumerate(TASKS, 1)
            )
        )
        (self.project / "calls").write_text("")

    def measure(self, expected):
        with redirect_stdout(io.StringIO()) as output:
            assert db.cmd_measure(self.project, str(BASE)) == expected
        return json.loads(output.getvalue())

    @pytest.mark.parametrize("fail", [0, 1, 7, 16])
    def test_real_prefixes_and_failures(self, fail):
        if fail == 7:
            # Exercise Task on the boundary between fast and the two longer tiers.
            self.write_tasks(fail)
            report = self.measure(1)
            calls = self.project / "calls"
            assert calls.read_text().splitlines() == TASKS
            calls.write_text("")
            assert db.cmd_tier(self.project, str(BASE), "full") != 0
            assert calls.read_text().splitlines() == TASKS[:7]
        else:
            outcomes = [
                SimpleNamespace(returncode=9 if i == fail else 0) for i in range(1, len(TASKS) + 1)
            ]
            with patch.object(db.subprocess, "run", side_effect=outcomes) as run:
                report = self.measure(int(bool(fail)))
            assert [call.args[0] for call in run.call_args_list] == [
                ["task", "--offline", name] for name in TASKS
            ]
        assert report["timing_mode"] == "single-pass-prefix"
        previous = []
        elapsed = 0
        for tier in report["tiers"]:
            tasks = tier["tasks"]
            assert [t["task"] for t in tasks] == PREFIXES[tier["tier"]]
            assert tasks[: len(previous)] == previous
            assert tier["duration_ms"] >= elapsed
            previous, elapsed = tasks, tier["duration_ms"]
            error = tier["first_failure"]
            if 0 < fail <= len(tasks):
                assert error["position"] == fail
                assert error["task"] == TASKS[fail - 1]
                assert error["exit_code"] == tasks[fail - 1]["exit_code"]
                assert error["exit_code"] != 0
                assert error["elapsed_ms"] <= elapsed
            else:
                assert error is None

    @pytest.mark.parametrize("repeat", [False, True])
    def test_real_explicit_sequences(self, repeat):
        _, checks = self.context()
        arrays = {**PREFIXES, "full": [TASKS[-1], *TASKS] if repeat else TASKS}
        self.gates.write_text(
            f"required = {json.dumps(TASKS)}\n"
            + "".join(f"{key} = {json.dumps(tasks)}\n" for key, tasks in arrays.items())
            + "[profile_checks]\n"
            + "".join(f'"{c.key}" = "{c.task_name}"\n' for c in checks)
        )
        expected = [name for tasks in arrays.values() for name in tasks]
        if repeat:
            self.write_tasks()
            report = self.measure(0)
            assert (self.project / "calls").read_text().splitlines() == expected
        else:
            with patch.object(
                db.subprocess, "run", return_value=SimpleNamespace(returncode=0)
            ) as run:
                report = self.measure(0)
            assert [call.args[0] for call in run.call_args_list] == [
                ["task", "--offline", name] for name in expected
            ]
        assert report["timing_mode"] == "independent"

    def test_documented_core_and_equal_endpoints(self):
        self.config.write_text('[devbase]\nprofiles = ["core"]\n')
        for locale in ("en", "ru"):
            text = (BASE / "docs" / locale / "reference/gates.md").read_text()
            example = next(b for b in text.split("```toml\n")[1:] if "[tier_end]" in b)
            self.gates.write_text(example.split("```")[0])
            data, checks = self.context()
            assert db.validate_gates_data(data, checks) == []
            assert [len(data[t]) for t in db.TIERS] == [2, 4, 5]
            self.gates.write_text(
                self.gates.read_text().replace('pre-push = "test"', 'pre-push = "build"')
            )
            data, checks = self.context()
            assert data["pre-push"] == data["full"]
            with patch.object(db.subprocess, "run") as run:
                run.return_value.returncode = 0
                _, push, full = self.measure(0)["tiers"]
                assert run.call_count == 5
                assert push["duration_ms"] == full["duration_ms"]


class TestExplicitGates:
    CHECK_KEYS = (
        "core.sync-check",
        "core.prek-validate",
        "core.license-policy",
        "python.uv-lock",
    )
    INVALID_NAMES = (
        "",
        " ",
        "\x00",
        "bad\x00name",
        "--version",
        "-v",
        "MODE=other",
        "X=1",
        "fast",
        "pre-push",
        "full",
        "dev:fast",
        "dev:pre-push",
        "dev:full",
        "dev:measure",
    )

    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path):
        self.project = tmp_path / "project"
        self.project.mkdir()
        self.gates = self.project / db.GATES_REL
        self.gates.parent.mkdir()
        self.gates_path = str(self.project / db.GATES_REL)
        self.config = self.project / db.CONFIG_REL
        self.config.write_text(
            '[devbase]\nprofiles = ["core"]\ncomponents = ["python.uv"]\n'
            'exclude_components = ["core.editorconfig", "core.license"]\n'
        )
        self.calls = self.project / "calls"

    def write_explicit(
        self,
        *,
        required=None,
        fast=None,
        prepush=None,
        full=None,
        mapping=None,
    ):
        arrays = {
            "required": ["first", "second"] if required is None else required,
            "fast": ["first"] if fast is None else fast,
            "pre-push": ["first", "second"] if prepush is None else prepush,
            "full": ["first", "second"] if full is None else full,
        }
        if mapping is None:
            mapping = {key: "second" for key in self.CHECK_KEYS}
        text = "".join(f"{key} = {json.dumps(tasks)}\n" for key, tasks in arrays.items())
        text += "[profile_checks]\n" + "".join(
            f"{json.dumps(key)} = {json.dumps(value)}\n" for key, value in mapping.items()
        )
        self.gates.write_text(text)

    def assert_rejected_everywhere(self, key_fragment, safe_name=None):
        with patch.object(db.subprocess, "run") as run:
            with redirect_stdout(io.StringIO()) as output:
                assert db.cmd_gates(self.project, str(BASE)) == 1
            gates_output = output.getvalue()
            assert self.gates_path in gates_output
            assert key_fragment in gates_output
            with redirect_stderr(io.StringIO()) as error:
                assert db.cmd_measure(self.project, str(BASE)) == 1
            measure_error = error.getvalue()
            assert self.gates_path in measure_error
            assert key_fragment in measure_error
            for tier in db.TIERS:
                with pytest.raises(db.DevbaseError) as raised:
                    db.cmd_tier(self.project, str(BASE), tier)
                assert self.gates_path in str(raised.value)
                assert key_fragment in str(raised.value)
            with redirect_stdout(io.StringIO()) as check_output:
                assert db.cmd_check(self.project, str(BASE)) == 1
            check_text = check_output.getvalue()
            assert "GATES:" in check_text
            assert self.gates_path in check_text
            assert key_fragment in check_text
            run.assert_not_called()
        if safe_name is not None:
            for text in (gates_output, measure_error, str(raised.value), check_text):
                assert safe_name not in text

    def test_invalid_names_rejected_before_dispatch_for_every_array(self, subtests):
        for name in self.INVALID_NAMES:
            with subtests.test(name=name):
                self.write_explicit(
                    required=["first", name],
                    fast=["first", name],
                    prepush=["first", name],
                    full=["first", name],
                )
                safe = (
                    name
                    if name in ("--version", "MODE=other", "dev:measure", "bad\x00name")
                    else None
                )
                with patch.object(db.subprocess, "run") as run:
                    with redirect_stdout(io.StringIO()) as output:
                        assert db.cmd_gates(self.project, str(BASE)) == 1
                    text = output.getvalue()
                    assert self.gates_path in text
                    for field in ("required", "fast", "pre-push", "full"):
                        assert f"key '{field}' position 2" in text
                    if safe is not None:
                        assert safe not in text
                    for tier in db.TIERS:
                        with pytest.raises(db.DevbaseError):
                            db.cmd_tier(self.project, str(BASE), tier)
                    run.assert_not_called()

    def test_invalid_second_entry_of_unrequested_tier_blocks_fast(self, subtests):
        for field in ("required", "fast", "pre-push", "full"):
            for name in ("--version", "MODE=other", "dev:measure", "bad\x00name"):
                with subtests.test(field=field, name=name):
                    arrays = {
                        "required": ["first", "second"],
                        "fast": ["first"],
                        "pre-push": ["first", "second"],
                        "full": ["first", "second"],
                    }
                    arrays[field] = ["first", name]
                    self.write_explicit(
                        required=arrays["required"],
                        fast=arrays["fast"],
                        prepush=arrays["pre-push"],
                        full=arrays["full"],
                    )
                    self.assert_rejected_everywhere(f"key '{field}' position 2", name)

    def test_invalid_selected_mapping_rejected_before_dispatch(self, subtests):
        for name in (
            "",
            " ",
            "bad\x00name",
            "--version",
            "MODE=other",
            "dev:measure",
            "fast",
            "dev:full",
        ):
            with subtests.test(name=name):
                mapping = {key: "second" for key in self.CHECK_KEYS}
                mapping["python.uv-lock"] = name
                self.write_explicit(mapping=mapping)
                fragment = "[profile_checks] key 'python.uv-lock'"
                safe = name if name not in ("", " ", "bad\x00name") else None
                if not name.strip():
                    self.assert_rejected_everywhere(fragment + ": mapping must be a non-empty")
                else:
                    self.assert_rejected_everywhere(fragment, safe)

    def test_check_reports_gates_with_manifest_without_launching_task(self):
        self.write_explicit(fast=["first", "--version"])
        commit = "a" * 40
        (self.project / db.MANIFEST_REL).write_text(
            json.dumps(
                {
                    "schema_version": 3,
                    "base_source": {
                        "url": db.BASE_SOURCE_URL,
                        "commit": commit,
                    },
                    "runtime_sha256": "0" * 64,
                    "base_fingerprint": "0" * 64,
                    "base_revision": commit,
                    "profiles": ["core"],
                    "components": [],
                    "files": {},
                }
            )
        )
        calls = []

        def fake_run(args, **kwargs):
            del kwargs
            calls.append(list(args))
            return SimpleNamespace(returncode=0, stdout=commit + "\n", stderr="")

        with (
            patch.object(db.subprocess, "run", side_effect=fake_run),
            redirect_stdout(io.StringIO()) as output,
        ):
            assert db.cmd_check(self.project, str(BASE)) == 1
        text = output.getvalue()
        assert "GATES:" in text
        assert self.gates_path in text
        assert "key 'fast' position 2" in text
        assert "--version" not in text
        assert calls
        assert not any(call and call[0] == "task" for call in calls)

    def test_foreign_generated_mapping_rejected_in_explicit_before_dispatch(self):
        foreign = "dev:check-core-sync-check"
        mapping = {key: "second" for key in self.CHECK_KEYS}
        mapping["core.license-policy"] = foreign
        self.write_explicit(
            required=["first", "second", foreign],
            fast=["first"],
            prepush=["first", "second", foreign],
            full=["first", "second", foreign],
            mapping=mapping,
        )
        self.assert_rejected_everywhere("'core.license-policy' cannot use another generated check")

    def test_strict_selected_license_mapping_and_own_task_tiers(self, subtests):
        self.write_explicit()
        data, checks = db._load_gate_context(self.project, str(BASE))
        assert db.validate_gates_data(data, checks, gates_path=self.project / db.GATES_REL) == []

        mapping = {key: "second" for key in self.CHECK_KEYS}
        mapping["python.uv-lock"] = "third"
        self.write_explicit(
            required=["first", "second"],
            fast=["first"],
            prepush=["first", "second"],
            full=["first", "second", "third"],
            mapping=mapping,
        )
        data, checks = db._load_gate_context(self.project, str(BASE))
        assert db.validate_gates_data(data, checks, gates_path=self.project / db.GATES_REL) == []

        for overrides in (
            {"prepush": ["first"]},
            {"fast": ["first", "second"]},
            {"full": ["first"]},
        ):
            with subtests.test(overrides=overrides):
                self.write_explicit(**overrides)
                self.assert_rejected_everywhere(
                    "'core.license-policy' mapped task 'second' must run in pre-push, full only"
                )

        own = "dev:check-core-license-policy"
        for overrides in (
            {
                "fast": ["first", own],
                "prepush": ["first", "second"],
                "full": ["first", "second", own],
            },
            {"fast": ["first"], "prepush": ["first", "second"], "full": ["first", "second", own]},
        ):
            with subtests.test(own_overrides=overrides):
                self.write_explicit(**overrides)
                self.assert_rejected_everywhere(
                    f"'core.license-policy' generated task '{own}' must run in pre-push, full only"
                )

        self.write_explicit(
            required=["first", "second", own],
            fast=["first"],
            prepush=["first", "second", own],
            full=["first", "second", own],
        )
        data, checks = db._load_gate_context(self.project, str(BASE))
        assert db.validate_gates_data(data, checks, gates_path=self.project / db.GATES_REL) == []

    def test_wrapper_integration_invokes_generated_license_task(self, tmp_path):
        if shutil.which("task") is None:
            pytest.skip("Task is required for offline gate verification")
        self.write_explicit()
        _, checks = db._load_gate_context(self.project, str(BASE))
        mapping = {
            check.key: check.task_name for check in checks if check.key != "core.license-policy"
        }
        mapping["core.license-policy"] = "license-wrapper"
        non_license_tasks = sorted(
            check.task_name for check in checks if check.key != "core.license-policy"
        )
        full = [*non_license_tasks, "license-wrapper"]
        self.write_explicit(
            required=full,
            fast=[],
            prepush=["license-wrapper"],
            full=full,
            mapping=mapping,
        )
        (self.project / "taskfile.yml").write_text(
            "version: '3'\nincludes:\n  base:\n    taskfile: '{{.DEVBASE_TASKFILE}}'\n    flatten: true\n"
            "tasks:\n  license-wrapper:\n    cmds:\n"
            "      - task --offline dev:check-core-license-policy\n"
            "      - echo WRAPPER_OK >> calls\n"
        )
        env = isolated_env(
            DEVBASE_SOURCE=str(BASE),
            DEVBASE_TASKFILE=str(BASE / "remote/taskfile.yml"),
            XDG_CACHE_HOME=str(tmp_path / "cache"),
        )
        subprocess.run(["task", "--offline", "dev:sync"], env=env, cwd=self.project, check=True)
        with patch.dict(os.environ, env, clear=True):
            assert db.cmd_tier(self.project, str(BASE), "pre-push") == 0
        assert self.calls.read_text().splitlines() == ["WRAPPER_OK"]
        assert not (self.project / ".git").exists()

        config = self.project / db.CONFIG_REL
        original_config = config.read_text()
        config.write_text(original_config + '\n[license.inventory]\nrequired_locks = ["uv.lock"]\n')
        self.calls.unlink()
        subprocess.run(["task", "--offline", "dev:sync"], env=env, cwd=self.project, check=True)
        result = subprocess.run(
            ["task", "--offline", "license-wrapper"],
            cwd=self.project,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        assert "missing inventory: uv.lock" in result.stdout + result.stderr
        assert self.calls.read_text().splitlines() == ["WRAPPER_OK"]
        config.write_text(original_config)

    def test_target_cli_gates_reads_candidate_without_rewrite_or_wrapper_execution(self):
        self.config.write_text(self.config.read_text() + 'source = "/nonexistent/devbase-target"\n')
        mapping = {key: "second" for key in self.CHECK_KEYS}
        mapping["core.license-policy"] = "license-wrapper"
        self.write_explicit(
            required=["first", "second", "license-wrapper"],
            fast=["first"],
            prepush=["first", "second", "license-wrapper"],
            full=["first", "second", "license-wrapper"],
            mapping=mapping,
        )
        marker = self.project / "wrapper-ran"
        (self.project / "taskfile.yml").write_text(
            f"version: '3'\ntasks:\n  license-wrapper:\n    cmds:\n      - touch {marker}\n"
        )
        caller = self.project / "caller"
        caller.mkdir()
        gates_before = self.gates.read_bytes()
        command = [
            sys.executable,
            "-I",
            "-B",
            str(BASE / "scripts" / "devbase.py"),
            "gates",
            "--project",
            str(self.project),
            "--devbase",
            str(BASE),
        ]
        ok = subprocess.run(
            command,
            cwd=caller,
            env=isolated_env(PYTHONDONTWRITEBYTECODE="1"),
            capture_output=True,
            text=True,
            check=False,
        )
        assert ok.returncode == 0, ok.stdout + ok.stderr
        assert ok.stdout.strip() == "ok"
        assert self.gates.read_bytes() == gates_before
        assert not marker.exists()

        foreign = "dev:check-core-sync-check"
        mapping["core.license-policy"] = foreign
        self.write_explicit(
            required=["first", "second", foreign],
            fast=["first"],
            prepush=["first", "second", foreign],
            full=["first", "second", foreign],
            mapping=mapping,
        )
        invalid_before = self.gates.read_bytes()
        bad = subprocess.run(
            command,
            cwd=caller,
            env=isolated_env(PYTHONDONTWRITEBYTECODE="1"),
            capture_output=True,
            text=True,
            check=False,
        )
        assert bad.returncode != 0
        text = bad.stdout + bad.stderr
        assert str(self.gates) in text
        assert "core.license-policy" in text
        assert "cannot use another generated check" in text
        assert self.gates.read_bytes() == invalid_before
        assert not marker.exists()

    def test_legal_explicit_names_order_repetition_and_independent_tiers_preserved(self):
        mapping = {key: "unit_test" for key in self.CHECK_KEYS}
        mapping["core.license-policy"] = "docs:models:check"
        self.write_explicit(
            required=["ci:lint", "unit_test"],
            fast=["unit_test", "ci:lint"],
            prepush=["docs:models:check", "unit_test", "docs:models:check"],
            full=["unit_test", "ci:lint", "docs:models:check", "unit_test"],
            mapping=mapping,
        )
        data, checks = db._load_gate_context(self.project, str(BASE))
        assert db.validate_gates_data(data, checks, gates_path=self.project / db.GATES_REL) == []
        with patch.object(db.subprocess, "run") as run:
            run.return_value.returncode = 0
            assert db.cmd_tier(self.project, str(BASE), "pre-push") == 0
            assert [call.args[0] for call in run.call_args_list] == (
                [
                    ["task", "--offline", "docs:models:check"],
                    ["task", "--offline", "unit_test"],
                    ["task", "--offline", "docs:models:check"],
                ]
            )
            run.reset_mock()
            with redirect_stdout(io.StringIO()) as output:
                assert db.cmd_measure(self.project, str(BASE)) == 0
            report = json.loads(output.getvalue())
        assert report["timing_mode"] == "independent"
        assert [[t["task"] for t in tier["tasks"]] for tier in report["tiers"]] == (
            [
                ["unit_test", "ci:lint"],
                ["docs:models:check", "unit_test", "docs:models:check"],
                ["unit_test", "ci:lint", "docs:models:check", "unit_test"],
            ]
        )
        assert [call.args[0] for call in run.call_args_list] == (
            [
                ["task", "--offline", name]
                for name in (
                    "unit_test",
                    "ci:lint",
                    "docs:models:check",
                    "unit_test",
                    "docs:models:check",
                    "unit_test",
                    "ci:lint",
                    "docs:models:check",
                    "unit_test",
                )
            ]
        )

    def test_rejected_second_entry_with_real_task_starts_nothing(self, subtests):
        if shutil.which("task") is None:
            pytest.skip("Task is required for offline gate verification")
        (self.project / "taskfile.yml").write_text(
            "version: '3'\ntasks:\n"
            "  default:\n    cmds:\n      - echo default >> calls\n"
            "  first:\n    cmds:\n      - echo first >> calls\n"
            "  second:\n    cmds:\n      - echo second >> calls\n"
        )
        cases = (
            ({"fast": ["first", "--version"]}, "fast"),
            ({"full": ["first", "MODE=other"]}, "fast"),
            ({"prepush": ["first", "dev:measure"]}, "fast"),
            ({"full": ["first", "bad\x00name"]}, "fast"),
        )
        for overrides, tier in cases:
            with subtests.test(overrides=overrides):
                if self.calls.exists():
                    self.calls.unlink()
                self.write_explicit(**overrides)
                if "full" in overrides and overrides["full"][-1] == "bad\x00name":
                    assert "\\u0000" in self.gates.read_text()
                with pytest.raises(db.DevbaseError) as raised:
                    db.cmd_tier(self.project, str(BASE), tier)
                assert self.gates_path in str(raised.value)
                assert not self.calls.exists()
                with (
                    redirect_stdout(io.StringIO()) as output,
                    redirect_stderr(io.StringIO()) as error,
                ):
                    assert db.cmd_gates(self.project, str(BASE)) != 0
                    assert db.cmd_measure(self.project, str(BASE)) != 0
                    assert db.cmd_check(self.project, str(BASE)) != 0
                assert "GATES:" in output.getvalue()
                assert self.gates_path in output.getvalue() + error.getvalue()
                assert not self.calls.exists()
        if self.calls.exists():
            self.calls.unlink()
        mapping = {key: "second" for key in self.CHECK_KEYS}
        mapping["core.sync-check"] = "--version"
        self.write_explicit(mapping=mapping)
        with pytest.raises(db.DevbaseError):
            db.cmd_tier(self.project, str(BASE), "fast")
        assert not self.calls.exists()

        mapping["core.sync-check"] = "bad\x00name"
        self.write_explicit(mapping=mapping)
        assert "\\u0000" in self.gates.read_text()
        for command in ("gates", "measure", "check"):
            if self.calls.exists():
                self.calls.unlink()
            with subtests.test(command=command, mapping="bad\x00name"):
                with (
                    redirect_stdout(io.StringIO()) as output,
                    redirect_stderr(io.StringIO()) as error,
                ):
                    assert getattr(db, f"cmd_{command}")(self.project, str(BASE)) != 0
                assert not self.calls.exists()
                text = output.getvalue() + error.getvalue()
                if command == "check":
                    assert "GATES:" in text
                assert "[profile_checks] key 'core.sync-check'" in text
                with pytest.raises(db.DevbaseError):
                    db.cmd_tier(self.project, str(BASE), "fast")
                assert not self.calls.exists()

        self.write_explicit()
        assert db.cmd_tier(self.project, str(BASE), "fast") == 0
        assert self.calls.read_text().splitlines() == ["first"]
        assert not (self.project / ".git").exists()
