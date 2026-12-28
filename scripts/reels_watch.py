"""관찰 목록(data/reels_watchlist.json)에 있는 인스타 계정들의 최근 릴스를 가져와
평소보다 반응이 튄 릴스(최근 바이럴)를 골라 냅니다. Instagram Graph API의 Business Discovery를 씁니다.

사용법:  python scripts/reels_watch.py [최근 며칠: 기본 14]
필요:    PC 사용자 환경 변수 META_USER_TOKEN (Graph API 탐색기에서 연장한 사용자 토큰)
         처음 실행할 때 이 토큰으로 '만료 없는 페이지 토큰'을 받아 config/meta_page_token.json에 저장하고,
         이후에는 그 토큰을 씁니다(config/ 폴더는 GitHub에 올라가지 않음).
결과:    data/raw/reels_<오늘날짜>.json

해시태그: watchlist의 "_hashtags"(나라별 현지 해시태그)로 인기 게시물(top_media)도 가져옵니다.
      우리 계정 1개당 7일에 해시태그 30개까지만 검색할 수 있어서, 한 번 실행에 나라당 7개 이하로 씁니다.
      (앱에 'Instagram Public Content Access' 기능이 없으면 이 부분만 건너뜁니다.)

판정: 계정의 최근 릴스 조회수 중앙값 대비 몇 배인지(boost)를 계산합니다.
      boost 2.5 이상이면 viral 후보로 표시합니다. 비즈니스·크리에이터 계정만 조회할 수 있습니다.
"""
import datetime as dt
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
WATCHLIST = ROOT / "data" / "reels_watchlist.json"
CACHE = ROOT / "config" / "meta_page_token.json"
OUT_DIR = ROOT / "data" / "raw"
GRAPH = "https://graph.facebook.com/v27.0/"
IG_USER_ID = os.environ.get("META_IG_USER_ID", "17841480796594356")  # 조회에 쓰는 우리 계정(otenaclinic_th)
VIRAL_BOOST = 2.5


def env(name):
    v = os.environ.get(name, "").strip()
    if not v and os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
                v = str(winreg.QueryValueEx(h, name)[0]).strip()
        except OSError:
            v = ""
    return v


def get(path, token, **params):
    params["access_token"] = token
    url = GRAPH + path + "?" + urllib.parse.urlencode(params, safe="(){},.")
    last = ""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            try:
                err = json.load(e).get("error", {})
            except Exception:
                err = {"message": str(e)}
            if e.code >= 500 and attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            return {"error": err}
        except Exception as e:  # 시간 초과, 연결 끊김 등은 잠시 뒤 다시 시도
            last = f"{type(e).__name__}: {e}"
            time.sleep(3 * (attempt + 1))
    return {"error": {"message": "네트워크 오류 " + last[:80], "network": True}}


def page_token():
    if CACHE.exists():
        tok = json.loads(CACHE.read_text(encoding="utf-8")).get("token")
        if tok:
            return tok
    user = env("META_USER_TOKEN")
    if not user:
        print("META_USER_TOKEN이 없습니다. README의 '인스타 토큰 저장'을 보세요.")
        sys.exit(2)
    res = get("me/accounts", user, fields="name,access_token,instagram_business_account{id}", limit=100)
    if "error" in res:
        print("토큰 오류:", res["error"].get("message"))
        sys.exit(2)
    for p in res.get("data", []):
        if (p.get("instagram_business_account") or {}).get("id") == IG_USER_ID:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps({"page": p.get("name"), "token": p["access_token"]}), encoding="utf-8")
            print(f"페이지 토큰 저장 완료 ({p.get('name')})")
            return p["access_token"]
    print("우리 인스타 계정과 연결된 페이지를 찾지 못했습니다.")
    sys.exit(2)


def fetch(username, token):
    fields = ("business_discovery.username(%s){username,followers_count,media_count,"
              "media.limit(25){media_product_type,like_count,comments_count,view_count,permalink,timestamp,caption}}" % username)
    res = get(IG_USER_ID, token, fields=fields)
    if "error" in res:
        msg = res["error"].get("message", "오류")
        return None, ("[일시] " if res["error"].get("network") else "") + msg
    return res.get("business_discovery", {}), None


def hashtag_top(tag, token, since):
    res = get("ig_hashtag_search", token, user_id=IG_USER_ID, q=tag)
    if "error" in res:
        return None, res["error"].get("message", "오류")
    ids = [d["id"] for d in res.get("data", [])]
    if not ids:
        return [], None
    res = get(ids[0] + "/top_media", token, user_id=IG_USER_ID, limit=50,
              fields="id,caption,media_type,media_product_type,permalink,like_count,comments_count,timestamp")
    if "error" in res:
        return None, res["error"].get("message", "오류")
    out = []
    for m in res.get("data", []):
        if m.get("media_type") != "VIDEO":
            continue
        try:
            ts = dt.datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00"))
        except Exception:
            continue
        if ts < since:
            continue
        out.append({"url": m.get("permalink"), "hashtag": "#" + tag, "posted": m["timestamp"][:10],
                    "likes": m.get("like_count"), "comments": m.get("comments_count"),
                    "caption": (m.get("caption") or "")[:300]})
    return out, None


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 14
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    watch = json.loads(WATCHLIST.read_text(encoding="utf-8"))
    cands = watch.setdefault("_candidates", {})
    failed_book = watch.setdefault("_failed", {})
    token = page_token()
    out = {"collected_at": dt.datetime.now().isoformat(timespec="minutes"), "days": days,
           "countries": {}, "failed": [], "promoted": []}
    countries = [c for c in watch if not c.startswith("_")]
    out["hashtags"] = {}
    for country, tags in (watch.get("_hashtags") or {}).items():
        found, notes = {}, []
        for tag in tags[:7]:
            items, err = hashtag_top(tag.lstrip("#"), token, since)
            time.sleep(0.5)
            if err:
                notes.append(f"#{tag}: {err[:100]}")
                if "permission" in err.lower() or "public content" in err.lower() or "(#10)" in err:
                    break  # 권한이 없으면 나머지도 실패하므로 중단
                continue
            for it in items:
                found.setdefault(it["url"], it)
        lst = sorted(found.values(), key=lambda r: (r["likes"] or 0), reverse=True)
        out["hashtags"][country] = {"items": lst[:40], "errors": notes}
        print(f"{country} 해시태그: 인기 영상 {len(lst)}개" + (f" (오류 {len(notes)}건: {notes[0]})" if notes else ""))
    for country in countries:
        active = [u.lstrip("@").strip() for u in watch.get(country, []) if u.strip()]
        trial = [u.lstrip("@").strip() for u in cands.get(country, []) if u.strip()]
        trial = [u for u in trial if u not in active and u not in failed_book.get(country, [])]
        keep, reels = [], []
        for u in list(dict.fromkeys(active + trial)):
            acct, err = fetch(u, token)
            time.sleep(0.4)
            if err:
                out["failed"].append({"country": country, "username": u, "error": err[:120]})
                if err.startswith("[일시]"):
                    # 네트워크 문제는 계정 탓이 아니므로 목록에 그대로 둔다
                    if u in active:
                        keep.append(u)
                    continue
                failed_book.setdefault(country, [])
                if u not in failed_book[country]:
                    failed_book[country].append(u)
                continue
            keep.append(u)
            if u in trial:
                out["promoted"].append({"country": country, "username": u})
            media = [m for m in (acct.get("media") or {}).get("data", []) if m.get("media_product_type") == "REELS"]
            views = [m.get("view_count") or 0 for m in media if m.get("view_count")]
            med = statistics.median(views) if views else 0
            for m in media:
                ts = dt.datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00"))
                if ts < since:
                    continue
                v = m.get("view_count") or 0
                boost = round(v / med, 2) if med else None
                reels.append({
                    "url": m.get("permalink"), "creator": "@" + acct.get("username", u),
                    "followers": acct.get("followers_count"), "posted": m["timestamp"][:10],
                    "views": v, "likes": m.get("like_count"), "comments": m.get("comments_count"),
                    "account_median_views": med, "boost": boost,
                    "viral": bool(boost and boost >= VIRAL_BOOST),
                    "caption": (m.get("caption") or "")[:300],
                })
        # 조회된 계정만 관찰 목록에 남기고, 검증한 후보는 후보 목록에서 지운다
        watch[country] = keep
        cands[country] = [u for u in cands.get(country, []) if u.lstrip("@") not in keep and u.lstrip("@") not in failed_book.get(country, [])]
        reels.sort(key=lambda r: ((r["boost"] or 0), r["views"]), reverse=True)
        out["countries"][country] = reels
        print(f"{country}: 관찰 {len(keep)}개 계정, 최근 {days}일 릴스 {len(reels)}개, 바이럴 후보 {sum(r['viral'] for r in reels)}개")
    WATCHLIST.write_text(json.dumps(watch, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"새로 관찰 목록에 오른 계정 {len(out['promoted'])}개, 조회 안 된 계정 {len(out['failed'])}개(개인 계정이거나 아이디 오류)")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"reels_{dt.date.today().isoformat()}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"저장: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
