import unittest
from src.catalog import category_line
from src.report import category_summary

class CatalogReportTests(unittest.TestCase):
    def test_existing_api(self):
        self.assertEqual(category_line('Tech', 12), 'Tech: $12.00')
        self.assertEqual(category_summary([{'category':'Tech','price':12}]), [('Tech', 12.0)])

if __name__ == '__main__':
    unittest.main()
