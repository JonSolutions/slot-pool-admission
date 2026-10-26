import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _agent_runner  # noqa: E402
import _oracle  # noqa: E402

CASES_DIR = Path(__file__).resolve().parent / "cases"


def load_cases():
    cases = []
    for path in sorted(CASES_DIR.glob("*.json")):
        data = json.loads(path.read_text())
        cases.append((path.stem, data["input"], data["expected"]))
    return cases
