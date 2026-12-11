"""Powder alert and storm scorecard for the Schweitzer forecast."""
import json, os, statistics as st

def alert(report):
    if len(report) < 2: return None
    d = report[1]; tot = d.get("tot") or {}
    if not tot: return None
    vals = list(tot.values()); med = st.median(vals); n6 = sum(v >= 6 for v in vals)
    level = "yes" if med >= 6 and n6 >= max(3, len(vals) - 2) else "maybe" if med >= 4 or n6 >= 2 else "no"
    return dict(day=d["day"], dow=d["dow"], label=d["label"], median=round(med, 1), n6=n6, n=len(vals), level=level,
                models={k: round(v, 1) for k, v in tot.items()})

def scorecard(report, resort, now, path):
    try: H = json.load(open(path))
    except Exception: H = {"fc": {}, "obs": {}}
    morning = now.hour < 12
    # Forecast for the 24 h window 6 AM today -> 6 AM tomorrow, saved once from the morning run.
    if morning and len(report) >= 2 and report[1].get("ov"):
        key = report[1]["day"]
        if key not in H["fc"]:
            fc = {}
            for m in report[1]["ov"]["models"]:
                try:
                    ss = sum(report[0]["blocks"][b]["models"][m]["ss"] for b in ("AM", "Mid", "PM") if b in report[0]["blocks"]) + report[1]["ov"]["models"][m]["ss"]
                    sv = sum(report[0]["blocks"][b]["models"][m]["sv"] for b in ("AM", "Mid", "PM") if b in report[0]["blocks"]) + report[1]["ov"]["models"][m]["sv"]
                    fc[m] = dict(ss=round(ss, 2), sv=round(sv, 2))
                except KeyError: pass
            if fc: H["fc"][key] = dict(made=now.isoformat(), models=fc)
    # Observed 24 h snow from the resort's morning report, saved from the evening run once the report is today's.
    if not morning and resort and str(resort.get("updated", ""))[:10] == now.date().isoformat():
        key = now.date().isoformat()
        try:
            H["obs"][key] = dict(ss=float(resort["snow"]["summit"]["Last24HoursIn"]), sv=float(resort["snow"]["village"]["Last24HoursIn"]))
        except Exception: pass
    json.dump(H, open(path, "w"), indent=1)
    # Score storms: days where the resort or the model median saw an inch or more up top.
    rows = {}; storms = []
    for day, fc in sorted(H["fc"].items()):
        ob = H["obs"].get(day)
        if not ob: continue
        med = st.median([v["ss"] for v in fc["models"].values()])
        if max(ob["ss"], med) < 1: continue
        storms.append(dict(day=day, obs=ob["ss"], fc={m: v["ss"] for m, v in fc["models"].items()}))
        for m, v in fc["models"].items():
            r = rows.setdefault(m, dict(model=m, n=0, abs=0.0, bias=0.0))
            r["n"] += 1; r["abs"] += abs(v["ss"] - ob["ss"]); r["bias"] += v["ss"] - ob["ss"]
    table = [dict(model=r["model"], n=r["n"], mae=round(r["abs"] / r["n"], 1), bias=round(r["bias"] / r["n"], 1)) for r in rows.values()]
    table.sort(key=lambda r: r["mae"])
    return dict(storms=storms[-8:], table=table, tracked=len(H["fc"]), observed=len(H["obs"]),
                best=table[0]["model"] if table and table[0]["n"] >= 3 else None)


def logs(report, resort, now, path):
    """Daily logs for snow-since-groom and per-lift wind-hold history."""
    try: L = json.load(open(path))
    except Exception: L = {"groom": {}, "lifts": {}, "obs": {}}
    day = now.date().isoformat()
    if resort:
        if now.hour < 12:
            L["groom"][day] = sorted(t["name"] for t in resort["trails"] if t.get("groomed") not in (None, "No"))
        else:
            g = max([b.get("g") or 0 for b in report[0]["blocks"].values() if b] or [0])
            L["lifts"][day] = dict(gust=round(g), status={l["name"]: l["status"] for l in resort["lifts"]})
            try: L["obs"][day] = float(resort["snow"]["summit"]["Last24HoursIn"])
            except Exception: pass
    json.dump(L, open(path, "w"), indent=1)
    # snow since last groom, per run, from the resort's own 24 h reports
    since = {}
    for name in {n for v in L["groom"].values() for n in v}:
        last = max(d for d, v in L["groom"].items() if name in v)
        since[name] = round(sum(v for d, v in L["obs"].items() if d > last), 1)
    # wind holds: days a lift was scheduled-capable but closed while gusts were high
    # A windy day only counts for a lift that was running the day before (so season closures don't count),
    # or that the feed explicitly marks as on hold.
    holds = {}; ds = sorted(L["lifts"])
    for k, d in enumerate(ds):
        v = L["lifts"][d]; prev = L["lifts"][ds[k - 1]]["status"] if k else {}
        for n, stt in v["status"].items():
            h = holds.setdefault(n, dict(days=0, windy=0, closed_windy=0))
            h["days"] += 1
            ran = prev.get(n) in ("open", "scheduled")
            if v["gust"] >= 35 and (ran or "hold" in stt):
                h["windy"] += 1
                if stt != "open" and stt != "scheduled": h["closed_windy"] += 1
    return dict(since=since, holds=holds, days=len(L["lifts"]), groom_days=len(L["groom"]))
