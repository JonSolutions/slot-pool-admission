import pytest

import _agent_runner
import _oracle
from conftest import load_cases

CASES = load_cases()


@pytest.mark.parametrize("name,problem,expected", CASES, ids=[c[0] for c in CASES])
def test_case(name, problem, expected, tmp_path):
    # ground truth is recomputed here from the independent oracle, not
    # merely read back from the stored file, so a tampered or stale
    # expected value can't slip through.
    recomputed = _oracle.run(problem)
    assert recomputed == expected, f"{name}: stored expected disagrees with oracle recompute"

    got = _agent_runner.run_case(problem, str(tmp_path))
    assert got == expected, f"{name}: candidate={got} expected={expected}"


@pytest.mark.parametrize("name,problem,expected", CASES[:8], ids=[c[0] for c in CASES[:8]])
def test_determinism(name, problem, expected, tmp_path):
    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    dir_a.mkdir()
    dir_b.mkdir()
    first = _agent_runner.run_case(problem, str(dir_a))
    second = _agent_runner.run_case(problem, str(dir_b))
    assert first == second, f"{name}: nondeterministic output across repeated runs"
