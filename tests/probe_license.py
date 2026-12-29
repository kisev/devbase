import subprocess
import sys
import tempfile
from pathlib import Path

from tests.test_pack_license import SCRIPT, pack, populate_demo


def test_installed_providers():
    """Explicit acceptance probe. Ordinary discovery must work without either provider."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        populate_demo(root)

        def run():
            return subprocess.run(
                [sys.executable, "-IB", SCRIPT, "licenses", "--project", root],
                check=True,
                capture_output=True,
                text=True,
                timeout=100,
            ).stdout

        report = run()
        assert "Coverage: incomplete" in report
        assert "development tool ruff" in report
        assert "Compatibility: OSADL" in report
        assert "via jq-" in report
        assert "Project: MIT source: LICENSE" in report
        problems = set()
        reverse = pack.matrix_row("GPL-3.0-only", problems)
        assert reverse["MIT"]["compatibility"] == "Yes"
        assert not problems
        assert "input-c@1.0.0 LicenseRef-Probe" in report
        assert "BUILD_TOOL_OF] tool use" in report
        assert "STATIC_LINK] compatible" in report
        assert "STATIC_LINK] conflict" in report
        (root / "LICENSE").unlink()
        unknown = run()
        assert "missing or ambiguous project grant" in unknown
        assert "] conflict" not in unknown
