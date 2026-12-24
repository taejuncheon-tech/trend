"""주차 JSON(data/incoming/<주차>.json)을 검증한 뒤 data/trends.js에 합칩니다.

사용법:  python scripts/merge_week.py data/incoming/2026-W52.json
같은 id의 주차가 이미 있으면 새 내용으로 교체합니다.
검증에 실패하면 trends.js를 건드리지 않고 오류를 출력한 뒤 종료 코드 1로 끝납니다.
"""
import json
import re
import sys
from pathlib import Path

# 윈도우 콘솔(cp949)에서도 한글·특수문자 출력이 깨지지 않게
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
TRENDS_JS = ROOT / "data" / "trends.js"
PREFIX = "window.TRENDS = "

CATEGORIES = {"meme", "challenge", "viral"}
COUNTRIES = {"KR", "US", "SG", "TH", "JP", "TW", "AU"}
FIELDS = {"beauty", "general"}
PLATFORMS = {"tiktok", "reels", "shorts", "x", "douyin", "xhs", "other"}
SOURCE_TYPES = {"official", "article", "observed", "platform"}
TIMINGS = {"go", "hurry", "over"}
VIDEO_PLATFORMS = {"tiktok", "shorts", "reels"}
VIDEO_URL = re.compile(r"^https://(www\.|m\.|vm\.|vt\.)?(tiktok\.com/(@[^/]+/video/\d+|[A-Za-z0-9]+/?$)|youtube\.com/shorts/[\w-]+|youtu\.be/[\w-]+|instagram\.com/(reel|reels|p)/[\w-]+)")


def load_trends():
    if not TRENDS_JS.exists():
        return {"weeks": []}
    text = TRENDS_JS.read_text(encoding="utf-8").strip()
    if text.startswith(PREFIX):
        text = text[len(PREFIX):]
    text = text.rstrip(";").strip()
    return json.loads(text) if text else {"weeks": []}


def save_trends(data):
    data["weeks"].sort(key=lambda w: w["date"], reverse=True)
    body = json.dumps(data, ensure_ascii=False, indent=1)
    TRENDS_JS.write_text(PREFIX + body + ";\n", encoding="utf-8")


def validate(week):
    errs = []
    for key in ("id", "label", "date", "items"):
        if key not in week:
            errs.append(f"주차에 '{key}' 없음")
    if errs:
        return errs
    if not re.fullmatch(r"\d{4}-W\d{2}", week["id"]):
        errs.append(f"id 형식 오류: {week['id']} (예: 2026-W52)")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", week["date"]):
        errs.append(f"date 형식 오류: {week['date']} (예: 2026-12-28)")
    seen = set()
    for i, it in enumerate(week["items"]):
        tag = f"items[{i}] '{it.get('title', '?')}'"
        for key in ("id", "category", "country", "field", "title", "summary"):
            if not it.get(key):
                errs.append(f"{tag}: '{key}' 비어 있음")
        if it.get("id") in seen:
            errs.append(f"{tag}: id 중복 {it.get('id')}")
        seen.add(it.get("id"))
        if it.get("category") not in CATEGORIES:
            errs.append(f"{tag}: category는 {sorted(CATEGORIES)} 중 하나")
        if it.get("country") not in COUNTRIES:
            errs.append(f"{tag}: country는 {sorted(COUNTRIES)} 중 하나")
        if it.get("field") not in FIELDS:
            errs.append(f"{tag}: field는 {sorted(FIELDS)} 중 하나")
        for p in it.get("platforms", []):
            if p not in PLATFORMS:
                errs.append(f"{tag}: 알 수 없는 platform '{p}'")
        if it.get("timing") not in TIMINGS:
            errs.append(f"{tag}: timing은 {sorted(TIMINGS)} 중 하나 (필수)")
        m = it.get("metric")
        if m:
            if not m.get("text"):
                errs.append(f"{tag}: metric.text 비어 있음")
            if m.get("source_type") not in SOURCE_TYPES:
                errs.append(f"{tag}: metric.source_type은 {sorted(SOURCE_TYPES)} 중 하나")
        srcs = it.get("sources") or []
        vids = it.get("videos") or []
        if not vids:
            errs.append(f"{tag}: 실제 영상 링크(videos)가 최소 1개 필요")
        for v in vids:
            u = str(v.get("url", ""))
            if v.get("platform") not in VIDEO_PLATFORMS:
                errs.append(f"{tag}: videos.platform은 {sorted(VIDEO_PLATFORMS)} 중 하나")
            if not VIDEO_URL.match(u):
                errs.append(f"{tag}: 영상 링크 형식 오류 {u} (틱톡 /video/, 쇼츠 /shorts/, 릴스 /reel/ 주소만)")
        for s in srcs:
            if not str(s.get("url", "")).startswith(("http://", "https://")):
                errs.append(f"{tag}: 출처 URL 오류 {s.get('url')}")
        if it.get("idea") and it.get("field") != "beauty":
            errs.append(f"{tag}: idea(응용 아이디어)는 뷰티 항목에만")
    return errs


def main():
    if len(sys.argv) != 2:
        print("사용법: python scripts/merge_week.py data/incoming/<주차>.json")
        sys.exit(2)
    path = Path(sys.argv[1])
    week = json.loads(path.read_text(encoding="utf-8"))
    errs = validate(week)
    if errs:
        print("검증 실패: trends.js는 바뀌지 않았습니다:")
        for e in errs:
            print(" -", e)
        sys.exit(1)
    data = load_trends()
    data["weeks"] = [w for w in data["weeks"] if w["id"] != week["id"]] + [week]
    save_trends(data)
    by_country = {}
    for it in week["items"]:
        by_country[it["country"]] = by_country.get(it["country"], 0) + 1
    print(f"OK: {week['id']} ({week['label']}) {len(week['items'])}개 합침, 국가별 {by_country}")


if __name__ == "__main__":
    main()
