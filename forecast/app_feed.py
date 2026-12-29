"""Writes app.json, the data feed for the Schweitzer Forecast iPhone app, from a built site folder.
The score and the notes are computed by the page's own JavaScript, so this opens the page in headless Chrome and reads
them out: the app and the site can never disagree. Lift, run and acreage data from the resort sits under
"resort"; the zone cards under "days" name open runs, "maps" points at our own trail map images,
and "events" is text only.
site_patch.py calls run() last. A failure here never stops the site: the app keeps getting the last good feed, whose own
"generated" time tells it (and the user) how old it is. Only ever add fields; installed apps depend on the ones here."""
import hashlib, html, json, os, re, shutil, subprocess, sys, tempfile, urllib.request
SITE = "https://schweitzer.summit-sync.com/"
LIVE = "https://raw.githubusercontent.com/summit-sync-llc/schweitzer-forecast/gh-pages/app.json"
CHROME = next((p for p in (shutil.which(c) for c in ("google-chrome", "chromium", "chromium-browser")) if p), "/opt/pw-browsers/chromium")
PROBE = r"""
try{window.__app=true;delete _uq.say;_held=null;const r1=x=>x==null?null:Math.round(x*10)/10,r0=x=>x==null?null:Math.round(x),iso=t=>new Date(t).toISOString().slice(0,19)+'Z';
const T=id=>{const e=document.getElementById(id);return e&&!e.hidden?e.textContent.trim():''},R=D.resort;
const o={v:1,generated:iso(D.generated),season:{closedToday:CLOSED,focus:sel},
 days:D.report.map((r,i)=>{const k=stokeScore(i);return{date:r.day,label:r.label,score:k.s,color:GC(k.s),rating:GW(k.s),line:k.line,why:k.why2,summary:daySum(i),verdict:GW(k.s),snow:r1(daySnow(i).snow),confidence:r.conf,
  blocks:TL.filter(x=>x.gday===i).map(x=>({name:x.lab,hours:x.hrs,start:iso(x.start),end:iso(x.end),snowSummit:r1(x.b.ss),snowVillage:r1(x.b.sv),rainVillage:r1(x.b.rv),tempSummit:r0(x.b.ts),tempVillage:r0(x.b.tv),tempBase:r0(x.b.tb),
   chillSummit:r0(x.b.wcs),freezing:x.b.fz==null?null:Math.round(x.b.fz/100)*100,gust:r0(x.b.g),cloud:r0(x.b.cc),note:skier(x)})),
  zones:zonesRanked(r).map((z,n)=>({id:z.id,name:ZN[z.id].name,rank:r.tie?null:n+1,why:z.why||[]})),
  models:Object.entries(r.tot).map(([name,snow])=>({name,snow:r1(snow)}))}}),
 alerts:D.alerts||[],
 callInSick:(b=>b&&!b.hidden?{question:(b.querySelector('.q')||{}).textContent||'',answer:(b.querySelector('.a')||{}).textContent||'',why:(b.querySelector('.w')||{}).textContent||''}:null)(document.getElementById('sick')),
 snowpack:D.snowpack?{date:D.snowpack.date,percentOfNormal:D.snowpack.pct,depth:D.snowpack.depth}:null,
 avalanche:D.avy?{expires:D.avy.expires,summary:D.avy.bottom,today:D.avy.danger.current,tomorrow:D.avy.danger.tomorrow,problems:(D.avy.problems||[]).map(p=>({name:p.name,likelihood:p.likelihood})),link:D.avy.link}:null,
 resort:R?{updated:R.updated,openAcres:+R.open_acres||null,totalAcres:+R.total_acres||null,lifts:R.lifts.map(l=>({name:l.name,area:l.area,status:l.status,hours:/closed/i.test(l.hours||'')?'':l.hours||''})),
  runs:R.trails.map(t=>({name:t.name,chair:t.chair||'',status:t.status,groomed:(t.groomed||'No')!=='No'}))}:null};
// The trail maps, with the zone outlines and lift lines as fractions of the image (0 to 1), so a new image and outlines reach the app without an update.
const MW=MAPW,MH=MAPH,pt=p=>[Math.round(p[0]/MW*1e4)/1e4,Math.round(p[1]/MH*1e4)/1e4];
o.maps=Object.keys(ZPOLY).map(m=>({id:m,image:MAPIMG[m],name:(document.querySelector('.tab[data-m="'+m+'"]')||{}).textContent||m,credit:(document.querySelector('.mapcard .credit')||{}).textContent||'',
 zones:Object.entries(ZPOLY[m]).map(([id,P])=>({id,outline:P.map(pt),badge:pt(BADGE[id])})),
 lifts:Object.entries(LIFTLINES[m]).map(([name,L])=>({name,from:pt(L[0]),to:pt(L[1]),labelGap:LIFTGAP[name]||null}))}));
// Events are text only: no resort photos and not their tagline, just the facts, our own word for the kind of event, and a link to their page.
const KIND=[[/race|compet/i,'Race or competition'],[/music/i,'Live music'],[/food|drink/i,'Food and drink'],[/demo/i,'Gear demo'],[/festival/i,'Festival'],[/holiday/i,'Holiday event'],[/nightlife/i,'Night out'],[/free/i,'Free event'],[/communit/i,'Community event']];
o.events=(D.events||[]).filter(e=>(e.end||e.start)>=D.report[0].day).map(e=>{const di=D.report.findIndex(r=>r.day>=e.start&&r.day<=(e.end||e.start)),k=KIND.find(x=>(e.tags||[]).some(t=>x[0].test(t)));
 return{name:e.name,start:e.start,end:e.end||e.start,date:e.date,kind:k?k[1]:'',link:e.url,score:di>=0?stokeScore(di).s:null}});
// What the page says when a zone is tapped, read from the page's own zone card. Last, so nothing above can be affected.
D.report.forEach((r,i)=>{const ZR=zonesRanked(r),rank=Object.fromEntries(ZR.map((z,n)=>[z.id,n])),B=document.getElementById('zrep'),X=q=>[...B.querySelectorAll(q)].map(e=>e.textContent.trim()).filter(Boolean);
 ZR.forEach((z,n)=>{hiZone=z.id;zoneReport(r,rank);const shut=zoneShut(z.id,r);
  Object.assign(o.days[i].zones[n],{open:!shut,badge:shut?'\u2013':String(n+1),color:RC[n],faces:ZN[z.id].faces,report:X('.zrt').join(' '),caution:X('.zri').join(' '),runsLabel:X('.zrk')[0]||'',
   runs:[...B.querySelectorAll('.rchip')].map(e=>({name:e.textContent.replace(/ · groomed$/,''),groomed:e.classList.contains('g')})),lifts:ZCHAIRS[z.id]||[]})})});
document.body.setAttribute('data-app',JSON.stringify(o));}catch(e){document.body.setAttribute('data-app',JSON.stringify({err:String(e.stack)}))}
"""
def build(out):
    h = open(os.path.join(out, "index.html")).read()
    k = h.index("}\n</script>", h.rindex("function skier("))
    d = tempfile.mkdtemp()
    try:
        f = os.path.join(d, "a.html"); open(f, "w").write(h[:k] + PROBE + h[k:])
        r = subprocess.run([CHROME, "--headless", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=3000", "--dump-dom", "file://" + f],
                           capture_output=True, text=True, timeout=60)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    m = re.search(r'data-app="([^"]*)"', r.stdout)
    o = json.loads(html.unescape(m.group(1))) if m else {"err": "page gave no output"}
    if o.get("err"): raise ValueError(o["err"])
    if len(o["days"]) < 5 or any(not isinstance(x["score"], (int, float)) or not 0 <= x["score"] <= 10 or not x["blocks"] for x in o["days"]):
        raise ValueError("missing days, scores or blocks")
    # The address changes with the image, so the app downloads a map again only when it's a new one.
    for m in o["maps"]:
        f = os.path.join(out, m["image"])
        m["image"] = SITE + os.path.basename(f) + "?v=" + hashlib.sha1(open(f, "rb").read()).hexdigest()[:10] if os.path.exists(f) else None
    # app_text.json: wording and banner the app shows, editable without an App Store update. NWS alerts use the banner too.
    try: o["app"] = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_text.json")))
    except Exception as e: print("app_text.json ignored:", e); o["app"] = {}
    alert = "NWS alert: " + ", ".join(o["alerts"]) + "." if o["alerts"] else ""
    o["app"]["notice"] = " ".join(x for x in (alert, o["app"].get("notice")) if x) or None
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))

def run(out):
    p = os.path.join(out, "app.json")
    try:
        s = build(out); note = "app feed ok"
    except Exception as e:
        note = "app feed FAILED, keeping the last good one: %s" % e
        try:
            s = urllib.request.urlopen(LIVE, timeout=20).read().decode(); json.loads(s)["days"]
        except Exception as e2:
            return note + " (none to keep: %s)" % e2
    open(p, "w").write(s)
    return note

if __name__ == "__main__":
    print(run(sys.argv[1]))
