"""시안/의 1, 4, 5번을 고쳐 pick/에 쓴다. python3 고치기.py"""
import json,re,html,pathlib,shutil
H=pathlib.Path(__file__).parent; S=H.parent/'시안'
G=json.load(open(H.parent/'실제글/글목록.json'))
M=[('today','오늘의 미국 주식',91),('company','기업 이야기',97),('series','기획 연재',133),('basics','주식 기초',40),('books','책과 일상',56)]
NOIMG={'29.jpg','31.jpg','33.jpg'}   # 그림 없는 글이 섞인 모습을 보려고 그림을 뺀 글
e=html.escape
def one(s,a,b,n=1):
    assert s.count(a)>=1,a[:60]
    return s.replace(a,b) if n==0 else s.replace(a,b,n)
def clean(t):
    m=re.search(r'한줄평\s*:?\s*(.+?)(?:\s*읽으면 흥미|$)',t.replace('\xa0',' '))
    return (m.group(1) if m else t.replace('\xa0',' ')).strip()
def book(t):
    m=re.match(r'(.+?)\(평점\s*:\s*([\d.]+)점\s*\)?\s*-\s*(.+?)\)?$',t); return m.groups()
def items(k):
    name=dict((a,b) for a,b,_ in M)[k]
    return sorted([g for g in G if g['menu']==name],key=lambda g:g['date'],reverse=True)
def href(g): return 'post.html' if g['img']=='01.jpg' else g['url']
def fn(k): return 'list.html' if k=='today' else f'list-{k}.html'
def noimg_post(s,figre):
    s=re.sub(figre,'',s,flags=re.S); return s

# ---------- 1안
for f in ('home','list','post'):
    s=(S/'1'/f'{f}.html').read_text()
    s=s.replace('family=Gowun+Batang:wght@400;700&amp;','').replace('다른 지면','다른 글').replace('오늘의 호 순서','오늘 올린 글 순서').replace('오늘의 호','오늘 올린 글')
    for k,n,c in M:
        s=re.sub(rf'<span>{n}</span></a>\n(?=\s*(<a|</nav>))',f'<span>{n}</span><small>{c}</small></a>\n',s,count=1)
        if k!='today': s=s.replace(f'home.html#{k}',fn(k)); s=s.replace(f'<h2>{n} <small>',f'<h2><a href="{fn(k)}">{n}</a> <small>')
    def b1(m):
        t,p,w=book(html.unescape(m.group(1))); return f'<strong>{e(t)}</strong><span class="by">{e(w)} · {p}점</span>'
    if f=='home':
        i=s.index('<section id="books"'); s=s[:i]+re.sub(r'<strong>([^<]*평점[^<]*)</strong>',b1,s[i:])
        s=re.sub(r'<strong>([^<]*평점[^<]*)</strong>',lambda m:'<strong>'+e(book(html.unescape(m.group(1)))[0])+'</strong>',s)
    if f=='list':
        head,rest=s.split('<main class="wrap">'); foot='</main>'+rest.split('</main>')[1]
        for k,n,c in M:
            days={}
            for g in items(k): days.setdefault(g['date'],[]).append(g)
            b=f'<main class="wrap">\n  <header class="intro">\n    <h1>{n} <small>{c}편</small></h1>\n  </header>\n'
            for i,(d,gs) in enumerate(days.items()):
                y,m,dd=map(int,d.split('-'))
                b+=f'  <section class="issue"{" id=\"past\"" if i==1 else ""}>\n    <h2><time datetime="{d}">{y}년 {m}월 {dd}일</time></h2>\n'
                pics=[g for g in gs if g['img'] not in NOIMG]; pl=[g for g in gs if g['img'] in NOIMG]
                if len(pics)>=3:
                    b+='    <div class="grid">\n'+''.join(f'      <a href="{href(g)}"><img src="../../실제글/{g["img"]}" alt="" decoding="async"><strong>{e(g["title"])}</strong></a>\n' for g in pics)+'    </div>\n'; pics=[]
                if pics or pl:
                    b+='    <div class="rows">\n'
                    for g in gs:
                        if g in pics: b+=f'      <a href="{href(g)}"><img src="../../실제글/{g["img"]}" alt="" decoding="async"><div><strong>{e(g["title"])}</strong><p class="excerpt">{e(clean(g["excerpt"]))}</p></div></a>\n'
                        elif g in pl: b+=f'      <a class="plain" href="{href(g)}"><div><strong>{e(g["title"])}</strong><p class="excerpt">{e(clean(g["excerpt"]))}</p></div></a>\n'
                    b+='    </div>\n'
                b+='  </section>\n'
            h=head.replace(' aria-current="page"','').replace(f'<a href="{fn(k)}"><span>{n}',f'<a href="{fn(k)}" aria-current="page"><span>{n}').replace('<title>오늘의 미국 주식',f'<title>{n}')
            (H/'1'/fn(k)).write_text(h+re.sub(r'<strong>([^<]*평점[^<]*)</strong>',b1,b)+foot)
    else: (H/'1'/f'{f}.html').write_text(s)
    if f=='post': (H/'1/post-text.html').write_text(noimg_post(s,r'\s*<figure>.*?</figure>'))
c=(S/'1/style.css').read_text()
c=one(c,"--body: 'Gowun Batang', Batang, serif;","--body: 'IBM Plex Sans KR', 'Malgun Gothic', sans-serif;")
c=one(c,"font: 400 18px/1.85 var(--body);","font: 400 17px/1.85 var(--body);")
c+='''
/* 12/30 고침: 메뉴 옆 글 수, 기업 이야기 그림 비율, 그림 없는 글, 그림 설명 */
.mast nav small{margin-left:5px;font-size:13px;font-weight:500}
.companies img{aspect-ratio:16/10;object-fit:cover;object-position:center 30%}
.section h2 a{display:inline-flex}
.rows a.plain{display:block}
.rows a.plain strong{font-size:23px}
.rows img{max-height:220px;object-position:center top}
.prose figcaption{word-break:keep-all}
.by{display:block;font-size:15px;font-weight:600;color:var(--gray);margin:3px 0 0}
.rows .by{margin:-4px 0 6px}
.prose>p:first-child{margin-top:26px}
@media (max-width:800px){.companies img{height:auto}.rows a.plain strong{font-size:19px}.mast nav small{margin-left:3px;font-size:12px}}
@media (max-width:360px){.mast nav{font-size:14px}.mast nav small{display:none}}
'''
(H/'1/style.css').write_text(c)

# ---------- 4안
K4=dict(company='companies')
s=(S/'4/home.html').read_text()
i=s.index('<section class="lead">'); j=s.index('<section class="companies">')
lead=s[i:j]
a0=lead.index('<a href="post.html">')
kick=lead[:a0]
T=items('today'); first=T[0]
others=''.join(f'''          <a class="mini" href="{href(g)}"><img src="../../실제글/{g["img"]}" alt="" width="640" height="480"><h3>{e(g["title"])}</h3></a>\n''' for g in T[1:6])
lead=kick+f'''<div class="today">
        <a class="big" href="post.html">
          <h3>{e(first["title"])}</h3>
          <img src="../../실제글/01.jpg" alt="" width="640" height="480" fetchpriority="high">
          <p class="summary">{e(first["excerpt"])}</p>
        </a>
        <div class="also">
          <p class="spot-label"><span class="spot">오늘 올린 글</span></p>
{others}        </div>
      </div>
    </section>
    '''
s=s[:i]+lead+s[j:]
old=T[6:9]
k=s.index('<a class="entry"'); l=s.index('</section>',k)
s=s[:k]+''.join(f'<a class="entry" href="{href(g)}">{e(g["title"])}</a>\n      ' for g in old)+s[l:]
def bk(m):
    t,p,w=book(html.unescape(m.group(1))); return f'<h3>{e(t)}</h3><p class="by">{e(w)} · {p}점</p>'
s=re.sub(r'<h3>([^<]*평점[^<]*)</h3>',bk,s)
(H/'4/home.html').write_text(s)
s=(S/'4/post.html').read_text().replace('오늘의 미국 주식 <span class="spot">91편</span>','오늘의 미국 주식')
(H/'4/post.html').write_text(s); (H/'4/post-text.html').write_text(noimg_post(s,r'\s*<figure.*?</figure>'))
s=(S/'4/list.html').read_text()
for x in NOIMG: s=re.sub(rf'\s*<img src="../../실제글/{x}"[^>]*>','',s)
for g in G:
    if g['menu']!='책과 일상': continue
    t,p,w=book(g['title'])
    s=re.sub(re.escape(f'<h3>{e(g["title"],quote=False)}</h3>')+r'<p class="summary">.*?</p>',lambda m:f'<h3>{e(t)}</h3><p class="by">{e(w)} · {p}점</p><p class="summary">{e(clean(g["excerpt"]))}</p>',s,flags=re.S)
assert '한줄평' not in s
s=one(s,"!q && menu === 'today' && page === 1","!q && page === 1")
(H/'4/list.html').write_text(s)
c=(S/'4/style.css').read_text()
c=one(c,'article p {\n  color: #222222;\n  font-size: 18px;','article p {\n  color: #222222;\n  font-size: 17px;')
c+='''
/* 12/30 고침: 오늘 글 여섯 편을 첫 화면에, 오른쪽 끝 맞춤, 그림 없는 글, 그림 설명 */
.lead{width:100%}
.today{display:grid;grid-template-columns:minmax(0,1fr) 286px;gap:36px;align-items:end}
.today .big{display:block;min-width:0}
.lead .big img{max-width:none}
.today .summary{white-space:normal;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;height:3.4em;margin-top:14px}
.also{display:flex;flex-direction:column;justify-content:space-between;align-self:stretch}
.spot-label{font:400 29px/1.2 var(--pen);transform:rotate(-3deg);transform-origin:left;padding:12px 0 6px 10px}
.mini{display:grid;grid-template-columns:112px minmax(0,1fr);gap:14px;align-items:center;min-height:0}
.lead .mini h3{font-size:17px;line-height:1.42;margin:0;letter-spacing:-.045em}
.mini img{width:112px}
.by{margin:-8px 0 8px;font-size:15px;font-weight:600}
.row .by{margin:4px 0 0}
.row:not(:has(img)){grid-template-columns:70px minmax(0,1fr)}
figcaption{word-break:keep-all}
article .kicker+h1+p{margin-top:28px}
@media (max-width:1100px){.today{grid-template-columns:1fr}.also{gap:16px}}
@media (max-width:900px){aside nav small{display:inline;font-size:13px;margin-left:-2px}}
@media (max-width:620px){
 .today{gap:20px}
 .lead .big .summary{height:auto}
 .mini{grid-template-columns:104px minmax(0,1fr)}.mini img{width:104px}
 .lead .mini h3{font-size:17px}
 .spot-label{font-size:26px;padding:4px 0 2px 8px}
 aside nav{grid-template-columns:auto auto auto;justify-content:space-between;column-gap:6px}
 .row:not(:has(img)){grid-template-columns:minmax(0,1fr)}
}
@media (max-width:360px){aside nav small{display:none}}
'''
(H/'4/style.css').write_text(c)

# ---------- 5안
def fix5(s):
    s=re.sub(r'<p class="brand-desc">.*?</p>','<p class="brand-desc"><span class="brand-desc-line">미국 주식을 쉽게 풀어 씁니다.</span> <span class="brand-desc-line">가끔 책 이야기도 씁니다.</span></p>',s,flags=re.S)
    s=s.replace('family=Gowun+Batang:wght@400;700&family=IBM','family=Nanum+Pen+Script&family=IBM').replace(' — 미주동석스',' · 미주동석스')
    for k,n,_ in M:
        if k!='today': s=s.replace(f'href="#{k}"',f'href="{fn(k)}"').replace(f'home.html#{k}',fn(k))
    return s
s=fix5((S/'5/home.html').read_text())
# 오늘 글 여섯 편 모두
i=s.index('<div class="recent-grid">'); j=s.index('<div class="section-more">')
s=s[:i]+'<div class="recent-grid">\n'+''.join(f'''            <article class="recent-item searchable-post">
              <a class="recent-thumb" href="{href(g)}"><img src="../../실제글/{g["img"]}" alt="" width="640" height="480"></a>
              <h2 class="recent-title"><a href="{href(g)}">{e(g["title"])}</a></h2>
            </article>\n''' for g in T[1:6])+'          </div>\n\n          '+s[j:]
i=s.index('<div class="books-grid">'); j=s.index('</section>',i)
s=s[:i]+'<div class="shelf">\n'+''.join((lambda t,p,w:f'''            <article class="book searchable-post"><a href="{href(g)}"><img src="../../실제글/{g["img"]}" alt=""><h3>{e(t)}</h3><p class="book-by">{e(w)} · {p}점</p><p class="book-line">{e(clean(g["excerpt"]))}</p></a></article>\n''')(*book(g['title'])) for g in items('books')[:5])+'          </div>\n        '+s[j:]
i=s.index('<div class="spine-foot">'); 
(H/'5/home.html').write_text(s)
s=fix5((S/'5/post.html').read_text())
t,p,w=book(items('books')[0]['title'])
s=re.sub(r'<h3 class="cross-title">.*?</h3>\s*<p class="cross-excerpt">.*?</p>',f'<h3 class="cross-title">{e(t)}</h3><p class="book-by">{e(w)} · {p}점</p><p class="cross-excerpt">{e(clean(items("books")[0]["excerpt"]))}</p>',s,flags=re.S)
s=re.sub(r'<div class="cross-body">.*?<h3','<div class="cross-body"><h3',s,flags=re.S)
(H/'5/post.html').write_text(s); (H/'5/post-text.html').write_text(noimg_post(s,r'\s*<figure class="entry-figure">.*?</figure>'))
s=fix5((S/'5/list.html').read_text())
i=s.index('<section class="visual-grid"'); j=s.index('</section>',i)
for k,n,cn in M:
    b=f'<section class="visual-grid menu-{k}" aria-label="{n} 글 목록">\n'
    for g in items(k):
        im='' if g['img'] in NOIMG else f'<a class="visual-thumb" href="{href(g)}"><img src="../../실제글/{g["img"]}" alt="" width="640"></a>'
        tt=g['title']; by=''
        if k=='books': tt,p,w=book(tt); by=f'<p class="book-by">{e(w)} · {p}점</p>'
        b+=f'''        <article class="visual-item searchable-post{"" if im else " plain"}">{im}
          <div class="visual-body"><h2 class="visual-title"><a href="{href(g)}">{e(tt)}</a></h2>{by}
            <time class="visual-date" datetime="{g["date"]}">{g["date"].replace("-",".")}</time><p class="visual-excerpt">{e(clean(g["excerpt"]))}</p></div>
        </article>\n'''
    o=s[:i]+b+'      '+s[j:]
    o=o.replace('nav-link is-active" href="list.html" aria-current="page"','nav-link" href="list.html"')
    o=re.sub(rf'class="nav-link" href="{re.escape(fn(k))}"(>\s*<span>{n})',rf'class="nav-link is-active" href="{fn(k)}" aria-current="page"\1',o)
    o=o.replace('<h1 class="list-title">오늘의 미국 주식',f'<h1 class="list-title">{n}').replace('list-count">91편',f'list-count">{cn}편').replace('<title>오늘의 미국 주식',f'<title>{n}').replace('is-current" href="list.html"',f'is-current" href="{fn(k)}"')
    (H/'5'/fn(k)).write_text(o)
c=(S/'5/style.css').read_text().replace('font-family: var(--font-serif);','')
c=one(c,'.entry-content {\n  font-size: 18px;','.entry-content {\n  font-size: 17px;')
c=c.replace('font-size: 17.5px;\n    line-height: 1.85','font-size: 17px;\n    line-height: 1.85')
c+=(H/'5-더함.css').read_text()
(H/'5/style.css').write_text(c)
print('끝')
