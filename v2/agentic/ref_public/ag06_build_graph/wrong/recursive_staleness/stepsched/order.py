"""Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
import heapq

from .errors import CycleError


def build_order(jobs):
    waiting = {}
    dependents = {name: [] for name in jobs}
    for name, job in jobs.items():
        deps = set(job.deps)
        waiting[name] = len(deps)
        for dep in deps:
            dependents[dep].append(name)
    ready = [(jobs[name].prio, jobs[name].frozen, name) for name, count in waiting.items() if count == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        name = heapq.heappop(ready)[-1]
        order.append(name)
        for child in dependents[name]:
            waiting[child] -= 1
            if waiting[child] == 0:
                heapq.heappush(ready, (jobs[child].prio, jobs[child].frozen, child))
    if len(order) != len(jobs):
        stuck = sorted(name for name, count in waiting.items() if count)[:5]
        raise CycleError("dependency cycle among: %s" % ", ".join(stuck))
    return order
