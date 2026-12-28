# 개발팀

## 업로드 대기열
- 구글 시트 `1rUJCm5S09GNwtDgCym6FlnZjeQl9X38npWJ3c2gBZtA` '업로드 대기' 탭에 편마다 한 줄:
  id, account(국가 파일의 계정), video_url, caption(현지화 최종 캡션 + 해시태그), publish_at(한국 시간 'YYYY-MM-DD HH:MM', 국가 파일 `업로드 시간`), status, trend, permalink(비움), memo(검수 요약·크레딧).
- 완성본은 모두 `status=draft`로 등록하고, **사용자가 OK 한 편만** `approved`로 바꾼다(PIPELINE.md 7단계).
- GitHub Actions(`.github/workflows/publish.yml`)가 approved 줄을 예약 시간 정각에 올린다(최대 100분 전에 켜져서 기다림). 영상 번호의 나라(JP·TW·TH·US)와 계정이 다르면 올리지 않는다. 같은 캡션이 이미 올라가 있으면 다시 올리지 않는다. 허용 계정은 워크플로의 `ALLOWED_ACCOUNTS`에 있다 — 새 국가를 active로 바꿀 때는 사용자에게 이 값 추가가 필요하다고 알린다.

## 매일 확인
- 구글 시트 '트렌드 데이터' 탭 C열 (published.json 원문)
  - 어제 올린 편의 permalink와 status(published/failed/missed)를 '업로드 대기' 기존 줄에 채운다(새 줄 X).
  - `_token`: valid=false, publish_permission=false, 또는 accounts에 active 계정이 없으면 즉시 알린다.
- 예약 시간이 이미 지났는데 draft로 남은 편은 사용자에게 새 시간을 묻는다.

## 비밀 정보
토큰·키는 채팅이나 공개 저장소에 쓰지 않는다. GitHub secrets(META_USER_TOKEN, QUEUE_CSV_URL)만 쓴다.
