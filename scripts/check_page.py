"""Three helpers for the page.

    python scripts/check_page.py --sum                         the checksum of the image library the page loads
    python scripts/check_page.py --try "51.5725, -0.4434" 5    write docs/index.html so that it checks this square as soon as it opens
    python scripts/check_page.py --same 48-05 62-02 Sizewell   write docs/index.html so that it compares itself with the Python tool at these sites

``--same`` runs the Python tool over the internet, keeps every piece of image it reads, and gives the same pieces to the page's own code. Open
the page: it lists for each site whether the answer, words, warnings, seasons, dates and pictures are the same. A site is an id from
``data/test_sites.geojson`` or the start of a name in ``scripts/examples.json``. Run ``make_map.py`` again afterwards to put the page back.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

COMPARE = """
const bytesOf=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));let kept={};
const search0=search,read0=read;
// over the internet, as a visitor's browser does it: the list of images, and one piece each of four files
async function live(){const k=KEPT[0],c=k.ll[0][0][0],now=new Date().toISOString().slice(0,10),mine=await search0(c[0],c[1],FIRST+'-04-01',now,80),ids=new Set(k.found.map(v=>v.id));let same=0,n=0;
await Promise.all(FILES.map(async name=>{const key=Object.keys(k.reads).find(q=>q.split('|')[1]===name),[id,,x0,y0,x1,y1,m]=key.split('|'),im=mine.find(v=>v.id===id),r=k.reads[key];if(!im)return;const got=await read0(im,name,[x0,y0,x1,y1].map(Number),+m),a=bytesOf(r.data),v=r.type==='uint8'?a:new Uint16Array(a.buffer),s=v.length/r.bands;n++;
if([...Array(r.bands).keys()].every(b=>got[b].length===s&&got[b].every((q,i)=>q===v[b*s+i])))same++}));
return`over the internet the page listed ${mine.length} images, ${mine.filter(v=>ids.has(v.id)).length} of them among the tool's ${ids.size}, and ${same} of ${n} pieces of files it read hold the same numbers`}
search=async()=>kept.found.map(v=>({...v}));
read=async(im,name,b,m)=>{const r=kept.reads[[im.id,name,...b,m].join('|')];if(!r)throw new Error('the page read something the tool did not: '+[im.id,name,...b,m].join('|'));
const a=bytesOf(r.data),v=r.type==='uint8'?a:new Uint16Array(a.buffer),n=v.length/r.bands;return Array.from({length:r.bands},(_,i)=>v.slice(i*n,(i+1)*n))};
const plain=o=>{const q=o.loss||{};return{answer:o.answer,says:o.says,warnings:o.warnings,seasons:o.seasons,loss:{...q},pictures:(o.pictures||[]).map(p=>p.date),pixels:o.site.pixels}};
const flatten=(o,p='')=>o&&typeof o==='object'?Object.keys(o).sort().flatMap(k=>flatten(o[k],p+'.'+k)):[p+'='+o];
(async()=>{let t='<h2>The page beside the Python tool</h2>';for(const k of KEPT){kept=k;let words;try{const a=flatten(plain(await check(k.ll,k.applied,()=>{}))),b=flatten(k.want),off=[...a.filter(v=>!b.includes(v)).map(v=>'page '+v),...b.filter(v=>!a.includes(v)).map(v=>'tool '+v)];
words=off.length?'DIFFERENT: '+off.join('; '):`the same in all ${b.length} values. ${k.want.says}`}catch(e){words='FAILED: '+e.message}t+=`<p><b>${esc(k.name)}</b>: ${esc(words)}</p>`}
try{t+=`<p>${esc(KEPT[0].name)}, ${esc(await live())}</p>`}catch(e){t+='<p>FAILED over the internet: '+esc(e.message)+'</p>'}
const d=document.createElement('div');d.style='position:absolute;left:0;top:0;width:100%;min-height:100%;background:#fff;z-index:9999;padding:20px;font-size:14px';d.innerHTML=t;document.body.append(d);window.scrollTo(0,0)})();
"""


APPLIED = "2024-06-01"
"""A made-up application date, so that the words about before and after are compared too."""


def keep(name: str) -> dict:
    """The tool's answer at one site, with every piece of image it read."""
    import numpy as np
    from shapely.geometry import mapping
    from site_clearance import images, outline, tool

    sites = {f["properties"]["site"]: json.dumps(f["geometry"]) for f in json.loads((ROOT / "data/test_sites.geojson").read_text())["features"]}
    known = next((p for p in json.loads((ROOT / "scripts/examples.json").read_text()) if p["name"].startswith(name)), None)
    where, size = (sites[name], None) if name in sites else (known["site"], known.get("hectares"))
    out = {"name": name, "applied": APPLIED, "found": [], "reads": {}}

    # images.py with a memory
    def search(*a):
        out["found"] = images.search(*a)
        return out["found"]

    def read(im, file, bounds, metres, bands=1):
        a = images.read(im, file, bounds, metres, bands)
        b = np.atleast_3d(a) if a.ndim == 3 else a[None]
        key = "|".join(str(v) for v in (im["id"], file, *(round(v) for v in bounds), metres))
        out["reads"][key] = {"type": str(a.dtype), "bands": b.shape[0], "data": base64.b64encode(b.astype(a.dtype).tobytes()).decode()}
        return a

    source = SimpleNamespace(search=search, read=read, greenness=lambda im, b, clear: images.greenness(im, b, clear, reader=read),
                             clear_view=lambda im, b: np.isin(read(im, "scl", b, 20), images.CLEAR).repeat(2, 0).repeat(2, 1))
    o = tool.check(where, size, APPLIED, source=source, pictures=True)
    g = mapping(outline.read(where, size)[0])
    out["ll"] = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    out["want"] = {"answer": o["answer"], "says": o["says"], "warnings": o["warnings"], "seasons": o.get("seasons"), "loss": o.get("loss") or {}, "pictures": [p["date"] for p in o.get("pictures", [])],
                   "pixels": o["site"].get("pixels")}
    for v in out["want"]["loss"].get("steps", []):
        for k in ("against_30_january_2020", "against_the_application"):  # the page says these in words only
            v.pop(k, None)
    print(f"{name}: {len(out['reads'])} pieces of image, {o['answer']}", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sum", action="store_true")
    ap.add_argument("--try", dest="site", nargs=2)
    ap.add_argument("--same", nargs="+")
    ap.add_argument("--files", nargs="*", default=[], help="with --same: files to read over the internet as well, from scl, red, nir and visual")
    a = ap.parse_args()
    if a.sum:
        from make_map import GEOTIFF

        r = requests.get(GEOTIFF, timeout=60)
        r.raise_for_status()
        print("sha384-" + base64.b64encode(hashlib.sha384(r.content).digest()).decode())
    more = None
    if a.site:
        from shapely.geometry import mapping
        from site_clearance import outline

        g, _ = outline.read(a.site[0], float(a.site[1]))
        more = f"\nput({json.dumps([mapping(g)['coordinates']])});go();window.scrollTo(0,0);\n"
    if a.same:
        with ThreadPoolExecutor(3) as pool:
            kept = list(pool.map(keep, a.same))
        more = f"\nconst KEPT={json.dumps(kept)},FILES={json.dumps(a.files)};{COMPARE}"
    if more:
        p = ROOT / "docs/index.html"
        t = p.read_text()
        end = t.rindex("</script></body>")
        p.write_text(t[:end] + more + t[end:])
        print("docs/index.html now does that when it opens")


if __name__ == "__main__":
    main()
