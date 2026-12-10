"""Which jobs have to run again after a change (docs/SPEC.md section 3)."""
from .order import build_order


def stale_set(jobs, changed):
    changed = set(changed)
    stale = set()
    for name in build_order(jobs):          # dependencies are decided before their dependents
        job = jobs[name]
        if name in changed:
            stale.add(name)                 # a changed job is stale
        if job.frozen:
            continue
        if name in changed or any(dep in stale for dep in job.deps):
            stale.add(name)
    return stale
