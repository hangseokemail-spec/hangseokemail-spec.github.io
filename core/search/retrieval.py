"""같은 조각을 두 방식으로 찾고, 글별 최고 순위를 합친다."""
import json
import math
import re
from collections import Counter, defaultdict

from filters import select

LIMIT = 25
TOP = 5
PARTICLE = re.compile(r'(?<=[가-힣]{2})(?:에서|으로|까지|부터|보다|에게|처럼|이라|[은는이가을를의에과와도로만])$')


def terms(text):
    for word in re.findall(r'[가-힣]+|[a-z0-9]+', text.lower()):
        if '가' <= word[0] <= '힣':
            if len(word) < 2:
                continue
            word = PARTICLE.sub('', word)
            yield from word
            for i in range(len(word) - 1):
                yield word[i:i+2]
        yield word


class Corpus:
    def __init__(self, rows, db=None):
        self.docs, self.parts, self.db = {}, {}, db
        self.postings = defaultdict(list)
        lengths = []
        for i, row in enumerate(rows):
            key = row.doc, row.part
            self.docs[row.doc] = self.parts[key] = row
            if db is not None:
                continue
            counts = Counter(terms(row.text()))
            lengths.append(sum(counts.values()))
            for word, freq in counts.items():
                self.postings[word].append((i, freq))
        self.keys = list(self.parts)
        if db is None:
            self.postings[''] = lengths
        else:
            lengths = self.lookup('')
        avg = sum(lengths) / max(1, len(lengths)) or 1
        self.norm = [1.2 * (0.25 + 0.75 * n / avg) for n in lengths]

    def save_words(self, db):
        # 빈 키는 조각 길이 목록. 나머지는 낱말별 (조각 순번, 빈도) 목록.
        db.execute('CREATE TABLE IF NOT EXISTS words(word TEXT PRIMARY KEY, hits TEXT)')
        db.execute('DELETE FROM words')
        db.executemany('INSERT INTO words VALUES (?,?)',
                       ((w, json.dumps(h)) for w, h in self.postings.items()))

    def lookup(self, word):
        if self.db is None:
            return self.postings.get(word, ())
        row = self.db.execute('SELECT hits FROM words WHERE word=?', (word,)).fetchone()
        return json.loads(row[0]) if row else ()

    def scope(self, question, today=None):
        matches = select(self.docs, self.parts.values(), question, today)
        if matches is None:
            return self.docs.keys(), set()
        # 다섯 글이 안 되면 일치하는 글을 먼저 두고 나머지 자리를 연다.
        if len(matches) < TOP:
            return self.docs.keys(), matches
        return matches, set()

    def best(self, scores, preferred):
        winners = {}
        for key, score in scores:
            doc = key[0]
            if doc not in winners or score > winners[doc][0]:
                winners[doc] = (score, key)
        order = sorted(winners, key=lambda d: (d in preferred, winners[d][0], d), reverse=True)
        return [self.parts[winners[d][1]] for d in order[:LIMIT]]

    def bm25(self, question, allowed, preferred):
        scores = defaultdict(float)
        for word in sorted(set(terms(question))):
            hits = self.lookup(word)
            idf = math.log((len(self.parts) + 1) / (len(hits) + 0.5))
            if len(word) == 1:
                idf *= 0.5
            for i, freq in hits:
                key = self.keys[i]
                if key[0] in allowed:
                    scores[key] += idf * freq * 2.2 / (freq + self.norm[i])
        # '지난 분기'처럼 본문에 물음의 낱말이 없어도 일치한 메타데이터는 남긴다.
        for doc in (allowed if len(allowed) < len(self.docs) else preferred):
            scores.setdefault((doc, 0), 0)
        return self.best(scores.items(), preferred)

    def nearest(self, db, query, allowed, preferred):
        def scores():
            for doc, part, blob in db.execute('SELECT doc,part,vec FROM pieces'):
                if doc in allowed:
                    v = memoryview(blob).cast('f')
                    if len(v) != len(query):
                        raise ValueError('색인과 물음의 벡터 길이가 다름')
                    yield (doc, part), sum(a*b for a, b in zip(query, v))
        return self.best(scores(), preferred)


def merge(semantic, lexical):
    # Reciprocal Rank Fusion. 같은 글은 더 높은 쪽의 조각으로 대표한다.
    scores, rows = Counter(), {}
    for hits in (semantic, lexical):
        for rank, row in enumerate(hits, 1):
            scores[row.doc] += 1 / (20 + rank)
            if row.doc not in rows or rank < rows[row.doc][0]:
                rows[row.doc] = (rank, row)
    return [rows[d][1] for d, _ in scores.most_common()]


def excerpts(question, candidates):
    """전체 후보에 글자 예산을 나눈다. 물음 낱말이 많이 겹치는 대목을 우선한다."""
    words = {w for w in terms(question) if len(w) > 1}
    width = min(155, 2400 // len(candidates))
    result = []
    for n, row in enumerate(candidates, 1):
        title = row.title.removesuffix(' 어닝콜')[:min(width // 2, 36)]
        size = width - len(title)
        body = ' '.join(row.body.split())
        windows = [body[i:i+size] for i in range(0, max(1, len(body)-size), size // 2)]
        windows.append(body[-size:])
        quote = max(windows, key=lambda s: len(words.intersection(terms(s))))
        result.append([n, row.day[2:], title, quote])
    return result
