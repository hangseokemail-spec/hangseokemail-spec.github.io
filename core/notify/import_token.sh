#!/bin/bash
# 텔레그램 봇 값을 실행기 비밀값 파일로 옮기는 한 번짜리 도우미(2026-12-07 지휘 본부).
# 석스님이 서버 터미널에서 한 번: sudo bash /srv/seoks/hub/core/notify/import_token.sh
# - 봇 쪽 .env(/home/seoks-agent/.claude/channels/telegram/.env)의 TELEGRAM_BOT_TOKEN과
#   받는 사람(access.json allowFrom 첫 번째, 없으면 .env의 CHAT_ID 꼴 줄)을 /etc/seoks/secrets.env에
#   TELEGRAM_BOT_TOKEN·TELEGRAM_CHAT_ID로 넣는다(있으면 바꿈). 값은 화면에 찍지 않는다(이름·길이만).
# - 그 뒤 notify-relay(core/notify/send.py)는 봇 쪽 파일 권한과 상관없이 Bot API로 직접 보낸다.
#   (봇이 .env를 다시 쓰면 setfacl이 사라져 12/2 ok → 12/7 PermissionError가 났던 것을 끊음)
# - 봇 토큰을 새로 바꾸면 이 한 줄을 다시 돌린다.
set -eu
[ "$(id -u)" = 0 ] || { echo "sudo로 돌려 주세요"; exit 1; }
D=${TG_DIR:-/home/seoks-agent/.claude/channels/telegram}
SEC=${SEOKS_SECRETS:-/etc/seoks/secrets.env}
[ -r "$D/.env" ] || { echo "봇 .env 없음: $D/.env"; exit 1; }
[ -f "$SEC" ] || { echo "비밀값 파일 없음: $SEC"; exit 1; }
python3 - "$D" "$SEC" <<'PY'
import json, os, re, sys
d, sec = sys.argv[1], sys.argv[2]
env = {}
for line in open(os.path.join(d, '.env'), encoding='utf-8'):
    m = re.match(r'\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)', line)
    if m:
        env[m.group(1)] = m.group(2).strip().strip('"\'')
tok = env.get('TELEGRAM_BOT_TOKEN') or next((v for k, v in env.items() if 'TOKEN' in k and re.match(r'^\d+:[\w-]{20,}$', v)), '')
chat = env.get('TELEGRAM_CHAT_ID') or next((v for k, v in env.items() if 'CHAT' in k and re.match(r'^-?\d+$', v)), '')
if not chat:
    try:
        a = json.load(open(os.path.join(d, 'access.json'), encoding='utf-8'))
        al = a.get('allowFrom') or a.get('allow_from') or a.get('users') or []
        if isinstance(al, dict):
            al = list(al.keys())
        chat = str(al[0]) if al else ''
    except Exception:
        chat = ''
if not tok:
    sys.exit('봇 토큰을 .env에서 못 찾음 — 서버 텔레그램 봇 설정 확인')
if not chat:
    sys.exit('받는 사람 번호를 못 찾음 — sudo seoks-secret TELEGRAM_CHAT_ID 로 직접 넣어 주세요')
lines = open(sec, encoding='utf-8').read().splitlines()
want = {'TELEGRAM_BOT_TOKEN': tok, 'TELEGRAM_CHAT_ID': chat}
out = [l for l in lines if l.split('=', 1)[0].strip() not in want]
out += [f'{k}={v}' for k, v in want.items()]
open(sec + '.tmp', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
os.chmod(sec + '.tmp', 0o600)
os.replace(sec + '.tmp', sec)
print(f'넣음: TELEGRAM_BOT_TOKEN(길이 {len(tok)}) · TELEGRAM_CHAT_ID(길이 {len(chat)})')
PY
[ -x /usr/local/sbin/seoks-fixperm ] && /usr/local/sbin/seoks-fixperm || true
echo "끝 — 다음 notify-relay부터 직접 보냄. 시험: 허브 core/notify/out/ 에 한 장 올리면 1분 안"
