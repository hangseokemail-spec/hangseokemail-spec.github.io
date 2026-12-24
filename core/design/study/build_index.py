#!/usr/bin/env python3
"""디자인 연구 골라 보기 한 장(index.html)을 만든다.  쓰기: python3 build_index.py [연구 폴더]
읽는 것: elements/*/card.json, specimens/{app,ppt,game,mag}/*, ai-tells/best/*(세 판을 버틴 발표 자료), frames/*(작품 한 벌의 틀), teams/*/grid-제안.json
카드가 늘거나 바뀌면 다시 돌린다. 자료는 파일 안에 JSON으로 들어가고 그림은 상대 경로로 필요할 때만 부른다."""
import json, re, sys, colorsys
from pathlib import Path
from urllib.parse import quote
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE
TEXTFIT = [p for p in (ROOT.parents[1] / 'ui/textfit.js' if len(ROOT.parents) > 1 else HERE / '-',
                       Path('/home/user/hangseokemail-spec.github.io/core/ui/textfit.js')) if p.is_file()]
SIT = ['glance', 'decide', 'explore', 'read', 'report', 'teach', 'persuade', 'stage', 'play']
CON = ['one', 'compare', 'trend', 'rank', 'part', 'process', 'relation', 'place', 'range', 'list', 'text', 'image']
warn = []


def lum(c):
    f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = (f(v / 255) for v in c)
    return .2126 * r + .7152 * g + .0722 * b


def ink(c):
    return '#ffffff' if 1.05 / (lum(c) + .05) > (lum(c) + .05) / .0535 else '#111417'


def cloth(p):
    """책등의 색: 실물에서 가장 넓은 색과, 그 밖에 가장 선명한 색 하나."""
    q = Image.open(p).convert('RGB').resize((120, 90)).quantize(12)
    pal, n = q.getpalette(), 120 * 90
    cs = sorted(((k / n, tuple(pal[i * 3:i * 3 + 3])) for k, i in q.getcolors()), reverse=True)
    sat = lambda c: colorsys.rgb_to_hls(*(v / 255 for v in c))[2] * (1 - abs(2 * colorsys.rgb_to_hls(*(v / 255 for v in c))[1] - 1))
    base = cs[0][1]
    if sat(base) < .12:  # 회색 받침 위에 놓인 표지는 표지의 색을 쓴다
        wide = [c for s, c in cs if s > .1 and sat(c) > .3]
        base = wide[0] if wide else base
    far = lambda c: sum(abs(a - b) for a, b in zip(c, base)) > 90
    acc = max((c for s, c in cs if s > .004 and far(c)), key=sat, default=(90, 96, 102))
    h = lambda c: '#%02x%02x%02x' % c
    return [h(base), ink(base), h(acc), ink(acc)]


def rel(p):
    return quote(str(p.relative_to(ROOT)))


def pics(paths):
    out = []
    for p in sorted(paths, key=lambda p: int(re.search(r'(\d+)$', p.stem)[1])):
        with Image.open(p) as im:
            out.append([rel(p), *im.size])
    return out


items = []
for f in sorted(ROOT.glob('elements/*/card.json')):
    try:
        d = json.loads(f.read_text())
    except ValueError as e:
        warn.append(f'{f.parent.name}: card.json을 읽지 못함 {e}')
        continue
    b = f.parent
    it = {k: d.get(k) or '' for k in ('name', 'field', 'use', 'avoid', 'site', 'url', 'why', 'first', 'again', 'measured')}
    it.update(id=b.name, sit=[s for s in d.get('sit', []) if s in SIT], con=[c for c in d.get('con', []) if c in CON],
              seen=bool(d.get('seen')), vals=[[k, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)] for k, v in d.get('values', {}).items()])
    it['name'] = re.sub(r'\s*\(벗어나는 순서 \d+\)$', '', it['name'])
    slides = pics(b.glob('demo-*.jpg'))
    if (b / 'demo.html').is_file():
        it['live'] = rel(b / 'demo.html')
    if (b / 'demo.jpg').is_file():
        it['pics'] = [[rel(b / 'demo.jpg'), *Image.open(b / 'demo.jpg').size]]
    elif slides:
        it['pics'] = slides
    if (b / 'demo.pptx').is_file():
        it['file'] = rel(b / 'demo.pptx')
    if not it.get('pics') and not it.get('live'):
        warn.append(f'{b.name}: 실물이 없어 뺌')
        continue
    items.append(it)
names = {i['id']: i['name'] for i in items}

for kind in ('app', 'ppt', 'game', 'mag'):
    for b in sorted((ROOT / 'specimens' / kind).glob('*')):
        if not b.is_dir() or b.name[0] in '._':
            continue
        n = json.loads((b / 'note.json').read_text()) if (b / 'note.json').is_file() else {}
        # 한 폴더에 1.html, 2.html처럼 시안이 여럿이면 하나씩 따로 올린다
        many = sorted(p for p in b.glob('*.html') if p.stem.isdigit())
        for html in many or [b / 'index.html']:
            v = n.get('시안', {}).get(html.name, {}) if many else {}
            sit = str(n.get('상황', '')).split('.')[0].split(':')[0].strip()
            sit = sit if sit in SIT else {'game': 'play', 'mag': 'stage' if b.name.startswith(('seokonomy', 'nova-2')) else 'read'}.get(kind, 'glance')
            it = dict(id=kind + '/' + b.name + (f'-{html.stem}' if many else ''), field=kind, sit=[sit], con=[], spec=1, live='', pics=[], vals=[])
            t = re.search(r'<title>([^<]+)', html.read_text()) if html.is_file() else None
            topic = re.sub(r'\(.*?\)', '', str(n.get('내용', ''))).strip()
            it['name'] = t[1].strip() if t else f"{topic}: {n.get('물음', '')}"
            if html.is_file():
                it['live'] = rel(html)
            shot = b / (f'{html.stem}.jpg' if many else 'shot.jpg')
            if shot.is_file():
                it['pics'] = [[rel(shot), *Image.open(shot).size]]
            elif kind == 'ppt':
                it['pics'] = pics(b.glob('p-*.jpg'))
            if (b / 'deck.pptx').is_file():
                it['file'] = rel(b / 'deck.pptx')
            if not it['pics'] and not it['live']:
                warn.append(f'{kind}/{b.name}: 장 그림이 아직 없어 뺌')
                continue
            els = v.get('els') or n.get('els') or []
            it['els'] = [e for e in els if e in names]
            it['use'] = n.get('물음') or n.get('지면', '')
            weak = n.get('약한 점') or n.get('지는 곳') or ''
            it['avoid'] = weak if isinstance(weak, str) else ' '.join(weak)
            for k in ('짜임', '첫눈', '누름 수', '다른 상황 판과 무엇이 다른가', '바꾼 것', '첫 1초', '다시 펼칠 까닭', '바꾼 것과 이유', '바깥 평가로 고침', '장마다 하는 일'):
                x = v.get(k) or n.get(k)
                if isinstance(x, list):
                    it['vals'] += [[f'{i}장' if k.startswith('장마다') else f'{k} {i}', s] for i, s in enumerate(x, 1)]
                elif x:
                    it['vals'].append([k, str(x)])
            items.append(it)

# 상 받은 작품과 세 판을 이어 버틴 발표 자료(L팀). 장마다 버틴 것만 deck.pptx에 있다
BEST = {'신제품': ('persuade', '주전자는 가만히 있고 해만 돈다', '비교표와 소음, 무게가 빠졌다. 실제로 쓰려면 뒤에 표 한 장을 붙인다'),
        '회사소개': ('persuade', '네 장 모두 판지가 주인공이다', '연락할 곳과 정할 것을 담은 4장은 다섯 번 고쳐도 져서 뺐다'),
        '사업보고': ('report', '빵과 접시가 곧 숫자다', '정할 것을 담은 4장은 다섯 번 고쳐도 져서 뺐다. 사업보고 2장의 숫자는 도형이라 값을 바꾸면 다시 그려야 한다'),
        '수업': ('teach', '빛을 받은 것만 보인다', '표지는 다섯 번 고쳐도 져서 뺐다. 물관과 체관, 확인 문제도 빠졌다'),
        '연구발표': ('report', '노랑은 볕, 검정은 그늘. 덮인 넓이가 그늘 비율이다', '표지는 온전히 놓은 재즈 포스터에 졌다. 벤치 수치와 분석 방법이 빠졌다'),
        '행사안내': ('stage', '강이 숫자와 차트와 시간표가 된다', '표지는 온전히 놓은 재즈 포스터에 졌다. 구역 넷과 오는 길이 빠졌다')}
for n, (sit, idea, weak) in BEST.items():
    b = ROOT / 'ai-tells/best' / n
    shots = [p for p in b.glob('*.jpg') if p.stem.isdigit()]
    if shots:
        items.append(dict(id='best/' + n, name=f'{n}: {idea}', field='ppt', sit=[sit], con=[], spec=1, live='', use=idea, avoid=weak, els=[],
                          pics=pics(shots), file=rel(b / 'deck.pptx'), vals=[['시험', '상 받은 작품과 이름을 가리고 견준 세 판을 이어 버텼다. 심판이 AI라서 훌륭하다는 증거는 아니다'], ['폴더', f'ai-tells/best/{n}']]))

# 작품 한 벌의 틀. 상황과 내용이 없으므로 '완성본·틀' 줄에만 선다
for f in sorted(ROOT.glob('frames/*/card.json')):
    d, b = json.loads(f.read_text()), f.parent
    shots = list(b.glob('demo-*.jpg')) or None
    p = pics(shots) if shots else [[rel(b / 'demo.jpg'), *Image.open(b / 'demo.jpg').size]] if (b / 'demo.jpg').is_file() else []
    if not p:
        warn.append(f'{b.name}: 틀 그림이 없어 뺌')
        continue
    c, g = d.get('color') or {}, d.get('grid') or {}
    vals = [['색', ', '.join(f"{x.get('role')} {x.get('hex')} {x.get('area')}%" for x in c.get('roles', []))], ['섞는 법', c.get('mix', '')],
            ['끝까지 유지하는 것', ', '.join(x.get('what', '') for x in d.get('keep', []))], ['장마다 바뀌는 것', ', '.join(map(str, d.get('change', [])))],
            ['뼈대', ' · '.join(str(g[k]) for k in ('ratio', 'margin', 'split') if g.get(k))]]
    it = dict(id=b.name, name=d['name'], field=d['field'], sit=[], con=[], fr=1, site=d.get('site', ''), url=d.get('url', ''), seen=bool(d.get('seen')),
              use=d.get('use', ''), avoid=d.get('avoid', ''), measured=d.get('measured', ''), pics=p, vals=[[k, str(v)] for k, v in vals if v])
    if (b / 'demo.html').is_file():
        it['live'] = rel(b / 'demo.html')
    if (b / 'demo.pptx').is_file():
        it['file'] = rel(b / 'demo.pptx')
    items.append(it)

seen_n = {}
for it in items:  # 이름이 같은 완성본은 판 번호로 가르고, 작업 메모는 화면에 내지 않는다
    if it.get('spec'):
        it['avoid'] = re.sub(r'\s*\[팀장[^\]]*\].*$', '', it['avoid'], flags=re.S)
        seen_n.setdefault(it['name'], []).append(it)
for same in seen_n.values():
    if len(same) > 1:
        for n, it in enumerate(same, 1):
            it['name'] += f' {n}판'
for it in items:
    it['c'] = cloth(ROOT / __import__('urllib.parse').parse.unquote(it['pics'][0][0])) if it.get('pics') else ['#2b3138', '#ffffff', '#e8b923', '#111417']

grid = {}
for g in sorted(ROOT.glob('teams/*/grid-제안.json')):
    for k, v in json.loads(g.read_text()).items():
        if '×' in k and isinstance(v, dict):
            f = {'A': 'app', 'B': 'ppt', 'C': 'game', 'D': 'mag'}.get(g.parent.name, 'all')
            ids = [e for e in [v.get('first'), *(v.get('also') or [])] if e in names]
            lost = [e for e in [v.get('first'), *(v.get('also') or [])] if e and e not in names]
            if lost:
                warn.append(f'{g.parent.name} {k}: 없는 카드 {lost}')
            grid.setdefault(k.replace('×', '.'), []).append([f, ids, v.get('never', '')])

data = json.dumps({'items': items, 'grid': grid}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
fit = TEXTFIT[0].read_text().replace('</script', '<\\/script') if TEXTFIT else ''
if not fit:
    warn.append('textfit.js를 찾지 못함: 글자 맞춤 없이 만듦')
PAGE = r'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>디자인 뱅크, 골라 보기</title>
<style>
*{box-sizing:border-box;margin:0}
:root{--bg:#e8ebec;--ink:#14181b;--mid:#4b5459;--line:#aeb7bb;--on:#d3331a;--ez:cubic-bezier(.22,1,.36,1)}
html,body{height:100%;overflow:hidden;background:var(--bg);color:var(--ink);font:17px/1.5 Pretendard,"Pretendard Variable",-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all;-webkit-text-size-adjust:100%}
button,a{font:inherit;color:inherit;background:none;border:0;padding:0;text-align:left;cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent}
:focus-visible{outline:3px solid var(--on);outline-offset:-3px}
#app{width:1366px;height:1024px;position:relative;transform-origin:0 0;overflow:hidden}
#left{position:absolute;left:24px;top:24px;width:464px;height:976px;display:flex;flex-direction:column}
#left h1{font-size:28px;line-height:1.25;font-weight:800;letter-spacing:-.02em}
#fld{display:flex;margin:14px 0 6px;border-bottom:1px solid var(--ink)}
#fld button{flex:1 1 auto;height:46px;color:var(--mid);text-align:center;font-weight:500;border-bottom:4px solid transparent;white-space:nowrap}
#fld button b{font-weight:500;font-variant-numeric:tabular-nums}
#fld [aria-pressed=true]{color:var(--ink);font-weight:800;border-color:var(--ink)}
#map{display:grid;grid-template-columns:68px repeat(9,44px);grid-auto-rows:48px}
#map button{display:grid;place-items:center;font-variant-numeric:tabular-nums}
#map .c{font-weight:600}
#map .r{place-items:center start;white-space:nowrap}
#map .h{color:var(--mid);font-weight:500}
#map .in{color:var(--ink);font-weight:800;box-shadow:inset 0 -3px var(--ink)}
#map .r.in{box-shadow:inset 3px 0 var(--ink);padding-left:9px}
#map .no{cursor:default}
#map .pick{background:var(--on)!important;color:#fff!important;font-weight:800;font-size:21px}
#map .sp{margin-top:0;border-top:1px solid var(--ink)}
#never{margin-top:auto;border-top:1px solid var(--ink);padding-top:10px}
#never b{display:block;font-weight:800}
#right{position:absolute;left:512px;top:24px;width:830px;height:976px}
#head{height:104px;display:flex;gap:20px;align-items:flex-start}
#head div{flex:1;min-width:0}
#kick{color:var(--mid);white-space:nowrap}
#name{font-size:29px;line-height:1.22;font-weight:800;letter-spacing:-.022em}
.go{flex:none;height:48px;padding:0 20px;background:var(--ink);color:#fff;font-weight:700;white-space:nowrap;display:inline-flex;align-items:center}
#pic{position:absolute;top:112px;left:0;width:830px;height:623px;display:flex;gap:8px;cursor:zoom-in}
.stage{position:relative;overflow:hidden}
.main{position:absolute;left:0;top:0;overflow:hidden;background:#cfd5d8}
.main img,.main iframe{display:block;width:100%;height:100%;border:0}
.th{position:absolute;overflow:hidden;background:#cfd5d8}
.th img{width:100%;height:100%;display:block}
.th[aria-pressed=true]{outline:4px solid var(--on);outline-offset:-4px}
.say{position:absolute;font-size:22px;line-height:1.4;font-weight:600}
#shelf{position:absolute;left:0;bottom:0;width:830px;height:229px;display:flex;align-items:flex-end;gap:2px;border-bottom:3px solid var(--ink)}
.bk{height:212px;flex:none;display:flex;min-width:50px;position:relative;transition:height .1s var(--ez)}
.bk .sp{height:100%;display:block;position:relative;min-width:50px;flex:none;overflow:hidden}
.bk .t{display:block;height:180px;width:max-content;writing-mode:vertical-rl;text-orientation:mixed;padding:9px 6px 6px;line-height:21px;font-weight:700;margin:0 auto;letter-spacing:-.01em}
.bk .t i{font-style:normal;font-weight:400;display:block}
.bk .t u{text-decoration:none;text-combine-upright:all;-webkit-text-combine:horizontal}
.bk .f{position:absolute;left:0;right:0;bottom:0;height:32px;line-height:32px;text-align:center;font-weight:600;padding:0 6px;white-space:nowrap}
.bk .cv{flex:1;min-width:0;background-size:cover;background-position:0 0}
.bk.on{height:226px}
.bk.on .t{margin-top:14px}
.bk.on:after{content:"";position:absolute;inset:0 0 auto 0;height:7px;background:var(--on)}
.near{writing-mode:vertical-rl;height:212px;width:44px;flex:none;line-height:44px;color:var(--mid);text-align:center;white-space:nowrap}
#more{height:212px;width:58px;flex:none;margin-left:auto;display:grid;place-content:center;text-align:center;font-weight:700;line-height:1.35;border:1px solid var(--ink)}
/* 크게 보기 */
#big{position:absolute;inset:0;background:var(--bg);display:none}
#big.open{display:block}
#bar{position:absolute;left:24px;right:24px;top:16px;height:52px;display:flex;align-items:center;gap:20px}
#bar h2{flex:1;font-size:24px;line-height:1.1;font-weight:800;letter-spacing:-.022em}
#bar .x{height:48px;font-weight:700;white-space:nowrap;border:1px solid var(--ink);padding:0 16px}
#show{position:absolute;left:24px;top:82px;width:900px;height:675px;transform-origin:0 0}
#show iframe{position:absolute;left:0;top:0;width:1366px;height:1024px;transform-origin:0 0;border:0;background:#fff}
#under{position:absolute;left:24px;top:772px;width:900px;height:236px;display:flex;border-top:1px solid var(--ink)}
#under section{padding:10px 18px 0;border-left:1px solid var(--line)}
#under section:first-child{padding-left:0;border:0}
#under h3,#side h3{font-size:17px;font-weight:800}
#under a{display:inline-flex;align-items:center;min-height:44px;font-weight:700;text-decoration:underline;text-underline-offset:4px}
#side{position:absolute;left:948px;top:82px;width:394px;height:926px;border-top:1px solid var(--ink)}
#vals{height:858px;overflow:hidden;padding-top:10px}
#vals dl{border-bottom:1px solid var(--line);padding:7px 0 8px}
#vals dl:last-child{border:0}
#vals .sw{white-space:nowrap}
#vals dt{font-weight:800}
#vals dd i{display:inline-block;width:15px;height:15px;margin-right:4px;vertical-align:-2px;border:1px solid #14181b55}
#pg{position:absolute;left:0;right:0;bottom:0;height:52px;display:flex;gap:10px}
#pg button{height:52px;font-weight:700;padding:0 16px;border:1px solid var(--ink)}
#pg .go{border:0;flex:1;justify-content:center}
.lnk{display:flex;min-height:44px;align-items:center;width:100%;font-weight:700;text-decoration:underline;text-underline-offset:4px;line-height:1.3}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
</style></head><body>
<div id="app">
 <div id="left">
  <h1>디자인 뱅크</h1>
  <p style="margin:4px 0 6px;font-size:19px;line-height:1.4">누구에게 무엇을 보일지 고르면<br>맞는 디자인이 나옵니다</p>
  <p style="margin:0 0 10px;font-size:15px"><a href="work" style="color:inherit">하는 일로 찾기</a>　<a href="art" style="color:inherit">갈래별로 보기</a>　<a href="teams/M/sheet/" style="color:inherit">캐릭터 110명</a>　<a href="teams/P/fonts/" style="color:inherit">글꼴 고르기</a></p>
  <div id="fld" role="group" aria-label="분야"></div>
  <div id="map" role="group" aria-label="상황과 내용별 장수"></div>
  <div id="never"></div>
 </div>
 <div id="right">
  <div id="head"><div><p id="kick"></p><p id="name"></p></div><button class="go" id="open"></button></div>
  <div id="pic" class="stage"></div>
  <div id="shelf"></div>
 </div>
 <div id="big" role="dialog" aria-modal="true">
  <div id="bar"><button class="x" id="back">돌아가기</button><h2></h2><button class="x" id="next">다음 디자인</button></div>
  <div id="show" class="stage"></div>
  <div id="under"></div>
  <div id="side"><div id="vals"></div><div id="pg"></div></div>
 </div>
</div>
<script id="data" type="application/json">/*DATA*/</script>
<script>
(()=>{
const $=s=>document.querySelector(s),D=JSON.parse($('#data').textContent),A=D.items,G=D.grid,BY=Object.fromEntries(A.map(i=>[i.id,i]));
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const SIT={glance:['훑기','매일 몇 초 훑는 사람에게'],decide:['결정','하나를 정하려는 사람에게'],explore:['탐색','궁금해서 파고드는 사람에게'],read:['읽기','혼자 읽는 사람에게'],report:['보고','이미 아는 회의 참석자에게'],teach:['설명','처음 듣는 사람에게'],persuade:['설득','마음을 움직이고 싶은 사람에게'],stage:['무대','멀리서 보는 사람에게'],play:['놀이','놀면서 만지는 사람에게']};
const CON={one:['숫자','숫자 하나를'],compare:['비교','둘 이상의 차이를'],trend:['변화','시간에 따른 변화를'],rank:['순위','순위를'],part:['비중','전체 속 비중을'],process:['과정','순서와 과정을'],relation:['관계','관계와 구조를'],place:['위치','위치와 지도를'],range:['범위','확률과 범위를'],list:['목록','목록과 상태를'],text:['긴 글','긴 글을'],image:['사진','사진과 물건을'],spec:['완성본','끝까지 만든 완성본과 작품 한 벌의 틀을']};
const FLD={all:'전체',app:'앱',ppt:'발표',game:'게임',mag:'잡지'};
const S={sit:'glance',con:'one',f:'all',id:null,page:0,big:false,sl:0};
const inF=(i,f=S.f)=>f=='all'||i.field==f;
// 칸의 순서: 팀이 첫째로 꼽은 것, 함께 꼽은 것, 나머지
const memo={};
function list(s,c,f=S.f){const k=s+'.'+c+'.'+f;if(memo[k])return memo[k];
 let o=[];
 if(c=='spec')o=A.filter(i=>(i.spec||i.fr)&&(!s||i.sit.includes(s)));
 else{const cells=Object.keys(G).filter(k=>{const[a,b]=k.split('.');return(!s||a==s)&&(!c||b==c)}).flatMap(k=>G[k]);
  const ids=[...cells.map(x=>x[1][0]),...cells.flatMap(x=>x[1].slice(1)),...A.filter(i=>!i.spec&&(!s||i.sit.includes(s))&&(!c||i.con.includes(c))).map(i=>i.id)];
  o=[...new Set(ids)].map(i=>BY[i]).filter(Boolean);
  if(s&&!c)o=o.concat(A.filter(i=>i.spec&&i.sit.includes(s)))}
 return memo[k]=o.filter(i=>inF(i,f))}
const kick=()=>(S.sit?SIT[S.sit][1]+' ':'')+(S.con?CON[S.con][1]+' ':'')+'보일 때';
// 상자 하나에 큰 장과 나머지 장을 가장 크게 앉힌다
function seat(W,H,ar,n){const g=8;let m;
 if(n<2){const h=Math.min(H,W/ar);return{w:h*ar,h,t:[]}}
 const h1=Math.min(H-60,W/ar),w1=h1*ar,w2=Math.min(W-120,H*ar),h2=w2/ar,below=w1>=w2;
 const w=below?w1:w2,h=below?h1:h2,bx=below?[0,h+g,W,H-h-g]:[w+g,0,W-w-g,H];let best=[0];
 for(let c=1;c<=n;c++){const r=Math.ceil(n/c),tw=Math.min((bx[2]-g*(c-1))/c,(bx[3]-g*(r-1))/r*ar);if(tw>best[0])best=[tw,c]}
 const[tw,c]=best,t=[];for(let i=0;i<n;i++)t.push([bx[0]+i%c*(tw+g),bx[1]+Math.floor(i/c)*(tw/ar+g),tw,tw/ar]);return{w,h,t}}
const px=(x,y,w,h)=>`left:${x.toFixed(1)}px;top:${y.toFixed(1)}px;width:${w.toFixed(1)}px;height:${h.toFixed(1)}px`;
function slides(box,i,W,H,big){const P=i.pics,n=P.length,p=P[Math.min(S.sl,n-1)],s=seat(W,H,p[1]/p[2],n);
 box.innerHTML=`<div class="main" style="${px(0,0,s.w,s.h)}"><img alt="${esc(i.name)}" src="${p[0]}"></div>`+
  s.t.map((t,k)=>`<button class="th" data-s="${k}" aria-label="${k+1}번째 장" aria-pressed="${k==S.sl}" style="${px(...t)}"><img alt="" src="${P[k][0]}"></button>`).join('')+
  (!big&&n<2&&H-s.h>70?`<p class="say" style="${px(0,s.h+14,W,H-s.h-14)}">${esc(i.use)}</p>`:'')}
const frame=(i,w)=>`<iframe title="${esc(i.name)}" src="${i.live}" style="transform:scale(${w/1366})"></iframe>`;
const vert=s=>esc(s).replace(/\d+/g,m=>m.length<3?`<u>${m}</u>`:m);
const spine=i=>{const m=i.name.match(/^(.*?)(?: —)(.*)$/);return`<span class="sp" style="background:${i.c[0]};color:${i.c[1]}"><span class="t">${m?vert(m[1])+`<i>${vert(m[2])}</i>`:vert(i.name)}</span><span class="f" style="background:${i.c[2]};color:${i.c[3]}">${i.spec?'완성':i.fr?'틀':FLD[i.field]||'모두'}</span></span>`};
let pages=[[]];
function shelf(keep){const el=$('#shelf'),L=list(S.sit,S.con),W=830;
 // 몇 장 안 되면 같은 상황의 다른 디자인을 이어 꽂는다
 const near=S.con&&S.sit&&L.length<5?list(S.sit,null).filter(i=>!L.includes(i)).slice(0,6):[];
 const all=[...L,...near];
 el.innerHTML=all.map(i=>`<button class="bk" data-id="${i.id}" aria-label="${esc(i.name)}">${spine(i)}</button>`).join('');
 const w={};for(const b of el.children)w[b.dataset.id]=Math.ceil(b.getBoundingClientRect().width/K)+2;
 pages=[[]];let u=0;
 const total=all.reduce((a,i)=>a+w[i.id],0)+(near.length?46:0),room=near.length||total<=W?W:W-62;
 for(const i of all){const e=w[i.id]+(i==near[0]?46:0);if(u+e>room){if(near.length)break;pages.push([]);u=0}pages[pages.length-1].push(i);u+=e}
 if(!keep)S.page=Math.max(0,pages.findIndex(p=>p.some(i=>i.id==S.id)));
 S.page%=pages.length;const P=pages[S.page];
 // 남는 자리에는 책을 돌려 앞면을 보인다
 let left=room-P.reduce((a,i)=>a+w[i.id]+(i==near[0]?46:0),0);const face=new Set;
 for(const i of P)if(i.id!=S.id&&i.pics.length&&left>=150){face.add(i.id);left-=240}
 el.innerHTML=P.map(i=>{const f=face.has(i.id),on=i.id==S.id;return(i==near[0]?`<span class="near">같은 상황, 다른 내용</span>`:'')+
  `<button class="bk${on?' on':''}" data-id="${i.id}" aria-label="${esc(i.name)}" aria-pressed="${on}" style="${f?`flex:1 1 ${w[i.id]+150}px`:face.size?`width:${w[i.id]-2}px`:`flex:1 1 ${w[i.id]-2}px;background:${i.c[0]}`}">${face.size||f?spine(i):spine(i).replace('class="sp" style="','class="sp" style="flex:1;')}${f?`<span class="cv" style="background-image:url('${i.pics[0][0]}')"></span>`:''}</button>`}).join('')+
  (pages.length>1?`<button id="more">다음<br>${pages[(S.page+1)%pages.length].length}권<br><br>${S.page+1}/${pages.length}</button>`:'')}
function map(){const el=$('#map');let h='<span></span>'+Object.keys(SIT).map(s=>`<button class="h${S.sit==s?' in':''}" data-sit="${s}" aria-pressed="${S.sit==s}">${SIT[s][0]}</button>`).join('');
 for(const c in CON){h+=`<button class="h r${S.con==c?' in':''}" data-con="${c}" aria-pressed="${S.con==c}">${CON[c][0]}</button>`;
  for(const s in SIT){const n=list(s,c).length,p=S.sit==s&&S.con==c,soft=S.sit==s&&!S.con||S.con==c&&!S.sit;
   const a=n?Math.min(.09+n*.055,.86):0;
   h+=n?`<button class="c${p?' pick':''}" data-sit="${s}" data-con="${c}" aria-label="${SIT[s][0]}, ${CON[c][0]} ${n}장" aria-pressed="${p}" style="background:${soft?'var(--on)':`rgba(20,24,27,${a.toFixed(2)})`};color:${soft||a>.42?'#fff':'#14181b'}">${n}</button>`:'<span class="no"></span>'}}
 el.innerHTML=h;
 $('#fld').innerHTML=Object.keys(FLD).map(f=>`<button data-f="${f}" aria-pressed="${S.f==f}">${FLD[f]} <b>${A.filter(i=>inF(i,f)).length}</b></button>`).join('')}
function never(){const i=BY[S.id],g=(G[S.sit+'.'+S.con]||[]).filter(x=>x[2]),x=g.find(x=>x[0]==(S.f=='all'?i.field:S.f))||(S.f=='all'?g[0]:null);
 $('#never').innerHTML=x?`<b>이 칸에서 하지 말 것</b><p>${esc(x[2])}</p>`:(i.spec?i.use:i.avoid)?`<b>${i.spec?'이 완성본이 답하는 물음':'이 디자인을 쓰면 안 될 때'}</b><p>${esc(i.spec?i.use:i.avoid)}</p>`:'<b>완성본</b><p>눌러서 직접 만져 볼 수 있습니다.</p>'}
function draw(what){const i=BY[S.id],n=list(S.sit,S.con).length;
 if(what!='one')map();
 $('#kick').textContent=kick()+` · ${n}장`;$('#name').textContent=i.name;$('#name').style.fontSize='';
 for(let z=29;$('#name').offsetHeight>74&&z>22;)$('#name').style.fontSize=--z+'px';
 $('#open').textContent=i.live?'직접 만져 보기':'크게 보기';
 if(i.pics.length)slides($('#pic'),i,830,623);else $('#pic').innerHTML=`<div class="main" style="pointer-events:none;${px(0,0,830,622)}"><div style="width:1366px;height:1024px">${frame(i,830).replace('style="','style="width:1366px;height:1024px;transform-origin:0 0;')}</div></div>`;
 shelf(what=='page');never();
 history.replaceState(null,'','#'+[S.sit||'-',S.con||'-',S.f,S.id].map(encodeURIComponent).join('/')+(S.big?'/크게':''))}
function choose(s,c,f=S.f){const L=list(s,c,f);if(!L.length)return false;S.sit=s;S.con=c;S.f=f;S.id=L[0].id;S.sl=0;draw();return true}
// 크게 보기
const swatch=s=>esc(s).replace(/#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([\d., %]+\)/g,m=>`<span class="sw"><i style="background:${m}"></i>${m}</span>`);
let vp=[],vi=0;
function valPage(k){vi=k;$('#vals').innerHTML=vp[k]||'';const i=BY[S.id];
 $('#pg').innerHTML=(vp.length>1?`<button data-v="${(k+1)%vp.length}">${k+1<vp.length?'이어서 보기':'처음으로'} ${k+1}/${vp.length}</button>`:'')+`<button class="go" id="copy">${i.spec?'이름':'값'} 복사하기</button>`}
function open(from){const i=BY[S.id];S.big=true;$('#big').classList.add('open');$('#bar h2').textContent=i.name;
 $('#next').hidden=pool().length<2;
 const st=$('#show');if(i.live)st.innerHTML=frame(i,900);else slides(st,i,900,675,true);
 const L=i.spec?[['답하는 물음',i.use||'만든 사람이 물음을 적어 두지 않았습니다.'],['약한 점',i.avoid||'아직 적어 둔 약한 점이 없습니다.']]:[['언제 쓰나',i.use],['언제 쓰면 안 되나',i.avoid]];
 const link=(i.live?`<a href="${i.live}" target="_blank" rel="noopener">제 크기로 열기</a>`:'')+(i.file?`<a href="${i.file}" download>PPT 파일 받기</a>`:'');
 const src=i.spec?['완성본 파일','']:['본 곳',i.site+(i.seen?'':' (원본을 직접 보지는 못함)')];
 const len=[...L.map(x=>x[1].length),src[1].length+45],W=len.map(x=>Math.max(x,46)**.8);
 $('#under').innerHTML=L.map((x,k)=>`<section style="flex:${W[k]} 1 0"><h3>${x[0]}</h3><p>${esc(x[1])}</p></section>`).join('')+
  `<section style="flex:${W[2]} 1 0;min-width:190px"><h3>${src[0]}</h3><p>${esc(src[1])}</p>${!i.spec&&/^https?:/.test(i.url)?`<a href="${esc(i.url)}" target="_blank" rel="noopener noreferrer">원본 보기</a><br>`:''}${link}</section>`;
 const R=[...i.vals,...(i.spec?[]:[['왜 통하나',i.why],['첫 1초',i.first],['다시 찾는 이유',i.again],['잰 것과 어림한 것',i.measured]])].filter(x=>x[1]).map(x=>`<dl><dt>${esc(x[0])}</dt><dd${/(shadow|gradient|bezier)\(/.test(x[1])?' data-textfit="off"':''}>${swatch(x[1])}</dd></dl>`);
 if(i.els&&i.els.length)R.unshift(`<dl><dt>여기에 쓴 디자인</dt><dd>${i.els.map(e=>`<button class="lnk" data-go="${e}">${esc(BY[e].name)}</button>`).join('')}</dd></dl>`);
 const v=$('#vals');vp=[];v.innerHTML='';let cur='';
 for(const r of R){v.innerHTML=cur+r;if(cur&&v.scrollHeight>v.clientHeight){vp.push(cur);cur=r}else cur+=r}vp.push(cur);valPage(0);
 if(from&&!matchMedia('(prefers-reduced-motion:reduce)').matches)st.animate([{transform:'translate(488px,54px) scale(.922)'},{transform:'none'}],{duration:220,easing:'cubic-bezier(.22,1,.36,1)'});
 if(!location.hash.endsWith(encodeURIComponent('/크게').slice(3)))history.replaceState(null,'',location.hash+'/크게');
 $('#back').focus({preventScroll:true})}
const pool=()=>{const L=list(S.sit,S.con);return L.length>1?L:pages.flat()};
function close(){S.big=false;$('#big').classList.remove('open');$('#show').innerHTML='';draw('one');$('#open').focus({preventScroll:true})}
function step(d){const L=pool(),k=L.findIndex(i=>i.id==S.id);S.id=L[(k+d+L.length)%L.length].id;S.sl=0;if(S.big)open();else draw('one')}
async function copy(b){const i=BY[S.id],t=`${i.name}\n${i.fr?'frames/':i.spec?(i.id.startsWith('best/')?'ai-tells/':'specimens/'):'elements/'}${i.id}\n`+i.vals.map(v=>v[0]+': '+v[1]).join('\n')+(i.spec?'':`\n쓰면 안 될 때: ${i.avoid}`);let ok=true;
 try{await navigator.clipboard.writeText(t)}catch{const a=document.createElement('textarea');a.value=t;document.body.append(a);a.select();ok=document.execCommand('copy');a.remove()}
 b.textContent=ok?'복사했습니다':'복사하지 못했습니다'}
let sx=null,swiped=false;
$('#pic').addEventListener('pointerdown',e=>{sx=e.clientX;swiped=false});
$('#pic').addEventListener('pointerup',e=>{if(sx!==null&&Math.abs(e.clientX-sx)>60){swiped=true;step(e.clientX<sx?1:-1)}sx=null});
$('#pic').style.touchAction='pan-y';$('#pic').addEventListener('dragstart',e=>e.preventDefault());
document.addEventListener('click',e=>{const t=e.target.closest('button'),d=t?t.dataset:{};
 if(e.target.closest('#pic')){if(swiped){swiped=false;return}if(d.s){S.sl=+d.s;slides($('#pic'),BY[S.id],830,623)}else open(1);return}
 if(!t)return;
 if(d.f){if(!choose(S.sit,S.con,d.f)&&!choose(S.sit,null,d.f)&&!choose(null,S.con,d.f))choose(null,null,d.f)}
 else if(t.closest('#map'))choose(d.sit||null,d.con||null);
 else if(t.id=='more'){S.page=(S.page+1)%pages.length;S.id=pages[S.page][0].id;S.sl=0;draw('page')}
 else if(d.id){if(d.id==S.id)open(1);else{S.id=d.id;S.sl=0;draw('one')}}
 else if(t.id=='open')open(1);else if(t.id=='back')close();else if(t.id=='next')step(1);
 else if(d.s){S.sl=+d.s;slides($('#show'),BY[S.id],900,675,true)}
 else if(d.v)valPage(+d.v);else if(t.id=='copy')copy(t);
 else if(d.go){const i=BY[d.go];S.f='all';S.sit=i.sit[0];S.con=i.con[0];S.id=i.id;S.sl=0;draw();open()}});
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&S.big)close();if(e.key=='ArrowRight')step(1);if(e.key=='ArrowLeft')step(-1)});
// 1366×1024를 기준으로 화면에 맞춘다
let K=1;function fit(){const a=$('#app');K=Math.min(innerWidth/1366,innerHeight/1024);a.style.transform=`translate(${Math.max(0,(innerWidth-1366*K)/2)}px,${Math.max(0,(innerHeight-1024*K)/2)}px) scale(${K})`}
fit();addEventListener('resize',fit);
// 주소에 적힌 자리로 열고, 없으면 날마다 다른 칸에서 시작한다
const[a,b,f,id,big]=location.hash.slice(1).split('/').map(decodeURIComponent);
if(SIT[a]||CON[b]){choose(SIT[a]?a:null,CON[b]?b:null,FLD[f]?f:'all');if(BY[id]&&list(S.sit,S.con).includes(BY[id]))S.id=id;draw()}
if(!S.id){const ks=Object.keys(G).filter(k=>list(...k.split('.'),'all').length>2);const k=ks.length?ks[Math.floor((Date.now()+324e5)/864e5)*7%ks.length]:'.';choose(...k.split('.').map(x=>x||null))}
if(big)open();
if(document.fonts)document.fonts.ready.then(()=>shelf(true));
})();
</script>
<!-- 글자 맞춤: 공용 core/ui/textfit.js를 만들 때 그대로 넣는다. 지우지 마세요 -->
<script data-all data-skip="#map,#fld,#shelf,#bar,#name,#kick,#pg,h1,.lnk,.main">/*TEXTFIT*/</script>
</body></html>
'''
out = PAGE.replace('/*DATA*/', data).replace('/*TEXTFIT*/', fit)
(ROOT / 'index.html').write_text(out)
print(f"요소 {sum('spec' not in i and 'fr' not in i for i in items)}장, 틀 {sum('fr' in i for i in items)}장, 본보기 {sum('spec' in i for i in items)}개, {len(out) // 1024}KB → {ROOT / 'index.html'}")
for w in warn:
    print('알림', w)
