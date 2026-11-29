"""core/orders/*.md가 바뀌었는지 보고 index.json의 hash·pending을 맞춘다(토큰 0).
실행기가 일을 끝내면 done_hash를 hash로 맞추고, 그러면 pending이 꺼진다."""
import json, os, hashlib, re, datetime as dt
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'orders')
idx_p = os.path.join(D, 'index.json')
idx = json.load(open(idx_p)) if os.path.exists(idx_p) else {}
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%Y-%m-%d %H:%M KST')
changed = []
for f in sorted(os.listdir(D)):
    if not f.endswith('.md') or f == 'README.md':
        continue
    app = f[:-3]
    txt = open(os.path.join(D, f), encoding='utf-8').read()
    h = hashlib.sha256(txt.encode()).hexdigest()[:12]
    new = [m.group(1) for m in re.finditer(r'^## (O-[\w-]+).*\[상태: 새로(?:\]| —| -)', txt, re.M)]
    e = idx.get(app, {})
    if e.get('hash') != h:
        e['hash'] = h; e['updated'] = now
    e['open'] = new
    e['pending'] = bool(new) and e.get('done_hash') != h
    idx[app] = e
    if e['pending']:
        changed.append(app)
json.dump(idx, open(idx_p, 'w'), ensure_ascii=False, indent=1)
print('pending:', ' '.join(changed) or '없음')
gh = os.environ.get('GITHUB_OUTPUT')
if gh:
    open(gh, 'a').write(f"pending={' '.join(changed)}\n")
