"""견주기 여섯 세트의 틀과 색. build.py가 읽는다.
세트 하나 = 틀의 글과 배치(body, css) 하나 + 색 변수 네 벌(variants). css에는 색 값을 직접 적지 않고 var(--이름)만 쓴다.
숫자는 facts/와 versus/data.json에서 읽어 온다. s5, s6은 우리가 지어낸 것이다."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))


def load(p):
    with open(os.path.join(STUDY, p)) as f:
        return json.load(f)


def won(n):
    return f'{n:,}'


# ───────────────────────── s1 실적 발표 한 장 ─────────────────────────
def s1():
    F = load('facts/실적.json')
    Q, T = F['분기별'], F['2026년 3분기 비교표(원문 그대로)']['표']
    now = Q[-1]
    jo = lambda v: f'{v / 10000:.1f}'
    loss = next(x for x in F['보도']['2026년 3분기'] if x['항목'].startswith('영업외손익'))
    kp = ''
    for name, key, row in (('매출', '매출', '매출액'), ('영업이익', '영업이익', '영업이익'), ('순이익', '순이익', '당기순이익')):
        d = T[row]['전분기 대비']
        up = not d.startswith('-')
        kp += (f'<div class="k"><div><div class="kl">{name}</div><div class="kv">{jo(now[key]["값"])}<small>조 원</small></div></div>'
               f'<div class="kd"><div class="kq">전분기 대비</div>'
               f'<div class="{"up" if up else "dn"}">{"▲" if up else "▼"} {d.lstrip("-")} {"증가" if up else "감소"}</div></div></div>')
    top = max(q['영업이익']['값'] for q in Q)
    bars = ''
    for q in Q:
        y, n = q['분기'][2:4], q['분기'][6]
        h = round(q['영업이익']['값'] / top * 146)
        bars += (f'<div class="b{" now" if q is now else ""}"><span class="v">{jo(q["영업이익"]["값"])}</span>'
                 f'<i style="height:{h}px"></i><span class="q">{y}년 {n}분기</span><span class="m">{q["영업이익률"]["값"]}%</span></div>')
    body = (
        f'<div class="top"><b>SK하이닉스 2026년 3분기 실적</b><span>{now["발표일"].replace("-", ".")} 발표 · 잠정</span></div>'
        f'<h2>영업이익 {jo(now["영업이익"]["값"])}조 원, 이익률 {now["영업이익률"]["값"]}%</h2>'
        f'<p class="ld">매출과 영업이익은 네 분기 연속 늘었고, 순이익은 영업외 손실 {abs(loss["값"]) / 10000:.1f}조 원 때문에 줄었습니다.</p>'
        f'<div class="row"><div class="ks">{kp}</div>'
        f'<div class="ch"><div class="cht"><b>분기별 영업이익</b><span>조 원 · 아래 줄은 영업이익률</span></div><div class="bars">{bars}</div></div></div>'
        f'<div class="src">출처: SK하이닉스 뉴스룸 분기 실적 발표(K-IFRS, 잠정) · 영업외 손실은 비즈워치 2026.10.28 보도</div>')
    css = """
.s1{background:var(--bg);color:var(--ink);padding:18px 24px 0}
.s1 .top{display:flex;justify-content:space-between;align-items:center;height:20px;font-size:12.5px;color:var(--sub)}
.s1 .top b{color:var(--ink);font-weight:700;padding-left:10px;border-left:4px solid var(--key);line-height:14px}
.s1 h2{margin:10px 0 0;font-size:29px;line-height:36px;font-weight:800;letter-spacing:-.025em}
.s1 .ld{margin:3px 0 0;font-size:13px;line-height:20px;color:var(--sub)}
.s1 .row{display:flex;gap:22px;margin-top:13px;height:246px}
.s1 .ks{width:262px;display:flex;flex-direction:column;gap:9px}
.s1 .k{flex:1;background:var(--panel);border-radius:8px;padding:0 14px;display:flex;align-items:center;justify-content:space-between}
.s1 .kl{font-size:12.5px;line-height:17px;color:var(--sub);font-weight:600}
.s1 .kv{font-size:27px;line-height:32px;font-weight:800;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.s1 .kv small{font-size:13px;font-weight:600;margin-left:3px;letter-spacing:0}
.s1 .kd{text-align:right}
.s1 .kq{font-size:11.5px;line-height:16px;color:var(--sub)}
.s1 .up,.s1 .dn{font-size:14.5px;line-height:22px;font-weight:800}
.s1 .up{color:var(--up)}
.s1 .dn{color:var(--down)}
.s1 .ch{flex:1;display:flex;flex-direction:column;border-top:2px solid var(--ink);padding-top:7px}
.s1 .cht{display:flex;justify-content:space-between;align-items:baseline;font-size:11.5px;color:var(--sub)}
.s1 .cht b{font-size:13px;color:var(--ink)}
.s1 .bars{flex:1;display:flex;align-items:flex-end;justify-content:space-between;padding:0 2px}
.s1 .b{width:56px;display:flex;flex-direction:column;align-items:center}
.s1 .b .v{font-size:13px;line-height:19px;font-weight:700;font-variant-numeric:tabular-nums;margin-bottom:2px}
.s1 .b i{display:block;width:44px;background:var(--bar);border-radius:3px 3px 0 0}
.s1 .b.now i{background:var(--bar-now)}
.s1 .b.now .v{font-size:17px;line-height:23px;font-weight:800}
.s1 .b .q{width:64px;text-align:center;font-size:11px;line-height:17px;color:var(--sub);border-top:1px solid var(--line);padding-top:2px;margin-top:0}
.s1 .b .m{font-size:12.5px;line-height:17px;font-weight:700}
.s1 .src{margin-top:13px;font-size:11px;line-height:16px;color:var(--sub)}
"""
    roles = {'bg': '바탕', 'panel': '숫자 칸의 바탕', 'ink': '큰 글자와 숫자', 'sub': '작은 글자', 'line': '가는 선',
             'key': '제목 옆 굵은 줄', 'bar': '지난 분기 막대', 'bar-now': '이번 분기 막대', 'up': '증가', 'down': '감소'}
    V = [
        dict(name='흰 종이', lever='채도(증감에만 색)', says='색이 증감 세 곳에만 있어서 순이익의 파란 ▼가 가장 먼저 눈에 걸린다.',
             why='바탕과 막대는 무채색이고 채도가 있는 곳은 증감 글자 셋뿐이다(빨강 둘, 파랑 하나). 하나뿐인 파랑이 혼자 달라 보인다.',
             vars={'bg': '#ffffff', 'panel': '#f3f3f1', 'ink': '#111111', 'sub': '#595959', 'line': '#d6d6d3', 'key': '#111111',
                   'bar': '#bdbdb9', 'bar-now': '#111111', 'up': '#d0021b', 'down': '#1553c7'},
             env=['밝은 방', '종이'], image=['차트', '글자만'], context=['차분한 보고', '설명'],
             avoid='어두운 발표장의 큰 화면. 흰 면이 넓어 눈이 부시고 뒤쪽 자리에서 회색 작은 글자가 먼저 사라진다.'),
        dict(name='어두운 무대', lever='밝기 대비(바탕을 뒤집음)', says='흰 막대 하나가 빛나서 영업이익 83.3조가 주인공이 되고, 증감 색은 한 걸음 물러난다.',
             why='바탕 밝기를 흰색에서 거의 검정으로 뒤집었다. 가장 밝은 것이 이번 분기 막대와 제목이라 눈이 거기서 출발한다. 빨강과 파랑은 어두운 바탕에서 읽히게 밝혔다.',
             vars={'bg': '#0c0e12', 'panel': '#181c23', 'ink': '#f5f6f7', 'sub': '#a3a9b3', 'line': '#2b313b', 'key': '#f5f6f7',
                   'bar': '#3b4350', 'bar-now': '#f5f6f7', 'up': '#ff6f61', 'down': '#6fa8ff'},
             env=['큰 무대', '어두운 화면'], image=['차트'], context=['설득', '차분한 보고'],
             avoid='종이로 뽑는 자료와 햇빛 드는 방. 검은 면이 잉크를 먹고, 밝은 곳에서는 화면에 얼굴이 비친다.'),
        dict(name='노랑 전면', lever='강조의 넓이(화면 전체)', says='숫자를 읽기 전에 "좋은 소식"이라는 기분이 먼저 온다. 순이익 감소는 묻힌다.',
             why='채도 높은 노랑이 화면의 대부분을 덮는다. 강조가 전부가 되니 증감의 빨강과 파랑은 바탕보다 약해 보인다. 글자 대비는 넉넉하다.',
             vars={'bg': '#ffd400', 'panel': '#fff6c2', 'ink': '#141200', 'sub': '#4a4000', 'line': '#c9a400', 'key': '#141200',
                   'bar': '#c79f00', 'bar-now': '#141200', 'up': '#b3001b', 'down': '#0a3cbf'},
             env=['큰 무대', '밝은 방'], image=['글자만', '차트'], context=['축하', '설득'],
             avoid='나쁜 숫자가 섞인 분기를 차분히 보고할 때. 줄어든 순이익을 감춘 것처럼 보인다. 답의 노랑(기다리세요)이 있는 화면에도 쓰지 않는다.'),
        dict(name='초록과 빨강', lever='색상의 뜻(증가 초록, 감소 빨강)', fail=True,
             says='1번과 증감 색만 다르다. 순이익 ▼58%가 빨강이라 우리 눈에는 오른 것처럼 읽힌다.',
             why='미국식으로 증가를 초록, 감소를 빨강으로 칠했다. 우리 시장에서는 빨강이 오름이라, 글자는 감소인데 색은 상승을 말한다. 색이 내용의 뜻을 거꾸로 바꾼 경우다.',
             vars={'bg': '#ffffff', 'panel': '#f3f3f1', 'ink': '#111111', 'sub': '#595959', 'line': '#d6d6d3', 'key': '#111111',
                   'bar': '#bdbdb9', 'bar-now': '#111111', 'up': '#0b7a3b', 'down': '#c8102e'},
             env=['밝은 방'], image=['차트'], context=['차분한 보고'],
             avoid='한국 독자가 보는 모든 실적, 시세 화면. 미국 독자만 보는 영문 자료라면 이쪽이 맞다.'),
    ]
    return dict(id='s1', what='실적 발표 한 장', facts='facts/실적.json',
                title='숫자는 같은데, 순이익이 줄었다는 것은 어느 색에서 바로 보이나',
                verdict='우리 의견: 보고에는 1번, 발표장에는 2번. 3번은 좋은 소식만 있는 날에. 4번은 감소가 상승으로 읽혀서 쓰지 않는다.',
                body=body, css=css, roles=roles, variants=V)


# ───────────────────────── s4 시장 국면 첫 장 ─────────────────────────
def s4():
    D = load('versus/data.json')
    rows = D['그림']['줄']
    W, H, L, R, T_, B = 366, 174, 6, 52, 24, 40
    lo, hi = D['그림 위 글']['저점'], D['그림 위 글']['고점']
    y0, y1 = lo, hi
    X = lambda i: L + i * (W - L - R) / (len(rows) - 1)
    Y = lambda v: T_ + (y1 - v) * (H - T_ - B) / (y1 - y0)
    pts = ' '.join(f'{X(i):.1f},{Y(r[1]):.1f}' for i, r in enumerate(rows))
    avg = ' '.join(f'{X(i):.1f},{Y(r[2]):.1f}' for i, r in enumerate(rows))
    ih = max(range(len(rows)), key=lambda i: rows[i][1])
    il = min(range(len(rows)), key=lambda i: rows[i][1])
    last = len(rows) - 1
    m0, m1 = rows[0][0][5:7], rows[-1][0][5:7]
    svg = (f'<svg class="cv" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="S&amp;P 500 종가와 200일 평균">'
           f'<line class="ax" x1="{L}" y1="{H-17}" x2="{W-R}" y2="{H-17}"/>'
           f'<polyline class="av" points="{avg}"/><polyline class="cl" points="{pts}"/>'
           f'<circle class="hl" cx="{X(ih):.1f}" cy="{Y(rows[ih][1]):.1f}" r="3"/>'
           f'<circle class="hl" cx="{X(il):.1f}" cy="{Y(rows[il][1]):.1f}" r="3"/>'
           f'<circle class="nw" cx="{X(last):.1f}" cy="{Y(rows[last][1]):.1f}" r="4.5"/>'
           f'<text class="tx" x="{X(ih):.1f}" y="{Y(rows[ih][1])-8:.1f}" text-anchor="middle">고점 {won(hi)}</text>'
           f'<text class="tx" x="{X(il):.1f}" y="{Y(rows[il][1])+17:.1f}" text-anchor="middle">저점 {won(lo)}</text>'
           f'<text class="tn" x="{X(last)+9:.1f}" y="{Y(rows[last][1])+5:.1f}">{won(D["종가"])}</text>'
           f'<text class="tx" x="{L}" y="{Y(rows[0][2])+15:.1f}">200일 평균</text>'
           f'<text class="tx" x="{L}" y="{H-3}">{int(m0)}월 16일부터</text></svg>')
    C = D['계산']
    todo = ''
    for i, (k, v) in enumerate(D['할 일']):
        todo += f'<div class="a"><span>{k}</span>' + (f'<b class="wait">{v}</b>' if i == 0 else f'<b>{v}</b>') + '</div>'
    segs = list(reversed(D['자']['칸']))  # 낮은 값이 왼쪽
    ruler, ticks = '', ''
    cur = next(i for i, s in enumerate(segs) if s[1] and s[2] and s[1] <= D['종가'] < s[2])
    for i, s in enumerate(segs):
        ruler += f'<div class="sg{" on" if i == cur else ""}">{s[0]}</div>'
        if s[2]:
            ticks += f'<span style="left:{(i+1)*20}%">{won(s[2])}</span>'
    pos = (cur + (D['종가'] - segs[cur][1]) / (segs[cur][2] - segs[cur][1])) * 20
    body = (
        f'<div class="bar"></div>'
        f'<div class="top"><b class="mk">{D["시장"]}</b><span>{D["기준"]} {won(D["종가"])}</span>'
        f'<span class="mv"><i class="dn">고점보다 ▼ {abs(C["고점 대비"]):.1f}%</i><i class="up">저점보다 ▲ {C["저점 대비"]:.1f}%</i></span></div>'
        f'<h2>{D["제목"]}</h2><p class="ld">{D["한 줄"]}</p>'
        f'<div class="row"><div class="as">{todo}</div>{svg}</div>'
        f'<div class="rl"><div class="rt"><b>{D["자"]["물음"]}</b><span>{D["자"]["맺음"]}</span></div>'
        f'<div class="rr"><div class="pin" style="left:{pos:.1f}%">지금 {won(D["종가"])}</div>'
        f'<div class="sgs">{ruler}</div><div class="tk">{ticks}</div></div></div>'
        f'<div class="src">자료: seoks.app/regime 첫 장에 적힌 값(2026.12.23에 봄)</div>')
    css = """
.s4{background:var(--bg);color:var(--ink);padding:0 22px}
.s4 .bar{position:absolute;left:0;top:0;width:100%;height:6px;background:var(--head)}
.s4 .top{display:flex;align-items:center;gap:10px;margin-top:20px;height:22px;font-size:12.5px;color:var(--sub)}
.s4 .mk{background:var(--head);color:var(--on-head);font-weight:700;font-size:12px;line-height:22px;padding:0 9px;border-radius:4px}
.s4 .mv{margin-left:auto;display:flex;gap:12px}
.s4 .mv i{font-style:normal;font-weight:700}
.s4 .up{color:var(--up)}
.s4 .dn{color:var(--down)}
.s4 h2{margin:7px 0 0;font-size:30px;line-height:38px;font-weight:800;letter-spacing:-.03em}
.s4 .ld{margin:1px 0 0;font-size:13px;line-height:20px;color:var(--sub)}
.s4 .row{display:flex;gap:20px;margin-top:11px;height:174px}
.s4 .as{width:226px;display:flex;flex-direction:column;gap:8px}
.s4 .a{flex:1;background:var(--panel);border-radius:8px;padding:0 8px 0 13px;display:flex;align-items:center;justify-content:space-between;font-size:12.5px;color:var(--sub)}
.s4 .a b{font-size:15px;color:var(--ink);font-weight:800;padding:0 6px}
.s4 .a b.wait{background:var(--wait);color:var(--on-wait);line-height:28px;padding:0 11px;border-radius:14px}
.s4 .cv{display:block}
.s4 .cv .ax{stroke:var(--line);stroke-width:1}
.s4 .cv .av{fill:none;stroke:var(--avg);stroke-width:1.5;stroke-dasharray:4 3}
.s4 .cv .cl{fill:none;stroke:var(--chart);stroke-width:2;stroke-linejoin:round}
.s4 .cv .hl{fill:var(--bg);stroke:var(--chart);stroke-width:1.5}
.s4 .cv .nw{fill:var(--now);stroke:var(--bg);stroke-width:2}
.s4 .cv .tx{font-size:11px;fill:var(--sub)}
.s4 .cv .tn{font-size:13px;font-weight:800;fill:var(--ink)}
.s4 .rl{margin-top:10px}
.s4 .rt{display:flex;justify-content:space-between;align-items:baseline;font-size:12px;color:var(--sub)}
.s4 .rt b{font-size:13px;color:var(--ink)}
.s4 .rr{position:relative;padding-top:21px}
.s4 .pin{position:absolute;top:0;transform:translateX(-50%);font-size:12px;line-height:17px;font-weight:800;white-space:nowrap}
.s4 .pin:after{content:"";position:absolute;left:50%;top:17px;margin-left:-5px;border:5px solid transparent;border-top-color:var(--now);border-bottom:0}
.s4 .sgs{display:flex;gap:2px}
.s4 .sg{flex:1;height:30px;line-height:30px;text-align:center;font-size:12.5px;font-weight:600;background:var(--seg);color:var(--on-seg)}
.s4 .sg.on{background:var(--now);color:var(--on-now);font-weight:800}
.s4 .sg:first-child{border-radius:6px 0 0 6px}
.s4 .sg:last-child{border-radius:0 6px 6px 0}
.s4 .tk{position:relative;height:17px}
.s4 .tk span{position:absolute;top:2px;transform:translateX(-50%);font-size:11px;line-height:15px;color:var(--sub);font-variant-numeric:tabular-nums}
.s4 .src{margin-top:3px;font-size:11px;line-height:15px;color:var(--sub)}
"""
    roles = {'bg': '바탕', 'panel': '할 일 칸의 바탕', 'ink': '큰 글자', 'sub': '작은 글자', 'line': '가는 선',
             'head': '맨 위 띠와 시장 이름표', 'on-head': '이름표 글자', 'chart': '종가 선', 'avg': '200일 평균 선',
             'seg': '자의 다른 칸', 'on-seg': '다른 칸 글자', 'now': '자에서 지금 있는 칸', 'on-now': '지금 칸 글자',
             'up': '오름', 'down': '내림', 'wait': '답: 기다리기', 'on-wait': '답 위의 글자'}
    V = [
        dict(name='흰 바탕에 먹', lever='채도(뜻 있는 색만 남김)', says='색이 노랑 답 하나와 오름·내림뿐이라 "기다리기"가 화면에서 가장 먼저 보인다.',
             why='꾸밈은 모두 무채색이다. 채도가 있는 넓은 면은 노랑 답 하나뿐이고, 자의 지금 칸은 검정으로 밝기 차이만 썼다.',
             vars={'bg': '#ffffff', 'panel': '#f4f4f2', 'ink': '#121212', 'sub': '#5c5c5c', 'line': '#d9d9d6',
                   'head': '#121212', 'on-head': '#ffffff', 'chart': '#121212', 'avg': '#8a8a86',
                   'seg': '#ecece9', 'on-seg': '#4a4a4a', 'now': '#121212', 'on-now': '#ffffff',
                   'up': '#d0021b', 'down': '#1553c7', 'wait': '#f5c400', 'on-wait': '#1c1600'},
             env=['밝은 방', '종이'], image=['차트'], context=['차분한 보고', '설명'],
             avoid='밤에 불 끄고 보는 화면. 흰 면이 넓어 눈이 부시다.'),
        dict(name='밤 화면', lever='밝기 대비(바탕을 뒤집음)', says='노랑 답이 불 켠 것처럼 도드라진다. 대신 제목과 지금 칸의 흰색이 답과 눈길을 나눠 갖는다.',
             why='바탕 밝기를 뒤집었다. 어두운 바탕에서 노랑은 가장 밝고 채도 높은 면이 된다. 오름·내림은 밝혀서 4.5를 넘겼다.',
             vars={'bg': '#0f1114', 'panel': '#1a1d22', 'ink': '#f2f3f4', 'sub': '#a4a9b1', 'line': '#2c3138',
                   'head': '#f2f3f4', 'on-head': '#0f1114', 'chart': '#f2f3f4', 'avg': '#7d838c',
                   'seg': '#20242a', 'on-seg': '#b3b8bf', 'now': '#f2f3f4', 'on-now': '#0f1114',
                   'up': '#ff6f61', 'down': '#6fa8ff', 'wait': '#f7cf3a', 'on-wait': '#1c1600'},
             env=['어두운 화면'], image=['차트'], context=['차분한 보고'],
             avoid='아침 밝은 방에서 여럿이 보는 화면, 종이 출력.'),
        dict(name='보라 한 점', lever='강조의 넓이(꾸밈 색 하나를 더함)', says='자에서 지금 있는 칸은 빨리 찾지만, 보라가 노랑 답과 눈길을 다툰다.',
             why='오름·내림·답에 없는 색상인 보라를 이름표, 지금 칸, 끝 점에만 썼다. 뜻과 부딪히지는 않는다. 다만 채도 높은 색이 둘이 되어 답이 혼자가 아니다.',
             vars={'bg': '#eef0f5', 'panel': '#ffffff', 'ink': '#16181f', 'sub': '#565b68', 'line': '#cfd3dd',
                   'head': '#5b34d6', 'on-head': '#ffffff', 'chart': '#16181f', 'avg': '#8e94a3',
                   'seg': '#dfe2ea', 'on-seg': '#444a57', 'now': '#5b34d6', 'on-now': '#ffffff',
                   'up': '#d0021b', 'down': '#1553c7', 'wait': '#f5c400', 'on-wait': '#1c1600'},
             env=['밝은 방'], image=['차트'], context=['설명'],
             avoid='답이 주인공이어야 하는 첫 장. 자를 자세히 읽는 둘째 장이라면 쓸 만하다.'),
        dict(name='파랑 띠와 초록 칸', lever='색상의 뜻(꾸밈에 뜻 있는 색)', fail=True,
             says='파란 띠와 파란 선은 "내림"처럼, 초록 칸은 "사세요"처럼 읽힌다. 답은 기다리기인데 색은 다른 말을 한다.',
             why='흔한 금융 화면처럼 파랑을 바탕 꾸밈에, 초록을 강조에 썼다. 이 화면에서 파랑은 내림, 초록은 사세요로 이미 정해져 있어 꾸밈이 뜻으로 읽힌다.',
             vars={'bg': '#ffffff', 'panel': '#eaf2ff', 'ink': '#121212', 'sub': '#5c5c5c', 'line': '#c7d6f2',
                   'head': '#1553c7', 'on-head': '#ffffff', 'chart': '#1553c7', 'avg': '#8aa3d6',
                   'seg': '#e3ecfb', 'on-seg': '#3c4a66', 'now': '#12813f', 'on-now': '#ffffff',
                   'up': '#d0021b', 'down': '#1553c7', 'wait': '#f5c400', 'on-wait': '#1c1600'},
             env=['밝은 방'], image=['차트'], context=['차분한 보고'],
             avoid='오름·내림이나 사세요·기다리세요 같은 정해진 색 뜻이 있는 모든 화면.'),
    ]
    return dict(id='s4', what='시장 국면 첫 장', facts='versus/data.json',
                title="'기다리기'라는 답은 어느 색에서 가장 먼저 보이나",
                verdict='우리 의견: 낮에는 1번, 밤에는 2번. 3번은 답과 보라가 다투고, 4번은 꾸밈의 파랑과 초록이 내림과 사세요로 읽혀 실패다.',
                body=body, css=css, roles=roles, variants=V)


# ───────────────────────── s2 잠과 기억 설명 한 장 ─────────────────────────
def s2():
    import math
    F = load('facts/수면.json')
    N = F['그림에 쓸 숫자']
    cyc = N['주기'][0]['범위']
    n3 = N['단계별 몫']['그림에 쓸 범위']['N3(깊은 잠)']
    W, H, X0, X1, DUR = 612, 206, 168, 606, 3.6
    px = lambda t: X0 + t / DUR * (X1 - X0)
    peaks = [0.55, 0.55 + 1 / 0.75, 0.55 + 2 / 0.75]
    ts = [i * DUR / 448 for i in range(449)]
    slow = ' '.join(f'{px(t):.1f},{60 - 28 * math.cos(2 * math.pi * 0.75 * (t - 0.55)):.1f}' for t in ts)
    env = lambda t: max(math.exp(-((t - p) / 0.17) ** 2) for p in peaks)
    ts2 = [i * DUR / 1344 for i in range(1345)]
    spin = ' '.join(f'{px(t):.1f},{130 - (1.3 + 18 * env(t)) * math.sin(2 * math.pi * 13 * t):.1f}' for t in ts2)
    rip, bands = '', ''
    for p in peaks:
        bands += f'<rect class="bd" x="{px(p - 0.3):.1f}" y="20" width="{px(0.6) - px(0):.1f}" height="{H - 22}" rx="6"/>'
        for k in (-1, 0, 1):
            c = px(p + k / 13 + 0.5 / 13)
            for j, hgt in enumerate((5, 10, 13, 8, 4)):
                x = c + (j - 2) * 2.4
                rip += f'<line class="w3" x1="{x:.1f}" y1="{182 - hgt:.1f}" x2="{x:.1f}" y2="{182 + hgt:.1f}"/>'
    lab = px(peaks[1])
    rows = (('느린 물결', '약 0.75Hz', 56), ('방추파', '11~15Hz, 0.5~2초', 126), ('해마 잔물결', '80~100Hz(사람)', 178))
    labels = ''.join(f'<text class="nm" x="14" y="{y}">{a}</text><text class="hz" x="14" y="{y + 16}">{b}</text>' for a, b, y in rows)
    svg = (f'<svg class="dg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="깊은 잠의 세 뇌파가 겹치는 모습">'
           f'{bands}<line class="ln" x1="0" y1="98" x2="{W}" y2="98"/><line class="ln" x1="0" y1="160" x2="{W}" y2="160"/>'
           f'<line class="k1" x1="0" y1="30" x2="0" y2="90"/><line class="k2" x1="0" y1="106" x2="0" y2="152"/><line class="k3" x1="0" y1="168" x2="0" y2="202"/>'
           f'<polyline class="w1" points="{slow}"/><polyline class="w2" points="{spin}"/>{rip}{labels}'
           f'<rect class="pl" x="{lab - 37:.1f}" y="0" width="74" height="20" rx="10"/>'
           f'<text class="pt" x="{lab:.1f}" y="14.5" text-anchor="middle">겹치는 때</text></svg>')
    tiles = (('약 20배', '깊은 잠에서 낮의 차례가 다시 켜지는 빠르기(쥐)'),
             (f'{cyc}분', '잠 한 주기의 가운데값(369명, 6,064주기)'),
             (n3, '밤잠에서 깊은 잠이 차지하는 범위'))
    body = (f'<div class="top"><b>잠과 기억</b><span>깊은 잠 몇 초를 늘여 그린 모식도</span></div>'
            f'<h2>세 뇌파가 겹칠 때, 낮의 일이 다시 켜진다</h2>{svg}'
            f'<div class="ts">' + ''.join(f'<div class="t"><b>{a}</b><span>{b}</span></div>' for a, b in tiles) + '</div>'
            f'<p class="cv">겹침과 재생은 실제로 잰 것이고, 그때 기억이 겉질로 옮겨 간다는 것은 가장 널리 쓰이는 설명입니다.</p>'
            f'<div class="src">근거: Staresina 외 2015(사람 뇌 안에서 잼) · Lee·Wilson 2002(쥐) · Cajochen 외 2024</div>')
    css = """
.s2{background:var(--bg);color:var(--ink);padding:13px 22px 0}
.s2 .top{display:flex;justify-content:space-between;align-items:center;height:18px;font-size:12px;color:var(--sub)}
.s2 .top b{font-size:12.5px;color:var(--on-key);background:var(--key);line-height:18px;padding:0 8px;border-radius:9px}
.s2 h2{margin:5px 0 7px;font-size:26px;line-height:34px;font-weight:800;letter-spacing:-.03em}
.s2 .dg{display:block}
.s2 .dg .bd{fill:var(--band)}
.s2 .dg .ln{stroke:var(--line);stroke-width:1}
.s2 .dg .w1{fill:none;stroke:var(--w1);stroke-width:3.5;stroke-linecap:round;stroke-linejoin:round}
.s2 .dg .w2{fill:none;stroke:var(--w2);stroke-width:1.6;stroke-linejoin:round}
.s2 .dg .w3{stroke:var(--w3);stroke-width:1.3;stroke-linecap:round}
.s2 .dg .k1{stroke:var(--w1);stroke-width:8}
.s2 .dg .k2{stroke:var(--w2);stroke-width:8}
.s2 .dg .k3{stroke:var(--w3);stroke-width:8}
.s2 .dg .nm{font-size:13.5px;font-weight:800;fill:var(--ink)}
.s2 .dg .hz{font-size:11px;fill:var(--sub)}
.s2 .dg .pl{fill:var(--key)}
.s2 .dg .pt{font-size:12px;font-weight:800;fill:var(--on-key)}
.s2 .ts{display:flex;gap:10px;margin-top:8px;height:64px}
.s2 .t{flex:1;background:var(--panel);border-radius:8px;padding:0 12px;display:flex;align-items:center;gap:10px}
.s2 .t b{font-size:21px;font-weight:800;letter-spacing:-.03em;white-space:nowrap}
.s2 .t span{font-size:11.5px;line-height:16px;color:var(--sub)}
.s2 .cv{margin:8px 0 0;font-size:12.5px;line-height:19px}
.s2 .src{margin-top:1px;font-size:11px;line-height:16px;color:var(--sub)}
"""
    roles = {'bg': '바탕', 'panel': '숫자 칸의 바탕', 'ink': '큰 글자', 'sub': '작은 글자', 'line': '가는 선',
             'w1': '느린 물결', 'w2': '방추파', 'w3': '해마 잔물결', 'band': '겹치는 때의 띠', 'key': '"겹치는 때" 이름표', 'on-key': '이름표 글자'}
    V = [
        dict(name='한밤', lever='밝기 대비(어두운 바탕에 밝은 선)', says='파형이 어둠 속에서 빛나 그림이 주인공이 된다. 밤이라는 내용과 바탕이 같은 말을 한다.',
             why='바탕이 가장 어둡고 세 선이 가장 밝다. 밝기 차이가 선에 몰려 글보다 그림을 먼저 본다. 세 선은 색상을 서로 멀리 두었다(노랑, 민트, 분홍).',
             vars={'bg': '#0b1026', 'panel': '#161d3d', 'ink': '#f3f1ea', 'sub': '#a9aec7', 'line': '#2a3157',
                   'w1': '#f6d365', 'w2': '#7ee0c3', 'w3': '#ff9db0', 'band': '#1d2752', 'key': '#f6d365', 'on-key': '#0b1026'},
             env=['어두운 화면', '큰 무대'], image=['차트', '삽화'], context=['설명'],
             avoid='종이 교재와 밝은 교실의 빔 화면. 어두운 면이 뜨고 가는 선이 사라진다.'),
        dict(name='교과서', lever='색상 수(선마다 다른 색)', says='세 선이 서로 다른 것이라는 점이 먼저 읽힌다. 겹친다는 결론은 띠가 옅어 한 박자 늦다.',
             why='흰 바탕에 색상이 먼 세 색(파랑, 주황, 자주)을 같은 세기로 썼다. 구분은 가장 잘 되지만 어느 것도 앞서지 않는다.',
             vars={'bg': '#ffffff', 'panel': '#f2f4f7', 'ink': '#15171a', 'sub': '#555b66', 'line': '#d5d9e0',
                   'w1': '#1f5fbf', 'w2': '#d9700a', 'w3': '#9b2fae', 'band': '#e8ebf1', 'key': '#15171a', 'on-key': '#ffffff'},
             env=['밝은 방', '종이'], image=['차트'], context=['설명'],
             avoid='결론 한 가지만 남겨야 하는 발표 첫 장.'),
        dict(name='한 색에 한 점', lever='강조의 넓이(겹치는 곳에만 색)', says='눈이 주황 띠 셋으로 바로 간다. "겹친다"는 결론이 가장 빨리 읽히고, 세 선의 구분은 굵기에 맡긴다.',
             why='세 선을 회색의 밝기 차이로만 나누고, 채도 있는 색은 겹치는 띠와 이름표에만 썼다. 색이 있는 넓이가 곧 결론의 자리다.',
             vars={'bg': '#efefed', 'panel': '#e2e2df', 'ink': '#1d1d1b', 'sub': '#555551', 'line': '#cdcdc9',
                   'w1': '#1d1d1b', 'w2': '#5e5e5a', 'w3': '#1d1d1b', 'band': '#ffc9a8', 'key': '#ff6a2b', 'on-key': '#1d1d1b'},
             env=['밝은 방', '큰 무대', '종이'], image=['차트', '글자만'], context=['설명', '설득'],
             avoid='세 선을 따로따로 가리키며 설명해야 하는 수업. 색으로 선을 부를 수 없다.'),
        dict(name='아침 볕', lever='색 온도(따뜻하게)', says='과학 그림보다 잠자리 이야기처럼 읽힌다. 포근하지만 "잰 것"이라는 단단함은 줄어든다.',
             why='바탕과 글자를 모두 따뜻한 쪽(살구색 바탕, 자두색 글자)으로 옮겼다. 밝기 대비는 충분하지만 차가운 색이 하나도 없어 측정 그림의 느낌이 약해진다.',
             vars={'bg': '#ffe8d1', 'panel': '#ffd9b8', 'ink': '#3b1d2a', 'sub': '#6b4250', 'line': '#f0c19c',
                   'w1': '#c2274f', 'w2': '#8a4b12', 'w3': '#4a3c9c', 'band': '#ffcb9e', 'key': '#3b1d2a', 'on-key': '#ffe8d1'},
             env=['밝은 방', '종이'], image=['삽화', '차트'], context=['설명', '계절'],
             avoid='논문 근거를 내세우는 자리. 어린이 책이나 건강 잡지에 맞다.'),
    ]
    return dict(id='s2', what='잠과 기억 설명 한 장', facts='facts/수면.json',
                title="세 뇌파가 '겹친다'는 한 가지는 어느 색에서 먼저 읽히나",
                verdict='우리 의견: 결론을 전하려면 3번, 선을 하나씩 가르치려면 2번. 1번은 어두운 화면에서 가장 끌리고, 4번은 어린이 책 쪽이다.',
                body=body, css=css, roles=roles, variants=V)


# ───────────────────────── s3 버스 노선 제안 표지 ─────────────────────────
def s3():
    F = load('facts/버스.json')
    G = F['한눈에']
    st = {s['이름']: (s['x'], s['y']) for s in F['정류장']}
    MW, MH = 286, 410
    xs = [v[0] for v in st.values()]
    ys = [v[1] for v in st.values()]
    k = min((MW - 44) / (max(xs) - min(xs)), (MH - 70) / (max(ys) - min(ys)))
    ox = (MW - k * (max(xs) - min(xs))) / 2 - k * min(xs)
    oy = (MH - k * (max(ys) - min(ys))) / 2 - k * min(ys)
    P = lambda n: f'{st[n][0] * k + ox:.1f},{st[n][1] * k + oy:.1f}'
    thin, thick, n = '', '', 0
    for r in F['노선']:
        way = (r.get('개편 뒤') or {}).get('길')
        if not way:
            continue
        pts = ' '.join(P(x) for x in way if x in st)
        if r['갈래'] == '간선':
            n += 1
            thick += f'<polyline class="tr r{n}" points="{pts}"/>'
        else:
            thin += f'<polyline class="br" points="{pts}"/>'
    hubs = ''.join(f'<circle class="hb" cx="{P(s["이름"]).split(",")[0]}" cy="{P(s["이름"]).split(",")[1]}" r="6.5"/>'
                   for s in F['정류장'] if s.get('거점'))
    svg = (f'<svg class="mp" width="{MW}" height="{MH}" viewBox="0 0 {MW} {MH}" role="img" aria-label="개편 뒤 노선도">'
           f'{thin}{thick}{hubs}</svg>')
    f1 = lambda v: f'{v:g}'
    body = (f'<div class="mapbox">{svg}<div class="lg"><i class="l1"></i>곧게 펴는 간선 4개<i class="l2"></i>지선과 마을 노선</div></div>'
            f'<div class="tx"><div class="top"><b>지어낸 예</b><span>{F["도시"]["이름"]} 버스 노선 개편 제안</span></div>'
            f'<h2>덜 기다리는<br>버스</h2>'
            f'<p class="ld">노선 {G["노선"][0]}개를 {G["노선"][1]}개로 줄이고, 평균 배차를 {f1(G["승객으로 무게를 준 평균 배차(분)"][0])}분에서 {f1(G["승객으로 무게를 준 평균 배차(분)"][1])}분으로 당깁니다.</p>'
            f'<div class="st"><div><b>{f1(G["한 번 기다리는 평균 시간(분)"][0])} → {f1(G["한 번 기다리는 평균 시간(분)"][1])}분</b><span>한 번 기다리는 시간</span></div>'
            f'<div><b>{G["차량(대)"][1]}대 그대로</b><span>차량은 늘리지 않음</span></div>'
            f'<div><b>{won(G["하루 승객(탄 횟수)"][0])} → {won(G["하루 승객(탄 횟수)"][1])}</b><span>하루 승객(첫해 예상)</span></div></div>'
            f'<div class="src">2026년 12월 · {F["도시"]["이름"]} 교통과 · 도시와 숫자는 모두 지어낸 예입니다</div></div>')
    css = """
.s3{background:var(--bg);color:var(--ink)}
.s3 .mapbox{position:absolute;right:0;top:0;width:286px;height:410px;background:var(--bg2)}
.s3 .mp{display:block}
.s3 .mp .br{fill:none;stroke:var(--line);stroke-width:1.6;stroke-linejoin:round;stroke-linecap:round}
.s3 .mp .tr{fill:none;stroke-width:6;stroke-linejoin:round;stroke-linecap:round}
.s3 .mp .r1{stroke:var(--r1)}
.s3 .mp .r2{stroke:var(--r2)}
.s3 .mp .r3{stroke:var(--r3)}
.s3 .mp .r4{stroke:var(--r4)}
.s3 .mp .hb{fill:var(--hub);stroke:var(--hub-ring);stroke-width:3}
.s3 .lg{position:absolute;left:0;bottom:0;width:100%;height:30px;background:var(--bg2);display:flex;align-items:center;justify-content:center;font-size:11px;color:var(--sub2)}
.s3 .lg i{display:inline-block;width:18px;margin:0 6px 0 12px;border-radius:3px}
.s3 .lg .l1{height:6px;background:var(--r1)}
.s3 .lg .l2{height:2px;background:var(--line)}
.s3 .tx{position:absolute;left:0;top:0;width:370px;height:410px;padding:24px 0 0 28px}
.s3 .top{display:flex;align-items:center;gap:9px;height:22px;font-size:12.5px;font-weight:600;color:var(--sub)}
.s3 .top b{background:var(--key);color:var(--on-key);font-size:12px;line-height:22px;padding:0 9px;border-radius:4px;font-weight:800}
.s3 h2{margin:34px 0 0;font-size:54px;line-height:60px;font-weight:900;letter-spacing:-.045em}
.s3 .ld{margin:14px 0 0;width:318px;font-size:14.5px;line-height:22px;color:var(--sub)}
.s3 .st{position:absolute;left:28px;bottom:42px;width:324px;border-top:2px solid var(--rule)}
.s3 .st div{display:flex;justify-content:space-between;align-items:baseline;height:27px;border-bottom:1px solid var(--line)}
.s3 .st b{font-size:15px;line-height:27px;font-weight:800;font-variant-numeric:tabular-nums}
.s3 .st span{font-size:11.5px;color:var(--sub)}
.s3 .src{position:absolute;left:28px;bottom:14px;font-size:11px;line-height:16px;color:var(--sub);white-space:nowrap}
"""
    roles = {'bg': '바탕', 'bg2': '노선도의 바탕', 'ink': '제목과 숫자', 'sub': '작은 글자', 'sub2': '노선도 아래 글자', 'line': '지선과 가는 선',
             'r1': '간선 100번', 'r2': '간선 200번', 'r3': '간선 300번', 'r4': '간선 400번', 'hub': '환승 거점의 속', 'hub-ring': '환승 거점의 테두리',
             'key': '"지어낸 예" 이름표', 'on-key': '이름표 글자', 'rule': '숫자 위 굵은 줄'}
    V = [
        dict(name='노선도', lever='색상 수(간선마다 다른 색)', says='오른쪽 지도가 먼저 보이고 "노선 넷을 손본다"는 내용이 색으로 읽힌다. 표지보다 본문 첫 장 같다.',
             why='흰 바탕에 채도 높은 네 색상을 선에만 썼다. 색이 있는 곳이 선뿐이라 눈이 지도로 간다. 제목은 검정이라 밝기 대비로만 버틴다.',
             vars={'bg': '#ffffff', 'bg2': '#f2f3f5', 'ink': '#111318', 'sub': '#555a63', 'sub2': '#555a63', 'line': '#c3c7cf',
                   'r1': '#0a58ca', 'r2': '#e8590c', 'r3': '#12924f', 'r4': '#b0228c', 'hub': '#ffffff', 'hub-ring': '#111318',
                   'key': '#111318', 'on-key': '#ffffff', 'rule': '#111318'},
             env=['밝은 방', '종이'], image=['차트'], context=['설명', '차분한 보고'],
             avoid='한마디로 마음을 얻어야 하는 주민 설명회 첫 화면. 지도를 읽느라 제목이 늦게 읽힌다.'),
        dict(name='파랑 전면', lever='강조의 넓이(화면 전체)', says='보고서가 아니라 캠페인 포스터로 보인다. 제목 "덜 기다리는 버스"가 구호처럼 먼저 읽힌다.',
             why='채도 높은 파랑이 화면 전체를 덮고 글자는 흰색이다. 넓은 색면이 먼저 분위기를 정하고, 노랑 이름표와 흰 선이 그 위에서 가장 밝다.',
             vars={'bg': '#1740e6', 'bg2': '#1233c4', 'ink': '#ffffff', 'sub': '#dbe2ff', 'sub2': '#dbe2ff', 'line': '#6f88f5',
                   'r1': '#ffffff', 'r2': '#ffd84a', 'r3': '#ff9ec4', 'r4': '#8ff0c8', 'hub': '#1233c4', 'hub-ring': '#ffffff',
                   'key': '#ffd84a', 'on-key': '#0c1b66', 'rule': '#ffffff'},
             env=['큰 무대', '햇빛 아래'], image=['글자만', '차트'], context=['설득'],
             avoid='반대 의견이 많은 자리의 차분한 보고. 이미 정해 놓고 밀어붙이는 것처럼 보일 수 있다. 내림 파랑의 뜻이 있는 화면에도 쓰지 않는다.'),
        dict(name='밤 정류장', lever='밝기 대비와 강조 한 색', says='전광판 같은 주황 한 색이 간선 넷을 하나의 뼈대로 묶는다. 노선 하나하나보다 "큰 줄기"가 읽힌다.',
             why='어두운 바탕에 주황 한 색만 채도가 있다. 간선 넷을 같은 색으로 칠해 넷의 구분은 버리고 지선과의 차이만 남겼다.',
             vars={'bg': '#15171a', 'bg2': '#1c1f23', 'ink': '#f4f1e8', 'sub': '#aeaba2', 'sub2': '#aeaba2', 'line': '#454a52',
                   'r1': '#ffb000', 'r2': '#ffb000', 'r3': '#ffb000', 'r4': '#ffb000', 'hub': '#15171a', 'hub-ring': '#f4f1e8',
                   'key': '#ffb000', 'on-key': '#15171a', 'rule': '#ffb000'},
             env=['큰 무대', '어두운 화면'], image=['차트', '글자만'], context=['설득', '설명'],
             avoid='종이로 돌리는 제안서. 노선마다 색으로 불러야 하는 쪽에도 맞지 않는다.'),
        dict(name='조용한 보고서', lever='채도(모두 낮춤)', says='가장 덜 다투는 얼굴이다. 숫자 세 줄이 차분하게 읽히지만 표지로는 지나치기 쉽다.',
             why='모든 색의 채도를 낮추고 밝기 차이도 좁혔다. 어느 색도 앞서지 않아 글이 순서대로 읽힌다. 눈을 붙잡는 힘은 넷 가운데 가장 약하다.',
             vars={'bg': '#e9ebe6', 'bg2': '#dde0d9', 'ink': '#232823', 'sub': '#525851', 'sub2': '#525851', 'line': '#b4b9b0',
                   'r1': '#3f5f8a', 'r2': '#8a5a3a', 'r3': '#4c7a5d', 'r4': '#7a4f77', 'hub': '#e9ebe6', 'hub-ring': '#232823',
                   'key': '#232823', 'on-key': '#e9ebe6', 'rule': '#232823'},
             env=['밝은 방', '종이'], image=['글자만', '차트'], context=['차분한 보고'],
             avoid='여러 안 사이에서 눈에 띄어야 하는 공모나 큰 화면 발표.'),
    ]
    return dict(id='s3', what='버스 노선 제안 표지(지어낸 예)', facts='facts/버스.json',
                title='같은 제안서 표지가 어느 색에서 보고로, 어느 색에서 캠페인으로 보이나',
                verdict='우리 의견: 주민 앞에서는 2번이나 3번, 의회에 내는 문서는 4번. 1번은 표지보다 노선을 설명하는 쪽에 맞다.',
                body=body, css=css, roles=roles, variants=V)


# ───────────────────────── s5 초등학생 게임 첫 화면(지어낸 게임) ─────────────────────────
def s5():
    stars = [(44, 34, 2.2), (120, 18, 1.4), (310, 40, 1.8), (352, 92, 1.3), (402, 26, 2.4), (470, 58, 1.5), (538, 30, 1.9),
             (612, 84, 1.4), (590, 150, 2.0), (380, 150, 1.2), (330, 196, 1.6), (628, 200, 1.3), (300, 120, 1.1)]
    sv = ''.join(f'<circle class="sr" cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in stars)
    svg = (f'<svg class="sc" width="656" height="410" viewBox="0 0 656 410" role="img" aria-label="별똥별을 탄 우체부">'
           f'{sv}'
           f'<circle class="orb" cx="566" cy="86" r="34"/>'
           f'<path class="h2" d="M0 330 C120 276 230 300 330 322 S540 290 656 316 V410 H0Z"/>'
           f'<path class="tl" d="M326 238 C362 182 404 162 446 178" />'
           f'<g transform="translate(500 214) scale(1.55) translate(-500 -214)"><path class="st" d="M500 214l9 19 21 3-15 15 4 21-19-10-19 10 4-21-15-15 21-3z"/>'
           f'<ellipse class="bag" cx="474" cy="212" rx="15" ry="12"/>'
           f'<ellipse class="ch" cx="500" cy="196" rx="27" ry="29"/>'
           f'<path class="hat" d="M474 184c2-22 50-22 52 0z"/><rect class="hat" x="514" y="178" width="24" height="8" rx="4"/>'
           f'<circle class="fc" cx="494" cy="198" r="3.4"/><circle class="fc" cx="512" cy="198" r="3.4"/>'
           f'<path class="sm" d="M497 208q6 6 12 0"/><rect class="lt" x="517" y="210" width="17" height="12" rx="1.5"/><path class="sm" d="M517 211l8.5 6 8.5-6"/></g>'
           f'<path class="h1" d="M0 372 C100 340 220 352 340 368 S560 350 656 362 V410 H0Z"/></svg>')
    body = (f'{svg}<div class="hud"><span class="chip">★ 128</span><span class="chip">설정</span></div>'
            f'<div class="tt"><h2>별똥<br>우체부</h2><p>편지를 싣고 별 사이를 달려요</p></div>'
            f'<div class="bt"><b class="go">시작하기</b><b class="re">이어하기</b></div>'
            f'<div class="src">지어낸 게임입니다 · 색 견주기용 첫 화면</div>')
    css = """
.s5{background:linear-gradient(var(--sky1) 58%,var(--sky2));color:var(--ink)}
.s5 .sc{position:absolute;left:0;top:0}
.s5 .sc .sr{fill:var(--star)}
.s5 .sc .orb{fill:var(--orb)}
.s5 .sc .h1{fill:var(--hill1)}
.s5 .sc .h2{fill:var(--hill2)}
.s5 .sc .tl{fill:none;stroke:var(--star);stroke-width:7;stroke-linecap:round;stroke-dasharray:1 15}
.s5 .sc .st{fill:var(--star);stroke:var(--face);stroke-width:2.5;stroke-linejoin:round}
.s5 .sc .ch{fill:var(--ch);stroke:var(--face);stroke-width:2.5}
.s5 .sc .lt{fill:var(--orb);stroke:var(--face);stroke-width:2}
.s5 .sc .hat{fill:var(--cap);stroke:var(--face);stroke-width:2.5;stroke-linejoin:round}
.s5 .sc .bag{fill:var(--bag);stroke:var(--face);stroke-width:2.5}
.s5 .sc .fc{fill:var(--face)}
.s5 .sc .sm{fill:none;stroke:var(--face);stroke-width:2.5;stroke-linecap:round}
.s5 .hud{position:absolute;left:0;top:14px;width:240px;padding-left:32px;display:flex;gap:8px}
.s5 .chip{background:var(--chip);color:var(--on-chip);font-size:13px;font-weight:800;line-height:30px;padding:0 13px;border-radius:15px}
.s5 .tt{position:absolute;left:32px;top:58px}
.s5 .tt h2{margin:0;font-size:64px;line-height:66px;font-weight:900;letter-spacing:-.05em;color:var(--title);text-shadow:0 4px 0 var(--title-sh)}
.s5 .tt p{margin:10px 0 0;font-size:15px;line-height:22px;font-weight:700}
.s5 .bt{position:absolute;left:32px;top:256px;display:flex;gap:12px;align-items:flex-start}
.s5 .bt b{display:block;height:52px;line-height:52px;border-radius:26px;text-align:center;font-weight:900}
.s5 .go{width:168px;font-size:20px;background:var(--btn);color:var(--on-btn);box-shadow:0 5px 0 var(--btn-sh)}
.s5 .re{width:108px;font-size:15px;background:var(--btn2);color:var(--on-btn2);box-shadow:0 5px 0 var(--btn2-sh)}
.s5 .src{position:absolute;left:32px;bottom:9px;font-size:11px;line-height:16px;font-weight:600;color:var(--on-hill)}
"""
    roles = {'sky1': '하늘 위쪽', 'sky2': '하늘 아래쪽', 'star': '별과 별똥별', 'orb': '달이나 해', 'hill1': '앞 언덕', 'hill2': '뒤 언덕',
             'title': '게임 이름', 'title-sh': '이름의 그림자', 'ink': '한 줄 소개', 'ch': '우체부 몸', 'cap': '모자', 'bag': '가방', 'face': '눈, 입, 테두리',
             'btn': '시작 단추', 'on-btn': '시작 단추 글자', 'btn-sh': '시작 단추 그림자', 'btn2': '이어하기 단추', 'on-btn2': '이어하기 글자', 'btn2-sh': '이어하기 그림자',
             'chip': '위쪽 작은 칸', 'on-chip': '작은 칸 글자', 'on-hill': '언덕 위 작은 글자'}
    V = [
        dict(name='한낮 사탕', lever='채도(모두 높임)', says='화면 전체가 "신난다"고 말한다. 노랑 단추가 파란 하늘과 가장 멀어 시작하기가 바로 보인다.',
             why='하늘, 언덕, 캐릭터, 단추가 모두 채도 높은 원색이다. 단추의 노랑은 넓은 파랑의 반대쪽 색상이라 색상 차이로 튄다.',
             vars={'sky1': '#0d66cf', 'sky2': '#7fd0ff', 'star': '#ffffff', 'orb': '#fff3a3', 'hill1': '#1f9d55', 'hill2': '#6fd35a',
                   'title': '#ffffff', 'title-sh': '#0a3f8a', 'ink': '#ffffff', 'ch': '#ff5d5d', 'cap': '#2447c9', 'bag': '#ffcf33', 'face': '#14142b',
                   'btn': '#ffcf33', 'on-btn': '#3a2500', 'btn-sh': '#c98f00', 'btn2': '#ffffff', 'on-btn2': '#0a2a4d', 'btn2-sh': '#9cc4ea',
                   'chip': '#0a3f8a', 'on-chip': '#ffffff', 'on-hill': '#04210f'},
             env=['밝은 방', '햇빛 아래'], image=['캐릭터', '삽화'], context=['놀이'],
             avoid='오래 붙들고 하는 차분한 퍼즐. 채도 높은 면이 넓어 금방 눈이 지친다.'),
        dict(name='밤하늘', lever='밝기 대비(어두운 하늘에 빛)', says='모험이 시작될 것 같은 설렘. 눈은 노란 이름과 달로 먼저 가고, 민트 단추는 그다음이다.',
             why='하늘이 어둡고 별, 이름, 단추만 밝다. 밝은 것이 몇 곳뿐이라 그 사이로 눈이 차례대로 옮겨 간다.',
             vars={'sky1': '#0d1445', 'sky2': '#1d3a8a', 'star': '#fff6c9', 'orb': '#ffe9a8', 'hill1': '#0a2233', 'hill2': '#15405a',
                   'title': '#ffe27a', 'title-sh': '#05082a', 'ink': '#dfe6ff', 'ch': '#ff8fa3', 'cap': '#7ee0c3', 'bag': '#ffe27a', 'face': '#0a0d30',
                   'btn': '#7ee0c3', 'on-btn': '#06302a', 'btn-sh': '#2e9c82', 'btn2': '#27347a', 'on-btn2': '#ffffff', 'btn2-sh': '#111a52',
                   'chip': '#27347a', 'on-chip': '#ffffff', 'on-hill': '#a9c0d2'},
             env=['어두운 화면'], image=['캐릭터', '삽화'], context=['놀이'],
             avoid='햇빛 드는 교실의 태블릿. 어두운 화면에 얼굴이 비쳐 잘 안 보인다.'),
        dict(name='파스텔 낮잠', lever='채도(낮추고 밝게)', says='순하고 어린 느낌. 다만 단추가 바탕과 비슷하게 옅어 "여기를 눌러"가 가장 약하다.',
             why='모든 면이 밝고 채도가 낮다. 면끼리 밝기 차이가 작아 어느 것도 튀지 않는다. 글자만 짙게 해서 읽히게 했다.',
             vars={'sky1': '#ffe3ec', 'sky2': '#fff6d9', 'star': '#ffb8cd', 'orb': '#ffffff', 'hill1': '#bfe8d4', 'hill2': '#dcf3cb',
                   'title': '#7a4a6a', 'title-sh': '#ffffff', 'ink': '#6b5060', 'ch': '#ffb3a0', 'cap': '#a9c8f5', 'bag': '#ffe39a', 'face': '#5a4050',
                   'btn': '#ffb3c6', 'on-btn': '#5a2038', 'btn-sh': '#e58aa3', 'btn2': '#ffffff', 'on-btn2': '#6b5060', 'btn2-sh': '#e8c6d2',
                   'chip': '#ffffff', 'on-chip': '#6b5060', 'on-hill': '#2f5a48'},
             env=['밝은 방'], image=['캐릭터', '삽화'], context=['놀이', '계절'],
             avoid='단추를 빨리 찾아야 하는 첫 화면과 고학년 남자아이를 겨냥한 게임. 햇빛 아래에서는 면이 모두 하얗게 날아간다.'),
        dict(name='노을', lever='색 온도(따뜻하게)', says='하루의 끝, 마지막 배달 같은 이야기가 생긴다. 신나기보다 뭉클한 쪽이다.',
             why='하늘을 붉은 주황에서 노랑으로 내리고 언덕은 어두운 자두색으로 눌렀다. 따뜻한 색만 있어 시간과 기분이 먼저 전해진다.',
             vars={'sky1': '#c2362b', 'sky2': '#ffb347', 'star': '#ffe9c4', 'orb': '#ffe08a', 'hill1': '#3f1933', 'hill2': '#7a2b4a',
                   'title': '#fff3d6', 'title-sh': '#6e1420', 'ink': '#ffffff', 'ch': '#ffd166', 'cap': '#2b1a4a', 'bag': '#2ec4b6', 'face': '#2b1030',
                   'btn': '#ffd166', 'on-btn': '#4a1d00', 'btn-sh': '#c9952e', 'btn2': '#6e1420', 'on-btn2': '#ffffff', 'btn2-sh': '#460a12',
                   'chip': '#6e1420', 'on-chip': '#ffffff', 'on-hill': '#f3c9d6'},
             env=['밝은 방', '어두운 화면'], image=['캐릭터', '삽화'], context=['놀이', '계절'],
             avoid='오름 빨강처럼 빨강에 뜻이 있는 화면 옆. 밝고 가벼운 놀이를 약속하는 게임에도 무겁다.'),
    ]
    return dict(id='s5', what='초등학생 게임 첫 화면(지어낸 게임)', facts='지어낸 것',
                title="처음 켠 아이의 눈이 '시작하기'로 바로 가는 색은 어느 것인가",
                verdict='우리 의견: 단추가 가장 빨리 보이는 것은 1번. 2번은 설렘, 4번은 이야기가 생긴다. 3번은 순하지만 단추가 약하다.',
                body=body, css=css, roles=roles, variants=V)


# ───────────────────────── s6 잡지 표지(지어낸 호) ─────────────────────────
def s6():
    blocks = [(8, 232, 30, 58, 2), (42, 206, 26, 84, 3), (72, 244, 34, 46, 2), (110, 190, 24, 100, 3), (138, 226, 30, 64, 2),
              (172, 250, 22, 40, 3), (198, 214, 34, 76, 2), (236, 238, 26, 52, 3), (266, 200, 30, 90, 2)]
    bl = ''.join(f'<rect class="b{c}" x="{x}" y="{y}" width="{w}" height="{h}"/>' for x, y, w, h, c in blocks)
    front = (f'<svg class="il" width="312" height="180" viewBox="0 120 312 180" role="img" aria-label="해와 도시와 길">'
             f'<circle class="sun" cx="196" cy="206" r="74"/>{bl}'
             f'<path class="pa" d="M-10 296 C40 262 70 300 118 270 S190 262 232 276 S290 258 322 268"/>'
             f'<rect class="gr" x="0" y="290" width="312" height="10"/></svg>')
    back = (f'<svg class="il2" width="328" height="230" viewBox="0 0 328 230" role="img" aria-label="길이 이어지는 뒷면">'
            f'<circle class="sun" cx="56" cy="212" r="132"/>'
            f'<path class="pa" d="M-10 150 C60 110 100 170 170 140 S270 110 338 128"/></svg>')
    code = ''.join(f'<i style="width:{w}px;margin-right:{g}px"></i>' for w, g in ((2, 2), (1, 1), (3, 2), (1, 2), (2, 1), (1, 3), (3, 1), (1, 2), (2, 2), (1, 1), (2, 3), (3, 1), (1, 2), (2, 0)))
    body = (f'<div class="bk">{back}<div class="nx"><span>다음 호 · 2027 봄</span><b>비 오는 날의<br>정류장</b></div>'
            f'<div class="nt">「사이」는 색 견주기를 위해<br>지어낸 잡지입니다.</div><div class="bc">{code}</div></div>'
            f'<div class="sp"><span>사이 12 · 2026 겨울 · 느리게 걷는 도시</span></div>'
            f'<div class="fr"><div class="top"><span>걷는 사람의 잡지</span><b>12호 · 2026 겨울</b></div>'
            f'<h2>사이</h2>{front}'
            f'<h3>느리게 걷는 도시</h3>'
            f'<ul><li>지도 없이 걷는 골목 열두 곳</li><li>신호등이 긴 동네가 살기 좋을까</li><li>겨울 산책의 옷차림</li></ul>'
            f'<div class="pr">12,000원 · 지어낸 호</div></div>')
    css = """
.s6{background:var(--bg)}
.s6 .bk{position:absolute;left:0;top:0;width:328px;height:410px;background:var(--bg2);color:var(--on2)}
.s6 .sp{position:absolute;left:328px;top:0;width:16px;height:410px;background:var(--spine);color:var(--on-spine);display:flex;align-items:center;justify-content:center}
.s6 .sp span{writing-mode:vertical-rl;font-size:11px;line-height:16px;font-weight:700;letter-spacing:.04em;white-space:nowrap}
.s6 .fr{position:absolute;left:344px;top:0;width:312px;height:410px;color:var(--ink)}
.s6 .top{display:flex;justify-content:space-between;align-items:center;margin:16px 18px 0;height:20px;font-size:11.5px;font-weight:600;color:var(--sub)}
.s6 .top b{background:var(--key);color:var(--on-key);font-size:11.5px;line-height:20px;padding:0 8px;border-radius:10px;font-weight:800}
.s6 h2{margin:0 0 0 14px;font-size:92px;line-height:92px;height:88px;font-weight:900;letter-spacing:-.06em}
.s6 .il{display:block;position:absolute;left:0;top:120px}
.s6 .sun{fill:var(--s1)}
.s6 .b2{fill:var(--s2)}
.s6 .b3{fill:var(--s3)}
.s6 .gr{fill:var(--s2)}
.s6 .pa{fill:none;stroke:var(--path);stroke-width:5;stroke-linecap:round}
.s6 h3{position:absolute;left:18px;top:308px;margin:0;font-size:22px;line-height:28px;font-weight:800;letter-spacing:-.03em}
.s6 ul{position:absolute;left:18px;top:339px;margin:0;padding:0;list-style:none;font-size:12px;line-height:17px;color:var(--sub)}
.s6 .pr{position:absolute;right:16px;top:383px;font-size:11px;line-height:16px;font-weight:700;color:var(--sub);white-space:nowrap}
.s6 .il2{display:block;position:absolute;left:0;top:180px}
.s6 .nx{position:absolute;left:22px;top:22px}
.s6 .nx span{display:block;font-size:11.5px;line-height:18px;font-weight:700;color:var(--sub2)}
.s6 .nx b{display:block;margin-top:4px;font-size:27px;line-height:32px;font-weight:800;letter-spacing:-.03em}
.s6 .nt{position:absolute;left:22px;top:118px;font-size:11.5px;line-height:17px;color:var(--sub2)}
.s6 .bc{position:absolute;right:16px;bottom:16px;width:62px;height:38px;padding:6px 7px;background:var(--code-bg);display:flex}
.s6 .bc i{display:block;height:26px;background:var(--code)}
"""
    roles = {'bg': '앞표지 바탕', 'bg2': '뒤표지 바탕', 'spine': '책등', 'on-spine': '책등 글자', 'ink': '앞표지 큰 글자', 'sub': '앞표지 작은 글자',
             'on2': '뒤표지 큰 글자', 'sub2': '뒤표지 작은 글자', 's1': '해', 's2': '건물과 땅', 's3': '건물(둘째 색)', 'path': '길',
             'key': '호수 이름표', 'on-key': '이름표 글자', 'code-bg': '바코드 바탕', 'code': '바코드 줄'}
    V = [
        dict(name='흑백에 빨간 해', lever='강조의 넓이(한 곳만)', says='눈이 빨간 해로 갔다가 바로 제호 "사이"로 올라간다. 단정하고 오래된 잡지처럼 보인다.',
             why='채도 있는 색은 해 하나뿐이고 나머지는 흑백이다. 색이 있는 넓이가 작아서 그 한 곳이 표지의 중심이 된다.',
             vars={'bg': '#f4f4f2', 'bg2': '#111111', 'spine': '#111111', 'on-spine': '#f4f4f2', 'ink': '#111111', 'sub': '#4d4d4b',
                   'on2': '#f4f4f2', 'sub2': '#b5b5b1', 's1': '#ff3b1f', 's2': '#111111', 's3': '#b4b4b0', 'path': '#f4f4f2',
                   'key': '#111111', 'on-key': '#ffffff', 'code-bg': '#ffffff', 'code': '#111111'},
             env=['종이', '밝은 방'], image=['삽화', '글자만'], context=['고급', '차분한 보고'],
             avoid='화려한 표지가 줄지어 선 가판대의 아래 칸. 멀리서는 흑백 덩어리로만 보인다.'),
        dict(name='두 색 인쇄', lever='채도와 색상 대비(분홍과 파랑)', says='젊고 시끄럽다. 독립 잡지처럼 보이고, 넷 가운데 멀리서 가장 먼저 눈에 걸린다.',
             why='채도 높은 분홍과 파랑 두 잉크만 쓰고 검정을 뺐다. 글자까지 파랑이라 두 색이 서로를 밀어 올린다.',
             vars={'bg': '#f6f4ec', 'bg2': '#1f3fff', 'spine': '#ff4f8b', 'on-spine': '#0b1466', 'ink': '#1b2bd6', 'sub': '#2a39b8',
                   'on2': '#ffffff', 'sub2': '#dfe4ff', 's1': '#ff4f8b', 's2': '#1f3fff', 's3': '#ff9fc0', 'path': '#f6f4ec',
                   'key': '#ff4f8b', 'on-key': '#0b1466', 'code-bg': '#ffffff', 'code': '#0b1466'},
             env=['종이', '햇빛 아래'], image=['삽화'], context=['놀이', '설득'],
             avoid='"느리게"라는 이번 호 주제를 조용히 전하고 싶을 때. 색이 내용보다 빠르다.'),
        dict(name='검정에 금빛', lever='밝기 대비(어둡게, 색은 하나)', says='값비싼 한정판처럼 보인다. 걷기 잡지라기보다 호텔 방에 놓인 책 같다.',
             why='바탕을 거의 검정으로 내리고 채도 낮은 금빛 하나만 밝게 두었다. 밝은 넓이가 작아 귀하게 보이는 대신 가볍게 집어 들기는 어렵다.',
             vars={'bg': '#0e0e10', 'bg2': '#17171a', 'spine': '#c9a45c', 'on-spine': '#0e0e10', 'ink': '#efe6d2', 'sub': '#b3aa96',
                   'on2': '#efe6d2', 'sub2': '#a39a86', 's1': '#c9a45c', 's2': '#2c2c31', 's3': '#3d3d44', 'path': '#efe6d2',
                   'key': '#c9a45c', 'on-key': '#0e0e10', 'code-bg': '#efe6d2', 'code': '#0e0e10'},
             env=['종이', '어두운 화면'], image=['물건', '삽화'], context=['고급'],
             avoid='누구나 집어 드는 동네 잡지, 어린 독자. 어두운 면은 인쇄하면 지문이 남는다.'),
        dict(name='겨울 아침', lever='색 온도(차갑게, 한 점만 따뜻하게)', says='이번 호의 계절이 먼저 읽힌다. 찬 공기 속의 주황 길 하나가 "걷는다"를 말한다.',
             why='바탕과 건물을 모두 차갑고 채도 낮은 푸른 회색으로 두고, 길과 이름표에만 따뜻한 주황을 썼다. 온도 차이가 길을 주인공으로 만든다.',
             vars={'bg': '#dde6ef', 'bg2': '#16284a', 'spine': '#16284a', 'on-spine': '#dde6ef', 'ink': '#14213d', 'sub': '#3f4f6a',
                   'on2': '#e8eef5', 'sub2': '#a9b8cf', 's1': '#ffffff', 's2': '#8fa6c2', 's3': '#5f7ba3', 'path': '#f08a24',
                   'key': '#f08a24', 'on-key': '#14213d', 'code-bg': '#ffffff', 'code': '#14213d'},
             env=['종이', '밝은 방'], image=['삽화'], context=['계절', '설명'],
             avoid='여름호와 가을호. 내림 파랑의 뜻이 있는 금융 지면에도 맞지 않는다.'),
    ]
    return dict(id='s6', what='잡지 표지(지어낸 호, 펼친 앞뒤 표지)', facts='지어낸 것',
                title='같은 표지가 어느 색에서는 동네 잡지로, 어느 색에서는 한정판으로 보이나',
                verdict='우리 의견: 이번 호 주제(겨울, 느리게)에는 4번, 가판대에서 눈에 띄려면 2번. 1번은 단정하고, 3번은 값비싸 보이지만 주제와 멀다.',
                body=body, css=css, roles=roles, variants=V)


SETS = [f() for f in (s1, s2, s3, s4, s5, s6)]
