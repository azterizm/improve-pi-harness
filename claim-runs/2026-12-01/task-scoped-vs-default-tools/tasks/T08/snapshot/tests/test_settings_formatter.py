import unittest
from src.settings import load
from src.formatter import format_settings

class SettingsFormatterTests(unittest.TestCase):
    def test_existing_api(self):
        self.assertEqual(format_settings({'B':'2','A':'1'}), 'A=1\nB=2')

if __name__ == '__main__':
    unittest.main()
