import random
def facade(W,H,cols,rows,lit,detail=True,mark=False,seed=4):
    r=random.Random(seed);o=''
    mx=W*.115;top=H*.105;cw=(W-2*mx)/cols;ch=(H-top)/rows*1.0
    o+=f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    if detail: o+=''.join(f'<circle cx="{r.uniform(0,W):.0f}" cy="{r.uniform(0,H*.1):.0f}" r="{r.uniform(.5,1.3):.1f}" fill="#c9d6e6" opacity="{r.uniform(.2,.7):.2f}"/>' for _ in range(40))
    o+=f'<path d="M{mx*.8:.1f} {top*.72:.1f}H{W-mx*.8:.1f}V{H}H{mx*.8:.1f}Z" fill="url(#wall)"/><rect x="{mx*.72:.1f}" y="{top*.66:.1f}" width="{W-mx*1.44:.1f}" height="{H*.008:.1f}" fill="#3a4658"/><rect x="{W*.42:.1f}" y="{top*.36:.1f}" width="{W*.12:.1f}" height="{top*.32:.1f}" fill="#202a39"/>'
    for y in range(rows):
        Y=top+y*ch
        o+=f'<rect x="{mx*.8:.1f}" y="{Y+ch*.86:.1f}" width="{W-1.6*mx:.1f}" height="{ch*.05:.1f}" fill="#3b485b"/><rect x="{mx*.8:.1f}" y="{Y+ch*.91:.1f}" width="{W-1.6*mx:.1f}" height="{ch*.05:.1f}" fill="#101722"/>'
        for x in range(cols):
            X=mx+x*cw;w=cw*.74;h=ch*.62;X+=cw*.13;Yw=Y+ch*.16
            on=(x,y)==lit
            f='url(#warm)' if on else r.choice(['#0c121c','#0e1520','#0a0f18','#111a27'])
            if on: o+=f'<ellipse cx="{X+w/2:.1f}" cy="{Yw+h/2:.1f}" rx="{w*1.7:.1f}" ry="{h*1.8:.1f}" fill="url(#halo)"/>'
            o+=f'<rect x="{X-1.5:.1f}" y="{Yw-1.5:.1f}" width="{w+3:.1f}" height="{h+3:.1f}" fill="#48566a"/><rect x="{X:.1f}" y="{Yw:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{f}"/>'
            if on and detail:
                b=Yw+h
                o+=f'<path d="M{X:.1f} {Yw:.1f}h{w*.2:.1f}q-{w*.03:.1f} {h*.5:.1f} -{w*.06:.1f} {h:.1f}h-{w*.14:.1f}Z" fill="#c9812f" opacity=".75"/><path d="M{X+w:.1f} {Yw:.1f}h-{w*.15:.1f}q{w*.02:.1f} {h*.5:.1f} {w*.04:.1f} {h:.1f}h{w*.11:.1f}Z" fill="#c9812f" opacity=".75"/><path d="M{X+w*.5:.1f} {Yw:.1f}v{h*.2:.1f}" stroke="#6b3f14"/><path d="M{X+w*.43:.1f} {Yw+h*.29:.1f}l{w*.04:.1f} -{h*.1:.1f}h{w*.06:.1f}l{w*.04:.1f} {h*.1:.1f}Z" fill="#fff6d8"/><g fill="#4a2a10"><circle cx="{X+w*.62:.1f}" cy="{Yw+h*.5:.1f}" r="{h*.1:.1f}"/><path d="M{X+w*.5:.1f} {b:.1f}q0 -{h*.38:.1f} {w*.12:.1f} -{h*.38:.1f}q{w*.12:.1f} 0 {w*.12:.1f} {h*.38:.1f}Z"/><rect x="{X+w*.28:.1f}" y="{Yw+h*.83:.1f}" width="{w*.24:.1f}" height="{h*.05:.1f}"/><path d="M{X+w*.33:.1f} {Yw+h*.83:.1f}v-{h*.12:.1f}h{w*.07:.1f}v{h*.12:.1f}Z"/></g>'
            elif not on and detail:
                if r.random()<.55:
                    k=r.uniform(.1,.6);o+=f'<path d="M{X+w*k:.1f} {Yw:.1f}h{w*.22:.1f}l-{w*.16:.1f} {h:.1f}h-{w*.2:.1f}Z" fill="#7f97b4" opacity="{r.uniform(.05,.15):.2f}"/>'
            o+=f'<rect x="{X+w*.48:.1f}" y="{Yw:.1f}" width="{max(1,w*.025):.1f}" height="{h:.1f}" fill="#48566a"/>'
            if detail: o+=f'<path d="M{X-2:.1f} {Yw+h*.72:.1f}h{w+4:.1f}" stroke="#5a6a80" stroke-width="1.6"/>'+''.join(f'<path d="M{X+w*q/8:.1f} {Yw+h*.72:.1f}V{Yw+h:.1f}" stroke="#4b5a70" stroke-width="1"/>' for q in range(9))
            if mark and not on: o+=f'<rect x="{X-1:.1f}" y="{Yw-1:.1f}" width="{w+2:.1f}" height="{h+2:.1f}" fill="none" stroke="#ff6a4d" stroke-width="1.6"/>'
    return o
defs='''<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#0b1626"/><stop offset="1" stop-color="#1c2c44"/></linearGradient><linearGradient id="wall" x2="1" y2="1"><stop stop-color="#2d394b"/><stop offset="1" stop-color="#1c2533"/></linearGradient><linearGradient id="warm" x2="0" y2="1"><stop stop-color="#fff0bd"/><stop offset="1" stop-color="#f3a63f"/></linearGradient><radialGradient id="halo"><stop stop-color="#ffb650" stop-opacity=".42"/><stop offset="1" stop-color="#ffb650" stop-opacity="0"/></radialGradient><filter id="bl" x="0" y="0" width="1" height="1"><feGaussianBlur stdDeviation="5.5"/></filter></defs>'''
def th(kind):
    c=facade(150,142,9,12,(5,7),False,kind==3)
    return f'<svg viewBox="0 0 150 142" width="150" height="142"><g{" filter=%surl(#bl)%s"%(chr(34),chr(34)) if kind==1 else ""}>{c}</g></svg>'
html=f'''<!doctype html><html lang="ko"><meta charset="utf-8"><title>말은 한 박자 늦게</title><style>
*{{margin:0;box-sizing:border-box}}body{{width:1366px;height:1024px;overflow:hidden;font-family:Pretendard,"Noto Sans KR","Noto Sans CJK KR",sans-serif;background:#ece9e2;color:#1b2029;word-break:keep-all;display:grid;grid-template-columns:546px 820px}}svg{{display:block}}
.l{{padding:54px 40px 0 48px}}h1{{font-size:33px;line-height:1.26;font-weight:750;letter-spacing:-.6px}}.l>p{{font-size:17px;line-height:1.62;margin-top:14px;color:#494d55}}
.t{{display:grid;grid-template-columns:150px 1fr;gap:24px;padding:20px 0;border-top:1px solid #c3beb3;align-items:center}}.t:first-child{{border-top:2px solid #1b2029}}.ts{{margin-top:30px}}.t b{{font-size:26px;font-weight:750;letter-spacing:-.4px}}.t em{{font-style:normal;font-size:15px;color:#6b6f77;margin-left:8px}}.t p{{font-size:16px;line-height:1.55;margin-top:6px;color:#33383f}}
.q{{border-top:2px solid #1b2029;padding-top:16px;font-size:15.5px;line-height:1.6;color:#33383f}}
.p{{display:grid;grid-template-rows:772px 252px;background:#fffdf8}}.c{{padding:30px 48px 0;display:grid;grid-template-columns:352px 1fr;gap:28px;position:relative}}.c h2{{font-size:45px;line-height:1.17;font-weight:800;letter-spacing:-1.4px}}.c p{{font-size:19px;line-height:1.62;padding-top:5px;color:#2f343c}}.c small{{position:absolute;right:26px;bottom:18px;font-size:13px;color:#70747a}}</style>
<svg width="0" height="0" style="position:absolute">{defs}</svg>
<section class="l"><h1>그림에 먼저 맡기고<br>말은 한 박자 늦게</h1><p>설명 없이도 멈추게 하고, 글을 읽으면 같은 그림의 뜻이 바뀐다. 글과 그림이 같은 말을 하면 둘 중 하나는 빈자리다.</p>
<div class="ts"><div class="t">{th(1)}<div><b>0.5초</b><em>흐릿한 첫눈</em><p>어두운 곳에 따뜻한 불 하나.<br>글이 없어도 눈이 간다.</p></div></div>
<div class="t">{th(2)}<div><b>3초</b><em>혼자 짐작하기</em><p>밤늦게 깨어 있는 사람이구나.<br>짐작은 틀려도 된다.</p></div></div>
<div class="t">{th(3)}<div><b>10초</b><em>글을 읽고 나서</em><p>불 켜진 집이 아니라 꺼진 107집이 이야기였다. 눈이 그림으로 돌아간다.</p></div></div></div>
<div class="q">세계보도사진은 첫 심사에서 사진가 정보를 가리고 넷째 판부터 사진마다 설명을 준다. 그림이 먼저 버티고, 글이 그다음을 맡는다.</div></section>
<section class="p"><svg viewBox="0 0 820 772" width="820" height="772">{facade(820,772,9,12,(5,7))}</svg><div class="c"><h2>108집 가운데<br>한 집만 산다</h2><p>입주를 시작한 지 여섯 달. 나머지 107집은 아직 주인을 찾지 못했다. 입주율은 0.9%다.</p><small>지어낸 예</small></div></section></html>'''
open('demo.html','w').write(html)
