"""승인된 릴스를 예약 시간에 인스타그램에 올립니다. (GitHub Actions에서 30분마다 실행)

대기열: 구글 시트 '업로드 대기' 탭을 '웹에 게시'한 CSV 주소 (QUEUE_CSV_URL)
열: id, account, video_url, caption, publish_at, status
  - account: 인스타 아이디 (예: otenaclinic_tw)
  - publish_at: 한국 시간 'YYYY-MM-DD HH:MM'
  - status: approved 인 줄만 올립니다 (draft, hold 등은 건너뜀)
토큰: META_USER_TOKEN (instagram_content_publish 권한 포함, 장기 토큰)
기록: data/published.json 에 올린 결과를 남깁니다 (같은 id는 두 번 올리지 않음)
"""
import csv
import datetime as dt
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

GRAPH = "https://graph.facebook.com/v21.0/"
ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "data" / "published.json"
KST = dt.timezone(dt.timedelta(hours=9))
WAIT_AHEAD = dt.timedelta(minutes=100)  # 예약까지 이 시간 이내면 실행을 유지하고 정각까지 기다렸다 올린다 (GitHub 예약 실행이 자주 늦기 때문)
PREFIX_ACCOUNT = {"JP": "yuzu.diary.jp", "TW": "ian.diary.tw", "TH": "praew.diary.th", "US": "tessa.diary.us"}  # 계정 뒤바뀜 방지
LATE_LIMIT = dt.timedelta(hours=6)   # 예약 시간이 6시간 넘게 지났으면 올리지 않고 'missed'로 남김
ALLOWED_ACCOUNTS = {a.strip() for a in os.environ.get("ALLOWED_ACCOUNTS", "otenaclinic_tw").split(",") if a.strip()}


def call(path, method="GET", **params):
    data = None
    url = GRAPH + path
    if method == "GET":
        url += "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=data, method=method)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            try:
                return {"error": json.load(e).get("error", {})}
            except Exception:
                return {"error": {"message": str(e)}}
        except Exception as e:  # 네트워크 오류는 잠시 뒤 다시
            last = str(e)
            time.sleep(5 * (attempt + 1))
    return {"error": {"message": "network: " + last}}


def accounts(user_token):
    """토큰으로 관리하는 인스타 계정 -> (ig_user_id, page_token)"""
    res = call("me/accounts", fields="access_token,instagram_business_account{id,username}",
               limit=100, access_token=user_token)
    if "error" in res:
        sys.exit("토큰 오류: " + res["error"].get("message", ""))
    out = {}
    for p in res.get("data", []):
        ig = p.get("instagram_business_account") or {}
        if ig.get("username"):
            out[ig["username"].lower()] = (ig["id"], p["access_token"])
    return out


def load_queue(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        text = r.read().decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text)))


def account_problem(rid, acc):
    """영상 번호의 나라와 계정이 다르면 이유를 돌려준다 (올리지 않음)"""
    want = PREFIX_ACCOUNT.get(rid.split("-")[0].upper())
    if want and acc != want:
        return f"계정 불일치: {rid} 는 {want} 에만 올릴 수 있는데 {acc} 로 적혀 있음"
    return None


def still_approved(url, rid, at, row):
    """올리기 직전에 시트를 다시 읽어, 그 사이 취소·수정된 줄은 올리지 않는다"""
    for r in load_queue(url):
        if (r.get("id") or "").strip() == rid:
            return ((r.get("status") or "").strip().lower() == "approved"
                    and (r.get("publish_at") or "").strip() == row["publish_at"].strip()
                    and (r.get("video_url") or "").strip() == row["video_url"].strip()
                    and (r.get("account") or "").strip() == row["account"].strip()
                    and (r.get("caption") or "") == (row.get("caption") or ""))
    return False


def already_posted(ig_id, token, caption):
    """최근 게시물에 같은 캡션이 있으면 이미 올라간 것으로 본다 (중복 게시 방지)"""
    norm = lambda t: "".join((t or "").split())
    res = call(f"{ig_id}/media", fields="id,caption,permalink", limit=10, access_token=token)
    for m in res.get("data", []):
        if norm(caption) and norm(m.get("caption")) == norm(caption):
            return {"media_id": m["id"], "permalink": m.get("permalink"), "note": "이미 올라가 있어 다시 올리지 않음"}
    return None


def cover_of(row):
    """memo 칸에 '썸네일 https://....jpg' 가 있으면 릴스 커버로 쓴다"""
    m = re.search(r"썸네일\s+(https://\S+\.jpe?g)", row.get("memo") or "")
    return m.group(1) if m else None


def publish(ig_id, token, video_url, caption, at=None, recheck=None, cover=None):
    base = dict(media_type="REELS", is_ai_generated="true", video_url=video_url,
                caption=caption, share_to_feed="true", access_token=token)
    c = call(f"{ig_id}/media", "POST", **base, **({"cover_url": cover} if cover else {}))
    if cover and "error" in c:
        print("커버를 넣지 못해 커버 없이 올림:", c["error"].get("message", ""), flush=True)
        c = call(f"{ig_id}/media", "POST", **base)
    if "error" in c:
        return None, "컨테이너 생성 실패: " + c["error"].get("message", "")
    cid = c["id"]
    for _ in range(60):  # 최대 10분 대기
        s = call(cid, fields="status_code,status", access_token=token)
        code = s.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            return None, f"영상 처리 실패: {s.get('status', code)}"
        time.sleep(10)
    else:
        return None, "영상 처리 시간 초과"
    if at:
        wait = (at - dt.datetime.now(KST)).total_seconds()
        if wait > 0:
            print(f"예약 시간까지 {int(wait)}초 기다림", flush=True)
            time.sleep(wait)
        if recheck and not recheck():
            return None, "SKIP"
        dup = already_posted(ig_id, token, caption)
        if dup:
            return dup, None
    p = call(f"{ig_id}/media_publish", "POST", creation_id=cid, access_token=token)
    if "error" in p:
        return None, "게시 실패: " + p["error"].get("message", "")
    m = call(p["id"], fields="permalink", access_token=token)
    return {"media_id": p["id"], "permalink": m.get("permalink")}, None


def main():
    url = os.environ.get("QUEUE_CSV_URL", "").strip()
    token = os.environ.get("META_USER_TOKEN", "").strip()
    if not url or not token:
        print("아직 설정 전: QUEUE_CSV_URL 또는 META_USER_TOKEN 비밀값이 없어 건너뜁니다.")
        return
    log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
    now = dt.datetime.now(KST)
    if os.environ.get("CHECK_TOKEN") == "1" or "_token" not in log or log["_token"].get("checked", "")[:10] != now.date().isoformat():
        # 하루 한 번(또는 수동 실행 때) 토큰 상태와 계정 연결을 확인해 기록한다
        info = call("debug_token", input_token=token, access_token=token).get("data", {})
        accs_chk = accounts(token)
        log["_token"] = {
            "checked": now.isoformat(),
            "valid": bool(info.get("is_valid")),
            "expires_at": dt.datetime.fromtimestamp(info["expires_at"], KST).isoformat() if info.get("expires_at") else "never",
            "publish_permission": "instagram_content_publish" in (info.get("scopes") or []),
            "accounts": sorted(accs_chk),
        }
        print("토큰 확인:", json.dumps(log["_token"], ensure_ascii=False))
    if os.environ.get("CHECK_TOKEN") == "1":
        # 수동 실행: 앞으로 올라갈 줄과 실제 연결된 계정을 대조해 기록한다 (게시하지 않음)
        accs_chk = accounts(token)
        log["_upcoming"] = []
        for r in load_queue(url):
            rid = (r.get("id") or "").strip()
            if (r.get("status") or "").strip().lower() == "approved" and rid not in log:
                acc = r["account"].strip().lstrip("@").lower()
                try:
                    with urllib.request.urlopen(urllib.request.Request(r["video_url"].strip(), method="HEAD"), timeout=30) as h:
                        size = int(h.headers.get("Content-Length") or 0)
                except Exception as e:
                    size = str(e)[:80]
                log["_upcoming"].append({"id": rid, "account": acc, "ig_id": accs_chk.get(acc, ("연결 안 됨",))[0],
                                         "problem": account_problem(rid, acc), "allowed": acc in ALLOWED_ACCOUNTS,
                                         "publish_at": r["publish_at"], "video_bytes": size, "caption_start": r.get("caption", "")[:12]})
        print("예약 목록:", json.dumps(log["_upcoming"], ensure_ascii=False, indent=1))
    due = []
    for row in load_queue(url):
        rid = (row.get("id") or "").strip()
        if not rid or rid.startswith("_") or rid in log or (row.get("status") or "").strip().lower() != "approved":
            continue
        try:
            at = dt.datetime.strptime(row["publish_at"].strip()[:16], "%Y-%m-%d %H:%M").replace(tzinfo=KST)
        except Exception:
            log[rid] = {"result": "failed", "error": "publish_at 형식 오류", "at": now.isoformat()}
            continue
        if at > now + WAIT_AHEAD:
            continue
        if now - at > LATE_LIMIT:
            log[rid] = {"result": "missed", "scheduled": at.isoformat(), "at": now.isoformat()}
            continue
        due.append((at, rid, row))
    if not due:
        print("올릴 영상 없음")
    else:
        accs = accounts(token)
        for at, rid, row in sorted(due):
            acc = row["account"].strip().lstrip("@").lower()
            bad = account_problem(rid, acc)
            if bad:
                log[rid] = {"result": "failed", "error": bad, "at": now.isoformat()}
                print(rid, bad)
                continue
            if acc not in ALLOWED_ACCOUNTS:
                log[rid] = {"result": "failed", "error": f"허용되지 않은 계정 {acc}", "at": now.isoformat()}
                continue
            if acc not in accs:
                log[rid] = {"result": "failed", "error": f"토큰으로 관리하지 않는 계정 {acc}", "at": now.isoformat()}
                continue
            ig_id, ptoken = accs[acc]
            res, err = publish(ig_id, ptoken, row["video_url"].strip(), row.get("caption", ""),
                               at=at, recheck=lambda: still_approved(url, rid, at, row), cover=cover_of(row))
            if err == "SKIP":
                print(rid, "대기 중 시트가 바뀌어 이번에는 올리지 않음")
                continue
            entry = {"account": acc, "scheduled": at.isoformat(), "at": dt.datetime.now(KST).isoformat()}
            if err:
                entry.update(result="failed", error=err[:300])
            else:
                entry.update(result="published", **res)
            log[rid] = entry
            print(rid, entry["result"], entry.get("permalink") or entry.get("error"))
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
