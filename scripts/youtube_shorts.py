"""나라별로 최근 며칠 사이 올라와 조회수가 높은 유튜브 쇼츠를 YouTube Data API로 가져옵니다.

사용법:  python scripts/youtube_shorts.py [며칠]      (기본 7일)
API 키는 PC의 사용자 환경 변수 YOUTUBE_API_KEY에서 읽습니다(저장소에는 넣지 않음).
결과: data/raw/youtube_<오늘날짜>.json  (나라별 일반·뷰티 쇼츠 목록, 실제 조회수 포함)

할당량: 하루 10,000 단위 중 1회 실행에 약 1,500 단위를 씁니다(검색 14회 × 100 + 상세 조회).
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
        res = call("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50]))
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
    }


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    result = {"collected_at": dt.datetime.now().isoformat(timespec="minutes"), "days": days, "countries": {}}
    for code, c in COUNTRIES.items():
        block = {}
        for kind, q in (("general", None), ("beauty", c["beauty"])):
            ids = search(code, c["lang"], since, q)
            vids = [simplify(v) for v in details(ids)]
            vids = [v for v in vids if v["seconds"] <= MAX_SECONDS]
            vids.sort(key=lambda v: v["views"], reverse=True)
            block[kind] = vids[:30]
        result["countries"][code] = block
        print(f"{code}: 일반 {len(block['general'])}개, 뷰티 {len(block['beauty'])}개")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"youtube_{dt.date.today().isoformat()}.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"저장: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
