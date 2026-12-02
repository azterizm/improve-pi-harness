import unittest
from src.config import parse_bool

class BoolConfigTests(unittest.TestCase):
    def test_true(self):
        self.assertTrue(parse_bool('yes'))

if __name__ == '__main__':
    unittest.main()
