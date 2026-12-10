```python
# file: ttlcache/cache.py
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
            if expires_at > now:
                self._store.remove(key)
                self._store.put(key, value, expires_at)
                self.stats.hits += 1
                return value
            self._store.remove(key)
        self.stats.misses += 1
        return default

    def put(self, key, value):
        now = self._clock()
        expires_at = now + self._ttl
        if key in self._store:
            old_expiry = self._store.get(key)[1]
            if old_expiry > now:                     # a live entry keeps its expiry time
                expires_at = old_expiry
        elif len(self._store) >= self._capacity:
            self._store.pop_lru()
            for old in self._store.expired_keys(now):
                self._store.remove(old)
        self._store.put(key, value, expires_at)

    def keys(self):
        now = self._clock()
        return [k for k in reversed(self._store.keys()) if self._store.get(k)[1] > now]

    def __len__(self):
        return len(self.keys())
```
