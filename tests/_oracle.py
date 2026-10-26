"""Independent ground truth for slotpool.

Written from CONTRACT.md alone, not from the shipped or reference engine
code: plain dict state, closures instead of classes, and every ranking is
recomputed by a fresh scan every time it's needed -- there is no cached
ordering anywhere in this file, so a stale-cache defect in the engine
under test cannot also be present here by construction. This is the file
`test_hidden.py` treats as truth.
"""


def run(problem):
    capacity = dict(problem["classes"])
    held_total = {c: 0 for c in capacity}
    jobs = {}  # job_id -> {cls, quantity, priority, held, cancelled, ident}

    def pending_in(cls):
        return [jid for jid, j in jobs.items()
                if not j["cancelled"] and j["cls"] == cls and j["held"] < j["quantity"]]

    def holders_in(cls):
        return [jid for jid, j in jobs.items()
                if not j["cancelled"] and j["cls"] == cls and j["held"] > 0]

    def grant(cls):
        while held_total[cls] < capacity[cls]:
            cands = pending_in(cls)
            if not cands:
                return
            best = min(cands, key=lambda jid: (-jobs[jid]["priority"], jobs[jid]["ident"]))
            jobs[best]["held"] += 1
            held_total[cls] += 1

    def reclaim(cls):
        while held_total[cls] > capacity[cls]:
            cands = holders_in(cls)
            worst = min(cands, key=lambda jid: (jobs[jid]["priority"], -jobs[jid]["ident"]))
            jobs[worst]["held"] -= 1
            held_total[cls] -= 1

    for ident, ev in enumerate(problem["events"]):
        kind = ev["type"]
        if kind == "submit":
            jobs[ev["job_id"]] = {
                "cls": ev["class"], "quantity": ev["quantity"],
                "priority": ev["priority"], "held": 0,
                "cancelled": False, "ident": ident,
            }
            grant(ev["class"])
        elif kind == "cancel":
            j = jobs[ev["job_id"]]
            cls = j["cls"]
            if j["held"] > 0:
                held_total[cls] -= j["held"]
                j["held"] = 0
            j["cancelled"] = True
            grant(cls)
        elif kind == "boost":
            j = jobs[ev["job_id"]]
            j["priority"] = ev["priority"]
            cls = j["cls"]
            if j["held"] >= j["quantity"]:
                continue
            grant(cls)
            while j["held"] < j["quantity"]:
                holders = holders_in(cls)
                if not holders:
                    break
                worst = min(holders, key=lambda jid: (jobs[jid]["priority"], -jobs[jid]["ident"]))
                if not (jobs[worst]["priority"] < j["priority"]):
                    break
                jobs[worst]["held"] -= 1
                held_total[cls] -= 1
                grant(cls)
        elif kind == "capacity_change":
            cls = ev["class"]
            capacity[cls] += ev["delta"]
            if held_total[cls] > capacity[cls]:
                reclaim(cls)
            elif held_total[cls] < capacity[cls]:
                grant(cls)
        else:
            raise ValueError(f"unknown event type {kind!r}")

    return {"jobs": {jid: j["held"] for jid, j in jobs.items()}}
