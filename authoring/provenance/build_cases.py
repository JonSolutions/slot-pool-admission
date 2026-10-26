"""Builds the public examples and the hidden test cases, and checks:
 - the fixed engine matches the independent oracle on every one
 - the buggy shipped engine fails on the adversarial ones (and on a
   reasonable share of the generated ones)
"""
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


# ---------------------------------------------------------------- crafted
# Each of these is built around one fact about the shipped cache: the
# very first time an event reads a class's cached order after a `boost`
# has changed a priority without a rebuild, the read can be wrong -- but
# any grant or reclaim that actually moves a unit rebuilds immediately
# afterward, so a *second* pick in the same pass already self-heals. So
# every witness here does exactly one capacity-opening or capacity-losing
# unit right after the relevant boost(s), never a burst that would give
# the cache a free second chance to catch up before the mistake shows.

def hand_crafted():
    cases = {}

    cases["boost_then_open"] = {
        "classes": {"gpu-a": 0},
        "events": [
            {"type": "submit", "job_id": "A", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "B", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "boost", "job_id": "B", "priority": 5},
            {"type": "capacity_change", "class": "gpu-a", "delta": 1},
        ],
    }

    cases["boost_then_open_among_four"] = {
        "classes": {"gpu-a": 0},
        "events": [
            {"type": "submit", "job_id": "A", "class": "gpu-a", "quantity": 1, "priority": 2},
            {"type": "submit", "job_id": "B", "class": "gpu-a", "quantity": 1, "priority": 2},
            {"type": "submit", "job_id": "C", "class": "gpu-a", "quantity": 1, "priority": 2},
            {"type": "submit", "job_id": "D", "class": "gpu-a", "quantity": 1, "priority": 2},
            {"type": "boost", "job_id": "D", "priority": 9},
            {"type": "capacity_change", "class": "gpu-a", "delta": 1},
        ],
    }

    cases["boost_preempt_wrong_target"] = {
        "classes": {"gpu-a": 2},
        "events": [
            {"type": "submit", "job_id": "H1", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "H2", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "B", "class": "gpu-a", "quantity": 1, "priority": 5},
            {"type": "boost", "job_id": "H2", "priority": 100},
            {"type": "boost", "job_id": "B", "priority": 6},
        ],
    }

    cases["double_boost"] = {
        "classes": {"gpu-a": 0},
        "events": [
            {"type": "submit", "job_id": "A", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "B", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "C", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "boost", "job_id": "C", "priority": 3},
            {"type": "boost", "job_id": "C", "priority": 20},
            {"type": "capacity_change", "class": "gpu-a", "delta": 1},
        ],
    }

    cases["reclaim_after_stale_boost"] = {
        "classes": {"gpu-a": 2},
        "events": [
            {"type": "submit", "job_id": "H1", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "H2", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "boost", "job_id": "H2", "priority": 10},
            {"type": "capacity_change", "class": "gpu-a", "delta": -1},
        ],
    }

    cases["reclaim_tiebreak_no_boost"] = {
        "classes": {"gpu-a": 2},
        "events": [
            {"type": "submit", "job_id": "A", "class": "gpu-a", "quantity": 1, "priority": 5},
            {"type": "submit", "job_id": "B", "class": "gpu-a", "quantity": 1, "priority": 5},
            {"type": "capacity_change", "class": "gpu-a", "delta": -1},
        ],
    }

    cases["cascading_reclaim_single_step"] = {
        "classes": {"gpu-a": 4},
        "events": [
            {"type": "submit", "job_id": "A", "class": "gpu-a", "quantity": 1, "priority": 4},
            {"type": "submit", "job_id": "B", "class": "gpu-a", "quantity": 1, "priority": 3},
            {"type": "submit", "job_id": "C", "class": "gpu-a", "quantity": 1, "priority": 2},
            {"type": "submit", "job_id": "D", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "boost", "job_id": "D", "priority": 3},  # ties B's priority; loses tie (larger ident)
            {"type": "capacity_change", "class": "gpu-a", "delta": -1},
        ],
    }

    cases["two_classes_isolated"] = {
        "classes": {"gpu-a": 0, "gpu-b": 0},
        "events": [
            {"type": "submit", "job_id": "A1", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "A2", "class": "gpu-a", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "B1", "class": "gpu-b", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "B2", "class": "gpu-b", "quantity": 1, "priority": 1},
            {"type": "boost", "job_id": "A2", "priority": 9},
            {"type": "capacity_change", "class": "gpu-b", "delta": 1},
            {"type": "capacity_change", "class": "gpu-a", "delta": 1},
        ],
    }

    cases["long_chain_multi_class"] = {
        "classes": {"gpu-a": 1, "gpu-b": 2},
        "events": [
            {"type": "submit", "job_id": "A1", "class": "gpu-a", "quantity": 1, "priority": 2},
            {"type": "submit", "job_id": "A2", "class": "gpu-a", "quantity": 1, "priority": 2},
            {"type": "submit", "job_id": "B1", "class": "gpu-b", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "B2", "class": "gpu-b", "quantity": 1, "priority": 1},
            {"type": "submit", "job_id": "B3", "class": "gpu-b", "quantity": 1, "priority": 5},
            {"type": "boost", "job_id": "A2", "priority": 9},
            {"type": "boost", "job_id": "B2", "priority": 20},
            {"type": "capacity_change", "class": "gpu-a", "delta": 1},
            {"type": "boost", "job_id": "B3", "priority": 25},
        ],
    }

    return cases


def build():
    oracle = load_oracle()
    buggy = load_engine(Path("/tmp/xcheck/buggy_pkg"))
    fixed = load_engine(Path("/tmp/xcheck/fixed_pkg"))

    hidden_dir = ROOT / "tests" / "cases"
    hidden_dir.mkdir(parents=True, exist_ok=True)
    for f in hidden_dir.glob("*.json"):
        f.unlink()

    manifest = []

    crafted = hand_crafted()
    n_buggy_fail_crafted = 0
    for name, problem in crafted.items():
        ref = oracle.run(problem)
        got_fixed = fixed.run(problem)
        assert got_fixed == ref, f"fixed engine disagrees with oracle on {name}: {got_fixed} vs {ref}"
        got_buggy = buggy.run(problem)
        fails = got_buggy != ref
        n_buggy_fail_crafted += fails
        case_id = f"crafted_{name}"
        with open(hidden_dir / f"{case_id}.json", "w") as fh:
            json.dump({"input": problem, "expected": ref}, fh, indent=1)
        manifest.append((case_id, fails))
        print(f"  {case_id}: buggy {'DIVERGES' if fails else 'matches'} (ref={ref['jobs']})")

    print(f"hand-crafted: {n_buggy_fail_crafted}/{len(crafted)} caught the bug")

    rng = random.Random(20260925)
    n_generated = 60
    n_buggy_fail_gen = 0
    for i in range(n_generated):
        n_events = rng.choice([5, 8, 12, 20, 30, 50, 80, 120])
        n_classes = rng.choice([1, 1, 2, 2, 3, 5])
        problem = gen(rng, n_events, n_classes=n_classes,
                      max_qty=rng.choice([1, 1, 2, 3, 5]),
                      max_prio=rng.choice([2, 3, 5, 8, 16]),
                      max_cap=rng.choice([0, 0, 1, 2, 4, 8]))
        ref = oracle.run(problem)
        assert fixed.run(problem) == ref, f"fixed engine disagrees with oracle on generated_{i:03d}"
        got_buggy = buggy.run(problem)
        fails = got_buggy != ref
        n_buggy_fail_gen += fails
        case_id = f"generated_{i:03d}"
        with open(hidden_dir / f"{case_id}.json", "w") as fh:
            json.dump({"input": problem, "expected": ref}, fh, indent=1)
        manifest.append((case_id, fails))

    big = gen(rng, 3500, n_classes=25, max_qty=4, max_prio=50, max_cap=20)
    ref = oracle.run(big)
    assert fixed.run(big) == ref
    with open(hidden_dir / "scale_large.json", "w") as fh:
        json.dump({"input": big, "expected": ref}, fh, indent=1)
    manifest.append(("scale_large", buggy.run(big) != ref))

    print(f"generated: {n_buggy_fail_gen}/{n_generated} caught the bug "
          f"({100.0*n_buggy_fail_gen/n_generated:.1f}%)")
    total_fail = sum(1 for _, f in manifest if f)
    print(f"total hidden cases: {len(manifest)}, buggy engine fails {total_fail} of them")

    with open(ROOT / "authoring" / "evidence" / "case_manifest.json", "w") as fh:
        json.dump(manifest, fh, indent=1)


if __name__ == "__main__":
    build()
