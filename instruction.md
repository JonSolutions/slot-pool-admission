`/app/slotpool` replays a log of resource requests against a small pool of
capacity classes and reports, for every job that ever asked for something,
how many units it ends up holding once the whole log has been processed.
Think of it as the admission logic behind a shared pool of scarce slots —
lab instruments, cloud accelerators, loading docks, whatever — where jobs
arrive wanting some quantity of a class, sometimes get bumped up in
priority later, sometimes give up and leave, and the pool's own capacity
can grow or shrink over time too. `/app/docs/CONTRACT.md` spells out
exactly how requests get admitted, how priority ties are broken, what
happens when a job's priority rises enough to bump someone else out, and
what happens when capacity shrinks below what's already handed out. Read
it fully before touching anything — a couple of the tie-break rules are
the opposite of what you'd guess, on purpose, and the doc says so.

The current code gets this right on the three examples in
`/app/examples/` and on everything `/app/legacy_tests/test_smoke.py`
checks, but it was written with a caching shortcut that doesn't hold up
once you start combining a priority bump with other things happening to
the same pool around the same time. I'm not going to describe the
shortcut here — that's the part you're being asked to find — but I'll say
this much: whatever it is, it's confined to bookkeeping the code keeps
*between* events, not to any per-event rule in the contract being wrong
on its own. Every individual rule in CONTRACT.md, tested in isolation, is
implemented fine.

Fix `/app/slotpool/engine.py` so it matches the contract for every valid
input, no matter how many things happen to the same pool in whatever
order. It's the only file that gets collected for grading. It has to keep
working next to unmodified copies of `model.py`, `cli.py`, `__init__.py`
and `__main__.py`, so don't change the public shape of things — `cli.py`
still calls a top-level `run(problem)` in `engine.py`, and that's what
needs to keep existing. You can restructure the internals of
`engine.py` however you want, including dropping the caching approach
entirely, as long as it's still fast enough: at most 4000 events and 40
classes per input, and a run has to finish in 20 seconds on one CPU core.
The CLI is `python3 -m slotpool run INPUT.json OUTPUT.json`, run from
`/app`.

However you find the bug — reading the code closely, writing your own
small test scenarios and predicting what should happen by hand, whatever
— you'll get more out of constructing cases and checking them against
the contract than out of staring at the diff between what's granted and
what you expected, since the contract itself is what defines "expected"
here; there's no separate reference output to compare against until you
build one yourself. Grading uses Python 3.12, standard library only, no
network access, and doesn't care how you got there, only whether the
final `held` counts are right.

You have 14400 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
