import unittest
from src.textops import slugify

class SlugifyTests(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify('Hello World'), 'hello-world')

if __name__ == '__main__':
    unittest.main()
