"""Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
from .errors import CycleError


def build_order(jobs):
    order = []
    placed = set()
    remaining = dict(jobs)
    while remaining:
        ready = [name for name, job in remaining.items() if all(dep in placed for dep in job.deps)]
        if not ready:
            raise CycleError("dependency cycle among: %s" % ", ".join(sorted(remaining)[:5]))
        ready.sort(key=lambda n: (jobs[n].prio, jobs[n].frozen, n))
        name = ready[0]
        order.append(name)
        placed.add(name)
        del remaining[name]
    return order
