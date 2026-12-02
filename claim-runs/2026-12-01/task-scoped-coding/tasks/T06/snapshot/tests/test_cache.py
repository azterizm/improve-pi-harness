import unittest
from src.cache import Cache

class CacheTests(unittest.TestCase):
    def test_reuses_cached_value(self):
        calls = []
        cache = Cache()
        def factory():
            calls.append(True)
            return object()
        first = cache.get_or_create('a', factory)
        second = cache.get_or_create('a', factory)
        self.assertIs(first, second)
        self.assertEqual(len(calls), 1)
    def test_missing_key_is_created_once(self):
        calls = []
        cache = Cache()
        value = cache.get_or_create('x', lambda: calls.append(1) or 'x')
        self.assertEqual(value, 'x')
        self.assertEqual(len(calls), 1)

if __name__ == '__main__':
    unittest.main()
