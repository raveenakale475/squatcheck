# Build note

## Architecture
upload -> ffmpeg normalise -> MediaPipe pose -> plate tracker -> rep detection -> measurements
-> rules from the skill (verdicts) -> agent (wording) -> annotated video + JSON -> web page

## Choices
| Choice | Why | Cost of the choice |
|---|---|---|
| MediaPipe BlazePose "full" | CPU only, ships in pip, has heel and toe points | Guesses hidden joints with high confidence |
| Verdicts in code, driven by YAML | Repeatable, testable, inspectable | New measurement types need code |
| LLM only words the result | It cannot invent a verdict; numbers it writes are checked against the evidence | Less "intelligent"; the check does not catch wrong claims without numbers |
| Plate = verified circle per frame | A missing track is better than a drifting one | Bare bars are not tracked |
| FastAPI + one HTML page | Smallest complete product | In-memory job list, one worker, no accounts |

## Numbers that are NOT from the reference
Every verdict band in `criteria.yaml` is an engineering choice. So are: side-view limit 0.35, limb-length
ranges, plate rim thresholds 0.55/0.65, rep limits (knee < 115, standing > 150 deg), landmark visibility 0.5.
**Several were tuned on the handful of clips used to test**, so those clips are not an independent evaluation.

## Time
About 1 hour of AI agent working time in one session (2026-12-22, about 17:20 to 18:20 IST).
Plus about 15 min on 2026-12-23 for page mapping and the demo video.
Add your own review, sample-run and submission time: ______

## Cost
- Build: agent token usage was not measured. Fill in from your plan or usage page.
- Per video without a key: no API cost. Observed processing: about 20-60 s for 17-60 s clips on 2 CPU cores.
- Per video with the agent: **estimate, not measured**: about 40-80k input and 2-4k output tokens for 2-5 reps.
  At an assumed $2 / $10 per million tokens (third-party figure for Sonnet 5.5; no price for 5.6 was confirmed)
  that is roughly $0.10-0.20. Check current pricing.

## Known limitations
1. Common sample not run.
2. Page citations give the first page where each anchor phrase occurs, not every page that discusses it.
3. Hidden or out-of-frame joints: on two partly hidden clips reps were missed (2 of 4, 2 of 3).
4. Bar verdicts have never been produced from a real back squat clip; only from synthetic data.
5. Front squats and high-bar squats are not detected as such; they are judged against the low-bar standard.
6. A split stance is excluded from reps by a simple ankle-separation check, tested on one clip.
7. Mirrors or other people can capture the pose tracker.
8. Depth uses joint centres, not hip crease and patella; near-parallel reps are uncertain.
   The bare-bar clip's "does not meet" at -0.12 sits right on the threshold.
9. Head pitch is a weak stand-in for eye gaze.
10. Barbell tracking is fragile: re-encoding the same clip flipped two tracks from accepted to rejected.
11. No authentication, rate limiting, upload cleanup or persistence. Do not expose publicly as it is.

## What I would do next
Label 20-30 side-view squats (bottom frame, hip crease, knee top, plate centre), measure error per metric,
and set the tolerances from that instead of judgement. Then a trained plate/bar-end detector.
