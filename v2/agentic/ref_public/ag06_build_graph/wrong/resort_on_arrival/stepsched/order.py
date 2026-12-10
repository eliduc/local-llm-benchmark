"""Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
from .errors import CycleError


def build_order(jobs):
    waiting = {name: len(set(job.deps)) for name, job in jobs.items()}
    dependents = {}
    for name, job in jobs.items():
        for dep in set(job.deps):
            dependents.setdefault(dep, []).append(name)
    candidates = [(jobs[name].prio, jobs[name].frozen, name) for name, count in waiting.items() if count == 0]
    unsorted = True
    order = []
    while candidates:
        if unsorted:
            candidates.sort(reverse=True)       # best candidate last
            unsorted = False
        name = candidates.pop()[-1]
        order.append(name)
        for child in dependents.get(name, ()):
            waiting[child] -= 1
            if waiting[child] == 0:
                candidates.append((jobs[child].prio, jobs[child].frozen, child))
                unsorted = True
    if len(order) != len(jobs):
        raise CycleError("dependency cycle among: %s" % ", ".join(sorted(set(jobs) - set(order))[:5]))
    return order
