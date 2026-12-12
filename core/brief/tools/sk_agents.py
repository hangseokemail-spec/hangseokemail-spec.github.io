#!/usr/bin/env python3
"""석코노미 제미나이 일감 만들기 (서버 작업 seokonomy-agents 토 06:50, 2026-12-08 B 실행기 — core/seokonomy/PLAN.md 2절 6·4절).

    python3 core/brief/tools/sk_agents.py [--sat 2026-12-12] [--dry]

그 주 공개 재료(실 제목 core/data/threads.json · 지난 판 week 공개 표 · 그 주 브리프 판 meaning.line)로 일감 두 장을 쓴다.
  core/agents/tasks/req/<YYYYMMDD>-gem-sk-miss.json   세계 주요지 그 주 머리기사 30개와 우리 실 대조 → 우리에게 없는 것 후보 5
  core/agents/tasks/req/<YYYYMMDD>-gem-sk-contra.json 이번 주 우리 논리에 대한 가장 강한 반대 논지 한 편(근거 출처 포함)
to: gpt·gemini 둘(12/12 석스님 'GPT 유지' — O-hq-GPT유지 3ⓐ: 같은 일감을 두 회사에 줘 서로 다른 시각). 결과 out/<id>.gpt.*·.gemini.*를
RUN-weekly가 참고 재료로 읽는다(판단은 클로드). 파일 이름의 gem-는 옛 이름 그대로(읽는 쪽 경로 유지).
이미 있으면 다시 쓰지 않는다(결과가 있으면 통로가 다시 돌리지 않음).
"""
import argparse
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def thread_titles():
    t = jload(os.path.join(HUB, 'core', 'data', 'threads.json')) or {}
    rows = t.get('threads') or []
    if isinstance(rows, dict):
        rows = [dict(v, id=k) for k, v in rows.items() if isinstance(v, dict)]
    out = []
    for r in rows:
        if isinstance(r, dict) and r.get('status') not in ('closed', 'dead'):
            out.append(f"- {r.get('title') or r.get('name') or r.get('id')} ({r.get('status') or ''}, 7일 카드 {r.get('n7') or 0})")
    return out[:40]


def week_lines(sat):
    ds = [sat - dt.timedelta(days=k) for k in range(5, -1, -1)]
    out = []
    for d in ds:
        x = jload(os.path.join(HUB, 'core', 'brief', 'editions', f'{d.isoformat()}.json'))
        if isinstance(x, dict):
            m = ((x.get('front') or {}).get('meaning') or {})
            rg = ((x.get('brief') or {}).get('regime') or {})
            out.append(f"- {d.isoformat()}: {m.get('line') or ''} / 국면 {rg.get('name') or ''}")
    return out


def build(sat):
    ymd = sat.strftime('%Y%m%d')
    lo = (sat - dt.timedelta(days=6)).isoformat()
    thr = '\n'.join(thread_titles()) or '(실 목록 없음)'
    wk = '\n'.join(week_lines(sat)) or '(이번 주 판 없음)'
    miss = {
        'id': f'{ymd}-gem-sk-miss', 'to': ['gpt', 'gemini'], 'want': 'json', 'timeout_min': 25,
        'not_before': f'{sat.isoformat()}T06:50+09:00',
        'title': f'석코노미 {sat.isoformat()} — 놓친 것 대조(세계 주요지 머리기사 vs 우리 실)',
        'use': '석코노미 Story 창문 밖 + 놓친 것 3 재료(참고 — 판단은 클로드 편집장)',
        'prompt': (f"{lo}~{sat.isoformat()} 한 주 동안 세계 주요 경제지(WSJ·FT·Bloomberg·Reuters·Nikkei Asia·The Economist·CNBC 중 확인되는 곳)의 "
                   "경제·시장 머리기사 30개를 웹 검색으로 모아라(날짜·매체·제목·주소). 그다음 아래 '우리 실 목록'과 대조해, "
                   "세계 언론은 크게 다뤘는데 우리 실에 없는 주제 후보 5개를 골라라. 후보마다 {topic, why_big(왜 크게 다뤘나 — 기사 수·지면), "
                   "link_to_us(AI·반도체·사이버보안·미국 시장과 닿는 길, 없으면 '없음'), sources[{name,date,title,url}] 2개 이상}.\n"
                   f"우리 실 목록:\n{thr}\n\n이번 주 우리 판의 한 줄:\n{wk}\n\n"
                   "출력: JSON 하나 {\"headlines\":[{date,outlet,title,url}], \"miss\":[…5개]}. 숫자는 기사에 있는 것만, 지어내지 않는다."),
    }
    contra = {
        'id': f'{ymd}-gem-sk-contra', 'to': ['gpt', 'gemini'], 'want': 'md', 'timeout_min': 25,
        'not_before': f'{sat.isoformat()}T06:50+09:00',
        'title': f'석코노미 {sat.isoformat()} — 이번 주 우리 논리의 가장 강한 반대편',
        'use': '석코노미 Verdict 반대편 독립 초안(참고 — 편집장이 판정)',
        'prompt': ("아래는 한 주 동안 우리 아침 브리프가 내린 판단의 한 줄들이다. 이 흐름 전체에 대해 가장 강한 반대 논지 한 편을 써라. "
                   "약한 반론 여러 개가 아니라, 같은 숫자를 보고도 다른 결론에 이르는 가장 단단한 한 줄기. "
                   "구성: ① 반대 논지 한 문장 ② 근거 3~5개 — 숫자마다 출처(매체·날짜·주소) ③ 이 논지가 맞다면 다음 2주 안에 먼저 보일 것 3개(지표·문턱·날짜) "
                   "④ 이 논지의 약점 한 단락. 1,200자 안팎, 마크다운.\n"
                   f"이번 주 우리 판:\n{wk}\n\n지금 우리 실:\n{thr}"),
    }
    return [miss, contra]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sat')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    now = dt.datetime.now(KST)
    sat = dt.date.fromisoformat(a.sat) if a.sat else now.date() + dt.timedelta(days=(5 - now.date().weekday()) % 7)
    n = 0
    for r in build(sat):
        p = os.path.join(HUB, 'core', 'agents', 'tasks', 'req', f"{r['id']}.json")
        if os.path.exists(p):
            print(f"있음 {r['id']} — 건너뜀")
            continue
        if a.dry:
            print(json.dumps(r, ensure_ascii=False)[:400])
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
            f.write('\n')
        n += 1
    print(f'석코노미 제미나이 일감 {n}장 ({sat})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
