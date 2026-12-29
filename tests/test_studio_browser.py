"""Bedienung im echten Browser (Node und Playwright nötig): nur mit PLOTART_TEST_BROWSER=1."""
import os
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = 8791


@unittest.skipUnless(os.environ.get("PLOTART_TEST_BROWSER"), "echter Browser nur mit PLOTART_TEST_BROWSER=1")
class StudioInBrowser(unittest.TestCase):
    def test_areas_examples_nodes_language(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            server = subprocess.Popen([sys.executable, "-m", "plotart", "web", "--no-browser", "--port", str(PORT)], cwd=tmp,
                                      env={**os.environ, "PYTHONPATH": str(ROOT)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                for _ in range(60):
                    try:
                        urllib.request.urlopen(f"http://localhost:{PORT}/", timeout=1).close()
                        break
                    except OSError:
                        self.assertIsNone(server.poll(), "Server startet nicht")
                        time.sleep(.25)
                r = subprocess.run(["node", str(ROOT / "tests/studio_check.js"), f"http://localhost:{PORT}/"],
                                   capture_output=True, text=True, encoding="utf-8", timeout=180)
            finally:
                server.terminate()
                server.wait(10)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
