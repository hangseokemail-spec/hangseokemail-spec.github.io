"""텔레그램 보내기 중계(서버 작업 notify-relay). core/notify/out/<이름>.md 한 장을 올리면 서버가 gate.py에 넘긴다.
글의 꼴과 나가는 세 종류는 gate.py 머리. 결과는 sent.json. 밤에도 미루지 않는다(12/31 석스님 "바로바로 알려줘야지")."""
import glob, json, os, sys, re, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
SENT = os.path.join(HERE, 'sent.json')


def now_kst():
    return dt.datetime.now(KST)


def _mask(t):
    """오류 끝 줄만 남기되 키처럼 보이는 것(봇 토큰 꼴·긴 글자열)은 가린다."""
    t = re.sub(r'\d{6,}:[A-Za-z0-9_-]{20,}', '[가림]', t or '')
    t = re.sub(r'[A-Za-z0-9_\-]{32,}', '[가림]', t)
    return ' / '.join(l.strip() for l in t.strip().splitlines()[-3:])[:300]


def send(text, name=''):
    """12/31부터 모든 글은 gate.py를 거친다. '종류: 승인·추천·고장'과 칸이 갖춰진 글만 텔레그램으로, 나머지는 상황실에만."""
    import gate
    return gate.deliver(text, name)


send_direct = send   # 옛 이름. 문을 비켜 가는 길은 없음


def fallback_letter(name, res, text):
    """세 번 다 실패하면 hq 편지(급함: 즉시) 한 장 — 신호 수신기가 앱 알림 한 줄로 대신 전한다(12/7)."""
    root = os.path.abspath(os.path.join(HERE, '..', '..'))
    d = os.path.join(root, 'core', 'signal', 'hq', 'inbox')
    if not os.path.isdir(d):
        return
    now = dt.datetime.now(KST)
    open(os.path.join(d, f"{now:%Y%m%d-%H%M}-텔레그램실패-{os.path.splitext(name)[0][-20:]}.md"), 'w', encoding='utf-8').write(
        f"# 텔레그램 중계 실패 — 앱 알림으로 대신\n\n- 보낸 곳: 서버 notify-relay\n- 받는 곳: hq\n- 급함: 즉시\n"
        f"- 할 일: 아래 본문 첫 줄을 PushNotification 한 줄(200자 안)로 선생님께 보내고 끝. 텔레그램 길 고치기는 core/notify/README.md.\n"
        f"- 읽을 파일: core/notify/out/{name}, core/notify/sent.json\n- 마감: 없음\n- 회신 받을 곳: core/orders/replies/\n\n"
        f"텔레그램 결과: {str(res)[:300]}\n\n---\n{text[:1500]}\n")


def check():
    """보내지 않고 길만 본다(--check)."""
    st = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'token': bool(os.environ.get('TELEGRAM_BOT_TOKEN')), 'chat': bool(os.environ.get('TELEGRAM_CHAT_ID'))}
    json.dump(st, open(os.path.join(HERE, 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(st)


def main():
    if '--check' in sys.argv:
        return check()
    sent = json.load(open(SENT, encoding='utf-8')) if os.path.exists(SENT) else {}
    for p in sorted(glob.glob(os.path.join(HERE, 'out', '*.md'))):
        k = os.path.basename(p)
        if str(sent.get(k, {}).get('result') or '').startswith('ok'):   # 'ok (직접)'도 성공 — 같은 글을 세 번 보내던 것(12/22)
            continue
        if sent.get(k, {}).get('tries', 0) >= 3:
            continue
        text = open(p, encoding='utf-8').read().strip()
        res = send(text, k[:-3])
        res = 'ok (이미 보냄)' if res.startswith('이미') else res
        sent[k] = {'result': res, 'at': dt.datetime.now(KST).isoformat(timespec='seconds'),
                   'tries': sent.get(k, {}).get('tries', 0) + 1}
        print(k, res[:200])
        if not res.startswith('ok') and sent[k]['tries'] >= 3:
            fallback_letter(k, res, text)
    json.dump(sent, open(SENT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    left = [k for k, v in sent.items() if not str(v.get('result') or '').startswith('ok') and v.get('tries', 0) < 3]
    if left:   # 못 보낸 글이 남음 — 실행기가 실패로 보고 다시 돌게(12/22 포트 v2 검증 5)
        print('못 보낸 글', len(left), left[:5])
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
