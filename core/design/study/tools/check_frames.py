#!/usr/bin/env python3
"""틀 카드 거르기: check_frames.py <frames 폴더> [원본 그림 폴더 …]   칸 빠짐, 본 장 수, 넓이 합, 실물, 원본 섞임"""
import glob, hashlib, json, os, re, sys

# J팀(미술 작품) 틀은 id가 j-로 시작하고 field가 all, pages_seen 대신 works_seen 둘 넘게, keep은 있을 때만, 실물 그림은 demo.jpg 한 장이면 된다(teams/J.md)
NEED = 'id name date site url made field seen pages_seen award use avoid color shapes keep change grid measured by rebuild'.split()
md5 = lambda f: hashlib.md5(open(f, 'rb').read()).hexdigest()


def problems(d, refs):
    k, out = os.path.basename(d.rstrip('/')), []
    try:
        c = json.load(open(d + 'card.json', encoding='utf-8'))
    except (OSError, ValueError) as e:
        return [f'카드 못 읽음 {e}']
    art = k.startswith('j-')
    out += ['빈칸 ' + x for x in NEED if x not in c and not (art and x in ('pages_seen', 'shapes', 'keep', 'change', 'grid', 'award'))]
    if art and c.get('works_seen', 0) < 2:
        out.append('작품 두 점을 못 봄')
    if c.get('id') != k or not (k.startswith('f-') or art):
        out.append('id가 폴더와 다르거나 f-로 시작하지 않음')
    if c.get('field') != 'all' if art else c.get('field') not in ('app', 'ppt', 'game', 'mag'):
        out.append('field')
    if not art and c.get('seen') and c.get('pages_seen', 0) < 4:
        out.append('네 장을 못 봄')
    m = c.get('made') or {}
    if m.get('at') and not re.fullmatch(r'\d{4}(-\d{2})?', str(m['at'])) or not m.get('how'):
        out.append('made 꼴')
    col = c.get('color') or {}
    s = sum(float(r.get('area') or 0) for r in col.get('roles', []))
    if not 40 <= s <= 101:
        out.append(f'넓이 합 {s:.0f}')
    out += ['color.' + x for x in ('roles', 'pairs', 'mix', 'never') if not col.get(x)]
    if not art and len(c.get('keep') or []) < 2:
        out.append('keep이 둘보다 적음')
    fs = [f for f in glob.glob(d + '**', recursive=True) if os.path.isfile(f)]
    if sum(map(os.path.getsize, fs)) > 2e6:
        out.append('2MB 넘음')
    if not any(f.endswith(('demo.html', 'demo.pptx')) for f in fs):
        out.append('실물 없음')
    if art and not any(f.endswith('demo.jpg') for f in fs):
        out.append('demo.jpg 없음')
    if not art and len([f for f in fs if re.search(r'demo-\d\.jpg$', f)]) < 3:
        out.append('demo-1~3.jpg 없음')
    for f in fs:
        if md5(f) in refs:
            out.append('원본 그림 섞임 ' + os.path.basename(f))
        if f.endswith('.html') and re.search(r'(src|href)=["\']https?://|url\(["\']?https?://|@import', open(f, encoding='utf-8').read()):
            out.append('바깥 파일을 부름')
    return out


if __name__ == '__main__':
    refs = {md5(f) for r in sys.argv[2:] for f in glob.glob(r + '/**/*.jpg', recursive=True)}
    ds = sorted(glob.glob(os.path.join(sys.argv[1], '*/')))
    bad = {os.path.basename(d[:-1]): p for d in ds if (p := problems(d, refs))}
    for k, v in bad.items():
        print(k, v)
    print('틀', len(ds), '문제', len(bad))
    sys.exit(bool(bad))
