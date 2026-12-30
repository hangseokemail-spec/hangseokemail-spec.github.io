"""같은 조각 다섯 개 안에 정답 글이 하나라도 있으면 한 번 맞음."""
import heapq
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from sources import read

QUESTIONS = Path(__file__).with_name('questions.json')


def terms(text):
    for word in re.findall(r'[가-힣]+|[a-z0-9]+', text.lower()):
        if '가' <= word[0] <= '힣':
            for i in range(len(word) - 1):
                yield word[i:i+2]
        else:
            yield word


def bm25(pieces, questions):
    # 물음에 나온 낱말의 빈도만 모은다. k1=1.2, b=0.75
    queries = [set(terms(q)) for q in questions]
    postings = {word: [] for q in queries for word in q}
    lengths = {}
    for doc, part, text in pieces:
        counts = Counter(terms(text))
        lengths[doc, part] = sum(counts.values())
        for word, freq in counts.items():
            if word in postings:
                postings[word].append(((doc, part), freq))
    n = len(lengths)
    avg = sum(lengths.values()) / n or 1
    for query in queries:
        scores = defaultdict(float)
        for word in sorted(query):
            hits = postings[word]
            idf = math.log((n + 1) / (len(hits) + 0.5))
            for key, freq in hits:
                scores[key] += idf * freq * 2.2 / (freq + 1.2 * (0.25 + 0.75 * lengths[key] / avg))
        yield heapq.nlargest(5, ((s, doc, part) for (doc, part), s in scores.items()))


def rank(results, answers):
    return next((i for i, (_, doc, _) in enumerate(results, 1) if doc in answers), None)


def evaluate(db, embed, nearest):
    qa = read(QUESTIONS)
    ids = {doc for doc, in db.execute('SELECT DISTINCT doc FROM pieces')}
    missing = {doc for answers in qa.values() for doc in answers} - ids
    if missing:
        raise ValueError('색인에 없는 정답 글 ' + ', '.join(sorted(missing)))
    rows = db.execute('SELECT doc,part,day,title,body FROM pieces')
    words = bm25(((d, p, f'{day} {t}\n{b}') for d, p, day, t, b in rows), qa)
    semantic = lexical = 0
    print('순위   뜻  낱말   물음')
    for (q, answers), vector, matches in zip(qa.items(), embed(list(qa)), words):
        a = rank(nearest(db, vector), answers)
        b = rank(matches, answers)
        semantic += bool(a)
        lexical += bool(b)
        print(f"      {a or '-'}    {b or '-'}    {q}")
    print(f'상위 5개 적중  뜻 {semantic}/{len(qa)}, BM25 {lexical}/{len(qa)}')
    print('24개 기준 통과' if semantic >= 24 else '24개 기준 미달')
    print('낱말보다 나아짐' if semantic > lexical else '낱말보다 나아지지 않음')
