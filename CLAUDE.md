# 주간 SNS 트렌드 아카이브 — Claude Code 작업 지침

이 폴더는 피부과(오테나·세니아) 해외 SNS 운영팀을 위한 **주간 SNS 트렌드 대시보드**다.
매주 월요일 오전 10시에 `scripts/run_weekly.ps1`이 Claude Code를 실행하면, 아래 "주간 수집 절차"를 처음부터 끝까지 혼자 수행한다. 사람에게 질문하지 않는다(무인 실행).

## 구조
- `index.html` — 대시보드 화면. 수정하지 않는다(요청이 있을 때만).
- `data/trends.js` — 전체 데이터. **직접 편집하지 말고** 반드시 `scripts/merge_week.py`로만 합친다.
- `data/incoming/<주차id>.json` — 이번 주 수집 결과를 여기에 쓴다.
- `data/checks.js` — 영상 체크 결과. **직접 편집하지 말고** `scripts/add_check.py`로만 추가한다.
- `data/inbox.txt` — 담당자가 앱에서 직접 본 릴스·틱톡 링크를 적어 두는 곳(한 줄에 하나, 메모 가능).
- `data/logs/<주차id>.md` — 실행 로그.

## 대상 주차 계산
매주 **월요일과 목요일** 오전 10시에 실행된다. 실행 요일에 따라 대상이 다르다.
- **월~수요일 실행 (최종본)**: **지난주 월요일~일요일**이 대상이다.
  - `id`: 그 주의 ISO 주차, 예 `2026-W52`
  - `date`: 그 주 일요일 날짜, 예 `2026-12-27`
  - `label`: 그 주 일요일이 속한 달 기준 "YYYY년 M월 N주", 예 `2026년 12월 4주`
  - 같은 id의 중간 집계가 이미 있으면 그 항목들을 출발점으로 삼아 다시 확인하고, 주 전체 기준으로 새로 판단해 **교체**한다(합치기 스크립트가 같은 id를 통째로 바꾼다).
- **목~일요일 실행 (중간 집계)**: **이번 주 월요일~어제**가 대상이다.
  - `id`: 이번 주 ISO 주차
  - `date`: 어제 날짜
  - `label`: 위 규칙의 이름 뒤에 " (중간)"을 붙인다, 예 `2026년 12월 5주 (중간)`
  - `"partial": true`를 넣는다.
  - 주 중반이라 지표가 적으므로 국가별 목표는 3~6개로 낮추고, 막 뜨기 시작한 것(`timing: go`)을 우선 찾는다.

## 분류 기준
- `category`: `meme`(밈·유행어·짤·포맷 밈) / `challenge`(따라 하는 춤·동작·포맷 챌린지) / `viral`(그 주에 크게 퍼진 개별 영상·콘텐츠·음원)
- `country`: `KR` 한국 / `US` 미국 / `SG` 싱가포르 / `TH` 태국 / `JP` 일본 / `TW` 대만 / `AU` 호주
- 여러 나라에 걸친 트렌드는 가장 크게 뜬 나라 하나에 넣고, summary에 "미국·호주에서도 확산"처럼 적는다.
- `field`: `beauty`(피부·스킨케어·메이크업·미용 시술·헤어·다이어트 외모 관련) / `general`(그 외 전부)
- `platforms`: `tiktok`, `reels`, `shorts`, `x`, `other` 중 해당하는 것 모두. **릴스·틱톡·유튜브 쇼츠가 메인**이므로 셋 중 하나와 관련된 트렌드를 우선한다. 대시보드에서 플랫폼별로 걸러 보므로, 출처에서 확인된 플랫폼만 정확히 적는다.

## 주간 수집 절차

### 1. 준비
- `data/trends.js`를 읽어 **최근 2주 항목 제목**을 확인한다(중복 방지용).
- `data/inbox.txt`를 읽는다. 비어 있지 않으면 각 링크를 열어 보고 분류해서 이번 주 항목에 포함한다(`metric.source_type`은 `observed`). `#`로 시작하는 안내 줄은 무시한다. 처리 후 링크 줄들을 로그에 옮기고, `data/inbox.txt`에는 `#` 안내 줄만 남긴다.

### 1-2. 유튜브 쇼츠 실제 데이터 (가장 먼저, 가장 믿을 만한 자료)
- `python scripts/youtube_shorts.py 7`을 실행한다(목요일 중간 집계는 `3`). 결과는 `data/raw/youtube_<오늘>.json`에 나라별 `general`·`beauty` 쇼츠 목록(실제 조회수·좋아요·올린 날짜·제목·태그)으로 저장된다.
- "YOUTUBE_API_KEY가 없습니다"나 API 오류가 나오면 로그에 남기고 이 단계를 건너뛴다.
- 각 영상의 `local`이 `true`인 것(채널 국가가 그 나라이거나 그 나라 문자·언어를 씀)만 그 나라 근거로 쓴다. `in_countries`가 3 이상이고 `local`이 아닌 영상은 전 세계 인기 영상이라 그 나라 트렌드 근거로 쓰지 않는다.
- 목록을 읽고 **같은 나라에서 여러 쇼츠가 공통으로 쓰는 포맷·음원·밈·문구·해시태그**를 찾는다. 3개 이상 겹치면 트렌드 후보다. 혼자 크게 뜬 영상은 `viral` 후보다.
- 이렇게 찾은 항목의 `videos`에는 목록의 쇼츠 링크를 조회수 높은 순으로 넣고, `views`에는 "조회 123만"처럼 데이터의 실제 수치를 적는다. `metric`은 대표 영상 수치로 쓰고 `source_type`은 `platform`이다.
- 같은 포맷을 틱톡·릴스에서도 검색해서 영상이 있으면 `videos`에 추가하고 `platforms`에 넣는다.
- 제외: 뮤직비디오 원본, 방송·스포츠·뉴스 클립, 게임 플레이 녹화, 어린이 채널, 남의 영상을 그대로 퍼 온 계정. **우리 계정이 따라 만들 수 있는 포맷**만 남긴다.
- `beauty` 목록은 피부·미용 트렌드를 찾는 가장 좋은 재료다. 국가별 뷰티 항목은 여기서 먼저 찾는다.

### 2. 틱톡 공식 순위 (7개국 전부)
TikTok 크리에이티브 센터에서 국가별, 최근 7일 기준으로 확인한다.
- 인기 해시태그: `https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en?countryCode=<코드>&period=7`
- 인기 음원: `https://ads.tiktok.com/business/creativecenter/inspiration/popular/music/pc/en?countryCode=<코드>&period=7`
- 국가 코드: 한국 KR, 미국 US, 싱가포르 SG, 태국 TH, 일본 JP, 대만 TW, 호주 AU
- 해시태그 페이지에 업종 필터가 있으면 **Beauty & Personal Care**로도 한 번 더 본다 → `field: beauty` 후보.
- 여기서 얻은 수치는 `source_type: official`. 숫자는 페이지에 보인 그대로 옮긴다(예: "TikTok 태국 해시태그 3위 · 게시물 1.2만").
- 순위에 오른 해시태그·음원이 **무엇인지(어떤 밈/챌린지인지)** 모르면 웹 검색으로 맥락을 확인한 뒤에만 넣는다. 맥락을 못 찾으면 넣지 않는다.
- 페이지가 열리지 않거나 내용이 비어 있으면 1회 재시도 후, 로그에 "크리에이티브 센터 수집 실패(국가)"를 남기고 3단계로 넘어간다.

### 3. 웹 검색 (후보 찾기용)
기사·트렌드 분석 글은 **후보를 찾는 용도로만** 쓴다. 여기서 찾은 것은 4단계에서 실제 영상을 찾지 못하면 버린다.
국가별로 현지어로 검색한다. 지난주 날짜 범위의 글을 우선한다. 아래는 출발점이며 결과에 따라 바꿔도 된다.
- KR: "이번 주 릴스 챌린지", "틱톡 챌린지 유행", "요즘 밈 유행어", "뷰티 챌린지 틱톡", "스킨케어 릴스 유행"
- US: "Instagram Reels trends this week", "trending audio reels this week", "TikTok trends this week US", "TikTok beauty trend", "skincare trend TikTok viral"
- SG: "TikTok trend Singapore this week", "viral Singapore TikTok", "Singapore meme trending", "Singapore beauty TikTok trend" (영어·중국어 간체 둘 다: "新加坡 TikTok 热门")
- AU: "TikTok trends Australia this week", "viral TikTok Australia", "Aussie meme trending", "Australia skincare trend TikTok"
- TH: "เทรนด์ TikTok สัปดาห์นี้", "ชาเลนจ์ TikTok มาแรง", "มีมฮิต ล่าสุด", "เทรนด์สกินแคร์ TikTok", "รีลส์ ไวรัล"
- JP: "TikTok 流行り 今週", "インスタ リール トレンド 音源", "流行りのミーム", "美容 バズ TikTok", "スキンケア トレンド"
- TW: "TikTok 熱門挑戰 台灣", "IG Reels 爆紅", "台灣 迷因 本週", "保養 爆紅 影片", "美妝 挑戰"
- 유튜브 쇼츠: 국가별로 "YouTube Shorts trends this week", "쇼츠 유행 밈", "ショート 流行り", "Shorts มาแรง" 등으로 검색해 쇼츠에서 뜬 포맷도 찾는다. YouTube 공식 블로그·Culture & Trends 자료가 있으면 우선한다.
- 릴스 수치는 공식 공개 데이터가 없으므로 기사·게시물에 적힌 수치만 쓰고 `source_type: article`로 표시한다.
- 연간 결산·'올해의 유행어' 같은 1년치 정리 글, 다른 나라 기사를 옮긴 글은 후보로도 쓰지 않는다.

### 4. 실제 영상 찾기 (필수, 가장 중요)
사이트를 보는 사람은 **실제 영상**을 보고 따라 만들 수 있어야 한다. 후보마다 아래를 한다.
- 그 트렌드를 실제로 따라 한 **틱톡·유튜브 쇼츠·인스타 릴스 영상 링크를 1~3개** 찾는다.
  - 검색 예: `site:tiktok.com 해시태그나 음원명`, `site:youtube.com/shorts 키워드`, `site:instagram.com/reel 키워드`, 현지어 키워드를 함께 쓴다. 기사 본문에 박혀 있는 영상 링크도 쓸 수 있다.
  - 링크 형식: `https://www.tiktok.com/@아이디/video/숫자`, `https://www.youtube.com/shorts/ID`, `https://www.instagram.com/reel/ID/`. 해시태그 페이지·음원 페이지·프로필 링크는 안 된다.
- 링크를 **직접 열어(WebFetch)** 영상이 존재하고, 내용이 트렌드와 맞고, 가능하면 대상 기간 안에 올라왔는지 확인한다. 열리지 않거나 확인이 안 되면 쓰지 않는다.
- 페이지에 조회수·좋아요가 보이면 그대로 `views`에 적는다(예: "조회 120만"). 안 보이면 비운다.
- **국가 분류는 영상으로 정한다.** 그 나라 크리에이터(언어·자막·위치로 판단)의 영상이 하나 이상 있어야 그 나라로 넣는다. 전 세계 합산 수치만 있고 그 나라 영상이 없으면 넣지 않는다.
- **실제 영상을 하나도 확인하지 못한 후보는 버린다.** 개수가 줄어도 괜찮다. 로그에 "영상 못 찾아 제외"로 남긴다.
- 영상 플랫폼과 `platforms` 값을 맞춘다(틱톡 영상만 있으면 `["tiktok"]`).

### 5. 선별 규칙 (반드시 지킨다)
- **`videos`(실제 영상 링크)가 최소 1개 있는 항목만** 넣는다. `sources`(기사)는 보조 자료이며 없어도 된다.
- 출처 링크는 **실제로 열어 확인한 것만** 넣는다. 검색 결과 제목만 보고 넣지 않는다.
- 수치는 출처에 적힌 그대로만 쓴다. 추정·반올림·합산·창작 금지. 수치를 못 찾으면 `metric`을 생략한다.
- 국가별 **최대 10개**, 목표 4~8개. 칸을 채우려고 약한 항목을 넣지 않는다. 해당 없는 칸은 비워 둔다.
- 최근 2주에 이미 있던 트렌드는 그 주에도 확실히 커지고 있을 때만 다시 넣고 `"continuing": true`로 표시한다.
- 국가별로 가능하면 `beauty` 항목을 2개 이상 찾는다(없으면 로그에 기록).
- 선정적·혐오·위험 행동 챌린지, 미성년자 중심 콘텐츠, 실존 인물 비방 밈은 제외한다.
- **모든 항목에 `timing`을 붙인다(필수).** 지금 우리가 이 포맷으로 올렸을 때 탈 수 있는지를 판단한다.
  - `go` 지금 올리기 좋아요: 최근 1~2주 안에 시작됐고 여전히 늘고 있음(사용 영상·크리에이터 수 증가, 확산 기사 증가 등).
  - `hurry` 빨리 올려야 해요: 정점 근처라 1주 안에 올려야 함, 또는 시즌·이벤트 마감(크리스마스, 연말 등)이 곧 옴.
  - `over` 지금은 늦었어요: 지표가 줄고 있거나 시작한 지 한 달 넘음, 또는 일회성 뉴스성 화제라 따라 만들기 어려움.
  - 판단 근거를 `timing_note`에 20자 안팎으로 적는다(예: "12/14 시작, 크리에이터 9→641명", "크리스마스까지", "11월 정점 후 감소"). 근거가 약하면 보수적으로 고르고 note에 "근거 약함"을 적는다.
- `title`과 `summary`는 **한국어**로 쓴다. 고유명사(곡명·해시태그)는 원어를 함께 적는다. `summary`는 2~3문장: 무엇인지 / 왜 뜨는지 / 어떤 형식인지.
- `idea`는 **beauty 항목에만**, 1문장. 이 트렌드 포맷을 피부과 계정에 응용하는 방법. 가능하면 주력 시술(온다, 티타늄, 소프웨이브, 무통 리쥬란, 셀르디엠, 리투오, 쥬베룩)과 연결하되, 효과 보장·과장 표현이나 전후 비교를 단정하는 표현은 쓰지 않는다.

### 6. 저장과 합치기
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
  "partial": false,
  "items": [
    {
      "id": "2026-W52-TH-01",
      "category": "challenge",
      "country": "TH",
      "field": "beauty",
      "platforms": ["tiktok", "reels"],
      "title": "제목 (한국어, 원어 병기)",
      "timing": "go",
      "timing_note": "12/14 시작, 이번 주 급상승",
      "metric": { "text": "출처에 적힌 수치 그대로", "source_type": "official" },
      "summary": "무엇인지. 왜 뜨는지. 어떤 형식인지.",
      "idea": "뷰티 항목만: 우리 계정 응용 아이디어 1문장",
      "continuing": false,
      "videos": [
        { "url": "https://www.tiktok.com/@creator/video/1234567890", "platform": "tiktok", "creator": "@creator", "views": "조회 120만", "note": "원조 영상" },
        { "url": "https://www.instagram.com/reel/AbCdEf/", "platform": "reels", "creator": "@someone", "views": "", "note": "뷰티 계정 응용" }
      ],
      "sources": [ { "label": "참고 기사", "url": "https://..." } ]
    }
  ]
}
```
- `id` 규칙: `<주차id>-<국가>-<두 자리 번호>`
- `videos`는 필수(1~3개). `videos[].platform`은 `tiktok` / `shorts` / `reels` 중 하나.
- `metric`, `idea`, `continuing`, `sources`는 없으면 생략한다.

## 영상 체크 (요청이 있을 때만)
사용자가 "영상 체크 + 링크"를 요청하면 아래 순서로 한다. 주간 수집과는 별개다.
1. 영상을 확인한다(링크를 열어 제목·설명·음원·길이·구성 파악). 영상을 직접 볼 수 없으면 볼 수 없었다고 명시하고, 확인된 정보만으로 판단한다.
2. `data/trends.js`의 최근 4주 항목과 비교해 같은 포맷·음원·밈이 있는지 찾는다.
3. 웹 검색으로 그 포맷/음원이 처음 뜬 시기, 정점, 지금 늘고 있는지 줄고 있는지를 확인한다.
4. 판정: `go` 지금 올리기 좋아요(상승 중, 2주 안에 올리면 탈 수 있음) / `hurry` 빨리 올려야 해요(정점 근처·시즌 마감 임박) / `over` 지금은 늦었어요(뚜렷하게 줄었거나 한 달 넘게 지난 유행). 근거가 약하면 그 사실을 headline에 적는다.
5. `data/incoming/check_<id>.json`에 쓰고 `python scripts/add_check.py data/incoming/check_<id>.json`을 실행한다.

```json
{
  "id": "2026-12-22-01",
  "date": "2026-12-22",
  "url": "https://youtube.com/shorts/...",
  "platform": "shorts",
  "title": "영상 제목 또는 한 줄 설명",
  "verdict": "go",
  "headline": "판정 이유 한두 문장",
  "format": "어떤 포맷인지",
  "hook": "첫 3초 후킹",
  "audio": "음원",
  "timing": "처음 뜬 시기 / 정점 / 지금 추세",
  "matched": ["아카이브에서 비슷한 트렌드 제목"],
  "idea": "우리 계정(피부과)에 옮기는 방법 1~2문장, 효과 보장·과장 표현 금지",
  "sources": [{"label": "근거 기사", "url": "https://..."}]
}
```
- `platform`: `shorts` / `reels` / `tiktok` / `youtube` / `other`
