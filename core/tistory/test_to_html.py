import json, pathlib, tempfile, unittest
import to_html as T, viz

ART = {"rank": 1, "title": "가 <나>", "what": "무슨", "why": "까닭", "watch": "지켜봄", "writer": "오퍼스", "reporter": "앤트로픽 석스", "beat": "산업",
       "text": ["매출은 1억4,770만 달러로 1년 전 5,360만 달러보다 늘었다. 2027.1.10에 끝난다.", "둘째 문단이다. 13.1% 올랐다."],
       "src": [{"name": "출처이름", "url": "https://a.b/"}], "us": [{"name": "파라투스", "t": "PLSV", "way": "유리", "why": "일감"}],
       "fig": {"title": "비교", "note": "단위", "rows": [{"label": "올해", "v": 4, "show": "4배", "on": 1}, {"label": "작년", "v": 1, "show": "1배"}]}}
BARS = {"after": 0, "type": "bars", "title": "두 배가 넘는다", "unit": "분기 매출",
        "rows": [{"label": "올해", "v": 147.7, "show": "1억4,770만 달러"}, {"label": "작년", "v": 53.6, "show": "5,360만 달러"}]}


class TestToHtml(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp())
        T.LEDGER = self.d / "posted.json"

    def run_make(self, plan=None, **kw):
        f = self.d / "2026-12-29.json"
        f.write_text(json.dumps({"layout": 4, "front": {"hot": [ART]}, **kw}))
        if plan:
            (self.d / "viz.json").write_text(json.dumps(plan))
        T.make(f, self.d / "o.json", self.d / "viz.json" if plan else None)
        return json.loads((self.d / "o.json").read_text())

    def test_once(self):
        T.done(self.run_make()[0]["key"], "https://x")
        self.assertEqual(self.run_make(), [])

    def test_page(self):
        p = self.run_make({"1": {"lead": "첫 문장", "parts": [{"paras": [ART["text"][0]]}, {"head": "소제목", "paras": [ART["text"][1]]}], "blocks": [BARS]}})[0]["html"]
        for s in ("첫 문장", "소제목", "두 배가 넘는다", "비교", "width:36.3%", "파라투스", "권유가 아닙니다"):
            self.assertIn(s, p)
        for s in ("출처이름", "오퍼스", "앤트로픽", "기자", "AI", "브리프", "<svg", '"></div>', '"></span>'):      # 빈 칸은 편집기가 지운다
            self.assertNotIn(s, p)

    def test_bad_blocks(self):
        self.assertEqual(viz.check_block(BARS, ART), "")
        self.assertIn("없는 숫자", viz.check_block({**BARS, "title": "99배"}, ART))
        rows = [{**BARS["rows"][0], "v": 90}, BARS["rows"][1]]
        self.assertIn("다름", viz.check_block({**BARS, "rows": rows}, ART))
        said = []
        viz.body(ART, {"blocks": [{"after": 0, "type": "bars", "title": "빠진 칸"}]}, said.append)
        self.assertEqual(len(said), 1)

    def test_edited_text(self):
        ok = [{"head": "소제목", "paras": ["1월 10일에 끝난다. 13.1% 올랐다."]}]
        self.assertIn("1월 10일에", viz.body(ART, {"parts": ok}))
        with self.assertRaises(SystemExit):            # 다듬다가 없는 숫자가 들어가면 멈춘다
            viz.body(ART, {"parts": [{"paras": ["99% 올랐다."]}]})

    def test_study(self):
        ch = {"title": "장", "line": "줄", "text": ["글이다."], "so": "배운 것", "rank": 1}
        todo = self.run_make(front={"kind": "study", "study": {"title": "공부", "line": "한 줄", "text": ["머리글"], "writer": "오퍼스"}, "hot": [ch, ch]})
        self.assertEqual([x["title"] for x in todo], ["공부"])
        self.assertEqual(todo[0]["html"].count("배운 것"), 2)

    def test_no_made_by(self):
        post = {"title": "제목", "tags": [], "html": "오픈AI가 보안 회사를 샀다. 아스트라제네카도 올랐다."}
        self.assertEqual(T.leaks(post, {"text": ["오픈AI가 보안 회사를 샀다."]}), [])
        self.assertEqual(T.leaks({**post, "html": "네온이 그렸다. 글 앤트로픽 석스(AI 기자)"}, ART), ["AI 기자", "네온", "앤트로픽", "앤트로픽 석스"])
        with self.assertRaises(SystemExit):
            self.run_make({"1": {"lead": "오퍼스가 쓴 글"}})

    def test_old_layout(self):
        with self.assertRaises(SystemExit):
            self.run_make(layout=3)


if __name__ == "__main__":
    unittest.main()
