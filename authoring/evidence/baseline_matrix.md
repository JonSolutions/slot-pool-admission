# Baseline / discrimination matrix

Measured by `authoring/provenance/build_cases.py` and
`authoring/provenance/crosscheck.py`. This task has exactly one planted
defect (the boost handler never rebuilds its class's cached ranking), so
there is no multi-defect ablation table to build — the "buggy" and
"fixed" states are the only two points on this axis, one line apart in
the diff (`solution/engine.py` adds a single `self._rebuild(job.cls)`
call at the top of the `boost` branch, plus the two calls to `_grant`
inside the `_grant`/`_reclaim` loops already rebuilding after every unit
change identically in both files). What's measured instead is exactly
what the project's own methodology asks for when a defect is genuinely
singular: proof that the random fuzz corpus alone under-detects it, and
that the hand-built corpus reliably does not.

## Fixed engine vs. independent oracle (tests/_oracle.py)

| Trial set | n | mismatches |
|---|---|---|
| Cross-check corpus A (varied event counts 3-40, 1-3 classes) | 4,000 | 0 |
| Cross-check corpus B (varied event counts 1-80, 1-5 classes) | 20,000 | 0 |
| Shipped hidden cases (60 generated + 9 crafted + 1 scale) | 70 | 0 |

Zero mismatches across 24,070 total cases is the evidence the reference
solution is correct, not merely "passes the cases it was tuned against."

## Shipped (buggy) engine vs. independent oracle

| Trial set | n | mismatches | rate |
|---|---|---|---|
| Cross-check corpus A | 4,000 | 28 | 0.7% |
| Cross-check corpus B | 20,000 | 122 | 0.61% |
| Shipped hidden: generated (60) | 60 | 0 | 0.0% |
| Shipped hidden: crafted adversarial (9) | 9 | 8 | 88.9% |
| Public examples (3) + legacy smoke test | 3 | 0 | 0.0% |

This is the empirical proof the project's methodology asks for: a random
suite of even significant size (4,000-20,000 trials) only exposes the
defect a fraction of a percent of the time, and the 60-case generated
slice of the actual hidden set happened to catch zero of them (consistent
with that base rate — expected value under a 0.6% rate over 60 trials is
well under 1). The hand-built adversarial cases, by contrast, were each
constructed around the specific mechanic (a boost's effect on a class's
cached order being read for the first time by a grant, a reclaim, or a
preemption decision, before any intervening submit/cancel/capacity event
has a chance to force a rebuild) and catch it 8 times out of 9 — the 9th
crafted case (`reclaim_tiebreak_no_boost`) deliberately contains no boost
at all and is a plain sanity check that the reclaim tie-break direction
itself (opposite of the grant tie-break, per CONTRACT.md) is implemented
correctly independent of the cache defect; both engines correctly agree
on it.

## Why a single grant/reclaim call can only expose the defect once

Investigated directly while constructing witnesses: both `_grant` and
`_reclaim` rebuild the affected class's cache immediately after every
single unit changes hands. This means a stale cache can only produce a
wrong decision on the *first* pick made after the poisoning boost and
before any other event touches that class — any subsequent pick within
the same call, or in a later call, already sees a freshly rebuilt cache.
Early witness attempts that opened up multiple units of capacity at once
(letting several picks happen inside one `_grant` call) frequently
"self-healed": the first, wrong pick still ended up being someone who
belonged in the correct final winner set anyway, so the final per-job
counts matched despite the intermediate order being wrong. All 8 crafted
witnesses that do discriminate were built to open or remove exactly one
unit of capacity (or trigger exactly one preemption/reclaim step) as the
very first thing that reads the roster after the poisoning boost, which
is what makes the wrong first pick visible in the final state rather than
absorbed by a later correct pick. This is recorded here because it's also
the honest explanation for the 0.6%-of-random-cases discrimination rate:
most random sequences either don't put a boost immediately before a
tightly-sized capacity change on the same class, or they do but the wrong
first pick happens to land in the correct winner set anyway.
