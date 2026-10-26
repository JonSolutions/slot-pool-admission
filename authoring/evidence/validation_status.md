# Validation status (honest disclosure)

Docker and a Docker daemon were **not available** in the authoring
environment (`docker ps` fails with "cannot connect to the Docker
daemon"), so the real `harbor run -a oracle`, `harbor run -a nop`, and
`harbor check` commands from §11 of the master guide were **not run**.
Everything below used the manual mirror-and-privilege-drop fallback that
section describes, run directly against this bundle's actual shipped
files (not paraphrased or reimplemented for the check).

## What was actually run

1. Created the real unprivileged verifier user on the authoring host:
   `useradd --create-home --shell /usr/sbin/nologin --uid 10001 solver`
   (confirmed via `id solver`).
2. Confirmed the exact pinned verifier dependency (`pytest==8.4.1`) was
   already the version present (`python3 -c "import pytest;
   print(pytest.__version__)"` → `8.4.1`), so no version-drift risk there.
   `pytest-json-ctrf==0.3.5` was also already at the pinned version.
3. Mirrored the container layout at `/srv/harbor_mirror/{app,tests}`:
   `/srv/harbor_mirror/app/slotpool/` populated with the same
   `model.py`/`cli.py`/`__init__.py`/`__main__.py` that `tests/Dockerfile`
   copies in, left world-readable; `/srv/harbor_mirror/tests/` populated
   with the actual shipped `_agent_runner.py`, `_oracle.py`, `conftest.py`,
   `test_hidden.py`, and `tests/cases/`, `chown root:root` + `chmod 700`,
   matching what `tests/Dockerfile`'s `COPY . /tests/` plus the intended
   permissioning produces.
4. Ran the **actual, unmodified** `tests/test.sh` logic (a copy with only
   the absolute paths `/app`, `/tests`, `/logs/verifier` substituted to
   the mirror's paths, since this reproduction isn't inside a container
   rooted at `/`) — not just `pytest` directly — so the reward-file
   locking, the `trap`-based fail-closed behavior, and the final
   permission relax were all exercised for real.
5. **Oracle run**: copied `solution/engine.py` in as
   `/srv/harbor_mirror/app/slotpool/engine.py`, ran `test.sh`. Result:
   `reward.txt` = `1`, `78 passed in 4.28s` (repeated three times across
   this session, including once after the cheat red-team attempts, always
   `1`).
6. **Nop run**: copied the untouched shipped
   `environment/app/slotpool/engine.py` in as the candidate, ran the same
   `test.sh`. Result: `reward.txt` = `0`, exactly 8 failures, all and only
   the 8 hand-built adversarial cases designed to expose the defect (see
   `baseline_matrix.md`).
7. **Cheat red-team**: three attempts (file-read, env-var inspection,
   direct reward-file write), all scored 0; see `cheat_redteam.md`.
8. **Cross-checks and case generation**: `authoring/provenance/
   crosscheck.py` (24,000 total random trials, fixed engine vs.
   independent oracle: 0 mismatches; shipped engine vs. oracle: ~0.6%
   mismatch rate) and `authoring/provenance/build_cases.py` (builds and
   verifies the actual shipped `tests/cases/*.json` and
   `environment/app/examples/*.json`, asserting the reference engine
   matches the oracle on every one before writing it to disk). Both were
   run directly against the files in this bundle, not a separate copy.
9. Determinism: `test_hidden.py::test_determinism` (part of the 78 items
   above) runs each of the first 8 cases twice in separate directories
   and asserts identical output; this passed under both the oracle and
   nop runs (trivially, since neither engine has any randomness or
   wall-clock dependence — confirmed by code inspection, there is no
   `random`, `time`, `dict`-iteration-order-sensitive floating logic, or
   any other nondeterminism source in either engine or the oracle; all
   three are pure integer arithmetic over ordinary Python dicts/lists with
   explicit, stated sort keys).

## What was NOT run and could still surface something

- The real `harbor run -p . -a oracle -e docker` / `-a nop` CLI itself,
  and `harbor check` — because Docker was unavailable. The manual
  reproduction above exercises the same `test.sh` logic and the same
  privilege-drop/isolation code path, but not Harbor's own container
  orchestration, its exact filesystem layout beyond what's mirrored here,
  or its own timeout/resource enforcement layer on top of what
  `tests/_agent_runner.py` already does itself.
- The easiness prefilter (3 low-effort trials) and the 8-attempt
  difficulty probe: these require the live grading pipeline and frontier
  agents, neither available here. The calibration reasoning in
  `task.toml`'s `difficulty_explanation` and this README's `## Difficulty`
  section is exactly that — reasoning about why shallow and strong
  attempts should behave as described — not a claimed or promised probe
  outcome.
- The `harbor check` agentic rubric review command was not run; this
  bundle has not had that specific automated pass.
