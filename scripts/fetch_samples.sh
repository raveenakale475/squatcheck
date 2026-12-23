#!/usr/bin/env bash
# Downloads the public test clips used in docs/EVIDENCE.md into ./samples (not redistributed: check their licences).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p samples
tmp="$(mktemp -d)"
git clone -q --depth 1 https://github.com/NeythonLecStreitz/BarbellTrackingCode "$tmp/a"
git clone -q --depth 1 https://github.com/Pradnya1208/Squats-angle-detection-using-OpenCV-and-mediapipe_v1 "$tmp/b"
git clone -q --depth 1 https://github.com/RanGlad12/ATG.AI "$tmp/c"
git clone -q --depth 1 https://github.com/rohanx01/Squat-Analysis-Model "$tmp/d"
git clone -q --depth 1 https://github.com/DaveBergstein/BarTrace "$tmp/e"
cp "$tmp/d/squat.mp4" samples/clean.mp4
cp "$tmp"/e/data/*/2020_01_05_5_Trim.mp4 samples/plates.mp4
cp "$tmp/a/test_squat.mov" samples/side_a.mov
cp "$tmp/a/neython_test_squat.MOV" samples/side_b.mov
cp "$tmp/b/youTube_video.mp4" samples/rear_oblique.mp4
cp "$tmp/c/IMG_0441.mov" samples/front_squat_oblique.mov
ls -l samples
