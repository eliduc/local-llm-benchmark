"""Which jobs have to run again after a change (docs/SPEC.md section 3)."""
import sys

sys.setrecursionlimit(1000000)              # manifests can be 50,000 jobs deep


def stale_set(jobs, changed):
    changed = set(changed)
    memo = {}

    def hands_on(name):                     # does this job hand staleness on to its dependents?
        if name not in memo:
            job = jobs[name]
            if job.frozen:
                memo[name] = False
            else:
                memo[name] = name in changed or any(hands_on(dep) for dep in job.deps)
        return memo[name]

    return {name for name in jobs if not jobs[name].frozen and hands_on(name)}
