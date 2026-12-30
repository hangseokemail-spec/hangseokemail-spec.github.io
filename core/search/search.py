#!/usr/bin/env python3
"""석스 지식 검색. 키 없이 서버 안 AI 통로에만 부탁한다."""
import argparse
import heapq
import http.client
import json
import math
import os
import sqlite3
from array import array
from contextlib import closing
from pathlib import Path

from sources import CORE, chunks, documents

MODEL = 'text-embedding-3-small'
PORT = 8860
BATCH = 32


def embed(texts):
    body = json.dumps({'model': MODEL, 'input': texts}, ensure_ascii=False).encode()
    with closing(http.client.HTTPConnection('127.0.0.1', PORT, timeout=310)) as conn:
        conn.request('POST', '/openai/v1/embeddings', body,
                     {'content-type': 'application/json', 'x-seoks-app': 'search'})
        r = conn.getresponse()
        if r.status != 200:
            raise ValueError(f'AI 통로 오류 {r.status}')
        rows = sorted(json.load(r)['data'], key=lambda x: x['index'])
    if [row['index'] for row in rows] != list(range(len(texts))):
        raise ValueError('벡터 순서나 개수가 맞지 않음')
    vectors = []
    for row in rows:
        v = row['embedding']
        norm = math.sqrt(sum(x*x for x in v))
        if not norm or not math.isfinite(norm) or (vectors and len(v) != len(vectors[0])):
            raise ValueError('벡터 길이나 값이 맞지 않음')
        vectors.append(array('f', (x / norm for x in v)))
    return vectors


def database(write=False):
    state = Path(os.getenv('SEARCH_STATE') or '/srv/seoks/state/search').resolve()
    if state == CORE.parent or CORE.parent in state.parents:
        raise ValueError('SEARCH_STATE는 저장소 밖 전용 폴더로 지정하세요')
    path = state / 'search.sqlite'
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
        doc TEXT, part INTEGER, day TEXT, title TEXT, source TEXT, body TEXT, vec BLOB,
        PRIMARY KEY(doc, part))''')
    return db


def save(db, batch):
    vectors = embed([text for row, text in batch])
    with db:
        db.executemany('INSERT OR REPLACE INTO pieces VALUES (?,?,?,?,?,?,?)',
                       [(*row, v.tobytes()) for (row, text), v in zip(batch, vectors)])
    batch.clear()


def index(db, ledger, dry):
    old = set(db.execute('SELECT doc, part FROM pieces')) if db is not None else set()
    batch = []
    docs = total = changed = tokens = 0
    for doc, day, title, source, body in documents(ledger):
        docs += 1
        for part, piece in enumerate(chunks(body)):
            total += 1
            row = (doc, part, day, title, source, piece)
            if (doc, part) in old:
                old.remove((doc, part))
                if db.execute('''SELECT 1 FROM pieces WHERE doc=? AND part=? AND day=?
                                 AND title=? AND source=? AND body=?''', row).fetchone():
                    continue
            changed += 1
            text = f'{day} {title}\n{piece}'
            # 한글 등은 한 글자에 한 토큰, 영문·공백 등은 네 글자에 한 토큰으로 어림
            tokens += math.ceil(sum(1 if c.isascii() else 4 for c in text) / 4)
            if not dry:
                batch.append((row, text))
                if len(batch) == BATCH:
                    save(db, batch)
    if not dry:
        if batch:
            save(db, batch)
        with db:
            db.executemany('DELETE FROM pieces WHERE doc=? AND part=?', old)
    print(f'글 {docs}개, 조각 {total}개 (새로 만들거나 바꿈 {changed}, 삭제 {len(old)})')
    print(f'{"예행 " if dry else ""}입력 어림 {tokens:,}토큰, {tokens * 0.02 / 1e6:.8f}달러')


def nearest(db, query):
    def scores():
        for doc, part, blob in db.execute('SELECT doc, part, vec FROM pieces'):
            v = memoryview(blob).cast('f')
            if len(v) != len(query):
                raise ValueError('색인과 물음의 벡터 길이가 다름')
            yield sum(a*b for a, b in zip(query, v)), doc, part

    return heapq.nlargest(5, scores())


def ask(db, question):
    for n, (_, doc, part) in enumerate(nearest(db, embed([question])[0]), 1):
        day, title, source, body = db.execute(
            'SELECT day,title,source,body FROM pieces WHERE doc=? AND part=?', (doc, part)).fetchone()
        print(f'{n}. {day} · {title}  [{doc}]\n{source}\n{body}\n')


def main():
    os.umask(0o077)
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)
    ix = sub.add_parser('index')
    ix.add_argument('--ledger', type=Path, required=True)
    ix.add_argument('--dry-run', action='store_true')
    sub.add_parser('ask').add_argument('question')
    sub.add_parser('eval')
    a = ap.parse_args()
    db = database(a.cmd == 'index' and not a.dry_run)
    try:
        if a.cmd == 'index':
            index(db, a.ledger, a.dry_run)
        elif db is None or not db.execute('SELECT 1 FROM pieces LIMIT 1').fetchone():
            raise ValueError('먼저 index로 색인을 만드세요')
        elif a.cmd == 'ask':
            ask(db, a.question)
        else:
            from measure import evaluate
            evaluate(db, embed, nearest)
    finally:
        if db is not None:
            db.close()


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, sqlite3.Error, http.client.HTTPException) as e:
        raise SystemExit(str(e))
