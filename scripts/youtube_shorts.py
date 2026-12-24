"""나라별로 최근 며칠 사이 올라와 조회수가 높은 유튜브 쇼츠를 YouTube Data API로 가져옵니다.

사용법:  python scripts/youtube_shorts.py [며칠]      (기본 7일)
API 키는 PC의 사용자 환경 변수 YOUTUBE_API_KEY에서 읽습니다(저장소에는 넣지 않음).
결과: data/raw/youtube_<오늘날짜>.json  (나라별 일반·뷰티 쇼츠 목록, 실제 조회수 포함)

할당량: 하루 10,000 단위 중 1회 실행에 약 1,500 단위를 씁니다(검색 14회 × 100 + 상세·채널 조회).
각 영상에 local(그 나라 영상 근거 있음), in_countries(몇 개 나라 목록에 나왔는지)가 붙습니다.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw"
API = "https://www.googleapis.com/youtube/v3/"

# 나라 코드: 검색 지역, 언어, 뷰티 검색어
COUNTRIES = {
    "KR": {"lang": "ko", "beauty": "피부관리|스킨케어|메이크업|피부과"},
    "US": {"lang": "en", "beauty": "skincare|makeup|grwm|dermatologist"},
    "SG": {"lang": "en", "beauty": "skincare|makeup|grwm"},
    "TH": {"lang": "th", "beauty": "สกินแคร์|แต่งหน้า|ผิว"},
    "JP": {"lang": "ja", "beauty": "スキンケア|メイク|美容"},
    "TW": {"lang": "zh-Hant", "beauty": "保養|化妝|美妝"},
    "AU": {"lang": "en", "beauty": "skincare|makeup|grwm"},
}
MAX_SECONDS = 180  # 쇼츠 최대 길이
# 따라 만들 수 없는 카테고리: 1 영화/애니, 20 게임, 25 뉴스, 17 스포츠, 44 예고편
SKIP_CATEGORIES = {"1", "17", "20", "25", "44"}
# 나라별 문자: 제목·설명에 이 문자가 있으면 그 나라 크리에이터일 가능성이 높다
SCRIPT = {"KR": r"[\uac00-\ud7a3]", "TH": r"[\u0e00-\u0e7f]", "JP": r"[\u3040-\u30ff]", "TW": r"[\u4e00-\u9fff]"}


def key():
    k = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not k and os.name == "nt":
        # 작업 스케줄러 등에서 환경 변수가 아직 안 잡혔을 때 레지스트리(사용자 변수)에서 직접 읽기
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
                k = str(winreg.QueryValueEx(h, "YOUTUBE_API_KEY")[0]).strip()
        except OSError:
            k = ""
    if not k:
        print("YOUTUBE_API_KEY가 없습니다. README의 'YouTube 키 저장'을 보세요.")
        sys.exit(2)
    return k


def call(endpoint, **params):
    params["key"] = key()
    url = API + endpoint + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        raise SystemExit(f"YouTube API 오류 {e.code}: {body[:300]}")


def seconds(iso):
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 10**9
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def search(region, lang, since, q=None):
    p = dict(part="id", type="video", videoDuration="short", order="viewCount",
             regionCode=region, relevanceLanguage=lang, publishedAfter=since, maxResults=50)
    if q:
        p["q"] = q
    return [it["id"]["videoId"] for it in call("search", **p).get("items", [])]


def details(ids):
    out = []
    for i in range(0, len(ids), 50):
        res = call("videos", part="snippet,statistics,contentDetails,status", id=",".join(ids[i:i + 50]))
        out += res.get("items", [])
    return out


def simplify(v):
    sn, st = v["snippet"], v.get("statistics", {})
    return {
        "url": f"https://www.youtube.com/shorts/{v['id']}",
        "title": sn.get("title", ""),
        "channel": sn.get("channelTitle", ""),
        "published": sn.get("publishedAt", "")[:10],
        "views": int(st.get("viewCount", 0)),
        "likes": int(st.get("likeCount", 0)) if "likeCount" in st else None,
        "comments": int(st.get("commentCount", 0)) if "commentCount" in st else None,
        "seconds": seconds(v.get("contentDetails", {}).get("duration")),
        "tags": (sn.get("tags") or [])[:12],
        "description": (sn.get("description") or "")[:300],
        "lang": sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "",
        "category": sn.get("categoryId", ""),
        "kids": bool(v.get("status", {}).get("madeForKids")),
        "channel_id": sn.get("channelId", ""),
    }


def channel_countries(ids):
    out = {}
    ids = list(dict.fromkeys(i for i in ids if i))
    for i in range(0, len(ids), 50):
        res = call("channels", part="snippet", id=",".join(ids[i:i + 50]))
        for c in res.get("items", []):
            out[c["id"]] = c.get("snippet", {}).get("country", "")
    return out


def is_local(v, code):
    """그 나라 영상으로 볼 근거: 채널 국가가 같거나, 그 나라 문자를 쓰거나, 언어 코드가 맞음."""
    if v.get("channel_country") == code:
        return True
    txt = v["title"] + " " + v["description"]
    if code in SCRIPT and re.search(SCRIPT[code], txt):
        if code == "TW":  # 한자는 일본어에도 쓰이므로 가나가 없을 때만
            return not re.search(SCRIPT["JP"], txt)
        return True
    lang = (v.get("lang") or "").lower()
    want = {"KR": "ko", "TH": "th", "JP": "ja", "TW": "zh"}.get(code)
    return bool(want and lang.startswith(want))


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    result = {"collected_at": dt.datetime.now().isoformat(timespec="minutes"), "days": days, "countries": {}}
    raw = {}
    for code, c in COUNTRIES.items():
        raw[code] = {}
        for kind, q in (("general", None), ("beauty", c["beauty"])):
            vids = [simplify(v) for v in details(search(code, c["lang"], since, q))]
            raw[code][kind] = [v for v in vids if v["seconds"] <= MAX_SECONDS and not v["kids"]
                               and v["category"] not in SKIP_CATEGORIES]
    # 채널 국가 채우기
    chans = channel_countries([v["channel_id"] for b in raw.values() for l in b.values() for v in l])
    # 여러 나라 목록에 똑같이 나오는 영상 = 전 세계 인기(그 나라 트렌드 근거로는 약함)
    seen = {}
    for code, b in raw.items():
        for l in b.values():
            for v in l:
                seen.setdefault(v["url"], set()).add(code)
    for code, b in raw.items():
        block = {}
        for kind, vids in b.items():
            for v in vids:
                v["channel_country"] = chans.get(v["channel_id"], "")
                v["in_countries"] = len(seen[v["url"]])
                v["local"] = is_local(v, code)
            vids.sort(key=lambda v: (not v["local"], -v["views"]))
            block[kind] = vids[:30]
        result["countries"][code] = block
        loc = sum(1 for v in block["general"] + block["beauty"] if v["local"])
        print(f"{code}: 일반 {len(block['general'])}개, 뷰티 {len(block['beauty'])}개 (그 나라 영상 {loc}개)")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"youtube_{dt.date.today().isoformat()}.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"저장: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
