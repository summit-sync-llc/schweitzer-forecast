#!/usr/bin/env python3
"""Schweitzer skier's playbook builder. Writes index.html, summary.md, latest.json next to this file.
Sources: Open-Meteo (ECMWF IFS 0.25, GFS global, HRRR, GEM, ICON), NWS (point forecast, alerts, Spokane AFD),
avalanche.org public API (IPAC Selkirk zone 3018)."""
import json, statistics as st, time, urllib.request, datetime, os, re, sys, math, html as H_
OUT = os.environ.get("OUT_DIR") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "ski-forecast-client"}
# Lift/grooming feed key that schweitzer.com publishes in its own mountain-report page (Ryan approved using it 2026-12-10).
# Override with the MTNPOWDER_KEY secret if the resort rotates it.
PUBLIC_FEED_KEY = "KfmBnMqN4SP3Y4A3Qfy0achT8VGoWOfQtyRm7jwgQFE"
# Base = Outback Inn (3,960 ft), village (4,700 ft), summit = Lakeview top (6,389 ft). Located from Open-Meteo elevation data and the resort trail map.
PTS = {"base": (48.3976, -116.6084, 1207), "village": (48.3676, -116.6230, 1433), "summit": (48.3796, -116.6327, 1947)}
MODELS = [("ecmwf_ifs025", "EC"), ("gfs_global", "GFS"), ("ncep_hrrr_conus", "HRRR"), ("gem_seamless", "GEM"), ("icon_seamless", "ICON")]
BLOCKS = [("AM", "6–10", 6, 10), ("Mid", "10–2", 10, 14), ("PM", "2–6", 14, 18)]
BASE_FT, VIL_FT, SUM_FT = 3960, 4700, 6389
# Aspects estimated from Open-Meteo 90 m elevation data around the summit ridge (not checked against the trail map).
# The summit crest runs north-south; both bowls sit east of it. Mean aspects computed from a 200 m elevation grid, zones from the 2025-26 trail map.
ZONES = [
 dict(id="bowl", name="Schweitzer Bowl", lifts="Lakeview, Great Escape: The Face, A/B/C Chutes, Headwall, Pend Oreille", aspect=120, faces="E–SE–S", low=4700, note="Front side (south bowl). Lakeview chutes and South Bowl chutes are the steepest lines"),
 dict(id="lakeside", name="Lakeside Chutes & Colburn", lifts="Colburn Triple: Lakeside Chutes, Misfortune, Whiplash, Australia", aspect=62, faces="NE–E", low=4300, note="Right below the Sky House crest. Exposed, rock bands, little room for error"),
 dict(id="northridge", name="North Ridge & Siberia", lifts="Idyle Our T-bar, Cedar Park: Siberia, Wayne's Woods, Pucci's Chute, Study Hall, Detention", aspect=133, faces="SE–S", low=4200, note="Tight, technical trees off the north ridge"),
 dict(id="cedar", name="Cedar Park", lifts="Cedar Park Express: Roller Ghoster, Kaniksu, Know Fun, Have Fun, Snow Ghost", aspect=20, faces="N–NE", low=3960, note="Middle of the Outback off Cedar Park Express. Trees and groomers down to the Outback base. Aspect estimated from the trail map"),
 dict(id="stella", name="Stella glades", lifts="Stella: Cathedral, Kathy's Yard Sale, Glade-iater, G-3, Phineas' Forest", aspect=345, faces="N–NW", low=3960, note="Long tree runs to the Outback base. Shaded, holds cold snow"),
]

def get(url, hdr=None, tries=6):
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=hdr or {}), timeout=60))
        except Exception as e:
            if i == tries - 1: raise
            # Open-Meteo rate-limits the shared egress IP (HTTP 429): back off much longer for that.
            time.sleep((20 if getattr(e, "code", 0) == 429 else 4) * (i + 1))

def om(name):
    la, lo, el = PTS[name]
    u = (f"https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&elevation={el}"
         "&hourly=temperature_2m,snowfall,rain,wind_gusts_10m,wind_speed_10m,wind_direction_10m,cloud_cover&models=" + ",".join(m for m, _ in MODELS) +
         "&past_days=2&forecast_days=7&timezone=America%2FLos_Angeles&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch")
    return get(u)["hourly"]

H = {n: om(n) for n in PTS}
# Ridge-level (800 hPa, about 6,400 ft) free-air wind: the 10 m model wind at a smoothed grid point badly undersells ridge wind.
_w = get("https://api.open-meteo.com/v1/forecast?latitude=48.3796&longitude=-116.6327&hourly=wind_speed_800hPa,wind_direction_800hPa&models="
         + ",".join(m for m, _ in MODELS) + "&past_days=2&forecast_days=7&timezone=America%2FLos_Angeles&wind_speed_unit=mph")["hourly"]
H["summit"].update({k: v for k, v in _w.items() if k != "time"})
T = H["base"]["time"]
VAL = None
try:
    VAL = get("https://api.open-meteo.com/v1/forecast?latitude=48.276&longitude=-116.553&elevation=640&hourly=temperature_2m,cloud_cover_low"
              "&past_days=2&forecast_days=7&timezone=America%2FLos_Angeles&temperature_unit=fahrenheit")["hourly"]
except Exception: VAL_FAIL = True
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8)))
today = now.date()
days = [today + datetime.timedelta(d) for d in range(5)]
LAB = [l for _, l in MODELS]

def idx(day, h0, h1):
    out = []
    for h in range(h0, h1):
        d = day + datetime.timedelta(h // 24) if h >= 0 else day - datetime.timedelta(1)
        k = f"{d.isoformat()}T{h % 24:02d}:00"
        if k in T: out.append(T.index(k))
    return out

def series(loc, var, m): return H[loc].get(f"{var}_{m}")
def vals(loc, var, m, I):
    s = series(loc, var, m)
    if not s or not I: return None
    v = [s[i] for i in I]
    return None if any(x is None for x in v) else v

def wchill(T, V):
    """NWS wind chill (°F, mph). Only defined at 50°F or colder with 3+ mph of wind; otherwise the air temp."""
    return T if T > 50 or V < 3 else 35.74 + 0.6215 * T - 35.75 * V ** 0.16 + 0.4275 * T * V ** 0.16

def chill(where, m, I, temps):
    w10 = vals(where, "wind_speed_10m", m, I)
    if not w10: return None
    if where == "summit":  # 10 m model wind undersells the exposed ridge; lean on the 800 hPa (~6,400 ft) wind too
        w8 = vals("summit", "wind_speed_800hPa", m, I)
        if w8: w10 = [max(a, 0.6 * b) for a, b in zip(w10, w8)]
    return st.mean(wchill(t, v) for t, v in zip(temps, w10))

def block(I):
    r = {}
    for m, lab in MODELS:
        ss, sv, sb = vals("summit", "snowfall", m, I), vals("village", "snowfall", m, I), vals("base", "snowfall", m, I)
        tb, tv, ts = vals("base", "temperature_2m", m, I), vals("village", "temperature_2m", m, I), vals("summit", "temperature_2m", m, I)
        if None in (ss, sv, sb, tb, tv, ts): continue
        a, c = st.mean(tb), st.mean(ts)
        cc = vals("summit", "cloud_cover", m, I)
        r[lab] = dict(ss=sum(ss), sv=sum(sv), sb=sum(sb), rb=sum(vals("base", "rain", m, I) or [0]), rv=sum(vals("village", "rain", m, I) or [0]),
                      tb=a, tv=st.mean(tv), ts=c,
                      fz=max(0, min(15000, BASE_FT + (a - 32) / max((a - c) / (SUM_FT - BASE_FT), 0.002))),
                      g=max(vals("summit", "wind_gusts_10m", m, I) or [0]), cc=st.mean(cc) if cc else None,
                      wcs=chill("summit", m, I, ts), wcv=chill("village", m, I, tv), wcb=chill("base", m, I, tb))
    if not r: return None
    def med(k):
        v = [x[k] for x in r.values() if x[k] is not None]
        return st.median(v) if v else None
    out = {k: med(k) for k in ["ss", "sv", "sb", "rb", "rv", "tb", "tv", "ts", "fz", "g", "cc", "wcs", "wcv", "wcb"]}
    out["ssr"] = [min(x["ss"] for x in r.values()), max(x["ss"] for x in r.values())]
    out["gr"] = [min(x["g"] for x in r.values()), max(x["g"] for x in r.values())]
    out["models"] = {k: {kk: (round(vv, 2) if isinstance(vv, float) else vv) for kk, vv in v.items()} for k, v in r.items()}
    out["gmax"] = max(r, key=lambda k: r[k]["g"])
    return out

def wind_transport(I):
    """Snow transport proxy: summed (ridge speed-15 mph) over hours, as a vector pointing where the wind blows TO. Median across models."""
    vx, vy, n = [], [], 0
    for m, lab in MODELS:
        sp, di = vals("summit", "wind_speed_800hPa", m, I), vals("summit", "wind_direction_800hPa", m, I)
        if not sp or not di: continue
        x = y = 0
        for s, d in zip(sp, di):
            w = max(0, s - 15)
            to = math.radians((d + 180) % 360)
            x += w * math.sin(to); y += w * math.cos(to)
        vx.append(x); vy.append(y)
    if not vx: return None
    x, y = st.median(vx), st.median(vy)
    mag = math.hypot(x, y)
    to = (math.degrees(math.atan2(x, y)) + 360) % 360
    return dict(mag=round(mag), to=round(to), frm=round((to + 180) % 360))

def compass(deg): return ["N","NE","E","SE","S","SW","W","NW"][int(((deg % 360) + 22.5) // 45) % 8]

report = []
for d in days:
    bl = {b[0]: block(idx(d, b[2], b[3])) for b in BLOCKS}
    if VAL:
        for b in BLOCKS:
            I = idx(d, b[2], b[3]); B = bl.get(b[0])
            if B and I and VAL["time"][:len(T)] == T[:len(VAL["time"])]:
                vt = [VAL["temperature_2m"][i] for i in I if i < len(VAL["temperature_2m"]) and VAL["temperature_2m"][i] is not None]
                lc = [VAL["cloud_cover_low"][i] for i in I if i < len(VAL["cloud_cover_low"]) and VAL["cloud_cover_low"][i] is not None]
                if vt: B["vt"] = round(st.mean(vt), 1)
                if lc: B["vlc"] = round(st.mean(lc))
    ov = block(idx(d, -6, 6))          # 6 PM prior evening to 6 AM
    prior = block(idx(d, -54, -6))     # the two days before that, for snow available to blow around
    tr = wind_transport(idx(d, -12, 16))
    tot = {}
    for lab in LAB:
        parts = [p for p in [ov] + list(bl.values()) if p]
        if parts and all(lab in p["models"] for p in parts):
            tot[lab] = round(sum(p["models"][lab]["ss"] for p in parts), 2)
    tmed = st.median(tot.values()) if tot else 0
    spread = (max(tot.values()) - min(tot.values())) if tot else 0
    live = [b for b in bl.values() if b]
    rain = any((b["rv"] or 0) >= 0.03 and (b["fz"] or 0) > VIL_FT for b in live)
    rain_low = not rain and any((b["rb"] or 0) >= 0.03 and (b["fz"] or 0) > BASE_FT for b in live)
    # Ryan 12/15: ~40 mph gusts don't put Schweitzer's chairs on hold. Only call a hold for really bad wind (55+ median, or the
    # windiest model at 70+), or when the resort report / an NWS wind alert says so.
    wind = any((b["g"] or 0) >= 55 for b in live)
    windrisk = any((b["g"] or 0) >= 55 or b["gr"][1] >= 70 for b in live)
    fzabove = max([(b["fz"] or 0) for b in live] or [0])
    ovn = ov["ss"] if ov else 0
    am = bl["AM"]["ss"] if bl["AM"] else 0
    if rain or wind: verdict = "Skip"
    elif ovn + am >= 6: verdict = "Powder day"
    elif tmed >= 2 or ovn >= 2: verdict = "Good"
    else: verdict = "Firm"
    conf = "High" if spread <= 1.5 else "Medium" if spread <= 3.5 else "Low"
    flags = []
    if rain: flags.append(f"Rain on snow below about {round(fzabove/100)*100 - 500:,} ft")
    elif rain_low: flags.append("Rain at the Outback base, snow higher up")
    elif fzabove > BASE_FT: flags.append(f"Freezing level up to {round(fzabove/100)*100:,} ft")
    if wind: flags.append("Wind holds likely on upper lifts")
    elif windrisk: flags.append("Possible wind holds on upper lifts")
    # zones
    avail = (prior["ss"] if prior else 0) + tmed
    zs = []
    for z in ZONES:
        score, why = tmed, []
        if tr and tr["mag"] >= 60 and avail >= 1:
            lee = math.cos(math.radians(tr["to"] - z["aspect"]))
            k = min(tr["mag"] / 300, 1.0)
            if lee > 0.5: score += 3 * lee * k; why.append(f"{compass(tr['frm'])} winds are loading {z['faces']} slopes: deeper, wind-packed snow")
            elif lee < -0.5: score -= 2 * -lee * k; why.append(f"{compass(tr['frm'])} winds are scouring {z['faces']} slopes: thin, firm, or sastrugi")
        if (rain or rain_low) and z["low"] < fzabove - 500: score -= 2; why.append(f"Rain crust on the lower part of this zone (below about {round(fzabove/100)*100 - 500:,} ft)")
        if z["aspect"] > 135 and z["aspect"] < 225 and tmed < 1 and live and st.mean([b["ts"] for b in live]) > 22:
            why.append("Sun softens it after noon, then it refreezes. Ski it midday, not first thing")
        if not why: why.append("No strong wind or sun effect. Snow quality follows the new-snow total")
        zs.append(dict(id=z["id"], score=round(score, 2), why=why))
    zs.sort(key=lambda x: -x["score"])
    tie = zs[0]["score"] - zs[-1]["score"] < 0.3
    cloudy = [k for k, b in bl.items() if b and (b["cc"] or 0) >= 85]
    tips = []
    if tie: tips.append("No zone stands out today. Snow quality is about the same everywhere, so pick terrain by visibility and crowds.")
    elif tmed >= 2 or ovn >= 2:
        tips.append(f"Be on the first chair. Head for {next(z['name'] for z in ZONES if z['id']==zs[0]['id'])} first, while it's untracked.")
    if cloudy: tips.append(f"Flat light likely ({', '.join(cloudy)}). Ski the trees, where you can see the snow surface.")
    if rain or rain_low: tips.append("Lower mountain will be wet, then crusted. Stay high, and call it when the rain line climbs.")
    if verdict == "Firm" and not rain: tips.append("Firm day. Hit the groomers early, then the sunniest aspects once they soften.")
    if wind or windrisk: tips.append("Upper lifts may close on wind. Know your lower-mountain fallback before you commit up high.")
    report.append(dict(day=d.isoformat(), dow=d.strftime("%a"), label=d.strftime("%A %b %-d"), short=d.strftime("%b %-d"),
                       blocks=bl, ov=ov, tot=tot, tmed=round(tmed, 2), verdict=verdict, conf=conf, flags=flags,
                       transport=tr, zones=zs, tie=tie, tips=tips))

# NWS
nws_periods, alerts, afd_key, afd_time, errors = [], [], [], "", []
if not VAL: errors.append("valley inversion data")
try: nws_periods = [dict(name=p["name"], text=p["detailedForecast"]) for p in get("https://api.weather.gov/gridpoints/OTX/171,119/forecast", UA)["properties"]["periods"][:8]]
except Exception as e: errors.append("NWS point forecast")
try: alerts = [f["properties"]["event"] for f in get("https://api.weather.gov/alerts/active?point=48.3676,-116.623", UA)["features"]]
except Exception: errors.append("NWS alerts")
try:
    g = get("https://api.weather.gov/products/types/AFD/locations/OTX", UA)["@graph"][0]
    afd_time = g["issuanceTime"]
    txt = get("https://api.weather.gov/products/" + g["id"], UA)["productText"]
    m = re.search(r"\.KEY MESSAGES\.\.\.(.*?)&&", txt, re.S)
    if m: afd_key = [re.sub(r"\s+", " ", x).strip(" -") for x in m.group(1).split("\n-") if x.strip()]
except Exception: errors.append("NWS forecast discussion")
if any("Wind" in a for a in alerts) and report:
    report[0]["verdict"] = "Skip"
    report[0]["flags"] = [f for f in report[0]["flags"] if "wind" not in f.lower()] + ["NWS wind alert in effect: wind holds likely"]

# IPAC
avy = None
try:
    a = get("https://api.avalanche.org/v2/public/product?type=forecast&center_id=IPAC&zone_id=3018", UA)
    strip = lambda s: re.sub(r"\s+", " ", H_.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()
    names = {1: "Low", 2: "Moderate", 3: "Considerable", 4: "High", 5: "Extreme"}
    dn = {x["valid_day"]: x for x in a.get("danger") or []}
    avy = dict(published=a.get("published_time"), expires=a.get("expires_time"), bottom=strip(a.get("bottom_line")),
               danger={k: {b: names.get(v.get(b), "No rating") for b in ["upper", "middle", "lower"]} for k, v in dn.items()},
               problems=[dict(name=p["name"], likelihood=p.get("likelihood"), size=p.get("size"), location=p.get("location") or [],
                              discussion=strip(p.get("discussion"))[:600]) for p in a.get("forecast_avalanche_problems") or []],
               link="https://www.idahopanhandleavalanche.org/forecasts/#/selkirk-mountains/")
except Exception: errors.append("IPAC avalanche forecast")

# Cross-check loaded zones against IPAC problems (today and tomorrow only: that's what IPAC covers)
ASP = {"bowl": ["east", "southeast", "south"], "lakeside": ["northeast", "east"], "northridge": ["southeast", "south"], "stella": ["north", "northwest"], "cedar": ["north", "northeast"]}
if avy:
    for r in report[:2]:
        for z in r["zones"]:
            if not any("loading" in w for w in z["why"]): continue
            hits = [p["name"] for p in avy["problems"] if any(f"{a} upper" in p["location"] or f"{a} middle" in p["location"] for a in ASP[z["id"]])]
            if hits: z["why"].append(f"Past the boundary ropes, this is exactly where IPAC flags {', '.join(sorted(set(hits))).lower()} problems. Inside the boundary, patrol manages it.")
# Webcams: scraped daily from the resort's webcam page (YouTube live streams + Roundshot panorama). Pages can't embed
# other sites, so these are links.
CAM_ZONE = {"taps": "bowl", "basin": "bowl", "lakeview": "bowl", "colburn": "lakeside", "rowdy grouse": "northridge", "outback": "stella"}  # per Ryan: Rowdy Grouse looks toward Little Blue Ridge Run, Study Hall, Detention; Outback cam sits at the Stella base
cams = []
try:
    req = urllib.request.Request("https://www.schweitzer.com/mountain-info/webcam", headers={"User-Agent": "Mozilla/5.0"})
    cp = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
    for m in re.finditer(r"(Cam \d+: [^<]{5,80}?)\s*<.*?youtube\.com/embed/([A-Za-z0-9_-]{11})", cp, re.S):
        title = H_.unescape(m.group(1)).strip()
        zone = next((z for k, z in CAM_ZONE.items() if k in title.lower()), None)
        cams.append(dict(title=title, url="https://www.youtube.com/watch?v=" + m.group(2), zone=zone))
    if "roundshot.com" in cp:
        cams.insert(0, dict(title="PanoCam: 360° from the Sky House (updates every 10 min in daylight)", url="https://schweitzer.roundshot.com/skyhouse/#/", zone=None))
except Exception: errors.append("Schweitzer webcam list")
if not cams: cams = [dict(title="Schweitzer webcams", url="https://www.schweitzer.com/mountain-info/webcam", zone=None)]
# Upcoming events (Ryan 12/21): every event the resort publishes on its events page, no cutoff. The page embeds the
# full list as JSON in a hidden <var class="results">. Past events are dropped at render time.
events = []
try:
    req = urllib.request.Request("https://www.schweitzer.com/things-to-do/events", headers={"User-Agent": "Mozilla/5.0"})
    ep = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
    i = ep.find("[{&quot;pageId")
    seg = H_.unescape(ep[i:i + 600000]) if i >= 0 else ""
    depth, j = 0, -1
    for k, c in enumerate(seg):
        if c == "[": depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0: j = k; break
    for e in (json.loads(seg[:j + 1]) if j > 0 else []):
        def iso(d):
            try: m_, d_, y_ = d.split("/"); return f"{y_}-{int(m_):02d}-{int(d_):02d}"
            except Exception: return None
        st = iso(e.get("startDate") or "")
        if not st: continue
        events.append(dict(name=H_.unescape(e.get("name") or "").strip(), sub=H_.unescape(e.get("subtitle") or "").strip(),
                           start=st, end=iso(e.get("endDate") or "") or st, date=H_.unescape(e.get("formattedDate") or "").replace("\u2014", "–"),
                           url="https://www.schweitzer.com" + (e.get("targetUrl") or "/things-to-do/events"),
                           img=("https://www.schweitzer.com" + e["mobileImageUrl"]) if e.get("mobileImageUrl") else None,
                           tags=[t.get("displayName") for t in (e.get("types") or []) if t.get("displayName") and t.get("displayName") != "Featured"][:3]))
    events.sort(key=lambda e: e["start"])
    if not events: errors.append("Schweitzer events (none found)")
except Exception: errors.append("Schweitzer events")
# Lifts, trails, grooming and live observations: the feed schweitzer.com's own mountain report loads, using the public
# key embedded in their page. Ryan approved using it on 2026-12-10. It may break if the resort changes its site.
ZONE_RUNS = {
 "lakeside": ["Lakeside Chutes", "Lakeside Runout", "Misfortune", "Whiplash", "Australia", "Toomey's Trail", "Toomey's Runout", "Shoot the Moon", "Debbie Sue", "Blue Grass", "Casper", "Will's Runout", "Right On", "Triple Bypass", "North Bowl Chutes"],
 "northridge": ["Siberia", "Siberia Runout", "Upper Siberia Road", "Wayne's Woods", "Pucci's Chute", "Kohli's Big Timber", "Downhill Run", "Colburn School", "Study Hall", "Detention", "Recess", "Hall Pass", "Cut Off", "North Ridge", "Little Blue Ridge Run"],
 "cedar": ["Kaniksu (upper)", "Kaniksu (lower)", "Kaniksu Woods", "Slapshot", "Roller Ghoster", "Have Fun (upper)", "Have Fun (lower)", "Know Fun", "Snow Ghost (upper)", "Snow Ghost (lower)", "Gitback", "Cedar Park", "Home School"],
 "stella": ["Stella's Run", "Cathedral Aisle", "West Cathedral", "Kathy's Yard Sale", "Glade-iator", "G-3 (upper)", "G-3 (lower)", "Phineas' Forest", "Phineas' Runout", "No Joke", "No Joke Runout", "Revenge", "Timber Cruiser", "SARS Spur", "Spring Board", "Short Cut", "Vagabond"]}
resort = None
try:
    f = get("https://mtnpowder.com/feed/v3.json?bearer_token=" + (os.environ.get("MTNPOWDER_KEY") or PUBLIC_FEED_KEY) + "&resortId%5B%5D=168")["Resorts"][0]
    sr, cc = f.get("SnowReport", {}), f.get("CurrentConditions", {})
    clean = lambda x: None if x in (None, "--", "") else x
    def zone_of(area, name):
        n = name.strip()
        for z, runs in ZONE_RUNS.items():
            if n in runs: return z
        return "bowl" if area == "Schweitzer Bowl" else None
    lifts, trails = [], []
    for a in f.get("MountainAreas", []):
        if a.get("Name") not in ("Schweitzer Bowl", "Outback Bowl"): continue
        for l in a.get("Lifts", []):
            hrs = (l.get("Hours") or {}).get(now.strftime("%A"), {})
            lifts.append(dict(name=l["Name"].strip(), area=a["Name"], status=(l.get("StatusEnglish") or "").lower(),
                              hours=(f"{hrs.get('Open')}–{hrs.get('Close')}" if hrs.get("Open") else None), wait=clean(l.get("WaitTimeString"))))
        for t in a.get("Trails", []):
            trails.append(dict(name=t["Name"].strip(), area=a["Name"], diff=t.get("Difficulty"), status=(t.get("StatusEnglish") or "").lower(),
                               groomed=(t.get("Grooming") or "No"), glades=t.get("Glades") == "Yes", moguls=t.get("Moguls") == "Yes",
                               snowmaking=t.get("SnowMaking") == "Yes", zone=zone_of(a["Name"], t["Name"]), updated=t.get("UpdateDate")))
    obs = lambda k: {kk: clean(cc.get(k, {}).get(kk)) for kk in ["TemperatureF", "WindDirection", "WindStrengthMph", "WindGustsMph", "Skies", "FeedSavedTime"]}
    resort = dict(status=f.get("OperatingStatus"), updated=sr.get("LastUpdate"), report=re.sub(r"\s+", " ", H_.unescape(re.sub(r"<[^>]+>", " ", sr.get("Report") or ""))).strip(),
                  surface=clean(sr.get("BaseConditions")), storm_in=clean(sr.get("StormTotalIn")), season_in=clean(sr.get("SeasonTotalIn")),
                  base_range=clean(sr.get("SnowBaseRangeIn")), open_acres=clean(sr.get("OpenTerrainAcres")), total_acres=clean(sr.get("TotalTerrainAcres")),
                  snow={k: {kk: clean((sr.get(src) or {}).get(kk)) for kk in ["SinceLiftsClosedIn", "SinceLiftsClosedCm", "Last24HoursIn", "Last48HoursIn", "Last72HoursIn", "Last7DaysIn", "BaseIn"]} for k, src in [("village", "BaseArea"), ("summit", "SummitArea")]},
                  grooming_active=sr.get("GroomingActive"),
                  parking=[dict(name=p.get("Name"), status=(p.get("StatusEnglish") or "").lower()) for p in f.get("ParkingLots", []) if p.get("Name")],
                  obs=dict(village=obs("Base"), summit=obs("Summit")), lifts=lifts, trails=trails)
except Exception: errors.append("Schweitzer lift and grooming feed")
if resort and report:
    r0 = report[0]
    zname = {z["id"]: z["name"] for z in ZONES}
    openz = {z: sum(1 for t in resort["trails"] if t["zone"] == z and t["status"] == "open") for z in zname}
    running = [l["name"] for l in resort["lifts"] if l["status"] in ("open", "scheduled")]
    for z in r0["zones"]:
        z["open_runs"] = openz.get(z["id"], 0)
        if openz.get(z["id"], 0) == 0: z["why"].insert(0, "Closed today: no runs open in this zone")
    best = r0["zones"][0]["id"]
    if openz.get(best, 0) == 0:
        alt = next((z["id"] for z in r0["zones"] if openz.get(z["id"], 0) > 0), None)
        msg = f"{zname[best]} would ski best, but it's closed today."
        if alt: msg += f" Best open terrain: {zname[alt]}."
        if running: msg += f" Running: {', '.join(running)}."
        r0["tips"].insert(0, msg)
    openruns = [t for t in resort["trails"] if t["status"] == "open"]
    if 0 < len(openruns) <= 4:
        g = [t["name"] for t in openruns if t["groomed"] != "No"]; u = [t["name"] for t in openruns if t["groomed"] == "No"]
        r0["tips"] = [t for t in r0["tips"] if "Best open terrain" not in t and "would ski best" not in t]
        r0["tips"].insert(0, f"Only {len(openruns)} runs open: {', '.join(g) or ', '.join(u)}{' groomed' if g else ''}" + (f", plus {', '.join(u)} ungroomed" if g and u else "") + ". Have fun on the white ribbon of death. This sucks ass.")
    # Keep today's advice inside what's actually spinning.
    UPPER = {"Lakeview Triple", "Great Escape Quad", "Colburn Triple", "Idyle Our T-Bar", "Stella Express"}  # reach the upper mountain, per trail map
    chairs = [n for n in running if "Carpet" not in n]
    upper = [n for n in chairs if n in UPPER]
    wet = any("Stay high" in t for t in r0["tips"])
    if not upper: r0["flags"] = [f for f in r0["flags"] if "upper lifts" not in f]
    r0["tips"] = [t for t in r0["tips"] if "Stay high" not in t and ("Upper lifts may close" not in t or upper) and not (t.startswith("Flat light") and not any(x.get("glades") and x["status"] == "open" for x in resort["trails"]))]
    if not chairs:
        r0["tips"].insert(0, "Nothing's spinning today. Couch day.")
    elif wet and not upper:
        who = chairs[0] if len(chairs) == 1 else ", ".join(chairs)
        r0["tips"].insert(1, f"You're fucked. {'One chair' if len(chairs) == 1 else 'Only ' + str(len(chairs)) + ' chairs'} ({who}), nothing up high, and you're about to get pissed on. Lap it early, then hit the bar.")
    elif wet:
        r0["tips"].insert(1, f"Lower mountain gets wet, then crusty. Stay up on {', '.join(upper)} and bail when the rain line climbs.")
snowmaps = []
try:
    if os.environ.get("SKIP_MAPS"): raise RuntimeError("skip")
    import maps
    snowmaps = maps.build(OUT)
    json.dump(snowmaps, open(os.path.join(OUT, "snowmaps.json"), "w"))
except Exception:
    if not os.environ.get("SKIP_MAPS"): errors.append("regional snow maps (showing the last good set)")
    try: snowmaps = json.load(open(os.path.join(OUT, "snowmaps.json")))
    except Exception: snowmaps = []
# Run-to-chair mapping, hand-built from the 2025-26 trail maps (not in the feed).
CHAIRS = {
 "Lakeview Triple": ["A Chute", "Bud's Chute (B)", "C Chute", "K-MAC's (D)", "E Chute", "F Chute", "G Chute", "H Chute", "R Chutes (1-3)", "Dogleg", "The Face", "Heather's Run", "Jack's Dream", "Sam's Alley (upper)", "South Ridge"],
 "Basin Express": ["Basin Trail", "Charlie's", "Midway", "Starfish", "Primetime", "Ridge Run (lower)", "Sam's Alley (lower)", "Gypsy", "Stomping Grounds Terrain Park", "Bermuda"],
 "Great Escape Quad": ["Headwall", "Headwall Runout", "Stiles (upper)", "Stiles (lower)", "Pend Oreille (upper)", "Pend Oreille (middle)", "Pend Oreille (lower)", "Sundance", "The Great Divide", "Jimmy's Run (upper)", "Jimmy's Run (lower)", "JR Trees", "Teakettle Trail", "White Lightning", "Ridge Run (upper)"],
 "Sunnyside Double": ["Chair 4 Glades", "Quicksilver", "Abracadabra", "Shenanigans", "Loophole Loop", "Loophole (lower)", "Cat Track to Village", "Trial Run", "Skid Row", "Caboose", "Down the Hatch"],
 "Creekside Express": ["Happy Trails", "Enchanted Forest", "Bunny Hills"],
 "Colburn Triple": ZONE_RUNS["lakeside"],
 "Cedar Park Express": ["Kaniksu (upper)", "Kaniksu (lower)", "Kaniksu Woods", "Slapshot", "Roller Ghoster", "Have Fun (upper)", "Have Fun (lower)", "Know Fun", "Snow Ghost (upper)", "Snow Ghost (lower)", "Gitback", "Cedar Park", "Home School", "Downhill Run"],
 "Idyle Our T-Bar": [r for r in ZONE_RUNS["northridge"] if r != "Downhill Run"],
 "Stella Express": ZONE_RUNS["stella"] + ["Zip Down"]}
if resort:
    for t in resort["trails"]:
        t["chair"] = next((c for c, runs in CHAIRS.items() if t["name"].strip() in [x.strip() for x in runs]), None)
alert_ = score_ = logs_ = None
try:
    import extras
    alert_ = extras.alert(report)
    score_ = extras.scorecard(report, resort, now, os.path.join(OUT, "history.json"))
    logs_ = extras.logs(report, resort, now, os.path.join(OUT, "logs.json"))
except Exception as ex: errors.append("scorecard/alert (" + type(ex).__name__ + ")")
# Keep every resort report text seen today (in history.json, which the workflow already persists), so a later update that
# drops the inches ("snow has stopped, still great powder") can't erase the morning's "9 inches up top".
if resort and resort.get("report"):
    try:
        hp = os.path.join(OUT, "history.json")
        H = json.load(open(hp)) if os.path.exists(hp) else {}
        day = now.strftime("%Y-%m-%d"); RT = H.get("reports") or {}
        # 12/22: only keep a text if the resort stamped it today. Between midnight and the first morning update the feed still
        # carries yesterday's report, which got stored as "today" and its 14" was scored again the next morning.
        if RT.get("day") != day or "items" not in RT: RT = {"day": day, "items": []}
        if str(resort.get("updated") or "")[:10] == day and resort["report"] not in [x["t"] for x in RT["items"]]:
            RT["items"] = (RT["items"] + [{"u": resort.get("updated"), "t": resort["report"]}])[-12:]
        resort["report_history"] = [x["t"] for x in RT["items"] if x["t"] != resort["report"] and str(x.get("u") or "")[:10] == day]
        H["reports"] = RT; json.dump(H, open(hp, "w"))
    except Exception as ex: errors.append("report history (" + type(ex).__name__ + ")")
# Season snowpack vs. normal: NRCS SNOTEL Schweitzer Basin (738:ID:SNTL), start-of-day values.
snowpack = None
try:
    u = ("https://wcc.sc.egov.usda.gov/reportGenerator/view_csv/customSingleStationReport/daily/"
         "738:ID:SNTL%7Cid=%22%22%7Cname/-7,0/WTEQ::value,WTEQ::median_1991,SNWD::value")
    rows = [l.split(",") for l in urllib.request.urlopen(u, timeout=60).read().decode().splitlines() if l[:2] == "20"]
    rows = [r for r in rows if len(r) >= 4 and r[1] and r[2]]
    if rows:
        d, swe, med, dep = rows[-1][:4]
        swe, med = float(swe), float(med)
        snowpack = dict(date=d, swe=swe, median=med, pct=round(100 * swe / med) if med else None,
                        depth=int(float(dep)) if dep else None, wk=round(swe - float(rows[0][1]), 1))
except Exception:
    errors.append("SNOTEL snowpack")

# Last 48 h before 6 AM today (from past_days=2): what the surface has actually been through.
def past48():
    keys = []
    for h in range(48):
        t = datetime.datetime.combine(today, datetime.time(6)) - datetime.timedelta(hours=48 - h)
        k = t.strftime("%Y-%m-%dT%H:00")
        if k in T: keys.append(T.index(k))
    if len(keys) < 24: return None
    def med_series(loc, var):
        out = []
        for i in keys:
            v = [series(loc, var, m)[i] for m, _ in MODELS if series(loc, var, m) and series(loc, var, m)[i] is not None]
            out.append(st.median(v) if v else None)
        return [x for x in out if x is not None]
    ss, sv, rv = med_series("summit", "snowfall"), med_series("village", "snowfall"), med_series("village", "rain")
    tv, ts = med_series("village", "temperature_2m"), med_series("summit", "temperature_2m")
    if not tv or not ts: return None
    return dict(ss=round(sum(ss), 2), sv=round(sum(sv), 2), rv=round(sum(rv), 2), tvmax=round(max(tv), 1), tsmax=round(max(ts), 1))
try:
    past = past48()
except Exception:
    past = None

data = dict(past48=past, snowpack=snowpack, alert=alert_, score=score_, logs=logs_, snowmaps=snowmaps, resort=resort, cams=cams, events=events, generated=now.isoformat(), generated_label=now.strftime("%a %b %-d, %-I:%M %p PT"), report=report, zones=ZONES,
            nws=nws_periods, alerts=alerts, afd_key=afd_key, afd_time=afd_time, avy=avy, errors=errors,
            grooming_link="https://www.schweitzer.com/mountain-info/mountain-report")
json.dump(data, open(os.path.join(OUT, "latest.json"), "w"), default=str)
sys.path.insert(0, OUT)
import render
render.write(OUT, data)
# Contradiction gate (Ryan 12/18, automatic): if the page disagrees with itself or throws, fail this build so the
# publish step is skipped and the last good page stays up. The "next" job still runs (if: always()), so refreshes continue.
# Escape hatch: if the live page is already > 2 h old, publish anyway rather than leave stale data up.
try:
    import check
    probs, note = check.run(OUT)
    if note: print("contradiction check:", note)
    elif probs:
        age_h = None
        try:
            import urllib.request, datetime
            live = json.load(urllib.request.urlopen("https://raw.githubusercontent.com/summit-sync-llc/schweitzer-forecast/gh-pages/latest.json", timeout=20))
            g = datetime.datetime.fromisoformat(live["generated"])
            age_h = (datetime.datetime.now(g.tzinfo) - g).total_seconds() / 3600
        except Exception as e:
            print("could not read live page age:", e)
        print("CONTRADICTIONS:\n  " + "\n  ".join(probs))
        if age_h is not None and age_h > 2:
            print("live page is %.1f h old, publishing anyway" % age_h)
        else:
            sys.exit("Blocked publish: page contradicts itself (last good page stays up)")
    else:
        print("contradiction check: OK")
except SystemExit:
    raise
except Exception as e:
    print("contradiction check skipped:", e)
print("ok", data["generated_label"], [(r["dow"], r["verdict"], r["conf"], r["tmed"], r["zones"][0]["id"]) for r in report], "errors:", errors)
