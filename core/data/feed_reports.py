#!/usr/bin/env python3
"""feed-reports — 드라이브 경제 리포트함을 사건 장부로 (새 판 3번, 2026-12-02).

리포트함(AI/경제 리포트함, 반영완료 포함)의 파일마다 사건 한 줄: kind 'report', private True(원문·문장은 공개하지 않음).
- 이름 `YYYYMMDD_증권사_제목` → date·증권사·제목. 아니면 파일 수정 시각.
- 등급(출처 등급은 고정, 최종안 2절): 인뎁스·산업·전망·Top Pick·월간·연간·심층 낱말이 있거나 3MB 넘으면 A(장문), 나머지 B.
  주간·데일리·시황·Monitor 같은 정기물은 B(12/8), 이름에 '목록'이 든 파일은 리포트가 아니라 뺌.
  (쪽수를 직접 세지 않는 어림 — 쓰는 앱이 원문을 읽고 판단한다.)
- 종목·축: 제목의 티커와 대표 한글 이름, 축 낱말(AI·반도체·보안)로.
id = report:<md5>(같은 파일이 두 번 와도 한 줄). 리포트함을 읽기만 하고 옮기거나 지우지 않는다.

    python3 core/data/feed_reports.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'reports'))
import feed  # noqa: E402
import ledger  # noqa: E402

KO = {'엔비디아': 'NVDA', '마이크로소프트': 'MSFT', '애플': 'AAPL', '브로드컴': 'AVGO', 'TSMC': 'TSM', '메타': 'META',
      '알파벳': 'GOOGL', '구글': 'GOOGL', '아마존': 'AMZN', '테슬라': 'TSLA', '팔란티어': 'PLTR', '마이크론': 'MU',
      '크라우드스트라이크': 'CRWD', '팔로알토': 'PANW', '오라클': 'ORCL', 'ASML': 'ASML', '넷플릭스': 'NFLX', '퀄컴': 'QCOM',
      '어플라이드': 'AMAT', '램리서치': 'LRCX', 'KLA': 'KLAC', '인텔': 'INTC', '시스코': 'CSCO', '아리스타': 'ANET',
      '버티브': 'VRT', '지스케일러': 'ZS', '포티넷': 'FTNT', '클라우드플레어': 'NET', '세일즈포스': 'CRM'}
AXIS = {'ai': ['AI', '인공지능', '데이터센터', 'GPU', 'LLM', '클라우드', '하이퍼스케일'],
        'semi': ['반도체', '메모리', 'HBM', 'DRAM', 'NAND', '파운드리', '후공정', '장비', 'Semi'],
        'cyber': ['보안', '사이버', 'Security', 'Cyber']}
LONG = ['인뎁스', 'In-depth', 'Indepth', '산업', '전망', 'Outlook', 'Top Pick', 'TOP PICK', '월간', 'Monthly', '연간', '심층']
# 12/8 A 실행기(소화 편지 20261208-1915 대안 1·3): 주간·일간물은 크기·낱말과 상관없이 B, 리포트가 아닌 파일(목록 문서)은 사건에서 뺌
SHORT = ['주간', 'Weekly', 'weekly', 'WEEKLY', '데일리', 'Daily', 'daily', '일간', '파생시황', 'Check-up', 'Checkup', 'Monitor', '플로우', 'Fund Flow']
NOT_REPORT = ['리포트 목록', '리포트목록', '목록']


def parse(f, syms):
    name = os.path.splitext(f['Name'])[0]
    m = re.match(r'(\d{8})_([^_]+)_(.+)', name)
    date = f'{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:]}' if m else f['ModTime'][:10]
    broker, title = (m.group(2), m.group(3)) if m else (None, name)
    found = {t for t in re.findall(r'\b[A-Z]{2,5}\b', title) if t in syms} | {v for k, v in KO.items() if k in title}
    axis = sorted(a for a, words in AXIS.items() if any(w.lower() in title.lower() for w in words))
    long_ = any(w in title for w in LONG) or int(f.get('Size') or 0) > 3_000_000
    grade = 'A' if long_ and not any(w in title for w in SHORT) else 'B'
    md5 = (f.get('Hashes') or {}).get('md5') or f'{f["Path"]}|{f.get("Size")}'
    return {'id': f'report:{md5}', 'src': 'report', 'kind': 'report', 'date': date, 'known_at': f['ModTime'],
            'syms': sorted(found), 'axis': axis, 'title': title, 'grade': grade, 'private': True,
            'metrics': {'broker': broker, 'path': f['Path'], 'size': f.get('Size'), 'reflected': '반영완료' in f['Path']}}


def main():
    try:
        import drive
        if drive.remote()[0] is None:
            raise RuntimeError('드라이브 연결 없음(rclone seoks-drive:)')
        files = [f for f in drive.lsjson('', box=True, recursive=True) if f['Name'].lower().endswith(('.pdf', '.docx', '.pptx', '.hwp', '.hwpx'))]
    except Exception as e:  # noqa
        feed.report('feed-reports', False, error=str(e)[:200])
        return 1
    syms = {s['sym'] for s in feed.symbols()}
    files = [f for f in files if not any(w in os.path.splitext(f['Name'])[0] for w in NOT_REPORT)]
    events = [parse(f, syms) for f in files]
    n = ledger.put_events(events)
    feed.report('feed-reports', True, files=len(files), events_added=n, grade_a=sum(e['grade'] == 'A' for e in events),
                with_symbols=sum(bool(e['syms']) for e in events))
    return 0


if __name__ == '__main__':
    sys.exit(main())
