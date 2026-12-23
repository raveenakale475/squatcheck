# Evidence

## Common sample: NOT RUN
https://youtube.com/shorts/TRvg083BrXY (link from the assignment PDF). YouTube was blocked in the build environment.
README "Common sample run" gives the command. Substitutes below.

## Clips (`scripts/fetch_samples.sh` downloads all six)
| Name | Source | Why |
|---|---|---|
| clean | github.com/rohanx01/Squat-Analysis-Model `squat.mp4` | unobstructed side view, bare bar |
| side_a | github.com/NeythonLecStreitz/BarbellTrackingCode `test_squat.mov` | side view, feet leave frame |
| side_b | same repo `neython_test_squat.MOV` | rack and plate hide the body |
| rear | github.com/Pradnya1208/Squats-angle-detection-using-OpenCV-and-mediapipe_v1 | unsuitable: rear-angled |
| front | github.com/RanGlad12/ATG.AI `IMG_0441.mov` | unsuitable: front squat, angled, low camera |
| plates | github.com/DaveBergstein/BarTrace `2020_01_05_5_Trim.mp4` | plate tracking only; it is a clean and jerk, not a squat set |

## Results
| Clip | Reps found / counted by eye | Outcome |
|---|---|---|
| clean | 2 / 2 | 8 meets, 2 does not meet (depth), 4 cannot assess (bar) |
| side_a | 2 / 4 | all cannot assess |
| side_b | 2 / 3 | all cannot assess (view) |
| rear | 5 / 5 | all cannot assess (view) |
| front | 4 / 4 | all cannot assess (view) |
| plates | 1 / not a squat set | 1 does not meet (back angle) on a front squat: the low-bar standard does not apply |

## What was checked by eye
- **Landmarks:** on `clean`, ear, shoulder, hip, knee, ankle and foot points sit on the lifter at standing and bottom.
  Not measured against labelled ground truth.
- **Depth on clean:** the hip looks level with or slightly above the knee. Rep 2 (-0.12) is on the threshold: treat as borderline.
- **Plate tracking:** sampled tracked frames on side_a, side_b and plates sit on the plate (`plate_tracking_check.jpg`).
  Coverage is partial (side_a 33%, side_b 52%, plates 21% of all frames), so no bar verdict was produced.
  The bare-bar clip is rejected by the tracker, so it has no row.
- **Source grounding:** all 13 anchor phrases were found in the supplied text (`scripts/check_anchors.py`).
  Page numbers were mapped from the assignment PDF (`skill/pages.json`).
- **Feedback:** template wording is the skill's `cue`. Live model wording not tested; its validator is tested with a stand-in.
- **Web:** one upload through the page in headless Chromium: findings shown, video loaded, no script errors.
  Video playback and seeking were not visually confirmed, and the manual plate click was not tested in a browser.
- **Manual click on the command line:** not re-tested with a real plate after the final tracker change.

## Automated tests
13 passing, on synthetic data: depth bands, view and framing guards, skill edit changes a verdict,
plate tracked / blank clip not, bar metrics, agent validator, bad upload.
They check logic, not accuracy on real people.
