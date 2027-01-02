#!/usr/bin/env python3
"""일요일 잡지 한 호를 한 덩어리로 묶어 비공개 장부 lab/에 둔다. 그림과 코드를 글 안에 넣어 파일 하나로 만든다.
  python3 core/magazine/bundle.py <호 폴더(index.html)> <장부 폴더> --no 1 --label "첫 호" --date 2027-01-03 --h "제목" --h "제목" [--at 08:00]
장부 main에 들어가면 서버 작업 lab-put이 놓고, 여는 때가 되면 https://seoks.app/lab/ 에 저절로 열린다. 같은 번호로 다시 묶으면 그 호만 바뀐다."""
import argparse, base64, json, mimetypes, os, re

mimetypes.add_type('image/webp', '.webp')


def pack(d):
    d = os.path.realpath(d)
    with open(os.path.join(d, 'index.html'), encoding='utf-8') as f:
        t = f.read()

    def path(u):
        p = os.path.realpath(os.path.join(d, u))
        if not p.startswith(d + os.sep):
            raise SystemExit('호 폴더 밖의 파일: ' + u)
        return p

    def js(m):
        with open(path(m[1]), encoding='utf-8') as f:
            return '<script>' + f.read().replace('</script', '<\\/script') + '</script>'

    def data(u):
        with open(path(u), 'rb') as f:
            return f'data:{mimetypes.guess_type(u)[0]};base64,' + base64.b64encode(f.read()).decode()
    # 두 번 이상 쓰는 그림은 한 벌만 싣고 코드가 제자리에 넣는다(첫 호가 7.4MB에서 4.7MB로)
    use = re.findall(r'(?:src="|url\(["\']?)(?!https?:|data:|/|#)([^"\'<>)]+\.(?:webp|png|jpe?g|svg))', t)
    twice = sorted({u for u in use if use.count(u) > 1})
    for i, u in enumerate(twice):
        t = t.replace(f'src="{u}"', f'data-same="{i}"')
        t = re.sub(r'url\(["\']?' + re.escape(u) + r'["\']?\)', f'var(--same{i})', t)
    t = re.sub(r'(?<=src=")(?!https?:|data:|/)([^"<>]+\.(?:webp|png|jpe?g|svg))(?=")', lambda m: data(m[1]), t)
    t = re.sub(r'url\((["\']?)(?!https?:|data:|/|#)([^"\')]+)\1\)', lambda m: f'url({data(m[2])})', t)
    if twice:
        put = ('<script>' + json.dumps([data(u) for u in twice]) + '.forEach((u,i)=>{document.documentElement.style.setProperty("--same"+i,`url(${u})`);'
               'document.querySelectorAll(`[data-same="${i}"]`).forEach(e=>{e.src=u})})</script>')
        at = t.index('<script src=')
        t = t[:at] + put + t[at:]
    t = re.sub(r'<script src="(?!https?:|/)([^"]+)"></script>', js, t)
    # 읽던 자리를 호마다 따로 기억하게(주소는 /lab/ 하나이고 호는 ?no=로 나뉜다)
    a = "'big:'+location.pathname"
    if t.count(a) != 1:
        raise SystemExit('읽던 자리를 기억하는 줄을 못 찾음')
    return t.replace(a, a + "+(window.LAB?LAB.no:'')")


def main():
    p = argparse.ArgumentParser(); p.add_argument('dir'); p.add_argument('ledger'); p.add_argument('--no', type=int, required=True); p.add_argument('--label', required=True)
    p.add_argument('--date', required=True); p.add_argument('--at', default='08:00'); p.add_argument('--h', action='append', required=True); a = p.parse_args()
    lab = os.path.join(a.ledger, 'lab'); os.makedirs(lab, exist_ok=True); t = pack(a.dir)
    with open(os.path.join(lab, f'{a.no}.json'), 'w', encoding='utf-8') as f:
        json.dump(t, f, ensure_ascii=False)
    ls = os.path.join(lab, 'issues.json')
    try:
        with open(ls, encoding='utf-8') as f:
            old = json.load(f)['issues']
    except FileNotFoundError:
        old = []
    new = {'no': a.no, 'label': a.label, 'date': a.date, 'open': f'{a.date}T{a.at}:00+09:00', 'h': a.h}
    with open(ls, 'w', encoding='utf-8') as f:
        json.dump({'issues': sorted([x for x in old if x['no'] != a.no] + [new], key=lambda x: x['no'])}, f, ensure_ascii=False, indent=1)
    print(f"{a.label} {len(t) / 1e6:.1f}MB, {new['open']}에 열림")


if __name__ == '__main__':
    main()
