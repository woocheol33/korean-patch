#!/usr/bin/env python3
"""붙여넣기.md를 넣어 docs/index.html을 만든다. 쓰는 법: python3 tools/build.py (--check 는 최신인지 확인만)
글꼴을 다시 담을 때만 fonttools와 brotli가 필요하다: python3 tools/build.py --fonts 글꼴폴더"""
import base64, importlib.util, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGE, FONTS, OUT = ROOT / "tools/page.html", ROOT / "tools/fonts.css", ROOT / "docs/index.html"

KINDS = ["직무별/안내문", "직무별/인스타", "직무별/대본"]


def pairs():
    """docs/시험원문에 실은 첫 번째 답을 그대로 가져온다. 화면에 올리려고 고치지 않는다."""
    out = []
    for n in KINDS:
        t = (ROOT / f"docs/시험원문/{n}.md").read_text(encoding="utf-8")
        q, on, off = re.findall(r"`{5}text\n(.*?)\n`{5}", t, re.S)[:3]
        out.append({"n": n.split("/")[1], "src": n, "q": q, "on": on, "off": off})
    return json.dumps(out, ensure_ascii=False).replace("</", "<\\/")


def rules():
    """화면의 "내 글 붙여 보기" 칸이 쓰는 규칙. 검사기에서 그대로 꺼내므로 따로 고치지 않는다."""
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    spec = importlib.util.spec_from_file_location("check", ROOT / "skills/korean-patch/scripts/check.py")
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    sys.dont_write_bytecode = keep
    js = lambda rx: rx.pattern.replace(r"\W", "[^가-힣ㄱ-ㅎㅏ-ㅣA-Za-z0-9_]")  # 자바스크립트의 \W에는 한글이 들어간다
    out = {"STYLE": [[n, js(rx)] for n, rx in c.STYLE], "ENDINGS": "".join(c.ENDINGS)}
    out.update({k: js(getattr(c, k)) for k in ("HER", "OWN", "RAISED", "PLACED", "BESIDE", "COPULA")})
    return json.dumps(out, ensure_ascii=False).replace("</", "<\\/")


def fonts(folder):
    import io
    from fontTools import subset
    from fontTools.ttLib import TTFont
    text = PAGE.read_text(encoding="utf-8") + pairs()
    basic = "".join(map(chr, range(32, 127)))
    page = "".join(sorted(set(text) | set(basic)))
    # 손글씨 칸에는 사용자가 적은 말도 나온다. 한글 2,350자를 모두 담는다.
    ks = "".join(bytes([a, b]).decode("euc-kr") for a in range(0xB0, 0xC9) for b in range(0xA1, 0xFF))
    css = "/* 쓰는 글자만 담았다. KPBatang: Gowun Batang, KPPen: Nanum Pen Script. 둘 다 SIL OFL 1.1 https://openfontlicense.org\nCopyright 2021 The Gowun Batang Project Authors (https://github.com/yangheeryu/Gowun-Batang)\nCopyright (c) 2010, NHN Corporation (http://www.nhncorp.com) */\n"
    for name, weight, file, chars in [("KPBatang", 700, "GowunBatang-Bold.ttf", page), ("KPBatang", 400, "GowunBatang-Regular.ttf", page), ("KPPen", 400, "NanumPenScript-Regular.ttf", page + ks)]:
        opt = subset.Options(); opt.flavor = "woff2"; opt.layout_features = ["kern", "liga"]; opt.hinting = False
        f = TTFont(next(pathlib.Path(folder).glob("*" + file))); s = subset.Subsetter(opt); s.populate(text=chars); s.subset(f)
        # OFL의 이름 규칙에 따라 줄인 글꼴은 다른 이름으로 담는다. 저작권 표시는 남긴다.
        for r in f["name"].names:
            if r.nameID in (1, 3, 4, 6, 16):
                r.string = name
        f.flavor = "woff2"; buf = io.BytesIO(); f.save(buf)
        css += f"@font-face{{font-family:'{name}';font-weight:{weight};font-display:swap;src:url(data:font/woff2;base64,{base64.b64encode(buf.getvalue()).decode()}) format('woff2')}}\n"
    FONTS.write_text(css, encoding="utf-8")


def make():
    paste = (ROOT / "붙여넣기.md").read_text(encoding="utf-8").strip()
    if "</script" in paste.lower():
        raise SystemExit("붙여넣기.md 안에 닫는 태그가 있습니다.")
    return PAGE.read_text(encoding="utf-8").replace("/*FONTS*/", FONTS.read_text(encoding="utf-8").rstrip(), 1).replace("/*PASTE*/", paste, 1).replace("/*PAIRS*/", pairs(), 1).replace("/*RULES*/", rules(), 1).replace("/*CHECK*/", (ROOT / "tools/check.js").read_text(encoding="utf-8").strip(), 1)


if __name__ == "__main__":
    if "--fonts" in sys.argv:
        fonts(sys.argv[sys.argv.index("--fonts") + 1])
    new = make()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != new:
            raise SystemExit("python3 tools/build.py 를 다시 돌려 주세요.")
    else:
        OUT.parent.mkdir(exist_ok=True); OUT.write_text(new, encoding="utf-8"); print(f"docs/index.html {len(new.encode()):,}바이트")
