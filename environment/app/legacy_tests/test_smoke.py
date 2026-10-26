"""Basic sanity checks against the public examples. Not exhaustive -- see
docs/CONTRACT.md for the full behaviour these examples don't exercise."""
import json
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
EXAMPLES = APP / "examples"


def _run(name, tmp_path):
    out_path = tmp_path / f"{name}_out.json"
    subprocess.run(
        [sys.executable, "-m", "slotpool", "run",
         str(EXAMPLES / f"{name}.json"), str(out_path)],
        cwd=APP, check=True,
    )
    return json.loads(out_path.read_text())


def test_net1(tmp_path):
    expected = json.loads((EXAMPLES / "net1_expected.json").read_text())
    assert _run("net1", tmp_path) == expected


def test_net2(tmp_path):
    expected = json.loads((EXAMPLES / "net2_expected.json").read_text())
    assert _run("net2", tmp_path) == expected


def test_net3(tmp_path):
    expected = json.loads((EXAMPLES / "net3_expected.json").read_text())
    assert _run("net3", tmp_path) == expected
