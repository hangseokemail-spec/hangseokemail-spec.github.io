"""토스·한투 수집기가 같이 쓰는 파일 쓰기(서버 공유 폴더 + 비공개 원장)와 사용량 장부."""
import datetime as dt, json, os
from zoneinfo import ZoneInfo

KST = ZoneInfo('Asia/Seoul')


def now():
    return dt.datetime.now(KST)


class Out:
    def __init__(self, a, src='toss'):
        self.src = src
        self.share = a.share
        self.ledger = a.ledger
        self.written = []
        self.failed = []

    def put(self, kind, date, data, n=None, failed=(), history=True, ledger=True):
        doc = {'source': self.src, 'kind': kind, 'asof_kst': now().strftime('%Y-%m-%dT%H:%M:%S+09:00'),
               'date': date, 'n': n if n is not None else (len(data) if hasattr(data, '__len__') else None),
               'failed': list(failed), 'data': data}
        targets = [os.path.join(self.share, 'latest')]
        if self.ledger and ledger:
            targets.append(os.path.join(self.ledger, 'snap', self.src, 'latest'))
            if history and date:
                targets.append(os.path.join(self.ledger, 'snap', self.src, date))
        for d in targets:
            os.makedirs(d, exist_ok=True)
            tmp = os.path.join(d, f'.{kind}.tmp')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
            os.replace(tmp, os.path.join(d, kind + '.json'))
        self.written.append(kind)
        self.failed += [f'{kind}:{x}' for x in failed][:20]
        meta_p = os.path.join(self.share, 'latest', '_meta.json')
        try:
            meta = json.load(open(meta_p))
        except (OSError, ValueError):
            meta = {}
        meta[kind] = {'asof_kst': doc['asof_kst'], 'date': date, 'n': doc['n'], 'failed': len(doc['failed'])}
        for d in targets[:2]:
            with open(os.path.join(d, '_meta.json'), 'w', encoding='utf-8') as f:
                json.dump(meta, f, ensure_ascii=False, indent=1, sort_keys=True)


def api_log(o, calls, errors, job, api, sec, note):
    if not o.ledger:
        return
    p = os.path.join(o.ledger, 'data', 'ops', 'api_log.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'ts': now().strftime('%Y-%m-%dT%H:%M:%S+09:00'), 'app': 'core', 'job': job,
                            'api': api, 'units': sum(calls.values()), 'by_group': calls,
                            'errors': errors, 'sec': round(sec, 1), 'note': note}, ensure_ascii=False) + '\n')
