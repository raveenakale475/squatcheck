"""MediaPipe BlazePose (model bundled in the pip package). Returns pixel coordinates of the camera-side landmarks."""
import cv2
import mediapipe as mp
import numpy as np

#          left, right
IDS = {"ear": (7, 8), "shoulder": (11, 12), "hip": (23, 24), "knee": (25, 26),
       "ankle": (27, 28), "heel": (29, 30), "toe": (31, 32)}


def extract(path, progress=lambda f: None):
    cap = cv2.VideoCapture(path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    cap_w, cap_h = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    frames = []
    with mp.solutions.pose.Pose(model_complexity=1, min_detection_confidence=0.5, min_tracking_confidence=0.5) as model:
        i = 0
        while True:
            ok, img = cap.read()
            if not ok:
                break
            h, w = img.shape[:2]
            res = model.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            if res.pose_landmarks:
                frames.append(np.array([[p.x * w, p.y * h, p.visibility] for p in res.pose_landmarks.landmark]))
            else:
                frames.append(np.full((33, 3), np.nan))
            i += 1
            progress(min(1, i / total))
    cap.release()
    size = (int(cap_w), int(cap_h))
    return (np.stack(frames), size) if frames else (np.empty((0, 33, 3)), size)


def camera_side(raw, size):
    """Pick the body side with higher visibility; return {name: (T,3)} plus nose and view statistics."""
    vis = [np.nanmean(raw[:, [IDS[n][s] for n in ("shoulder", "hip", "knee", "ankle")], 2]) for s in (0, 1)]
    s = int(vis[1] > vis[0])
    lm = {n: smooth(raw[:, ids[s]]) for n, ids in IDS.items()}
    lm["nose"] = smooth(raw[:, 0])
    torso = np.linalg.norm(lm["shoulder"][:, :2] - lm["hip"][:, :2], axis=1)
    width = np.abs(raw[:, 11, 0] - raw[:, 12, 0])
    lm["_far_ankle"] = smooth(raw[:, IDS["ankle"][1 - s]])
    lm["_size"] = size
    lm["_side"] = "right" if s else "left"
    cos = ((raw[:, IDS["hip"][s], :2] - raw[:, IDS["knee"][s], :2]) * (raw[:, IDS["ankle"][s], :2] - raw[:, IDS["knee"][s], :2])).sum(1)
    cos /= np.linalg.norm(raw[:, IDS["hip"][s], :2] - raw[:, IDS["knee"][s], :2], axis=1) * np.linalg.norm(raw[:, IDS["ankle"][s], :2] - raw[:, IDS["knee"][s], :2], axis=1) + 1e-9
    standing = np.degrees(np.arccos(np.clip(cos, -1, 1))) > 160   # judge the view while upright
    ratio = (width / torso)[standing] if standing.sum() > 5 else width / torso
    lm["_width_ratio"] = float(np.nanmedian(ratio))  # ~0 = true side view, larger = turned
    return lm


def smooth(a, k=5):
    """Short median filter; keeps gaps as NaN rather than inventing positions."""
    out = a.copy()
    for i in range(len(a)):
        win = a[max(0, i - k // 2): i + k // 2 + 1]
        if not np.isnan(a[i, 0]):
            out[i, :2] = np.nanmedian(win[:, :2], axis=0)
    return out
