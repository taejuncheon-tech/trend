"""캐릭터 얼굴이 확정 얼굴과 같은 사람으로, 충분히 크게 나오는지 잰다 (0크레딧).
사용: python3 facecheck.py <확정얼굴.png|jpg> <이미지 또는 mp4> [...]   → 숫자 출력 + face_<이름>.jpg (왼쪽이 확정 얼굴)
Higgsfield sandbox에서 실행한다. 모델 두 개는 처음에 자동으로 받는다(OpenCV Zoo).
점수는 '같은 사람인가'만 잰다. 예쁜지는 못 재므로 나란히 놓은 그림을 반드시 눈으로 본다.
"""
import cv2, glob, os, subprocess, sys, tempfile
import numpy as np
B = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
M = {"yn.onnx": "face_detection_yunet/face_detection_yunet_2023mar.onnx", "sf.onnx": "face_recognition_sface/face_recognition_sface_2021dec.onnx"}
D = os.path.expanduser("~/.facecheck"); os.makedirs(D, exist_ok=True)
for k, u in M.items():
    p = f"{D}/{k}"
    if not os.path.exists(p) or os.path.getsize(p) < 1e5:
        subprocess.run(["curl", "-sfL", "-o", p, B + u], check=True)
det = cv2.FaceDetectorYN.create(f"{D}/yn.onnx", "", (320, 320), 0.6, 0.3, 50)
rec = cv2.FaceRecognizerSF.create(f"{D}/sf.onnx", "")

def faces(im):
    h, w = im.shape[:2]; s = min(1, 640 / max(h, w)); m = cv2.resize(im, None, fx=s, fy=s)
    det.setInputSize((m.shape[1], m.shape[0])); r = det.detect(m)[1]
    if r is None: return []
    r = r.copy(); r[:, :14] /= s; return list(r)

def feat(im, f): return rec.feature(rec.alignCrop(im, f))

def crop(im, f, z=260):
    x, y, w, h = f[:4]; cx, cy, k = x + w/2, y + h/2, max(w, h) * .85; H, W = im.shape[:2]
    x0, y0, x1, y1 = map(int, (cx-k, cy-k, cx+k, cy+k))
    p = cv2.copyMakeBorder(im, max(0,-y0), max(0,y1-H), max(0,-x0), max(0,x1-W), cv2.BORDER_CONSTANT)
    return cv2.resize(p[max(0,y0):max(0,y0)+y1-y0, max(0,x0):max(0,x0)+x1-x0], (z, z), interpolation=cv2.INTER_AREA)

def main():
    r = cv2.imread(sys.argv[1]); s = 1200 / max(r.shape[:2]); r = cv2.resize(r, None, fx=s, fy=s) if s < 1 else r
    rf = max(faces(r), key=lambda f: f[2]*f[3]); R = feat(r, rf); rc = crop(r, rf)
    for v in sys.argv[2:]:
        if v.lower().endswith((".mp4", ".mov", ".webm")):
            t = tempfile.mkdtemp(); subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-vf", "fps=2", "-q:v", "3", t + "/%04d.jpg"], check=True)
            L = [(i/2, p) for i, p in enumerate(sorted(glob.glob(t + "/*.jpg")))]
        else: L = [(0, v)]
        S = []
        for tm, p in L:
            im = cv2.imread(p); best = None
            for f in faces(im):
                c = float(rec.match(R, feat(im, f), 0))
                if best is None or c > best[0]: best = (c, f)
            if best is None or best[0] < .15: continue          # 얼굴 없음 / 다른 인물만 있음
            f = best[1]; q = f[4:14].reshape(5, 2); e = max(np.linalg.norm(q[0]-q[1]), 1)
            yaw = abs((q[2,0]-q[0,0]) - (q[1,0]-q[2,0])) / e
            S.append((tm, best[0], f[2]/im.shape[1]*100, yaw, crop(im, f)))
        if not S: print(v, "얼굴을 찾지 못함"); continue
        fr = [x[1] for x in S if x[3] < .5]; w = np.median([x[2] for x in S])
        print(f"{os.path.basename(v)} | 정면 닮음 {np.mean(fr) if fr else -1:.2f} | 전체 {np.mean([x[1] for x in S]):.2f} | 얼굴 폭 화면의 {w:.0f}% | 가장 낮은 순간 " + ", ".join(f"{x[0]:.1f}초 {x[1]:.2f}" for x in sorted((x for x in S if x[3] < .5), key=lambda x: x[1])[:3]))
        row = [rc.copy()]
        for i in np.linspace(0, len(S)-1, min(6, len(S))).astype(int):
            c = S[i][4].copy(); cv2.putText(c, f"{S[i][0]:.1f}s {S[i][1]:.2f}", (6, 24), 0, .7, (0, 255, 255), 2); row.append(c)
        cv2.imwrite("face_" + os.path.splitext(os.path.basename(v))[0] + ".jpg", np.hstack(row), [1, 80])
main()
