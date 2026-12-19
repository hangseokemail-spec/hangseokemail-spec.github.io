"""short.py — '오늘의 한 장' 아래 짧은 영상 칸용 20~40초 편집본.

같은 엔진(plan.build short=True): 컷 빠르게(사진 0.5~1마디·영상 1.2~3초), 자막 1.6배, 콜드 오픈 없음,
최소 기준은 grammar.short(8장면·20초, 아스트라 5절 — 효과 1개·자막 2개까지). 소리 없이 자동재생을 가정한 판(<id>_music_only.mp4 — 원음 없이 음악만,
자막이 이야기를 함)과 원음 있는 판(<id>.mp4)을 함께 만든다(영상은 한 번만 렌더, 소리만 두 번 섞음).
기본 크기는 1080×1920 세로(칸에 맞춰 --size로 바꿈).
  python3 -m film2.short items.json --songs a.mp3 b.mp3 --out out/S1 --id S1 --log music_log.json
"""
import argparse, json, sys

from .common import load_json
from .film import make_film


def make_short(items, songs, out_dir, film_id, log, theme=None, size=(1080, 1920), seed=None, cache_dir=None, story_theme=None, render=True):
    return make_film(items, None, songs, out_dir, film_id, log, theme=theme, seed=seed, short=True,
                     cache_dir=cache_dir, w=size[0], h=size[1], story_theme=story_theme, render=render)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('items'); ap.add_argument('--songs', nargs='+', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--id', required=True); ap.add_argument('--log', default='music_log.json'); ap.add_argument('--theme')
    ap.add_argument('--size', default='1080x1920')
    a = ap.parse_args(argv)
    its = load_json(a.items)
    its = its['items'] if isinstance(its, dict) else its
    w, h = map(int, a.size.split('x'))
    r = make_short(its, a.songs, a.out, a.id, a.log, a.theme, (w, h))
    json.dump(r, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
