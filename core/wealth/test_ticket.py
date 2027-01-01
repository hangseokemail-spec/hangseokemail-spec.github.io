"""시험용 로그인 쿠키. 가짜 자료 폴더에 가짜 비밀번호 기록을 놓고, 켜 둔 시험 서버가 만들 것과 같은 쿠키를 만든다(실제 값 아님)."""
import hashlib, hmac, json, os, time


def ticket(D, st):
    p = os.path.join(D, 'radar', 'gate.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    salt = '00' * 16
    h = hashlib.pbkdf2_hmac('sha256', b'test-password', bytes.fromhex(salt), 1000).hex()
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({'algo': 'pbkdf2_sha256', 'iter': 1000, 'salt': salt, 'hash': h}, f)
    with open(os.path.join(st, 'cookie_secret')) as f:
        key = f.read().strip().encode()
    exp, ver = str(int(time.time()) + 3600), hashlib.sha256(f'{salt}.{h}'.encode()).hexdigest()[:16]
    return f'{exp}.' + hmac.new(key, f'{exp}.{ver}'.encode(), hashlib.sha256).hexdigest()
