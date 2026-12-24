"""올리기 전 거르기: 카드 꼴, 크기, 바깥 파일, 원본 그림 섞임, 비밀 흔적"""
import json,glob,os,re,sys,hashlib
H=__import__('os').environ.get('STUDY','/home/user/study/'); SIT='glance decide explore read report teach persuade stage play'.split(); CON='one compare trend rank part process relation place range list text image'.split()
need='id name date site url saw why use sk seen field first again sit con avoid values measured demo by'.split()
bad={}
refs={hashlib.md5(open(f,'rb').read()).hexdigest() for f in glob.glob('/home/user/refs/shots/*/*.jpg')+glob.glob(H+'refs-local/**/*.jpg',recursive=True)}
def add(k,m): bad.setdefault(k,[]).append(m)
for d in sorted(glob.glob(H+'elements/*/')):
    k=os.path.basename(d[:-1])
    try: c=json.load(open(d+'card.json'))
    except Exception as e: add(k,'카드 못 읽음 '+str(e)[:60]); continue
    if (m:=[x for x in need if x not in c]): add(k,'빈칸 '+','.join(m))
    if c.get('id')!=k: add(k,'id가 폴더와 다름')
    if c.get('field') not in('app','ppt','game','mag','all'): add(k,'field')
    if [x for x in c.get('sit') or [] if x not in SIT]+[x for x in c.get('con') or [] if x not in CON]: add(k,'분류 이름')
    fs=[f for f in glob.glob(d+'**',recursive=True) if os.path.isfile(f)]
    if sum(map(os.path.getsize,fs))>2e6: add(k,'2MB 넘음')
    if not any(f.endswith(('demo.html','demo.pptx')) for f in fs): add(k,'실물 없음')
    if not any(re.search(r'demo.*\.jpg$',f) for f in fs): add(k,'그림 없음')
    for f in fs:
        if hashlib.md5(open(f,'rb').read()).hexdigest() in refs: add(k,'원본 그림 섞임')
        if f.endswith('.html') and re.search(r'(src|href)=["\']https?://|url\(["\']?https?://|@import',open(f).read()): add(k,'바깥 파일')
for f in glob.glob(H+'teams/**/*.*',recursive=True)+glob.glob(H+'elements/**/*.*',recursive=True)+glob.glob(H+'sources/**/*.json*',recursive=True):
    if f.endswith(('.md','.json','.jsonl','.html','.py')):
        t=open(f,errors='ignore').read()
        if re.search(r'sk-ant-|ghp_|AKIA[0-9A-Z]{12}|zzipzukk|PRIVATE KEY',t): add(f,'비밀 흔적')
    elif 'teams/' in f: add(f,'teams에 글 아닌 파일')
for k,v in bad.items(): print(k,v)
print('카드',len(glob.glob(H+'elements/*/card.json')),'문제',len(bad)); 
json.dump(list(bad),open(H+'log/bad.json','w'))
