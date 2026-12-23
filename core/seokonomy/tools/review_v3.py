#!/usr/bin/env python3
"""석코노미 주간 점검 제안 — 평가는 저절로, 고칠 곳은 먼저 안내(12/13 17:39 석스님 "매주 평가는 자동으로 진행하고
어떤 부분을 수정하면 좋겠다라고 먼저 안내하는 시스템.. 난 그걸 보고 내 의견을 추가하는 걸로").

일 07:20(서버 seokonomy-review, 평가 eval_v3 뒤):
  읽는 것  평가 core/seokonomy/eval/<호>.json · 이번 호 원고(숫자 채워 짧게) · SPEC.md 13절(석스님이 매번 짚는 것)
           · FEEDBACK.md 지적 표 · 지난 14일 교정 기록 fixes.jsonl
  하는 것  Claude API judge 한 번(core/tools/claude_api.py) → '고치면 좋을 것' 3~7개 + '그대로 둘 것' + '석스님 의견' 빈칸
           API가 안 되면 코드 평가의 '주의'만으로 짧은 판을 만든다(발행·제작은 막지 않음)
  쓰는 곳  core/seokonomy/eval/review-<호>.md · 드라이브 「AI/석코노미/점검/석코노미 점검 제N호」(구글 문서, rclone) · 텔레그램 한 줄(core/notify/out/)
토 08:35 1차 제작 자리가 이 문서의 '석스님 의견'을 읽어 받은 것만 SPEC에 넣는다(SPEC 12·13-2절).
쓰기: python3 core/seokonomy/tools/review_v3.py [--date 2026-12-12] [--dry] [--no-drive]
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SK = os.path.join(ROOT, 'core', 'seokonomy')
EV = os.path.join(SK, 'eval')
KST = dt.timezone(dt.timedelta(hours=9))
REMOTE, DRIVE_DIR = 'seoks-drive:', 'AI/석코노미/점검'
TOK = re.compile(r'\{\{\s*([^}\s]+)\s*\}\}')

SYSTEM = """너는 석코노미(개인 투자자이자 고교 생명과학 교사인 석스님의 일요일 주간 경제 잡지)의 주간 점검관이다. 한국어로만.
석스님은 이 점검 문서를 보고 의견만 더한다. 그러니 '무엇을 왜 어떻게 고치면 다음 호가 나아지는지'를 바로 판단할 수 있게 써라.
규칙 원본은 SPEC.md 한 장이고, 13절(석스님이 매번 짚는 것)이 가장 중요하다. 칭찬·요약·인사 금지.
지킬 것: 보유 종목·비중·매수·매도 권유 없음. 원문 리포트 문장을 옮기지 않는다. 내부 파일 경로는 꼭 필요할 때만.
출력은 마크다운, 정확히 이 꼴:
## 한 줄 총평
(한 문장 — 이번 호가 독자에게 남긴 것과 가장 큰 아쉬움)
## 고치면 좋을 것
### 1. (제목 — 15자 안팎)
- 무엇: (어디가 어떻게 문제인가, 원고 문장은 40자 안으로만 인용)
- 근거: (평가 숫자·13절 몇 번·되풀이된 교정 기록)
- 고칠 곳: (SPEC 몇 절 / 자리 지시문 / 문장 사전 / 화면 / 이번 호만)
- 어떻게: (바로 넣을 수 있는 수정안 — 규칙 문장이면 문장 그대로)
- 크기: 작음(표현) | 중간(규칙 한 줄) | 큼(구성·분량·흐름)
(3~7개, 효과 큰 순서. 같은 실수가 교정 기록에 두 번 이상이면 반드시 '규칙·검사로 올리기' 제안을 넣는다)
## 그대로 둘 것
- (잘 돼서 바꾸지 말아야 할 것 2~3개, 각 한 줄 — 근거 숫자와 함께)
"""


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def latest_date():
    ix = jl(os.path.join(SK, 'issues', 'index.json'), {})
    return (ix.get('issues') or [{}])[0].get('date')


def issue_text(doc, cap=26000):
    nums = doc.get('nums') or {}
    fill = lambda s: TOK.sub(lambda m: str((nums.get(m.group(1)) or {}).get('d', m.group(0))), str(s))
    out = []
    for t in doc.get('tabs') or []:
        out.append(f"\n# [{t.get('name')}] {fill(t.get('title', ''))}")
        if t.get('lead'):
            out.append('리드: ' + fill(t['lead']))
        for b in t.get('blocks') or []:
            k = b.get('t')
            if k == 'h':
                out.append(f"## {fill(b.get('text', ''))}" + (f"\n(카드 요약) {fill(b['short'])}" if b.get('short') else ''))
            elif k in ('p', 'est', 'box', 'quote'):
                tx = b.get('text')
                for x in (tx if isinstance(tx, list) else [tx]):
                    if x:
                        out.append(('[추정] ' if k == 'est' else '') + fill(x))
            elif k == 'watch':
                for r in b.get('rows') or []:
                    out.append(f"- 앞으로 볼 것: {fill(r.get('what', ''))} ({r.get('when', '')})")
            elif k == 'table':
                out.append(f"(표 {len(b.get('rows') or [])}줄)")
    s = '\n'.join(out)
    return s[:cap] + ('\n…(뒤 생략)' if len(s) > cap else '')


def spec13():
    s = open(os.path.join(SK, 'SPEC.md'), encoding='utf-8').read()
    i = s.find('## 13.')
    return s[i:] if i >= 0 else ''


def feedback_tail(n=6000):
    try:
        s = open(os.path.join(SK, 'FEEDBACK.md'), encoding='utf-8').read()
        return s[-n:]
    except Exception:
        return ''


def recent_fixes(date):
    p = os.path.join(SK, 'fixes.jsonl')
    if not os.path.exists(p):
        return []
    cut = (dt.date.fromisoformat(date) - dt.timedelta(days=14)).isoformat()
    rs = [json.loads(x) for x in open(p, encoding='utf-8') if x.strip()]
    return [r for r in rs if r.get('at', '')[:10] >= cut]


def code_only(ev):
    L = ['## 한 줄 총평', '(점검관 AI를 부르지 못해 코드 평가만 싣는다)', '## 고치면 좋을 것']
    for i, f in enumerate(ev.get('flags') or [], 1):
        L += [f'### {i}. 평가 주의', f'- 무엇: {f}', '- 근거: 코드 평가(eval_v3)', '- 고칠 곳: (주말 점검에서 정함)', '- 어떻게: (석스님 의견)', '- 크기: 중간']
    if not ev.get('flags'):
        L.append('- 코드 평가에서 주의 없음')
    L += ['## 그대로 둘 것', '- (AI 점검 없음)']
    return '\n'.join(L)


def opinion_block(md):
    n = len(re.findall(r'^### \d+\.', md, flags=re.M))
    L = ['', '## 석스님 의견', '번호마다 받음 · 뺌 · 고쳐서(어떻게) 중 하나를 적어 주세요. 비워 두면 이번 주는 그대로 갑니다. 토요일 08:35 제작 전에 받은 것만 규격에 들어갑니다.', '']
    L += [f'- {i}. ' for i in range(1, n + 1)] + ['- 그 밖에: ']
    return '\n'.join(L)


def md_html(md, title):
    out, ul = [f'<html><head><meta charset="utf-8"><title>{html.escape(title)}</title></head><body>'], False
    for ln in md.splitlines():
        if ln.startswith('- '):
            if not ul:
                out.append('<ul>'); ul = True
            out.append(f'<li>{html.escape(ln[2:])}</li>')
            continue
        if ul:
            out.append('</ul>'); ul = False
        m = re.match(r'^(#{1,3}) (.*)', ln)
        if m:
            h = len(m.group(1))
            out.append(f'<h{h}>{html.escape(m.group(2))}</h{h}>')
        elif ln.strip():
            out.append(f'<p>{html.escape(ln)}</p>')
    if ul:
        out.append('</ul>')
    return '\n'.join(out + ['</body></html>'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--no-drive', action='store_true')
    ap.add_argument('--force', action='store_true', help='이미 점검관 답이 있어도 다시 부름')
    ap.add_argument('--overwrite', action='store_true', help="드라이브 문서를 '석스님 의견'이 있어도 덮어씀(--force만으로는 덮지 않음)")
    a = ap.parse_args()
    date = a.date or latest_date()
    doc = jl(os.path.join(SK, 'issues', f'{date}.json'))
    if not doc or doc.get('v') != 3:
        print(f'{date}: v3 호 없음 — 점검 안 함')
        return 0
    ev = jl(os.path.join(EV, f'{date}.json'))
    if not ev:
        subprocess.run([sys.executable, os.path.join(HERE, 'eval_v3.py'), '--date', date], check=False)
        ev = jl(os.path.join(EV, f'{date}.json'), {})
    mp = os.path.join(EV, f'review-{date}.md')
    if not a.force and os.path.exists(mp) and '점검관 AI를 부르지 못해' not in open(mp, encoding='utf-8').read():
        md = open(mp, encoding='utf-8').read().rstrip('\n')   # 이미 답이 있으면 API는 부르지 않고 올리기만(같은 호 두 번 돈 내지 않음)
        title = f"석코노미 점검 제{doc.get('issue')}호"
        body = md
        return upload(a, doc, date, title, md, body, same_body=True)
    fixes = recent_fixes(date)
    user = '\n\n'.join([
        f"# 평가 숫자(코드) — 제{doc.get('issue')}호 {date}\n" + json.dumps({k: ev.get(k) for k in ('gate', 'tabs', 'sources', 'numbers', 'judges', 'reactions', 'flags', 'gate_warns_sample')}, ensure_ascii=False),
        '# 석스님이 매번 짚는 것(SPEC 13절)\n' + spec13(),
        '# 지난 14일 교정 기록\n' + ('\n'.join(f"- [{r.get('level')}] {r.get('before')} → {r.get('after')} ({r.get('why')}) ×{r.get('repeat', 1)}" for r in fixes) or '(없음)'),
        '# 석스님 지적 표(끝부분)\n' + feedback_tail(),
        '# 이번 호 원고\n' + issue_text(doc)])
    if a.dry:
        print(f'입력 약 {len(user):,}자 — 부르지 않음')
        return 0
    body, err = None, ''
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
        import claude_api as CA, motto
        body = CA.call(CA.Meter('seokonomy', 'review', target=date, bucket='weekly_draft'), '석코노미 주간 점검', 'judge', [SYSTEM + motto.guide('seokonomy')], [user], max_tokens=16000, bucket='weekly_draft')   # 예산판 칸: 석코노미 보조(weekly_draft)
    except Exception as e:
        err = re.sub(r'[A-Za-z0-9_\-]{32,}', '[가림]', f'{type(e).__name__}: {e}')[:300]
        print('점검관 부르기 실패 — 코드 평가만:', err)
    body = (body or '').strip() or (code_only(ev) + (f'\n\n(점검관 실패 까닭: {err})' if err else '\n\n(점검관이 빈 답을 냄)'))
    title = f"석코노미 점검 제{doc.get('issue')}호"
    md = '\n'.join([f'# {title} ({date})', f"만든 때 {dt.datetime.now(KST):%Y-%m-%d %H:%M} · 평가 기록 core/seokonomy/eval/{date}.json · 규칙 원본 SPEC.md", '', body, opinion_block(body)])
    os.makedirs(EV, exist_ok=True)
    open(mp, 'w', encoding='utf-8').write(md + '\n')
    print('점검 문서 →', os.path.relpath(mp, ROOT))
    return upload(a, doc, date, title, md, body)


def opinion_filled(text):
    """드라이브 문서 글 → '석스님 의견' 칸에 적은 것이 있나. 칸을 못 찾으면 None(모름)."""
    t = (text or '').replace('\r', '').replace('\ufeff', '')
    i = t.rfind('석스님 의견')
    if i < 0:
        return None
    for ln in t[i:].split('\n')[1:]:
        s = re.sub(r'^[\s*•·●○▪\-]+', '', ln).strip()
        s = re.sub(r'^\d+\.\s*', '', s).strip()
        s = re.sub(r'^그 밖에\s*:?\s*', '', s).strip()
        if s and not s.startswith('번호마다 받음'):
            return True
    return False


def keep_drive(a, date, title, same_body):
    """이미 올린 문서를 지우고 다시 올려도 되나 → 안 되면 까닭(12/22 — 토 07:40 재실행이 석스님 의견을 제작 직전에 지우던 것)."""
    if a.overwrite:
        return ''
    st = jl(os.path.join(EV, 'review-status.json'), {}) or {}
    if st.get('date') != date or st.get('drive') != 'ok':
        return ''            # 이 호는 아직 못 올림
    if same_body:
        return '이미 올린 같은 글'
    try:
        r = subprocess.run(['rclone', 'cat', '--drive-export-formats', 'txt', f'{REMOTE}{DRIVE_DIR}/{title}.txt'], capture_output=True, text=True, timeout=120)
        full = opinion_filled(r.stdout) if r.returncode == 0 else None
    except Exception:  # noqa: BLE001
        full = None
    return '' if full is False else '석스님 의견이 적혀 있음' if full else '올린 문서를 못 읽음(의견이 있을 수 있음)'


def upload(a, doc, date, title, md, body, same_body=False):
    why = '' if a.no_drive else keep_drive(a, date, title, same_body)
    if why:
        print(f'드라이브 문서를 그대로 둠 — {why}. 덮어쓰려면 --overwrite')
        return 0
    st = {'date': date, 'at': dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M')}
    if not a.no_drive:
        hp = os.path.join('/tmp', f'{title}.html')
        open(hp, 'w', encoding='utf-8').write(md_html(md, title))
        try:
            subprocess.run(['rclone', 'delete', '--drive-export-formats', 'html', f'{REMOTE}{DRIVE_DIR}', '--include', f'/{title}.*', '--include', f'/{title}', '--max-depth', '1'], capture_output=True, timeout=120)
            r = subprocess.run(['rclone', 'copyto', '--drive-import-formats', 'html', '--drive-export-formats', 'html', hp, f'{REMOTE}{DRIVE_DIR}/{title}.html'], capture_output=True, text=True, timeout=300)
            st['drive'] = 'ok' if r.returncode == 0 else ('실패: ' + re.sub(r'[A-Za-z0-9_\-]{32,}', '[가림]', (r.stderr or '')[-300:]))
        except Exception as e:
            st['drive'] = f'실패: {type(e).__name__}: {e}'[:300]
        print('드라이브', st['drive'])
        nd = os.path.join(ROOT, 'core', 'notify', 'out')
        os.makedirs(nd, exist_ok=True)
        n = len(re.findall(r'^### \d+\.', body, flags=re.M))
        open(os.path.join(nd, f'seokonomy-review-{date}.md'), 'w', encoding='utf-8').write(
            f"석코노미 제{doc.get('issue')}호 점검이 나왔어요 — 고치면 좋을 것 {n}개. 드라이브 AI/석코노미/점검/「{title}」 끝 '석스님 의견' 칸에 받음·뺌만 적어 주세요(토 08:35 제작 전에 반영).\n")
    json.dump(st, open(os.path.join(EV, 'review-status.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
