#!/usr/bin/env python3
"""실적 레이더 공개 화면을 새 어닝콜 카드로 다시 그리기 — 서버 `radar-rebuild`(코드, AI 0).

석스님 12/11 20:33 "그렇게 어닝콜 들어오면 뒤의 내용들 자연스럽게 다 업데이트 해주고"
          20:35 "실적 발표하면 top100도 자연스럽게 … 동시에 자연스럽게 진행될 수 있게"
까닭: 어닝콜 카드(radar-api-card → seoks-ledger radar/cards_api)는 12/9부터 매일 쌓였는데, 공개 화면 radar/index.html은
12/8 09:37 정식 빌드 뒤로 코드 카드(SEC 숫자)만 덧씌워져 카드 143장이 화면에 한 장도 안 올라갔다.

한 번 돌 때
  1. 작업 폴더 = 임시: seoks-ledger radar/v2/numbers.json + (있으면) TOP100 data/top100.json. 더 새 분기는 v2_build가 code_cards.json에서 합침.
  2. v2_build.py → seoks-ledger radar/v2/radar.json·radar.public.json·signals.json(비공개 원본 갱신)
  3. 지키기: 새 판의 '발표함' 회사가 옛 공개 화면보다 3곳 넘게 줄거나, 옛 화면의 어닝콜 카드 회사가 카드 없이 빠지면 → 올리지 않고 hq 편지
  4. v2/render.py로 radar/index.html(공개) — code_cards.patch_public과 같은 틀·같은 잠금 API 주소
  5. events.py → radar/updates.json(첫 화면 '새로 들어온 분석' 달력) · radar/handoff.json(브리프·TOP100·석코노미가 읽는 어닝콜 묶음)
     · crosscheck.py → radar/crosscheck.json(석코노미 '어닝콜 검증대' — 콜에서 한 말을 누구의 실적으로 확인하나)
  6. v3/gen.py → radar/v3/(첫 화면 + c/<티커>.html 회사 7탭) — 레이더에서 발표한 회사 전부를 매번 다시(12/17 전체 기업, 이어진 회사 선·면 같은 날 갱신),
     임시 폴더에 만들고(10분 제한) 회사 수가 지난판의 80% 이상일 때만 바꿔 끼움(실패면 지난판 그대로),
     자료는 seoks-ledger radar/v3/pool/<티커>/<분기>.json(데이터풀)
TOP100은 서버 top100-fund가 radar/index.html이 바뀌면(watch) radar_link.py로 바로 따라온다.

  python3 core/radar/rebuild.py --hub . --ledger <seoks-ledger> [--site <top100 main>] [--dry]
"""
import argparse, datetime as D, glob, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import events  # noqa: E402
import stage0  # noqa: E402

KST = D.timezone(D.timedelta(hours=9))


def run(*args, timeout=None):
    try:
        r = subprocess.run([sys.executable, *args], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise SystemExit(f'시간 초과({timeout}초): {os.path.basename(args[0])}')
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-3000:])
        raise SystemExit(f'실패: {os.path.basename(args[0])}')
    return r.stdout


def v3_swap(H, L, pub_html, work, site=None):
    """3판을 임시 폴더에 만들고 점검한 뒤에만 radar/v3/를 바꿔 끼운다(12/17 크로스체크 — 반쯤 쓰인 화면·남은 옛 파일 막기)."""
    dst = os.path.join(H, 'radar', 'v3')
    tmp = os.path.join(work, 'v3new')
    # 쌓인 기록은 TOP100 저장소의 c/에(12/29 09:03 석스님)
    print(run(os.path.join(HERE, 'v3', 'gen.py'), '--radar', pub_html, '--ledger', L, '--out', tmp,
              '--pool', os.path.join(L, 'radar', 'v3', 'pool'),
              *(('--book', os.path.join(site, 'c'), '--top100', site) if site else ()), timeout=600).strip().splitlines()[-1])
    cdir = os.path.join(tmp, 'c')
    n_new = len([f for f in os.listdir(cdir) if f.endswith('.html')]) if os.path.isdir(cdir) else 0
    n_old = len([f for f in os.listdir(os.path.join(dst, 'c')) if f.endswith('.html')]) if os.path.isdir(os.path.join(dst, 'c')) else 0
    if not os.path.exists(os.path.join(tmp, 'index.html')) or not os.path.exists(os.path.join(tmp, 'pages.json')) or n_new < max(1, int(n_old * 0.8)):
        raise SystemExit(f'3판 점검 실패 — 새 판 {n_new}곳 / 지난판 {n_old}곳(80% 미만이거나 첫 화면 없음), 지난판 그대로 둠')
    os.makedirs(dst, exist_ok=True)
    if os.path.isdir(os.path.join(dst, 'c')):
        shutil.rmtree(os.path.join(dst, 'c'))
    shutil.copytree(cdir, os.path.join(dst, 'c'))
    for f in ('index.html', 'pages.json'):
        shutil.copy2(os.path.join(tmp, f), os.path.join(dst, f))
    print(f'3판 바꿔 끼움: {n_old}곳 → {n_new}곳')


def letter(hub, title, body):
    at = D.datetime.now(KST)
    p = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f"{at:%Y%m%d-%H%M}-radar-rebuild-{title}.md")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(f"# 실적 레이더 다시 그리기 — {title}\n- 보낸 곳: 서버 radar-rebuild\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 막힘\n\n{body}\n")
    print('hq 편지:', p)


def fail_letter(hub, title, what, e):
    """산출물 하나가 옛 판으로 남았을 때 하루 한 번만 알린다(12/22 — 찍고 넘어가 며칠 갈려도 몰랐던 것)."""
    d = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
    tag = f"{datetime_today()}-*-radar-rebuild-{title}.md"

    if glob.glob(os.path.join(d, tag)) or glob.glob(os.path.join(d, 'done', tag)):
        return
    letter(hub, title, f"{what} 만들기가 실패해 앞 판이 그대로 있다. 나머지 레이더 자료는 새 판이다.\n- 까닭: {type(e).__name__}: {str(e)[:200]}\n- 할 일: core/radar/rebuild.py 해당 단계를 손으로 돌려 본다.")


def datetime_today():
    return f'{D.datetime.now(KST):%Y%m%d}'


def cover_letter(H, new):
    import subprocess
    cur = json.load(open(os.path.join(H, 'radar', 'coverage.json'), encoding='utf-8'))
    try:
        prev = json.loads(subprocess.run(['git', '-C', H, 'show', 'HEAD:radar/coverage.json'], capture_output=True, text=True, timeout=30).stdout or '{}')
    except Exception:
        prev = {}
    today = D.datetime.now(KST).date()
    C = new.get('companies') or {}

    def recent(t):
        cd = (C.get(t) or {}).get('call_date') or ''
        try:
            return (today - D.date.fromisoformat(cd[:10])).days <= 14
        except ValueError:
            return False

    def gaps(r):
        return {(t, m) for t, c in (r.get('companies') or {}).items() for m in (c.get('missing') or []) if recent(t)}

    def diffs(r):
        return {(x['t'], x['k']) for x in r.get('diffs') or []}
    ng, nd = gaps(cur) - gaps(prev), diffs(cur) - diffs(prev)
    if not ng and not nd:
        return
    rs = cur.get('companies') or {}
    body = '기본 지표 자동 점검(core/radar/coverage.py)에서 새로 잡힌 것 — 2주 안에 발표한 회사의 빈칸과, 우리 값(SEC·보도자료)과 Yahoo 재무가 문턱 넘게 다른 칸.\n\n'
    if ng:
        body += '## 새 빈칸\n' + '\n'.join(f"- {t} {m} — {(rs.get(t) or {}).get('reason', '')}" for t, m in sorted(ng)) + '\n\n'
    if nd:
        dd = {(x['t'], x['k']): x for x in cur.get('diffs') or []}
        body += '## 새 차이(우리 / Yahoo)\n' + '\n'.join(f"- {t} {k}: {dd[(t, k)]['ours']} / {dd[(t, k)]['yahoo']} ({dd[(t, k)]['src']})" for t, k in sorted(nd)) + '\n\n'
    body += '## 대안\n- 빈칸: 콜 직후면 radar-press(보도자료 GAAP)·radar-yf 다음 회차가 메움 — 하루 넘게 남으면 그 회사 태그를 sec_numbers.py에 더하거나 NA(coverage.py)로.\n- 차이: 10-Q·보도자료 원문으로 어느 쪽이 맞는지 보고, 우리 태그가 틀렸으면 sec_numbers.py 태그 순서·합계 규칙을 고친다.\n'
    letter(H, '기본지표', body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', required=True)
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--site', help='TOP100 저장소 main 체크아웃(data/top100.json — 회사 이름·업종·실적일)')
    ap.add_argument('--dry', action='store_true', help='공개 화면·기록은 쓰지 않고 차이만')
    a = ap.parse_args()
    H, L = os.path.abspath(a.hub), os.path.abspath(a.ledger)
    pub_html = os.path.join(H, 'radar', 'index.html')
    old = events.read_R(pub_html) or {'companies': {}}

    work = tempfile.mkdtemp(prefix='radar_rb_')
    try:
        shutil.copy(os.path.join(L, 'radar', 'v2', 'numbers.json'), os.path.join(work, 'numbers.json'))
        for cand in ('data/top100.json', 'top100.json'):
            p = os.path.join(a.site or '', cand)
            if a.site and os.path.exists(p):
                shutil.copy(p, os.path.join(work, 'top100.json'))
                break
        outd = os.path.join(work, 'out') if a.dry else os.path.join(L, 'radar', 'v2')
        build_args = [os.path.join(HERE, 'v2_build.py'), '--hub', H, '--ledger', L, '--work', work, '--out', outd]
        if a.dry:   # 시험은 공개 파일(radar/coverage.json)도 건드리지 않는다(12/20 A4)
            build_args += ['--cov-out', os.path.join(work, 'coverage.json')]
        bo = run(*build_args)
        print(bo.splitlines()[0])
        print(next((ln for ln in bo.splitlines() if ln.startswith('일치 점검:')), '일치 점검: 출력 없음'))
        new = json.load(open(os.path.join(outd, 'radar.public.json'), encoding='utf-8'))

        # 3. 지키기
        oc, nc = old.get('companies') or {}, new.get('companies') or {}
        o_rep = sum(1 for c in oc.values() if c.get('status') == 'reported')
        n_rep = sum(1 for c in nc.values() if c.get('status') == 'reported')
        lost = [t for t, c in oc.items() if c.get('status') == 'reported' and c.get('card') != 'code'
                and not ((nc.get(t) or {}).get('status') == 'reported' and (nc.get(t) or {}).get('card') != 'code')]
        older = [t for t, c in oc.items() if c.get('call_date') and (nc.get(t) or {}).get('call_date')
                 and nc[t]['call_date'] < c['call_date'] and nc[t].get('card') != 'code' and c.get('card') != 'code']
        print(f'발표함 {o_rep} → {n_rep} · 어닝콜 카드 빠짐 {len(lost)} {lost[:8]} · 더 옛 콜로 돌아감 {len(older)} {older[:8]}')
        if n_rep < o_rep - 3 or lost or older:
            letter(H, '멈춤', f"새 판이 옛 공개 화면보다 나빠 올리지 않았다.\n- 발표함 {o_rep} → {n_rep}\n- 어닝콜 카드가 빠진 회사: {', '.join(lost) or '없음'}\n"
                              f"- 더 옛 콜로 돌아간 회사: {', '.join(older) or '없음'}\n- 할 일: seoks-ledger radar/cards_api·calls_ko에서 그 회사 카드가 지워졌거나 검사(check.ok)에 걸렸는지 본다.")
            return 0
        if a.dry:
            added = events.log_updates(old, new, os.path.join(work, 'updates.json'))
            print(f'(시험) 새로 들어온 것 {len(added)}건:', ', '.join(f"{e['t']}:{e['kind']}" for e in added[:40]))
            return 0

        # 3-0. 전략실 멈춤(core/publish/stop/radar.json) — 12/20 08:09 석스님. 멈추면 공개 화면은 지난 판 그대로
        sys.path.insert(0, os.path.join(H, 'core', 'publish'))
        import gate
        yes, why = gate.stopped(H, 'radar')
        if yes:
            print(why, '— 공개 화면을 바꾸지 않음')
            gate.log(H, 'radar', '', '멈춤(전략실)', why)
            return 0

        # 3-1. 공개로 나가는 자료에서 판정을 지운다(12/15 0단계) — 여기서 한 번 지운 같은 자료로 화면·새로 들어온 분석·넘김 묶음·검증대를 모두 만든다.
        #      12/20 P0: 전에는 render.py 안에서 화면용 사본만 지워, handoff.json에 판정 태그·반응 해석 17곳, crosscheck.json에 157곳이 그대로 공개됐다.
        #      지우기가 실패하거나 지운 뒤에도 남으면 아무것도 올리지 않고 멈춘다(지난 공개판 그대로).
        stage0.strip(new)
        left = stage0.leaks(new)
        if left:
            letter(H, '멈춤-판정남음', f"판정을 지운 뒤에도 공개 자료에 판정이 남아 올리지 않았다.\n- 남은 곳: {', '.join(left[:20])}\n- 할 일: core/radar/stage0.py strip·leaks가 새로 생긴 판정 칸을 아는지 본다.")
            return 0

        # 4. 공개 화면
        new['rebuilt_at'] = D.datetime.now(KST).isoformat(timespec='minutes')
        if old.get('code_built_at'):
            new.setdefault('code_built_at', old['code_built_at'])
        tmpj = os.path.join(work, 'pub.json')
        json.dump(new, open(tmpj, 'w', encoding='utf-8'), ensure_ascii=False)
        tmp = pub_html + '.tmp'
        run(os.path.join(HERE, 'v2', 'render.py'), '--data', tmpj, '--chains', os.path.join(H, 'core', 'radar', 'chains.json'),
            '--chainjs', os.path.join(H, 'core', 'radar', 'chain.js'), '--qa-api', '/api', '--out', tmp)
        os.replace(tmp, pub_html)

        # 5. 새로 들어온 분석 · 넘김 묶음
        added = events.log_updates(old, new, os.path.join(H, 'radar', 'updates.json'))
        n = events.handoff(new, os.path.join(H, 'radar', 'handoff.json'))
        # 회사마다 가장 최근 콜(날짜 제한 없음) — handoff.json은 30일 것만 있어, 실적 철이 아니면 다른 앱이 100곳 넘게 못 봤다(12/23)
        events.handoff(new, os.path.join(H, 'radar', 'latest.json'), days=400)
        hleft = stage0.leaks(json.load(open(os.path.join(H, 'radar', 'latest.json'), encoding='utf-8'))) or stage0.leaks(json.load(open(os.path.join(H, 'radar', 'handoff.json'), encoding='utf-8')))
        if hleft:   # 넘김 묶음에 판정이 남으면 받는 곳(브리프·석코노미)으로 퍼지기 전에 알린다
            letter(H, '묶음-판정남음', f"radar/handoff.json에 판정 칸이 남았다: {', '.join(hleft[:20])}\n- 할 일: core/radar/events.py handoff가 verdict.tag·label·reaction.read를 싣지 않는지 본다.")
        try:  # 석코노미 '어닝콜 검증대' 재료(12/11 20:52 석스님)
            import crosscheck
            cc = crosscheck.build(new, json.load(open(os.path.join(H, 'core', 'radar', 'chains.json'), encoding='utf-8')))
            json.dump(cc, open(os.path.join(H, 'radar', 'crosscheck.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(f"어닝콜 검증대 재료 {cc['n']}곳")
        except Exception as e:
            print('어닝콜 검증대 재료 건너뜀:', e)
            fail_letter(H, '검증대실패', '어닝콜 검증대 재료(radar/crosscheck.json)', e)
        try:  # 기본 지표 점검(coverage.py, 12/12 16:01 석스님 '누락이 생기지 않도록') — 새 빈칸·새 차이만 전략실 편지로
            cover_letter(H, new)
        except Exception as e:
            print('기본 지표 편지 건너뜀:', e)
        try:  # 6. 3판 회사 화면(7탭)·첫 화면 — 12/15 23:27 석스님 "한 회사가 발표되면 연관 회사 전체 … 그날 한꺼번에 연동"
            #    매번 발표한 회사 전부(12/17부터 전체)를 최신 R로 다시 만든다 → 이어진 회사의 선·면도 같은 회차에 갱신. 자료는 비공개 데이터풀에 분기별로 쌓음.
            v3_swap(H, L, pub_html, work, a.site)
        except (Exception, SystemExit) as e:  # run()은 실패 때 SystemExit — 3판이 깨져도 옛 화면 갱신은 지킴
            print('3판 화면 건너뜀:', e)
            fail_letter(H, '3판실패', '회사 화면·첫 화면(radar/v3)', e)
        print(f'공개 화면 다시 그림 · 새로 들어온 것 {len(added)}건 · 어닝콜 묶음 {n}곳')
        for e in added[:40]:
            print(' ', e['d'], e['t'], events.KIND_KO[e['kind']], (e.get('line') or '')[:60])
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
