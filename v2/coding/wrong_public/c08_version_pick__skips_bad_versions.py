import re

STAGES = ['a', 'b', 'rc']                    # pre-release stages, earliest first
PARTS = 4                                    # the largest number of numeric parts
_VERSION = re.compile(r"(0|[1-9][0-9]*)((?:\.(?:0|[1-9][0-9]*)){0,3})(?:(a|b|rc)(0|[1-9][0-9]*))?")
_CLAUSE = re.compile(r"(>=|<=|==|!=|>|<|~)\s*(\S+)")
FINAL = len(STAGES)


def _parse(text):
    m = _VERSION.fullmatch(text) if isinstance(text, str) else None
    if not m:
        raise ValueError("bad version %r" % (text,))
    nums = [int(m.group(1))] + [int(x) for x in m.group(2).split(".")[1:]]
    stage = (STAGES.index(m.group(3)), int(m.group(4))) if m.group(3) else (FINAL, 0)
    return nums, stage


def _key(nums, stage):
    return (tuple(nums + [0] * (PARTS - len(nums))), stage)


def _clauses(constraint):
    tests = []
    for part in constraint.split(","):
        m = _CLAUSE.fullmatch(part.strip())
        if not m:
            raise ValueError("bad clause %r" % part)
        op, (nums, stage) = m.group(1), _parse(m.group(2))
        key = _key(nums, stage)
        if op == "~":
            if stage[0] != FINAL:
                raise ValueError("bad compatible clause %r" % part)
            upper = _key([nums[0] + 1], (FINAL, 0))
            tests.append(lambda k, lo=key, hi=upper: lo <= k < hi)
        else:
            tests.append({">=": lambda k, v=key: k >= v, "<=": lambda k, v=key: k <= v,
                          "==": lambda k, v=key: k == v, "!=": lambda k, v=key: k != v,
                          ">": lambda k, v=key: k > v, "<": lambda k, v=key: k < v}[op])
    return tests


def best_version(available, constraint):
    tests = _clauses(constraint)
    parsed = []
    for text in available:
        try:
            parsed.append((text, _key(*_parse(text))))
        except ValueError:
            pass
    matching = [(text, key) for text, key in parsed if all(t(key) for t in tests)]
    finals = [(text, key) for text, key in matching if key[1][0] == FINAL]
    best = None
    for text, key in finals or matching:
        if best is None or key < best[1]:
            best = (text, key)
    return best[0] if best else None
