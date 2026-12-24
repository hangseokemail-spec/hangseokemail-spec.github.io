#!/usr/bin/env python3
"""표지 통계 그림 두 장(원본 표지 없이): 가판대 지도, 상과 20년"""
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm, numpy as np, glob
from covers import *
for p in glob.glob('/root/.fonts/Pretendard*'): fm.fontManager.addfont(p)
plt.rcParams.update({'font.family': 'Pretendard', 'axes.unicode_minus': False, 'svg.fonttype': 'none'})
OUT = '../자리/'; INK, MUT = '#1c1c1a', '#77756e'
def rgb(L, C, h):
    a, b = C * np.cos(np.radians(h)), C * np.sin(np.radians(h)); l, m, s = (L + .3963377774 * a + .2158037573 * b) ** 3, (L - .1055613458 * a - .0638541728 * b) ** 3, (L - .0894841775 * a - 1.291485548 * b) ** 3
    v = np.clip([4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s], 0, 1)
    return np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055)
d = table(); D = d.drop_duplicates('f').set_index('f'); K = lambda f: f.replace('new/f', 'new/F')
allf = {K(f) for r in J('p/racks.json') for _, f in r}; hit = {K(dict(r)[s]) for r, s in zip(J('p/racks.json'), J('p/standout.json'))}
X = D.loc[sorted(allf)]
fig = plt.figure(figsize=(13.66, 9.4), facecolor='#fbfbf9'); ax = fig.add_axes([.065, .09, .9, .74], facecolor='none')
def cover(x, y, r, k, z, a=1):
    w, h = .68 * k, 2.05 * k; t = max(.12, r['색1_몫'] / (r['색1_몫'] + r['색2_몫'])); c1, c2 = rgb(r['색1_L'], r['색1_C'], r['색1_h']), rgb(r['색2_L'], r['색2_C'], r['색2_h'])
    ax.add_patch(plt.Rectangle((x - w / 2, y - h / 2), w, h, fc=c1, ec='#a5a39c', lw=.5, zorder=z, alpha=a)); ax.add_patch(plt.Rectangle((x - w / 2, y - h / 2), w, h * (1 - t), fc=c2, ec='none', zorder=z, alpha=a))
S2 = lambda v: np.sqrt(np.maximum(v, 0)) * 10
ax.add_patch(plt.Rectangle((35, S2(15)), 40, 92 - S2(15), fc='#fff0c2', ec='none', zorder=0)); ax.text(35.6, 89, '비고 진한 구석', ha='left', va='center', fontsize=17, weight='bold', color=INK)
for f, r in X.iterrows():
    if f not in hit: cover(r['빈자리'], S2(r['진한색']), r, 1, 2, .8)
for f, r in X.loc[sorted(hit)].iterrows():
    cover(r['빈자리'], S2(r['진한색']), r, 2.05, 5); ax.add_patch(plt.Rectangle((r['빈자리'] - .85, S2(r['진한색']) - 2.5), 1.7, 5.0, fc='none', ec=INK, lw=1.8, zorder=6))
ax.set_xlim(-1, 75); ax.set_ylim(-3, 92); ax.set_xticks([0, 10, 20, 35, 50, 70], ['0', '10', '20', '35', '50', '70%']); ax.set_yticks([S2(v) for v in (0, 2, 5, 15, 30, 50, 75)], ['0', '2', '5', '15', '30', '50', '75%'])
ax.tick_params(length=0, labelsize=12.5, colors=MUT); [s.set_visible(False) for s in ax.spines.values()]; ax.set_xlabel('빈자리: 무늬 없이 고른 칸의 몫', fontsize=13, color=INK, loc='right'); ax.set_ylabel('진한 색이 덮은 몫 (제곱근 눈금)', fontsize=13, color=INK, loc='top')
fig.text(.065, .935, '열두 장 가운데 먼저 보인 표지는 대개 비어 있었다', fontsize=27, weight='bold', color=INK); fig.text(.065, .887, f'같은 갈래 열두 장씩 스물네 칸. 굵은 테두리가 칸마다 맨 먼저 보인 표지다. 작은 네모의 두 색은 그 표지에서 가장 넓은 두 색이다.', fontsize=13.5, color=INK)
fig.text(.065, .022, f'겹친 것을 빼고 {len(X)}장. 고른 이는 사람이 아니라 클로드 하나이고, 35%와 15%는 고른 뒤에 그은 금이다. 표지 2025-12~2027-01.', fontsize=11.5, color=MUT)
fig.savefig(OUT + 'stat-가판대.jpg', dpi=110, pil_kwargs={'quality': 84}); fig.savefig(OUT + 'stat-가판대.svg'); plt.close(fig)
# 2
d = d[~d.f.str.contains('old/bon-appetit|old/vogue')]; n = d[d['set'] == 'new']; T = titles(n); us = T[T.c == 'US']; am = d[d['set'] == 'asme'].groupby('tid')[KEY].mean()
fig = plt.figure(figsize=(13.66, 8.2), facecolor='#fbfbf9'); a1 = fig.add_axes([.05, .17, .42, .58], facecolor='none'); a2 = fig.add_axes([.56, .17, .2, .58], facecolor='none'); rn = np.random.default_rng(3)
G = [('부수만 큼', us[us.mass & ~us.award]['글덩이'], '#b9b6ab'), ('부수 크고\n상 후보', us[us.mass & us.award]['글덩이'], '#5f8f86'), ('상 후보만', us[~us.mass & us.award]['글덩이'], '#176b5d'), ('후보에 오른\n표지 스무 장', am['글덩이'], '#176b5d')]
for i, (k, v, c) in enumerate(G):
    a1.scatter(i + rn.uniform(-.16, .16, len(v)), v, s=62, color=c, ec='#fbfbf9', lw=1, zorder=3); m = v.median(); a1.plot([i - .3, i + .3], [m, m], color=INK, lw=3, zorder=4); a1.text(i + .33, m, f'{m:.0f}', fontsize=17, weight='bold', va='center', color=INK); a1.text(i, -3, f'{k}\n(제호 {len(v)})', ha='center', va='top', fontsize=12.5, color=INK, linespacing=1.35)
a1.set_xlim(-.5, 3.7); a1.set_ylim(-1, 50); a1.set_xticks([]); a1.set_yticks([0, 10, 20, 30, 40, 50]); a1.grid(axis='y', color='#e2e0d8', lw=1); a1.set_axisbelow(True)
o = d[(d['set'] == 'old') & (d.c != 'JP')].groupby('tid')['글넓이'].mean(); w = n[n.tid.isin(o.index)].groupby('tid').agg({'글넓이': 'mean', 'mag': 'first'})
L = sorted([(w['글넓이'][t], o[t], w.mag[t].replace(' Magazine', '')) for t in o.index if t in w.index]); ys = []
for b, a, m in L:
    a2.plot([0, 1], [a, b], color='#c2452d', lw=2, marker='o', ms=6, alpha=.85); y = max(b, (ys[-1] + 1.75) if ys else 0); ys.append(y); a2.text(1.07, y, f'{m}  {a:.0f}→{b:.0f}%', va='center', fontsize=12.5, color=INK)
a2.set_xlim(-.1, 1.05); a2.set_ylim(0, 48); a2.set_xticks([0, 1], ['2005~07', '2026']); a2.set_yticks([0, 10, 20, 30, 40], ['0', '10', '20', '30', '40%']); a2.grid(axis='y', color='#e2e0d8', lw=1); a2.set_axisbelow(True)
for a in (a1, a2): a.tick_params(length=0, labelsize=12.5, colors=MUT); [s.set_visible(False) for s in a.spines.values()]
fig.text(.05, .93, '상 후보 표지는 말수가 적고, 큰 잡지들도 스무 해 사이 말을 줄였다', fontsize=22.5, weight='bold', color=INK)
fig.text(.05, .85, '글덩이 수, 미국 잡지. 점 하나가 제호 하나', fontsize=14, weight='bold', color=INK); fig.text(.05, .815, '갈래를 맞춰 견주면 차이가 반으로 줄고 p=0.09다', fontsize=12.5, color=MUT)
fig.text(.56, .85, '글이 덮은 넓이, 같은 제호의 그때와 지금', fontsize=14, weight='bold', color=INK); fig.text(.56, .815, '미국 아홉, 독일 하나. 열 제호가 모두 줄었다', fontsize=12.5, color=MUT)
fig.savefig(OUT + 'stat-글과상.jpg', dpi=110, pil_kwargs={'quality': 84}); fig.savefig(OUT + 'stat-글과상.svg')
print(L); print(len(X), len(hit))
