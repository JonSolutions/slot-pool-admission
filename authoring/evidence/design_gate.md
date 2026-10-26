# Design gate (§6 self-check)

## 1. Closest textbook/named problem families, and why the required output isn't "apply the technique"

- **Priority queues / scheduling theory.** The grant and reclaim
  procedures are ordinary priority-ordered admission with tie-breaks.
  There's no scheduling *policy* to derive or optimize here (no EDF, no
  SJF, no makespan objective) — the policy is handed to the solver
  verbatim in the contract. The task never asks the agent to design or
  identify a scheduling discipline; it asks for a bug in bookkeeping that
  keeps an already-fully-specified discipline internally consistent.
- **Cache invalidation / dirty-flag patterns.** "Remember to invalidate a
  cache when its input changes" is a general software engineering
  principle, not a named algorithm with citable steps. There's no paper or
  textbook chapter that says "here is the invalidation rule for a
  priority-sorted roster under a field-only mutation" — it has to be
  derived from the *specific* combination of what CONTRACT.md defines and
  what the shipped code caches, not recalled.
- **Concurrency / race conditions.** The bug has the *flavor* of a race
  (state read after it should have been invalidated) but there is no
  concurrency in this task at all — it's a single-threaded, fully
  deterministic replay. This rules out reaching for any citable
  concurrency-control technique (locks, versioning schemes, CRDTs); none
  of them apply, and an agent that tries to import that vocabulary will
  find nothing to attach it to.
- **LP/network-flow sensitivity analysis** (the family the previous
  version of this task lived in). Structurally unrelated: there is no
  optimization problem, no dual, no flow network. Included here only to
  document that this design deliberately moved to a different reasoning
  crux after that family proved to be a citable-technique skeleton key
  (see project history) — the swap test below confirms the reasoning crux
  really is different, not just relabeled.

## 2. Swap test against prior work

The author's only prior submission (`degenerate-flow-sensitivity`, not
resubmitted) required LP duality / complementary slackness over a
degenerate min-cost-flow polytope — continuous optimization over a
network, ranged and rated via auxiliary flow problems. This task has no
network, no flow, no optimization, no numeric ranging at all: it is a
discrete state machine over named jobs and integer counts, and the defect
is a caching/bookkeeping omission, not a family of derivable numeric
ranges. Nothing from that task's reasoning approach (build the optimal
face via complementary slackness, then range a functional over it via one
more min-cost-flow call) transfers here — there is no "one more call"
that resolves stale-cache reasoning; it can only be found by tracing
exact event-by-event state by hand. The verification strategy is also
structurally different: that task's ground truth came from a second
solver algorithm (an LP relaxation / brute cycle-cancelling oracle); this
task's ground truth comes from a structurally different *code style*
(closures over plain dicts, full re-derivation every step, zero caching)
implementing the *same* stated rules, not a different algorithm family.

## 3. Is there a citable literature name for the exact fix needed here?

No. The fix is "invalidate a priority-sorted cache on a priority-changing
event, not only on membership-changing events." This is a specific
instance of a general engineering discipline (cache coherence), not a
named algorithm, theorem, or technique with a citation. Searching for the
bug's *symptom* in the abstract ("stale cache after boost") will not
surface a name to pattern-match against, because the actual content of
the fix is entirely local to this contract's specific data model — which
lists get cached, which events touch them, and which one is missed. An
agent has to read CONTRACT.md, understand which of the six data mutations
change membership versus which change ranking, and trace the one branch
that does the latter without the code beside it doing the former's
cleanup. There is no way to shortcut that by recalling a named result.
