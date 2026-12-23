import json, sys, time
from pathlib import Path
import numpy as np
from . import agent, analysis, barbell, pose, render, skill as skills, video


def run(src, outdir, click=None, progress=lambda stage, pct: None):
    t0 = time.time()
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    skill = skills.load()
    progress("Checking video", 3)
    norm = str(out / "normalised.mp4")
    fps = video.normalise(str(src), norm)
    raw, size = pose.extract(norm, lambda f: progress("Tracking body", 8 + int(f * 55)))
    if not len(raw) or np.isnan(raw[:, 0, 0]).mean() > 0.7:
        raise video.VideoError("No person could be tracked. Film one lifter, whole body visible, from the side.")
    lm = pose.camera_side(raw, size)
    progress("Tracking barbell", 66)
    bar, bar_seed = barbell.track(norm, lm["shoulder"], lm["hip"], click, fps)
    reps = analysis.detect_reps(lm, fps)
    if not reps:
        raise video.VideoError("No complete squat repetition was found. Include standing before and after each rep, "
                               "with hips, knees and ankles visible.")
    progress("Assessing", 75)
    findings, view_bad = analysis.assess(lm, bar, reps, fps, skill)
    report = agent.run(findings, len(reps), skill)
    progress("Drawing annotations", 85)
    render.render(norm, str(out / "annotated.mp4"), lm, bar, reps, fps)
    warnings = []
    if view_bad:
        warnings.append("The camera does not look side-on, so no criterion was judged. Film from 90 degrees, at hip height.")
    if np.isnan(bar[:, 0]).mean() > 0.15:
        warnings.append("The barbell was lost in part of the video. Bar checks may be unavailable.")
    if any("tracking unreliable" in f["uncertainty"] or "poor framing" in f["uncertainty"] for f in findings):
        warnings.append("Parts of your body were hidden or out of frame, so repetitions may have been missed. "
                        "Compare the rep count with your video.")
    result = {
        "reps": [{**r, "number": i, "bottom_time": round(r["bottom"] / fps, 2), "start_time": round(r["start"] / fps, 2)}
                 for i, r in enumerate(reps, 1)],
        "findings": findings, "report": report, "warnings": warnings,
        "not_assessable": [{"name": c["name"], "why": c["why"], "source": analysis.source_of(c)} for c in skill["not_assessable"]],
        "tracking": {"body_side": lm["_side"], "shoulder_width_ratio": round(lm["_width_ratio"], 2), "bar_seed": bar_seed,
                     "bar_tracked_fraction": round(float(1 - np.isnan(bar[:, 0]).mean()), 2), "fps": fps,
                     "seconds_to_process": round(time.time() - t0, 1)},
    }
    (out / "result.json").write_text(json.dumps(result, indent=2))
    progress("Done", 100)
    return result


if __name__ == "__main__":   # python -m app.pipeline video.mp4 outdir [bar_x bar_y seconds]
    a = sys.argv[1:]
    r = run(a[0], a[1], (float(a[2]), float(a[3]), float(a[4])) if len(a) == 5 else None)
    print(r["report"]["summary"], r["tracking"], r["warnings"], sep="\n")
    for f in r["findings"]:
        print(f["rep"], f["criterion"], f["result"], f["value"], f["time"])
