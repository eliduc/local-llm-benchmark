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
        self._entries.move_to_end(key, last=False)

    def remove(self, key):
        del self._entries[key]

    def pop_lru(self):
        """Remove and return the least recently used key."""
        return self._entries.popitem(last=True)[0]

    def keys(self):
        """Keys, least recently used first."""
        return list(self._entries)

    def expired_keys(self, now):
        """Keys of the entries that have expired at time `now`."""
        return [k for k, (_value, expires_at) in self._entries.items() if expires_at <= now]
```
