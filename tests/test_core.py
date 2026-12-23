import json, shutil
from types import SimpleNamespace as NS
import cv2, numpy as np, pytest
from app import agent, analysis, barbell, skill, video

SKILL = skill.load()
DEPTH = next(c for c in SKILL["criteria"] if c["id"] == "depth")


def lifter(T=90, depth=0.1, size=(600, 800)):
    """Synthetic side-view stick figure doing one squat; `depth` = hip below knee in thigh lengths at the bottom."""
    k = np.sin(np.linspace(0, np.pi, T)) ** 2
    ankle = np.tile([300.0, 700.0], (T, 1))
    knee = ankle + np.c_[60 * k, -np.sqrt(150**2 - (60 * k) ** 2)]
    a = k * (np.pi / 2 + np.arcsin(depth))           # thigh angle from vertical
    hip = knee + 150 * np.c_[-np.sin(a), -np.cos(a)]
    lean = np.radians(45) * k
    sh = hip + 180 * np.c_[np.sin(lean), -np.cos(lean)]
    pts = {"ankle": ankle, "knee": knee, "hip": hip, "shoulder": sh, "ear": sh + [10, -60], "nose": sh + [40, -50],
           "heel": ankle + [-20, 20], "toe": ankle + [60, 20]}
    lm = {n: np.c_[p, np.ones(T)] for n, p in pts.items()}
    lm.update(_size=size, _width_ratio=0.1)
    return lm


def run(lm, sk=SKILL):
    bar = np.full((len(lm["hip"]), 3), np.nan)
    reps = analysis.detect_reps(lm, 30)
    return reps, analysis.assess(lm, bar, reps, 30, sk)[0]


def result(findings, cid):
    return next(f["result"] for f in findings if f["criterion"] == cid)


@pytest.mark.parametrize("depth,expected", [(0.1, "meets"), (-0.3, "does_not_meet"), (-0.05, "cannot_assess")])
def test_depth_verdicts(depth, expected):
    reps, findings = run(lifter(depth=depth))
    assert len(reps) == 1
    assert result(findings, "depth") == expected


def test_no_bar_means_cannot_assess():
    _, findings = run(lifter())
    assert result(findings, "bar_path") == "cannot_assess"


def test_bad_view_judges_nothing():
    lm = lifter()
    lm["_width_ratio"] = 0.6
    assert {f["result"] for f in run(lm)[1]} == {"cannot_assess"}


def test_feet_out_of_frame_judges_nothing():
    assert {f["result"] for f in run(lifter(size=(600, 710)))[1]} == {"cannot_assess"}


def test_editing_the_skill_changes_the_verdict(tmp_path):
    shutil.copytree(skill.SKILL_DIR, tmp_path / "s")
    f = tmp_path / "s/criteria.yaml"
    f.write_text(f.read_text().replace("meets: [0.02, 9]", "meets: [0.2, 9]"))
    assert result(run(lifter(), skill.load(tmp_path / "s"))[1], "depth") == "cannot_assess"


def test_plate_is_tracked_and_bare_clip_is_not(tmp_path):
    for name, draw in (("plate", True), ("bare", False)):
        path = str(tmp_path / f"{name}.mp4")
        out = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 30, (600, 800))
        sh, hip = np.zeros((60, 3)), np.zeros((60, 3))
        for i in range(60):
            y = 250 + int(150 * np.sin(np.pi * i / 59))
            img = np.full((800, 600, 3), 200, np.uint8)
            if draw:
                cv2.circle(img, (300, y), 70, (20, 20, 20), -1)
            out.write(img)
            sh[i], hip[i] = (300, y + 10, 1), (300, y + 190, 1)
        out.release()
        bar, _ = barbell.track(path, sh, hip)
        if draw:
            assert np.mean(~np.isnan(bar[:, 0])) > 0.9
            assert np.nanmax(np.abs(bar[:, 0] - 300)) < 4
        else:
            assert np.isnan(bar).all()


def client(report):
    block = NS(type="tool_use", name="submit_report", id="t1", input=report)
    return NS(messages=NS(create=lambda **kw: NS(content=[block])))


def test_agent_output_accepted_when_grounded():
    _, findings = run(lifter(depth=-0.3))
    r = agent.run(findings, 1, SKILL, client({"summary": "Sit lower.", "feedback": {"1:depth": DEPTH["cue"]}}))
    assert r["mode"].startswith("agent")


@pytest.mark.parametrize("bad", [
    {"summary": "Keep your knees at 73 degrees.", "feedback": {}},
    {"summary": "Fine.", "feedback": {"1:knees_out": "Push knees out."}},
])
def test_agent_invention_is_rejected(bad):
    _, findings = run(lifter())
    assert agent.run(findings, 1, SKILL, client(bad))["mode"].startswith("template (agent failed")


def test_garbage_upload_rejected(tmp_path):
    p = tmp_path / "x.mp4"
    p.write_text("not a video")
    with pytest.raises(video.VideoError):
        video.validate(str(p))


def test_bar_metrics_when_bar_follows_lifter():
    lm = lifter()
    bar = np.full((90, 3), 40.0)
    bar[:, 0] = (lm["heel"][:, 0] + lm["toe"][:, 0]) / 2   # perfectly vertical over mid-foot
    bar[:, 1] = lm["shoulder"][:, 1]
    findings = analysis.assess(lm, bar, analysis.detect_reps(lm, 30), 30, SKILL)[0]
    assert result(findings, "bar_path") == "meets"
    assert result(findings, "bar_over_midfoot") == "meets"
