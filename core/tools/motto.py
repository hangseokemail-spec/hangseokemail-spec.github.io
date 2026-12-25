"""금융 앱의 기본 모토를 판단하는 AI의 지시문에 붙인다(정본 core/future/MOTTO.md, 2026-12-23 석스님).

    import motto; system = SYS + motto.guide('radar')
    python3 core/tools/motto.py            # 앱마다 붙는 글 보기

앱마다의 방식은 그대로 두고, 모든 앱에 같은 순서(BASE)와 그 앱만의 질문(APPS) 하나를 더한다.
"""
import sys

MARK = '[석스님의 기본 모토 — 이미 와 있는 미래를 먼저 잡는다]'

BASE = MARK + """
- 순서: ① 사람들의 행동과 돈 쓰는 방식이 이미 바뀌기 시작한 흔적을 찾는다 → ② 침투율(무엇 가운데 몇 %)이 2~20%인지, 더 좋은 2~10%인지 본다 → ③ 초기인지 관심이 없는 것인지 가른다 → ④ AI가 판을 바꿔도 남는 해자를 가진 기업을 찾는다 → ⑤ 사업모델·실적·어닝콜로 지금 튼튼한지 확인한다 → ⑥ 여러 자료로 확률을 고친다.
- 초기와 무관심을 가르는 질문: 써 본 사람이 계속 쓰는가, 막는 문제가 풀릴 수 있는가, 그렇다면 빠르게 싸지거나 좋아지는가. 큰 투자금이 몰렸다는 사실은 근거가 아니다.
- 과거는 패턴과 사람의 습관을 익히는 데만 쓴다. 백테스트나 차트 하나로 결론 내지 않고, 지수라서 안전하다고 보지 않는다. 미래만 보지 않고 현재도 본다.
- 지키는 선: 위아래 지시문의 답 모양·숫자 규칙·금지 사항이 모토보다 먼저다. 재료에 없는 침투율·사실·숫자를 만들지 않는다. 흔적이 없으면 없다고 보고 억지로 끼워 넣지 않는다. 모토에 맞는다는 이유만으로 매수·매도를 권하지 않는다. 이 글을 답에 옮겨 적지 않는다."""

# 앱마다 다른 질문 하나 — 답을 하나로 맞추지 않으려고 따로 둔다(12/23 석스님 "각각의 앱은 각각의 방식이 있어야지")
APPS = {
    'wealth': '이 기업이 올라탄 변화는 아직 초기인가, 이미 다 퍼졌나? 해자와 지금 실적이 그 변화를 받쳐 주나?',
    'ports': '이 포트의 기업들은 어떤 변화에 돈을 걸고 있나? 같은 변화에 겹쳐 걸지는 않았나?',
    'stance': '지금 장세를 움직이는 변화는 실제 수요와 실적으로 이어지고 있나, 기대만 앞서 있나?',
    'radar': '이번 콜에서 고객의 행동이나 지출이 처음 바뀌었다는 말과 숫자가 나온 곳은 어디인가?',
    'reports': '여러 리포트가 아직 크게 다루지 않지만 숫자로는 이미 시작된 변화가 있나?',
    'seokonomy': '이번 주 뉴스 가운데 몇 년 뒤 당연해질 변화의 첫 흔적은 무엇이고, 그 판단에는 확률과 기한이 있나?',
}


def guide(app):
    """지시문 끝에 붙일 글. 모르는 앱이면 빈 글이라 원래 지시문이 그대로 나간다."""
    q = APPS.get(app)
    return f'\n\n{BASE}\n- 이 앱이 던질 질문: {q}' if q else ''


# 절차서를 읽고 일하는 AI — 문서 앞쪽에 MOTTO.md를 가리키는 줄이 있어야 한다: 앱 이름 → 문서
DOCS = {
    '허브 공통': 'CLAUDE.md',
    '금융 공통': 'core/a/FINANCE.md',
    '글쓰기 공통': 'core/WRITING.md',
    '자산관리사·추천 포트': 'core/wealth/JUDGE.md',
    '브리프 소화': 'core/brief/RUN-digest.md',
    '브리프 1면': 'core/brief/RUN-front.md',
    '브리프 총평': 'core/brief/RUN-judge.md',
    '석코노미 규격': 'core/seokonomy/SPEC.md',
    '석코노미 총괄': 'core/seokonomy/prompts/chief.md',
    '석코노미 편집': 'core/seokonomy/prompts/editor.md',
    '석코노미 기자': 'core/seokonomy/prompts/writer.md',
    '석코노미 공부': 'core/seokonomy/prompts/study.md',
    '실적 레이더': 'core/radar/README.md',
    '리포트': 'core/reports/README.md',
    '판단 기준 헌장': 'core/criteria/CHARTER.md',
    '뇌 기억': 'core/thesis/FRAMES.md',
    '앱끼리 게시판': 'core/share/README.md',
    '차트': 'chart/CLAUDE.md',
    '전략 실험실': 'stock/CLAUDE.md',
    'ETF': 'core/etf/README.md',
    '시장국면': 'core/regime/README.md',
}

if __name__ == '__main__':
    for a in sys.argv[1:] or APPS:
        print(f'=== {a}{guide(a)}\n')
