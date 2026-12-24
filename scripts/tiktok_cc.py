"""TikTok 크리에이티브 센터에서 나라별 인기 해시태그·영상(최근 7일)을 가져옵니다.

사용법:  python scripts/tiktok_cc.py [기간일수: 7 또는 30]
필요:    python -m pip install playwright  →  python -m playwright install chromium   (처음 한 번)
결과:    data/raw/tiktok_<오늘날짜>.json

페이지를 실제 브라우저로 열고, 페이지가 불러오는 공식 데이터(JSON)를 그대로 받아 저장합니다.
로그인 없이: 나라별 해시태그 상위 3개(+대표 크리에이터), 영상 순위(미국·일본·태국만) 정렬별 4개.
더 많이 받으려면 한 번만:  python scripts/tiktok_cc.py login   (틱톡 비즈니스 계정으로 로그인)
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
PROFILE = ROOT / "config" / "tiktok_profile"   # 로그인 상태 보관(깃에 올라가지 않음)
BASE = "https://ads.tiktok.com/creative/creativeCenter/trends"
HASHTAG_URL = BASE + "/hashtag?period={p}&countryCode={c}&region={c}"
VIDEO_URL = BASE + "/video?period={p}&countryCode={c}&region={c}"
COUNTRIES = ["KR", "US", "SG", "TH", "JP", "TW", "AU"]
# 2026-12 기준 크리에이티브 센터는 인기 영상 순위를 이 나라들만 제공한다
VIDEO_COUNTRIES = {"US", "JP", "TH", "ID", "VN"}
VIDEO_SORTS = ["Highest video views", "Highest engagement", "Highest 6s views"]


def router_hashtags(page):
    """페이지에 함께 내려오는 해시태그 순위 데이터를 꺼낸다."""
    return page.evaluate("""() => {
      const L = (window._ROUTER_DATA || {}).loaderData || {};
      const out = [];
      for (const v of Object.values(L)) {
        for (const q of ((v && v.dehydratedState && v.dehydratedState.queries) || [])) {
          const k = q.queryKey || [];
          if (k[0] === 'popular' && k[1] === 'hashtags') {
            for (const pg of ((q.state.data || {}).pages || [])) out.push(...(pg.data || []));
          }
        }
      }
      return out;
    }""")


def tidy_hashtag(h):
    creators = [{"handle": c.get("handleName"), "nickname": c.get("nickname"),
                 "followers": c.get("followedCnt"), "country": c.get("countryCode")}
                for c in (h.get("topCreators") or [])]
    return {"rank": h.get("rankIndex"), "name": h.get("hashtagName"),
            "posts": h.get("publishCnt"), "views": h.get("vv"),
            "trend": h.get("popularityCurve"), "top_creators": creators,
            "tag_url": f"https://www.tiktok.com/tag/{h.get('hashtagName')}"}


def tidy_video(e, sort):
    a = e.get("itemAuthorInfo") or {}
    i = e.get("itemInfo") or {}
    m = e.get("itemMetrics") or {}
    handle = a.get("handlerName")
    vid = i.get("itemID")
    return {"sort": sort, "title": i.get("title"), "creator": "@" + handle if handle else None,
            "followers": (e.get("itemAuthorMetrics") or {}).get("followers"),
            "views": m.get("videoViews"), "organic_views": m.get("organicVideoViews"),
            "engagement_rate": m.get("engagementRate"), "created": i.get("createTime"),
            "item_id": vid,
            "url": f"https://www.tiktok.com/@{handle}/video/{vid}" if handle and vid else None}


def get_country(page, c, period):
    res = {"hashtags": [], "videos": []}
    # 해시태그
    hits = []

    def on_tag(resp):
        if "popular" in resp.url and "hashtag" in resp.url.lower():
            try:
                hits.append(resp.json())
            except Exception:
                pass
    page.on("response", on_tag)
    page.goto(HASHTAG_URL.format(p=period, c=c), wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(5000)
    tags = router_hashtags(page) or []
    # 로그인 상태면 '더 보기'로 더 불러온다
    for _ in range(3):
        btn = page.get_by_text("View more", exact=True)
        if btn.count() == 0:
            break
        try:
            btn.first.click(timeout=3000)
            page.wait_for_timeout(2500)
        except Exception:
            break
    page.remove_listener("response", on_tag)
    seen = {t.get("hashtagName") for t in tags}
    for h in hits:
        stack = [h]
        while stack:
            o = stack.pop()
            if isinstance(o, list):
                for x in o:
                    if isinstance(x, dict) and x.get("hashtagName") and x["hashtagName"] not in seen:
                        seen.add(x["hashtagName"]); tags.append(x)
                    else:
                        stack.append(x)
            elif isinstance(o, dict):
                stack.extend(o.values())
    res["hashtags"] = [tidy_hashtag(h) for h in tags]

    # 인기 영상
    if c in VIDEO_COUNTRIES:
        got = []
        current = {"sort": VIDEO_SORTS[0]}

        def on_vid(resp):
            if "GetTopContentsList" in resp.url:
                try:
                    for e in resp.json().get("entityInfos") or []:
                        got.append(tidy_video(e, current["sort"]))
                except Exception:
                    pass
        page.on("response", on_vid)
        page.goto(VIDEO_URL.format(p=period, c=c), wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(6000)
        for s in VIDEO_SORTS[1:]:
            current["sort"] = s
            try:
                page.get_by_text(s, exact=True).first.click(timeout=4000)
                page.wait_for_timeout(3500)
            except Exception:
                pass
        page.remove_listener("response", on_vid)
        uniq = {}
        for v in got:
            if v["url"] and v["url"] not in uniq:
                uniq[v["url"]] = v
        res["videos"] = list(uniq.values())
    return res


def open_browser(p, headless):
    PROFILE.mkdir(parents=True, exist_ok=True)
    return p.chromium.launch_persistent_context(
        str(PROFILE), headless=headless, locale="en-US", viewport={"width": 1366, "height": 900},
        user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"))


def run(headless, period):
    from playwright.sync_api import sync_playwright
    result = {}
    with sync_playwright() as p:
        ctx = open_browser(p, headless)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        for c in COUNTRIES:
            try:
                result[c] = get_country(page, c, period)
            except Exception as e:
                print(f"  {c}: 실패 ({e.__class__.__name__})")
                result[c] = {"hashtags": [], "videos": []}
            note = "" if c in VIDEO_COUNTRIES else " (이 나라는 영상 순위 미제공)"
            print(f"{c}: 해시태그 {len(result[c]['hashtags'])}, 영상 {len(result[c]['videos'])}{note}")
        ctx.close()
    return result


def login():
    """브라우저 창을 띄워 틱톡 비즈니스 계정으로 한 번 로그인해 두면 더 많은 순위를 받을 수 있다."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = open_browser(p, False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(BASE + "/hashtag?period=7&countryCode=KR&region=KR")
        input("열린 창에서 로그인을 마친 뒤 이 창에서 Enter를 누르세요...")
        ctx.close()
    print("로그인 상태를 저장했습니다.")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "login":
        login()
        return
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
