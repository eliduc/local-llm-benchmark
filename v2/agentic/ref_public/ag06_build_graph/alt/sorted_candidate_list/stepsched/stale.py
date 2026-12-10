"""Which jobs have to run again after a change (docs/SPEC.md section 3)."""


def stale_set(jobs, changed):
    dependents = {}
    for name, job in jobs.items():
        for dep in job.deps:
            dependents.setdefault(dep, []).append(name)
    stale = set()
    seen = set()                            # the jobs that hand staleness on
    stack = [name for name in changed if name in jobs and not jobs[name].frozen]
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        if not jobs[name].frozen:
            stale.add(name)
        for child in dependents.get(name, ()):
            if child not in seen and not jobs[child].frozen:
                stack.append(child)
    return stale
