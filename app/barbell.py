"""Track the near-end weight plate as a circle. Side view only.

Every tracked position is a circle re-detected in that frame with the same radius as the seed, near where
the previous one was. No detection means "lost" (never interpolated, never carried by appearance alone).
A bare bar end is NOT tracked: template matching, optical flow and torso-rotated templates all drifted on it.
"""
import cv2
import numpy as np


def _frames(path):
    cap = cv2.VideoCapture(path)
    while True:
        ok, img = cap.read()
        if not ok:
            break
        yield cv2.medianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 5)
    cap.release()


MIN_TRACK_RIM = 0.65   # median over the whole track; real plates scored 0.72-0.86, a false one 0.57
MIN_RIM = 0.55   # fraction of the rim that must show an edge facing in/out (engineering choice)


def rim_support(gx, gy, x, y, r):
    """A real plate has an outline: strong edges, aligned with the radius, around most of its circumference."""
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    best = np.zeros(len(a), bool)
    for d in (-2, -1, 0, 1, 2):
        px, py = np.round(x + (r + d) * ca).astype(int), np.round(y + (r + d) * sa).astype(int)
        inside = (px >= 0) & (py >= 0) & (px < gx.shape[1]) & (py < gx.shape[0])
        vx, vy = gx[py[inside], px[inside]], gy[py[inside], px[inside]]
        mag = np.hypot(vx, vy)
        best[np.where(inside)[0]] |= (mag > 60) & (np.abs(vx * ca[inside] + vy * sa[inside]) > 0.93 * mag)
    return float(best.mean())


def circles_near(gray, centre, reach, rmin, rmax):
    """Hough circles whose centre lies within `reach` of `centre`, as (x, y, r)."""
    h, w = gray.shape
    pad = int(reach + rmax + 5)
    x0, y0 = max(0, int(centre[0]) - pad), max(0, int(centre[1]) - pad)
    roi = gray[y0:max(0, int(centre[1]) + pad), x0:max(0, int(centre[0]) + pad)]
    if min(roi.shape) < 2 * rmin:
        return []
    found = cv2.HoughCircles(roi, cv2.HOUGH_GRADIENT, dp=1.2, minDist=10, param1=90, param2=22,
                             minRadius=int(rmin), maxRadius=int(rmax))
    if found is None:
        return []
    gx, gy = cv2.Sobel(roi, cv2.CV_32F, 1, 0), cv2.Sobel(roi, cv2.CV_32F, 0, 1)
    return [(x + x0, y + y0, r) for x, y, r in found[0]
            if np.hypot(x + x0 - centre[0], y + y0 - centre[1]) <= reach and rim_support(gx, gy, x, y, r) >= MIN_RIM]


def seed(frames, shoulder, torso, click, fps):
    """Return (frame index, x, y, r, how) or None."""
    if click:
        i = min(len(frames) - 1, max(0, int(click[2] * fps)))
        h, w = frames[i].shape
        p = (click[0] * w, click[1] * h)
        found = circles_near(frames[i], p, torso * 0.2, torso * 0.3, torso * 0.9)
        if not found:
            return None
        return (i, *max(found, key=lambda c: c[2]), "user click on plate")
    best = None
    upright = np.nanpercentile(shoulder[:, 1], 40)
    for i in range(0, len(frames), 10):
        if np.isnan(shoulder[i, 0]) or shoulder[i, 1] > upright:
            continue
        for c in circles_near(frames[i], shoulder[i, :2], torso * 0.55, torso * 0.35, torso * 0.9):
            if best is None or c[2] > best[3]:
                best = (i, *c, "automatic circle detection")
    return best


def track(path, shoulder, hip, click=None, fps=30.0):
    """Returns (T,3) array of x, y, radius (NaN where lost) and a description of how it was seeded."""
    T = len(shoulder)
    out = np.full((T, 3), np.nan)
    torso = float(np.nanmedian(np.linalg.norm(shoulder[:, :2] - hip[:, :2], axis=1)))
    if not np.isfinite(torso) or torso < 20:
        return out, "no person"
    frames = list(_frames(path))[:T]
    start = seed(frames, shoulder, torso, click, fps)
    if start is None:
        return out, "no round weight plate found (bare bars are not tracked)"
    s, x, y, r, how = start
    out[s] = x, y, r
    for order in (range(s + 1, len(frames)), range(s - 1, -1, -1)):
        pos, last = np.array([x, y]), s
        for i in order:
            if np.isnan(shoulder[i, 0]) or np.isnan(shoulder[last, 0]):
                continue
            guess = pos + shoulder[i, :2] - shoulder[last, :2]
            found = circles_near(frames[i], guess, torso * 0.15, r * 0.9, r * 1.1)
            if not found:
                continue
            c = min(found, key=lambda c: np.hypot(c[0] - guess[0], c[1] - guess[1]))
            if np.hypot(c[0] - shoulder[i, 0], c[1] - shoulder[i, 1]) > torso * 0.8:
                continue   # a bar on the back cannot be this far from the shoulder
            pos, last, out[i] = np.array(c[:2]), i, c
    support = []
    for i in np.where(~np.isnan(out[:, 0]))[0]:
        gx, gy = cv2.Sobel(frames[i], cv2.CV_32F, 1, 0), cv2.Sobel(frames[i], cv2.CV_32F, 0, 1)
        support.append(rim_support(gx, gy, *out[i]))
    if np.median(support) < MIN_TRACK_RIM:
        return np.full((T, 3), np.nan), "rejected: no circle with a clear plate outline (bare bars are not tracked)"
    if not follows(out, shoulder, torso):
        out[:] = np.nan
        return out, "rejected: the circle did not move with the lifter"
    return out, how


def follows(bar, shoulder, torso):
    """A bar held on the back keeps a nearly constant height relative to the shoulder. Scenery does not."""
    seen = ~np.isnan(bar[:, 0]) & ~np.isnan(shoulder[:, 0])
    if seen.sum() < 10:
        return True   # too little to judge; coverage checks handle it
    offset = bar[seen, 1] - shoulder[seen, 1]
    return float(np.percentile(offset, 95) - np.percentile(offset, 5)) < torso * 0.45
