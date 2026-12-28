#!/usr/bin/env python3
"""윤문팀 필수 확인표 — 석스님 2026-12-27 "이것들 고친거 다 모아놓고.. 다음에 같은 실수 하지 않게 단단히 조치해.. 윤문팀은 필수적으로 확인하게 하고"

    python3 core/polish/must.py show [--kind 글|화면]                      확인할 것(원고에 저절로 붙는 글)
    python3 core/polish/must.py blank                                       답 틀(JSON). 칸마다 "없음" 또는 "고침: 무엇을"을 적는다
    python3 core/polish/must.py sign --app brief --stage front --date D --who "윤문 기자" --file 답.json   확인표를 남긴다(빠진 줄이 있으면 끝 코드 1)
    python3 core/polish/must.py check --app brief --date D                  다 채워졌나(끝 코드 1 = 아직)

목록은 must.json 한 곳. 확인표가 없거나 한 줄이라도 비면 브리프 lock.py --pre와 석코노미 weekly.py --pre가 막는다(must.json의 from 날짜 판부터).
글 줄은 원고를 읽은 윤문 기자가, 화면 줄은 나간 화면을 여는 뮤즈·피클과 다음 날 아침의 확인이 채운다. 기록: core/polish/signed/<앱>-<YYYYMMDD>-<단계>.json
표준 라이브러리만.
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIGN = os.path.join(HERE, 'signed')
STAGES = {'brief': ('front', 'judge'), 'week': ('week',)}
KST = dt.timezone(dt.timedelta(hours=9))


def load():
    return json.load(open(os.path.join(HERE, 'must.json'), encoding='utf-8'))


def rows(kind=None):
    return [r for r in load()['rows'] if kind is None or r['kind'] == kind]


def text(kind=None):
    out = ['## 필수 확인표(한 줄도 비우지 않는다)', '', '고친 뒤 줄마다 답을 적는다. "없음" 또는 "고침: 무엇을 어떻게". 비운 줄이 있으면 다시 돌려보낸다.', '']
    for r in rows(kind):
        ex = f" 예: \"{r['before']}\" → \"{r['after']}\"" if r['before'] and r['after'] else ''
        out.append(f"- **{r['id']} {r['name']}**: {r['look']}.{ex}" + (f" (석스님: \"{r['said']}\")" if r['said'] else ''))
    return '\n'.join(out)


def missing(ans, kind=None):
    """빠졌거나 '확인함'처럼 내용이 없는 줄."""
    ans = ans if isinstance(ans, dict) else {}
    bad = []
    for r in rows(kind):
        v = str(ans.get(r['id']) or '').strip()
        if not (v.startswith('없음') or (v.startswith('고침') and len(v) > 6)):
            bad.append(r['id'])
    return bad


def path(app, date, stage):
    return os.path.join(SIGN, f"{app}-{str(date).replace('-', '')}-{stage}.json")


def errors(app, date):
    """내보내기 전 검사가 부른다 → 막을 까닭들."""
    if str(date)[:10] < load()['from']:
        return []
    out = []
    for st in STAGES[app]:
        p = path(app, date, st)
        if not os.path.exists(p):
            out.append(f'윤문 확인표 없음({st}) — python3 core/polish/must.py sign --app {app} --stage {st} --date {date} --who "윤문 기자" --file 답.json')
            continue
        try:
            bad = missing(json.load(open(p, encoding='utf-8')).get('check'), '글')
        except ValueError:
            bad = ['못 읽음']
        if bad:
            out.append(f"윤문 확인표({st})에 빈 줄 {', '.join(bad)} — 읽고 채운다")
    return out


def main(A):
    def arg(k, d=None):
        return A[A.index(k) + 1] if k in A and A.index(k) + 1 < len(A) else d
    cmd = A[0] if A else 'show'
    if cmd == 'show':
        print(text(arg('--kind')))
        return 0
    if cmd == 'blank':
        print(json.dumps({r['id']: '' for r in rows(arg('--kind', '글'))}, ensure_ascii=False, indent=1))
        return 0
    app, date = arg('--app', 'brief'), arg('--date')
    if cmd == 'check':
        e = errors(app, date)
        print('\n'.join(e) or f'{app} {date} 확인표 다 채워짐')
        return 1 if e else 0
    if cmd == 'sign':
        ans = json.load(open(arg('--file'), encoding='utf-8'))
        ans = ans.get('check', ans)
        bad = missing(ans, '글')
        if bad:
            print('빈 줄이 있어 남기지 않음:', ', '.join(bad))
            return 1
        os.makedirs(SIGN, exist_ok=True)
        json.dump({'app': app, 'date': date, 'stage': arg('--stage'), 'who': arg('--who'), 'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'check': ans},
                  open(path(app, date, arg('--stage')), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('확인표 남김', os.path.relpath(path(app, date, arg('--stage'))))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
