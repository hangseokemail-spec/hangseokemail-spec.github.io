import json, pathlib, tempfile, unittest
import to_html as T

ART = {"rank": 1, "title": "가 <나>", "line": "요약", "text": ["첫 문단", "**굵게**"], "so": "그래서", "writer": "오퍼스",
       "src": [{"name": "보도자료", "url": "https://a.b/?x=1&y=2"}, {"name": "유료 자료", "at": "2026-12-28"}],
       "fig": {"title": "비교", "note": "단위", "rows": [{"label": "올해", "v": 4, "show": "4배", "on": True}, {"label": "작년", "v": 1, "show": "1배"}]}}


class TestToHtml(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp())
        T.LEDGER = self.d / "posted.json"

    def run_make(self, **kw):
        f = self.d / "2026-12-29.json"
        f.write_text(json.dumps({"layout": 4, "front": {"hot": [ART]}, **kw}))
        T.make(f, self.d / "o")
        return json.loads((self.d / "o/list.json").read_text())

    def test_once(self):
        k = self.run_make()[0]["key"]
        T.done(k, "https://x")
        self.assertEqual(self.run_make(), [])

    def test_page(self):
        p = T.page("2026-12-29", ART)
        for s in ("x=1&amp;y=2", "유료 자료, 2026-12-28", "<strong>굵게</strong>", "width:25.0%", "권유가 아닙니다"):
            self.assertIn(s, p)
        with self.assertRaises(ValueError):
            T.page("2026-12-29", {**ART, "src": []})
        self.assertEqual(T.page("2026-12-29", {**ART, "fig": None}).count("width:"), 0)

    def test_parts(self):
        row = {"label": "말", "show": "4", "parts": [{"name": "확정", "v": 3, "on": 1}, {"name": "예약", "v": 1}]}
        p = T.figure({"title": "t", "rows": [row], "foot": "덧글"})
        for s in ("width:75.0%", "width:25.0%", "확정 3, 예약 1", "덧글"):
            self.assertIn(s, p)

    def test_study(self):
        front = {"kind": "study", "study": {"title": "공부", "line": "한 줄", "text": ["머리글"], "writer": "오퍼스"},
                 "hot": [ART, {**ART, "rank": 2, "title": "둘째 장"}]}
        todo = self.run_make(front=front)
        self.assertEqual([x["title"] for x in todo], ["공부"])
        p = (self.d / "o" / todo[0]["file"]).read_text()
        self.assertEqual((p.count("<h2"), p.count("a.b/"), p.count("권유가 아닙니다")), (2, 1, 1))

    def test_new_fields(self):
        a = {k: v for k, v in ART.items() if k not in ("line", "so", "fig")}
        p = T.page("d", {**a, "what": "무슨", "why": "까닭", "watch": "지켜봄", "big": {"show": "13GW", "label": "예약"}})
        for s in (">무슨</blockquote>", "<strong>왜</strong> 까닭", "<strong>볼 것</strong> 지켜봄", "<strong>13GW</strong> 예약"):
            self.assertIn(s, p)

    def test_reporter(self):
        p = T.page("d", {**ART, "reporter": "앤트로픽 석스", "beat": "산업", "keys": [{"at": "2026.12.28", "t": "단가", "v": "34만"}],
                         "us": [{"name": "파라투스", "t": "PLSV", "way": "유리", "why": "일감"}],
                         "guess": {"say": "오른다", "by": "2027.01.10", "p": 60, "wrong": "취소"}})
        for s in ("글: 앤트로픽 석스(AI 기자), 산업", "파라투스(PLSV)</strong> 유리. 일감", "2026.12.28 단가 <strong>34만", "확률 60%"):
            self.assertIn(s, p)
        self.assertNotIn("오퍼스", p)

    def test_old_layout(self):
        with self.assertRaises(SystemExit):
            self.run_make(layout=3)


if __name__ == "__main__":
    unittest.main()
