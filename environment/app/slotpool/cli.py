import json
import sys

from .engine import run


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print("usage: python3 -m slotpool run INPUT.json OUTPUT.json"
              if not argv or argv[0] != "run"
              else "usage: python3 -m slotpool run INPUT.json OUTPUT.json",
              file=sys.stderr)
        return 2
    in_path, out_path = argv
    with open(in_path) as f:
        problem = json.load(f)
    report = run(problem)
    with open(out_path, "w") as f:
        json.dump(report, f)
    return 0


def entry(argv):
    # argv here is sys.argv[1:], first token is the subcommand "run"
    if not argv or argv[0] != "run":
        print("usage: python3 -m slotpool run INPUT.json OUTPUT.json", file=sys.stderr)
        return 2
    return main(argv[1:])
