class Cache:
    def __init__(self):
        self.store = {}

    def get_or_create(self, key, factory):
        value = factory()
        self.store[key] = value
        return value
