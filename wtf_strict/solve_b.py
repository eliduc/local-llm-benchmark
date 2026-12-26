"""Task B, exact for N <= 8 only: our own enumeration. The problem itself: see README.md, "The problems".

There is no solver for the full size (N = 50) here. gen_cases.py therefore has small cases and, at N = 50, the one family whose
answer is known without a search: A = (1, .., 1, k) has the answer k.

python solve_b.py < input > output
"""
import sys

MOD = 998244353


def achievable_by_stack(n):
    m = 2 * n - 1
    base = n + 1
    pw = [base ** i for i in range(n)]
    out = set()
    stack = []

    def rec(j, code):
        if j == m:
            out.add(code)
            return
        saved = stack[:]
        # pop k = 0 .. len(stack) elements; previous greater = the new top (or none)
        for k in range(len(saved) + 1):
            del stack[:]
            stack.extend(saved[:len(saved) - k])
            prev = stack[-1] if stack else -1
            lo = max(prev + 1, j - n + 1, 0)
            hi = min(j, n - 1)
            d = 0
            for i in range(lo, hi + 1):
                d += pw[i]
            stack.append(j)
            rec(j + 1, code + d)
        del stack[:]
        stack.extend(saved)

    rec(0, 0)
    return {tuple((c // pw[i]) % base for i in range(n)) for c in out}


def count(a, achievable):
    return sum(1 for x in achievable if all(xi <= ai for xi, ai in zip(x, a))) % MOD


if __name__ == "__main__":
    v = list(map(int, sys.stdin.read().split()))
    if v[0] > 8: sys.exit("only N <= 8")
    print(count(v[1:1 + v[0]], achievable_by_stack(v[0])))
