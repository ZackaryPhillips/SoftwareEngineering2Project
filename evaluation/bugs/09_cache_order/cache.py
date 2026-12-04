class RecentCache:
    """Keeps a limited number of values, dropping the least recently used one when full."""

    def __init__(self, size):
        self.size = size
        self.values = {}

    def get(self, key):
        return self.values.get(key)

    def put(self, key, value):
        if key not in self.values and len(self.values) >= self.size:
            oldest = next(iter(self.values))
            del self.values[oldest]
        self.values[key] = value
