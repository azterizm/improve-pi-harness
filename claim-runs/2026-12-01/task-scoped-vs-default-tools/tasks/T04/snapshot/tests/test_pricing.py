import unittest
from src.pricing import apply_discount

class PricingTests(unittest.TestCase):
    def test_existing_api(self):
        self.assertEqual(apply_discount(100, 10), 90.0)

if __name__ == '__main__':
    unittest.main()
