# 개발팀

## 업로드 대기열
- 구글 시트 `1rUJCm5S09GNwtDgCym6FlnZjeQl9X38npWJ3c2gBZtA` '업로드 대기' 탭에 편마다 한 줄:
  id, account(국가 파일의 계정), video_url, caption(현지화 최종 캡션 + 해시태그), publish_at(한국 시간 'YYYY-MM-DD HH:MM', 국가 파일 `업로드 시간`), status, trend, permalink(비움), memo(검수 요약·크레딧).
- 완성본은 모두 `status=draft`로 등록하고, **사용자가 OK 한 편만** `approved`로 바꾼다(PIPELINE.md 7단계).
- GitHub Actions(`.github/workflows/publish.yml`)가 approved 줄을 예약 시간 정각에 올린다(최대 100분 전에 켜져서 기다림). 영상 번호의 나라(JP·TW·TH·US)와 계정이 다르면 올리지 않는다. 같은 캡션이 이미 올라가 있으면 다시 올리지 않는다. 허용 계정은 워크플로의 `ALLOWED_ACCOUNTS`에 있다 — 새 국가를 active로 바꿀 때는 사용자에게 이 값 추가가 필요하다고 알린다.

## 틱톡 올리기 (2026-12-28)
- 인스타용으로 만든 완성본을 그대로 쓴다. 미국편 → tessa.diary.us, 태국편 → praew.diary.th. **원본 파일**을 쓰고, 인스타에서 내려받은 파일이나 다른 앱 로고가 있는 파일은 쓰지 않는다.
- 두 계정에 같은 영상을 올리지 않는다(병원 영상 2편을 두 계정에 똑같이 올렸고 모두 12일 동안 조회수 0이었다. 원인은 확정되지 않음).
- 병원·시술 영상은 이 계정들에 올리지 않는다. 틱톡은 위험 안내가 없는 미용 수술 홍보를 추천 대상에서 뺀다.
- AI 생성 표시를 켠다. 틱톡은 이 표시가 노출에 영향을 주지 않는다고 안내한다. 표시를 빼는 것은 규정 위반이다.
- 하루 1편부터 시작한다. 올린 뒤 48시간이 지나도 0이면 같은 영상을 다시 올리지 말고, 분석 화면의 '추천 대상 아님' 안내와 계정 점검을 확인하고 이의 신청 여부를 사용자에게 알린다.
- 자동 팔로우·좋아요, 조회수 구매, 위치 속이기는 하지 않는다.
- 게시 버튼은 사용자가 누른다(`tiktok_prepare_publish`).

## 매일 확인
- 구글 시트 '트렌드 데이터' 탭 C열 (published.json 원문)
  - 어제 올린 편의 permalink와 status(published/failed/missed)를 '업로드 대기' 기존 줄에 채운다(새 줄 X).
  - `_token`: valid=false, publish_permission=false, 또는 accounts에 active 계정이 없으면 즉시 알린다.
- 예약 시간이 이미 지났는데 draft로 남은 편은 사용자에게 새 시간을 묻는다.

## 비밀 정보
토큰·키는 채팅이나 공개 저장소에 쓰지 않는다. GitHub secrets(META_USER_TOKEN, QUEUE_CSV_URL)만 쓴다.
