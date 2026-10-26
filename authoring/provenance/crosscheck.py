import importlib
import importlib.util
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "authoring" / "provenance"))
from gen import gen  # noqa: E402


def load_oracle():
    spec = importlib.util.spec_from_file_location("oracle", ROOT / "tests" / "_oracle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_engine(pkg_root):
    sys.path.insert(0, str(pkg_root))
    for name in list(sys.modules):
        if name == "slotpool" or name.startswith("slotpool."):
            del sys.modules[name]
    import slotpool.engine as eng
    sys.path.pop(0)
    return eng


def main():
    oracle = load_oracle()
    buggy = load_engine(Path("/tmp/xcheck/buggy_pkg"))
    fixed = load_engine(Path("/tmp/xcheck/fixed_pkg"))

    rng = random.Random(12345)
    n_trials = 4000
    mismatches_fixed = 0
    mismatches_buggy = 0
    first_fixed_mismatch = None

    for i in range(n_trials):
        n_events = rng.randint(3, 40)
        problem = gen(rng, n_events, n_classes=rng.choice([1, 2, 3]),
                      max_qty=rng.choice([1, 2, 3]), max_prio=rng.choice([2, 4, 8]),
                      max_cap=rng.choice([0, 1, 2, 4]))
        ref = oracle.run(problem)
        got_fixed = fixed.run(problem)
        got_buggy = buggy.run(problem)
        if got_fixed != ref:
            mismatches_fixed += 1
            if first_fixed_mismatch is None:
                first_fixed_mismatch = (problem, ref, got_fixed)
        if got_buggy != ref:
            mismatches_buggy += 1

    print(f"trials: {n_trials}")
    print(f"fixed vs oracle mismatches: {mismatches_fixed}")
    print(f"buggy vs oracle mismatches: {mismatches_buggy} "
          f"({100.0*mismatches_buggy/n_trials:.1f}%)")
    if first_fixed_mismatch:
        print("FIRST FIXED-VS-ORACLE MISMATCH (there should be none):")
        print(json.dumps(first_fixed_mismatch, indent=2))


if __name__ == "__main__":
    main()
