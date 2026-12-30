#!/usr/bin/env python3
"""석스 지식 검색. 키 없이 서버 안 AI 통로에만 부탁한다."""
import argparse
import math
import os
import sqlite3
from pathlib import Path
from time import perf_counter

import gateway
from filters import CORE, matches, read
from measure import QUESTIONS, Result, evaluate
from retrieval import TOP, Corpus, merge
from sources import Piece, pieces

BATCH = 32
VERSION = 2
COLUMNS = ','.join(Piece._fields)


def rows(db):
    # 낱말 색인의 조각 순번을 쓸 때와 읽을 때 같게 유지한다.
    return (Piece(*r) for r in db.execute(f'SELECT {COLUMNS} FROM pieces ORDER BY doc,part'))


def database(write=False):
    state = Path(os.getenv('SEARCH_STATE') or '/srv/seoks/state/search').resolve()
    if state == CORE.parent or CORE.parent in state.parents:
        raise ValueError('SEARCH_STATE는 저장소 밖 전용 폴더로 지정하세요')
    path = state / f'search-v{VERSION}.sqlite'
    if path.is_symlink():
        raise ValueError('색인 파일은 링크로 둘 수 없음')
    if not write:
        return sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) if path.exists() else None
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    state.chmod(0o700)
    path.touch(mode=0o600, exist_ok=True)
    path.chmod(0o600)
    db = sqlite3.connect(path)
    db.execute('PRAGMA secure_delete=ON')
    db.execute('''CREATE TABLE IF NOT EXISTS pieces(
        doc TEXT, part INTEGER, day TEXT, title TEXT, source TEXT, tickers TEXT,
        quarter TEXT, heading TEXT, body TEXT, vec BLOB, PRIMARY KEY(doc, part))''')
    return db


def save(db, batch):
    vectors = gateway.embed([row.text() for row in batch])
    with db:
        db.executemany('INSERT OR REPLACE INTO pieces VALUES (?,?,?,?,?,?,?,?,?,?)',
                       [(*row, v.tobytes()) for row, v in zip(batch, vectors)])
    batch.clear()


def index(db, ledger, dry):
    old = {(r.doc, r.part): r for r in rows(db)} if db else {}
    rejected, batch = set(), []
    docs = total = changed = tokens = 0
    for row in pieces(ledger, rejected):
        docs += row.part == 0
        total += 1
        if old.pop((row.doc, row.part), None) == row:
            continue
        changed += 1
        tokens += math.ceil(sum(1 if c.isascii() else 4 for c in row.text()) / 4)
        if not dry:
            if changed == 1:
                db.execute('PRAGMA user_version=0')
            batch.append(row)
            if len(batch) == BATCH:
                save(db, batch)
    if not dry:
        if batch:
            save(db, batch)
        with db:
            db.executemany('DELETE FROM pieces WHERE doc=? AND part=?', old.keys())
            if changed or old or db.execute('PRAGMA user_version').fetchone()[0] != VERSION:
                Corpus(rows(db)).save_words(db)
            db.execute(f'PRAGMA user_version={VERSION}')
    print(f'글 {docs}개, 조각 {total}개 (새로 만들거나 바꿈 {changed}, 삭제 {len(old)}), 검사 탈락 {len(rejected)}장')
    print(f'{"예행 " if dry else ""}입력 어림 {tokens:,}토큰, {tokens * gateway.PRICES[gateway.MODEL]["in"] / 1e6:.8f}달러')
    lost = rejected.intersection(doc for answers in read(QUESTIONS).values() for doc in answers)
    if lost:
        print('주의: 자기 검사에서 빠진 정답 글 ' + ', '.join(sorted(lost)))


def find(db, corpus, question, today=None, *, pick=False):
    start = perf_counter()
    hints = matches(corpus.docs, question, today)
    prepared = perf_counter()
    lexical = corpus.bm25(question, hints)
    words = perf_counter()
    results = {'낱말': Result(lexical, words-start, gateway.Usage())}
    if db is None:
        return results
    usage = gateway.Usage()
    try:
        query = gateway.embed([question], usage)[0]
    except gateway.ERRORS:
        print('뜻 찾기 실패로 낱말 순위만 표시합니다.')
        return results
    semantic = corpus.nearest(db, query, hints)
    results['뜻'] = Result(semantic, perf_counter()-words + prepared-start, usage)
    candidates = merge(semantic, lexical)
    results['섞기'] = Result(candidates, perf_counter()-start, usage)
    if not pick:
        return results
    total = gateway.Usage(usage.tokens, usage.usd, usage.unknown)
    try:
        chosen = gateway.choose(question, candidates, total)
        fallback = False
    except gateway.ERRORS:
        chosen, fallback = candidates[:TOP], True
        total.unknown = total.tokens == usage.tokens or total.unknown
        print('고르기 실패로 뜻과 낱말을 섞은 순위를 표시합니다.')
    results['고르기'] = Result(chosen, perf_counter()-start, total, fallback)
    return results


def ask(db, corpus, question, pick=False):
    results = find(db, corpus, question, pick=pick)
    best = results.get('고르기') or results.get('섞기') or results['낱말']
    for n, row in enumerate(best.rows[:TOP], 1):
        print(f'{n}. {row.day} · {row.title}  [{row.doc}]\n{row.source}\n{row.body}\n')


def main():
    os.umask(0o077)
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)
    ix = sub.add_parser('index')
    ix.add_argument('--ledger', type=Path, required=True)
    ix.add_argument('--dry-run', action='store_true')
    query = sub.add_parser('ask')
    query.add_argument('question')
    ev = sub.add_parser('eval')
    ev.add_argument('--questions', type=Path, default=QUESTIONS)
    mode = ev.add_mutually_exclusive_group()
    mode.add_argument('--words-ledger', type=Path, help='색인과 통로 없이 장부에서 낱말만 재기')
    for parser in (query, mode):
        parser.add_argument('--pick', action='store_true', help='섞은 후보에서 아스트라로 5편 고르기')
    a = ap.parse_args()
    if a.cmd == 'eval' and a.words_ledger:
        corpus = Corpus(pieces(a.words_ledger, set()))
        return evaluate(a.questions, corpus, find, None)
    db = database(a.cmd == 'index' and not a.dry_run)
    try:
        if a.cmd == 'index':
            return index(db, a.ledger, a.dry_run)
        if db is None or db.execute('PRAGMA user_version').fetchone()[0] != VERSION:
            raise ValueError('먼저 index로 색인을 끝까지 만드세요')
        corpus = Corpus(rows(db), db)
        if not corpus.docs:
            raise ValueError('빈 색인입니다')
        if a.cmd == 'ask':
            ask(db, corpus, a.question, a.pick)
        else:
            evaluate(a.questions, corpus, find, db, a.pick)
    finally:
        if db is not None:
            db.close()


if __name__ == '__main__':
    try:
        main()
    except (*gateway.ERRORS, sqlite3.Error) as e:
        raise SystemExit(str(e))
