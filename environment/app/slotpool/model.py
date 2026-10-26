"""Shared data containers for slotpool. Correct, not part of what needs fixing."""

from dataclasses import dataclass


@dataclass
class Job:
    job_id: str
    ident: int
    cls: str
    quantity: int
    priority: int
    held: int = 0
    cancelled: bool = False

    @property
    def pending(self) -> bool:
        return (not self.cancelled) and self.held < self.quantity


class Pool:
    def __init__(self, classes):
        self.capacity = dict(classes)
        self.held_total = {c: 0 for c in classes}
        self.jobs = {}

    def active_jobs_in(self, cls):
        return [j for j in self.jobs.values() if (not j.cancelled) and j.cls == cls]

    def pending_jobs_in(self, cls):
        return [j for j in self.active_jobs_in(cls) if j.pending]

    def holders_in(self, cls):
        return [j for j in self.active_jobs_in(cls) if j.held > 0]
