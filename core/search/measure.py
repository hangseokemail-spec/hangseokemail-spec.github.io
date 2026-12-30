"""한 물음의 검색 단계를 한 번씩만 실행해 상위 다섯 글과 후보 전체를 따로 잰다."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import median

from filters import read
from gateway import Usage
from retrieval import LIMIT, TOP

QUESTIONS = Path(__file__).with_name('questions.json')


@dataclass
class Result:
    rows: list
    seconds: float
    usage: Usage
    fallback: bool = False


def rank(rows, answers):
    return next((i for i, row in enumerate(rows, 1) if row.doc in answers), None)


def evaluate(path, corpus, find, db):
    qa = read(path)
    if not isinstance(qa, dict) or not qa or any(
            not isinstance(a, list) or not a or not all(isinstance(d, str) for d in a) for a in qa.values()):
        raise ValueError('물음마다 정답 글 ID 목록이 필요합니다')
    missing = {doc for answers in qa.values() for doc in answers} - corpus.docs.keys()
    if missing:
        print('주의: 색인에 없는 정답 글 ' + ', '.join(sorted(missing)))
    modes = ['낱말'] if db is None else ['뜻', '낱말', '섞기', '고르기']
    runs, hits, misses = defaultdict(list), Counter(), Counter()
    pool_hits = fallback = skipped = 0
    print('  '.join(modes) + '  후보  실패  물음')
    for q, ids in qa.items():
        answers = set(ids)
        results, allowed = find(db, corpus, q)
        ranks = []
        for name in modes:
            pos = None
            if name in results:
                r = results[name]
                runs[name].append(r)
                pos = rank(r.rows[:TOP], answers)
                hits[name] += bool(pos)
                fallback += r.fallback
            ranks.append(str(pos or '-'))
        if modes[-1] not in results:
            skipped += 1
            print('  '.join(ranks), '  -  미측정 ', q)
            continue
        pool = results['낱말' if db is None else '섞기'].rows
        position = rank(pool, answers)
        pool_hits += bool(position)
        reason = '-'
        if not pos:
            indexed = answers - missing
            if indexed and indexed.isdisjoint(allowed):
                reason = '다'
            else:
                reason = '나' if position else '가'
            misses[reason] += 1
        print('  '.join(ranks), f'  {position or "-"}  {reason} ', q)
    print('상위 5개 글 적중 · 물음당 시간과 사용량 (공통 준비 제외)')
    for name in modes:
        rows = runs[name]
        if not rows:
            print(name, '미측정')
            continue
        n = len(rows)
        times = [r.seconds for r in rows]
        tokens = sum(r.usage.tokens for r in rows)
        usd = sum(r.usage.usd for r in rows)
        unknown = sum(r.usage.unknown for r in rows)
        print(f'{name} {hits[name]}/{n}  중앙 {median(times):.3f}초  최대 {max(times):.3f}초  '
              f'평균 {tokens/n:.1f}토큰 {usd/n:.8f}달러  최대 {max(r.usage.usd for r in rows):.8f}달러  '
              f'합계 {tokens}토큰 {usd:.8f}달러'
              + (f' (사용량 누락 {unknown}건, 확인분만)' if unknown else ''))
    n = len(qa) - skipped
    print(f'후보 안 정답 {pool_hits}/{n} (방식별 최대 {LIMIT}개 글), 고르기 대체 {fallback}건, 미측정 {skipped}건')
    label = '상위 5개 밖' if db is None else '고르기 놓침'
    print(f'오답 (가) 후보에 없음 {misses["가"]}  (나) {label} {misses["나"]}  (다) 거르기로 제외 {misses["다"]}')
