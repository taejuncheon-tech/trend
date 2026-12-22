"""영상 체크 결과 하나를 검증한 뒤 data/checks.js에 추가합니다.

사용법:  python scripts/add_check.py data/incoming/check_<id>.json
같은 id가 있으면 새 내용으로 교체합니다.
"""
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
CHECKS_JS = ROOT / "data" / "checks.js"
PREFIX = "window.CHECKS = "
VERDICTS = {"go", "hurry", "over"}
PLATFORMS = {"shorts", "reels", "tiktok", "youtube", "other"}


def load():
    if not CHECKS_JS.exists():
        return {"checks": []}
    t = CHECKS_JS.read_text(encoding="utf-8").strip()
    if t.startswith(PREFIX):
        t = t[len(PREFIX):]
    t = t.rstrip(";").strip()
    return json.loads(t) if t else {"checks": []}


def validate(c):
    errs = []
    for k in ("id", "date", "url", "platform", "title", "verdict", "headline"):
        if not c.get(k):
            errs.append(f"'{k}' 비어 있음")
    if c.get("verdict") not in VERDICTS:
        errs.append(f"verdict는 {sorted(VERDICTS)} 중 하나")
    if c.get("platform") not in PLATFORMS:
        errs.append(f"platform은 {sorted(PLATFORMS)} 중 하나")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(c.get("date", ""))):
        errs.append("date 형식 오류 (예: 2026-12-22)")
    if not str(c.get("url", "")).startswith(("http://", "https://")):
        errs.append("url 오류")
    for s in c.get("sources", []):
        if not str(s.get("url", "")).startswith(("http://", "https://")):
            errs.append(f"출처 URL 오류 {s.get('url')}")
    return errs


def main():
    c = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    errs = validate(c)
    if errs:
        print("검증 실패: checks.js는 바뀌지 않았습니다")
        for e in errs:
            print(" -", e)
        sys.exit(1)
    data = load()
    data["checks"] = [x for x in data["checks"] if x.get("id") != c["id"]] + [c]
    data["checks"].sort(key=lambda x: x["date"], reverse=True)
    CHECKS_JS.write_text(PREFIX + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    print(f"OK: {c['id']} 추가, 총 {len(data['checks'])}개")


if __name__ == "__main__":
    main()
