"""App feed tests. Run: python3 tests/app_feed_test.py   (needs headless Chrome, like stoke_regress.py)
Every saved day must give a feed the iPhone app can read, and a broken page must never replace the last good feed."""
import json, os, re, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "forecast"))
import app_feed, render
fails = 0
def check(n, ok, info=""):
    global fails; print(("PASS " if ok else "FAIL ") + n + ("" if ok else "  :: " + str(info))); fails += not ok
ISO = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
F = os.path.join(HERE, "fixtures")
def page(d):
    o = tempfile.mkdtemp(); render.write(o, d)
    for m in ("trail-bowl.jpg", "trail-outback.jpg"): shutil.copy(os.path.join(HERE, "..", "static", m), o)
    return o
for n in sorted(x for x in os.listdir(F) if x.endswith(".json")):
    d = json.load(open(os.path.join(F, n))); o = page(d)
    try: a = json.loads(app_feed.build(o))
    except Exception as e: check(n, False, e); continue
    finally: shutil.rmtree(o, ignore_errors=True)
    bad = []
    if not ISO.match(a["generated"]): bad.append("generated " + a["generated"])
    if not 0 <= a["season"]["focus"] < len(a["days"]): bad.append("focus")
    for x, r in zip(a["days"], d["report"]):
        if not re.match(r"^#[0-9a-f]{6}$", x["color"]) or not x["rating"]: bad.append("color or rating " + x["date"])
        if x["date"] != r["day"] or not x["line"] or not x["summary"]: bad.append("day text " + x["date"])
        for b in x["blocks"]:
            if not (ISO.match(b["start"]) and b["start"] < b["end"] and b["note"]): bad.append("block %s %s" % (x["date"], b["name"]))
            if re.search(r"undefined|NaN|\[object", json.dumps(b)): bad.append("junk text " + b["name"])
        if [z["rank"] for z in x["zones"]] != ([None] * len(x["zones"]) if r.get("tie") else list(range(1, len(x["zones"]) + 1))): bad.append("zone ranks")
        for z in x["zones"]:
            if not (z["report"] and re.match(r"^#[0-9a-f]{6}$", z["color"]) and z["badge"] == (str(x["zones"].index(z) + 1) if z["open"] else "\u2013")): bad.append("zone card %s %s" % (x["date"], z["id"]))
            if re.search(r"undefined|NaN|\[object", json.dumps(z)): bad.append("junk zone text " + z["id"])
    if not {z["id"] for x in a["days"] for z in x["zones"]} <= {z["id"] for m in a["maps"] for z in m["zones"]}: bad.append("map outlines don't match the zones")
    if any(not 0 <= v <= 1 for m in a["maps"] for z in m["zones"] for q in z["outline"] + [z["badge"]] for v in q) or any(not m["name"] or not m["credit"] or not m["lifts"] for m in a["maps"]): bad.append("map outlines or labels")
    if any(not re.match(r"^https://schweitzer\.summit-sync\.com/trail-\w+\.jpg\?v=[0-9a-f]{10}$", m["image"] or "") for m in a["maps"]): bad.append("map image address")
    if d.get("resort"):
        want = sum(1 for t in d["resort"]["trails"] if t["groomed"] != "No"); got = sum(1 for t in a["resort"]["runs"] if t["groomed"])
        if want != got: bad.append("groomed runs %d, resort says %d" % (got, want))
        if any("closed" in l["hours"].lower() for l in a["resort"]["lifts"]): bad.append("lift hours say closed")
    check(n, not bad, bad)
d = json.load(open(os.path.join(F, sorted(x for x in os.listdir(F) if x.endswith(".json"))[-1])))
d3 = json.loads(json.dumps(d)); D0, D9 = d["report"][0]["day"], "2099-01-01"
ev = lambda name, day, tags: dict(name=name, sub="The resort's own tagline", start=day, end=day, date="Some day", url="https://www.schweitzer.com/things-to-do/events/x", img="https://www.schweitzer.com/-/media/photo.jpg", tags=tags)
d3["events"] = [ev("Long gone", "2020-01-01", []), ev("Race today", D0, ["Local Community", "Competition Races"]), ev("Someday", D9, [])]; o = page(d3); t = app_feed.build(o); e = json.loads(t)["events"]
check("events: past ones dropped, today's has the day's score", [x["name"] for x in e] == ["Race today", "Someday"] and e[0]["score"] == json.loads(t)["days"][0]["score"] and e[1]["score"] is None, e)
check("events: text only, no resort photos or taglines", "/-/media/" not in t and "own tagline" not in t and e[0]["kind"] == "Race or competition", e); shutil.rmtree(o, ignore_errors=True)
d2 = json.loads(json.dumps(d)); d2.update(alerts=["Winter Storm Warning"], resort=None, avy=None, snowpack=None, alert=None); o = page(d2)
a = json.loads(app_feed.build(o)); check("missing sections come through as null", a["resort"] is None and a["avalanche"] is None and len(a["days"]) == 5)
check("NWS alert reaches the app banner", a["app"]["notice"] == "NWS alert: Winter Storm Warning.", a["app"])
good = os.path.join(o, "good.json"); open(good, "w").write('{"days":["last good"]}'); app_feed.LIVE = "file://" + good
h = open(os.path.join(o, "index.html")).read(); open(os.path.join(o, "index.html"), "w").write(h.replace("function stokeScore(", "function brokenScore("))
note = app_feed.run(o); check("broken page keeps the last good feed", "FAILED" in note and "last good" in open(os.path.join(o, "app.json")).read(), note)
os.remove(os.path.join(o, "app.json")); app_feed.LIVE = "file:///nope"; note = app_feed.run(o)
check("nothing to keep: no file, no crash", not os.path.exists(os.path.join(o, "app.json")), note)
shutil.rmtree(o, ignore_errors=True)
print("ALL PASS" if not fails else "%d FAILED" % fails); sys.exit(bool(fails))
