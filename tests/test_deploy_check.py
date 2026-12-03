"""Deployment verifier regression tests without touching the public site."""
import hashlib, unittest
from urllib.parse import urlsplit
from radar.verify_live import verify, FILES, fingerprint
class VerifyTests(unittest.TestCase):
    def test_four_public_artifacts_match(self):
        bodies={p:p.encode() for p in FILES}
        hashes={key:hashlib.sha256(bodies[p]).hexdigest() for p,key in FILES.items()}
        seen=[]
        def fetch(url):
            path=urlsplit(url).path.removeprefix('/radar/')
            seen.append(path)
            return bodies[path]
        verify('https://example.org/radar/',hashes,'test',attempts=1,fetch=fetch)
        self.assertEqual(set(seen),set(FILES))
    def test_mismatch_fails(self):
        expected={k:'0'*64 for k in FILES.values()}
        with self.assertRaises(RuntimeError):
            verify('https://example.org/radar/',expected,'test',attempts=1,fetch=lambda u:b'old')
    def test_reject_insecure_url(self):
        with self.assertRaises(ValueError):verify('http://example.org/',{},'test')
    def test_local_build_fingerprint(self):
        self.assertEqual(set(fingerprint()),set(FILES.values()))
if __name__=='__main__':unittest.main()
