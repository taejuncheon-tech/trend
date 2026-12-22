# 주간 SNS 트렌드 아카이브 — 윈도우 설치 가이드

매주 월요일·목요일 오전 10시에 Claude Code가(월: 지난주 최종본, 목: 이번 주 중간 집계) 밈·챌린지·바이럴 콘텐츠를
7개국(한국·미국·싱가포르·태국·일본·대만·호주) × 뷰티/일반으로 정리해
GitHub Pages 대시보드에 올립니다.

---

## 0. 준비물 (한 번만)

PowerShell을 열고 아래를 확인하세요. 버전이 나오면 이미 설치된 거예요.

```powershell
claude --version
git --version
python --version
```

없는 것만 설치하세요.

```powershell
winget install Git.Git
winget install Python.Python.3.12
```

설치 후 PowerShell을 **닫았다가 다시 열어야** 명령어가 잡혀요.
Claude Code는 이미 로그인된 상태여야 해요(`claude`를 한 번 실행해서 확인).

## 1. 폴더 놓기

받은 `sns-trend-archive` 폴더를 원하는 곳에 압축을 풀어 두세요.
예: `C:\Users\<내이름>\sns-trend-archive`

이후 명령어는 모두 이 폴더에서 실행해요.

```powershell
cd C:\Users\<내이름>\sns-trend-archive
```

## 2. GitHub에 올리고 Pages 켜기

1. github.com에서 **New repository** → 이름 `sns-trend-archive` → **Public** → Create
   (무료 계정의 GitHub Pages는 Public 저장소만 돼요. 링크를 아는 사람은 누구나 볼 수 있다는 점 참고하세요.)
2. PowerShell에서:

```powershell
git init
git add .
git commit -m "init"
git branch -M main
git remote add origin https://github.com/<내GitHub아이디>/sns-trend-archive.git
git push -u origin main
```

처음 push할 때 브라우저가 열리면 GitHub 로그인을 해 주세요(한 번만).

3. GitHub 저장소 → **Settings → Pages** → Source: **Deploy from a branch** → Branch: **main** / **(root)** → Save
4. 1~2분 뒤 `https://<내GitHub아이디>.github.io/sns-trend-archive/` 에서 대시보드가 열려요(처음엔 "아직 데이터가 없어요").

## 3. 첫 수집 직접 돌려 보기

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_weekly.ps1
```

- 지난주 트렌드를 찾아 정리하고 GitHub에 올려요. **10~30분** 걸릴 수 있어요.
- 끝나면 대시보드를 새로고침해서 확인하세요.
- 실행 기록: `data\logs\run_날짜.txt`, 수집 결과 요약: `data\logs\<주차>.md`

## 4. 매주 자동 실행 등록

```powershell
powershell -ExecutionPolicy Bypass -File scripts\register_task.ps1
```

- 매주 **월요일·목요일 10:00**에 실행돼요.
- 그 시간에 PC가 꺼져 있었으면 **다음에 켜질 때 바로** 실행돼요.
- 확인/해제: 시작 메뉴 → "작업 스케줄러" → 작업 스케줄러 라이브러리 → `SNS Trend Weekly`

## 5. 앱에서 본 릴스 넣기 (선택)

인스타·틱톡을 보다가 트렌드 같은 영상이 있으면 `data\inbox.txt`에 링크를 한 줄씩 적어 두세요.
다음 월요일 수집 때 분류해서 함께 넣고("직접 확인" 표시), 처리한 링크는 지워져요.

---

## 알아두기

- **수치 표시**: `공식` = 틱톡 크리에이티브 센터 등 플랫폼 공개 수치 / `기사 기준` = 기사·게시물에 적힌 수치 / `직접 확인` = inbox로 넣은 것. 모두 수집 시점 기준이에요.
- 인스타 릴스는 공식 트렌드 데이터가 없어서 기사·정리 글 기반이에요. 인스타 해시태그 API 연결은 2단계에서 추가해요.
- 국가·분야에 따라 빈칸이 생길 수 있어요. 억지로 채우지 않도록 해 뒀어요.
- 매주 실행할 때마다 Claude 사용량이 들어요.
- 수집 규칙(검색어, 개수, 분류 기준)을 바꾸고 싶으면 `CLAUDE.md`를 고치면 돼요.

## 문제가 생기면

| 증상 | 해결 |
|---|---|
| `claude 실행 파일을 찾지 못했습니다` | PowerShell에서 `(Get-Command claude).Source`로 위치 확인 후 `scripts\run_weekly.ps1`의 기본 위치를 그 경로로 바꾸기 |
| `python`이 Microsoft Store를 열어요 | 설정 → 앱 → 고급 앱 설정 → 앱 실행 별칭에서 python 두 개 끄기 |
| push가 실패해요 | `git push`를 직접 한 번 실행해서 로그인하기 |
| 자동 실행이 안 돼요 | 작업 스케줄러에서 `SNS Trend Weekly` 우클릭 → 실행, 그다음 `data\logs`의 최신 run 파일 확인 |
