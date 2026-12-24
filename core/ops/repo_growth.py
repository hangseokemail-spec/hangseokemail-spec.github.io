#!/usr/bin/env python3
"""거울에서 최근 N일 커밋이 새로 넣은 파일을 폴더·확장자별로 압축 크기로 셈(읽기만). 본문은 보지 않는다."""
import collections,subprocess,sys
g,days=sys.argv[1],sys.argv[2]
G=['git','-c','safe.directory=*','-C',g]
def objs(refs):
    a=subprocess.Popen(G+['rev-list','--objects']+refs,stdout=subprocess.PIPE,text=True)
    b=subprocess.Popen(G+['cat-file','--batch-check=%(objecttype) %(objectsize:disk) %(rest)'],stdin=a.stdout,stdout=subprocess.PIPE,text=True)
    return b.stdout
base=subprocess.run(G+['rev-list','-1',f'--before={days} days ago','main'],capture_output=True,text=True).stdout.strip()
for name,refs in(('main',[base+'..main']),('other heads',['--branches','--not','main']),('pulls',['--glob=refs/pull/*','--not','--branches'])):
    c=collections.Counter();e=collections.Counter();n=0
    for l in objs(refs):
        p=l.rstrip('\n').split(' ',2);s=int(p[1]) if p[1].isdigit() else 0;n+=s
        f=p[2] if len(p)>2 else ''
        if p[0]!='blob': c['('+p[0]+')']+=s;continue
        c['/'.join(f.split('/')[:-1][:3]) or f]+=s;e[f.rsplit('.',1)[-1][:8] if '.' in f else '-']+=s
    print('##',name,n>>20,'MB');print('  '.join(f'{k} {v>>20}' for k,v in c.most_common(28)));print('EXT','  '.join(f'{k} {v>>20}' for k,v in e.most_common(8)))
