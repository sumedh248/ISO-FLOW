"""Offline Gemini contract and example retrieval tests (no real API calls)."""
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
import fitz
import httpx
from backend.pipeline import ai_proposals,analyze,extract_source,run_workflow
from backend.references import retrieve

with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    raw=folder/"input.pdf"
    with fitz.open() as doc:
        p=doc.new_page(width=800,height=500)
        p.insert_text((100,200),"SOURCE DRAWING 123")
        p=doc.new_page(width=800,height=500)
        p.insert_text((100,200),"REFERENCE TARGET")
        doc.save(raw)
    extract_source(raw,folder)
    facts=analyze(folder)
    with patch.dict(os.environ,{"GEMINI_API_KEY":"mock-key","ISOFLOW_ALLOW_CLOUD_AI":"1","ISOFLOW_ALLOW_CLOUD_REFERENCES":"0","GEMINI_MODEL":"gemini-2.5-flash"}):
        reply=[{"rule_id":"geometry","action":"MODIFY","evidence":"test","reason":"Review only"},{"rule_id":"unknown","action":"DELETE","evidence":"bad","reason":"bad"}]
        response=httpx.Response(200,json={"candidates":[{"content":{"parts":[{"text":json.dumps(reply)}]}}]},request=httpx.Request("POST","https://example.invalid"))
        with patch("backend.pipeline.httpx.post",return_value=response) as call:
            proposals,note=ai_proposals(folder,facts)
            assert len(proposals)==1 and proposals[0]["action"]=="MODIFY"
            assert call.call_args.kwargs["headers"]["x-goog-api-key"]=="mock-key"
            assert "mock-key" not in call.call_args.args[0]
        with patch("backend.pipeline.httpx.post",side_effect=httpx.ConnectError("offline")):
            proposals,note=ai_proposals(folder,facts)
            assert not proposals and "unavailable" in note
    with patch.dict(os.environ,{"ISOFLOW_REFERENCE_DIR":tmp}):
        assert not retrieve(folder/"raw.pdf")
    # AI suggestions cannot directly change source text or geometry.
    updates=[]
    with patch("backend.pipeline.ai_proposals",return_value=([{"action":"REMOVE","rule_id":"geometry","evidence":"whole drawing","reason":"unsafe"}],"mocked")):
        run_workflow(raw,folder,lambda n,m,report=None:updates.append((n,m,report)))
    assert updates[-1][0]==6
    with fitz.open(folder/"output.pdf") as doc:
        assert "SOURCE DRAWING 123" in doc[0].get_text()
        assert "REFERENCE TARGET" not in doc[0].get_text()
print("PASS: Gemini response filtering, offline fallback, exact example exclusion, AI proposals cannot modify drawing")
