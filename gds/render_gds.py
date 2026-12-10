"""Render the DSD-8 GDS-II layout (SkyWater 130 nm) to PNG images, with no external layout tool.

usage: python gds/render_gds.py [gds_file] [out_dir]
Writes gds_chip.png (whole die, metal layers) and gds_detail.png (a 30 x 30 um zoom: standard cells and wiring). Only numpy and Pillow are needed.
"""
import struct, sys, os, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GDS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "dsd8", "final_gds", "dsd8_top.gds")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "..", "doc", "images")

# ---------------------------------------------------------------- GDS-II stream reader
def real8(b):
    sign = -1 if b[0] & 0x80 else 1
    exp = (b[0] & 0x7F) - 64
    mant = int.from_bytes(b[1:8], "big") / (1 << 56)
    return sign * mant * 16 ** exp

def read_gds(path):
    data = open(path, "rb").read()
    cells, cur, el, i, units = {}, None, None, 0, None
    n = len(data)
    while i < n:
        ln, rt = struct.unpack(">HB", data[i:i + 3]); dt = data[i + 3]
        if ln < 4: break
        body = data[i + 4:i + ln]; i += ln
        if rt == 0x03: units = (real8(body[0:8]), real8(body[8:16]))
        elif rt == 0x06: cur = {"polys": [], "refs": []}; cells[body.rstrip(b"\0").decode()] = cur
        elif rt in (0x08, 0x2D): el = {"k": "poly"}
        elif rt == 0x09: el = {"k": "path", "w": 0}
        elif rt == 0x0A: el = {"k": "sref", "mag": 1.0, "ang": 0.0, "refl": False}
        elif rt == 0x0B: el = {"k": "aref", "mag": 1.0, "ang": 0.0, "refl": False}
        elif rt in (0x0C, 0x15): el = {"k": "skip"}
        elif el is None: continue
        elif rt == 0x0D: el["layer"] = struct.unpack(">h", body[:2])[0]
        elif rt in (0x0E, 0x2E): el["dt"] = struct.unpack(">h", body[:2])[0]
        elif rt == 0x0F: el["w"] = abs(struct.unpack(">i", body[:4])[0])
        elif rt == 0x10: el["xy"] = np.frombuffer(body, ">i4").astype(np.float64).reshape(-1, 2)
        elif rt == 0x12: el["sname"] = body.rstrip(b"\0").decode()
        elif rt == 0x13: el["colrow"] = struct.unpack(">hh", body[:4])
        elif rt == 0x1A: el["refl"] = bool(struct.unpack(">H", body[:2])[0] & 0x8000)
        elif rt == 0x1B: el["mag"] = real8(body[:8])
        elif rt == 0x1C: el["ang"] = real8(body[:8])
        elif rt == 0x11:
            k = el["k"]
            if k == "poly" and "xy" in el:
                cur["polys"].append((el.get("layer"), el.get("dt", 0), el["xy"][:-1]))
            elif k == "path" and "xy" in el and el["w"] > 0:
                cur["polys"].extend((el.get("layer"), el.get("dt", 0), q) for q in path_polys(el["xy"], el["w"]))
            elif k in ("sref", "aref"):
                cur["refs"].append(el)
            el = None
    return cells, units

def path_polys(xy, w):
    out = []
    for (x0, y0), (x1, y1) in zip(xy[:-1], xy[1:]):
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * w / 2, dx / L * w / 2; ex, ey = dx / L * w / 2, dy / L * w / 2
        out.append(np.array([[x0 - ex + nx, y0 - ey + ny], [x1 + ex + nx, y1 + ey + ny],
                             [x1 + ex - nx, y1 + ey - ny], [x0 - ex - nx, y0 - ey - ny]]))
    return out

def mat(ref):
    a = math.radians(ref["ang"]); m = ref["mag"]
    M = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]) * m
    if ref["refl"]: M = M @ np.array([[1, 0], [0, -1]])
    return M

# ---------------------------------------------------------------- flatten, by layer, into vertex arrays
def flatten(cells, top, keep):
    cache = {}
    def cell_layers(name):
        if name in cache: return cache[name]
        c = cells[name]; acc = {}
        for layer, dt, xy in c["polys"]:
            if (layer, dt) in keep: acc.setdefault((layer, dt), []).append(xy)
        for r in c["refs"]:
            sub = cell_layers(r["sname"])
            M = mat(r)
            if r["k"] == "sref":
                offs = [r["xy"][0]]
            else:
                cols, rows = r["colrow"]; o, pc, pr = r["xy"]
                dc, dr = (pc - o) / cols, (pr - o) / rows
                offs = [o + dc * i + dr * j for i in range(cols) for j in range(rows)]
            for key, polys in sub.items():
                for off in offs:
                    acc.setdefault(key, []).extend(p @ M.T + off for p in polys)
        cache[name] = acc
        return acc
    return cell_layers(top)

# ---------------------------------------------------------------- drawing
# SkyWater 130 nm drawing layers (layer, datatype) -> colour, opacity
LAYERS = [((64, 20), (60, 60, 60), 0.0, "nwell"),
          ((65, 20), (60, 170, 60), 0.55, "diffusion"),
          ((66, 20), (220, 60, 60), 0.55, "poly"),
          ((67, 20), (150, 110, 220), 0.45, "local interconnect"),
          ((68, 20), (70, 130, 235), 0.40, "metal 1"),
          ((69, 20), (235, 90, 200), 0.38, "metal 2"),
          ((70, 20), (40, 200, 210), 0.35, "metal 3"),
          ((71, 20), (245, 170, 40), 0.35, "metal 4"),
          ((72, 20), (230, 230, 230), 0.35, "metal 5")]

def render(flat, window, px, which, bg=(14, 17, 24)):
    (x0, y0, x1, y1) = window
    s = px / (x1 - x0); W = px; H = int(round((y1 - y0) * s))
    img = np.zeros((H, W, 3), np.float32); img[:] = bg
    for key, col, alpha, _ in LAYERS:
        if key not in which or alpha == 0 or key not in flat: continue
        m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
        for p in flat[key]:
            if p[:, 0].max() < x0 or p[:, 0].min() > x1 or p[:, 1].max() < y0 or p[:, 1].min() > y1: continue
            q = np.column_stack(((p[:, 0] - x0) * s, (y1 - p[:, 1]) * s))
            d.polygon([tuple(v) for v in q], fill=255)
        a = np.asarray(m, np.float32)[..., None] / 255 * alpha
        img = img * (1 - a) + np.array(col, np.float32) * a
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

def legend(img, items, title):
    d = ImageDraw.Draw(img); W, H = img.size
    f = ImageFont.truetype("arial.ttf", max(14, W // 70)) if os.name == "nt" else ImageFont.load_default()
    pad = f.size // 2; y = pad
    d.text((pad, y), title, font=f, fill=(255, 255, 255)); y += int(f.size * 1.6)
    for key, col, alpha, name in LAYERS:
        if key in items:
            d.rectangle([pad, y, pad + f.size, y + f.size], fill=col); d.text((pad + f.size * 1.5, y - 2), name, font=f, fill=(230, 230, 230))
            y += int(f.size * 1.4)
    return img

def scalebar(img, um_per_px, length_um, label):
    d = ImageDraw.Draw(img); W, H = img.size
    f = ImageFont.truetype("arial.ttf", max(14, W // 70)) if os.name == "nt" else ImageFont.load_default()
    L = length_um / um_per_px; x = W - L - 30; y = H - 30
    d.rectangle([x, y, x + L, y + 6], fill=(255, 255, 255))
    d.text((x, y - f.size - 6), label, font=f, fill=(255, 255, 255))
    return img

if __name__ == "__main__":
    cells, units = read_gds(GDS)
    uu = units[1] * 1e6                              # database unit in micrometres
    names = set(cells); used = {r["sname"] for c in cells.values() for r in c["refs"]}
    top = [n for n in names if n not in used and n.startswith("dsd8")][0]
    flat = flatten(cells, top, {k for k, *_ in LAYERS})
    for k in flat: flat[k] = [p * uu for p in flat[k]]       # micrometres
    allp = np.vstack([p for v in flat.values() for p in v])
    bb = (allp[:, 0].min(), allp[:, 1].min(), allp[:, 0].max(), allp[:, 1].max())
    print("top", top, "die", [round(v, 1) for v in bb], {f"{k[0]}/{k[1]}": len(v) for k, v in flat.items()})
    os.makedirs(OUT, exist_ok=True)
    metal = {k for k, *_ in LAYERS[4:]}
    # 1. whole chip, all metal layers
    img = render(flat, bb, 1800, metal)
    legend(img, metal, "DSD-8 on SkyWater 130 nm"); scalebar(img, (bb[2] - bb[0]) / 1800, 100, "100 µm")
    img.save(os.path.join(OUT, "gds_chip.png"), optimize=True)
    # 2. zoom: 30 x 30 µm at the die centre, every layer
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2; r = 15
    win = (cx - r, cy - r, cx + r, cy + r)
    img = render(flat, win, 1200, {k for k, *_ in LAYERS})
    legend(img, {k for k, *_ in LAYERS[1:]}, "Zoom: 30 × 30 µm at the centre"); scalebar(img, 2 * r / 1200, 5, "5 µm")
    img.save(os.path.join(OUT, "gds_detail.png"), optimize=True)
    print("wrote", [f for f in os.listdir(OUT) if f.startswith("gds_")])
