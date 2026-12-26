import json
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PASTE = (ROOT / "붙여넣기.md").read_text(encoding="utf-8")
SKILL = (ROOT / "skills/korean-patch/SKILL.md").read_text(encoding="utf-8")
STYLE = (ROOT / "output-styles/korean-patch.md").read_text(encoding="utf-8")
START = "**기준은 하나입니다"


def core(text, end):
    a = text.index(START)
    return text[a:text.index(end, a) if end else len(text)].strip()


class Docs(unittest.TestCase):
    def test_page_sends_nothing(self):
        """페이지는 여는 것만으로 밖에 아무것도 보내지 않는다. 비공식 안내와 글꼴 저작권 표시도 있어야 한다."""
        page = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"<(script|img|iframe)[^>]*\ssrc=|<link[^>]*href=\"http|url\(['\"]?http|@import|fetch\(|XMLHttpRequest|sendBeacon|localStorage|document\.cookie", page))
        for needle in ("비공식 도구", "The Gowun Batang Project Authors", "NHN Corporation"):
            self.assertIn(needle, page)
        self.assertIn("비공식 도구", (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_same_standard_everywhere(self):
        """붙여 쓰는 사람, 스킬, 출력 스타일이 같은 기준을 받는다."""
        paste = core(PASTE, "이 글만 받았으면")
        self.assertEqual(paste, core(SKILL, "## 내 말투"))
        self.assertEqual(paste, core(STYLE, None))

    def test_front_matter(self):
        for text, keys in [(SKILL, ("name", "description")), (STYLE, ("name", "description", "keep-coding-instructions"))]:
            head = text.split("---")[1]
            for k in keys:
                self.assertRegex(head, rf"(?m)^{k}: \S")
        self.assertIn("keep-coding-instructions: true", STYLE)

    def test_nothing_private(self):
        for p in ROOT.rglob("*"):
            if p.is_file() and p.suffix in (".md", ".py", ".json", ".txt", ".srt") and ".git" not in p.parts:
                text = p.read_text(encoding="utf-8")
                for needle in ("/" + "Users/", "/" + "private/", "/" + "home/"):
                    self.assertNotIn(needle, text, p)
                self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.(com|net|kr|io)\b", text), p)

    def test_files_the_docs_point_to_exist(self):
        for name in re.findall(r"`(references/[a-z]+\.md)`", SKILL):
            self.assertTrue((ROOT / "skills/korean-patch" / name).exists(), name)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for name in re.findall(r"\]\(([^)#]+)\)", readme):
            if not name.startswith("http"):
                self.assertTrue((ROOT / name).exists(), name)

    def test_page_is_built(self):
        """붙여넣기.md를 고치고 페이지를 안 만들면 걸린다."""
        r = subprocess.run([sys.executable, str(ROOT / "tools/build.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_page_shows_real_answers(self):
        """화면의 전후 예문이 실제로 받은 답에 있는 글인지 본다. 지어내거나 다듬으면 걸린다."""
        flat = lambda t: re.sub(r"[\s*]+", " ", t)
        real = flat(" ".join(p.read_text(encoding="utf-8") for p in (ROOT / "docs/시험원문").rglob("*.md")))
        page = (ROOT / "tools/page.html").read_text(encoding="utf-8")
        rows = re.findall(r"\{n:'[^']+',p:(\[\[.*?\]\]),s:", re.search(r"var EX=\[.*?\];", page, re.S)[0])
        self.assertGreaterEqual(len(rows), 4)
        for row in rows:
            parts = json.loads(row.replace("'", '"'))
            for side in (0, -1):
                self.assertIn(flat("".join(q[side] for q in parts)), real)

    def test_readme_examples_are_real(self):
        """README 전후 표도 실제 답과 같아야 한다."""
        flat = lambda t: re.sub(r"[\s*]+", " ", t)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        rows = re.findall(r"\| \[[^\]]+\]\((docs/시험원문/직무별/[^)]+)\)[^|]*\| ([^|]+) \| ([^|]+) \|", readme)
        self.assertEqual(len(rows), 4)
        for name, off, on in rows:
            text = flat((ROOT / name).read_text(encoding="utf-8"))
            self.assertIn(off, text)
            self.assertIn(on, text)

    def test_example_fonts(self):
        """예문을 바꾸고 글꼴을 다시 안 담으면 글자 모양이 섞인다. fonttools가 있을 때만 본다."""
        try:
            import base64, io
            from fontTools.ttLib import TTFont
            import brotli  # noqa: F401
        except ImportError:
            self.skipTest("fonttools와 brotli가 없습니다.")
        page = (ROOT / "tools/page.html").read_text(encoding="utf-8")
        want = set(re.findall(r"[가-힣]", re.search(r"var EX=\[.*?\];", page, re.S)[0]))
        css = (ROOT / "tools/fonts.css").read_text(encoding="utf-8")
        for data in re.findall(r"base64,([^)]+)\)", css):
            have = TTFont(io.BytesIO(base64.b64decode(data))).getBestCmap()
            self.assertEqual([c for c in want if ord(c) not in have], [])

    def test_manifests(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "korean-patch")
        self.assertEqual(market["name"], "uchal-korean-patch")
        self.assertEqual(market["plugins"][0]["name"], "korean-patch")


if __name__ == "__main__":
    unittest.main()
