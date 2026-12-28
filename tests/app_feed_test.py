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
    o = tempfile.mkdtemp(); render.write(o, d); return o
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
    if d.get("resort"):
        want = sum(1 for t in d["resort"]["trails"] if t["groomed"] != "No"); got = sum(1 for t in a["resort"]["runs"] if t["groomed"])
        if want != got: bad.append("groomed runs %d, resort says %d" % (got, want))
        if any("closed" in l["hours"].lower() for l in a["resort"]["lifts"]): bad.append("lift hours say closed")
    check(n, not bad, bad)
d = json.load(open(os.path.join(F, sorted(x for x in os.listdir(F) if x.endswith(".json"))[-1])))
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
