"""slotpool admission engine -- fixed.

Same caching strategy as the shipped engine, except a priority change from
`boost` also invalidates the class's cached ordering: the cache is sorted
by priority, so a priority change is exactly as much a reason to rebuild
it as adding or removing a member is, and the shipped code only handled
the latter.
"""

from .model import Job, Pool


def _grant_key(priority, ident):
    return (-priority, ident)


def _weak_key(priority, ident):
    return (priority, -ident)


class Engine:
    def __init__(self, problem):
        self.pool = Pool(problem["classes"])
        self._rosters = {}

    def _rebuild(self, cls):
        pool = self.pool
        pending = [j for j in pool.jobs.values()
                   if (not j.cancelled) and j.cls == cls and j.pending]
        holders = [j for j in pool.jobs.values()
                   if (not j.cancelled) and j.cls == cls and j.held > 0]
        pending.sort(key=lambda j: _grant_key(j.priority, j.ident))
        holders.sort(key=lambda j: _weak_key(j.priority, j.ident))
        self._rosters[cls] = {
            "grant_order": [j.job_id for j in pending],
            "weak_order": [j.job_id for j in holders],
        }

    def _roster(self, cls):
        if cls not in self._rosters:
            self._rebuild(cls)
        return self._rosters[cls]

    def _next_pending(self, cls):
        pool = self.pool
        roster = self._roster(cls)
        for jid in roster["grant_order"]:
            job = pool.jobs.get(jid)
            if job is not None and not job.cancelled and job.pending:
                return job
        return None

    def _next_holder(self, cls):
        pool = self.pool
        roster = self._roster(cls)
        for jid in roster["weak_order"]:
            job = pool.jobs.get(jid)
            if job is not None and not job.cancelled and job.held > 0:
                return job
        return None

    def _grant(self, cls):
        pool = self.pool
        while pool.held_total[cls] < pool.capacity[cls]:
            winner = self._next_pending(cls)
            if winner is None:
                return
            winner.held += 1
            pool.held_total[cls] += 1
            self._rebuild(cls)

    def _reclaim(self, cls):
        pool = self.pool
        while pool.held_total[cls] > pool.capacity[cls]:
            weakest = self._next_holder(cls)
            weakest.held -= 1
            pool.held_total[cls] -= 1
            self._rebuild(cls)

    def run(self, events):
        pool = self.pool
        for ident, ev in enumerate(events):
            t = ev["type"]
            if t == "submit":
                job = Job(job_id=ev["job_id"], ident=ident, cls=ev["class"],
                          quantity=ev["quantity"], priority=ev["priority"])
                pool.jobs[job.job_id] = job
                self._rebuild(job.cls)
                self._grant(job.cls)
            elif t == "cancel":
                job = pool.jobs[ev["job_id"]]
                cls = job.cls
                if job.held > 0:
                    pool.held_total[cls] -= job.held
                    job.held = 0
                job.cancelled = True
                self._rebuild(cls)
                self._grant(cls)
            elif t == "boost":
                job = pool.jobs[ev["job_id"]]
                job.priority = ev["priority"]
                # The cache is sorted by priority, so changing one is a
                # structural change to the order, not just a field update.
                self._rebuild(job.cls)
                if not job.pending:
                    continue
                self._grant(job.cls)
                if not job.pending:
                    continue
                cls = job.cls
                while job.pending:
                    weakest = self._next_holder(cls)
                    if weakest is None:
                        break
                    if not (weakest.priority < job.priority):
                        break
                    weakest.held -= 1
                    pool.held_total[cls] -= 1
                    self._rebuild(cls)
                    self._grant(cls)
            elif t == "capacity_change":
                cls = ev["class"]
                pool.capacity[cls] += ev["delta"]
                if pool.held_total[cls] > pool.capacity[cls]:
                    self._reclaim(cls)
                elif pool.held_total[cls] < pool.capacity[cls]:
                    self._grant(cls)
            else:
                raise ValueError(f"unknown event type {t!r}")
        return {"jobs": {j.job_id: j.held for j in pool.jobs.values()}}


def run(problem):
    return Engine(problem).run(problem["events"])
