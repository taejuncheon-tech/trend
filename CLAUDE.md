# 주간 SNS 트렌드 아카이브 — Claude Code 작업 지침

이 폴더는 피부과(오테나·세니아) 해외 SNS 운영팀을 위한 **주간 SNS 트렌드 대시보드**다.
매주 월요일 오전 10시에 `scripts/run_weekly.ps1`이 Claude Code를 실행하면, 아래 "주간 수집 절차"를 처음부터 끝까지 혼자 수행한다. 사람에게 질문하지 않는다(무인 실행).

## 구조
- `index.html` — 대시보드 화면. 수정하지 않는다(요청이 있을 때만).
- `data/trends.js` — 전체 데이터. **직접 편집하지 말고** 반드시 `scripts/merge_week.py`로만 합친다.
- `data/incoming/<주차id>.json` — 이번 주 수집 결과를 여기에 쓴다.
- `data/inbox.txt` — 담당자가 앱에서 직접 본 릴스·틱톡 링크를 적어 두는 곳(한 줄에 하나, 메모 가능).
- `data/logs/<주차id>.md` — 실행 로그.

## 대상 주차 계산
- 실행일(월요일) 기준 **지난주 월요일~일요일**이 대상이다.
- `id`: 그 주의 ISO 주차, 예 `2026-W52`
- `date`: 그 주 일요일 날짜, 예 `2026-12-27`
- `label`: 그 주 일요일이 속한 달 기준 "YYYY년 M월 N주", 예 `2026년 12월 4주`
- 월요일이 아닌 날 수동 실행해도 같은 규칙(직전 완료된 월~일)을 쓴다.

## 분류 기준
- `category`: `meme`(밈·유행어·짤·포맷 밈) / `challenge`(따라 하는 춤·동작·포맷 챌린지) / `viral`(그 주에 크게 퍼진 개별 영상·콘텐츠·음원)
- `country`: `KR` 한국 / `US` 미국 / `SG` 싱가포르 / `TH` 태국 / `JP` 일본 / `TW` 대만 / `AU` 호주
- 여러 나라에 걸친 트렌드는 가장 크게 뜬 나라 하나에 넣고, summary에 "미국·호주에서도 확산"처럼 적는다.
- `field`: `beauty`(피부·스킨케어·메이크업·미용 시술·헤어·다이어트 외모 관련) / `general`(그 외 전부)
- `platforms`: `tiktok`, `reels`, `shorts`, `x`, `other` 중 해당하는 것 모두. **릴스·틱톡이 메인**이므로 둘 중 하나와 관련된 트렌드를 우선한다.

## 주간 수집 절차

### 1. 준비
- `data/trends.js`를 읽어 **최근 2주 항목 제목**을 확인한다(중복 방지용).
- `data/inbox.txt`를 읽는다. 비어 있지 않으면 각 링크를 열어 보고 분류해서 이번 주 항목에 포함한다(`metric.source_type`은 `observed`). `#`로 시작하는 안내 줄은 무시한다. 처리 후 링크 줄들을 로그에 옮기고, `data/inbox.txt`에는 `#` 안내 줄만 남긴다.

### 2. 틱톡 공식 순위 (7개국 전부)
TikTok 크리에이티브 센터에서 국가별, 최근 7일 기준으로 확인한다.
- 인기 해시태그: `https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en?countryCode=<코드>&period=7`
- 인기 음원: `https://ads.tiktok.com/business/creativecenter/inspiration/popular/music/pc/en?countryCode=<코드>&period=7`
- 국가 코드: 한국 KR, 미국 US, 싱가포르 SG, 태국 TH, 일본 JP, 대만 TW, 호주 AU
- 해시태그 페이지에 업종 필터가 있으면 **Beauty & Personal Care**로도 한 번 더 본다 → `field: beauty` 후보.
- 여기서 얻은 수치는 `source_type: official`. 숫자는 페이지에 보인 그대로 옮긴다(예: "TikTok 태국 해시태그 3위 · 게시물 1.2만").
- 순위에 오른 해시태그·음원이 **무엇인지(어떤 밈/챌린지인지)** 모르면 웹 검색으로 맥락을 확인한 뒤에만 넣는다. 맥락을 못 찾으면 넣지 않는다.
- 페이지가 열리지 않거나 내용이 비어 있으면 1회 재시도 후, 로그에 "크리에이티브 센터 수집 실패(국가)"를 남기고 3단계로 넘어간다.

### 3. 웹 검색 (릴스 트렌드·밈·챌린지 보완)
국가별로 현지어로 검색한다. 지난주 날짜 범위의 글을 우선한다. 아래는 출발점이며 결과에 따라 바꿔도 된다.
- KR: "이번 주 릴스 챌린지", "틱톡 챌린지 유행", "요즘 밈 유행어", "뷰티 챌린지 틱톡", "스킨케어 릴스 유행"
- US: "Instagram Reels trends this week", "trending audio reels this week", "TikTok trends this week US", "TikTok beauty trend", "skincare trend TikTok viral"
- SG: "TikTok trend Singapore this week", "viral Singapore TikTok", "Singapore meme trending", "Singapore beauty TikTok trend" (영어·중국어 간체 둘 다: "新加坡 TikTok 热门")
- AU: "TikTok trends Australia this week", "viral TikTok Australia", "Aussie meme trending", "Australia skincare trend TikTok"
- TH: "เทรนด์ TikTok สัปดาห์นี้", "ชาเลนจ์ TikTok มาแรง", "มีมฮิต ล่าสุด", "เทรนด์สกินแคร์ TikTok", "รีลส์ ไวรัล"
- JP: "TikTok 流行り 今週", "インスタ リール トレンド 音源", "流行りのミーム", "美容 バズ TikTok", "スキンケア トレンド"
- TW: "TikTok 熱門挑戰 台灣", "IG Reels 爆紅", "台灣 迷因 本週", "保養 爆紅 影片", "美妝 挑戰"
- 릴스 수치는 공식 공개 데이터가 없으므로 기사·게시물에 적힌 수치만 쓰고 `source_type: article`로 표시한다.

### 4. 선별 규칙 (반드시 지킨다)
- **출처 링크를 실제로 열어 확인한 것만** 넣는다. 검색 결과 제목만 보고 넣지 않는다.
- 수치는 출처에 적힌 그대로만 쓴다. 추정·반올림·합산·창작 금지. 수치를 못 찾으면 `metric`을 생략한다.
- 국가별 **최대 10개**, 목표 6~10개. 칸을 채우려고 약한 항목을 넣지 않는다. 해당 없는 칸은 비워 둔다.
- 최근 2주에 이미 있던 트렌드는 그 주에도 확실히 커지고 있을 때만 다시 넣고 `"continuing": true`로 표시한다.
- 국가별로 가능하면 `beauty` 항목을 2개 이상 찾는다(없으면 로그에 기록).
- 선정적·혐오·위험 행동 챌린지, 미성년자 중심 콘텐츠, 실존 인물 비방 밈은 제외한다.
- `title`과 `summary`는 **한국어**로 쓴다. 고유명사(곡명·해시태그)는 원어를 함께 적는다. `summary`는 2~3문장: 무엇인지 / 왜 뜨는지 / 어떤 형식인지.
- `idea`는 **beauty 항목에만**, 1문장. 이 트렌드 포맷을 피부과 계정에 응용하는 방법. 가능하면 주력 시술(온다, 티타늄, 소프웨이브, 무통 리쥬란, 셀르디엠, 리투오, 쥬베룩)과 연결하되, 효과 보장·과장 표현이나 전후 비교를 단정하는 표현은 쓰지 않는다.

### 5. 저장과 합치기
1. 결과를 `data/incoming/<주차id>.json`에 아래 형식으로 쓴다.
2. `python scripts/merge_week.py data/incoming/<주차id>.json`을 실행한다.
3. "검증 실패"가 나오면 메시지대로 JSON을 고치고 다시 실행한다(최대 3회).
4. `data/logs/<주차id>.md`에 로그를 쓴다: 국가×카테고리별 개수, 비어 있는 칸과 이유, 실패한 수집, inbox 처리 내역.
5. git 커밋·푸시는 하지 않는다(스크립트가 한다).

```json
{
  "id": "2026-W52",
  "label": "2026년 12월 4주",
  "date": "2026-12-27",
  "collected_at": "2026-12-28T10:05:00+09:00",
  "items": [
    {
      "id": "2026-W52-TH-01",
      "category": "challenge",
      "country": "TH",
      "field": "beauty",
      "platforms": ["tiktok", "reels"],
      "title": "제목 (한국어, 원어 병기)",
      "metric": { "text": "출처에 적힌 수치 그대로", "source_type": "official" },
      "summary": "무엇인지. 왜 뜨는지. 어떤 형식인지.",
      "idea": "뷰티 항목만: 우리 계정 응용 아이디어 1문장",
      "continuing": false,
      "sources": [ { "label": "TikTok 크리에이티브 센터", "url": "https://..." } ]
    }
  ]
}
```
- `id` 규칙: `<주차id>-<국가>-<두 자리 번호>`
- `metric`, `idea`, `continuing`은 없으면 생략한다.
