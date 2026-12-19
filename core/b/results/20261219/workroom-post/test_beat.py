"""작업실 분류 전/후 표: 허브 기록(state.json 사건·live/·B 일감 제목·최근 커밋 줄)에서 조사·점검류 일이 어느 방으로 가나."""
import glob, json, os, re, subprocess, sys, importlib
HUB = sys.argv[1]; tag = sys.argv[2]
sys.path.insert(0, os.path.join(HUB, 'core/workroom'))
import order_api, build_state
ROOM = {'code': '개발실', 'research': '리서치실', 'archive': '리서치실', 'write': '개발실', 'school': '개발실', 'art': '그림방',
        'meet': '회의실', 'lead': '대장실', 'media': '음악·영상실', 'broadcast': '우편함', 'post': '우편함', 'deliver': '거실'}
texts = []
st = json.load(open(os.path.join(HUB, 'core/workroom/state.json')))
texts += [('사건', e.get('text', '')) for e in st.get('events', [])]
texts += [('계정', m.get('task', '')) for m in st.get('members', {}).values()]
for f in glob.glob(os.path.join(HUB, 'core/workroom/live/*.json')):
    texts.append(('live', json.load(open(f)).get('task', '')))
for f in glob.glob(os.path.join(HUB, 'core/b/inbox/done/*.md')) + glob.glob(os.path.join(HUB, 'core/b/inbox/*.md')):
    texts.append(('B일감', re.sub(r'^\d{8}-\d{4}-', '', os.path.basename(f))[:-3].replace('-', ' ')))
log = subprocess.run(['git', '-C', HUB, 'log', 'origin/main', '--since=5 days ago', '--format=%s'], capture_output=True, text=True).stdout.splitlines()
texts += [('커밋', s) for s in log if not re.match(r'(선점|선점 풀기|신호줄|작업실 한 줄|끝 장부|브리프 Lens|자산관리사 재료)', s)]
RES = re.compile(r'조사|검색|찾|리포트|보고서|자료 ?수집|수집|읽|확인|점검|비교|로그|살펴|조회|대조|검증|실측|진단|원인|research|search|report|\bread', re.I)
POST = re.compile(r'편지|우편|수신기|신호|전략실|일감|전달|인계|공지|답장|회신|넘김|넘겨', re.I)
def bg(t):
    return next((k for p, k in order_api.BEAT_GUESS if re.search(p, t, re.I)), 'code')
def out(name, pat):
    rows = [(s, t) for s, t in texts if t and pat.search(t)]
    c1, c2 = {}, {}
    for s, t in rows:
        r1, r2 = ROOM[bg(t)], ROOM[build_state.kind_of(t)]
        c1[r1] = c1.get(r1, 0) + 1; c2[r2] = c2.get(r2, 0) + 1
    print(f'\n### {tag} — {name} 류 {len(rows)}건이 간 방')
    print('| 방 | 보고 분류(order_api BEAT_GUESS) | 허브 분류(build_state KIND) |\n|---|---|---|')
    for r in sorted(set(c1) | set(c2), key=lambda r: -c1.get(r, 0)):
        print(f'| {r} | {c1.get(r, 0)} | {c2.get(r, 0)} |')
    return rows
r = out('조사·검색·찾기·리포트·수집·읽기·확인·점검·비교·로그', RES)
p = out('편지·신호·전달·인계·공지', POST)
if '--miss' in sys.argv:
    print('\n조사류인데 리서치실 아님(앞 25):')
    n = 0
    for s, t in r:
        k = bg(t)
        if ROOM[k] != '리서치실' and n < 25: print(' -', s, ROOM[k], '|', t[:70]); n += 1
# 고정 시험
CASES = [('작업실 우편함 방·리서치실 분류', None), ('전략실 편지 받기', '우편함'), ('B 실행기 일감 줍기', '우편함'), ('작업실 보고 공지 처리', '우편함'),
         ('신호 수신기 판정', '우편함'), ('서버 로그 읽고 원인 찾기', '리서치실'), ('배포 상태 점검', '리서치실'), ('두 종목 실적 비교', '리서치실'),
         ('자료 수집', '리서치실'), ('동료 결과 취합', '회의실'), ('버그 고치기', '개발실'), ('표지 그림 그리기', '그림방'), ('노래 만들기', '음악·영상실')]
bad = 0
for t, want in CASES:
    if want and ROOM[bg(t)] != want: bad += 1; print('  시험 어긋남:', t, '→', ROOM[bg(t)], '(바람', want + ')')
print(f'\n시험 {len([c for c in CASES if c[1]])}개 중 어긋남 {bad}')
