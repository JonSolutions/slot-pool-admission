# slotpool admission contract

`python3 -m slotpool run INPUT.json OUTPUT.json` replays an admission log
against a pool of resource classes and writes the final holdings. This
document is the contract; where the code and this document disagree, the
code is wrong.

## The pool

`INPUT.json` holds:

- `classes`: an object mapping each class name to its starting integer
  capacity (`>= 0`), e.g. `{"gpu-a": 4, "gpu-b": 2}`.
- `events`: a list, already given in the exact order it must be processed
  (this is called *event order*; nothing needs to be sorted). Each event is
  one of:
  - `{"type": "submit", "job_id": ..., "class": ..., "quantity": N, "priority": P}`
    — a new job arrives wanting `N` units (`N >= 1`) of `class`, at
    priority `P` (any integer; higher means more important). `job_id`
    values are unique across the whole file and each `job_id` has exactly
    one `submit` event. `class` always names a key already present in the
    top-level `classes` object.
  - `{"type": "cancel", "job_id": ...}` — the job withdraws for good. Any
    units it currently holds are released back to the pool. A cancelled
    `job_id` never appears again.
  - `{"type": "boost", "job_id": ..., "priority": P}` — the job's priority
    changes to `P`, which is guaranteed to be strictly greater than its
    priority immediately before this event.
  - `{"type": "capacity_change", "class": ..., "delta": D}` — the class's
    capacity changes by `D` (`D` can be positive or negative; the input
    guarantees the resulting capacity is never negative).
  - `cancel` and `boost` always name a `job_id` that was submitted earlier
    in the list and has not been cancelled since. `capacity_change` always
    names a class that appears in `classes`.

A job's *identity number* is its position in `events` (0-based, counting
every event in the file, not just submits) — fixed forever at its `submit`
event and never changed by anything that happens to it later, including a
`boost`.

## Bookkeeping

Every submitted, not-yet-cancelled job has a current `priority` and a
current `held` count for its one class (`0 <= held <= quantity`). A job is
*pending* while `held < quantity`. A job that is later fully reclaimed or
preempted back down to `held = 0` stays exactly the same job — same
identity number, same `quantity`, whatever its current `priority` is at
that moment — it does not re-enter the pool as anything new.

Two orderings are used throughout, and they are opposite of each other —
this is deliberate, not a typo:

- **Grant order** (who gets a freed unit first): higher `priority` first;
  among ties, the *smaller* identity number first (the job that was
  submitted earlier in the file wins the tie).
- **Weakness order** (who loses a held unit first, used by reclaim and by
  preemption below): lower `priority` first; among ties, the *larger*
  identity number first (the job that was submitted later in the file
  loses the tie).

### Granting

Call a class *open* while it holds fewer units than its current capacity
and at least one active job is pending for it. Whenever a class becomes
open — because a job cancelled, was reclaimed, was preempted, or the
class's capacity just went up — hand out its free units one at a time:
each time, find the single pending job for that class that ranks first in
grant order among all currently pending jobs for that class, give it
exactly one unit (`held += 1`), and repeat. Stop the moment the class is
no longer open (no free unit left, or no pending job left for it).
Granting one unit can make the job that received it stop being pending,
which changes who ranks first next time — the ranking is always taken
fresh among whoever is still pending at that instant.

### Cancelling

On `cancel`, remove the job from the pool. If it held any units, those
units become free immediately, and granting (above) runs for that class
before the next event is processed.

### Capacity going up

On a `capacity_change` with the class ending up with more free room than
before, granting runs for that class before the next event is processed.

### Capacity going down (reclaim)

On a `capacity_change` that leaves a class holding more units than its new
capacity allows, take units back one at a time: each time, find the
current holder that ranks first in weakness order among every job that
currently holds at least one unit of that class, take back exactly one
unit from it (`held -= 1`; the job becomes pending again for that unit if
it now wants more than it holds), and repeat until the class's held total
equals its new capacity. A capacity decrease never leaves the class with
free room afterward, so no granting follows a reclaim.

### Boosting and preemption

On `boost`, the job's `priority` changes first, before anything else below
is evaluated. Then:

1. If the job is not pending (it already holds everything it asked for),
   stop — the new priority is simply on record for future comparisons.
2. Otherwise, run granting for the job's class as it stands right now
   (this may or may not give the boosted job anything, depending on who
   else is pending and how the freed units are ranked — a boost does not
   entitle the job to any specific unit, it only changes how it ranks).
3. If the job is still pending after that, and its class currently holds
   exactly its full capacity (no free room), repeat the following until
   the job is fully satisfied or no more progress is possible: look at the
   single current holder of that class that ranks first in weakness order;
   if that holder's priority is strictly less than the boosted job's
   current priority, take back exactly one unit from it (this may make the
   holder pending again) and immediately run granting for the class (the
   freed unit goes to whoever ranks first in grant order right now — which
   may or may not be the job that was boosted). If the first-ranked holder
   does **not** have strictly lower priority than the boosted job, stop —
   nothing more may be taken from anyone for this boost, even if the job
   is still pending afterward.

## The report

`OUTPUT.json` is `{"jobs": {...}}`, one entry per `job_id` that ever
appeared in a `submit` event, keyed by `job_id`, each value the job's
`held` count after every event in the file has been processed. A job that
was cancelled, or that never received anything, is still listed, with
whatever `held` value it had at the moment it left the pool (0 if it never
held anything, or whatever it held at the instant of its `cancel`).

## Limits

At most 4000 events and 40 classes per file, quantities and capacities
below 2000, priorities fit in a 32-bit signed integer. A run must finish
within 20 seconds on one CPU core.

## Library

`slotpool/model.py` provides the `Job` and `Pool` data containers used to
hold state. It is correct and is not part of what needs fixing.
