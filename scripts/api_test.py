"""HTTP end-to-end tests; optional private sample directory."""
import os
import time
from pathlib import Path
import httpx
import fitz

base=os.getenv("ISOFLOW_TEST_URL","http://127.0.0.1:8000")
client=httpx.Client(base_url=base,timeout=30,trust_env=False)
assert client.get("/api/health").json()["status"]=="ok"
assert len(client.get("/api/rules").json())>=6
assert client.post("/api/projects",data={"name":"bad"},files={"file":("bad.txt",b"x")}).status_code==415
assert client.post("/api/projects",data={"name":"bad"},files={"file":("bad.pdf",b"no")}).status_code==400
assert client.post("/api/projects",data={"name":"bad"},files={"file":("bad.dwg",b"fake")}).status_code==400
assert client.get("/api/projects/not-an-id").status_code==404
assert client.post("/api/projects",data={"name":"dwg"},files={"file":("file.dwg",b"AC1032hello")}).status_code==422
def process(name,data):
    res=client.post("/api/projects",data={"name":name},files={"file":(name+".pdf",data)})
    assert res.status_code==202,res.text
    id=res.json()["id"]
    for _ in range(300):
        j=client.get("/api/projects/"+id).json()
        if j["status"]!="Processing": return j
        time.sleep(.2)
    raise AssertionError("Job timeout")
def verify(job):
    assert job["status"]=="Ready for review",job
    id=job["id"]
    r=client.get(f"/api/projects/{id}/files/output.pdf")
    assert r.status_code==200,r.text
    with fitz.open(stream=r.content,filetype="pdf") as doc:
        assert len(doc)==1 and "NOT FOR CONSTRUCTION" in doc[0].get_text()
    assert client.get(f"/api/projects/{id}/files/raw.png").status_code==200
    assert client.get(f"/api/projects/{id}/files/input.pdf").status_code==404
    assert client.delete(f"/api/projects/{id}").status_code==204
    assert client.get(f"/api/projects/{id}").status_code==404
bad=process("broken",b"%PDF-1.7\nnot a real PDF")
assert bad["status"]=="Failed",bad
assert client.delete("/api/projects/"+bad["id"]).status_code==204
with fitz.open() as doc:
    p=doc.new_page(width=800,height=500)
    p.insert_text((100,200),"RAW INPUT 123")
    p=doc.new_page(width=800,height=500)
    p.insert_text((100,200),"TARGET MUST NEVER BE COPIED")
    job=process("two-page",doc.tobytes())
    assert job["report"]["source_pages"]==2
    r=client.get(f"/api/projects/{job['id']}/files/output.pdf")
    with fitz.open(stream=r.content,filetype="pdf") as out:
        text=out[0].get_text();assert "RAW INPUT 123" in text and "TARGET MUST NEVER" not in text
    verify(job)
print("PASS: HTTP validation, malformed input, DWG gate, first-page-only output, previews, project deletion")
ref=os.getenv("ISOFLOW_TEST_SAMPLES")
if ref:
    for path in sorted(Path(ref).glob("*.pdf")):
        job=process(path.stem,path.read_bytes())
        print(path.name,job.get("report",{}).get("applied"),flush=True)
        verify(job)
    print("PASS: private sample PDFs")
