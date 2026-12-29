"""우리 틱톡 계정의 공개 숫자(팔로워·좋아요·최근 영상 조회수)를 모아 data/tiktok.js 로 저장합니다 (계정 성과 페이지용).

GitHub Actions(insights.yml)가 인스타 수집 뒤에 실행합니다. 로그인·키가 필요 없습니다.
- 출처: 틱톡이 외부 사이트용으로 공개하는 계정 임베드 페이지 (https://www.tiktok.com/embed/@아이디)
- 영상: 계정마다 최근 10개, 조회수만 나옵니다 (저장·공유·시청 시간은 틱톡 스튜디오에서만 보입니다)
- 못 읽은 계정은 지난번 숫자를 그대로 두고 errors에 이유를 남깁니다. 막히면 우회하지 않습니다.
"""
import datetime as dt
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "tiktok.js"
KST = dt.timezone(dt.timedelta(hours=9))
ACCOUNTS = ["ian.diary.tw", "yuzu.diary.jp", "praew.diary.th", "tessa.diary.us", "doyun_harin"]
HISTORY_DAYS = 120
GAP = 60          # 계정 사이 간격(초). 붙여서 읽으면 "요청이 너무 많음(429)"으로 막힌다
MAX_WAIT = 150    # 429를 받으면 틱톡이 알려 준 시간(최대 이만큼)을 기다렸다가 한 번만 더 읽는다
STATE = re.compile(r'<script[^>]*id="__FRONTITY_CONNECT_STATE__"[^>]*>(.*?)</script>', re.S)


def load_previous():
    if not OUT.exists():
        return {}
    txt = OUT.read_text(encoding="utf-8")
    try:
        data = json.loads(txt[txt.find("{"):].rstrip().rstrip(";"))
        return {a["username"]: a for a in data.get("accounts", [])}
    except Exception:
        return {}


def parse(html, user):
    m = STATE.search(html)
    if not m:
        raise ValueError("페이지에서 숫자를 찾지 못함")
    for v in json.loads(m.group(1)).get("source", {}).get("data", {}).values():
        info = v.get("userInfo") if isinstance(v, dict) else None
        if info and info.get("uniqueId") == user:
            return info, v.get("videoList") or []
    raise ValueError("계정 정보가 비어 있음")


def fetch(user):
    req = urllib.request.Request(f"https://www.tiktok.com/embed/@{user}", headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return parse(r.read().decode("utf-8", "replace"), user)
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt:
                raise
            wait = e.headers.get("Retry-After", "")
            time.sleep(min(int(wait), MAX_WAIT) if wait.isdigit() else 90)


def build(user, info, videos, old, now):
    today = now.date().isoformat()
    cutoff = (now.date() - dt.timedelta(days=HISTORY_DAYS)).isoformat()
    hist = [h for h in old.get("history", []) if cutoff <= h["date"] != today]
    hist.append({"date": today, "followers": info.get("followerCount")})
    posts = {p["id"]: p for p in old.get("posts", [])}
    for v in videos:
        if v.get("privateItem"):
            continue
        # 영상 번호 앞부분이 만든 시각이다 (예약 영상은 예약을 건 시각)
        made = dt.datetime.fromtimestamp(int(v["id"]) >> 32, KST)
        posts[v["id"]] = {
            "id": v["id"], "type": "틱톡", "url": f"https://www.tiktok.com/@{user}/video/{v['id']}",
            "thumb": v.get("coverUrl"), "posted": made.isoformat(timespec="seconds"),
            "caption": (v.get("desc") or "")[:160], "views": v.get("playCount"),
        }
    return {
        "username": user, "name": info.get("nickname"), "bio": info.get("signature"),
        "avatar": info.get("avatarThumbUrl"), "followers": info.get("followerCount"),
        "likes_total": info.get("heartCount"),
        "posts": sorted(posts.values(), key=lambda p: p["posted"], reverse=True)[:30],
        "history": sorted(hist, key=lambda h: h["date"]), "errors": [],
    }


def main():
    now = dt.datetime.now(KST)
    prev, out, ok = load_previous(), [], 0
    for i, user in enumerate(ACCOUNTS):
        if i:
            time.sleep(GAP)
        old = prev.get(user, {})
        try:
            out.append(build(user, *fetch(user), old, now))
            ok += 1
            print(f"@{user}: 팔로워 {out[-1]['followers']}, 영상 {len(out[-1]['posts'])}개")
        except Exception as e:
            why = f"{type(e).__name__}: {e}"[:120]
            out.append({**{"username": user, "name": None, "followers": None, "posts": [], "history": []}, **old, "errors": [why]})
            print(f"@{user}: 못 읽음 ({why})")
    old_updated = None
    if not ok and OUT.exists():
        m = re.search(r'"updated": "([^"]+)"', OUT.read_text(encoding="utf-8"))
        old_updated = m.group(1) if m else None
    data = {"updated": now.isoformat(timespec="minutes") if ok else old_updated, "accounts": out}
    OUT.write_text("window.TIKTOK = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
