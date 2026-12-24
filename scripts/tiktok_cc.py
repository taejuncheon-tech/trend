"""TikTok 크리에이티브 센터에서 나라별 인기 해시태그·음원·영상(최근 7일)을 가져옵니다.

사용법:  python scripts/tiktok_cc.py [기간일수: 7 또는 30]
필요:    python -m pip install playwright  →  python -m playwright install chromium   (처음 한 번)
결과:    data/raw/tiktok_<오늘날짜>.json

페이지를 실제 브라우저로 열고, 페이지가 불러오는 공식 데이터(JSON)를 그대로 받아 저장합니다.
화면 구조가 바뀌어도 데이터 요청만 같으면 동작합니다.
"""
import datetime as dt
import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw"
BASE = "https://ads.tiktok.com/business/creativecenter/inspiration/popular"
PAGES = {
    "hashtags": BASE + "/hashtag/pc/en?period={p}&countryCode={c}",
    "songs": BASE + "/music/pc/en?period={p}&countryCode={c}",
    "videos": BASE + "/pc/en?period={p}&countryCode={c}",
}
COUNTRIES = ["KR", "US", "SG", "TH", "JP", "TW", "AU"]


def find_list(obj):
    """응답 JSON 안에서 가장 긴 '사전들의 목록'을 찾아 돌려준다."""
    best = []
    stack = [obj]
    while stack:
        o = stack.pop()
        if isinstance(o, list):
            if o and all(isinstance(x, dict) for x in o) and len(o) > len(best):
                best = o
            stack.extend(o)
        elif isinstance(o, dict):
            stack.extend(o.values())
    return best


def tidy(kind, item):
    """자주 쓰는 필드만 뽑고, 영상 링크를 만들어 둔다. 원본도 함께 남긴다."""
    g = item.get
    out = {"rank": g("rank")}
    if kind == "hashtags":
        out.update(name=g("hashtag_name"), posts=g("publish_cnt"), views=g("video_views"),
                   rank_diff=g("rank_diff"), industry=(g("industry_info") or {}).get("value"))
    elif kind == "songs":
        out.update(title=g("title"), author=g("author"), rank_diff=g("rank_diff"),
                   url=g("link"), promoted=g("promoted"))
    else:
        vid = g("item_id") or g("id")
        a = g("author")
        author = g("author_unique_id") or (a.get("unique_id") if isinstance(a, dict) else None)
        out.update(title=g("title") or g("desc"), likes=g("like_cnt") or g("likes"), views=g("play_cnt") or g("views"),
                   comments=g("comment_cnt"), shares=g("share_cnt"), item_id=vid,
                   url=g("item_url") or (f"https://www.tiktok.com/@{author}/video/{vid}" if vid and author else None))
    out["raw"] = item
    return out


def grab(page, url):
    hits = []

    def on_response(resp):
        u = resp.url
        if "creative_radar_api" in u or ("/api/" in u and "popular" in u):
            try:
                hits.append((u, resp.json()))
            except Exception:
                pass

    page.on("response", on_response)
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(6000)
    page.mouse.wheel(0, 3000)
    page.wait_for_timeout(3000)
    page.remove_listener("response", on_response)
    best = []
    for _, data in hits:
        lst = find_list(data)
        if len(lst) > len(best):
            best = lst
    return best


def run(headless, period):
    from playwright.sync_api import sync_playwright
    result = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        ctx = browser.new_context(locale="en-US", viewport={"width": 1366, "height": 900},
                                  user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"))
        page = ctx.new_page()
        for c in COUNTRIES:
            result[c] = {}
            for kind, tpl in PAGES.items():
                try:
                    items = grab(page, tpl.format(p=period, c=c))
                except Exception as e:
                    print(f"  {c} {kind}: 실패 ({e.__class__.__name__})")
                    items = []
                result[c][kind] = [tidy(kind, it) for it in items]
            print(f"{c}: 해시태그 {len(result[c]['hashtags'])}, 음원 {len(result[c]['songs'])}, 영상 {len(result[c]['videos'])}")
        browser.close()
    return result


def main():
    period = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("playwright가 없습니다. README의 '틱톡 도구 설치'를 보세요.")
        sys.exit(2)
    data = run(True, period)
    total = sum(len(v) for c in data.values() for v in c.values())
    if total == 0:
        print("화면 없이 열었을 때 데이터가 비어 있어 브라우저 창을 띄워 다시 시도합니다.")
        data = run(False, period)
        total = sum(len(v) for c in data.values() for v in c.values())
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"tiktok_{dt.date.today().isoformat()}.json"
    out.write_text(json.dumps({"collected_at": dt.datetime.now().isoformat(timespec="minutes"),
                               "period_days": period, "countries": data}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"저장: {out.relative_to(ROOT)} (항목 {total}개)")
    if total == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
