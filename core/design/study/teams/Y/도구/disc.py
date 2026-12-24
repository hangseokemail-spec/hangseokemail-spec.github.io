# 지역 말로 찾아 채널 후보를 모은다 (올해 올라온 것, 조회순)
import subprocess,json,urllib.parse,concurrent.futures as cf,collections,sys
Q={
'kr_kids':['초등학생 게임','로블록스 상황극','브롤스타즈','마인크래프트 상황극','어린이 과학 실험','초등 수학 재미있게','만화 애니메이션 어린이','슬라임 만들기','종이접기','포켓몬 카드','공포 게임 애니','한국사 어린이','탕후루 만들기 챌린지','동물 다큐 어린이'],
'kr':['지식 채널 설명','요리 레시피','여행 브이로그 영상미','자취 인테리어','테크 리뷰','경제 뉴스 해설','다큐멘터리','캠핑','음악 플레이리스트','건축 집 소개','과학 다큐 우주','영화 리뷰','축구 하이라이트 분석','공부 자극'],
'jp':['ゲーム実況','マインクラフト','小学生 実験','自由研究','料理 レシピ','旅行 vlog 映像美','解説 ゆっくり','アニメ 切り抜き','ガジェット レビュー','折り紙','工作 DIY','鉄道','都市伝説','ルームツアー'],
'cn_sea':['台灣 旅遊','科普 解說','美食 料理 台灣','遊戲 實況','房屋 開箱','khoa học vui','nấu ăn miền quê','game việt minecraft','masak resep','petualangan minecraft indonesia','ทำอาหาร','เกม โรบล็อก','luto pinoy','eksperimen sains'],
'in':['science experiment hindi','minecraft hindi','free fire','cooking village','facts hindi','cartoon hindi kids','tech review hindi','motivational story animation','street food india','history explained hindi','tamil science','telugu cooking','bangla cartoon','pakistani food'],
'en_kids':['roblox story','brawl stars','minecraft but','fortnite challenge','science experiments for kids','how to draw','lego build','pokemon cards','kids learning songs animation','hide and seek challenge','animal facts','slime diy','geometry dash','brainrot roblox'],
'en':['explained documentary','space documentary','tech review','cooking recipe','cinematic travel film','interior design tour','engineering how it works','video essay film','history animated','woodworking restoration','finance explained','math visual','photography tutorial','graphic design'],
'eu':['minecraft deutsch','wissen erklärt','kochen rezept','expérience scientifique','documentaire','recette facile','minecraft fr','esperimenti','ricetta facile','майнкрафт','научпоп','рецепт','eksperyment','dokument historia','experiment nederlands'],
'latam':['minecraft español','experimentos caseros','documental','receta facil','free fire','roblox historia','minecraft português','curiosidades','receita fácil','brawl stars español','viajes','animación historia','dibujo fácil','ciencia explicada'],
'mena':['ماين كرافت','وثائقي','وصفات طبخ','تجارب علمية','روبلوكس','رسوم متحركة','minecraft türkçe','belgesel','yemek tarifi','deney','nollywood animation','african village cooking','kenya travel','مستند'],
}
def go(a):
    z,q=a
    u='https://www.youtube.com/results?search_query='+urllib.parse.quote(q)+'&sp=CAMSBAgFEAE%253D'
    r=subprocess.run(['/tmp/yt/v/bin/yt-dlp','--flat-playlist','-J','--playlist-end','60',u],capture_output=True,text=True)
    try:d=json.loads(r.stdout)
    except Exception:return z,q,[],r.stderr[-150:]
    return z,q,[(e.get('channel_id'),e.get('channel'),e.get('uploader_id'),e.get('view_count'),e.get('title')) for e in d.get('entries',[]) if e and e.get('channel_id')],''
jobs=[(z,q) for z in Q for q in Q[z]]
C={}
with cf.ThreadPoolExecutor(6) as ex:
    for z,q,es,err in ex.map(go,jobs):
        if err: print(z,q,err)
        for c,n,h,v,t in es:
            x=C.setdefault(c,dict(id=c,name=n,handle=h,zones=collections.Counter(),q=[],n=0,top=0,titles=[]))
            x['zones'][z]+=1;x['n']+=1;x['top']=max(x['top'],v or 0)
            if q not in x['q']:x['q'].append(q)
            if len(x['titles'])<2:x['titles'].append(t)
json.dump(list(C.values()),open('/tmp/yt/cands.json','w'),ensure_ascii=False)
z=collections.Counter(x['zones'].most_common(1)[0][0] for x in C.values());print(len(C),z)
