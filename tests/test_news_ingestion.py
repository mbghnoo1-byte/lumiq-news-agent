import unittest
from news_ingestion import normalize_url,fingerprint,similar,score

class NewsTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_url('https://<scrubbed-url-domain>/a/?utm_source=x'), 'https://<scrubbed-url-domain>/a')
    def test_duplicate(self):
        self.assertTrue(similar(fingerprint('NASA launches new science mission'),fingerprint('NASA launches new science mission')))
    def test_rumor(self):
        self.assertEqual(score(dict(domain='sports',title='Unconfirmed transfer rumor',summary='',source='X')),0)
    def test_impact(self):
        self.assertGreaterEqual(score(dict(domain='science',title='New peer-reviewed discovery research mission',summary='A'*180,source='NASA')),65)

if __name__=='__main__': unittest.main()
