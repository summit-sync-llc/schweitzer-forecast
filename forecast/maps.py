"""Regional model snowfall maps (Inland NW + Cascades) from Open-Meteo daily snowfall_sum. Writes snow-*.png next to this file."""
import json, os, time, math, urllib.request, statistics as st, datetime
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np
LAT0, LAT1, LON0, LON1, STEP = 45.5, 50.0, -122.5, -112.5, 0.25
MODELS = [("ecmwf_ifs025", "EC"), ("gfs_global", "GFS"), ("gem_seamless", "GEM"), ("icon_seamless", "ICON")]
# name, lat, lon, is_home, label side (r/l)
PLACES = [("Schweitzer", 48.38, -116.63, True, "r"), ("Spokane", 47.66, -117.43, False, "l"), ("Seattle", 47.61, -122.33, False, "r"),
          ("Missoula", 46.87, -113.99, False, "r"), ("Stevens Pass", 47.74, -121.09, False, "r"), ("Lookout Pass", 47.46, -115.70, False, "r"),
          ("Mt Baker", 48.86, -121.68, False, "r"), ("Whitefish", 48.48, -114.36, False, "r"), ("49 Degrees N", 48.30, -117.56, False, "l"),
          ("Silver Mtn", 47.50, -116.12, False, "l"), ("Mt Spokane", 47.92, -117.11, False, "l"), ("Red Mtn", 49.10, -117.82, False, "r")]
LEVELS = [(0.5, (200, 230, 255)), (1, (150, 205, 250)), (2, (90, 170, 240)), (4, (40, 120, 220)), (6, (30, 80, 190)),
          (8, (110, 60, 190)), (12, (170, 50, 170)), (18, (220, 40, 120)), (24, (240, 90, 40))]

def _get(u):
    for i in range(6):
        try: return json.load(urllib.request.urlopen(u, timeout=90))
        except Exception:
            if i == 5: raise
            time.sleep(4 * (i + 1))

def fetch():
    lats = [round(LAT0 + i * STEP, 2) for i in range(int((LAT1 - LAT0) / STEP) + 1)]
    lons = [round(LON0 + j * STEP, 2) for j in range(int((LON1 - LON0) / STEP) + 1)]
    pts = [(a, b) for a in lats for b in lons]
    res = []
    for k in range(0, len(pts), 100):
        c = pts[k:k + 100]
        u = ("https://api.open-meteo.com/v1/forecast?latitude=" + ",".join(str(p[0]) for p in c) + "&longitude=" + ",".join(str(p[1]) for p in c) +
             "&daily=snowfall_sum&models=" + ",".join(m for m, _ in MODELS) + "&forecast_days=5&timezone=America%2FLos_Angeles&precipitation_unit=inch")
        r = _get(u); r = r if isinstance(r, list) else [r]
        res += r
        time.sleep(0.5)
    return lats, lons, res

def color(v):
    c = None
    for lv, col in LEVELS:
        if v >= lv: c = col
    return c

def render(out, lats, lons, res):
    W, H = 900, 520
    nx, ny = len(lons), len(lats)
    days = res[0]["daily"]["time"]
    elev = [[res[i * nx + j].get("elevation", 0) for j in range(nx)] for i in range(ny)]
    # hillshade base
    base = Image.new("L", (nx, ny))
    for i in range(ny):
        for j in range(nx):
            dzx = elev[i][min(j + 1, nx - 1)] - elev[i][max(j - 1, 0)]
            dzy = elev[min(i + 1, ny - 1)][j] - elev[max(i - 1, 0)][j]
            shade = 200 + max(-90, min(55, (-dzx + dzy) / 18)) - min(elev[i][j], 3000) / 40
            base.putpixel((j, ny - 1 - i), int(max(60, min(255, shade))))
    base = base.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6)).convert("RGB")
    X = lambda lon: (lon - LON0) / (LON1 - LON0) * W
    Y = lambda lat: (LAT1 - lat) / (LAT1 - LAT0) * H
    try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15); small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception: font = small = ImageFont.load_default()
    def grid_for(kind, di):
        g = [[0.0] * nx for _ in range(ny)]
        for i in range(ny):
            for j in range(nx):
                d = res[i * nx + j]["daily"]
                vals = []
                for m, lab in MODELS:
                    s = d.get(f"snowfall_sum_{m}")
                    if not s: continue
                    v = [x for x in (s if di is None else [s[di]]) if x is not None]
                    if (di is None and len(v) == len(s)) or (di is not None and v): vals.append((lab, sum(v)))
                if not vals: continue
                g[i][j] = st.median([v for _, v in vals]) if kind == "median" else next((v for l, v in vals if l == kind), 0)
        return g
    def draw(g, title, fn):
        arr = np.array([[g[i][j] for j in range(nx)] for i in range(ny - 1, -1, -1)], dtype=np.float32)
        f = Image.fromarray(arr, mode="F").resize((W, H), Image.BICUBIC)
        v = np.clip(np.array(f), 0, None)
        lv = np.array([l for l, _ in LEVELS], dtype=np.float32); cols = np.array([c for _, c in LEVELS], dtype=np.float32)
        idx = np.clip(np.searchsorted(lv, v, side="right") - 1, 0, len(lv) - 1)
        nxt = np.clip(idx + 1, 0, len(lv) - 1)
        t = np.clip((v - lv[idx]) / np.maximum(lv[nxt] - lv[idx], 1e-6), 0, 1)[..., None]
        rgb = cols[idx] * (1 - t) + cols[nxt] * t
        alpha = np.clip((v - 0.3) / 0.4, 0, 1) * 200
        lay = Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), mode="RGBA")
        im = base.copy(); im.paste(lay, (0, 0), lay)
        d = ImageDraw.Draw(im)
        # borders: US-Canada (49N), WA-ID (117.04W from 46.0 to 49), ID-MT panhandle (116.05W from 47.98 to 49)
        for seg in [((LON0, 49), (LON1, 49)), ((-117.04, 46.0), (-117.04, 49)), ((-116.05, 47.98), (-116.05, 49))]:
            d.line([(X(seg[0][0]), Y(seg[0][1])), (X(seg[1][0]), Y(seg[1][1]))], fill=(60, 60, 60), width=2)
        for lab, x, y in [("BC", -120.5, 49.6), ("WA", -120.5, 46.2), ("ID", -116.6, 46.2), ("MT", -113.2, 47.7)]:
            d.text((X(x), Y(y)), lab, fill=(70, 70, 70), font=font)
        for name, la, lo, star, side in PLACES:
            px, py = X(lo), Y(la)
            v = None
            j = round((lo - LON0) / STEP); i = round((la - LAT0) / STEP)
            if 0 <= i < ny and 0 <= j < nx: v = g[i][j]
            r = 7 if star else 4
            d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 120, 40) if star else (30, 30, 30), outline=(255, 255, 255), width=2)
            txt = f"{name} {v:.0f}\"" if v is not None and v >= 0.5 else name
            fnt = font if star else small
            tw = d.textlength(txt, font=fnt)
            tx = px + r + 3 if side == "r" else px - r - 3 - tw
            d.text((tx, py - 8), txt, fill=(15, 15, 15), font=fnt, stroke_width=3, stroke_fill=(255, 255, 255))
        # legend
        lx = 12
        for lv, col in LEVELS:
            d.rectangle((lx, H - 26, lx + 34, H - 12), fill=col); d.text((lx + 2, H - 44), f"{lv:g}\"", fill=(20, 20, 20), font=small, stroke_width=2, stroke_fill=(255, 255, 255)); lx += 38
        d.text((12, 10), title, fill=(15, 15, 15), font=font, stroke_width=3, stroke_fill=(255, 255, 255))
        im.save(os.path.join(out, fn), optimize=True)
    files = []
    for di, day in enumerate(days):
        lab = datetime.date.fromisoformat(day).strftime("%a %b %-d")
        fn = f"snow-d{di}.png"; draw(grid_for("median", di), f"Snowfall {lab}, model median (inches)", fn); files.append(dict(id=f"d{di}", label=lab, file=fn))
    fn = "snow-total.png"; draw(grid_for("median", None), f"5-day snowfall, model median, {days[0][5:]} to {days[-1][5:]}", fn); files.append(dict(id="total", label="5-day total", file=fn))
    for m, lab in MODELS:
        fn = f"snow-total-{lab.lower()}.png"; draw(grid_for(lab, None), f"5-day snowfall, {lab} only", fn); files.append(dict(id="total-" + lab.lower(), label=lab, file=fn))
    return files

def build(out, cache=None):
    if cache and os.path.exists(cache):
        lats, lons, res = json.load(open(cache))
    else:
        lats, lons, res = fetch()
        if cache: json.dump([lats, lons, res], open(cache, "w"))
    return render(out, lats, lons, res)

if __name__ == "__main__":
    import sys
    print(build(os.path.dirname(os.path.abspath(__file__)), sys.argv[1] if len(sys.argv) > 1 else None))
