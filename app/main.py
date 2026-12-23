import json, shutil, threading, traceback, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from . import pipeline, skill, video

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "jobs"
app = FastAPI(title="SquatCheck")
pool = ThreadPoolExecutor(max_workers=1)
state, lock = {}, threading.Lock()


def set_state(job, **kw):
    with lock:
        state.setdefault(job, {}).update(kw)


def work(job, src, click):
    try:
        result = pipeline.run(src, JOBS / job, click, lambda s, p: set_state(job, stage=s, percent=p))
        set_state(job, status="done", result=result)
    except video.VideoError as e:
        set_state(job, status="failed", error=str(e))
    except Exception:
        traceback.print_exc()
        set_state(job, status="failed", error="Analysis failed unexpectedly. The server log has details.")


@app.get("/")
def index():
    return FileResponse(ROOT / "app/static/index.html")


@app.post("/api/jobs")
def create(file: UploadFile = File(...), bar_x: float | None = Form(None), bar_y: float | None = Form(None),
           bar_t: float = Form(0)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in video.EXTENSIONS:
        raise HTTPException(400, "Unsupported format. Use MP4, MOV or WebM.")
    job = uuid.uuid4().hex
    (JOBS / job).mkdir(parents=True)
    src = JOBS / job / f"upload{ext}"
    size = 0
    with src.open("wb") as out:
        while chunk := file.file.read(1 << 20):
            size += len(chunk)
            if size > video.MAX_MB * 1024 * 1024:
                out.close()
                shutil.rmtree(JOBS / job)
                raise HTTPException(413, f"File is larger than {video.MAX_MB} MB.")
            out.write(chunk)
    click = (bar_x, bar_y, max(0.0, bar_t)) if bar_x is not None and bar_y is not None and 0 <= bar_x <= 1 and 0 <= bar_y <= 1 else None
    set_state(job, status="running", stage="Queued", percent=0)
    pool.submit(work, job, src, click)
    return {"id": job}


@app.get("/api/jobs/{job}")
def status(job: str):
    if job not in state:
        raise HTTPException(404, "Unknown job (jobs are lost when the server restarts).")
    return state[job]


@app.get("/api/jobs/{job}/video")
def annotated(job: str):
    if state.get(job, {}).get("status") != "done":
        raise HTTPException(404, "Not ready")
    return FileResponse(JOBS / job / "annotated.mp4", media_type="video/mp4")


@app.get("/api/skill")
def show_skill():
    return skill.load()
