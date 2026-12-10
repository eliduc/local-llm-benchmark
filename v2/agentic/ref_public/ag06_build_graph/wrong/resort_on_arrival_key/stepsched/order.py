"""Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
from .errors import CycleError


def build_order(jobs):
    def rank(name):
        return (jobs[name].prio, jobs[name].frozen, name)

    waiting = {name: len(set(job.deps)) for name, job in jobs.items()}
    dependents = {}
    for name, job in jobs.items():
        for dep in set(job.deps):
            dependents.setdefault(dep, []).append(name)
    candidates = sorted((name for name, count in waiting.items() if count == 0), key=rank)
    order = []
    while candidates:
        name = candidates.pop(0)
        order.append(name)
        arrived = False
        for child in dependents.get(name, ()):
            waiting[child] -= 1
            if waiting[child] == 0:
                candidates.append(child)
                arrived = True
        if arrived:
            candidates.sort(key=rank)
    if len(order) != len(jobs):
        raise CycleError("dependency cycle among: %s" % ", ".join(sorted(set(jobs) - set(order))[:5]))
    return order
