"""우리 인스타 계정들의 프로필·게시물 성과를 모아 data/accounts.js 로 저장합니다 (계정 성과 페이지용).

GitHub Actions(insights.yml)가 매일 오전 10시(한국 시간)에 맞춰 실행합니다. 필요: META_USER_TOKEN (GitHub secret)
- 계정: 토큰이 관리하는 페이지에 연결된 인스타 비즈니스/크리에이터 계정 전부
- 게시물: 계정마다 최근 30개 (조회·도달·좋아요·댓글·공유·저장·평균 시청 시간·3초 이탈률·총 시청 시간·리포스트)
- 올린 뒤 24시간·72시간·7일이 지난 첫 수집 때의 숫자를 marks에 따로 남깁니다
- 팔로워 추이: 실행할 때마다 날짜별 팔로워 수를 history에 쌓습니다(최근 120일)
"""
import datetime as dt
import json
import os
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
OUT = ROOT / "data" / "accounts.js"
GRAPH = "https://graph.facebook.com/v21.0/"
KST = dt.timezone(dt.timedelta(hours=9))
POSTS = 30
HISTORY_DAYS = 120
# 토큰에 연결되지 않은 우리 계정: 공개 숫자만 다른 계정을 통해 조회한다(business_discovery). 도달·저장·시청 시간은 못 받는다
PUBLIC_ACCOUNTS = ["seoul.neighbors"]


def call(path, **params):
    url = GRAPH + path + "?" + urllib.parse.urlencode(params, safe="(){},.")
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
        except Exception as e:
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            return {"error": {"message": f"{type(e).__name__}: {e}"}}


def load_previous():
    if not OUT.exists():
        return {}
    txt = OUT.read_text(encoding="utf-8")
    start = txt.find("{")
    try:
        return json.loads(txt[start:].rstrip().rstrip(";"))
    except Exception:
        return {}


# 게시물 종류별로 받을 수 있는 지표가 다르다. 실패하면 더 적은 묶음으로 다시 시도한다.
REEL_METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions", "ig_reels_avg_watch_time"]
POST_METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions"]
FALLBACK = ["reach", "saved", "shares"]
# 릴스 추가 지표: 계정·버전에 따라 거절될 수 있어 하나씩 따로 요청한다 (하나가 실패해도 나머지는 받는다)
REEL_EXTRA = ["reels_skip_rate", "ig_reels_video_view_total_time", "reposts", "follows"]


UNSUPPORTED = {}

# 올린 뒤 정해진 시간이 지난 첫 수집 때 숫자를 한 번만 남긴다 (편끼리 같은 나이로 비교하려고).
# 기준 시간보다 24시간 넘게 늦으면 남기지 않는다: 나이가 다른 숫자를 같은 칸에 섞지 않는다.
MARKS = [("h24", 24), ("h72", 72), ("d7", 168)]
MARK_FIELDS = ("views", "reach", "likes", "comments", "shares", "saved", "avg_watch_ms", "skip_rate")


def add_marks(post, old, now):
    marks = dict(old or {})
    try:
        born = dt.datetime.strptime(post["posted"], "%Y-%m-%dT%H:%M:%S%z")
    except (TypeError, ValueError, KeyError):
        return marks
    age = (now - born).total_seconds() / 3600
    for key, hours in MARKS:
        if key not in marks and hours <= age < hours + 24 and post.get("views") is not None:
            marks[key] = {"age_h": round(age, 1), **{k: post.get(k) for k in MARK_FIELDS}}
    return marks


def metric_value(d):
    vals = d.get("values") or [{}]
    v = vals[0].get("value")
    return v if v is not None else (d.get("total_value") or {}).get("value")


def media_insights(mid, token, is_reel):
    for metrics in ((REEL_METRICS if is_reel else POST_METRICS), FALLBACK):
        res = call(f"{mid}/insights", metric=",".join(metrics), access_token=token)
        if "error" not in res:
            out = {}
            for d in res.get("data", []):
                out[d["name"]] = metric_value(d)
            if is_reel:
                for name in REEL_EXTRA:
                    extra = call(f"{mid}/insights", metric=name, access_token=token)
                    if "error" in extra:
                        UNSUPPORTED[name] = extra["error"].get("message", "")[:120]
                        continue
                    for d in extra.get("data", []):
                        out[d["name"]] = metric_value(d)
            return out, None
        e = res["error"]
        last = e.get("error_user_title") or e.get("error_user_msg") or e.get("message", "")
    return {}, last[:120]


def public_account(uname, via, token, hist, today, cutoff):
    media = "id,caption,media_type,media_product_type,permalink,media_url,timestamp,like_count,comments_count"
    for extra in (",view_count", ""):  # 조회수 항목을 거절하면 빼고 다시 요청한다
        res = call(via, access_token=token, fields=(
            f"business_discovery.username({uname}){{username,name,biography,profile_picture_url,"
            f"followers_count,follows_count,media_count,media.limit({POSTS}){{{media}{extra}}}}}"))
        if "error" not in res:
            break
    if "error" in res:
        return None, res["error"].get("message", "")[:120]
    ig = res["business_discovery"]
    posts = []
    for m in (ig.get("media") or {}).get("data", []):
        reel = m.get("media_product_type") == "REELS" or m.get("media_type") == "VIDEO"
        posts.append({
            "id": m["id"], "type": "릴스" if reel else ("캐러셀" if m.get("media_type") == "CAROUSEL_ALBUM" else "사진"),
            "url": m.get("permalink"), "thumb": m.get("media_url") if m.get("media_type") == "IMAGE" else None,
            "posted": m.get("timestamp"), "caption": (m.get("caption") or "")[:160],
            "likes": m.get("like_count"), "comments": m.get("comments_count"), "views": m.get("view_count"),
        })
    hist = [h for h in hist if cutoff <= h["date"] != today]
    hist.append({"date": today, "followers": ig.get("followers_count"), "media": ig.get("media_count")})
    return {
        "username": ig.get("username"), "name": ig.get("name"), "bio": ig.get("biography"),
        "avatar": ig.get("profile_picture_url"), "followers": ig.get("followers_count"),
        "follows": ig.get("follows_count"), "media_count": ig.get("media_count"), "public": True,
        "posts": posts, "history": sorted(hist, key=lambda h: h["date"]), "errors": [],
    }, None


def main():
    token = os.environ.get("META_USER_TOKEN", "").strip()
    if not token:
        print("META_USER_TOKEN이 없어 건너뜁니다.")
        return 0
    prev = load_previous()
    prev_hist = {a["username"]: a.get("history", []) for a in prev.get("accounts", [])}
    prev_marks = {p["id"]: p.get("marks") for a in prev.get("accounts", []) for p in a.get("posts", []) if p.get("id")}
    now = dt.datetime.now(KST)
    today = now.date().isoformat()

    fields = ("name,access_token,instagram_business_account{id,username,name,biography,website,"
              "profile_picture_url,followers_count,follows_count,media_count}")
    res = call("me/accounts", fields=fields, limit=100, access_token=token)
    if "error" in res:
        print("토큰 오류:", res["error"].get("message"))
        return 1

    accounts = []
    for page in res.get("data", []):
        ig = page.get("instagram_business_account")
        if not ig:
            continue
        ptoken = page.get("access_token") or token
        uname = ig.get("username", "")
        media_res = call(f"{ig['id']}/media", access_token=ptoken, limit=POSTS,
                         fields="id,caption,media_type,media_product_type,permalink,thumbnail_url,media_url,timestamp,like_count,comments_count")
        posts, errors = [], []
        if "error" in media_res:
            errors.append("게시물: " + media_res["error"].get("message", "")[:120])
        # 한 페이지에 30개보다 적게 오는 계정이 있어, 30개가 찰 때까지 다음 페이지를 읽는다
        items, page_res = list(media_res.get("data", [])), media_res
        for _ in range(5):
            after = ((page_res.get("paging") or {}).get("cursors") or {}).get("after")
            if len(items) >= POSTS or not after or not (page_res.get("paging") or {}).get("next"):
                break
            page_res = call(f"{ig['id']}/media", access_token=ptoken, limit=POSTS, after=after,
                            fields="id,caption,media_type,media_product_type,permalink,thumbnail_url,media_url,timestamp,like_count,comments_count")
            if "error" in page_res:
                break
            items += page_res.get("data", [])
        for m in items[:POSTS]:
            is_reel = m.get("media_product_type") == "REELS"
            ins, err = media_insights(m["id"], ptoken, is_reel)
            if err and len(errors) < 3:
                errors.append("지표: " + err)
            time.sleep(0.2)
            posts.append({
                "id": m["id"],
                "type": "릴스" if is_reel else ("캐러셀" if m.get("media_type") == "CAROUSEL_ALBUM" else ("동영상" if m.get("media_type") == "VIDEO" else "사진")),
                "url": m.get("permalink"),
                "thumb": m.get("thumbnail_url") or (m.get("media_url") if m.get("media_type") == "IMAGE" else None),
                "posted": m.get("timestamp"),
                "caption": (m.get("caption") or "")[:160],
                "likes": m.get("like_count"),
                "comments": m.get("comments_count"),
                "views": ins.get("views"),
                "reach": ins.get("reach"),
                "shares": ins.get("shares"),
                "saved": ins.get("saved"),
                "interactions": ins.get("total_interactions"),
                "avg_watch_ms": ins.get("ig_reels_avg_watch_time"),
                "skip_rate": ins.get("reels_skip_rate"),
                "total_watch_ms": ins.get("ig_reels_video_view_total_time"),
                "reposts": ins.get("reposts"),
                "follows": ins.get("follows"),
            })
            posts[-1]["marks"] = add_marks(posts[-1], prev_marks.get(m["id"]), now)
        hist = [h for h in prev_hist.get(uname, []) if h.get("date") != today]
        hist.append({"date": today, "followers": ig.get("followers_count"), "media": ig.get("media_count")})
        cutoff = (now.date() - dt.timedelta(days=HISTORY_DAYS)).isoformat()
        hist = sorted([h for h in hist if h["date"] >= cutoff], key=lambda h: h["date"])
        accounts.append({
            "username": uname, "name": ig.get("name"), "bio": ig.get("biography"), "website": ig.get("website"),
            "avatar": ig.get("profile_picture_url"), "followers": ig.get("followers_count"),
            "follows": ig.get("follows_count"), "media_count": ig.get("media_count"),
            "page": page.get("name"), "posts": posts, "history": hist, "errors": errors,
        })
        print(f"@{uname}: 팔로워 {ig.get('followers_count')}, 게시물 {len(posts)}개" + (f" (오류 {errors[0]})" if errors else ""))

    cutoff = (now.date() - dt.timedelta(days=HISTORY_DAYS)).isoformat()
    linked = {a["username"] for a in accounts}
    links = [(p["instagram_business_account"]["id"], p.get("access_token") or token)
             for p in res.get("data", []) if p.get("instagram_business_account")]
    for uname in PUBLIC_ACCOUNTS:
        if uname in linked:
            continue
        acc, err = None, "조회에 쓸 연결 계정이 없음"
        for via, ptoken in links[:3]:
            acc, err = public_account(uname, via, ptoken, prev_hist.get(uname, []), today, cutoff)
            if acc:
                break
        if not acc:  # 못 읽으면 지난 숫자를 두고 이유를 남긴다
            old = next((a for a in prev.get("accounts", []) if a["username"] == uname), None)
            acc = {**(old or {"username": uname, "name": None, "followers": None, "posts": [], "history": []}), "public": True, "errors": [err]}
        accounts.append(acc)
        print(f"@{uname}: 공개 조회, 팔로워 {acc.get('followers')}, 게시물 {len(acc['posts'])}개" + (f" (오류 {err})" if err else ""))

    data = {"updated": now.isoformat(timespec="minutes"), "accounts": sorted(accounts, key=lambda a: a["username"])}
    OUT.write_text("window.ACCOUNTS = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    for name, why in UNSUPPORTED.items():
        print(f"받을 수 없는 지표 {name}: {why}")
    print(f"저장: {OUT.relative_to(ROOT)} ({len(accounts)}개 계정)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
