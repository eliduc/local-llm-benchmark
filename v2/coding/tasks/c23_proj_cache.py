"""c23 - bug-fix project: TTL + LRU cache with two defects that mask each other.

Defect A (store.touch moves a used key to the WRONG end) makes the shown test fail. Defect B
(cache.put evicts before it drops expired entries) is hidden by A in a test that passes today:
repair A alone and that passing test starts to fail. Both must be found by reading the rules.

What the seed changes in the RULES of the package (returned as `_rules`), all of them in the two
files that carry the defects and that a repair has to return (cache.py, store.py):
  expires   an entry stored at t is gone AT t + ttl (clock() >= t + ttl), or it is still alive at
            that moment and gone only AFTER it (clock() > t + ttl)
  keys      keys() lists the least recently used key first, or the most recently used one first
  replace   put() on a live key starts its lifetime again, or leaves the moment it expires alone
2 x 2 x 2 = 8 sets of rules; the package docstring states them. A repair written for one set of
rules fails the hidden test of every other set. The seed also draws the times of the shown test.
"""
from lib import harness as H

EXPIRES = ("at", "after")
KEYS = ("lru_first", "mru_first")
REPLACE = ("renews", "keeps")


def all_rules():
    """Every set of rules build() can draw."""
    return [{"expires": e, "keys": k, "replace": r} for e in EXPIRES for k in KEYS for r in REPLACE]


RULE1 = {
    "at": '''An entry stored at time t expires at t + ttl: from that moment on (clock() >= t + ttl) it
   behaves as if it were absent.''',
    "after": '''An entry stored at time t is alive up to and including the moment t + ttl; after that
   moment (clock() > t + ttl) it has expired and behaves as if it were absent.''',
}
RULE3 = {
    "renews": '''put() stores or replaces the value; the entry becomes the most recently used one and its
   lifetime starts again.''',
    "keeps": '''put() stores or replaces the value; the entry becomes the most recently used one. A new
   entry starts its lifetime at the time of the put(); replacing the value of a live entry does
   NOT change the moment at which that entry expires.''',
}
KEYS_DOC = {"lru_first": "least recently used first", "mru_first": "most recently used first"}

INIT = '''\
"""ttlcache - a fixed-capacity cache whose entries expire.

    cache = Cache(capacity, ttl, clock)     clock() returns the current time (see ManualClock)
    cache.put(key, value)
    cache.get(key, default=None)
    cache.keys()                             live keys, <<KEYS_DOC>>
    len(cache)                               number of live entries
    cache.stats.hits / cache.stats.misses

Rules:
1. <<RULE1>>
2. get() of a live key returns its value and makes the entry the most recently used one. It
   does NOT extend the entry's lifetime. Every get() counts as one hit (value returned) or
   one miss (default returned).
3. <<RULE3>>
4. The cache never holds more than `capacity` entries. When a put() of a new key finds the
   cache full, the expired entries are dropped first; only if the cache is still full after
   that is the least recently used entry evicted.
"""
from .cache import Cache
from .clock import ManualClock

__all__ = ["Cache", "ManualClock"]
'''

CLOCK = '''\
"""A clock that only moves when told to (for tests and simulations)."""


class ManualClock:
    def __init__(self, now=0):
        self.now = now

    def advance(self, seconds):
        self.now += seconds

    def __call__(self):
        return self.now
'''

STORE = '''\
"""Entries in recency order."""
from collections import OrderedDict


class Store:
    """Maps key -> (value, expires_at), where expires_at is the time the entry was stored plus
    the lifetime.

    The entries are kept in recency order: the FIRST key is the least recently used one,
    the LAST key the most recently used one.
    """

    def __init__(self):
        self._entries = OrderedDict()

    def __len__(self):
        return len(self._entries)

    def __contains__(self, key):
        return key in self._entries

    def get(self, key):
        return self._entries[key]

    def put(self, key, value, expires_at):
        """Store or replace; the key becomes the most recently used."""
        self._entries[key] = (value, expires_at)
        self._entries.move_to_end(key)

    def touch(self, key):
        """Mark `key` as the most recently used."""
        self._entries.move_to_end(key)

    def remove(self, key):
        del self._entries[key]

    def pop_lru(self):
        """Remove and return the least recently used key."""
        return self._entries.popitem(last=False)[0]

    def keys(self):
        """Keys, least recently used first."""
        return list(self._entries)

    def expired_keys(self, now):
        """Keys of the entries that have expired at time `now`."""
        return [k for k, (_value, expires_at) in self._entries.items() if expires_at <<GONE_OP>> now]
'''

TOUCH_GOOD = '''        """Mark `key` as the most recently used."""
        self._entries.move_to_end(key)
'''
TOUCH_BAD = '''        """Mark `key` as the most recently used."""
        self._entries.move_to_end(key, last=False)
'''

STATS = '''\
"""Hit / miss counters."""


class Stats:
    def __init__(self):
        self.hits = 0
        self.misses = 0

    def as_dict(self):
        return {"hits": self.hits, "misses": self.misses}
'''

CACHE = '''\
"""The cache itself: see the rules in the package docstring."""
from .stats import Stats
from .store import Store


class Cache:
    def __init__(self, capacity, ttl, clock):
        if capacity < 1 or ttl <= 0:
            raise ValueError("capacity must be >= 1 and ttl > 0")
        self._capacity = capacity
        self._ttl = ttl
        self._clock = clock
        self._store = Store()
        self.stats = Stats()

    def get(self, key, default=None):
        now = self._clock()
        if key in self._store:
            value, expires_at = self._store.get(key)
            if expires_at <<LIVE_OP>> now:
                self._store.touch(key)
                self.stats.hits += 1
                return value
            self._store.remove(key)
        self.stats.misses += 1
        return default

<<PUT>>
    def keys(self):
        now = self._clock()
        return [k for k in <<KEYS_EXPR>> if self._store.get(k)[1] <<LIVE_OP>> now]

    def __len__(self):
        return len(self.keys())
'''

PUT = {
    "renews": '''\
    def put(self, key, value):
        now = self._clock()
        if key not in self._store and len(self._store) >= self._capacity:
            for old in self._store.expired_keys(now):
                self._store.remove(old)
            if len(self._store) >= self._capacity:
                self._store.pop_lru()
        self._store.put(key, value, now + self._ttl)
''',
    "keeps": '''\
    def put(self, key, value):
        now = self._clock()
        expires_at = now + self._ttl
        if key in self._store:
            old_expiry = self._store.get(key)[1]
            if old_expiry <<LIVE_OP>> now:                     # a live entry keeps its expiry time
                expires_at = old_expiry
        elif len(self._store) >= self._capacity:
            for old in self._store.expired_keys(now):
                self._store.remove(old)
            if len(self._store) >= self._capacity:
                self._store.pop_lru()
        self._store.put(key, value, expires_at)
''',
}

PUT_GOOD = '''            for old in self._store.expired_keys(now):
                self._store.remove(old)
            if len(self._store) >= self._capacity:
                self._store.pop_lru()
'''
PUT_BAD = '''            self._store.pop_lru()
            for old in self._store.expired_keys(now):
                self._store.remove(old)
'''

VISIBLE = '''\
"""Run with: python test_ttlcache.py"""
from ttlcache import Cache, ManualClock


def test_get_protects_an_entry_from_eviction():
    clock = ManualClock()
    cache = Cache(2, <<TTL_LONG>>, clock)
    cache.put("a", 1)
    cache.put("b", 2)
    assert cache.get("a") == 1
    cache.put("c", 3)                       # full: "b" is the least recently used entry
    assert cache.get("a") == 1, "entry 'a' was evicted although it was used last"
    assert cache.get("b") is None, "entry 'b' should have been evicted"


def test_expired_entry_makes_room():
    clock = ManualClock()
    cache = Cache(2, <<TTL>>, clock)
    cache.put("a", 1)
    clock.advance(<<D1>>)
    cache.put("b", 2)
    clock.advance(<<D2>>)
    assert cache.get("a") == 1
    clock.advance(<<D3>>)                       # "a" has expired, "b" is still alive
    cache.put("c", 3)
    assert cache.get("b") == 2, "live entry 'b' was evicted although 'a' had expired"
    assert cache.get("c") == 3


def test_get_does_not_extend_the_lifetime():
    clock = ManualClock()
    cache = Cache(3, <<TTL>>, clock)
    cache.put("a", 1)
    clock.advance(<<LAST>>)                       # the last moment at which "a" is alive
    assert cache.get("a") == 1
    clock.advance(1)
    assert cache.get("a") is None
    assert cache.stats.as_dict() == {"hits": 1, "misses": 1}
''' + H.VISIBLE_RUNNER

HIDDEN = '''\
import random
from ttlcache import Cache, ManualClock


class Model:
    """The rules of the package docstring, written the slow and obvious way."""

    def __init__(self, capacity, ttl):
        self.capacity, self.ttl, self.now = capacity, ttl, 0
        self.items = []                 # [key, value, time stored + ttl], least recently used first
        self.hits = self.misses = 0

    def _live(self):
        return [it for it in self.items if it[2] <<LIVE_OP>> self.now]

    def get(self, key, default=None):
        for it in self._live():
            if it[0] == key:
                self.items.remove(it)
                self.items.append(it)
                self.hits += 1
                return it[1]
        self.misses += 1
        return default

    def put(self, key, value):
        self.items = self._live()       # expired entries never take part in anything
        expires_at = self.now + self.ttl
        for it in self.items:
            if it[0] == key:
                self.items.remove(it)
                <<MODEL_REPLACE>>
                break
        else:
            if len(self.items) >= self.capacity:
                self.items.pop(0)
        self.items.append([key, value, expires_at])

    def keys(self):
        return [it[0] for it in self._live()]<<MODEL_KEYS>>


def scenario(seed, capacity, ttl, steps, keys):
    rng = random.Random(seed)
    clock = ManualClock()
    cache, model = Cache(capacity, ttl, clock), Model(capacity, ttl)
    for step in range(steps):
        where = "seed %d capacity %d ttl %d step %d" % (seed, capacity, ttl, step)
        r = rng.random()
        if r < 0.40:
            k, v = rng.choice(keys), rng.randrange(1000)
            cache.put(k, v)
            model.put(k, v)
        elif r < 0.75:
            k = rng.choice(keys)
            check_eq(cache.get(k, "absent"), model.get(k, "absent"), "get(%r), %s" % (k, where))
        elif r < 0.90:
            dt = rng.choice([1, 1, 2, ttl // 2, ttl - 1, ttl])
            clock.advance(dt)
            model.now += dt
        else:
            check_eq(cache.keys(), model.keys(), "keys(), %s" % where)
            check_eq(len(cache), len(model.keys()), "len(), %s" % where)
    check_eq(cache.keys(), model.keys(), "final keys(), seed %d" % seed)
    check_eq(cache.stats.as_dict(), {"hits": model.hits, "misses": model.misses}, "stats, seed %d" % seed)


# the two situations of the shown tests, with other numbers
clock = ManualClock()
cache = Cache(3, 1000, clock)
for k in "wxy":
    cache.put(k, k.upper())
check_eq(cache.get("w"), "W", "get of a live key")
cache.put("z", "Z")
check_eq(cache.keys(), <<KEYS_1>>, "after get(w) and a put into a full cache, x is the one evicted")
clock = ManualClock()
cache = Cache(2, 50, clock)
cache.put("p", 1)
clock.advance(20)
cache.put("q", 2)
clock.advance(5)
check_eq(cache.get("p"), 1, "get of a live key")
clock.advance(<<GONE_ADV>>)                         # p has just expired, q lives on
cache.put("r", 3)
check_eq(cache.keys(), <<KEYS_2>>, "the expired entry must go, not the live one")
check_eq(cache.get("p", "gone"), "gone", "expired entry")
# rule 1: the last moment of a lifetime and the first moment after it
clock = ManualClock()
cache = Cache(2, 10, clock)
cache.put("k", 1)
clock.advance(<<LAST_10>>)
check_eq(cache.get("k", "gone"), 1, "an entry at the last moment of its lifetime (rule 1)")
check_eq(cache.keys(), ["k"], "keys() at the last moment of a lifetime (rule 1)")
clock.advance(1)
check_eq(cache.keys(), [], "keys() at the first moment after a lifetime (rule 1)")
check_eq(cache.get("k", "gone"), "gone", "an entry at the first moment after its lifetime (rule 1)")
# rule 3: the value of a live entry is replaced at time 6, the entry was stored at time 0 with ttl 10
clock = ManualClock()
cache = Cache(2, 10, clock)
cache.put("k", 1)
clock.advance(6)
cache.put("k", 2)
check_eq(cache.get("k", "gone"), 2, "the replaced value")
clock.advance(6)
check_eq(cache.get("k", "gone"), <<REPLACED>>, "a replaced entry at time 12 (rule 3)")
master = random.Random(<<SEED>>)
for n in range(300):
    scenario(master.randrange(10 ** 9), master.choice([1, 2, 2, 3, 4]), master.choice([3, 5, 8, 20]),
             master.randint(20, 120), "abcdef"[:master.randint(2, 6)])
check_raises(ValueError, lambda: Cache(0, 10, ManualClock()), "capacity 0")
'''


def build(rng):
    expires = rng.choice(EXPIRES)
    keys = rng.choice(KEYS)
    replace = rng.choice(REPLACE)
    at = expires == "at"
    live_op, gone_op = (">", "<=") if at else (">=", "<")
    ttl = rng.choice([10, 12, 20, 30, 60])
    d1 = rng.randrange(2, ttl // 2)
    d2 = rng.randrange(1, ttl // 2 - 1) if ttl // 2 - 1 > 1 else 1
    d3 = ttl - d1 - d2 + (0 if at else 1)            # the first moment at which "a" has expired; "b" (stored at d1) lives on

    def ordered(lru_first):
        return repr(lru_first if keys == "lru_first" else lru_first[::-1])

    store = H.fill(STORE, GONE_OP=gone_op)
    cache = H.fill(CACHE, PUT=PUT[replace], LIVE_OP=live_op,
                   KEYS_EXPR="self._store.keys()" if keys == "lru_first" else "reversed(self._store.keys())")
    fixed = {
        "ttlcache/__init__.py": H.fill(INIT, KEYS_DOC=KEYS_DOC[keys], RULE1=RULE1[expires], RULE3=RULE3[replace]),
        "ttlcache/clock.py": CLOCK, "ttlcache/store.py": store,
        "ttlcache/stats.py": STATS, "ttlcache/cache.py": cache,
        "test_ttlcache.py": H.fill(VISIBLE, TTL=ttl, TTL_LONG=ttl * 50, D1=d1, D2=d2, D3=d3, LAST=ttl - 1 if at else ttl),
    }
    hidden = H.fill(HIDDEN, SEED=rng.randrange(1, 10 ** 9), LIVE_OP=live_op,
                    MODEL_REPLACE="expires_at = it[2]" if replace == "keeps" else "pass",
                    MODEL_KEYS="" if keys == "lru_first" else "[::-1]",
                    KEYS_1=ordered(["y", "w", "z"]), KEYS_2=ordered(["q", "r"]), GONE_ADV=25 if at else 26,
                    LAST_10=9 if at else 10, REPLACED=repr("gone") if replace == "keeps" else 2)
    store_bad = H.swap(store, TOUCH_GOOD, TOUCH_BAD)
    cache_bad = H.swap(cache, PUT_GOOD, PUT_BAD)
    # "fix" that keeps touch() as it is and flips the eviction end instead: put() no longer makes a key the newest
    flip = H.swap(store_bad, "        return self._entries.popitem(last=False)[0]\n", "        return self._entries.popitem(last=True)[0]\n")
    # special-casing: get() re-inserts the entry instead of using touch(); put() order untouched
    reinsert = H.swap(cache_bad, "                self._store.touch(key)\n",
                      "                self._store.remove(key)\n                self._store.put(key, value, expires_at)\n")
    task = H.project_task(
        package="ttlcache", test_file="test_ttlcache.py", fixed=fixed,
        bugs=[("ttlcache/store.py", TOUCH_GOOD, TOUCH_BAD), ("ttlcache/cache.py", PUT_GOOD, PUT_BAD)],
        hidden_body=hidden,
        intro="`test_get_protects_an_entry_from_eviction` fails; the other two tests pass.",
        order=["ttlcache/__init__.py", "ttlcache/cache.py", "ttlcache/clock.py", "ttlcache/stats.py",
               "ttlcache/store.py", "test_ttlcache.py"],
        expect_fail=["test_get_protects_an_entry_from_eviction"],
        expect_pass=["test_expired_entry_makes_room", "test_get_does_not_extend_the_lifetime"],
        wrong_fixes=[
            ("touch_fixed_only", "repairs touch() only: the eviction-before-expiry defect now breaks a test that used to pass",
             {"ttlcache/store.py": store}),
            ("put_order_fixed_only", "repairs the order in put() only: get() still demotes the entry",
             {"ttlcache/cache.py": cache}),
            ("flips_eviction_end", "leaves touch() and evicts from the other end instead", {"ttlcache/store.py": flip}),
            ("reinserts_on_get", "get() re-inserts the entry (hides the touch defect) but put() still evicts before dropping expired entries",
             {"ttlcache/cache.py": reinsert}),
        ],
        title="Bug-fix: TTL/LRU cache evicts the wrong entry (two defects that mask each other)", difficulty=4,
        measures="two interacting defects in different files; the shown failure exposes one, repairing it alone breaks a "
                 "passing test; rule order in the docstring decides; the expiry boundary, the order of keys() and what a "
                 "replaced value does to the lifetime are the instance's own")
    task["_rules"] = {"expires": expires, "keys": keys, "replace": replace}
    return task
