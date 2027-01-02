"""이 앱의 이름은 여기 한 곳에서 바꾼다(1/2 06:14 석스님 "지금 Seoks call로 바꾸자". 그 앞 이름은 「지금 사?」).
  python3 tech/name.py "새 이름"     보이는 곳 모두 새 이름으로
  python3 tech/name.py --check       빠진 곳이 있으면 1로 끝남
주소 /tech/는 이미 나간 링크 때문에 그대로 둔다. 석스 콜(/pb/)과 옛 차트(/ta/)의 '기술적 분석'은 다른 화면의 갈래 이름이라 건드리지 않는다."""
import os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
# 파일, 이름이 든 자리(가운데 괄호가 이름)
SPOT = [('tech/index.html', r'(<title>)([^<]+)(</title>)'), ('tech/index.html', r'(class="name" data-go="">)([^<]+)(</button>)'), ('tech/chart.html', r'(<title>큰 차트 - )([^<]+)(</title>)'), ('tech/plan.js', r'(<h1>)([^<]+)(</h1>)'), ('tech/plan.js', r"(document\.title = ')([^']+)(';)"), ('tech/sector.html', r'(<h1>)([^<]+)(</h1>)'), ('tech/README.md', r'(\A# )([^\n]+)(\n)'),
        ('projects.json', r'("id": "tech",\s+"name": ")([^"]+)(")'), ('home.js', r"(\[/\^\\/tech\\//, ')([^']+)('\])"),
        ('core/ui/gate/units.json', r'("tech": \{"name": ")([^"]+)(")'), ('core/workroom/map_state.py', r"(\('tech', ')([^']+)(')"),
        ('tools/GUIDE.md', r'(\| 금융 \| tech \| )([^|]+?)( \|)'), ('wealth/look/view.js', r'(seoks\.app/tech/#\$\{c\.t\}"[^>]*>)([^<]+)(</a>)'),
        ('workroom/say.js', r"(차트/, ')([^']+)(')")]
def main():
    a = sys.argv[1:]; got = {}
    for p, x in SPOT:
        f = os.path.join(R, p); s = open(f, encoding='utf-8').read(); m = re.search(x, s)
        if not m: sys.exit(f'{p}에서 이름 자리를 못 찾음')
        if a and a[0] != '--check':
            s = s[:m.start(2)] + a[0] + s[m.end(2):]; open(f, 'w', encoding='utf-8').write(s); got[p, x] = a[0]
        else: got[p, x] = m[2]
    print('\n'.join(f'{v}  {k[0]}' for k, v in got.items())); return len(set(got.values())) > 1
sys.exit(main())
