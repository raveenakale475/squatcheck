# SquatCheck

Upload a side-view barbell back squat video, get an annotated video and per-rep findings against the supplied reference.

**Read first: `docs/EVIDENCE.md`.** It lists what was verified and what does not work. The common sample video was
**not run** (YouTube was blocked in the build environment).
It is at https://youtube.com/shorts/TRvg083BrXY

## Run it
Needs Python 3.10-3.12 and ffmpeg.

    ./run.sh          # macOS / Linux
    run.bat           # Windows (not tested)

Open http://127.0.0.1:8000. No model download is needed (the pose model ships inside `mediapipe`).

Docker (not tested): `docker build -t squatcheck . && docker run -p 8000:8000 squatcheck`

## Language model (optional)
Set `ANTHROPIC_API_KEY` (and optionally `SQUAT_MODEL`) in your shell to let the agent write the summary and feedback.
Without a key a template writes them and the page says so. The live model path has **not** been exercised.
With a key, measurements and the skill text are sent to Anthropic. Video is never sent.

## Command line
    python -m app.pipeline VIDEO OUTDIR [plate_x plate_y seconds]    # x, y are 0-1 fractions of the frame

## Common sample run (do this before submitting)
Download the video from the assignment's link yourself, then:

    python -m app.pipeline common_sample.mp4 evidence/common_sample

Watch `annotated.mp4`, check landmarks and rep count by eye, and record the outcome in `docs/EVIDENCE.md`.

## Page citations
Mapped from the assignment PDF into `skill/pages.json`. After changing the reference or an anchor, run
`python scripts/map_pages.py Assignment.pdf` (use `--offset 0` for the reference alone).

## Change a rule
Edit `skill/criteria.yaml`; it is re-read on every upload. Example: in `depth`, change `meets: [0.02, 9]` to
`meets: [0.10, 9]` and upload again. A *new kind* of measurement needs code in `app/analysis.py`;
an unknown `metric` is reported as "cannot assess".

## Test
    python -m pytest -q

## Layout
    skill/       SKILL.md (agent instructions), criteria.yaml (rules, sources, tolerances)
    app/         video, pose, barbell, analysis, agent, render, pipeline, main (API), static/index.html
    scripts/     map_pages, check_anchors, fetch_samples
    tests/       synthetic-data tests
    docs/        build note, AI use, evidence, walkthrough
    evidence/    outputs from the clips that were run
