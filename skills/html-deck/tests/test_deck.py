"""Run from the skill folder with python3 -m unittest discover -s tests."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "scripts" / "deck.py"


class DeckTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "발표 자료"
        self.cli("init")
        self.slides = self.root / "slides.html"
        self.out = self.root / "deck.html"

    def cli(self, cmd, *args, code=0, **env):
        result = subprocess.run([sys.executable, str(CLI), cmd, str(self.root), *args],
                                capture_output=True, text=True, env={**os.environ, **env})
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def finished(self, body=""):
        cfg = {"title": "회의", "description": "주간 회의", "hud": {"title": "요약", "footer": "팀"}}
        (self.root / "deck.json").write_text(json.dumps(cfg), encoding="utf-8")
        self.slides.write_text(f'<section class="slide cover" id="first" data-t="요약">{body}'
                               '<aside class="nt">오늘 일정을 함께 확인합니다.</aside></section>', encoding="utf-8")

    def test_release_check(self):
        self.cli("check")
        self.assertIn("예시 노트", self.cli("check", "--strict", code=1))
        self.finished()
        self.cli("check", "--strict")
        self.finished("TODO")
        self.cli("check", "--strict", code=1)

    def test_protect_sources(self):
        self.finished("원본")
        original = self.slides.read_bytes()
        self.cli("build", "--out", str(self.slides), code=2)
        self.out.write_bytes(b"unrelated")
        self.cli("build", code=2)
        self.assertEqual(self.out.read_bytes(), b"unrelated")
        (self.root / "deck.json").unlink()
        self.cli("init", code=2)
        self.assertFalse((self.root / "deck.json").exists())
        self.assertEqual(self.slides.read_bytes(), original)

    def test_split_sources(self):
        self.finished("first-part")
        parts = self.root / "slides"
        parts.mkdir()
        self.slides.rename(parts / "01.html")
        self.finished("second-part")
        (parts / "02.html").write_text(self.slides.read_text(encoding="utf-8").replace(
            'id="first"', 'id="second"'), encoding="utf-8")
        self.cli("check", "--strict")
        self.cli("build", "--out", str(parts / "03.html"), code=2)
        self.cli("build")
        doc = self.out.read_text(encoding="utf-8")
        self.assertLess(doc.index("first-part"), doc.index("second-part"))
        self.assertEqual(doc.count("second-part"), 1)

    def test_embed_media(self):
        (self.root / "clip.mp4").write_bytes(b"video")
        self.finished("""<img alt="src='ignore.svg'" data-src="ignore.svg" src='img/logo.svg'>
                         <video src=clip.mp4 poster='img/screen.svg'></video>""")
        (self.root / "deck.css").write_text(".hero {background: url('img/logo.svg')}")
        self.cli("build")
        doc = self.out.read_text(encoding="utf-8")
        self.assertEqual(doc.count("data:image/svg+xml;base64,"), 3)
        self.assertIn('data-vid="v1"', doc)
        self.assertIn('data-src="ignore.svg"', doc)

    def test_offline_contract(self):
        for body in ("<img src='https://example.org/a.jpg'>", "<img src=//example.org/a.jpg>",
                     '<img srcset="img/logo.svg 2x">', '<div style="background:url(a.jpg)"></div>'):
            with self.subTest(body=body):
                self.finished(body)
                self.cli("build", code=1)
        self.finished()
        (self.root / "deck.css").write_text(".hero {background:url(https://example.org/a.jpg)}")
        self.cli("build", code=1)
        self.assertFalse(self.out.exists())

    def test_outside_symlink(self):
        outside = self.root.parent / "other.svg"
        outside.write_text("<svg/>")
        try:
            (self.root / "link.svg").symlink_to(outside)
        except OSError:
            self.skipTest("Symlinks unavailable")
        self.finished('<img src="link.svg">')
        self.cli("build", code=1)

    @unittest.skipUnless(os.name == "posix", "Uses a shell stub for Chrome")
    def test_refresh_and_failed_capture(self):
        chrome = self.root / "chrome"
        chrome.write_text("#!/bin/sh\nexit 0\n")
        chrome.chmod(0o755)
        env = {"HTML_DECK_CHROME": str(chrome)}
        self.finished("<img src='img/logo.svg'>")
        self.cli("build", "--no-font")
        img = self.root / "img/logo.svg"
        img.write_bytes(b"<svg>changed</svg>")
        os.utime(img, (1, 1))
        shots = self.root / "shots"
        shots.mkdir()
        stale = shots / "grid-1.png"
        stale.write_bytes(b"old")
        self.cli("shots", "--grid", code=1, **env)
        self.assertEqual(stale.read_bytes(), b"old")
        self.assertIn(base64.b64encode(img.read_bytes()), self.out.read_bytes())
        self.assertNotIn(b"data:font/woff2", self.out.read_bytes())
        self.cli("shots", "--only", "first,missing", code=2, **env)
        img.unlink()
        self.assertIn("자료 파일이 없다", self.cli("audit", code=2, **env))
