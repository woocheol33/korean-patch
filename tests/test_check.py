import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/korean-patch/scripts/check.py"
spec = importlib.util.spec_from_file_location("check", SCRIPT)
check = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(check)


def why(out):
    return " | ".join(w for _, w, _ in out)


class Text(unittest.TestCase):
    def test_raised_looks_at_the_subject(self):
        """같은 풀이말이라도 임자말이 물건이면 짚고, 사람이나 사람의 몸이면 넘어간다."""
        for s in ["이 가방은 정말 가벼우세요.", "주차장은 건물 뒤에 있으십니다.", "배송은 내일 출발하십니다."]:
            self.assertIn("높임", why(check.check_text(s)), s)
        for s in ["할머니는 걸음이 빠르세요.", "선생님은 키가 크세요.", "손님은 창가 자리에 있으세요.", "이쪽으로 나오세요.", "배송 기간이 지나셨으면 전화 주세요."]:
            self.assertNotIn("높임", why(check.check_text(s)), s)

    def test_lookalikes_pass(self):
        """고치면서 한 번씩 헛짚었던 말."""
        for s in ["어제 있었던 일을 친구에게 이야기했습니다.", "여기저기 다녀 봤어요.", "내일 날씨가 궁금함.", "사진을 가지고 있는 분은 보내 주세요."]:
            self.assertEqual(check.check_text(s), [], s)

    def test_clean_lines_pass(self):
        clean = """편의점에서 우산 사 본 적 있으시죠?
회의를 세 번 했습니다.
밑줄 친 데만 고치면 돼요.
오늘 저녁은 그냥 라면이나 끓여 먹지 뭐.
내일은 눈이 올 거래.
얼른 앉으렴.
할머니는 여정이가 온다는 말에 웃으셨어요.
사연 보내 주신 분들께는 추첨을 통해 작은 선물을 드리겠습니다.
열쇠를 가지고 있는 사람이 먼저 문을 열었어요.
장바구니에 상품 3개가 담겨 있습니다.
좋은 하루 되세요.
사장님 나오셨습니다.
주말 아침의 느긋한 커피 한 잔
우리 집 고양이, 오늘도 택배 상자 점령 중 🐱
퇴근길에 듣기 좋은 노래."""
        for s in clean.split("\n"):
            self.assertEqual(check.check_text(s), [], s)

    def test_catches(self):
        for s, w in [
            ("단순한 메모가 아니라 기억입니다.", "버릇"),
            ("이 기능은 사람들에 의해 쓰입니다.", "영어"),
            ("우리는 내일 오후에 중요한 회의를 가질 것입니다.", "영어"),
            ("주문하신 아메리카노 나오셨습니다.", "높임"),
            ("말씀하신 사이즈는 지금 재고가 없으세요.", "높임"),
            ("이 부분이 중요합니다.", "가리키는지"),
            ("회의는 다음 주에 개최되어질 예정입니다.", "피동"),
            ("며칠 동안 고민했는데 어떻해야 할지 모르겠어.", "맞춤법"),
            ("해당 요청은 처리되지 않았으므로 재시도를 수행하여 주시기 바랍니다.", "딱딱한"),
            ("이번 업데이트는 로그인 화면을 새로 바꿨는데, 그 이유는 사용자 불편 해소.", "끊김"),
        ]:
            self.assertIn(w, why(check.check_text(s)), s)

    def test_skips_headings_code_lists(self):
        self.assertEqual(check.check_text("# 준비물\n- 우산\n- 장화\n```\n이 부분이\n```\n| 이름 | 값 |"), [])

    def test_front_matter_quote_and_wrapped(self):
        self.assertEqual(check.check_text("---\ntitle: 노래\n---\n> 비가 와요.\n~~~\n이 부분이\n~~~"), [])
        self.assertEqual(check.check_text("어제는 비가 많이 와서 집에 있었고 오늘은 날이 개어서 강가를 따라 자전거\n타고 다녀왔어요."), [])

    def test_mixed_tone(self):
        self.assertIn("말끝이 섞임", why(check.check_text("저장했어요.\n삭제했습니다.")))
        self.assertEqual(check.check_text("저장했습니다.\n전화번호를 적어 주세요."), [])

    def test_changed_lines(self):
        changed = check.compare_text("비가 와요.\n회의를 세 번 했습니다.\n끝.", "비가 와요.\n우리는 세 개의 회의를 가졌습니다.\n끝.")
        self.assertEqual(changed, [("2줄", "우리는 세 개의 회의를 가졌습니다.", "회의를 세 번 했습니다.")])


class Sentences(unittest.TestCase):
    """답을 먼저 적어 둔 문장으로 잰다. 찾은 수가 줄거나 헛짚음이 늘면 걸린다."""

    def test_counts(self):
        rows = [r.split("\t") for r in (ROOT / "tests/sentences.tsv").read_text(encoding="utf-8").splitlines()[1:]]
        for group, found, wrong in [("마지막", 178, 0), ("처음", 111, 1), ("연습", 75, 1), ("연습2", 705, 0)]:
            hit = [bool(check.check_text(s)) for g, k, s in rows if g == group and k != "멀쩡"]
            false = [s for g, k, s in rows if g == group and k == "멀쩡" and check.check_text(s)]
            self.assertGreaterEqual(sum(hit), found, group)
            self.assertLessEqual(len(false), wrong, false)

    def test_only_the_fixed_side(self):
        self.assertEqual(check.check_text("하나가 존재하고 있어요 → 하나가 있네요"), [])


class Subtitle(unittest.TestCase):
    def srt(self, body, end="00:00:03,000"):
        return f"1\n00:00:00,000 --> {end}\n{body}\n"

    def test_ok(self):
        self.assertEqual(check.check_subtitle(self.srt("어제 새로 산\n자전거를 탔어요."), False), [])

    def test_split_josa(self):
        self.assertIn("조사", why(check.check_subtitle(self.srt("어제 새로 산 자전거\n를 탔어요."), False)))

    def test_fast_three_lines_and_tall(self):
        self.assertIn("읽기 빠름", why(check.check_subtitle(self.srt("어제 새로 산 자전거를 탔어요.", "00:00:00,500"), False)))
        self.assertIn("3줄", why(check.check_subtitle(self.srt("가요\n나요\n다요."), False)))
        self.assertIn("세로", why(check.check_subtitle(self.srt("어제 새로 산 자전거를 타고\n강가까지 천천히 다녀왔어요.", "00:00:09,000"), True)))

    def test_vtt_short_stamp_and_bad_time(self):
        self.assertEqual(check.check_subtitle("WEBVTT\n\n00:01.000 --> 00:04.000 align:start\n자전거를 탔어요.", False), [])
        self.assertIn("시작보다", why(check.check_subtitle("1\n00:00:05,000 --> 00:00:01,000\n탔어요.", False)))

    def test_josa_between_cells_and_false_alarm(self):
        two = "1\n00:00:00,000 --> 00:00:02,000\n%s\n\n2\n00:00:02,000 --> 00:00:05,000\n%s"
        self.assertIn("조사", why(check.check_subtitle(two % ("어제 산 자전거", "를 타고 갔어요"), False)))
        self.assertEqual(check.check_subtitle(two % ("친구가 준", "이 선물이 좋아요"), False), [])

    def test_overlap_and_same_number(self):
        out = why(check.check_subtitle("1\n00:00:00,000 --> 00:00:03,000\n가요\n\n1\n00:00:02,000 --> 00:00:05,000\n와요", False))
        self.assertIn("겹침", out)
        self.assertIn("같은 번호", out)


OLD = """1
00:00:01,000 --> 00:00:04,000
저는 말하고 싶습니다

2
00:00:04,500 --> 00:00:12,000
아주 긴 이야기를 하나 해 보려고 하는데 들어 보시겠어요

3
00:00:12,500 --> 00:00:15,000
감사합니다
"""


class SubtitleOriginal(unittest.TestCase):
    def test_same_structure(self):
        new = OLD.replace("저는 말하고 싶습니다", "말씀드리고 싶습니다")
        broken, changed = check.compare_subtitle(new, OLD)
        self.assertEqual(broken, [])
        self.assertEqual(changed, [("1번 칸", "저는 말하고 싶습니다", "말씀드리고 싶습니다")])

    def test_time_number_and_lost_cell(self):
        self.assertIn("시간이 달라짐", why(check.compare_subtitle(OLD.replace("00:00:04,000", "00:00:04,200"), OLD)[0]))
        self.assertIn("번호가 달라짐", why(check.compare_subtitle(OLD.replace("\n3\n", "\n4\n"), OLD)[0]))
        self.assertIn("사라짐", why(check.compare_subtitle(OLD.split("\n3\n")[0], OLD)[0]))
        self.assertIn("생김", why(check.compare_subtitle(OLD + "\n4\n00:00:16,000 --> 00:00:17,000\n끝\n", OLD)[0]))

    def test_split_inside_original_time_is_allowed(self):
        new = OLD.replace(
            "2\n00:00:04,500 --> 00:00:12,000\n아주 긴 이야기를 하나 해 보려고 하는데 들어 보시겠어요\n\n3\n",
            "2\n00:00:04,500 --> 00:00:08,200\n아주 긴 이야기를 하나\n해 보려고 하는데\n\n3\n00:00:08,200 --> 00:00:12,000\n들어 보시겠어요\n\n4\n")
        broken, changed = check.compare_subtitle(new, OLD)
        self.assertEqual(broken, [])
        self.assertIn("2칸으로 나눔", changed[0][2])

    def test_split_must_keep_end_and_renumber(self):
        late = OLD.replace(
            "2\n00:00:04,500 --> 00:00:12,000\n아주 긴 이야기를 하나 해 보려고 하는데 들어 보시겠어요\n\n3\n",
            "2\n00:00:04,500 --> 00:00:08,200\n아주 긴 이야기를\n\n3\n00:00:08,200 --> 00:00:12,400\n들어 보시겠어요\n\n4\n")
        self.assertIn("시간이 달라짐", why(check.compare_subtitle(late, OLD)[0]))
        same_number = OLD.replace(
            "2\n00:00:04,500 --> 00:00:12,000\n아주 긴 이야기를 하나 해 보려고 하는데 들어 보시겠어요\n",
            "2\n00:00:04,500 --> 00:00:08,200\n아주 긴 이야기를\n\n2\n00:00:08,200 --> 00:00:12,000\n들어 보시겠어요\n")
        self.assertIn("차례대로", why(check.compare_subtitle(same_number, OLD)[0]))


class Service(unittest.TestCase):
    def test_ui(self):
        out = why(check.check_ui({"del": "{name}을(를) 삭제하시겠습니까?", "ok": "Submit", "a": {"saveButton": "변경한 내용을 지금 바로 저장하기"}}))
        for w in ("조사", "영어", "버튼 글"):
            self.assertIn(w, out)

    def test_original_guard(self):
        old = {"a": "{n}개 남음", "b": "<b>저장</b>", "c": 3, "d": "지움"}
        self.assertEqual(check.broken_ui(dict(old), old), [])
        out = why(check.broken_ui({"a": "개 남음", "b": "저장", "c": 4, "e": "새로"}, old))
        for w in ("변수", "글이 아닌", "사라짐", "생김"):
            self.assertIn(w, out)

    def test_icu(self):
        old = {"a": "{count, plural, other {# 개의 파일}}"}
        self.assertEqual(check.broken_ui({"a": "{count, plural, other {파일 #개}}"}, old), [])
        self.assertIn("ICU", why(check.broken_ui({"a": "파일 여러 개"}, old)))

    def test_lost_variables(self):
        icu = "{n, plural, one {# file} other {# files}}"
        for a, b in [("{0}개 남음", "개 남음"), ("안녕 :name 님", "안녕 님"), (icu, "{n, plural, other {#개}}"), (icu, "{n, plural, one {파일} other {파일}}")]:
            self.assertIn("변수", why(check.broken_ui({"a": b}, {"a": a})), a)
        self.assertEqual(check.broken_ui({"a": "{n, plural, one {파일 #개} other {파일 #개}}", "b": "{{user}} 님"}, {"a": icu, "b": "{{ user }} 님"}), [])

    def test_changed_list(self):
        old = {"a": {"b": "데이터가 존재하지 않습니다"}, "c": "취소"}
        self.assertEqual(check.changed_ui({"a": {"b": "아직 받은 메시지가 없어요"}, "c": "취소"}, old), [("a.b", "데이터가 존재하지 않습니다", "아직 받은 메시지가 없어요")])

    def test_words_buttons_and_code(self):
        self.assertIn("만드는 쪽", why(check.check_ui({"a": "데이터가 존재하지 않습니다"})))
        self.assertEqual(check.check_ui({"transactionDesc": "이번 달에 쓴 돈을 한눈에 볼 수 있어요"}), [])
        self.assertIn("조사", why(check.check_code("export default { a: '{name}을(를) 지울까요?' }")))


class Command(unittest.TestCase):
    def run_it(self, *a):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), *a], capture_output=True, text=True)

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            (p / "ok.md").write_text("비가 와요.", encoding="utf-8")
            (p / "bad.json").write_text("{", encoding="utf-8")
            (p / "u.json").write_text(json.dumps({"a": "Settings"}), encoding="utf-8")
            self.assertEqual(self.run_it(str(p / "ok.md")).returncode, 0)
            self.assertEqual(self.run_it(str(p / "u.json")).returncode, 1)
            self.assertEqual(self.run_it(str(p / "bad.json")).returncode, 2)
            self.assertEqual(self.run_it(str(p / "none.md")).returncode, 2)
            (p / "cp.srt").write_bytes("한글".encode("cp949"))
            self.assertIn("UTF-8", self.run_it(str(p / "cp.srt")).stdout)
            self.assertEqual(self.run_it("--세롤").returncode, 2)
            self.assertEqual(self.run_it("--원본").returncode, 2)
            self.assertEqual(self.run_it("--help").returncode, 0)

    def test_mixed_tone_is_only_a_note(self):
        """대본은 말끝을 섞는 편이 자연스럽다. 알려만 주고 걸린 곳으로 세지 않는다."""
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "대본.md"
            p.write_text("비가 와요.\n우산을 샀습니다.", encoding="utf-8")
            r = self.run_it(str(p))
            self.assertEqual(r.returncode, 0)
            self.assertIn("읽어 볼 곳 0군데", r.stdout)
            self.assertIn("참고. 말끝이 섞임", r.stdout)

    def test_original_report(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            (p / "old.json").write_text(json.dumps({"a": "{name}을(를) 지울까요?", "b": "취소"}, ensure_ascii=False), encoding="utf-8")
            (p / "new.json").write_text(json.dumps({"a": "'{name}' 지울까요?", "b": "취소"}, ensure_ascii=False), encoding="utf-8")
            (p / "lost.json").write_text(json.dumps({"a": "지울까요?", "b": "취소"}, ensure_ascii=False), encoding="utf-8")
            good = self.run_it(str(p / "new.json"), "--원본", str(p / "old.json"))
            self.assertEqual(good.returncode, 0)
            self.assertIn("깨진 곳 0군데", good.stdout)
            self.assertIn("바뀐 곳 1군데", good.stdout)
            self.assertIn("1. [a]", good.stdout)
            self.assertEqual(self.run_it(str(p / "lost.json"), "--원본", str(p / "old.json")).returncode, 2)
            (p / "old.srt").write_text(OLD, encoding="utf-8")
            (p / "wrap.srt").write_text(OLD.replace("저는 말하고 싶습니다", "저는 말하고\n싶습니다"), encoding="utf-8")
            wrap = self.run_it(str(p / "wrap.srt"), "--원본", str(p / "old.srt")).stdout
            self.assertIn("바뀐 곳 0군데", wrap)
            self.assertIn("줄바꿈과 띄어쓰기만 바뀐 곳 1군데\n  1번 칸", wrap)
            (p / "new.srt").write_text(OLD.replace("00:00:04,000", "00:00:04,300"), encoding="utf-8")
            self.assertEqual(self.run_it(str(p / "new.srt"), "--원본", str(p / "old.srt")).returncode, 2)

    def test_bad_files_are_named(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            for n, t in {"ok.srt": OLD, "empty.srt": "", "plain.srt": "그냥 글입니다.", "ok.json": '{"a":"안녕하세요"}', "bad.json": "{", "gone.json": '{"m":{"a":"안녕하세요"}}', "had.json": '{"items":[],"m":{"a":"안녕하세요"}}'}.items():
                (p / n).write_text(t, encoding="utf-8")
            for args, said in [(["empty.srt"], "empty.srt: 빈 파일"), (["plain.srt"], "plain.srt: 자막 칸을 찾지"), (["ok.srt", "--원본", "plain.srt"], "plain.srt: 자막 칸을 찾지"), (["ok.json", "--원본", "bad.json"], "bad.json: JSON"), (["gone.json", "--원본", "had.json"], "[items] 키가 사라짐")]:
                r = self.run_it(*[a if a.startswith("--") else str(p / a) for a in args])
                self.assertEqual((r.returncode, r.stderr), (2, ""), args)
                self.assertIn(said, r.stdout)
            self.assertEqual(self.run_it("--세로").returncode, 2)


if __name__ == "__main__":
    unittest.main()
