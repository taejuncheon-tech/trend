# 3D 뼈대 도구
1. 몸 모델: https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip (CC0) → `/home/user/hbm/x/`에 푼다. `human.py`의 `BF` 경로와 맞춘다.
2. 장면 만들기: `sceneA.py`/`sceneB.py`를 복사해 `yuzu(t)`, `gma(t)`, `camera(t)`, 방 부분만 바꾼다. 앞쪽 = -Y, 그 사람의 왼쪽 = +X, 단위는 미터와 초.
3. 확인: `blender -b -P scene.py -- --step 12`(12장마다 그림), `--norender`(측정만) → `python3 chk.py <폴더>/rec.json`, `--measure > m.txt` → `python3 viol.py m.txt`(몸 겹침, 바닥 뚫림, 화면 밖). **FAIL이 하나라도 있으면 고친다.**
4. 통과하면 `--all`로 전체 프레임을 뽑아 콘텐츠분석팀 1차 → ① 생성 전 검수 2차에 넘긴다.

5. 그리기: `CYC=6 blender -b -P scene.py -- --step 2` (창가 빛, 12장/초). 고친 구간만: `F0=82 F1=106`을 앞에 붙인다.
6. 예시: `sceneA.py`(절하고 일어나 손 숨기기), `sceneB.py`(다리 저려 손 짚기), `sceneT.py`(탁자 앞에 앉아 인사 연습, 소파에 앉은 상대역).
7. `edit_example.py`: 컷 잇기·확대·색 맞추기·물건 지우기·줄별 음량 편집 예시. `vowel_fix.py`: 모음 발음 고치기 예시.
