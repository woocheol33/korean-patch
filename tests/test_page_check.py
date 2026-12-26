import importlib.util
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class PageCheck(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node가 없습니다.")
    def test_same_as_python(self):
        """페이지의 검사 칸이 파이썬 검사기와 같은 말을 짚는지, 시험 문장 전부로 견준다."""
        check, build = load(ROOT / "skills/korean-patch/scripts/check.py"), load(ROOT / "tools/build.py")
        lines = [r.split("\t")[2] for r in (ROOT / "tests/sentences.tsv").read_text(encoding="utf-8").splitlines()[1:]]
        js = "const K=require(process.argv[1]);let d='';process.stdin.on('data',x=>d+=x).on('end',()=>{const [r,l]=JSON.parse(d),k=K(r);console.log(JSON.stringify(l.map(s=>k.sentence(s).map(x=>x[1]?x[0]+' \"'+x[1]+'\"':x[0]))))})"
        r = subprocess.run(["node", "-e", js, str(ROOT / "tools/check.js")], input=json.dumps([json.loads(build.rules()), lines]), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        for line, got in zip(lines, json.loads(r.stdout)):
            out = []
            check.sentence("", line, out)
            self.assertEqual(got, [w.split("(")[0] if w.startswith("한숨에") else w for _, w, _ in out], line)


if __name__ == "__main__":
    unittest.main()
