"""pptx 실물을 재어 spec.json으로: spec_ppt.py <요소 폴더들…> (자리는 인치, 글자는 pt)"""
import sys,os,json
from pptx import Presentation
from pptx.util import Emu
I=lambda v:None if v is None else round(v/914400,2)
def col(f):
    try: return '#'+str(f.fore_color.rgb) if f.type==1 else ''
    except Exception: return ''
for d in sys.argv[1:]:
    p=d+'/demo.pptx'
    if not os.path.exists(p): continue
    P=Presentation(p);out={'쪽 크기(인치)':[I(P.slide_width),I(P.slide_height)],'장':[]}
    for s in P.slides:
        L=[]
        try: bg=col(s.background.fill)
        except Exception: bg=''
        for h in s.shapes:
            r={'이름':h.name[:20],'꼴':str(h.shape_type).split('.')[-1].split(' ')[0],'자리':[I(h.left),I(h.top),I(h.width),I(h.height)]}
            try:
                if (c:=col(h.fill)): r['채움']=c
            except Exception: pass
            if h.has_text_frame and h.text_frame.text.strip():
                r['글']=h.text_frame.text[:18];q=[]
                for g in h.text_frame.paragraphs:
                    for u in g.runs:
                        try: c='#'+str(u.font.color.rgb)
                        except Exception: c=''
                        t=[u.font.size.pt if u.font.size else None,bool(u.font.bold),u.font.name,c,g.line_spacing if isinstance(g.line_spacing,float) else None,str(g.alignment).split(' ')[0] if g.alignment else '왼쪽']
                        if t not in q: q.append(t)
                r['글자[pt,굵게,글꼴,색,줄,맞춤]']=q[:4]
            if getattr(h,'has_chart',False) and h.has_chart:
                c=h.chart;r['차트']={'종류':str(c.chart_type).split(' ')[0],'계열':[]}
                for pl in c.plots:
                    try: r['차트']['막대 사이%']=pl.gap_width
                    except Exception: pass
                    for e in pl.series: r['차트']['계열'].append({'이름':str(e.name)[:14],'색':col(e.format.fill),'값':len(list(e.values))})
            L.append(r)
        out['장'].append({'바탕':bg,'개체':L[:40]})
    json.dump(out,open(d+'/spec.json','w'),ensure_ascii=False,separators=(',',':'))
