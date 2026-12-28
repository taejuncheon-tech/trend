# 개발팀

## 업로드 대기열
- 구글 시트 `1rUJCm5S09GNwtDgCym6FlnZjeQl9X38npWJ3c2gBZtA` '업로드 대기' 탭에 편마다 한 줄:
  id, account(국가 파일의 계정), video_url, caption(현지화 최종 캡션 + 해시태그), publish_at(한국 시간 'YYYY-MM-DD HH:MM', 국가 파일 `업로드 시간`), status, trend, permalink(비움), memo(검수 요약·크레딧).
- 계정의 첫 완성본은 `status=draft`로 두고 사용자가 확인하면 `approved`로 바꾼다. 첫 완성본을 확인받은 계정은 모든 검수를 통과하고 처음 나오는 것이 없으면 바로 `approved`로 등록한다(PIPELINE.md '확인 기준').
- GitHub Actions(`.github/workflows/publish.yml`)가 30분마다 approved 줄을 예약 시간에 올린다. 허용 계정은 워크플로의 `ALLOWED_ACCOUNTS`에 있다 — 새 국가를 active로 바꿀 때는 사용자에게 이 값 추가가 필요하다고 알린다.

## 매일 확인
- 구글 시트 '트렌드 데이터' 탭 C열 (published.json 원문)
  - 어제 올린 편의 permalink와 status(published/failed/missed)를 '업로드 대기' 기존 줄에 채운다(새 줄 X).
  - `_token`: valid=false, publish_permission=false, 또는 accounts에 active 계정이 없으면 즉시 알린다.
- 예약 시간이 이미 지났는데 draft로 남은 편은 사용자에게 새 시간을 묻는다.

## 비밀 정보
토큰·키는 채팅이나 공개 저장소에 쓰지 않는다. GitHub secrets(META_USER_TOKEN, QUEUE_CSV_URL)만 쓴다.
