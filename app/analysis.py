"""Repetition detection, per-rep measurements and verdicts."""
import numpy as np

MIN_VIS = 0.5
MAX_WIDTH_RATIO = 0.35   # engineering choice: beyond this the view is not treated as side-on


def detect_reps(lm, fps):
    """A rep: the knee bends past 115 deg (engineering choice) and returns above 150 deg."""
    knee = angle(lm["hip"], lm["knee"], lm["ankle"])
    ok = np.minimum.reduce([lm[n][:, 2] for n in ("hip", "knee", "ankle")]) >= 0.3
    hip_y = lm["hip"][:, 1]
    reps, start, low, standing = [], None, False, None
    for i, a in enumerate(knee):
        if not ok[i] or np.isnan(a):
            continue
        if a > 150:
            if low and start is not None:
                seg = np.arange(start, i + 1)
                seg = seg[ok[seg] & ~np.isnan(hip_y[seg])]
                bottom = int(seg[np.argmax(hip_y[seg])])
                thigh = np.linalg.norm(lm["hip"][start, :2] - lm["knee"][start, :2])
                descended = hip_y[bottom] - hip_y[start] >= 0.5 * thigh   # rejects bending to rack the bar
                shank = np.linalg.norm(lm["knee"][start, :2] - lm["ankle"][start, :2])
                split = "_far_ankle" in lm and abs(lm["ankle"][bottom, 0] - lm["_far_ankle"][bottom, 0]) > 0.8 * shank
                if (i - start) / fps >= 0.8 and descended and not split:
                    reps.append({"start": int(start), "bottom": bottom, "end": int(i)})
            standing, low, start = i, False, None
        else:
            if start is None:
                start = standing
            low = low or a < 115
    return reps


def angle(a, b, c):
    """Angle ABC in degrees for (T,3) arrays."""
    u, v = a[:, :2] - b[:, :2], c[:, :2] - b[:, :2]
    cos = (u * v).sum(1) / (np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1) + 1e-9)
    return np.degrees(np.arccos(np.clip(cos, -1, 1)))


def back_angles(lm):
    d = lm["shoulder"][:, :2] - lm["hip"][:, :2]
    return np.degrees(np.arctan2(-d[:, 1], np.abs(d[:, 0])))


SEGMENTS = {"torso": ("shoulder", "hip"), "thigh": ("hip", "knee"), "shank": ("knee", "ankle")}
# Engineering choices, tuned on only a few clips. The torso is looser: it shortens as the upper back rounds.
LENGTH_RANGE = {"torso": (0.78, 1.18), "thigh": (0.87, 1.15), "shank": (0.87, 1.15)}


def implausible(lm, frames, segments):
    """Side on, limbs keep their apparent length. A large change means a landmark is guessed (usually occluded).
    Compares the given frames with the frames where this lifter is standing. Returns a reason or ''."""
    standing = angle(lm["hip"], lm["knee"], lm["ankle"]) > 160
    for name in segments:
        a, b = SEGMENTS[name]
        length = np.linalg.norm(lm[a][:, :2] - lm[b][:, :2], axis=1)
        ref, now = length[standing], length[frames]
        if np.isnan(ref).all() or np.isnan(now).all():
            return f"{name} could not be verified against a standing frame"
        ratio = np.nanmedian(now) / np.nanmedian(ref)
        if not LENGTH_RANGE[name][0] <= ratio <= LENGTH_RANGE[name][1]:
            return f"tracking unreliable: {name} appears {ratio:.0%} of its standing length (likely hidden by plates or rack)"
    return ""


def out_of_frame(lm, frame):
    """Poor framing: if the feet or head leave the picture the pose model guesses, so nothing is judged."""
    w, h = lm["_size"]
    for name in ("ear", "hip", "knee", "ankle", "heel", "toe"):
        x, y = lm[name][frame, :2]
        if not (np.isfinite(x) and 0.01 * w < x < 0.99 * w and 0.01 * h < y < 0.985 * h):
            return f"poor framing: {name} is out of (or at the edge of) the picture"
    return ""


def hip_behind_plate(lm, bar, frame):
    x, y, r = bar[frame]
    if np.isfinite(r) and np.hypot(lm["hip"][frame, 0] - x, lm["hip"][frame, 1] - y) < r:
        return "the hip is hidden behind the weight plate at the bottom"
    return ""


def bar_problem(lm, bar, rep):
    s, b, e = rep["start"], rep["bottom"], rep["end"]
    path = bar[s:e + 1, :2]
    seen = ~np.isnan(path[:, 0])
    coverage = seen.mean() if len(seen) else 0
    if coverage < 0.85 or np.isnan(bar[b, 0]):
        return f"barbell tracked in only {coverage:.0%} of this rep"
    travel = np.ptp(path[seen, 1])
    hip_y = lm["hip"][s:e + 1, 1]
    if travel < 0.6 * np.ptp(hip_y[~np.isnan(hip_y)]):
        return "tracked object did not move with the lifter, so it is probably not the bar"
    return ""


def _window(arr, i, k=2):
    return arr[max(0, i - k): i + k + 1]


def measure(lm, bar, rep):
    """Return {metric: (value or None, frame, reason-if-None)}."""
    b, s, e = rep["bottom"], rep["start"], rep["end"]

    def pt(name, i=b):
        w = _window(lm[name], i)
        if np.isnan(w[:, 0]).all() or np.nanmedian(w[:, 2]) < MIN_VIS:
            return None
        return np.nanmedian(w[:, :2], axis=0)

    hidden = lambda *n: f"{', '.join(n)} not visible reliably at the bottom"
    m = {}
    hip, knee, ankle, sh = pt("hip"), pt("knee"), pt("ankle"), pt("shoulder")
    heel, toe, ear, nose = pt("heel"), pt("toe"), pt("ear"), pt("nose")

    if hip is not None and knee is not None:
        thigh = np.nanpercentile(np.linalg.norm(lm["hip"][s:e + 1, :2] - lm["knee"][s:e + 1, :2], axis=1), 90)
        m["depth_ratio"] = ((hip[1] - knee[1]) / thigh, b, "")
    else:
        m["depth_ratio"] = (None, b, hidden("hip", "knee"))

    m["back_angle"] = (float(np.median(_window(back_angles(lm), b))), b, "") if sh is not None and hip is not None \
        else (None, b, hidden("shoulder", "hip"))

    third = b + max(2, (e - b) // 3)
    seg = back_angles(lm)[b:third + 1]
    if sh is not None and hip is not None and not np.isnan(seg).any():
        m["chest_rise"] = (float(np.median(seg[-3:]) - np.median(seg[:3])), third, "")
    else:
        m["chest_rise"] = (None, b, hidden("shoulder", "hip"))

    shank = None
    if knee is not None and ankle is not None:
        shank = np.nanpercentile(np.linalg.norm(lm["knee"][s:e + 1, :2] - lm["ankle"][s:e + 1, :2], axis=1), 90)

    facing = None if heel is None or toe is None or toe[0] == heel[0] else np.sign(toe[0] - heel[0])
    if facing is not None and shank:
        m["knee_past_toe"] = (float(facing * (knee[0] - toe[0]) / shank), b, "")
    else:
        m["knee_past_toe"] = (None, b, hidden("foot", "knee"))

    why = bar_problem(lm, bar, rep)
    if why:
        m["bar_drift"] = m["bar_midfoot_offset"] = (None, b, why)
    else:
        path = bar[s:e + 1, :2]
        seen = ~np.isnan(path[:, 0])
        xs, ys = path[seen, 0], path[seen, 1]
        m["bar_drift"] = (float((xs.max() - xs.min()) / (ys.max() - ys.min())), b, "")
        if heel is not None and toe is not None and shank:
            off = np.abs(path[:, 0] - (heel[0] + toe[0]) / 2)
            worst = int(np.nanargmax(off))
            m["bar_midfoot_offset"] = (float(off[worst] / shank), s + worst, "")
        else:
            m["bar_midfoot_offset"] = (None, b, hidden("heel", "toe"))

    if ear is not None and nose is not None and np.linalg.norm(nose - ear) > 3:
        m["head_pitch"] = (float(np.degrees(np.arctan2(ear[1] - nose[1], abs(nose[0] - ear[0])))), b, "")
    else:
        m["head_pitch"] = (None, b, hidden("ear", "nose"))
    # Withhold any number that rests on landmarks which fail the length check.
    bottom = np.arange(max(0, b - 2), min(len(lm["hip"]), b + 3))
    needs = {"depth_ratio": ("thigh", "shank"), "back_angle": ("torso",), "knee_past_toe": ("shank", "thigh"),
             "chest_rise": ("torso", "thigh"), "head_pitch": ("torso",), "bar_midfoot_offset": ("shank",),
             "bar_drift": ()}
    for key, segments in needs.items():
        frames = np.arange(b, third + 1) if key == "chest_rise" else bottom
        why = out_of_frame(lm, b) or implausible(lm, frames, segments)
        if not why and key in ("depth_ratio", "back_angle", "chest_rise"):
            why = hip_behind_plate(lm, bar, b)
        if why and m[key][0] is not None:
            m[key] = (None, m[key][1], why)
    return m


def judge(value, tol):
    lo, hi = tol["meets"]
    if lo <= value <= hi:
        return "meets"
    if "fails" in tol and tol["fails"][0] <= value <= tol["fails"][1]:
        return "does_not_meet"
    if "fails_outside" in tol and not tol["fails_outside"][0] <= value <= tol["fails_outside"][1]:
        return "does_not_meet"
    return "cannot_assess"


def assess(lm, bar, reps, fps, skill):
    view_bad = not np.isfinite(lm["_width_ratio"]) or lm["_width_ratio"] > MAX_WIDTH_RATIO
    findings = []
    for n, rep in enumerate(reps, 1):
        m = measure(lm, bar, rep)
        for c in skill["criteria"]:
            value, frame, reason = m.get(c["metric"], (None, rep["bottom"], "no measurement implemented for this metric"))
            if view_bad:
                verdict, value, reason = "cannot_assess", None, "camera is not side-on enough to measure this"
            elif value is None or not np.isfinite(value):
                verdict, value = "cannot_assess", None
            else:
                value = round(float(value), 2)
                verdict = judge(value, c["tolerance"])
                if verdict == "cannot_assess":
                    reason = "borderline: within this app's uncertainty band"
            findings.append({
                "rep": n, "criterion": c["id"], "name": c["name"], "result": verdict,
                "value": value, "unit": c["unit"], "frame": int(frame), "time": round(frame / fps, 2),
                "standard": c["standard"], "source": source_of(c), "cue": c["cue"],
                "uncertainty": reason or "estimated from 2D pose landmarks",
                "tolerance_note": "Threshold is an app engineering choice, not from the reference. " + c["tolerance"]["why"],
            })
    return findings, view_bad


def source_of(c):
    page = c.get("page")
    return f"{c['section']}, " + (f"reference p.{page}" if page else "page not yet mapped")
