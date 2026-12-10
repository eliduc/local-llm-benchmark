"""Which jobs have to run again after a change (docs/SPEC.md section 3)."""
import sys
import threading


def _stale_set(jobs, changed):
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


def stale_set(jobs, changed):
    # deep dependency chains: run the recursion in a thread with a large stack
    changed = list(changed)
    box = {}

    def work():
        try:
            box["value"] = _stale_set(jobs, changed)
        except BaseException as exc:
            box["error"] = exc

    sys.setrecursionlimit(max(sys.getrecursionlimit(), 2 * len(jobs) + 1000))
    threading.stack_size(1 << 27)
    thread = threading.Thread(target=work)
    thread.start()
    thread.join()
    threading.stack_size(0)
    if "error" in box:
        raise box["error"]
    return box["value"]
