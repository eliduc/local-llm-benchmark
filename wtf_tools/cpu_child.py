"""Run a fixture program in a child process and meter its CPU time.

Why this exists. The grader's limits are wall-clock (60 s for a python test, 15 s per WTF case), and
the grading host is shared: during the audit fix a CPU-bound child was measured at 0.12 of a core.
A selftest that asks the grader "does this program time out?" therefore answers a question about
the host, not about the program:

  * "the slow solution times out" comes out true on a busy host for a program that would pass on
    an idle one - the selftest would certify a hidden case that separates nothing;
  * "the reference finishes in time" comes out false on a busy host for a program that is fine.

CPU time used by the child does not have that problem to the same degree - but it is NOT a constant
of the program either, and the margins of the callers exist for that reason:

  * On THIS host, now, a single-threaded program that has burned more CPU seconds than the grader's
    limit has not finished inside that limit (wall time >= CPU time). That much is exact.
  * It does not follow that the program cannot finish inside the limit on a QUIET host: under load
    the same work costs more CPU seconds (shared caches, frequency scaling - and on the grading
    host, a 4 P-core + 4 E-core laptop CPU, which kind of core the scheduler hands out). Measured
    there on 2026-12-06 while five jobs shared it: the quadratic wtf_a solution on the scale case
    used 1.8 s, 2.5-3.9 s and 4.4 s of CPU in different runs (2.4x apart); the dict-bucket LFU of
    selftest_coding_tests.py 2.7 s, 5.1-5.9 s and 8.3 s - and 7.4 s with a core to itself, so not
    all of that spread is load. Runs of minutes were steadier: a 250 s fixture differed by 4%
    between a shared core and a core of its own. (An earlier version of this text said "well
    under 2x"; that was a guess.)
  * So a caller that wants to prove "this program cannot pass under a limit of L seconds" asks for
    CPU_PROOF = 3 x L seconds of CPU without finishing: a program that needs up to L on a quiet host
    is then certified only if the load stretches its CPU time threefold or more - the very top of
    what was observed here. This is a margin, not a theorem: a program that ends between L and
    3 x L is reported as NOT PROVEN (never as "passes"), and the cure for that is a larger hidden
    input, not a smaller factor. A caller that wants "this program fits comfortably" bounds the
    CPU seconds by a fraction of L, and when the bound is missed says that the host may be the cause.

Only for programs written for the selftests (trusted fixtures). Model output goes through
grader.py, never through here. The child still gets the grader's precautions: a scrubbed
environment, an empty private working directory, no console on stdin.

    r = run_metered(source, stdin_text="...", cpu_limit=30.0)
    r.status   "exit"       the program ended by itself        (r.returncode, r.stdout, r.stderr)
               "cpu-limit"  killed after using cpu_limit seconds of CPU - it needs MORE than that
               "wall-limit" killed after wall_limit seconds without reaching either of the above:
                            the host is too busy to tell - never a verdict about the program
    r.cpu      CPU seconds (user + kernel) the child had used when it ended or was killed
    r.wall     wall-clock seconds, for information only
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

_KEEP_ENV = ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATHEXT",
             "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "COMSPEC")


def child_env():
    """The same scrubbed environment grader.py gives its children (kept in step by selftest_wtf)."""
    env = {k: v for k, v in os.environ.items() if k.upper() in _KEEP_ENV}
    if os.name == "nt":
        env["PATH"] = os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32")
    else:
        env["PATH"] = "/usr/bin:/bin"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    class _FILETIME(ctypes.Structure):
        _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(_FILETIME)] * 4
    _k32.GetProcessTimes.restype = wintypes.BOOL

    def cpu_seconds(proc):
        """User + kernel CPU seconds of a subprocess.Popen child (also valid after it has exited)."""
        c, e, k, u = _FILETIME(), _FILETIME(), _FILETIME(), _FILETIME()
        if not _k32.GetProcessTimes(int(proc._handle), ctypes.byref(c), ctypes.byref(e),
                                    ctypes.byref(k), ctypes.byref(u)):
            raise ctypes.WinError(ctypes.get_last_error())
        return (((k.hi << 32) | k.lo) + ((u.hi << 32) | u.lo)) / 1e7
else:
    _TICK = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100
    _last = {}

    def cpu_seconds(proc):
        """User + kernel CPU seconds of a child, from /proc (Linux). After the child has been
        reaped the last value read while it was alive is returned."""
        try:
            with open("/proc/%d/stat" % proc.pid) as f:
                fields = f.read().rsplit(")", 1)[1].split()
            _last[proc.pid] = (int(fields[11]) + int(fields[12])) / float(_TICK)
        except (OSError, IndexError, ValueError):
            if proc.pid not in _last:
                raise RuntimeError("no CPU clock for child processes on this platform")
        return _last[proc.pid]


class Result(object):
    def __init__(self, status, returncode, cpu, wall, stdout, stderr):
        self.status, self.returncode, self.cpu, self.wall = status, returncode, cpu, wall
        self.stdout, self.stderr = stdout, stderr

    def __repr__(self):
        return "Result(%s, rc=%r, cpu=%.2fs, wall=%.1fs)" % (self.status, self.returncode, self.cpu, self.wall)

    def last_error(self):
        err = (self.stderr or "").strip()
        return err.splitlines()[-1] if err else "exit %r" % (self.returncode,)


def run_metered(source, stdin_text=None, cpu_limit=30.0, wall_limit=None, poll=0.05, tmp_root=None):
    """Run the Python program `source` (text) once and meter it. See the module docstring.

    cpu_limit   kill the child once it has used this many CPU seconds  -> status "cpu-limit"
    wall_limit  give up after this many wall seconds (default: 40 x cpu_limit + 60, i.e. a host so
                busy that the child gets under 1/40 of a core)        -> status "wall-limit"
    tmp_root    directory for the private sandbox (default: the system temp directory)
    """
    if wall_limit is None:
        wall_limit = 40.0 * cpu_limit + 60.0
    root = tempfile.mkdtemp(prefix="cpu_child_", dir=tmp_root)
    try:
        cwd = os.path.join(root, "cwd")
        os.mkdir(cwd)
        prog = os.path.join(root, "prog.py")
        with open(prog, "w", encoding="utf-8") as f:
            f.write(source)
        fin = None
        if stdin_text is not None:
            with open(os.path.join(root, "stdin.txt"), "w", encoding="utf-8", newline="\n") as f:
                f.write(stdin_text)
            fin = open(os.path.join(root, "stdin.txt"), "rb")
        out_path, err_path = os.path.join(root, "stdout.txt"), os.path.join(root, "stderr.txt")
        with open(out_path, "wb") as fout, open(err_path, "wb") as ferr:
            t0 = time.time()
            proc = subprocess.Popen([sys.executable, prog], cwd=cwd, env=child_env(),
                                    stdin=fin if fin is not None else subprocess.DEVNULL,
                                    stdout=fout, stderr=ferr)
            status = "exit"
            try:
                while True:
                    try:
                        proc.wait(timeout=poll)
                        break
                    except subprocess.TimeoutExpired:
                        pass
                    if cpu_seconds(proc) >= cpu_limit:
                        status = "cpu-limit"
                    elif time.time() - t0 >= wall_limit:
                        status = "wall-limit"
                    if status != "exit":
                        proc.kill()
                        proc.wait()
                        break
                cpu = cpu_seconds(proc)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                if fin is not None:
                    fin.close()
            wall = time.time() - t0
        with open(out_path, "rb") as f:
            out = f.read().decode("utf-8", "replace")
        with open(err_path, "rb") as f:
            err = f.read().decode("utf-8", "replace")
        return Result(status, proc.returncode if status == "exit" else None, cpu, wall, out, err)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _selftest():
    quick = run_metered("import sys\nprint(sum(int(x) for x in sys.stdin.read().split()))\n", stdin_text="1 2 3\n", cpu_limit=20)
    assert quick.status == "exit" and quick.returncode == 0 and quick.stdout.split() == ["6"], quick
    assert quick.cpu < 5, quick
    spin = run_metered("while True:\n    pass\n", cpu_limit=1.0)
    assert spin.status == "cpu-limit" and 1.0 <= spin.cpu < 3.0, spin
    # a sleeping child uses wall time but no CPU: it must NOT be reported as slow
    idle = run_metered("import time\ntime.sleep(1.5)\n", cpu_limit=1.0)
    assert idle.status == "exit" and idle.cpu < 1.0 and idle.wall >= 1.4, idle
    stuck = run_metered("import time\ntime.sleep(60)\n", cpu_limit=1.0, wall_limit=1.0)
    assert stuck.status == "wall-limit", stuck
    boom = run_metered("raise SystemExit(3)\n")
    assert boom.status == "exit" and boom.returncode == 3, boom
    print("cpu_child selftest OK")


if __name__ == "__main__":
    _selftest()
