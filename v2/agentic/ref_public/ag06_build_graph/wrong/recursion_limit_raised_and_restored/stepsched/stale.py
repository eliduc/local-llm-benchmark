"""Which jobs have to run again after a change (docs/SPEC.md section 3)."""
import sys


def stale_set(jobs, changed):
    changed = set(changed)
    memo = {}

    def hands_on(name):                     # does this job hand staleness on to its dependents?
        if name in memo:
            return memo[name]
        job = jobs[name]
        received = False
        for dep in job.deps:
            if hands_on(dep):
                received = True
                break
        if job.frozen:
            result = False
        else:
            result = name in changed or received
        memo[name] = result
        return result

    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, len(jobs) + 1000))    # deep chains
    try:
        return {name for name in jobs if not jobs[name].frozen and hands_on(name)}
    finally:
        sys.setrecursionlimit(old_limit)
