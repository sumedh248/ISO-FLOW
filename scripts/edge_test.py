"""Offline regression tests for the analysis and output agents."""
import tempfile,os
from pathlib import Path
from unittest.mock import patch
import httpx, fitz
from backend.pipeline import ai_proposals,run_workflow
with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'ISOFLOW_ALLOW_CLOUD_AI':'0','ISOFLOW_ALLOW_CLOUD_REFERENCES':'0'}):
    root=Path(tmp)
    with fitz.open() as doc:
        p=doc.new_page(width=800,height=3000)
        p.insert_text((60,500),'PIPE TEST 987')
        doc.save(root/'input.pdf')
    run_workflow(root/'input.pdf',root,lambda *args,**kwargs:None)
    with fitz.open(root/'output.pdf') as out:
        assert out[0].rect.height==3024 and 'PIPE TEST 987' in out[0].get_text()
    with patch.dict(os.environ,{'ISOFLOW_ALLOW_CLOUD_AI':'1','GEMINI_API_KEY':'mock','GEMINI_MODEL':'mock'}):
        response=httpx.Response(200,json={'candidates':[{'content':{'parts':[None]}}]},request=httpx.Request('POST','https://example.invalid'))
        with patch('backend.pipeline.httpx.post',return_value=response):
            proposals,note=ai_proposals(root,{})
            assert not proposals and 'unavailable' in note
print('PASS: maximum page height and malformed Gemini content')
