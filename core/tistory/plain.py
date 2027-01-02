#!/usr/bin/env python3
"""쓴 글(md)을 티스토리 편집기에서 직접 친 것과 같은 html로 바꾼다. 꾸밈이 없다.
python3 core/tistory/plain.py <판.json> <글.md>  →  글.json {key, rank, title, tags, html}   html의 {{파일|사진 설명|대체 글}} 자리에 올린 그림이 들어간다
"""
import html, json, pathlib, re, sys
import to_html as T

BAN = re.compile(r"투자 ?권유|권유가 아|투자의? 책임|투자 판단|책임은|본인에게 있|—|→")
P = '<p data-ke-size="size16">{}</p>\n'
J = '<p style="text-align: justify;" data-ke-size="size16"><span style="font-size: 17px; color: #222222;">{}</span></p>\n'  # 본문은 양쪽 정렬, 17px, 진한 글자색(12/29). 크기를 p에 넣으면 휴대폰 줄 높이가 줄어 span에 넣는다. word-break: keep-all은 낱말 사이가 벌어져 쓰지 않는다


def nums(s):
    return set(re.findall(r"\d+(?:\.\d+)?", s.replace(",", "")))


def make(src, md, extra=""):
    """extra: 기사에 없지만 따로 확인해 쓴 숫자(쉼표로)"""
    date, front = T.load(src)
    md = pathlib.Path(md)
    a = next(x for x in front["hot"] if x["rank"] == int(md.stem))
    title, *parts = [p.strip() for p in md.read_text().split("\n\n") if p.strip()]
    title, out = title.lstrip("# "), []
    if any(p.startswith("[그림") for p in parts):
        print("그림이 없는 자리가 있어 올릴 파일은 만들지 않음")
    for p in parts:
        if m := re.fullmatch(r'!\[(.*?)\]\((\S+?)(?: "(.+?)")?\)', p):
            if not (md.parent / m[2]).exists():
                sys.exit("그림 없음: " + m[2])
            out.append("{{" + "|".join(x or "" for x in m.groups()[1:] + (m[1],)) + "}}\n")
        elif p.startswith("## "):
            out.append(f'<h3 data-ke-size="size23">{html.escape(p[3:])}</h3>\n')
        else:
            out.append(J.format(html.escape(p, False)) + P.format("&nbsp;"))
    post = {"key": T.key(date, a["title"]), "rank": a["rank"], "title": title, "tags": T.tags(a), "html": "".join(out)}
    text = title + "\n" + "\n".join(x for x in parts if not x.startswith("!["))
    bad = T.leaks(post, a) + sorted({m[0] for m in BAN.finditer(text)})
    odd = sorted(nums(text) - nums(json.dumps(a, ensure_ascii=False)) - set(filter(None, extra.split(","))))
    if bad or odd:
        sys.exit(f"멈춤. 쓰면 안 되는 말: {bad} / 기사에 없는 숫자: {odd}")
    if "[그림" in text:
        return print("글만 확인됨", len(text), "자")
    md.with_suffix(".json").write_text(json.dumps(post, ensure_ascii=False, indent=1) + "\n")
    print("됨", len(text), "자")


if __name__ == "__main__":
    make(*sys.argv[1:])
