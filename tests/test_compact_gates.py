import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import devbase as db

BASE = Path(__file__).resolve().parents[1]
TASKS = [
    "dev:check-core-sync-check",
    "dev:check-core-lefthook-validate",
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


class CompactGates(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.project = Path(directory.name)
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
        self.assertEqual(len(checks), 4)
        self.assertEqual([], db.validate_gates_data(compact, checks))
        arrays = {"required": TASKS, **PREFIXES}
        self.assertEqual(48, sum(map(len, arrays.values())))
        self.assertEqual(16, len(compact["required"]))
        self.gates.write_text(
            "".join(f"{key} = {json.dumps(tasks)}\n" for key, tasks in arrays.items())
            + "[profile_checks]\n"
            + "".join(f'"{c.key}" = "{c.task_name}"\n' for c in checks)
        )
        self.assertEqual(compact, self.context()[0])

    def test_explicit_arrays_still_require_mapping_and_allow_independent_tiers(self):
        self.gates.write_text(
            f'required = ["test"]\nfast = ["lint:checks"]\npre-push = ["test"]\n'
            f"full = {json.dumps(TASKS)}\n"
        )
        data, checks = self.context()
        self.assertEqual(len(db.validate_gates_data(data, checks)), 4)
        data["profile_checks"] = {c.key: c.task_name for c in checks}
        self.assertEqual([], db.validate_gates_data(data, checks))
        self.assertEqual(data["pre-push"], ["test"])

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
            self.assertEqual([], db.validate_gates_data(data, checks))
            self.assertEqual(data["profile_checks"]["core.sync-check"], replacement)
            self.assertEqual(data["profile_checks"]["python.uv-lock"], "lint:checks")
            self.assertNotIn("python.pytest", data["profile_checks"])

    def test_invalid_before_dispatch(self):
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
                with self.subTest(value=value):
                    self.gates.write_text(value)
                    with self.assertRaises(db.DevbaseError):
                        db.cmd_tier(self.project, str(BASE), "fast")
            run.assert_not_called()

    def test_full_only_and_equal_boundaries(self):
        self.config.write_text(
            '[devbase]\nprofiles = ["core"]\ncomponents = ["security.secrets"]\n'
            'exclude_components = ["core.license-policy"]\n'
        )
        self.gates.write_text(
            'required = ["dev:check-core-sync-check", "dev:check-core-lefthook-validate", '
            '"dev:check-security-secrets"]\n[tier_end]\n'
            'fast = "dev:check-core-lefthook-validate"\npre-push = "dev:check-core-lefthook-validate"'
        )
        data, checks = self.context()
        self.assertEqual([], db.validate_gates_data(data, checks))
        self.assertEqual(data["fast"], data["pre-push"])
        self.gates.write_text(
            self.gates.read_text().replace(
                'pre-push = "dev:check-core-lefthook-validate"',
                'pre-push = "dev:check-security-secrets"',
            )
        )
        with self.assertRaisesRegex(db.DevbaseError, "security.secrets"):
            self.context()

    def test_check_diagnoses_missing_mapping(self):
        self.gates.write_text(self.compact.replace(TASKS[2], "other"))
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(db.cmd_gates(self.project, str(BASE)), 1)
            self.assertEqual(db.cmd_check(self.project, str(BASE)), 1)
        self.assertIn("GATES: profile check 'python.uv-lock'", output.getvalue())

    def test_tier_stops_and_measure_continues(self):
        with patch.object(db.subprocess, "run") as run:
            run.return_value.returncode = 0
            for tier, tasks in PREFIXES.items():
                run.reset_mock()
                self.assertEqual(db.cmd_tier(self.project, str(BASE), tier), 0)
                self.assertEqual(
                    [c.args[0] for c in run.call_args_list],
                    [["task", "--offline", name] for name in tasks],
                )
            run.reset_mock()
            run.return_value.returncode = 201
            self.assertEqual(db.cmd_tier(self.project, str(BASE), "full"), 201)
            self.assertEqual(run.call_count, 1)
            run.reset_mock()
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(db.cmd_measure(self.project, str(BASE)), 1)
            self.assertEqual(
                [c.args[0] for c in run.call_args_list],
                [["task", "--offline", name] for name in TASKS],
            )
            for tier in json.loads(output.getvalue())["tiers"]:
                self.assertEqual(tier["first_failure"]["position"], 1)
                self.assertEqual([t["task"] for t in tier["tasks"]], PREFIXES[tier["tier"]])
                self.assertTrue(all(t["exit_code"] == 201 for t in tier["tasks"]))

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
            self.assertEqual(db.cmd_measure(self.project, str(BASE)), expected)
        return json.loads(output.getvalue())

    def test_real_prefixes_and_failures(self):
        calls = self.project / "calls"
        for fail in (0, 1, 7, 16):
            with self.subTest(fail=fail):
                self.write_tasks(fail)
                report = self.measure(int(bool(fail)))
                self.assertEqual(report["timing_mode"], "single-pass-prefix")
                self.assertEqual(calls.read_text().splitlines(), TASKS)
                previous = []
                elapsed = 0
                for tier in report["tiers"]:
                    tasks = tier["tasks"]
                    self.assertEqual([t["task"] for t in tasks], PREFIXES[tier["tier"]])
                    self.assertEqual(tasks[: len(previous)], previous)
                    self.assertGreaterEqual(tier["duration_ms"], elapsed)
                    previous, elapsed = tasks, tier["duration_ms"]
                    error = tier["first_failure"]
                    if 0 < fail <= len(tasks):
                        self.assertEqual(error["position"], fail)
                        self.assertEqual(error["task"], TASKS[fail - 1])
                        self.assertEqual(error["exit_code"], tasks[fail - 1]["exit_code"])
                        self.assertNotEqual(error["exit_code"], 0)
                        self.assertLessEqual(error["elapsed_ms"], elapsed)
                    else:
                        self.assertIsNone(error)
                if fail == 7:
                    calls.write_text("")
                    self.assertNotEqual(db.cmd_tier(self.project, str(BASE), "full"), 0)
                    self.assertEqual(calls.read_text().splitlines(), TASKS[:7])

    def test_real_explicit_sequences(self):
        _, checks = self.context()
        for full in (TASKS, [TASKS[-1], *TASKS]):
            self.write_tasks()
            arrays = {**PREFIXES, "full": full}
            self.gates.write_text(
                f"required = {json.dumps(TASKS)}\n"
                + "".join(f"{key} = {json.dumps(tasks)}\n" for key, tasks in arrays.items())
                + "[profile_checks]\n"
                + "".join(f'"{c.key}" = "{c.task_name}"\n' for c in checks)
            )
            self.assertEqual(self.measure(0)["timing_mode"], "independent")
            self.assertEqual(
                (self.project / "calls").read_text().splitlines(),
                [name for tasks in arrays.values() for name in tasks],
            )

    def test_documented_core_and_equal_endpoints(self):
        self.config.write_text('[devbase]\nprofiles = ["core"]\n')
        for locale in ("en", "ru"):
            text = (BASE / "docs" / locale / "reference/gates.md").read_text()
            example = next(b for b in text.split("```toml\n")[1:] if "[tier_end]" in b)
            self.gates.write_text(example.split("```")[0])
            data, checks = self.context()
            self.assertEqual([], db.validate_gates_data(data, checks))
            self.assertEqual([len(data[t]) for t in db.TIERS], [2, 4, 5])
            self.gates.write_text(
                self.gates.read_text().replace('pre-push = "test"', 'pre-push = "build"')
            )
            data, checks = self.context()
            self.assertEqual(data["pre-push"], data["full"])
            with patch.object(db.subprocess, "run") as run:
                run.return_value.returncode = 0
                _, push, full = self.measure(0)["tiers"]
                self.assertEqual(run.call_count, 5)
                self.assertEqual(push["duration_ms"], full["duration_ms"])
