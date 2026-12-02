import unittest
from src.numbers import median

class MedianTests(unittest.TestCase):
    def test_existing_api(self):
        self.assertEqual(median([1, 3, 2]), 2)

if __name__ == '__main__':
    unittest.main()
