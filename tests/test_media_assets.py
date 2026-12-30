import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from media_assets import prepare

class MediaTests(unittest.TestCase):
    def test_deterministic_plates(self):
        with tempfile.TemporaryDirectory() as d:
            with patch('media_assets.Path', wraps=Path):
                # The production generator writes only to public/plates.
                self.assertEqual(len(prepare('science',2)),2)
                self.assertEqual(prepare('science',2),prepare('science',2))

if __name__=='__main__': unittest.main()
