import re,html,sys,xml.etree.ElementTree as ET,email.utils,urllib.parse as U,os
D='/home/user/work/skin/';t=open(D+'skin.html').read()
t=re.sub(r'<script async src="https://pagead2.*?</script>|<ins class="adsbygoogle.*?</ins>|<script>\s*\(adsbygoogle.*?</script>','',t,flags=re.S)
P=[]
for i in ET.parse(D+'rss.xml').iter('item'):
    g=lambda k:(i.findtext(k) or '')
    d=g('description');m=re.search(r'<img[^>]+src="([^"]+)',d);dt=email.utils.parsedate_to_datetime(g('pubDate'))
    P.append(dict(t=g('title'),u=U.urlparse(g('link')).path,c=g('category'),d=d,img=html.unescape(m[1]) if m else '',s=html.unescape(re.sub(r'<[^>]+>',' ',d)).strip()[:180],dt=dt))
cats=['오늘의 미국 주식','기업 이야기','기획 연재','주식 기초','책과 일상']
def blk(s,tag,f): return re.sub(rf'<{tag}(?:\s[^>]*)?>(.*?)</{tag}>',lambda m:f(m[1]),s,flags=re.S)
def V(s,d):
    for k,v in d.items(): s=s.replace(f'[##_{k}_##]',str(v))
    return s
E=html.escape
def item(s,p,x):
    s=blk(s,x+'_thumbnail',lambda b:b if p['img'] else '');s=blk(s,x+'_article_info',lambda b:b)
    d=p['dt'];sd=d.strftime('%Y. %-m. %-d.')
    a={'url':p['u'],'link':p['u'],'title':E(p['t']),'title_text':E(p['t']),'thumbnail':E(p['img']),'summary':E(p['s']),'simple_date':sd,'regdate':sd,'date_year':d.year,'date_month':f'{d.month:02}','date_day':f'{d.day:02}'}
    return V(s,{x[2:]+'_'+k:v for k,v in a.items()})
def cover(s):
    out='';box=dict((m[1],m[2]) for m in re.finditer(r'<s_cover name="([^"]+)">(.*?)</s_cover>',s,re.S))
    for n,c,k in zip(['cover-thumbnail-list','cover-slider','cover-masonry','cover-list','cover-gallery','cover-list'],cats+['지난 글'],[6,2,3,4,2,3]):
        ps=[p for p in P if p['c']==c][:k] if c!='지난 글' else P[-3:]
        if len(ps)<k: ps=(ps+P[10:])[:k]
        b=blk(box[n],'s_cover_item',lambda i:''.join(item(i,p,'s_cover_item') for p in ps))
        b=blk(b,'s_cover_url',lambda i:i if c!='지난 글' else '')
        out+=V(b,{'cover_title':c,'cover_url':'/category/'+U.quote(c)})
    return out
def page(kind,p=None):
    s=t
    s=re.sub(r'<s_cover_rep>(.*)</s_cover_rep>',lambda m:cover(m[1]),s,flags=re.S)
    s=blk(s,'s_cover_group',lambda b:b if kind=='home' else '')
    s=blk(s,'s_list',lambda b:V(blk(blk(b,'s_list_empty',lambda x:''),'s_list_rep',lambda r:''.join(item(r,q,'s_list_rep') for q in P[:15])),{'list_conform':cats[0],'list_count':91}) if kind=='list' else '')
    for k in ['s_article_protected','s_notice_rep','s_page_rep','s_tag','s_guest']: s=blk(s,k,lambda b:'')
    s=blk(s,'s_index_article_rep',lambda b:'')
    if p:
        s=item(s,p,'s_article_rep');s=V(s,{'article_rep_desc':p['d'],'article_rep_category':p['c'],'article_rep_category_link':'/category/'+U.quote(p['c']),'article_prev_link':P[1]['u'],'article_prev_title':E(P[1]['t']),'article_next_link':P[2]['u'],'article_next_title':E(P[2]['t']),'tag_label_rep':'<a href="/tag/구글">구글</a>, <a href="/tag/메타">메타</a>','comment_group':''})
    else: s=blk(s,'s_article_rep',lambda b:'')
    s=blk(s,'s_paging',lambda b:blk(b,'s_paging_rep',lambda r:''.join(V(r,{'paging_rep_link':f'href="?page={n}"','paging_rep_link_num':f'<span class="{"selected" if n==1 else ""}">{n}</span>'}) for n in range(1,6))) if kind=='list' else '')
    lv=open(D+'live-.html').read();c=re.search(r'<ul class="tt_category">.*?</ul>\s*</li>\s*</ul>',lv,re.S)
    s=V(s,{'title':'미주동석스','desc':'','blog_link':'/','body_id':'tt-body-index','page_title':'x','category_list':c[0],'search_name':'search','search_text':'','search_onclick_submit':'','prev_page':'','next_page':'href="?page=2"','no_more_prev':'no-more-prev','no_more_next':'','revenue_list_upper':'','revenue_list_lower':'','taglog_link':'/tag','guestbook_link':'/guestbook','rss_url':'/rss'})
    s=re.sub(r'</?s_[a-z0-9_]+[^>]*>','',s)
    print(kind,'남은 치환자',set(re.findall(r'\[##_\w+_##\]',s)))
    css=''.join(f'<link rel="stylesheet" href="{u}">' for u in re.findall(r'<link rel="stylesheet" type="text/css" href="(https://[^"]+)"',lv))
    return s.replace('<head>','<head>'+css,1)
o=D+'out/';os.makedirs(o,exist_ok=True)
import shutil;shutil.copy(D+'style.css',o)
txt=next((p for p in P if not p['img']),P[-1])
for n,a in {'home':('home',),'list':('list',),'post':('post',P[0]),'post-text':('post',txt)}.items(): open(o+n+'.html','w').write(page(*a))
