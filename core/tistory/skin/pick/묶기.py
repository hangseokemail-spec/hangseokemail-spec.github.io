"""눌러 볼 화면 묶음을 만든다. 실행: skin 폴더에서 python3 pick/묶기.py <나갈 폴더>
상대 주소만 쓰고, 글 주소는 본보기 글로 바꾼다(미리보기 안에서 옛 화면으로 나가지 않게)."""
import sys,re,shutil,pathlib,html
out=pathlib.Path(sys.argv[1]);shutil.rmtree(out,ignore_errors=True);(out/'img').mkdir(parents=True)
P=pathlib.Path('pick')
for n in '145':
    (out/n).mkdir()
    for f in P.glob(n+'/*'):
        s=f.read_text()
        for m in set(re.findall(r'\.\./\.\./(실제글/[\w.-]+)|\.\./\.\./\.\./(out/2026-12-30/post/[\w.-]+)',s)):
            r=m[0] or m[1]; src=pathlib.Path(r) if m[0] else pathlib.Path('..')/r
            name=('a' if m[0] else 'p')+src.name; shutil.copy(src,out/'img'/name)
            s=s.replace(('../../' if m[0] else '../../../')+r,'../img/'+name)
        if f.suffix=='.html':
            s=re.sub(r'href="https://zzipzukk\.tistory\.com/entry/[^"]*"','href="post.html"',s)
            s=re.sub(r'href="https://zzipzukk\.tistory\.com/category[^"]*"','href="list.html"',s)
            s=re.sub(r'href="https://zzipzukk\.tistory\.com/?[^"]*"','href="home.html"',s)
            if n=='4':
                s=re.sub(r'list\.html\?([^"\']+)"',r'list.html#\1"',s).replace("'list.html?' + target","'list.html#' + target")
                s=s.replace('new URLSearchParams(location.search)','new URLSearchParams(location.hash.slice(1))')
                s=s.replace('</body>','''<script>addEventListener('hashchange',()=>location.reload());
document.querySelectorAll('form').forEach(f=>f.addEventListener('submit',e=>{e.preventDefault();location.href='list.html#q='+encodeURIComponent(f.elements.q.value);}));</script></body>''')
            if n=='1':
                s=re.sub(r' onsubmit="[^"]*"',' onsubmit="this.elements.q.value=\'\';this.elements.q.placeholder=\'미리보기라 안 돼요\';return false"',s)
        (out/n/f.name).write_text(s)
shutil.copy(P/'고르기.html',out/'index.html')
