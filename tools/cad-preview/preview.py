"""Local CADWorx proxy linework diagnostic only. No construction output."""
from pathlib import Path
import sys, math
from collections import Counter
import ezdxf, fitz, numpy as np
from ezdxf.proxygraphic import ProxyGraphic

def project(source,doc):
    model=ezdxf.readfile(source).modelspace()
    paths=[]
    counts=Counter()
    for entity in model:
        if entity.has_xdata('CPD1'):
            counts['records']+=1
        if not entity.proxy_graphic:
            continue
        blob=entity.proxy_graphic
        counts['objects']+=1
        for pos,size,kind in ProxyGraphic(blob).info():
            if kind not in ('POLYLINE','POLYGON'):
                continue
            data=blob[pos+8:pos+size]
            n=int.from_bytes(data[:4],'little')
            if n<2 or len(data)<4+24*n:
                continue
            v=np.frombuffer(data,dtype='<f8',count=n*3,offset=4).reshape(n,3)
            if np.isfinite(v).all():
                paths.append(v)
    if not paths: raise ValueError('No supported CADWorx proxy linework')
    page=doc.new_page(width=842,height=595)
    page.insert_text((35,40),source.stem+'   /   CADWorx geometry preview',fontsize=18)
    page.insert_text((35,63),'PARTIAL LINEWORK ONLY    |    NOT FOR CONSTRUCTION',color=(.75,.14,.06),fontsize=11)
    matrix=np.array([[math.sqrt(3)/2,.5],[-math.sqrt(3)/2,.5],[0,-1.]])
    projected=[v@matrix for v in paths]
    pts=np.vstack(projected)
    center=(pts.min(0)+pts.max(0))/2
    scale=min(np.array([740,420])/np.maximum(np.ptp(pts,axis=0),1e-8))
    shape=page.new_shape()
    for v in projected:
        shape.draw_polyline(((v-center)*scale+[421,303]).tolist())
    shape.finish(color=(.04,.23,.37),width=.6)
    shape.commit()
    page.insert_text((35,554),f"{counts['objects']} proxy objects    /    {len(paths)} line paths    /    {counts['records']} CPD1 records",fontsize=10)
    page.insert_text((35,573),'Only proxy polylines and polygons are shown. Curves, solids, dimensions, annotations and material tables are excluded.',fontsize=10)
    print(source,counts,len(paths))

if __name__=='__main__':
    if len(sys.argv)<3: raise SystemExit('python preview.py OUTPUT.pdf INPUT.dxf [INPUT.dxf ...]')
    target=Path(sys.argv[1])
    if target.exists() or target.suffix.lower()!='.pdf': raise SystemExit('Choose a new PDF filename')
    with fitz.open() as doc:
        for name in sys.argv[2:]:project(Path(name),doc)
        doc.save(target,deflate=True,garbage=4)
