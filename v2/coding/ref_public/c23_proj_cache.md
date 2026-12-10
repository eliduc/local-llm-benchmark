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
                self._store.touch(key)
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
            for old in self._store.expired_keys(now):
                self._store.remove(old)
            if len(self._store) >= self._capacity:
                self._store.pop_lru()
        self._store.put(key, value, expires_at)

    def keys(self):
        now = self._clock()
        return [k for k in reversed(self._store.keys()) if self._store.get(k)[1] > now]

    def __len__(self):
        return len(self.keys())
```

```python
# file: ttlcache/store.py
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
        return [k for k, (_value, expires_at) in self._entries.items() if expires_at <= now]
```
