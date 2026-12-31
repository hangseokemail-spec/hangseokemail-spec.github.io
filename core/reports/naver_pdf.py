"""네이버 증권 리서치 화면에서 원문 PDF 주소 찾기. 이 화면을 여는 곳(keep, top, telegram)이 모두 이 한 곳을 쓴다.

2026-12-20부터 화면이 원문을 스스로 불러오지 않고 'PDF 원문 보기' 링크만 단다. 오간 요청만 보던 옛 방식은
그날부터 170건 넘게 모두 '원문 없음'으로 적었다. 그래서 오간 요청과 화면의 링크를 둘 다 본다.
"""


def pick(urls):
    return next((u for u in urls if u and u.split('?')[0].lower().endswith('.pdf')), None)


async def pdf_of(pg, urls):
    """pg = 연 화면, urls = 그 화면이 부른 주소들."""
    u = pick(urls)
    if u:
        return u
    try:
        return pick(await pg.evaluate("() => [...document.querySelectorAll('a[href*=\".pdf\"]')].map(a => a.href)"))
    except Exception:  # noqa: BLE001 — 화면이 안 열렸으면 없음
        return None
