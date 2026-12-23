#!/usr/bin/env python3
"""색만 바꾼 견주기. 세트마다 틀 하나를 네 번 그리고 색 변수만 다르게 준다.
  python3 build.py          s1.html … s6.html, index.html, palettes.json
  python3 build.py --shoot  위에 더해 s1.jpg … s6.jpg (1366×1024)
틀(frame) 안의 글, 배치, 크기, 글꼴은 네 벌이 같은 문자열이다. 달라지는 것은 틀 맨 바깥의 style에 적힌 색 변수뿐이다.
확인은 check.py."""
import html, json, os, subprocess, sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from frames import SETS  # noqa: E402

FW, FH = 656, 410  # 틀 하나의 크기(px). 줄이거나 늘리지 않고 이 크기 그대로 보여 준다

PAGE_CSS = """
*{box-sizing:border-box}
html{background:#d9d9d6;scroll-snap-type:y proximity}
body{margin:0;font-family:Pretendard,'Noto Sans KR',sans-serif;color:#161616;word-break:keep-all;-webkit-font-smoothing:antialiased}
.set{width:1366px;height:1024px;margin:0 auto;padding:10px 18px 0;overflow:hidden;scroll-snap-align:start;position:relative}
.hd{height:66px;display:flex;align-items:center;gap:16px}
.hd .t{flex:1;min-width:0}
.hd h1{margin:0;font-size:23px;line-height:30px;font-weight:800;letter-spacing:-.02em}
.hd p{margin:2px 0 0;font-size:13.5px;line-height:20px;color:#3d3d3b}
.nav{display:flex;gap:6px}
.nav a{min-width:58px;height:46px;padding:0 10px;display:flex;flex-direction:column;align-items:center;justify-content:center;border-radius:10px;background:#c9c9c5;color:#2a2a28;text-decoration:none;font-size:12.5px;line-height:15px;font-weight:600}
.nav a b{font-size:11px;line-height:13px;font-weight:700;color:#55554f}
.nav a.on{background:#161616;color:#fff}
.nav a.on b{color:#cfcfca}
.grid{display:grid;grid-template-columns:656px 656px;gap:10px 18px}
.cell{width:656px}
.cap{height:48px;padding:3px 2px 0}
.cap .l1{display:flex;align-items:center;gap:8px;height:22px}
.cap .no{width:20px;height:20px;border-radius:50%;background:#161616;color:#fff;font-size:12px;line-height:20px;text-align:center;font-weight:700}
.cap .nm{font-size:15.5px;font-weight:800;letter-spacing:-.01em}
.cap .lev{font-size:12px;line-height:18px;padding:0 8px;border-radius:9px;background:#c4c4c0;color:#262624;font-weight:600}
.cap .lev.bad{background:#161616;color:#fff}
.cap .chips{margin-left:auto;display:flex}
.cap .chips i{width:17px;height:17px;border:1px solid rgba(0,0,0,.28);margin-left:-1px}
.cap .l2{font-size:13px;line-height:20px;color:#30302e;white-space:nowrap;overflow:hidden}
.frame{width:656px;height:410px;position:relative;overflow:hidden;outline:1px solid rgba(0,0,0,.22);font-family:Pretendard,'Noto Sans KR',sans-serif}
.frame *{box-sizing:border-box}
"""

SHORT = {'s1': '실적', 's2': '잠', 's3': '버스', 's4': '시장', 's5': '게임', 's6': '잡지'}


def esc(s):
    return html.escape(str(s), quote=True)


def style_of(v):
    return ''.join(f'--{k}:{x};' for k, x in v['vars'].items())


def frame(S, i):
    v = S['variants'][i]
    return (f'<!--frame {S["id"]}.{i+1}--><div class="frame {S["id"]}" style="{style_of(v)}">'
            f'{S["body"]}</div><!--/frame-->')


def section(S, n, total, link):
    nav = ''.join(f'<a href="{link(T["id"])}"{" class=on" if T["id"] == S["id"] else ""}>'
                  f'<b>{k+1}</b>{SHORT[T["id"]]}</a>' for k, T in enumerate(total))
    cells = ''
    for i, v in enumerate(S['variants']):
        seen, chips = [], ''
        for x in v['vars'].values():
            if x not in seen:
                seen.append(x)
        chips = ''.join(f'<i style="background:{x}"></i>' for x in seen[:12])
        bad = '<span class="lev bad">일부러 넣은 실패</span>' if v.get('fail') else ''
        cells += (f'<div class="cell"><div class="cap"><div class="l1"><span class="no">{i+1}</span>'
                  f'<span class="nm">{esc(v["name"])}</span><span class="lev">바꾼 것 · {esc(v["lever"])}</span>{bad}'
                  f'<span class="chips">{chips}</span></div><div class="l2">{esc(v["says"])}</div></div>'
                  f'{frame(S, i)}</div>')
    return (f'<section class="set" id="{S["id"]}"><div class="hd"><div class="t"><h1>{esc(S["title"])}</h1>'
            f'<p>{esc(S["verdict"])}</p></div><nav class="nav" aria-label="세트 건너뛰기">{nav}</nav></div>'
            f'<div class="grid">{cells}</div></section>')


def page(title, css, body):
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=1366"><title>{esc(title)}</title>'
            f'<style>{PAGE_CSS}{css}</style></head><body>{body}</body></html>\n')


def palettes(sets):
    out = {'_': '색만 바꾼 견주기 여섯 세트의 색. build.py가 frames.py에서 만든다. 판정은 우리 의견이고, '
                '사람이 그렇게 느낀다는 증거가 아니다. 대비 값은 check.py가 브라우저에서 잰다.',
           'frame_px': [FW, FH], 'sets': []}
    for S in sets:
        out['sets'].append({
            'id': S['id'], 'what': S['what'], 'title': S['title'], 'verdict': S['verdict'],
            'facts': S['facts'], 'sample': f'colors/versus/{S["id"]}.html',
            'variants': [{
                'no': i + 1, 'name': v['name'], 'lever': v['lever'], 'says': v['says'],
                'fail': bool(v.get('fail')), 'why': v['why'],
                'roles': [{'var': k, 'role': S['roles'][k], 'hex': x} for k, x in v['vars'].items()],
                'env': v['env'], 'image': v['image'], 'context': v['context'], 'avoid': v['avoid'],
                'from': v.get('from', []),
            } for i, v in enumerate(S['variants'])]})
    return out


SHOOT = r"""
const {chromium}=require('playwright');
(async()=>{const [dir,...ids]=process.argv.slice(1);const b=await chromium.launch();
 await Promise.all(ids.map(async id=>{const p=await b.newPage({viewport:{width:1366,height:1024}});
  await p.goto('file://'+dir+'/'+id+'.html');await p.evaluate(()=>document.fonts.ready);
  await p.screenshot({path:dir+'/'+id+'.jpg',type:'jpeg',quality:86});}));
 await b.close();})();
"""


def main():
    sets = [S for S in SETS if S]
    for S in sets:
        keys = [list(v['vars']) for v in S['variants']]
        assert len(keys) == 4 and all(k == keys[0] for k in keys), S['id'] + ': 색 변수 이름이 네 벌에서 같아야 한다'
        assert set(keys[0]) == set(S['roles']), S['id'] + ': 역할 이름이 빠졌다'
        with open(f'{HERE}/{S["id"]}.html', 'w') as f:
            f.write(page(S['title'], S['css'], section(S, 0, sets, lambda i: i + '.html')))
    with open(f'{HERE}/index.html', 'w') as f:
        f.write(page('색만 바꾼 견주기', ''.join(S['css'] for S in sets),
                     ''.join(section(S, 0, sets, lambda i: '#' + i) for S in sets)))
    with open(f'{HERE}/palettes.json', 'w') as f:
        json.dump(palettes(sets), f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('만든 세트:', ' '.join(S['id'] for S in sets))
    if '--shoot' in sys.argv:
        env = dict(os.environ, NODE_PATH='/opt/node-tools/node_modules')
        subprocess.run(['node', '-e', SHOOT, HERE] + [S['id'] for S in sets], check=True, env=env)


if __name__ == '__main__':
    main()
