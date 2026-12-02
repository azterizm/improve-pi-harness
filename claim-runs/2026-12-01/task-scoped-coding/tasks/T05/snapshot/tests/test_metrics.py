import unittest
from src.metrics import percentage

class MetricsTests(unittest.TestCase):
    def test_nonzero(self):
        self.assertEqual(percentage(25, 100), 25.0)
    def test_zero_total(self):
        self.assertEqual(percentage(0, 0), 0.0)

if __name__ == '__main__':
    unittest.main()
