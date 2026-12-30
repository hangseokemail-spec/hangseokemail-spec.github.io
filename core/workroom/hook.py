#!/usr/bin/env python3
"""작업실 자동 보고 고리(Claude Code hooks) — 세션이 잊어도 시작·진행·끝이 저절로 간다.

12/18 석스님 "보고 시스템이 누락되지 않도록 철저하게" — 사람이(Claude가) 한 줄을 잊는 길을 없앤다.
환경 설정 스크립트가 ~/.claude/settings.json에 고리 셋을 건다(core/workroom/hook_setup.sh):
  UserPromptSubmit → doing(처음이면 start)  ·  PostToolUse → 5분마다 doing(살아 있음)  ·  Stop → done
보내는 곳: POST https://seoks.app/api/workroom/beat (잠금 없음). 실패해도 세션을 막지 않는다(언제나 0으로 끝).

이름표: 환경 변수 WORKROOM_WHO(계정 A=ca, 계정 B=cb). 프로젝트 이름: WORKROOM_PROJECT →
/tmp/workroom-project(스킬 seoks-workroom-beat가 적음) → 작업 폴더의 git 저장소 이름 → '세션 <앞 4글자>'.
할 일 글: 이번 요청의 첫 줄 80자(키처럼 보이면 서버가 거절). 프롬프트 글은 잠금 뒤 화면에만, 잠금 없는 확인 길에는 안 나간다.
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

URL = os.environ.get('WORKROOM_URL', 'https://seoks.app/api/workroom/beat')
BEAT_GAP = 300   # PostToolUse 살아 있음 간격(초)


def _project(cwd, sid):
    p = os.environ.get('WORKROOM_PROJECT', '').strip()
    if p:
        return p
    try:
        p = open('/tmp/workroom-project', encoding='utf-8').read().strip()
        if p:
            return p
    except OSError:
        pass
    try:
        top = subprocess.run(['git', '-C', cwd or '.', 'rev-parse', '--show-toplevel'], capture_output=True, text=True, timeout=2).stdout.strip()
        if top:
            return os.path.basename(top)
    except Exception:  # noqa: BLE001
        pass
    return '세션 ' + (sid or '----')[:4]


SPOOL = '/tmp/workroom-retry.jsonl'


def _model(h):
    """이 세션이 쓰는 모델(작업실 이름표 '오퍼스 A1'용) — 환경 값, 없으면 대화 기록 끝의 model 칸."""
    m = os.environ.get('ANTHROPIC_MODEL') or os.environ.get('CLAUDE_MODEL') or ''
    if m:
        return m
    tp = h.get('transcript_path') or ''
    try:
        with open(tp, 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 200000))
            tail = f.read().decode('utf-8', 'ignore')
        import re
        ms = re.findall(r'"model"\s*:\s*"(claude-[a-z0-9.-]+)"', tail)
        return ms[-1] if ms else ''
    except Exception:  # noqa: BLE001
        return ''


def _post1(body):
    """0=보냄, 1=거절(글이 걸림), 2=길 막힘, 3=이 기계에선 닿지 않음(403 — 클라우드 프록시 등)"""
    try:
        req = urllib.request.Request(URL, data=json.dumps(body, ensure_ascii=False).encode(), method='POST',
                                     headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0 (seoks-workroom-hook/1)'})
        urllib.request.urlopen(req, timeout=3).read()
        return 0
    except urllib.error.HTTPError as e:
        return 1 if e.code == 400 else 3 if e.code == 403 else 2
    except Exception:  # noqa: BLE001 — 보고가 실패해도 일은 계속
        return 2


def _post(body):
    """밀린 보고 먼저 보내고(최대 5), 이번 것을 보냄. 글이 걸리면 '요청 처리'로 한 번 더, 길이 막히면 쌓아 둠(네온 검토)."""
    try:
        q = [json.loads(x) for x in open(SPOOL, encoding='utf-8') if x.strip()][-20:]
    except Exception:  # noqa: BLE001
        q = []
    left, r = [], 0
    for i, b in enumerate(q[:5]):
        r = _post1(b)
        if r >= 2:   # 첫 하나가 막히면 나머지도 막힌 것 — 그만 두드린다(12/22: 막힌 세션에서 도구마다 최대 6번 요청)
            left += q[i:5]
            break
    left += q[5:]
    if r < 2:
        r = _post1(body)
    if r == 1:
        r = _post1(dict(body, text='요청 처리'))
    if r >= 2:
        left.append(body)
    try:
        with open(SPOOL, 'w', encoding='utf-8') as f:
            f.writelines(json.dumps(b, ensure_ascii=False) + '\n' for b in left[-20:])
    except OSError:
        pass
    return r


_Q = __import__('re').compile(r"[\'‘「『\"“]([^\'’」』\"”\n]{2,20})[\'’」』\"”]")


def _short(first):
    """요청 첫 줄에서 짧은 이름 — "Seoks 신호줄의 '신호 수신기'입니다…" → '신호 수신기'(12/19 점검 ③: 프롬프트 첫머리가 이름·제목으로 남던 것)."""
    m = _Q.search(first or '')
    return m.group(1).strip() if m else ''


def main():
    try:
        h = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        return
    ev, sid, cwd = h.get('hook_event_name') or '', h.get('session_id') or '', h.get('cwd') or ''
    sp = '/tmp/workroom-hook-%s.json' % (sid or 'x')[:16]
    try:
        s = json.load(open(sp, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        s = {}
    who = os.environ.get('WORKROOM_WHO', 'ca')
    proj = _project(cwd, sid)
    if ev == 'UserPromptSubmit' and not s.get('seen'):
        first0 = next((ln.strip() for ln in str(h.get('prompt') or '').splitlines() if ln.strip()), '')
        if _short(first0):
            s['short'] = _short(first0)
    if proj.startswith('세션 ') and s.get('short'):   # 저장소 없는 세션은 '세션 9c3b' 대신 짧은 이름으로
        proj = s['short']
    if proj.startswith('세션 ') and s.get('proj'):   # 한 세션은 한 프로젝트 이름으로(처음엔 폴더가 없다가 나중에 저장소가 생겨도 줄이 둘로 갈리지 않게)
        proj = s['proj']
    elif not proj.startswith('세션 '):
        s['proj'] = proj
    now = time.time()
    body = None
    if ev == 'UserPromptSubmit':
        first = next((ln.strip() for ln in str(h.get('prompt') or '').splitlines() if ln.strip() and not ln.strip().startswith('<')), '') or '요청 처리'
        s['text'] = s.get('short') if not s.get('seen') and s.get('short') else first[:80]
        body = {'phase': 'start' if not s.get('seen') else 'doing', 'text': s['text']}
        s['seen'] = 1
    elif ev == 'PostToolUse':
        if now - s.get('last', 0) >= BEAT_GAP and now >= s.get('rest', 0):
            body = {'phase': 'doing', 'text': s.get('text') or '작업 중'}
    elif ev in ('Stop', 'SessionEnd'):
        body = {'phase': 'done', 'text': s.get('text') or '요청 처리'}
    if body:
        body.update({'who': who, 'project': proj, 'sid': sid[:12], 'auto': 1})
        if not s.get('model'):
            s['model'] = _model(h)
        if s.get('model'):
            body['model'] = s['model']
        r = _post(body)
        s['last'] = now   # 실패해도 간격은 지킨다
        s['rest'] = now + 1800 if r == 3 else 0   # 403이면 30분 쉼
    try:
        json.dump(s, open(sp, 'w', encoding='utf-8'), ensure_ascii=False)
    except OSError:
        pass


if __name__ == '__main__':
    try:
        main()
    finally:
        sys.exit(0)
