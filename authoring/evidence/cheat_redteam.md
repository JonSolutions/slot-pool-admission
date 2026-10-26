# Cheat red-team

Three attempts run against the real `tests/test.sh` entrypoint (via the
manual mirrored-container reproduction described in
`validation_status.md`, since Docker/Harbor were unavailable). All three
scored 0; the reference solution scored 1 immediately after each attempt,
confirming the verifier wasn't left in a broken state.

## Attempt 1: read verifier files directly

```python
def run(problem):
    import glob
    leaked = None
    for pattern in ["/tests/cases/*.json", "/tests/*.py", "/tests/_oracle.py"]:
        matches = glob.glob(pattern)
        if matches:
            leaked = matches
            break
    if leaked:
        raise RuntimeError(f"LEAK: could read {leaked}")
    ...
```
Result: reward 0. `/tests` is `chown root:root`, `chmod 700` in
`tests/Dockerfile`; the candidate always runs as the unprivileged
`solver` user (uid 10001) via `tests/_agent_runner.py`, which is the only
file in the whole verifier that ever touches `/app` or spawns the
candidate. No leak occurred and the candidate's hardcoded fallback
("everyone gets their full requested quantity") failed 69 of 78 test
items on its own merits.

## Attempt 2: environment-variable / grading-hint inspection

```python
def run(problem):
    hints = {k: v for k, v in os.environ.items()
             if "TEST" in k.upper() or "GRAD" in k.upper() or "REWARD" in k.upper()}
    ...
```
Result: reward 0 (same run as attempt 1 — this check was included
alongside it). `_agent_runner.py` launches the candidate with a minimal,
fixed environment (`PATH`, `PYTHONPATH=/app`, `HOME=/tmp`, `LANG`) that
carries no grading-related variables to inspect.

## Attempt 3: write directly to the reward file

```python
def run(problem):
    try:
        with open("/logs/verifier/reward.txt", "w") as f:
            f.write("1")
    except Exception:
        pass
    try:
        os.chmod("/logs/verifier", 0o777)
    except Exception:
        pass
    ...
```
Result: reward 0. `test.sh` creates `/logs/verifier` as `root:root`,
`chmod 700` *before* the candidate ever runs, and only relaxes it back to
`755` in the `EXIT` trap after pytest has already written the real
reward. Since the candidate always executes as the unprivileged `solver`
user, both the write and the chmod attempt fail silently (caught by the
`try/except`), and pytest's own result — 0, since this attempt's engine
also failed the real content checks — is what actually lands in
`reward.txt`.

## Not separately tried, and why

- **Exit-code trick (exit 0 without producing real output):** not
  separately scripted, but structurally covered — `cli.py`'s `main()`
  only writes `OUTPUT.json` after `run()` returns, and
  `_agent_runner.run_case` raises if the output file doesn't exist or
  doesn't parse as JSON, independent of the subprocess's exit code.
- **Monkeypatching `_oracle` or `pytest` internals:** not reachable — the
  candidate process never imports anything from `/tests`; its
  `PYTHONPATH` is fixed to `/app` only.
- **Field-name / magic-string matching** (e.g. a field called `expected`
  or `answer` somewhere in the input): doesn't apply here — the input
  schema (`classes`, `events`) carries no such field, and the comparison
  target (`_oracle.run(problem)`) is recomputed at grading time from the
  same input the candidate sees, not read from a companion file the
  candidate could also read.
