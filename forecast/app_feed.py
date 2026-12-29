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
// "page": everything else the website shows, for the version of the app that is laid out like the website (12/29). Text comes from
// the page's own elements, one day at a time. In its own try, so a page change here can never cost the app its forecast.
// Left out on purpose: the resort's written report and its webcam pictures (cams are names and links).
try{const Q=(q,b)=>[...(b||document).querySelectorAll(q)],t1=e=>e?e.textContent.replace(/\s+/g,' ').trim():'',G=TL.filter(x=>x.gday>=0),cell=v=>v==null?null:r1(v);
 const LV={Summit:['ss',null,'ts','wcs'],Village:['sv','rv','tv','wcv'],Outback:['sb','rb','tb','wcb']};
 const side=b=>Object.fromEntries(Object.entries(LV).map(([n,[s,r,t,w]])=>[n.toLowerCase(),{snow:cell(b[s]),rain:r?(b[r]==null?null:Math.round(b[r]*100)/100):null,temp:r0(b[t]),warm:b[t]!=null&&b[t]>32,chill:b[w]===undefined?null:r0(b[w])}]));
 const P={updated:t1($('gen')),legend:t1(document.querySelector('.legend-h'))};
 P.days=D.report.map((r,i)=>{pick(i);return{date:r.day,stokeLabel:t1($('skday')),line:t1($('skline')),why:t1($('skwhy')),story:Q('#skstory li').map(li=>{const h=t1(li.querySelector('b'));return{label:h,text:t1(li).slice(h.length).trim()}}),
   lede:t1($('lede')),title:t1($('dtitle')),confidence:t1($('dconf')),flags:Q('#dflags li').map(li=>({text:t1(li),crowd:li.classList.contains('crowd')})),
   wind:t1($('wind').querySelector('span')),windTo:r.transport&&r.transport.mag>=20?r.transport.to:null,plan:Q('#tips li').map(t1),
   blocks:G.map((x,k)=>[x,k]).filter(([x])=>x.gday===i).map(([x,k])=>{pickB(k);const B=$('bdet');return{name:x.lab,hours:x.hrs,date:x.date,start:iso(x.start),end:iso(x.end),note:t1(B.querySelector('.bsum')),
     levels:side(x.b),extra:Q('.bl',B).map(l=>Q('small.bn',l).map(t1).join(' · ')),freezing:x.b.fz==null?null:Math.round(x.b.fz/100)*100,gust:r0(x.b.g),
     models:Object.entries(x.b.models||{}).map(([name,v])=>({name,levels:side(v),freezing:v.fz==null?null:Math.round(v.fz/100)*100,gust:r0(v.g)})),modelNote:t1(B.querySelector('.nerd .note'))}})}});
 const N=$('now');P.now=N&&!N.hidden?{title:'Right now',updated:t1(N.querySelector('.nh span')),rows:Q('tbody tr',N).map(tr=>({label:t1(tr.querySelector('th')),cells:Q('td',tr).map(td=>{const n=t1(td.querySelector('small')),v=t1(td);return{value:n?v.slice(0,v.length-n.length).trim():v,note:n}})})),
   chips:Q('.nf>span',N).map(e=>{const v=t1(e.querySelector('b')),a=t1(e);return{label:a.slice(0,a.length-v.length).trim(),value:v}}),snowpack:t1(N.querySelector('.spk'))}:null;
 P.snowMaps=(D.snowmaps||[]).map(m=>({id:m.id,label:m.label,image:m.file}));P.snowMapsNote=t1(document.querySelector('#maps-sec .note'));
 P.nws={title:t1(document.querySelector('#afd b')),messages:Q('#afd li').map(t1),periods:(D.nws||[]).map(p=>({name:p.name,text:p.text}))};
 P.avalanche=D.avy?{headline:t1($('avyhead')),note:t1(document.querySelector('#avy-sec .note')),problems:(D.avy.problems||[]).map(p=>({name:p.name,likelihood:p.likelihood||null,size:(p.size||[]).join('–'),locations:p.location||[],details:p.discussion||''}))}:null;
 P.scorecard={note:t1(document.querySelector('#score-sec .note')),line:t1(document.querySelector('#scorebox p')),rows:Q('#scorebox tbody tr').map(tr=>Q('td',tr).map(t1))};
 P.liftOrder=t1($('liftorder'));P.runs=Q('#runs li').filter(li=>li.querySelector('.rn2')).map(li=>{const n=li.querySelector('.rn2'),d=t1(n.querySelector('small')),name=t1(n).slice(0,t1(n).length-d.length).trim(),t=R.trails.find(x=>x.name===name)||{};return{name,detail:d,difficulty:t.diff||'',groomed:t.groomed||'No'}});
 P.liftNotes=Q('#lifts li').filter(li=>li.querySelector('.wh')).map(li=>({name:t1(li.querySelector('.lbtn')),note:t1(li.querySelector('.wh'))}));
 P.cams=(D.cams||[]).map(c=>({title:c.title.replace(/^Cam \d+: /,''),shows:c.zone?ZN[c.zone].name:'',link:c.url}));
 P.about=Q('details.card').filter(d=>/How this is made/.test(t1(d.querySelector('summary')))).flatMap(d=>Q('p',d).filter(p=>p.id!=='errs').map(t1));
 o.page=P}catch(e){o.page=null;o.pageError=String(e.stack).slice(0,300)}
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
    if o.pop("pageError", None): print("app feed: page section failed")
    for m in (o.get("page") or {}).get("snowMaps", []):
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
