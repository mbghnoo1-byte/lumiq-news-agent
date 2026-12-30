import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import media_assets as m

class MediaTests(unittest.TestCase):
    def test_cache_hit(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(m,'CACHE',Path(tmp)):
                key='a'*64
                from PIL import Image
                Image.new('RGB',(300,500)).save(Path(tmp)/(key+'.jpg'))
                self.assertIsNotNone(m._cached(key))
    def test_missing_key_fallback(self):
        with patch.dict(os.environ,{'IMAGE_API_KEY':'','IMAGE_API_URL':'','IMAGE_FREE_API_URL':''}):
            with patch.object(m,'_request',side_effect=AssertionError('network accessed')):
                self.assertIsNone(m._external('test','hash'))
    def test_errors_do_not_leak(self):
        with patch.dict(os.environ,{'IMAGE_API_KEY':'sensitive-test-value','IMAGE_API_URL':'https://<scrubbed-url-domain>/api'}):
            with patch.object(m,'_request',return_value=None):
                self.assertIsNone(m._external('test','hash'))
    def test_plate(self):
        self.assertEqual(m.prepare('science',2,beats=[{},{}]),m.prepare('science',2,beats=[{},{}]))
        self.assertEqual(len(m.prepare('science',2)),2)

if __name__=='__main__': unittest.main()
