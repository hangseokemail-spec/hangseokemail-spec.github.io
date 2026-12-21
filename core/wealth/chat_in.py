#!/usr/bin/env python3
"""채팅 창구 → 자산관리사 장부 (2026-12-21 석스님 "자산 관리 질문 스레드 … 자산관리 앱쪽으로 자동으로 들어가게, 포트 사진도 올리면 앱에 자동 반영").

금융 프로젝트의 「자산 관리 질문」 스레드가 쓰는 길. 공개 허브라 코드만 — 보유·수량·금액은 인자로 받은 파일에만 있고 출력에는 건수만.

  ① 질문·답:  python3 core/wealth/chat_in.py qa --ledger <L> --file <qa.json>
       qa.json = {q, quote?, account?, answer{conclusion, confidence, line, reasons[], ...}}  (모양은 장부 wealth/qa/*-chat.json)
       → 장부 wealth/qa/<YYYYMMDD-HHMM>-chat.json (status 답함·answered_at·from '석스님(질문 스레드)')
  ② 포트 사진: python3 core/wealth/chat_in.py capture --ledger <L> --file <cap.json>
       cap.json = {account, rows[{ticker,name,qty,avg,cur}], cash?{KRW,USD}, note}
       (체결 메시지면 rows 대신 trades[{side,ticker,name,qty,price,cur}] — 더하고 빼기)
       → book.apply_op(replace|delta) 로 wealth/db/holdings.json 교체 + changes.jsonl 한 줄
  그 뒤 장부를 커밋·푸시하면 서버 wealth-book(10분마다)이 거울을 다시 만들어 앱(seoks.app/wealth/)에 보이고,
  답은 "답이 왔어요" 알림이 간다(book.notify), 계좌가 바뀌면 같은 회차에 auto_act가 행동 요령을 다시 채점한다.
"""
import argparse
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import book  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))


def _now():
    return dt.datetime.now(KST)


def qa(L, rec, when=None):
    when = when or _now()
    if not str(rec.get('q') or '').strip():
        raise book.Reject('질문(q)이 비었음')
    qdir = os.path.join(L, 'wealth', 'qa')
    os.makedirs(qdir, exist_ok=True)
    base = when.strftime('%Y%m%d-%H%M') + '-chat'
    qid, k = base, 1
    while os.path.exists(os.path.join(qdir, qid + '.json')):
        k += 1
        qid = f'{base}{k}'
    at = when.isoformat(timespec='minutes')
    out = {'id': qid, 'at': at, 'from': '석스님(질문 스레드)', **{k2: v for k2, v in rec.items() if k2 not in ('id', 'at', 'from')}}
    if out.get('answer'):
        out.setdefault('status', '답함')
        out.setdefault('answered_at', at)
    else:
        out.setdefault('status', '대기')
    with open(os.path.join(qdir, qid + '.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return qid


def capture(L, cap, when=None):
    when = (when or _now()).isoformat(timespec='seconds')
    db = os.path.join(L, 'wealth', 'db')
    accs = book._load(os.path.join(db, 'accounts.json'), {'accounts': []})
    acc = str(cap.get('account') or '')
    if not any(a.get('id') == acc for a in accs.get('accounts') or []):
        raise book.Reject(f'장부에 없는 계좌 {acc!r}')
    kind = 'delta' if cap.get('trades') else 'replace'     # 체결 메시지·거래 내역 = 더하고 빼기, 계좌 캡처 = 통째 교체
    body = {'op': 'apply', 'account': acc, 'kind': kind, 'source': 'capture' if kind == 'replace' else 'message',
            'note': cap.get('note') or '', 'rows': cap.get('rows'), 'trades': cap.get('trades')}
    if cap.get('cash') is not None:
        body['cash'] = cap['cash']
    op = book.check_post(json.dumps(body, ensure_ascii=False))
    hp = os.path.join(db, 'holdings.json')
    hold = book._load(hp, book._empty_book()['holdings'])
    ch, warn, fp0, fp1 = book.apply_op(hold, op, when)
    with open(hp, 'w', encoding='utf-8') as f:
        json.dump(hold, f, ensure_ascii=False, indent=1)
    with open(os.path.join(db, 'changes.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps(ch, ensure_ascii=False) + '\n')
    return ch, warn, fp0 != fp1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('qa', 'capture'))
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--file', required=True)
    a = ap.parse_args()
    with open(a.file, encoding='utf-8') as f:
        rec = json.load(f)
    L = os.path.realpath(a.ledger)
    if a.cmd == 'qa':
        print('질문 기록', qa(L, rec))
    else:
        ch, warn, moved = capture(L, rec)
        print(f"계좌 반영 — 바뀐 종목 {len(ch['diff'])}개, 보유 지문 {'바뀜' if moved else '같음'}")
        for w in warn:
            print('경고:', w.split(':')[-1].strip())


if __name__ == '__main__':
    main()
