"""Which jobs have to run again after a change (docs/SPEC.md section 3)."""


def stale_set(jobs, changed):
    handing_on = {name for name in changed if name in jobs and not jobs[name].frozen}
    grew = True
    while grew:
        grew = False
        for name, job in jobs.items():
            if name not in handing_on and not job.frozen and any(dep in handing_on for dep in job.deps):
                handing_on.add(name)
                grew = True
    return {name for name in handing_on if not jobs[name].frozen}
