"""Validate an upload and normalise it (upright, <=960 px long side, <=30 fps, H.264)."""
import json, subprocess

MAX_SECONDS, MAX_MB, MIN_SHORT_SIDE, MIN_FPS = 90, 200, 360, 15
EXTENSIONS = {".mp4", ".mov", ".webm"}


class VideoError(Exception):
    """A message that is safe to show to the user."""


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-select_streams", "v:0",
                          "-show_entries", "stream=width,height,avg_frame_rate:format=duration", "-of", "json", path],
                         capture_output=True, text=True, timeout=60)
    try:
        d = json.loads(out.stdout)
        s = d["streams"][0]
        num, den = s["avg_frame_rate"].split("/")
        return {"w": s["width"], "h": s["height"], "fps": float(num) / float(den), "seconds": float(d["format"]["duration"])}
    except Exception:
        raise VideoError("This file could not be read as a video. Upload an MP4, MOV or WebM.")


def validate(path):
    info = probe(path)
    if info["seconds"] > MAX_SECONDS:
        raise VideoError(f"Video is {info['seconds']:.0f}s. The limit is {MAX_SECONDS}s: trim it to one set.")
    if min(info["w"], info["h"]) < MIN_SHORT_SIDE:
        raise VideoError(f"Resolution too low. The shorter side must be at least {MIN_SHORT_SIDE}px.")
    if info["fps"] < MIN_FPS:
        raise VideoError(f"Frame rate too low. At least {MIN_FPS} fps is needed.")
    return info


def normalise(src, dst):
    info = validate(src)
    fps = min(30.0, info["fps"])
    vf = f"fps={fps},scale='if(gt(iw,ih),min(960,iw),-2)':'if(gt(iw,ih),-2,min(960,ih))'"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-protocol_whitelist", "file", "-i", src, "-an", "-vf", vf,
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", dst],
                       capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise VideoError("The video could not be decoded.")
    return fps
