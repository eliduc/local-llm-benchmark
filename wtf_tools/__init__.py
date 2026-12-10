"""Helpers of the benchmark's own selftests (selftest_wtf.py, selftest_coding_tests.py).

cpu_child.py   run a trusted fixture program in a child process and meter the CPU time it uses,
               so that "this solution is fast" / "this solution cannot finish inside the limit"
               is a statement about the program and not about how busy the grading host was.

The WTF generators and oracles themselves live in ../wtf_oracles/ (gen_cases.py, cases_*.py,
wtf_*_oracle.py, crosscheck_a.py, detrand.py); selftest_wtf.py imports them from there.
"""
