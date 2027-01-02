"""Stoke Meter regression tests: real days that went wrong once. Run: python3 tests/stoke_regress.py
Needs headless Chrome (google-chrome or chromium). Each case renders a saved latest.json at a fixed clock time and checks
the computed scores and text. Add a case every time Ryan catches a bad read."""
import json, os, re, sys, html, shutil, subprocess, tempfile, copy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "forecast"))
import render
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser") or "/opt/pw-browsers/chromium"
PROBE = """
try{const o={};o.s=[0,1,2,3,4].map(i=>stokeScore(i).s);o.why=[0,1,2].map(i=>stokeScore(i).why2.join(' | '));
o.sum=[0,1,2,3,4].map(i=>daySum(i));o.tips=[0,1,2,3,4].map(i=>D.report[i].tips.map(t=>planFix(i,D.report[i],t)).filter(Boolean).join(' '));
o.sl=[0,1,2,3,4].map(i=>stokeScore(i).line);o.lede=document.getElementById('lede').innerText;o.now=document.getElementById('now').innerText;o.grid=[0,1,2].map(g=>TL.filter(q=>q.gday===g).map(skier).join(' '));o.bad=consistency();o.znote=(()=>{const out=[];document.querySelectorAll('g.badge').forEach(g=>{g.dispatchEvent(new MouseEvent('click'));out.push(document.getElementById('zrep').innerText)});return out.join(' || ')})();o.err=null;document.body.setAttribute('data-t',JSON.stringify(o));}
catch(e){document.body.setAttribute('data-t',JSON.stringify({err:String(e.stack)}))}
"""
def probe(d, when):
    out = tempfile.mkdtemp(); render.write(out, d); h = open(os.path.join(out, "index.html")).read()
    h = h.replace("<script>", "<script>(()=>{const T=new Date('" + when + "').getTime(),O=Date;class F extends O{constructor(...a){super(...(a.length?a:[T]))} static now(){return T}};window.Date=F;})();</script><script>", 1)
    k = h.rindex("}\n</script>"); open(os.path.join(out, "t.html"), "w").write(h[:k] + PROBE + h[k:])
    r = subprocess.run([CHROME, "--headless", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=4000", "--dump-dom", "file://" + out + "/t.html"], capture_output=True, text=True, timeout=90)
    m = re.search(r'data-t="([^"]*)"', r.stdout); o = json.loads(html.unescape(m.group(1))) if m else {"err": "no output"}
    shutil.rmtree(out, ignore_errors=True); return o
def fx(n): return json.load(open(os.path.join(HERE, "fixtures", n)))
fails = 0
def check(name, cond, info=""):
    global fails; print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  :: " + info)); fails += not cond
CLOSED_WORDS = re.compile(r"Lakeside|Colburn|North Ridge|Stella|Outback", re.I)

# 12/14 9 AM: summit stake stuck at 5/5/5 was read as 5" overnight. Resort said an inch on the village stake.
o = probe(fx("2026-12-14-9am.json"), "2026-12-14T17:30:00Z")
check("12/14 am: no JS error", not o.get("err"), str(o.get("err")))
check("12/14 am: overnight is 1 inch from the report, not the stuck 5", "1″ new" in o["why"][0] and "5″ new" not in o["why"][0], o["why"][0])
# 12/14 5 PM: NWS 3-5" tonight + Creekside opening must lift Tuesday; closed backside never mentioned.
o = probe(fx("2026-12-14-5pm.json"), "2026-12-15T01:30:00Z")
check("12/14 eve: Tuesday >= 6", o["s"][1] >= 6, str(o["s"]))
check("12/14 eve: Creekside opening counted", "Creekside Express opens" in o["why"][1], o["why"][1])
check("12/14 eve: no closed terrain in summaries/plans", not any(CLOSED_WORDS.search(x) for x in o["sum"] + o["tips"]), str([x for x in o["sum"] + o["tips"] if CLOSED_WORDS.search(x)]))
# 12/15 1 PM: the 1 PM update had no inches; the page dropped from 8 to 2. Resort had said 9" up top at 8 AM.
o = probe(fx("2026-12-15-1pm.json"), "2026-12-15T21:50:00Z")
check("12/15 1pm: today >= 7", o["s"][0] >= 7, str(o["s"]) + " " + o["why"][0])
check("12/15 1pm: reads 9 inches", "9″" in o["why"][0], o["why"][0])
check("12/15 1pm: no boilerplate on a 9-inch day", "boilerplate" not in o["why"][0], o["why"][0])
check("12/15 1pm: Wednesday not firm from the melt", "firm" not in o["why"][1], o["why"][1])
check("12/15 1pm: no boilerplate/crust in today's or Wednesday's forecast notes", not re.search(r"boilerplate|crust|ice rink|refreez|refroz", o["grid"][0] + o["grid"][1], re.I), (o["grid"][0] + " || " + o["grid"][1])[:600])
check("12/15 1pm: Right now panel shows the 9 inches, not just the 2-inch feed", "9″" in o["now"] and "New today" in o["now"], o["now"][:400])
check("12/15 1pm: village shows the 6 inches the 8 AM update gave the village", re.search(r"New today\s+9″\s[\s\S]*?6″", o["now"]) is not None, o["now"][:400])
check("12/15 1pm: overnight row matches the report (9 up top, 6 village), not the lagging 0", re.search(r"Overnight\s+9″[\s\S]*?6″", o["now"]) is not None and "lagging" not in o["now"], o["now"][:400])
check("12/15 1pm: afternoon recap sends you to Pucci's", "Pucci's" in o["sum"][0], o["sum"][0])
# Same day, but only the 1 PM text in the feed and the 8 AM text in the kept history: must still hold the 9 inches.
d = fx("2026-12-15-1pm.json"); full = d["resort"]["report"]; d["resort"]["report"] = full.split(" 8 am update:")[0]; d["resort"]["report_history"] = [full]
o = probe(d, "2026-12-15T21:50:00Z")
check("12/15 1pm (history only): today >= 7", o["s"][0] >= 7, str(o["s"]) + " " + o["why"][0])
# 12/15 6 AM: 3" on the stake and dumping; Creekside opening Happy Trails today is real.
o = probe(fx("2026-12-15-6am.json"), "2026-12-15T14:40:00Z")
check("12/15 am: today >= 6", o["s"][0] >= 6, str(o["s"]))
check("12/15 am: no closed terrain in summaries/plans", not any(CLOSED_WORDS.search(x) for x in o["sum"] + o["tips"]), str([x for x in o["sum"] + o["tips"] if CLOSED_WORDS.search(x)]))
# 12/15 rule: ~40 mph gusts are not a wind hold. Only 55+ or the resort saying so.
o = probe(fx("2026-12-15-1pm.json"), "2026-12-15T21:50:00Z")
check("wind: no hold talk at today's gusts", not any("wind hold" in x or "on hold" in x for x in o["sum"]) and "gusts" not in o["why"][0], o["why"][0])
d = fx("2026-12-15-1pm.json"); d["resort"]["report"] = "1 pm update: Lakeview Triple is on wind hold this afternoon. " + d["resort"]["report"]
o = probe(d, "2026-12-15T21:50:00Z")
check("wind: resort-reported hold is counted", "resort reports wind holds" in o["why"][0], o["why"][0])
# 12/15 7:54 PM: resort snow report stamped 3:10 PM still said "4 since lifts closed" (last night's number). Wed jumped 6 -> 8 on that phantom.
o = probe(fx("2026-12-15-8pm.json"), "2026-12-16T03:55:00Z")
check("12/15 8pm: no phantom stake inches from a pre-close report", "since the lifts closed" not in " ".join(o["sum"]) and "4.0″ new" not in o["why"][1], o["why"][1])
check("12/15 8pm: Wednesday not inflated to 8", o["s"][1] <= 7, str(o["s"]) + " " + o["why"][1])
check("12/15 8pm: no sastrugi/wind-buff notes the morning after 9 inches", not re.search(r"Sastrugi|Wind buff|wind-buffed", o["grid"][1], re.I), o["grid"][1][:500])
d = fx("2026-12-15-8pm.json"); d["resort"]["updated"] = "2026-12-15T19:30:00-0800"; d["resort"]["snow"]["summit"]["SinceLiftsClosedIn"] = "4"
o = probe(d, "2026-12-16T03:55:00Z")
base = probe(fx("2026-12-15-8pm.json"), "2026-12-16T03:55:00Z")["s"][1]
check("rule: a stake reading never moves a future day's score (a stake is not a forecast)", o["s"][1] == base, str(o["s"][1]) + " vs " + str(base))
# 12/16 6:34 AM: "Yesterday was one for the brave. The storm added another 4 inches..., bringing the storm total to 7" was read as 7" new today. Stakes said 0 overnight.
o = probe(fx("2026-12-16-6am.json"), "2026-12-16T14:40:00Z")
check("12/16 am: yesterday's storm recap is not new snow today", "7″ new" not in o["why"][0] and "4″ new" not in o["why"][0], o["why"][0])
check("12/16 am: day after 9 inches, bluebird, stashes still scores decent (5-8)", 5 <= o["s"][0] <= 8, str(o["s"]) + " " + o["why"][0])
check("12/16 am: score credits the 10 inches still soft (>= 6)", o["s"][0] >= 6, str(o["s"]) + " " + o["why"][0])
check("12/16 am: no 'Firm day' plan or corduroy-only notes the day after a dump", "Firm day" not in o["sum"][0] and "Corduroy day" not in o["grid"][0], o["sum"][0] + " || " + o["grid"][0][:300])
# 12/18 6 AM: "Winter Storm Warning with up to 17" forecasted over the next 3 days" was read as 17" new. Resort measured 6" village / 7" summit.
o = probe(fx("2026-12-18-6am.json"), "2026-12-18T14:40:00Z")
check("12/18 am: a storm-warning forecast total is not new snow", "17″" not in o["why"][0] and "7″ new" in o["why"][0], o["why"][0])
# 12/19 6 AM: "Cruise Gypsy... ride Midway" was listed as "Just opened"; the real opening was Cedar Park.
o = probe(fx("2026-12-19-6am.json"), "2026-12-19T14:40:00Z")
check("12/19 am: just-opened names only what the report says opens", "Cedar Park" in o["sum"][0] and "Gypsy" not in o["sum"][0], o["sum"][0])
# 12/19 noon: Cedar Park opened, its runs had no map zone, and North Ridge said "the snow sure as hell isn't the draw" on a 10″-in-48h day.
o = probe(fx("2026-12-19-noon-nocedar.json"), "2026-12-19T19:55:00Z")
check("12/19 noon (old data): audit flags open runs with no zone", any("no map zone" in b for b in (o.get("bad") or [])), str(o.get("bad")))
o = probe(fx("2026-12-19-6am.json"), "2026-12-19T19:55:00Z")
check("12/19: no 'snow isn't the draw' zone note on a day with soft snow", "isn't the draw" not in o["znote"] and "Cedar Park" in o["znote"], o["znote"][:400])
# 12/19 8 PM: Sunday AM note said "Put the fat skis away" the morning after 10″ in 48 h. Locals know where the stashes are.
o = probe(fx("2026-12-19-8pm.json"), "2026-12-20T04:00:00Z")
check("12/19 eve: no 'fat skis away' and Sunday AM talks stashes after 10 inches in 48 h", "fat skis" not in o["grid"][1] and re.search(r"stash|leftover|Second-day|chop", o["grid"][1], re.I) is not None, o["grid"][1][:400])
# 12/22 6 AM: yesterday's 2:30 PM report ("14 inches") was stored as today's history and scored again. Build now keeps only
# texts the resort stamped today; with that history gone the page must read today's 1 inch.
o = probe(fx("2026-12-22-6am.json"), "2026-12-22T14:20:00Z")
check("12/22 am: yesterday's 14 inches not counted as new today", "14″ new" not in o["why"][0] and "Overnight\t14" not in o["now"], o["why"][0])
# 12/22 Ryan: score the skiing, not only new snow. Wed after 15" in 48 h, cold, no thaw was 3/10; spring corn must score well.
o = probe(fx("2026-12-22-630am.json"), "2026-12-22T15:40:00Z")
check("12/22: Wed after the dump, cold, >= 5", o["s"][1] >= 5, str(o["s"]) + " " + o["why"][1])
d = fx("2026-12-22-630am.json"); d["resort"]["report_history"] = []
for i in (1, 2, 3, 4):
    r = d["report"][i]
    for k in ("AM", "Mid", "PM"):
        b = r["blocks"][k]; b.update(ss=0, sv=0, sb=0, rv=0, rb=0, cc=10, g=8); b["tv"] = {"AM": 34, "Mid": 46, "PM": 44}[k]; b["ts"] = b["tv"] - 6
    r["ov"].update(tv=24, ts=20, rv=0, ss=0, sv=0, cc=10)
o = probe(d, "2026-12-22T15:40:00Z")
check("12/22: spring corn days score >= 6", min(o["s"][3:]) >= 6, str(o["s"]))  # Thu keeps NWS snow in this fixture
# 12/23 3 PM: Monday's 15″ rolled out of the 48 h stake window and today crashed 6 -> 3 with nothing changed (still 13-16°F,
# resort: "the cold temps have kept all of the fresh snow soft"). Today's carry now decays by day like later days, and the
# afternoon feed's empty grooming list no longer costs a point.
am = probe(fx("2026-12-23-630am.json"), "2026-12-23T14:40:00Z"); pm = probe(fx("2026-12-23-3pm.json"), "2026-12-23T23:25:00Z")
check("12/23: today holds from 6 AM to 3 PM", pm["s"][0] >= 5 and abs(pm["s"][0] - am["s"][0]) <= 1, str(am["s"]) + " / " + str(pm["s"]) + " " + pm["why"][0])
check("12/23 pm: no 'nothing groomed' from the afternoon feed", "nothing groomed" not in pm["why"][0], pm["why"][0])
# 12/25: "another 4” overnight, bringing the 24-hour snow total to 9”" was read as 9″ new today.
o = probe(fx("2026-12-25-630am.json"), "2026-12-25T14:40:00Z")
check("12/25: overnight is 4, not the 24 h total of 9", "4″ new" in o["why"][0] and "9″ new" not in o["why"][0], o["why"][0])
# 12/26: "Stella is spinning. The T-Bar is turning, the Outback is OPEN!" on a Saturday report was missed as new terrain.
o = probe(fx("2026-12-26-630am.json"), "2026-12-26T14:40:00Z")
check("12/26: Stella and the T-Bar count as just opened", "fresh terrain just opened" in o["why"][0], o["why"][0])
# 12/26 Ryan: "PTO today" on a Saturday. Work jokes only on workdays. Shift the week by whole weeks to cycle every rotating
# pool and check every off-day line the page writes (summary, grid, lede, Stoke line, verdict).
OFFPROBE = """
try{const bad=[],D0=JSON.parse(JSON.stringify(D.report.map(r=>r.day)));
for(let w=0;w<40;w++){D.report.forEach((r,i)=>{const d=new Date(D0[i]+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+7*w);r.day=d.toISOString().slice(0,10)});
 for(const x in _ds)delete _ds[x];for(const x in _sb)delete _sb[x];for(const x in _uq)delete _uq[x];
 D.report.forEach((r,i)=>{if(!offDay(r.day))return;const t=[daySum(i),stokeScore(i).line].concat(i<=2?TL.filter(q=>q.gday===i).map(skier):[]).join(' ');const m=WORKRX.exec(t);if(m)bad.push(r.day+': '+m[0]+' :: '+t.slice(Math.max(0,m.index-60),m.index+40))});
 if(offDay(D.report[1].day)){sick();const t=document.getElementById('sick').innerText;const m=WORKRX.exec(t);if(m)bad.push('verdict '+D.report[1].day+': '+m[0])}}
document.body.setAttribute('data-t',JSON.stringify({bad:bad.slice(0,8),n:bad.length}))}catch(e){document.body.setAttribute('data-t',JSON.stringify({err:String(e.stack)}))}
"""
_P = PROBE; PROBE = OFFPROBE
for n, w in (("2026-12-26-630am.json", "2026-12-26T14:40:00Z"), ("2026-12-19-6am.json", "2026-12-19T14:40:00Z"), ("2026-12-25-630am.json", "2026-12-25T23:40:00Z")):
    o = probe(fx(n), w)
    check("off days carry no work jokes (" + n + ")", not o.get("err") and o.get("n", 1) == 0, str(o.get("err") or o.get("bad")))
PROBE = _P
# 12/31 Ryan: AM note said "5.0″ of light, dry up top... bony in the trees" over 0″ boxes, with 13″ in 48 h, a 105% snowpack
# and "all time" skiing, and its Go: runs ignored the best bet (Lakeside Chutes & Colburn). Notes must use the whole picture.
o = probe(fx("2026-12-31-630am.json"), "2026-12-31T15:10:00Z")
g0 = o["grid"][0]
check("12/31 am: no 'bony' on a deep base", "bony" not in g0.lower(), g0[:300])
check("12/31 am: says it fell overnight", "fell overnight" in g0, g0[:300])
check("12/31 am: uses the 48 h total", "13" in g0 and "48 h" in g0, g0[:300])
check("12/31 am: Go: runs come from the best bet", "Go: Lakeside Chutes & Colburn (" in g0, g0[:400])
check("12/31 am: today still 8", o["s"][0] == 8, str(o["s"]))

# 1/1: 1″ overnight on an old 14″ read as "boot-top blower". Stacking the 48/72 h total needs 3″+ measured overnight.
o = probe(fx("2027-01-01-11am.json"), "2027-01-01T19:10:00Z")
check("1/1: 1 inch overnight is not boot-top", "boot-top" not in o["grid"][0] and "blower" not in o["grid"][0].split("Go:")[0], o["grid"][0][:300])
check("1/1: fog in score and summary", "flat light" in o["why"][0] and "Schweitzer Sunshine" in o["sum"][0], o["why"][0] + " :: " + o["sum"][0])
check("1/1: fog in the AM note", "Schweitzer Sunshine" in o["grid"][0], o["grid"][0][:300])

# 1/1 Ryan: "started socked in and then turned out to be a beautiful day". Live sky beats the morning cloud model.
o = probe(fx("2027-01-01-4pm.json"), "2027-01-02T00:10:00Z")
check("1/1 4pm: report says it cleared, fog penalty lifted", "fog early, then sun" in o["why"][0] and "flat light" not in o["why"][0], o["why"][0])
check("1/1 4pm: recap says it broke to sun, not fog all day", "broke to sun" in o["sum"][0] and "all day" not in o["sum"][0], o["sum"][0])
o = probe(fx("2027-01-01-5pm.json"), "2027-01-02T01:10:00Z")
check("1/1 5pm: clear evening sensors after a foggy morning is not bluebird", "bluebird" not in o["why"][0] and "fog early, then sun" in o["why"][0], o["why"][0])
# A brief sun break (sensors partly cloudy) while the models keep fog all afternoon must NOT lift the penalty.
d = fx("2027-01-01-11am.json"); d["resort"]["obs"]["summit"]["Skies"] = d["resort"]["obs"]["village"]["Skies"] = "Partly Cloudy"
d["report"][0]["blocks"]["Mid"]["cc"] = d["report"][0]["blocks"]["PM"]["cc"] = 92
o = probe(d, "2027-01-01T19:10:00Z")
check("1/1 brief sun break in model fog: penalty stays", "flat light" in o["why"][0], o["why"][0])
# Sensors clear and the models agree the afternoon breaks up: penalty lifts, later slot notes drop the fog line.
d = fx("2027-01-01-11am.json"); d["resort"]["obs"]["summit"]["Skies"] = d["resort"]["obs"]["village"]["Skies"] = "Partly Cloudy"
o = probe(d, "2027-01-01T20:10:00Z")
check("1/1 sensors + models clear: penalty lifted", "fog early, then sun" in o["why"][0], o["why"][0])
# Fog back on the sensors: the penalty comes back.
d["resort"]["obs"]["summit"]["Skies"] = "Fog"
o = probe(d, "2027-01-01T21:10:00Z")
check("1/1 fog returns: penalty back", "flat light" in o["why"][0], o["why"][0])

# 12/26 Ryan: Monday and Tuesday both 5/10 "saying the same thing". No sentence repeats across days (plan lines aside).
import re as _re
for n, w in (("2026-12-26-630am.json", "2026-12-26T19:15:00Z"), ("2026-12-23-3pm.json", "2026-12-23T23:25:00Z"), ("2026-12-22-630am.json", "2026-12-22T15:40:00Z"), ("2026-12-19-6am.json", "2026-12-19T14:40:00Z")):
    o = probe(fx(n), w); seen = {}; dup = []
    for i in range(5):
        for t in _re.split(r"(?<=[.!?])\s+", o["sum"][i] + " " + o["sl"][i]):
            if len(t) < 20 or _re.search(r"Plan:|Head for|first chair|/10", t): continue
            if t in seen and seen[t] != i: dup.append(t)
            seen.setdefault(t, i)
    check("no repeated day text (" + n + ")", not dup, "; ".join(sorted(set(dup))))
# 12/27: "Crews cleared 3 inches off the stake at 3 p.m. yesterday, and then a whopping 5 more inches fell overnight" read as 3 new
# ("p.m." split the sentence, "5 more inches" didn't parse). Overnight was 5.
o = probe(fx("2026-12-27-6am.json"), "2026-12-27T14:40:00Z")
check("12/27: overnight is 5, not yesterday's 3", "5″ new" in o["why"][0] and not o["bad"], o["why"][0] + " " + str(o["bad"]))
# 12/27 Ryan: 8/10 with 5″ overnight but the note said "Corduroy day... hardpack by 11" and listed 9 chairs. Today's notes use the
# measured overnight, powder days point at ungroomed runs, and long chair lists are dropped.
o = probe(fx("2026-12-27-6am.json"), "2026-12-27T15:15:00Z")
check("12/27: today's notes read the 5 inches, no corduroy", "Corduroy" not in o["grid"][0] and ("5.1″" in o["grid"][0] or "5.0″ of it fell overnight" in o["grid"][0]) and "Sunnyside Double and" not in o["grid"][0], o["grid"][0][:300])
# 12/18 Ryan: nothing on the page may contradict itself. Run the consistency audit on every fixture at several times of day.
import glob
for f in sorted(glob.glob(os.path.join(HERE, "fixtures", "*.json"))):
    if "nocedar" in f: continue
    d = json.load(open(f)); day = d["report"][0]["day"]
    for hh in ("14:40", "20:50", "02:30"):
        when = day + "T" + hh + ":00Z"
        if hh == "02:30":
            import datetime; when = (datetime.date.fromisoformat(day) + datetime.timedelta(days=1)).isoformat() + "T02:30:00Z"
        o = probe(d, when)
        check("consistency " + os.path.basename(f) + " @" + when, not o.get("err") and not o.get("bad"), str(o.get("err") or o.get("bad"))[:600])
print(("ALL PASS" if not fails else str(fails) + " FAILED"))
sys.exit(1 if fails else 0)
