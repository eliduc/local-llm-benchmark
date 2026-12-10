"""Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
from .errors import CycleError


def build_order(jobs):
    waiting = {name: len(set(job.deps)) for name, job in jobs.items()}
    dependents = {}
    for name, job in jobs.items():
        for dep in set(job.deps):
            dependents.setdefault(dep, []).append(name)
    candidates = {name for name, count in waiting.items() if count == 0}
    order = []
    while candidates:
        name = min(candidates, key=lambda n: (jobs[n].prio, jobs[n].frozen, n))
        candidates.remove(name)
        order.append(name)
        for child in dependents.get(name, ()):
            waiting[child] -= 1
            if waiting[child] == 0:
                candidates.add(child)
    if len(order) != len(jobs):
        raise CycleError("dependency cycle among: %s" % ", ".join(sorted(set(jobs) - set(order))[:5]))
    return order
