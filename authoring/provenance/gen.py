"""Random event-stream generator used for cross-checking and hidden cases.

Produces contract-valid inputs: unique job ids, cancel/boost only reference
live jobs, boosts always strictly increase priority, capacities never go
negative.
"""


def gen(rng, n_events, n_classes=2, max_qty=3, max_prio=6, max_cap=4):
    classes = {f"c{i}": rng.randint(0, max_cap) for i in range(n_classes)}
    events = []
    live = {}  # job_id -> current priority
    next_id = 0
    cls_names = list(classes)
    cur_cap = dict(classes)

    for _ in range(n_events):
        choices = ["submit"]
        if live:
            choices += ["cancel", "boost"]
        choices += ["capacity_change"]
        kind = rng.choice(choices)
        if kind == "submit":
            jid = f"j{next_id}"
            next_id += 1
            prio = rng.randint(0, max_prio)
            events.append({
                "type": "submit", "job_id": jid,
                "class": rng.choice(cls_names),
                "quantity": rng.randint(1, max_qty),
                "priority": prio,
            })
            live[jid] = prio
        elif kind == "cancel":
            jid = rng.choice(list(live))
            events.append({"type": "cancel", "job_id": jid})
            del live[jid]
        elif kind == "boost":
            jid = rng.choice(list(live))
            new_prio = live[jid] + rng.randint(1, 4)
            events.append({"type": "boost", "job_id": jid, "priority": new_prio})
            live[jid] = new_prio
        else:
            cls = rng.choice(cls_names)
            lo = -cur_cap[cls]
            delta = rng.randint(lo, max_cap)
            cur_cap[cls] += delta
            events.append({"type": "capacity_change", "class": cls, "delta": delta})

    return {"classes": classes, "events": events}
