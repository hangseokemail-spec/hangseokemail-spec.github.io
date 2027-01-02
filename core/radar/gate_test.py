#!/usr/bin/env python3
"""금융 앱 로그인 문 시험(2027-01-01): 비밀번호를 바꾸면 모든 기기가 끊기는가, 틀린 시도를 주소를 꾸며 피할 수 없는가, 쓰던 기기는 막히지 않는가."""
import http.client, importlib.util as u, json, os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sp = u.spec_from_file_location('qa_api', os.path.join(HERE, 'qa_api.py')); m = u.module_from_spec(sp); sys.modules['qa_api'] = m; sp.loader.exec_module(m)
D, PORT, bad = tempfile.mkdtemp(), 18831, []
S = os.path.join(D, 'state'); os.makedirs(S)
m.GATE_DIR = D
m.research_opens = lambda pw, ip: 'unknown'
open(os.path.join(S, 'cookie_secret'), 'w').write('a' * 64)   # 이번 판 앞의 서명 값
g = m.Gate(S)


def ok(name, v):
    print('통과' if v else '실패', name); v or bad.append(name)


def post(p, body, ip='', via='', ck=''):
    h = {'content-type': 'application/json', **({'X-Radar-Client-IP': ip} if ip else {}), **({'X-Forwarded-For': via} if via else {}), **({'Cookie': ck} if ck else {})}
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=20); c.request('POST', p, json.dumps(body), h); r = c.getresponse(); r.read()
    return r.status, (r.getheader('Set-Cookie') or '').split(';')[0]


CF, login = '172.70.1.1', '/api/radar/login'
old = f'{int(time.time()) + 9999}'; old = f"radar_auth={old}.{g._sig(old, '', b'a' * 64)}"   # 이번 판 앞에 받은 쿠키
ok('비밀번호 자료를 한 번도 못 읽었으면 아무도 안 열림', g.pw_ver() is None and not g.ok(old) and not g.ok('radar_auth=' + g.make('')))
ok('서명 값을 한 번만 바꿈(옛 판으로 되돌려도 옛 쿠키는 안 열림)', g.secret != b'a' * 64 and m.Gate(S).secret == g.secret and g.old == b'a' * 64)
g.set_pw('1234')   # 지금 쓰는 짧은 비밀번호
threading.Thread(target=m.serve, args=(m.Store(D, S, 1, False), PORT, '', g), daemon=True).start(); time.sleep(1)
st, ck = post(login, {'pw': '1234'}, '1.1.1.1', CF)
ok('짧은 옛 비밀번호로도 들어감', st == 200 and g.ok(ck))
ok('옛 쿠키는 안 열리고, 쓰던 기기로는 알아봄', not g.ok(old) and g.known(old))
ok('꾸민 쿠키는 쓰던 기기가 아님', not g.known(old[:-1] + ('0' if old[-1] != '0' else '1')) and not g.known('radar_auth=9999999999.é'))
ok('뒤쪽 표시만 떼어 붙여서는 안 열림', not g.ok('radar_auth=' + '.'.join(ck.split('=')[1].split('.')[i] for i in (0, 2))))
ok('새 비밀번호는 8자부터', post('/api/radar/passwd', {'pw': '5678'}, '1.1.1.1', CF, ck)[0] == 400 and g.check_pw('1234'))
st, ck2 = post('/api/radar/passwd', {'pw': 'longer-pass'}, '1.1.1.1', CF, ck)
ok('바꾸면 앞 기기는 끊기고 바꾼 기기는 열림', st == 200 and not g.ok(ck) and g.ok(ck2) and g.known(ck))


def get(p, ck=''):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=20); c.request('GET', p, headers={'Cookie': ck} if ck else {}); r = c.getresponse(); return r.status, r.read()


os.makedirs(os.path.join(D, 'tech')); json.dump({'rows': [[1]], 'mark': 7}, open(os.path.join(D, 'tech', 'screen.json'), 'w')); json.dump({'sets': [1]}, open(os.path.join(D, 'tech', 'screen_sets.json'), 'w'))
st, b = get('/api/radar/screen', ck2); ok('고르기 표는 연 기기에만(1/1 17:01)', get('/api/radar/screen')[0] == 401 and get('/api/radar/screen', ck)[0] == 401 and st == 200 and json.loads(b)['d']['mark'] == 7 and json.loads(b)['s']['sets'])
none = get('/api/radar/soje?app=tech&t=NVDA', ck2); os.makedirs(os.path.join(D, 'daily')); json.dump({'by': {'tech': {'BRK-B': [{'h': '가'}], 'NVDA': [{'h': '나'}]}}, 'cut': ['비밀']}, open(os.path.join(D, 'daily', 'soje.json'), 'w'))
Q = lambda s, c=ck2: get('/api/radar/soje' + s, c); I = lambda s: json.loads(Q(s)[1])['items']
ok('모은 소재는 연 기기에만, 물은 앱과 회사 것만', Q('?app=tech&t=NVDA', '')[0] == Q('?app=tech&t=NVDA', ck)[0] == 401 and none[0] == 200 and json.loads(none[1])['items'] == [] and I('?app=tech&t=brk.b') == [{'h': '가'}] and I('?app=radar&t=NVDA') == I('?app=cut&t=NVDA') == I('') == [] and '비밀' not in Q('?app=tech&t=NVDA')[1].decode())
os.makedirs(os.path.join(D, 'lab')); lab = lambda *o: json.dump({'issues': [{'no': n, 'label': f'{n}호', 'date': d[:10], 'open': d, 'h': ['제목']} for n, d in o]}, open(os.path.join(D, 'lab', 'issues.json'), 'w'))
[json.dump(f'<b>{n}호</b>', open(os.path.join(D, 'lab', f'{n}.json'), 'w')) for n in (1, 2, 3)]; L = '/api/radar/lab'; J = lambda p: (lambda r: (r[0], json.loads(r[1])))(get(p, ck2))
lab((1, '2099-01-03T08:00:00+09:00')); soon = J(L); shut = J(L + '/1'); lab((1, '2026-01-03T08:00:00+09:00'), (2, '2026-01-10T08:00:00+09:00'), (3, '2099-01-17T08:00:00+09:00'), (4, '2026-01-24T8:00')); a = J(L); b = J(L + '/1'); z = J(L + '/3')
ok('잡지는 연 기기에만, 여는 때가 지난 호만, 지난 호도', get(L)[0] == get(L + '/1')[0] == get(L, ck)[0] == 401 and soon[1]['soon'][:4] == '2099' and 'html' not in soon[1] and a[1]['no'] == 2 and a[1]['html'] == '<b>2호</b>'
   and [x['no'] for x in a[1]['issues']] == [2, 1] and b[1]['html'] == '<b>1호</b>' and z[0] == shut[0] == J(L + '/4')[0] == 404 and get(L + '/x', ck2)[0] != 200)
G = os.path.join(D, 'radar', 'gate.json'); os.rename(G, G + '.x'); ok('파일이 잠깐 없어도 그대로', g.ok(ck2) and not g.ok(ck) and not g.ok(old)); os.rename(G + '.x', G)
ip = lambda said, via, peer='127.0.0.1': m.client_ip({'X-Radar-Client-IP': said, 'X-Forwarded-For': via}, peer)
ok('주소: Cloudflare만 믿음', ip('1.1.1.1', CF) == '1.1.1.1' and ip('1.1.1.1', '8.8.8.8') == '8.8.8.8' and ip('1.1.1.1', '') == '1.1.1.1' and ip('1.1.1.1', '', '9.9.9.9') == '9.9.9.9'
   and ip('2001:db8::1', CF) == ip('2001:db8::2', CF) and ip('헛것', CF) == CF)
r = [post(login, {'pw': 'x'}, f'2.2.2.{i}', '8.8.8.8')[0] for i in range(7)]
ok('주소를 꾸며도 다섯 번에서 막힘', r == [401] * 5 + [429] * 2)
ok('다른 사람은 그대로 들어감', post(login, {'pw': 'longer-pass'}, '3.3.3.3', CF)[0] == 200)
g2 = m.Gate(S); ok('다시 켜져도 막힌 채', g2.blocked('8.8.8.8') and g2.ok(ck2))
t0 = time.time(); g.fails = {'a': [t0 - 700] * 5}; a = g.blocked('a'); g.fails = {'a': [t0 - 700] * 10}; b = g.blocked('a'); g.fails = {'a': [t0 - 90000] * 50}
ok('더 틀리면 더 오래, 하루 지나면 잊음', not a and b and not g.blocked('a'))
g.fails = {f'n{i}': [t0] for i in range(30)}
g.fails['4.4.4.4'] = [t0] * 5
ok('모두 막혀도, 같은 집 사람이 틀려도 쓰던 기기는 들어감', post(login, {'pw': 'longer-pass'}, '4.4.4.4', CF)[0] == 429 and post(login, {'pw': 'longer-pass'}, '4.4.4.4', CF, old)[0] == 200)
w = g.blocked('4.4.4.4'); ok('남은 시간을 알려 줌', 590 < w <= 600 and '10분' in m.wait_msg(w) and '2시간' in m.wait_msg(7200))
g.fails = {g.known(old): [t0] * 5}
ok('쓰던 기기도 다섯 번 틀리면 막힘', post(login, {'pw': 'x'}, '5.5.5.5', CF, old)[0] == 429)
g.fails = {'6.6.6.6': [t0] * 3}
ok('비밀번호를 바꾸면 틀린 횟수를 지움', post('/api/radar/passwd', {'pw': 'another-pass', 'cur': 'longer-pass'}, '6.6.6.6', CF)[0] == 200 and not g.fails)
g.fails = {}; R = []
T = [threading.Thread(target=lambda: R.append(post(login, {'pw': 'x'}, '7.7.7.7', CF)[0])) for _ in range(20)]
[x.start() for x in T]; [x.join() for x in T]
ok('한꺼번에 몰려와도 다섯 번까지', R.count(401) == 5 and R.count(429) == 15)
v = g.pw_ver(); g.set_pw('other-pass-1'); ok('확인하는 사이 바뀌면 그 쿠키는 안 열림', not g.ok('radar_auth=' + g.make(v)) and g.ok('radar_auth=' + g.make(g.pw_ver())))
print('실패 ' + ', '.join(bad) if bad else '모두 통과'); sys.exit(bool(bad))
