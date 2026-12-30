import unittest
from pathlib import Path
from media_assets import prepare

class MediaTests(unittest.TestCase):
    def test_deterministic_plates(self):
        first=prepare('science',2)
        second=prepare('science',2)
        self.assertEqual(first,second)
        self.assertEqual(len(first),2)
        for name in first:
            content=(Path('public')/name).read_text(encoding='utf8')
            self.assertIn('width="1080" height="1920"',content)
            self.assertIn('<svg',content)

if __name__=='__main__': unittest.main()
