#!/usr/bin/env python3
"""계정 B가 드라이브에 모은 녹취록을 받는 자리(정리본)로 합치기 — 주문 O-hq-실적레이더 1번(2026-12-08).

왜: 계정 B 「실적 트래킹」이 12/6 석스님 크롬으로 100곳 × 최근 4분기 녹취록 약 381건을
    드라이브 `AI/실적 트래킹/02_원자료(백업)/`에 받아 두었다. Alpha Vantage(하루 25회)로 같은 콜을
    다시 받지 않게, 그 파일을 seoks-ledger `digest/calls/<발표일>-<티커>.json`(계약 칸)으로 넣고
    `_coverage.json`에 '있음'으로 적는다 → 수집기(collect.py)의 줄은 빈 칸만 남는다.

드라이브 파일 이름(계정 B):
  <티커>__어닝콜__FY<yyyy>Q<n>__equibles.txt               (머리: 티커·회계분기·출처 URL·게시시각, 발언 `이름 (직함):`)
  <티커>__어닝콜__FY<yyyy>Q<n>__<YYYY-MM-DD>__roic.txt     (머리: '회계분기: FY2026 Q2 (2025-11-17 콜)', 발언 `이름:` — 직함 없음)
  <티커>__실적발표__<YYYY-MM-DD>__<양식>__….txt            (보도자료 — 이름의 날짜만 발표일 보조로 씀)

발표일 정하기(수집기 칸과 같은 열쇠가 되게):
  ① SEC 8-K 2.02 목록(collect.sec_calls)의 같은 회계 분기 → 그 날짜
  ② 아니면 머리·이름의 콜 날짜 → ③ 아니면 분기 말 뒤 110일 안 첫 '실적발표' 파일 날짜
  ②·③으로 정한 날짜가 SEC 발표일과 10일 안이면 SEC 날짜로 맞춘다. 셋 다 없으면 '날짜 모름'으로 남김(넣지 않음).
건너뜀: 같은 티커의 정리본이 발표일 ±10일 안에 이미 있으면(Alpha Vantage 등) 그대로 둔다.
품질(quality): 3,000단어 이상 · Q&A 표지(애널리스트 직함 또는 사회자의 질문 안내) · 끝 잘림 없음 — 셋 다 맞아야 넣는다.
  어긋난 것은 `_import_drive.json`의 fail 목록 → 크롬·GPT·제미나이 빈 칸 메우기 몫.
기록: backfill=true, route='b-drive-<출처>', text_path=드라이브 02 원문 자리(원문을 다시 복사하지 않음),
      q_check=분기 일치(match|mismatch — 계약 칸 그대로). 공개 저장소에는 아무 원문도 쓰지 않는다.

  import_drive.py --ledger <seoks-ledger> [--state DIR] [--local DIR(시험: 드라이브 대신 내려받은 폴더)] [--dry]
"""
import argparse, datetime as dt, glob, html, json, os, re, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collect as C  # noqa: E402  (sec_calls·rclone_remote·split·q_check_of·jload·jsave·avg 재사용)

SRC = 'AI/실적 트래킹/02_원자료(백업)'
NAME_RE = re.compile(r'^(?P<sym>[A-Z0-9.\-]+)__어닝콜__FY(?P<fy>\d{4})Q(?P<q>[1-4])(?:__(?P<date>\d{4}-\d{2}-\d{2}))?__(?P<src>[a-z0-9]+)\.txt$')
REL_RE = re.compile(r'^(?P<sym>[A-Z0-9.\-]+)__실적발표__(?P<date>\d{4}-\d{2}-\d{2})__')
HEAD_KV = re.compile(r'^([^\s:][^:]{0,14}):\s*(.*)$')
SPEAKER = re.compile(r'^(?P<name>[^:()\n]{1,80}?)(?:\s*\((?P<role>[^()\n]{0,120})\))?:\s*$')
QA_CUE = re.compile(r"question[- ]and[- ]answer|q\s*&\s*a|first question|open (?:up )?the (?:call|line|floor)s? (?:up )?(?:to|for) questions|"
                    r"(?:take|begin|start) (?:our |the )?(?:first )?questions?|introduce the first questioner|questions from analysts", re.I)
SOURCE_NAME = {'equibles': 'Equibles 공개 녹취록(계정 B 크롬)', 'roic': 'ROIC.AI(계정 B)'}
PREFER = {'equibles': 0, 'roic': 1}


def clean(text):
    text = html.unescape(text)
    return re.sub(r'\\([#&_\[\]*\\])', r'\1', text)  # 마크다운 내보내기 흔적(\# \&)


def parse(path):
    """머리(dict)와 발언 줄 [{speaker, role, text}]."""
    lines = clean(open(path, encoding='utf-8', errors='replace').read()).splitlines()
    head, i = {}, 0
    if lines and lines[0].startswith('#'):
        head['title'] = lines[0].lstrip('# ').strip()
        i = 1
    while i < len(lines) and lines[i].strip():
        m = HEAD_KV.match(lines[i].strip())
        if m:
            head[m.group(1).strip()] = m.group(2).strip()
        i += 1
    rows, cur, prev_blank = [], None, True
    for line in lines[i:]:
        s = line.strip()
        if not s:
            prev_blank = True
            continue
        m = SPEAKER.match(s) if prev_blank and len(s.split()) <= 12 else None
        if m and not re.search(r'[.?!,;]\s*\w*:$', s):
            cur = {'speaker': m.group('name').strip(), 'role': (m.group('role') or '').strip(), 'text': ''}
            rows.append(cur)
        elif cur is not None:
            cur['text'] = (cur['text'] + ' ' + s).strip()
        prev_blank = False
    return head, [r for r in rows if r['text']]


def split_qa(rows):
    """애널리스트 직함이 있으면 수집기 방식, 없으면 사회자의 질문 안내에서 나눈다."""
    prepared, qa = C.split(rows)
    if qa:
        return prepared, qa, 'analyst'
    for k, r in enumerate(rows):
        if k == 0:
            continue
        if QA_CUE.search(r['text'][:600]) and (re.search(r'operator|moderator', r['speaker'] + r['role'], re.I) or k > 1):
            # 사회자 줄이면 거기서, 경영진 줄 끝에 안내가 붙었으면 다음 줄에서
            start = k if re.search(r'operator|moderator', r['speaker'] + r['role'], re.I) else k + 1
            if start < len(rows):
                return rows[:start], rows[start:], 'cue'
    return rows, [], None


def quality(rows, qa, mark):
    words = sum(len(r['text'].split()) for r in rows)
    last = rows[-1]['text'].rstrip() if rows else ''
    # 끝 잘림: 말줄임으로 끝나거나, 마침표 없이 긴 발언 중간에서 끊긴 경우만(12/8 첫 실행 31건이 '감사 인사·연결 종료' 무마침표로 걸려 완화)
    tail_ok = re.search(r'[.!?)"\]’”]$', last) or re.search(r'(?i)thank|conclude|disconnect|goodbye|have a (?:good|great)', last[-200:])
    cut = (not last) or last.endswith(('...', '…')) or (not tail_ok and len(last.split()) > 25)
    q = {'words': words, 'qa_mark': mark or '', 'qa_turns': len(qa), 'cut': bool(cut)}
    why = []
    if words < 3000:
        why.append(f'{words}단어(3,000 아래)')
    if not mark or not qa:
        why.append('Q&A 표지 없음')
    if cut:
        why.append('끝 잘림 의심')
    q['ok'] = not why
    return q, why


def q_end(fy, q, fye):
    m = (fye + 3 * q) % 12 or 12
    return dt.date(fy if m <= fye else fy - 1, m, 28)


def drive_ls(rm):
    r = subprocess.run(['rclone', 'lsf', f'{rm}{SRC}', '--files-only'], capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise SystemExit('드라이브 목록 실패 ' + (r.stderr or '')[-200:])
    return [x for x in r.stdout.splitlines() if x.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--state', default='')
    ap.add_argument('--local', default='', help='시험용: 드라이브 대신 이 폴더의 파일')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    out = os.path.join(a.ledger, 'digest', 'calls')
    os.makedirs(out, exist_ok=True)
    state = a.state or os.path.join(out, '.state')
    cache = os.path.join(state, 'sec')
    os.makedirs(cache, exist_ok=True)

    tmp = tempfile.mkdtemp(prefix='earn-imp-')
    try:
        if a.local:
            names, src_dir = sorted(os.listdir(a.local)), a.local
        else:
            rm = C.rclone_remote()
            if not rm:
                raise SystemExit('rclone·seoks-drive: 없음')
            names = drive_ls(rm)
            src_dir = os.path.join(tmp, 'src')
            r = subprocess.run(['rclone', 'copy', f'{rm}{SRC}', src_dir, '--include', '*__어닝콜__*', '--transfers', '8', '-q'],
                               capture_output=True, text=True, timeout=1500)
            if r.returncode != 0:
                raise SystemExit('드라이브 내려받기 실패 ' + (r.stderr or '')[-200:])

        rel_dates = {}
        for n in names:
            m = REL_RE.match(n)
            if m:
                rel_dates.setdefault(m.group('sym'), set()).add(m.group('date'))
        groups = {}
        for n in names:
            m = NAME_RE.match(n)
            if m:
                groups.setdefault((m.group('sym'), f"FY{m.group('fy')}Q{m.group('q')}"), []).append((n, m))

        have = {}
        for p in glob.glob(os.path.join(out, '20*-*.json')):
            b = os.path.basename(p)[:-5]
            have.setdefault(b[11:], []).append(dt.date.fromisoformat(b[:10]))
        cov_p = os.path.join(out, '_coverage.json')
        cov = C.jload(cov_p, {})
        sec_cache = {}

        def fye_of(sym):
            cik = C.cik_of(sym)
            for f in sorted(glob.glob(os.path.join(cache, f'sec_{cik}_20*.json')), reverse=True) if cik else []:
                fe = str(C.jload(f, {}).get('fiscalYearEnd') or '')
                if fe[:2].isdigit():
                    return int(fe[:2])
            return None

        def lag_of(calls, fye):
            """같은 회사 평소 '분기 말 → 발표' 간격(일). 없으면 35일."""
            xs = [(dt.date.fromisoformat(c['call_date']) - q_end(int(c['fiscal'][:4]), int(c['fiscal'][-1]), fye)).days for c in calls]
            xs = sorted(x for x in xs if 5 <= x <= 120)
            return xs[len(xs) // 2] if xs else 35
        rep = {'at': dt.datetime.now(C.UTC).isoformat(timespec='seconds'), 'src': SRC, 'files': sum(len(v) for v in groups.values()),
               'quarters': len(groups), 'added': [], 'skip_have': [], 'fail': [], 'no_date': []}

        for (sym, fq), cands in sorted(groups.items()):
            if sym not in sec_cache:
                calls, why = C.sec_calls(sym, 6, cache)
                fye = calls[0].get('fye_month') if calls else None
                sec_cache[sym] = (calls or [], fye or fye_of(sym) or 12, why)
            calls, fye, sec_why = sec_cache[sym]
            fy, q = int(fq[2:6]), int(fq[-1])
            cands.sort(key=lambda x: PREFER.get(x[1].group('src'), 9))
            for name, m in cands:
                src = m.group('src')
                path = os.path.join(src_dir, name)
                if not os.path.exists(path):
                    rep['fail'].append({'sym': sym, 'fiscal_q': fq, 'file': name, 'why': '내려받기에 없음'})
                    continue
                head, rows = parse(path)
                # 발표일
                call_date, date_src, sec = None, None, None
                hit = [c for c in calls if c['fiscal_q'] == fq]
                if hit:
                    sec, call_date, date_src = hit[0], hit[0]['call_date'], 'SEC 8-K 2.02(회계 분기 맞춤)'
                else:
                    hd = m.group('date') or (re.search(r'(\d{4}-\d{2}-\d{2})\s*콜', head.get('회계분기', '')) or [None, None])[1]
                    if hd:
                        call_date, date_src = hd, '녹취록 머리·이름'
                    else:
                        qe = q_end(fy, q, fye)
                        rd = sorted(x for x in rel_dates.get(sym, ()) if qe < dt.date.fromisoformat(x) <= qe + dt.timedelta(days=110))
                        if rd:
                            call_date, date_src = rd[0], '실적발표 파일 날짜(분기 말 뒤 첫 보도자료)'
                    if call_date:
                        near = [c for c in calls if abs((dt.date.fromisoformat(c['call_date']) - dt.date.fromisoformat(call_date)).days) <= 10]
                        if near:
                            sec, call_date, date_src = near[0], near[0]['call_date'], date_src + ' → SEC 발표일로 맞춤'
                if not call_date:  # 12/8: 큰 은행(SEC 최근 목록이 짧음)·외국 기업 — 분기 말 + 같은 회사 평소 간격으로 추정, date_est 표시
                    qe = q_end(fy, q, fye)
                    est = qe + dt.timedelta(days=lag_of(calls, fye))
                    if est <= dt.date.today():
                        call_date, date_src = est.isoformat(), '추정(분기 말 + 같은 회사 평소 간격) — 날짜 확인 필요'
                if not call_date:
                    rep['no_date'].append({'sym': sym, 'fiscal_q': fq, 'file': name, 'why': sec_why or 'SEC에 그 분기 없음·보도자료 날짜 없음'})
                    break
                cd = dt.date.fromisoformat(call_date)
                win = 20 if date_src.startswith('추정') else 10
                if any(abs((x - cd).days) <= win for x in have.get(sym, [])):
                    rep['skip_have'].append(f'{sym}|{call_date}')
                    break
                prepared, qa, mark = split_qa(rows)
                qual, why = quality(rows, qa, mark)
                if why:
                    rep['fail'].append({'sym': sym, 'fiscal_q': fq, 'call_date': call_date, 'file': name, 'why': ' · '.join(why)})
                    continue  # 다른 출처(roic)가 있으면 그것으로
                c = {'sym': sym, 'call_date': call_date, 'fiscal_q': fq, 'q_num': q}
                qc = C.q_check_of(prepared, q, fy, fye)
                if qc == 'mismatch':  # 12/8: 파일 이름의 분기와 녹취 내용의 분기가 다르면 넣지 않음
                    rep['fail'].append({'sym': sym, 'fiscal_q': fq, 'call_date': call_date, 'file': name, 'why': '분기 불일치(내용 ≠ 이름)'})
                    continue
                url = ''
                mu = re.search(r'https://\S+', head.get('출처', ''))
                if mu and not re.search(r'(?i)key=|token=', mu.group(0)):
                    url = mu.group(0)
                doc = {'sym': sym, 'company': (sec or {}).get('company') or head.get('title', '').split(' (')[0] or None,
                       'fiscal_q': fq, 'call_date': call_date, 'known_at': dt.datetime.now(C.UTC).isoformat(timespec='seconds'),
                       'source': SOURCE_NAME.get(src, src), 'url': url,
                       'sections': {'prepared': prepared, 'qa': qa}, 'text_path': f'{SRC}/{name}', 'backfill': True,
                       'route': f'b-drive-{src}', 'q_check': qc, 'call_kind': C.call_kind_of(rows), 'date_src': date_src, 'sec_url': (sec or {}).get('sec_url', ''),
                       'fetched_by': 'account-b chrome 2026-12-06', 'quality': qual, 'date_est': date_src.startswith('추정'),
                       'stats': {'words': qual['words'], 'turns': len(rows), 'prepared': len(prepared), 'qa': len(qa),
                                 'speakers': len({r['speaker'] for r in rows}), 'sentiment_prepared': None, 'sentiment_qa': None}}
                if not a.dry:
                    C.jsave(os.path.join(out, f'{call_date}-{sym}.json'), doc)
                    cov[f'{sym}|{call_date}'] = {'result': 'ok', 'route': doc['route'], 'fiscal_q': fq, 'q_check': qc}
                have.setdefault(sym, []).append(cd)
                rep['added'].append({'sym': sym, 'fiscal_q': fq, 'call_date': call_date, 'route': doc['route'],
                                     'q_check': qc, 'words': qual['words'], 'date_src': date_src})
                break
        rep['count'] = {k: len(rep[k]) for k in ('added', 'skip_have', 'fail', 'no_date')}
        if not a.dry:
            C.jsave(cov_p, cov)
            C.jsave(os.path.join(out, '_import_drive.json'), rep)
        print(json.dumps(rep['count'] | {'files': rep['files'], 'quarters': rep['quarters']}, ensure_ascii=False))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
