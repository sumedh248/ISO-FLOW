"""Private, optional example-pair retrieval. No model training or output copying."""
import hashlib
import math
import os
from pathlib import Path
import base64
import fitz

def features(page):
    scale=min(1,720/max(page.rect.width,page.rect.height))
    pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
    return (hashlib.sha256(pix.samples).hexdigest(),len(page.get_drawings()),len(page.get_text()),page.rect.width/page.rect.height)

def retrieve(raw, limit=2):
    root=os.getenv("ISOFLOW_REFERENCE_DIR")
    if not root or not Path(root).is_dir():
        return []
    with fitz.open(raw) as src:
        digest,paths,chars,aspect=features(src[0])
    ranked=[]
    for path in sorted(Path(root).glob("*.pdf"))[:100]:
        try:
            with fitz.open(path) as doc:
                if doc.needs_pass or len(doc)<2: continue
                d,p,c,a=features(doc[0])
                # Do not retrieve the exact input's paired target as a shortcut.
                if d==digest: continue
                score=abs(math.log1p(p)-math.log1p(paths))+0.3*abs(math.log1p(c)-math.log1p(chars))+abs(a-aspect)
                ranked.append((score,path))
        except (OSError,RuntimeError,ValueError): continue
    return [path for _,path in sorted(ranked,key=lambda x:x[0])[:limit]]

def example_parts(paths):
    parts=[]
    for i,path in enumerate(paths,1):
        with fitz.open(path) as doc:
            for page_no,label in [(0,"raw"),(1,"engineer-edited")]:
                p=doc[page_no]
                scale=min(1.5,1300/max(p.rect.width,p.rect.height))
                data=base64.b64encode(p.get_pixmap(matrix=fitz.Matrix(scale,scale)).tobytes("png")).decode()
                parts.extend([{"text":f"Reference pair {i}, {label}; use only as a presentation example, never copy values."},{"inline_data":{"mime_type":"image/png","data":data}}])
    return parts
