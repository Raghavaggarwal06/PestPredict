"""Self-contained canvas layer viewer. No CDN, basemap, tokens, or external calls."""

import base64
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer
import rasterio
from shapely.geometry import shape

from .geospatial import project, polygons
from .projects import preview_probability, probability_rgb
from .hosting import hosted_mode


def image_uri(array):
    b = BytesIO()
    Image.fromarray(array).save(b, format="PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def map_html(folder, zones_path=None):
    folder = Path(folder)
    meta = json.loads((folder / "prediction.json").read_text())
    preview = Image.open(folder / "original_preview.png").convert("RGB")
    if hosted_mode():
        preview.thumbnail((320, 320), Image.Resampling.NEAREST)
    rgb = np.asarray(preview)
    p = preview_probability(folder, rgb.shape[:2])
    valid = np.isfinite(p)
    mask = np.zeros((*p.shape, 4), np.uint8)
    mask[..., :3] = [229, 78, 59]
    mask[..., 3] = ((p >= meta["threshold"]) & valid).astype("uint8") * 150
    heat = np.dstack([probability_rgb(p), valid.astype("uint8") * 185])
    geometries = []
    if zones_path and Path(zones_path).is_file() and meta["georeferenced"]:
        data = json.loads(Path(zones_path).read_text())
        with rasterio.open(folder / meta["mask"]) as src:
            inverse = ~src.transform
            to_source = Transformer.from_crs(4326, src.crs, always_xy=True).transform
            sx, sy = rgb.shape[1] / src.width, rgb.shape[0] / src.height

            def to_preview(lon, lat):
                x, y = to_source(lon, lat)
                return (inverse.a * x + inverse.b * y + inverse.c) * sx, (
                    inverse.d * x + inverse.e * y + inverse.f
                ) * sy

            for f in data["features"][:1000]:
                geom = project(to_preview, shape(f["geometry"])).simplify(0.35, preserve_topology=True)
                for poly in polygons(geom):
                    geometries.append(
                        {
                            "rings": [list(poly.exterior.coords)] + [list(r.coords) for r in poly.interiors],
                            "id": f["properties"].get("zone_id"),
                            "area": f["properties"].get("area_m2"),
                        }
                    )
    payload = {
        "width": rgb.shape[1],
        "height": rgb.shape[0],
        "rgb": image_uri(rgb),
        "heat": image_uri(heat),
        "mask": image_uri(mask),
        "zones": geometries,
        # Binary float32 avoids a large Python float list and decimal JSON copy.
        # Explicit little-endian is decoded with DataView, preserving softmax values.
        "probabilities": base64.b64encode(np.where(valid, p, -1).astype("<f4").tobytes()).decode(),
        "threshold": meta["threshold"],
    }
    script_data = json.dumps(payload).replace("<", "\\u003c").replace(">", "\\u003e")
    return HTML.replace("__DATA__", script_data)


HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;font:14px system-ui;color:#eaf0ec;background:#112b23}
.tools{padding:12px 16px;display:flex;gap:16px;align-items:center;flex-wrap:wrap;border-bottom:1px solid #365044}
label{cursor:pointer}button{background:#d1eb99;color:#142b22;border:0;border-radius:6px;padding:6px 14px;cursor:pointer;font-weight:600}
canvas{display:block;width:100%;height:455px;cursor:grab;touch-action:none;outline:none}
.status{padding:10px 16px;background:#18372d;color:#d6e3db;min-height:40px;font-size:12px}
input{accent-color:#b8de76}canvas:focus{outline:2px solid #cee9a0;outline-offset:-2px}
</style></head><body>
<div class="tools"><label><input type="checkbox" id="imagery" checked> Imagery</label>
<label><input type="checkbox" id="probability"> Probability</label>
<label><input type="checkbox" id="prediction" checked> Predicted pixels</label>
<label><input type="checkbox" id="zones" checked> Candidate polygons</label>
<button id="reset">Fit image</button><span>Scroll to zoom · drag to pan · click to inspect</span></div>
<canvas id="map" tabindex="0" aria-label="Interactive field layers. Mouse wheel zooms; drag to pan; plus and minus keys zoom; arrow keys pan; 0 resets."></canvas>
<div class="status" id="status" role="status">Unverified predictions. No basemap or external map requests. Keyboard: + / − zoom, arrows pan, 0 fit.</div>
<script>
const D=__DATA__,C=document.getElementById('map'),X=C.getContext('2d'),S=document.getElementById('status');
const PB=Uint8Array.from(atob(D.probabilities),c=>c.charCodeAt(0)),P=new DataView(PB.buffer);
let zoom=1,ox=0,oy=0,drag=false,oldx=0,oldy=0;
const imgs={};let ready=0;
for(const key of ['rgb','heat','mask']){imgs[key]=new Image();imgs[key].onload=()=>{ready++;if(ready===3)fit()};imgs[key].src=D[key]}
function resize(){C.width=Math.round(C.clientWidth*devicePixelRatio);C.height=Math.round(C.clientHeight*devicePixelRatio);fit()}
function fit(){zoom=Math.min(C.width/D.width,C.height/D.height)*.92;ox=(C.width-D.width*zoom)/2;oy=(C.height-D.height*zoom)/2;draw()}
function path(g){const p=new Path2D();for(const ring of g.rings){if(!ring.length)continue;p.moveTo(ring[0][0],ring[0][1]);for(const q of ring.slice(1))p.lineTo(q[0],q[1]);p.closePath()}return p}
function draw(){X.setTransform(1,0,0,1,0,0);X.fillStyle='#112b23';X.fillRect(0,0,C.width,C.height);if(ready<3)return;
 X.setTransform(zoom,0,0,zoom,ox,oy);X.imageSmoothingEnabled=false;
 if(document.getElementById('imagery').checked)X.drawImage(imgs.rgb,0,0);
 if(document.getElementById('probability').checked)X.drawImage(imgs.heat,0,0);
 if(document.getElementById('prediction').checked)X.drawImage(imgs.mask,0,0);
 if(document.getElementById('zones').checked){X.strokeStyle='#e9e28c';X.lineWidth=1.5*devicePixelRatio/zoom;for(const g of D.zones)X.stroke(path(g))}}
function point(e){const r=C.getBoundingClientRect();return [(e.clientX-r.left)*devicePixelRatio,(e.clientY-r.top)*devicePixelRatio]}
function scaleAt(f,x=C.width/2,y=C.height/2){const z=Math.min(100,Math.max(.05,zoom*f));ox=x-(x-ox)*z/zoom;oy=y-(y-oy)*z/zoom;zoom=z;draw()}
C.addEventListener('wheel',e=>{e.preventDefault();const [x,y]=point(e);scaleAt(Math.exp(-e.deltaY*.0015),x,y)},{passive:false});
C.addEventListener('pointerdown',e=>{drag=true;[oldx,oldy]=point(e);C.setPointerCapture(e.pointerId);C.focus()});
C.addEventListener('pointermove',e=>{const [x,y]=point(e);if(drag){ox+=x-oldx;oy+=y-oldy;oldx=x;oldy=y;draw()}
 const px=Math.floor((x-ox)/zoom),py=Math.floor((y-oy)/zoom);if(px>=0&&py>=0&&px<D.width&&py<D.height){const p=P.getFloat32(4*(py*D.width+px),true);S.textContent=`Preview pixel ${px}, ${py} · ${p<0?'No valid data':'Weed softmax '+p.toFixed(3)+' (uncalibrated)'} · threshold ${D.threshold.toFixed(2)} · model prediction, not confirmed weed`}});
C.addEventListener('pointerup',e=>{drag=false;const [x,y]=point(e);const px=(x-ox)/zoom,py=(y-oy)/zoom;X.save();X.setTransform(1,0,0,1,0,0);
 const g=D.zones.find(g=>X.isPointInPath(path(g),px,py,'evenodd'));X.restore();if(g)S.textContent=`Candidate zone ${g.id} · ${Number(g.area).toFixed(4)} m² · operator approval NOT established`});
C.addEventListener('keydown',e=>{if(['+','=','-','0','ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))e.preventDefault();if(e.key==='+'||e.key==='=')scaleAt(1.25);if(e.key==='-')scaleAt(.8);if(e.key==='0')fit();if(e.key==='ArrowLeft')ox+=40;if(e.key==='ArrowRight')ox-=40;if(e.key==='ArrowUp')oy+=40;if(e.key==='ArrowDown')oy-=40;draw()});
for(const key of ['imagery','probability','prediction','zones'])document.getElementById(key).onchange=draw;
document.getElementById('reset').onclick=fit;new ResizeObserver(resize).observe(C);
</script></body></html>"""
