"""FastAPI API and same-origin production frontend."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime, timezone
import json
import base64
import secrets
import logging
import os
import shutil
import threading
import uuid
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

ROOT=Path(__file__).resolve().parent.parent
load_dotenv(ROOT/".env")
os.environ["LANGSMITH_TRACING"]="false"
os.environ["LANGCHAIN_TRACING_V2"]="false"
from .pipeline import ProcessingError, ai_enabled, converter_available, run_workflow
from .rules import RULES

DATA=Path(os.getenv("ISOFLOW_DATA_DIR",str(ROOT/".isoflow-data"))).resolve()
DATA.mkdir(parents=True,exist_ok=True,mode=0o700)
MAX_BYTES=30*1024*1024
POOL=ThreadPoolExecutor(max_workers=1)
SLOTS=threading.BoundedSemaphore(10)
LOCK=threading.Lock()
app=FastAPI(title="IsoFlow API",version="2.0.0")

@app.middleware("http")
async def access_and_limits(request:Request, call_next):
    # Optional single-workspace protection for HTTPS deployments.
    password=os.getenv("ISOFLOW_ACCESS_PASSWORD","")
    if password:
        expected="Basic "+base64.b64encode(("isoflow:"+password).encode()).decode()
        if not secrets.compare_digest(request.headers.get("authorization","").encode(),expected.encode()):
            return JSONResponse({"detail":"Authentication required"},status_code=401,headers={"WWW-Authenticate":'Basic realm="IsoFlow"'})
    if request.method=="POST" and request.url.path=="/api/projects":
        length=request.headers.get("content-length")
        if length is None:
            return JSONResponse({"detail":"Content-Length required"},status_code=411)
        if not length.isdigit() or int(length)>MAX_BYTES+1024*1024:
            return JSONResponse({"detail":"Maximum drawing size is 30 MB."},status_code=413)
    response=await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"]="private, no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    return response


def job_dir(id):
    try:
        if str(uuid.UUID(id)) != id: raise ValueError()
    except ValueError: raise HTTPException(404,"Project not found")
    path=DATA/id
    if not (path/"job.json").is_file(): raise HTTPException(404,"Project not found")
    return path

def save(folder, job):
    tmp=folder/"job.tmp"
    tmp.write_text(json.dumps(job,ensure_ascii=False),encoding="utf-8")
    tmp.replace(folder/"job.json")

def read(folder):
    return json.loads((folder/"job.json").read_text(encoding="utf-8"))

def worker(folder, source):
    def update(progress,message,report=None):
        with LOCK:
            job=read(folder);job.update(progress=progress,message=message)
            if report is not None: job.update(status="Ready for review",report=report)
            save(folder,job)
    try:
        run_workflow(source,folder,update)
    except Exception as exc:
        if not isinstance(exc,ProcessingError): logging.exception("IsoFlow job failed")
        with LOCK:
            job=read(folder)
            job.update(status="Failed",message=str(exc) if isinstance(exc,ProcessingError) else "Processing failed. Check server logs or try another drawing.")
            save(folder,job)
    finally:
        SLOTS.release()

# Single-process deployment; interrupted jobs must be retried explicitly.
for folder in DATA.iterdir():
    if (folder/"job.json").is_file():
        try:
            job=read(folder)
            if job["status"]=="Processing":
                job.update(status="Failed",message="Server restarted during processing. Upload again.")
                save(folder,job)
        except (OSError,ValueError,KeyError): logging.warning("Unrecoverable stored job")

@app.get("/api/health")
def health():
    return {"status":"ok","gemini_configured":ai_enabled(),"dwg_converter":converter_available(),"ocr":bool(shutil.which("tesseract")),"max_upload_mb":30}

@app.get("/api/rules")
def rules():
    return RULES

@app.post("/api/projects",status_code=202)
async def create_project(name:str=Form(...),file:UploadFile=File(...)):
    name=name.strip()
    filename=(file.filename or "").replace("\\","/").rsplit("/",1)[-1]
    ext=Path(filename).suffix.lower()
    if not name or len(name)>100 or len(filename)>255: raise HTTPException(400,"Enter a valid project name and filename.")
    if ext not in {".pdf",".dwg"}: raise HTTPException(415,"Choose a PDF or DWG file.")
    if not SLOTS.acquire(blocking=False): raise HTTPException(429,"Processing queue is full. Try again shortly.")
    id=str(uuid.uuid4());folder=DATA/id
    try:
        folder.mkdir(mode=0o700)
        source=folder/("input"+ext)
        size=0
        with source.open("wb") as dest:
            while block:=await file.read(1024*1024):
                size+=len(block)
                if size>MAX_BYTES: raise HTTPException(413,"Maximum file size is 30 MB.")
                dest.write(block)
        with source.open("rb") as f: header=f.read(8)
        if ext==".pdf" and not header.startswith(b"%PDF-"): raise HTTPException(400,"Invalid PDF signature.")
        if ext==".dwg" and not (header.startswith(b"AC10") and header[4:6].isdigit()): raise HTTPException(400,"Invalid DWG signature.")
        if ext==".dwg" and not converter_available(): raise HTTPException(422,"DWG conversion is not configured on this server. Export page 1 as PDF and upload that instead.")
        job={"id":id,"name":name,"file":filename,"size":size,"date":datetime.now(timezone.utc).date().isoformat(),"status":"Processing","progress":0,"message":"Queued for processing."}
        save(folder,job)
        POOL.submit(worker,folder,source)
        return job
    except Exception:
        shutil.rmtree(folder,ignore_errors=True)
        SLOTS.release()
        raise
    finally:
        await file.close()

@app.get("/api/projects/{id}")
def get_project(id:str):
    return read(job_dir(id))

@app.get("/api/projects/{id}/files/{kind}")
def get_file(id:str,kind:str,download:bool=False):
    if kind not in {"raw.pdf","raw.png","output.pdf","output.png"}: raise HTTPException(404,"File not found")
    folder=job_dir(id)
    if read(folder)["status"]!="Ready for review" or not (folder/kind).is_file(): raise HTTPException(409,"File not ready")
    return FileResponse(folder/kind,media_type="application/pdf" if kind.endswith(".pdf") else "image/png",
        filename="IsoFlow-review-draft.pdf" if download and kind=="output.pdf" else None,
        headers={"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"})

@app.delete("/api/projects/{id}",status_code=204)
def delete_project(id:str):
    folder=job_dir(id)
    with LOCK:
        if read(folder)["status"]=="Processing": raise HTTPException(409,"Wait for processing to finish.")
        shutil.rmtree(folder)

if (ROOT/"dist").is_dir():
    app.mount("/",StaticFiles(directory=ROOT/"dist",html=True),name="frontend")
