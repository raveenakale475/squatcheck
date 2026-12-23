"""Burn landmarks, bar path and rep status into the video. Solid = observed, hollow = low confidence."""
import subprocess
import cv2
import numpy as np

BONES = [("ear", "shoulder"), ("shoulder", "hip"), ("hip", "knee"), ("knee", "ankle"), ("ankle", "heel"), ("heel", "toe")]


def render(src, dst, lm, bar, reps, fps):
    cap = cv2.VideoCapture(src)
    w, h = int(cap.get(3)), int(cap.get(4))
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                             "-r", str(fps), "-i", "-", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264",
                             "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
    i, T = 0, len(lm["hip"])
    while True:
        ok, img = cap.read()
        if not ok or i >= T:
            break
        pt = lambda n: None if np.isnan(lm[n][i, 0]) or lm[n][i, 2] < 0.3 else tuple(lm[n][i, :2].astype(int))
        for a, b in BONES:
            if pt(a) and pt(b):
                cv2.line(img, pt(a), pt(b), (0, 220, 0), 2, cv2.LINE_AA)
        for n in ("ear", "shoulder", "hip", "knee", "ankle", "heel", "toe"):
            if pt(n):
                solid = lm[n][i, 2] >= 0.5
                cv2.circle(img, pt(n), 5, (0, 255, 255), -1 if solid else 1, cv2.LINE_AA)
        rep = next((k for k, r in enumerate(reps, 1) if r["start"] <= i <= r["end"]), None)
        if rep:
            s = reps[rep - 1]["start"]
            for j in range(s + 1, i + 1):   # gaps stay gaps
                if not np.isnan(bar[j - 1, 0]) and not np.isnan(bar[j, 0]):
                    cv2.line(img, tuple(bar[j - 1, :2].astype(int)), tuple(bar[j, :2].astype(int)), (255, 0, 255), 2, cv2.LINE_AA)
        if not np.isnan(bar[i, 0]):
            cv2.circle(img, tuple(bar[i, :2].astype(int)), int(bar[i, 2]), (255, 0, 255), 1, cv2.LINE_AA)
            cv2.drawMarker(img, tuple(bar[i, :2].astype(int)), (255, 0, 255), cv2.MARKER_CROSS, 18, 2)
        if pt("heel") and pt("toe"):   # mid-foot plumb line (estimate)
            x = (pt("heel")[0] + pt("toe")[0]) // 2
            for y in range(int(h * 0.1), pt("heel")[1], 16):
                cv2.line(img, (x, y), (x, y + 7), (255, 255, 255), 1)
        label = f"Rep {rep}" if rep else "-"
        if any(abs(i - r["bottom"]) <= int(fps * 0.3) for r in reps):
            label += "  BOTTOM"
        cv2.rectangle(img, (0, 0), (230, 34), (0, 0, 0), -1)
        cv2.putText(img, label, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        proc.stdin.write(img.tobytes())
        i += 1
    cap.release()
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("annotated video could not be encoded")
