import json, os
def write(out, data):
    js = json.dumps(data, default=str).replace("</", "<\\/")
    page = TEMPLATE.replace("__DATA__", js)
    open(os.path.join(out, "index.html"), "w").write(page)
    r = data["report"]
    sn = lambda x: "0" if x < 0.05 else f"{x:.1f}"
    zn = {z["id"]: z["name"] for z in data["zones"]}
    lines = [f"Schweitzer, {data['generated_label']}"]
    R0 = data.get("resort") or {}
    live = {l["name"] for l in R0.get("lifts", []) if l["status"] in ("open", "scheduled")}
    ZC = {"bowl": ["Lakeview Triple", "Basin Express", "Great Escape Quad", "Sunnyside Double", "Creekside Express"], "lakeside": ["Colburn Triple"], "northridge": ["Idyle Our T-Bar", "Cedar Park Express"], "cedar": ["Cedar Park Express"], "stella": ["Stella Express"]}
    def best(d):
        zs = [z for z in d["zones"] if not live or any(c in live for c in ZC.get(z["id"], []))] or d["zones"]
        return zn[zs[0]["id"]]
    for d in r:
        lines.append(f"{d['dow']}: {d['verdict']} ({d['conf']}), {sn(d['tmed'])}\" model median, " + ("no standout zone" if d.get("tie") else f"best bet {best(d)}") + (f" ⚠️ {'; '.join(d['flags'])}" if d['flags'] else ""))
    if data.get("avy"):
        dz = data["avy"]["danger"].get("current", {})
        lines.append(f"IPAC Selkirks today: {dz.get('upper','?')} upper / {dz.get('middle','?')} middle / {dz.get('lower','?')} lower")
    R = data.get("resort")
    if R:
        run = [l["name"] for l in R["lifts"] if l["status"] in ("open", "scheduled")]
        gr = [t["name"] for t in R["trails"] if t["groomed"] != "No"]
        lines.append(f"Lifts running: {', '.join(run) or 'none'}. Groomed: {', '.join(gr) or 'none listed'}.")
    if data["errors"]: lines.append("Sources that failed: " + ", ".join(data["errors"]))
    open(os.path.join(out, "summary.md"), "w").write("\n".join(lines) + "\n")

TEMPLATE = r'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Schweitzer ski forecast</title>
<meta name="claude:search" content="An interactive daily ski playbook for Schweitzer Mountain in Idaho. It compares five weather models with the National Weather Service, ranks which parts of the mountain will ski best from new snow and wind loading, shows the Idaho Panhandle Avalanche Center danger and problems, and gives a game plan for each day. Looks like a resort snow-report board with a mountain map.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@700;800;900&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
/* VOICE: a local ripper's morning briefing, terse, confident, honest about doubt
   IDEA: the patrol shack whiteboard: verdict board, mountain sketch with wind arrows, avalanche rose
   PICTURE: top-down mountain map, zones lit by how well they'll ski, wind arrow across the ridge
   COLOUR and TYPE: Pend Oreille lake blue, snow white, verdict colours; Big Shoulders Display signage + Inter
   LAYOUT: board, then plan beside map, then blocks table, avalanche, NWS */
:root{color-scheme:light dark;--bg:light-dark(#f3f7f9,#0a1b23);--ink:light-dark(#0d2430,#e8f1f5);--mut:light-dark(#4d6672,#9db3bf);--card:light-dark(#fff,#102834);--line:light-dark(#d6e2e8,#21404f);--lake:#0f3d4c;--pow:#0ea5e9;--good:#239a5b;--firm:#6f7f89;--skip:#d23f47;--acc:#ff8a4c;--warm:light-dark(#c2410c,#fb923c)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Manrope,system-ui,sans-serif;overflow-x:clip}
.band{padding:clamp(22px,4vw,52px) max(5vw,16px)}.wrap{max-width:1240px;margin:0 auto}
.hero{background:var(--lake);color:#eef6f9;position:relative;overflow:hidden}.hero .wrap{position:relative;z-index:1}
.fx{position:absolute;inset:0;pointer-events:none;z-index:0}.fx i{position:absolute;top:-10px;display:block;border-radius:50%;background:#fff;opacity:.7;animation:fall linear infinite}
.fx.rain i{width:1.5px!important;height:16px!important;border-radius:1px;background:#bcd6e2;opacity:.45;animation-name:rain}
@keyframes fall{to{transform:translate(30px,560px)}}@keyframes rain{to{transform:translate(-40px,560px)}}
@media (prefers-reduced-motion:reduce){.fx{display:none}}
.stoke{display:flex;align-items:center;gap:16px;margin:14px 0 6px}.sk-n{display:flex;align-items:baseline;font-family:"Big Shoulders Display",sans-serif;font-weight:800;line-height:.85}
.sk-n b{font-size:clamp(76px,16vw,120px);color:#fff}.sk-n span{font-size:28px;color:#9fbccb;margin-left:2px}
.sk-t{display:grid;gap:4px;flex:1;min-width:0}.sk-l{font-size:12px;color:#9fbccb;font-weight:600;letter-spacing:.3px}.sk-t strong{font:700 clamp(24px,5vw,34px)/1.05 "Big Shoulders Display",sans-serif;color:#fff;text-wrap:balance}
.sk-bar{height:8px;border-radius:4px;background:#ffffff1f;overflow:hidden;max-width:320px}.sk-bar i{display:block;height:100%;border-radius:4px;background:linear-gradient(90deg,#d23f47,#ff8a4c 35%,#ffd166 55%,#4ade80 75%,#38bdf8);background-size:320px 100%}
.sick{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:10px 0 14px;padding:10px 14px;border-radius:12px;background:#ffffff12;border:1px solid #ffffff22}
.sick .q{font-size:13px;color:#cfe3ea}.sick .a{font:800 26px/1 "Big Shoulders Display",sans-serif;padding:4px 12px;border-radius:8px;color:#fff}.sick .a.no{background:#6f7f89}.sick .a.maybe{background:#c27c0e}.sick .a.yes{background:#239a5b}.sick .w{font-size:14px;color:#e6f2f6;flex:1 1 220px}
.score td,.score th{text-align:right}.score td:first-child,.score th:first-child{text-align:left}
h1,h2,h3,.tile b,.vd,.big{font-family:"Big Shoulders Display",Manrope,sans-serif;font-weight:700}
h1{font-size:clamp(34px,5vw,52px);line-height:1.05;margin:0 0 6px;text-wrap:balance}
.sub{color:#b9d3dd;margin:0 0 6px}.lede{font-size:18px;margin:0 0 18px}
.board{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px}
.tile{all:unset;box-sizing:border-box;cursor:pointer;display:grid;grid-template-rows:auto auto 1fr auto auto auto;row-gap:2px;padding:12px 10px 10px;border-radius:12px;color:#fff;min-height:132px;transition:box-shadow .15s,filter .15s;filter:saturate(.85) brightness(.92)}
.tile:hover{filter:none}.tile:focus-visible{box-shadow:inset 0 0 0 3px #fff}.tile[aria-pressed=true]{filter:none;box-shadow:inset 0 0 0 3px #fff,0 8px 22px #0006}
.tile .dn{font:700 20px/1 "Big Shoulders Display",sans-serif;letter-spacing:.3px}.tile .dd{font-size:12px;opacity:.85;white-space:nowrap}
.tile b{font-size:24px;line-height:1;align-self:end;margin-top:12px;white-space:nowrap}.tile .ts{font:600 13px/1.2 Manrope,sans-serif;white-space:nowrap;margin-top:3px;opacity:.9}.tile .tg{font-size:30px}.tile .tg small{font-size:14px;opacity:.8;margin-left:1px}.tile .tw{font:700 15px/1.1 'Big Shoulders Display',sans-serif;white-space:nowrap}
.tile .tc{display:flex;gap:3px;margin-top:5px;align-items:center}.tile .tc i{width:14px;height:4px;border-radius:2px;background:#ffffff40}.tile .tc i.on{background:#fff}
.pow{background:var(--pow)}.good{background:var(--good)}.firm{background:var(--firm)}.skip{background:var(--skip)}
.alertbar{margin:14px 0 0;padding:8px 12px;border-radius:8px;background:#ffffff18;font-size:14px}
.grid2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px}
.dayhead{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-bottom:12px}.dayhead h2{font-size:34px;margin:0;margin-right:auto;line-height:1}
.vd{color:#fff;padding:3px 12px;border-radius:999px;font-size:20px}.vd.gw,.grid5 .dh th span.gw{color:#0b0b10}.cf{color:var(--mut);font-size:14px}
.flags{margin:0 0 12px;padding:0;list-style:none;display:flex;flex-wrap:wrap;gap:6px}.flags li{background:color-mix(in srgb,var(--skip) 14%,transparent);color:var(--skip);font-weight:600;font-size:14px;padding:4px 10px;border-radius:999px}
h3{font-size:24px;margin:0 0 8px}
.tips{margin:0;padding-left:20px}.tips li{margin-bottom:6px}
.zones{list-style:none;margin:12px 0 0;padding:0;counter-reset:z}
.zones li{border:1px solid var(--line);border-radius:10px;margin-bottom:8px}
.zones button{all:unset;cursor:pointer;display:grid;grid-template-columns:34px 1fr auto;gap:10px;align-items:center;width:100%;padding:10px 12px;box-sizing:border-box;min-height:44px}
.zones button:focus-visible{outline:2px solid var(--pow);border-radius:10px}
.rank{font:700 22px "Big Shoulders Display",sans-serif;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;color:#fff}
.zn{font-weight:600}.zl{font-size:13px;color:var(--mut)}.zf{font-size:13px;color:var(--mut);white-space:nowrap}
.zwhy{margin:0;padding:0 14px 12px 56px;font-size:14px}.zwhy p{margin:4px 0}
.mapcard{padding:12px}.tabs{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:10px}
.tab{all:unset;cursor:pointer;font:600 15px Manrope,sans-serif;padding:10px 14px;border-radius:999px;border:1px solid var(--line);min-height:20px}
.tab[aria-selected=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}.tab:focus-visible{outline:2px solid var(--pow)}
.wind{margin-left:auto;font-size:14px;color:var(--mut);display:flex;align-items:center;gap:6px}.wind svg{width:34px;height:34px}
.map{position:relative;width:100%;aspect-ratio:2000/1434;border-radius:10px;overflow:hidden;background:#cfe0ea}
.map img,.map svg{position:absolute;inset:0;width:100%;height:100%;display:block}
.zfill{cursor:pointer;transition:opacity .2s}.zfill.dim{opacity:.25}
.badge .bn{font:800 104px "Big Shoulders Display",sans-serif;fill:#fff;pointer-events:none}.badge .bc{font:800 52px Manrope,sans-serif;fill:#fff;paint-order:stroke;stroke:#000b;stroke-width:8px;letter-spacing:2px;pointer-events:none}
.liftcap{position:absolute;left:10px;bottom:10px;z-index:2;margin:0;background:#0b1d26e6;color:#fff;padding:6px 10px;border-radius:8px;font-size:13px}
.credit{font-size:11px;color:var(--mut);margin:8px 0 0}.credit a{color:inherit}
.zrep{margin-top:12px}.zrh{display:flex;align-items:center;gap:10px}.zrb{flex:none;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;color:#fff;font:800 20px "Big Shoulders Display",sans-serif}
.zrh b{display:block;font:700 22px/1.1 "Big Shoulders Display",sans-serif}.zrh small{color:var(--mut);font-size:12px}
.zrt{font-size:16px;line-height:1.5;margin:10px 0}.zrl,.zrp{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0;align-items:center}
.lchip,.rchip{display:inline-flex;align-items:center;gap:6px;font-size:13px;padding:5px 10px;border-radius:999px;border:1px solid var(--line)}.lchip .dot{width:8px;height:8px}
.rchip.g{border-color:var(--good);color:var(--good)}.zrk{font-size:12px;font-weight:700;color:var(--mut);margin-right:2px}.zri{font-size:13px;color:var(--mut);margin:6px 0 0}
.plancard{margin-top:16px}
.hourly{margin-top:26px}.slices{position:relative;display:flex;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:8px;scrollbar-width:thin}.slices .slice{flex:0 0 240px;scroll-snap-align:start}
.shead{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}.snav{display:flex;gap:6px}.snav button{all:unset;cursor:pointer;width:40px;height:40px;border-radius:999px;border:1px solid var(--line);display:grid;place-items:center;font-size:20px;background:var(--card);color:var(--ink)}.snav button:focus-visible{outline:2px solid var(--pow)}
.daypills{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 10px}
.slice{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;display:flex;flex-direction:column}
.slice header{padding:12px 14px 8px;display:flex;justify-content:space-between;align-items:baseline}.slice header b{font:700 24px "Big Shoulders Display",sans-serif}.slice header span{color:var(--mut);font-size:13px}
.lvl{display:grid;grid-template-columns:1fr auto auto;gap:10px;align-items:center;padding:10px 14px;border-top:1px solid var(--line)}
.lvl .nm{font-weight:600;font-size:14px}.lvl .nm small{display:block;font-weight:400}
.lvl .sn{font:700 30px/1 "Big Shoulders Display",sans-serif;text-align:right;min-width:3.2ch}.lvl .sn.zero{color:var(--mut);font-weight:600}
.lvl .tp{font-variant-numeric:tabular-nums;font-size:15px;text-align:right;min-width:3.2ch;padding:3px 7px;border-radius:6px}
.tp.cold{background:color-mix(in srgb,var(--pow) 18%,transparent)}.tp.warm{background:color-mix(in srgb,var(--skip) 18%,transparent)}
.lvl .rn{font:700 15px Manrope,sans-serif;color:var(--skip);text-align:right}
.slice footer{margin-top:auto;padding:10px 14px;background:color-mix(in srgb,var(--line) 35%,transparent);font-size:13px;color:var(--mut);display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}
.slice.ov header b{color:var(--ink)}.slice header .dt{display:block;font:600 13px Manrope,sans-serif;color:var(--mut)}
@media(max-width:900px){.slices .slice{flex:0 0 min(78%,280px)}}
.zone{stroke:var(--card);stroke-width:3;cursor:pointer;transition:opacity .2s}.zone.dim{opacity:.35}
.mlab{font:600 13px Manrope,sans-serif;fill:#fff;pointer-events:none;paint-order:stroke;stroke:#0008;stroke-width:3px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}th:first-child,td:first-child{text-align:left}
th{font-size:13px;color:var(--mut);font-weight:600}small{color:var(--mut);font-size:12px}.rain{color:var(--skip);font-size:13px}
tr.ovr td{color:var(--mut)}tr.mrow td{font-size:13px;color:var(--mut);background:color-mix(in srgb,var(--line) 30%,transparent)}
.btn{all:unset;cursor:pointer;font-size:14px;font-weight:600;color:var(--pow);padding:10px 0;min-height:24px}
.mods{font-size:14px;color:var(--mut);margin:10px 0 0}
.legend-h{font-size:12px;color:#9fbccb;margin:8px 0 0}
.says .st{color:#fff;font-size:15px;line-height:1.45;margin:0 0 8px}.says .tr{color:#ffd27a;font-size:14px;margin:0 0 8px}.says .jo{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px}.says .jo span{background:#239a5b33;border:1px solid #239a5b;border-radius:999px;padding:4px 10px;font-size:13px;color:#dff5e8}.says details{font-size:13px;color:#cfe3ea}.says details p{white-space:pre-line;margin:6px 0 0}
.sk-why{display:block;font-size:12px;color:#9fbccb;margin-top:6px;line-height:1.4}
.now{margin-top:18px;background:#ffffff10;border:1px solid #ffffff1f;border-radius:14px;padding:14px 16px;color:#cfe3ea}
.now .nh{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:8px}.now .nh h2{font-size:20px;margin:0;color:#fff;letter-spacing:.3px}.now .nh span{font-size:12px;color:#9fbccb;white-space:nowrap}.now td small{white-space:normal}.now tbody th{width:32%}
.now table{width:100%;border-collapse:collapse;font-size:14px}.now th,.now td{padding:9px 0;border-top:1px solid #ffffff1a;text-align:left;font-weight:500;color:#cfe3ea;background:none}
.now thead th{border-top:0;font-size:12px;text-transform:uppercase;letter-spacing:.6px;color:#9fbccb;padding-top:0}.now td{color:#fff;font:700 20px/1.1 "Big Shoulders Display",sans-serif;width:34%}.now td small{display:block;font:500 12px Manrope,sans-serif;color:#9fbccb;margin-top:2px}
.now .nf{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}.now .nf span{background:#ffffff14;border-radius:999px;padding:5px 11px;font-size:13px;color:#e6f2f6}.now .nf b{color:#fff}
.gscroll{overflow-x:auto;margin-top:8px;border:1px solid var(--line);border-radius:12px;scroll-behavior:smooth}
.fhead .snav{flex:none}.fhead{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}.fhead .note{margin:4px 0 0}
.grid5 .dclick,.grid5 .bclick,.grid5 tbody td,.grid5 .bars td{cursor:pointer}.grid5 .dclick:hover,.grid5 .bclick:hover{color:var(--pow)}
.grid5 .dsel{background:color-mix(in srgb,var(--pow) 12%,var(--card))}
.grid5 .selc{box-shadow:inset 0 0 0 999px color-mix(in srgb,var(--ink) 9%,transparent)}.grid5 th.selc{color:var(--ink)}
.grid5 .curh{position:relative}.grid5 .curh::after{content:"";position:absolute;left:50%;top:3px;width:6px;height:6px;margin-left:-3px;border-radius:50%;background:var(--acc)}
.grid5 tbody td:first-child,.grid5 .bars th{width:84px}.grid5 .bars th{font-size:11px;font-weight:600;color:var(--mut);text-align:left;vertical-align:bottom}.grid5 .bars td{height:48px;vertical-align:bottom;padding:4px 7px 0;border-bottom:1px solid var(--line)}
.grid5 .bars i{display:block;width:16px;margin:0 auto;border-radius:3px 3px 0 0;background:var(--pow)}.grid5 .bars i.rn{height:4px!important;background:var(--warm)}
.gkey{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12px;color:var(--mut);margin:8px 0 0}.gkey i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}.gkey .k1{background:var(--pow)}.gkey .k2{background:var(--warm)}.gkey .k3{background:var(--acc);border-radius:50%}
.bdet{margin-top:16px;border-top:1px solid var(--line);padding-top:14px}.bdh{display:flex;justify-content:space-between;align-items:baseline;gap:8px}.bdh b{font:700 22px "Big Shoulders Display",sans-serif}.bdh span{color:var(--mut);font-size:13px;white-space:nowrap}
.blv{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:10px 0}.bl{background:color-mix(in srgb,var(--ink) 5%,transparent);border-radius:10px;padding:10px;display:grid;gap:2px}
.bl .nm{font-weight:600;font-size:14px}.bl .nm small{display:block;font-weight:400;font-size:12px;color:var(--mut)}.bl .bv{font:700 26px/1.1 "Big Shoulders Display",sans-serif;margin-top:4px}.bl .bv.rn{color:var(--warm);font-size:20px}.bl .bt{font-size:15px;font-weight:600}.bl .bt.warm{color:var(--warm)}
.bft{font-size:14px;color:var(--mut);margin:0 0 6px}.bft b{color:var(--ink)}.bl .bn{font-size:11px;color:var(--warm);font-weight:600;margin-top:2px}
.bsum{font-size:16px;line-height:1.5;margin:8px 0 12px;padding:12px 14px;border-radius:10px;background:color-mix(in srgb,var(--pow) 10%,transparent);border-left:3px solid var(--pow)}
.nerd{margin-top:12px}.nerd summary{cursor:pointer;font-weight:600;font-size:14px;color:var(--pow);padding:8px 0;min-height:24px}.nerd .mgrid{margin-top:6px}
.mgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:10px}
.mtw{border:1px solid var(--line);border-radius:10px;overflow:hidden}
.mt{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}.mt th,.mt td{padding:6px 10px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}
.mt th{font-size:12px;font-weight:600;color:var(--mut);background:color-mix(in srgb,var(--ink) 4%,transparent)}.mt th:first-child{color:var(--ink);font-size:13px;text-align:left}
.mt td:first-child{text-align:left;color:var(--mut);font-weight:500}.mt tr:last-child td{border-bottom:0}
.mt tr.med td{font-weight:700;color:var(--ink);background:color-mix(in srgb,var(--pow) 8%,transparent)}.mt td.rn{color:var(--warm);font-weight:700}.mt td.sn{color:var(--pow);font-weight:700}.mt td.z{color:var(--mut)}.mt tr.med td.rn{color:var(--warm)}.mt tr.med td.sn{color:var(--pow)}
.grid5{border-collapse:separate;border-spacing:0;font-size:13px;width:max-content;min-width:100%}
.grid5 th,.grid5 td{padding:6px 7px;text-align:center;border-bottom:1px solid var(--line);white-space:nowrap}
.grid5 th:first-child,.grid5 td:first-child{position:sticky;left:0;background:var(--card);text-align:left;z-index:1;font-weight:600;border-right:1px solid var(--line)}

.grid5 .bh th:nth-child(n){}
.grid5 .dh th{font:700 16px "Big Shoulders Display",sans-serif;border-left:2px solid var(--line)}.grid5 .dh th span{display:inline-block;margin-left:6px;padding:1px 8px;border-radius:999px;color:#fff;font-size:13px}
.grid5 .bh th{font-weight:600;color:var(--mut);font-size:12px}.grid5 .g0{border-left:2px solid var(--line)}
.grid5 td.past{opacity:.3}.grid5 td.cur{box-shadow:inset 2px 0 0 var(--pow),inset -2px 0 0 var(--pow)}
.avsum{font:700 20px 'Big Shoulders Display',sans-serif}#avyhead{display:inline-block;margin-left:8px;padding:2px 10px;border-radius:999px;font-size:13px;font-weight:600;vertical-align:middle}
.grid5 tr.grp td{font-size:11px;font-weight:600;color:var(--mut);text-transform:none;padding:12px 7px 4px;border-bottom:0;text-align:left}.grid5 tr.grp td:first-child{white-space:nowrap}
.grid5 td{font-variant-numeric:tabular-nums}.grid5 td:first-child{font-weight:500;color:var(--mut)}
.grid5 tr.sep td{border-top:2px solid var(--line)}
.smimg{width:100%;height:auto;display:block;border-radius:10px;border:1px solid var(--line);margin-top:6px;aspect-ratio:900/520}
.lghead{display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap}h4{margin:6px 0 8px;font-size:15px}
.lg{display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,1.4fr);gap:24px}
.lifts{list-style:none;margin:0;padding:0}.lifts li{display:grid;grid-template-columns:14px 1fr auto;gap:10px;align-items:center;padding:9px 0;border-bottom:1px solid var(--line)}
.dot{width:12px;height:12px;border-radius:50%}.s-open{background:#22c55e}.s-sched{background:#86efac;outline:2px solid #22c55e}.s-hold{background:#f59e0b}.s-closed{background:#9aa7b0}
.wh{display:block;width:100%;font-size:11px;color:var(--mut);padding-left:18px}.crowd.cChill{background:color-mix(in srgb,var(--good) 18%,transparent)!important;color:var(--good)!important}.crowd.cBusy{background:color-mix(in srgb,#c27c0e 20%,transparent)!important;color:#e0a030!important}.crowd.cZoo{background:color-mix(in srgb,var(--skip) 20%,transparent)!important}.dn2{color:var(--mut)!important}
.lbtn{all:unset;cursor:pointer;min-height:24px}.lbtn[aria-pressed=true]{font-weight:700;text-decoration:underline;text-underline-offset:3px}.lbtn:focus-visible{outline:2px solid var(--pow)}
.dash-sel{font:600 15px Manrope,sans-serif;padding:8px 12px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);min-height:40px}
.lifts .st{font-size:13px;color:var(--mut);text-align:right}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}.chip{all:unset;cursor:pointer;font-size:14px;font-weight:600;padding:8px 12px;border-radius:999px;border:1px solid var(--line)}.chip[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}.chip:focus-visible{outline:2px solid var(--pow)}
.search{width:100%;font:16px Manrope,sans-serif;padding:10px 12px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink);margin-bottom:6px}
.runs{list-style:none;margin:0;padding:0;max-height:460px;overflow:auto}.runs li{display:grid;grid-template-columns:22px 1fr auto;gap:10px;align-items:center;padding:8px 2px;border-bottom:1px solid var(--line)}
.runs li.closed .rn2{color:var(--mut)}.rn2 small{display:block;color:var(--mut);font-size:12px}
.badges{display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end}.bd{font-size:12px;font-weight:600;padding:2px 8px;border-radius:999px;background:var(--line);color:var(--mut)}.bd.op{background:#22c55e22;color:#15803d}.bd.gr{background:#0ea5e922;color:#0369a1}
:root[data-theme=dark] .bd.op{color:#4ade80}:root[data-theme=dark] .bd.gr{color:#7dd3fc}
.df{width:18px;height:18px;display:block}
.srep p{font-size:14px}.liftcap{font-size:14px;margin:8px 0 0;min-height:1.4em}
@media(max-width:860px){.lg{grid-template-columns:1fr}}
.avy{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:20px;align-items:start}
.dg{display:grid;grid-template-columns:auto 1fr 1fr;gap:6px;font-size:14px;align-items:center}
.dg .c{padding:8px;border-radius:6px;text-align:center;font-weight:600;color:#111}
.d1{background:#50b848}.d2{background:#fff200}.d3{background:#f7941e}.d4{background:#ed1c24;color:#fff!important}.d5{background:#231f20;color:#fff!important}.d0{background:var(--line)}
.probs{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px;margin-top:14px}
.prob{border:1px solid var(--line);border-radius:10px;padding:12px}.prob svg{width:140px;height:140px;display:block;margin:6px auto}
.note{font-size:14px;color:var(--mut)}
.links a,.cams a,.zcam a{color:var(--pow);font-weight:600}
.cams{list-style:none;padding:0;margin:8px 0 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:8px}
.cams a{display:flex;align-items:center;gap:10px;min-height:44px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;text-decoration:none}
.cams a::before{content:"";width:10px;height:10px;border-radius:50%;background:var(--skip);flex:none;box-shadow:0 0 0 3px color-mix(in srgb,var(--skip) 25%,transparent)}
.cams small{display:block;font-weight:400}
details{margin-top:12px}summary{cursor:pointer;font-weight:600;min-height:24px}
@media(max-width:860px){.grid2,.avy{grid-template-columns:1fr}}
.grid2.plan{grid-template-columns:minmax(0,.9fr) minmax(0,1.3fr)}@media(max-width:860px){.grid2.plan{grid-template-columns:1fr}}
@media(max-width:600px){.board{gap:5px}.tile{padding:10px 7px 9px;min-height:118px}.tile .tg{font-size:24px}.tile .tw{font-size:13px}.tile .dn{font-size:17px}.tile .dd{font-size:11px}.tile .ts{font-size:13px}.tile .tc i{width:9px}table{font-size:13px}th,td{padding:6px 5px}.zwhy{padding-left:14px}}
@media (prefers-reduced-motion:reduce){.tile,.zone{transition:none}}
.spk{margin:.6rem 0 0;font-size:.9rem;line-height:1.4}.spk small{display:block;opacity:.7;font-size:.78rem;margin-top:.15rem}
.sponsor{display:inline-flex;align-items:center;gap:8px;margin:0 0 14px;padding:6px 12px 6px 10px;border-radius:999px;background:#ffffff14;border:1px solid #ffffff2a;color:#e6f2f6;text-decoration:none;font:600 13px Manrope,sans-serif;transition:background .15s}
.sponsor:hover{background:#ffffff26}.sponsor .sp-l{opacity:.75;font-weight:500}.sponsor img{height:20px;width:auto;display:block}
.sponsor img + .sp-w{display:none}.sponsor .sp-w{font:800 16px "Big Shoulders Display",sans-serif;letter-spacing:1px;color:#fff}

/* ===== VEXO black theme: true black, violet→pink accent, teal highlights. Overrides everything above. ===== */
:root,:root[data-theme=light],:root[data-theme=dark]{color-scheme:dark;--bg:#000;--ink:#f4f4f7;--mut:#8b8b99;--card:#0b0b10;--line:#1d1d27;--lake:#000;
  --v:#8b5cf6;--p:#ec4899;--t:#2dd4bf;--grad:linear-gradient(90deg,#8b5cf6,#ec4899);--pow:#2dd4bf;--acc:#ec4899;--warm:#fb923c}
body{background:#000;font-family:Manrope,system-ui,sans-serif;letter-spacing:-.005em;-webkit-font-smoothing:antialiased}
::selection{background:#ec489955}
.hero{background:radial-gradient(120% 70% at 85% -10%,#8b5cf633 0,transparent 55%),radial-gradient(90% 60% at -10% 10%,#ec489922 0,transparent 50%),#000;color:#f4f4f7;border-bottom:1px solid #15151d}
h1{font-weight:900;font-size:clamp(40px,7vw,68px);letter-spacing:.5px;text-transform:uppercase;line-height:.92}
h1,h2,h3{color:#fff}h2,h3{text-transform:uppercase;letter-spacing:.6px}
.sub,.sk-l{color:#8b8b99}.sk-l{text-transform:uppercase;letter-spacing:1.4px;font-size:11px;font-weight:700}
.sk-n b{color:var(--c,#fff);font-weight:900;text-shadow:0 0 28px color-mix(in srgb,var(--c,#fff) 45%,transparent)}
.stoke.epic .sk-n b{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent;text-shadow:none}
.sk-n span{color:#55556a}.sk-t strong{font-weight:800;letter-spacing:.2px}
.sk-bar{background:#1a1a24;height:6px}.sk-bar i{background:var(--c);background-size:auto;box-shadow:0 0 12px var(--c)}.stoke.epic .sk-bar i{background:var(--grad)}
.sk-why{color:#77778a}
.tile.recap{opacity:.55}.tile.recap:hover,.tile.recap[aria-pressed=true]{opacity:1}
.sk-story{list-style:none;margin:10px 0 0;padding:0;display:grid;gap:6px}.sk-story li{font-size:13px;line-height:1.4;color:#d8d8e2;padding:7px 10px;border-left:3px solid var(--c,#a78bfa);background:rgba(255,255,255,.04);border-radius:0 8px 8px 0}.sk-story b{color:#fff;font-weight:700;margin-right:4px}
.sick,.now,.alertbar{background:#0b0b10;border:1px solid #1d1d27}
.sick .a.no{background:#262633}.sick .a.maybe{background:#b45309}.sick .a.yes{background:var(--grad)}
.lede{color:#d6d6de}
.tile{background:linear-gradient(180deg,color-mix(in srgb,var(--c,#333) 16%,#0b0b10),#0b0b10 70%);border:1px solid color-mix(in srgb,var(--c,#333) 30%,#1d1d27);color:#f4f4f7;filter:none;box-shadow:inset 0 3px 0 var(--c,#333);transition:transform .15s,border-color .15s}
.tile:hover{border-color:#34344a;transform:translateY(-2px)}
.tile[aria-pressed=true]{border-color:var(--c);box-shadow:inset 0 3px 0 var(--c),0 0 0 1px var(--c),0 10px 30px -10px var(--c)}
.tile .tg{color:var(--c)}.tile .tw{color:var(--c)}.tile .dd{color:#8b8b99;opacity:1}.tile .tc i{background:#2a2a36}.tile .tc i.on{background:#f4f4f7}
.card{background:#0b0b10;border:1px solid #1d1d27;border-radius:16px}
.band{background:#000}
.tab{border-color:#26263a;color:#c9c9d4}.tab[aria-selected=true]{background:var(--grad);color:#fff;border-color:transparent}
.chip[aria-pressed=true],.lbtn[aria-pressed=true]{background:var(--grad)!important;color:#fff!important;border-color:transparent!important}
.now .nh h2,.says .nh h2{font-size:22px}.now td{font-weight:800}
.says .jo span{background:#2dd4bf1a;border-color:#2dd4bf;color:#ccfbf1}
.spk b{color:#fff}
a{color:#c4b5fd}a:hover{color:#f9a8d4}
.sponsor{background:#0b0b10;border-color:#26263a}.sponsor:hover{background:#14141c;border-color:#8b5cf6}
table th{color:#8b8b99}th,td{border-color:#1d1d27}
details>summary{cursor:pointer}
.map{background:#111}.liftcap{background:#000c}
.fx i{background:#fff;opacity:.55}
.evhead{display:grid;grid-template-columns:1fr auto;align-items:center;gap:4px 12px}.evhead h3{margin:0}.evhead .note{grid-column:1/-1;grid-row:2}.evnav{display:flex;gap:6px}
.evb{width:34px;height:34px;border-radius:50%;border:1px solid #2a2b36;background:#14151c;color:#e6e9f0;font-size:20px;line-height:1;cursor:pointer}.evb:hover{background:#1e2029}
.evs{display:flex;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;padding:12px 2px 6px;scrollbar-width:thin;-webkit-overflow-scrolling:touch}
.ev{flex:0 0 min(72vw,250px);scroll-snap-align:start;background:#101118;border:1px solid #1d1d27;border-radius:14px;overflow:hidden;text-decoration:none;color:inherit;display:flex;flex-direction:column}
.ev:hover{border-color:#3a3b4a}.ev .evhd{display:flex;gap:10px;align-items:center;margin-bottom:2px}
.ev .evdt{flex:0 0 auto;min-width:28px;background:#1c1d27;border-radius:10px;padding:4px 9px;text-align:center;font:800 22px/1 "Big Shoulders Display",sans-serif;color:#fff}.ev .evdt small{display:block;font:600 10px/1.3 Inter,sans-serif;letter-spacing:.6px;color:#c9b8ff;text-transform:uppercase}
.ev .evbd{padding:10px 12px 12px;display:grid;gap:4px;background:none;border-radius:0}.ev b{font:700 19px/1.1 "Big Shoulders Display",sans-serif;color:#fff}.ev .evsub{font-size:13px;color:#aab3c2}.ev .evwhen{font-size:12px;color:#8d97a8}
.ev .evtg{display:flex;gap:4px;flex-wrap:wrap;margin-top:2px}.ev .evtg span{font-size:10px;padding:2px 7px;border-radius:999px;background:#1c1d27;color:#b9c1cf}.ev .evsk{font-size:11px;font-weight:700;color:#e9d5ff}
.evm{flex:0 0 auto;writing-mode:vertical-rl;transform:rotate(180deg);font:800 15px "Big Shoulders Display",sans-serif;letter-spacing:2px;color:#6b7383;align-self:center;scroll-snap-align:start}
</style><link rel="stylesheet" href="leaflet.css"><link rel="stylesheet" href="radar.css"></head><body>
<section class="band hero"><div class="fx" id="fx" aria-hidden="true"></div><div class="wrap">
<a class="sponsor" href="https://vexoapp.ai/?utm_source=ski-forecast&utm_medium=sponsor&utm_campaign=schweitzer" target="_blank" rel="sponsored noopener">
  <span class="sp-l">Sponsored by</span><img src="vexo-logo.png" alt="VEXO" onerror="this.remove()"><b class="sp-w">VEXO</b></a>
<h1>Schweitzer ski forecast</h1>
<p class="sub" id="gen"></p>
<div class="stoke" id="stoke"><div class="sk-n"><b id="skn"></b><span>/10</span></div><div class="sk-t"><span class="sk-l" id="skday">Stoke meter</span><strong id="skline"></strong><div class="sk-bar"><i id="skbar"></i></div><small class="sk-why" id="skwhy"></small><ul class="sk-story" id="skstory"></ul></div></div>
<div class="sick" id="sick" hidden></div>
<p class="lede" id="lede"></p>
<div class="board" id="board" role="group" aria-label="Pick a day"></div>
<p class="legend-h">Score is the stoke meter for each day. Snow is the overnight plus day median up top. Bars show confidence. Color runs red (sucks) to orange, gold, teal, violet, and pink (holy shit).</p>
<p class="alertbar" id="alertbar" hidden></p>
<div class="now" id="now" hidden></div>
<section class="rd" id="radar">
  <h2>RADAR</h2><p class="rd-sub">Last hour of radar around the Inland Northwest. Hit play to see which way it's moving.</p>
  <div class="rd-map"></div>
  <div class="rd-ctl"><button class="rd-play" type="button" aria-label="Play"></button><input class="rd-bar" type="range" min="0" max="6" value="6" aria-label="Radar time"><span class="rd-time">loading…</span></div>
  <div class="rd-src">Radar: RainViewer composite (NWS NEXRAD). Map: © OpenStreetMap contributors.</div>
</section>
<div class="now says" id="says" hidden></div>
</div></section>

<section class="band"><div class="wrap">
<div class="dayhead"><h2 id="dtitle"></h2><span class="vd" id="dverdict"></span><span class="cf" id="dconf"></span></div>
<ul class="flags" id="dflags"></ul>
<div class="card mapcard"><div class="tabs" role="tablist"><button type="button" role="tab" class="tab" data-m="bowl">Schweitzer Bowl</button><button type="button" role="tab" class="tab" data-m="outback">Outback Bowl</button><span class="wind" id="wind"></span></div>
<div class="map" id="map"><p class="liftcap" id="liftcap" hidden></p></div>
<div class="zrep" id="zrep" aria-live="polite"></div>
<p class="credit">Illustrated winter terrain. Follow resort signs and closures. Map data © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a> via OpenSkiData (ODbL). Mapzen elevation, USGS imagery, Microsoft footprints.</p></div>
<div class="card plancard"><h3>Game plan</h3><ul class="tips" id="tips"></ul><p class="note" id="windline" hidden></p></div>

</div></section>

<section class="band" style="padding-top:0" id="grid-sec"><div class="wrap card">
<div class="fhead"><div><h3>Forecast</h3><p class="note">Five days in Pacific-time blocks: AM 6–10, Midday 10–2, PM 2–6, Night 6 PM–6 AM. Model median. Tap a day to jump to it, or a column for the detail and every model.</p></div>
<div class="snav"><button type="button" id="gprev" aria-label="Earlier">‹</button><button type="button" id="gnext" aria-label="Later">›</button></div></div>
<div class="gscroll" id="gscroll"><table class="grid5" id="grid5"></table></div>
<p class="gkey"><span><i class="k1"></i>Snow, darker is more</span><span><i class="k2"></i>Rain, above freezing, or freezing level over the village</span><span><i class="k3"></i>Now</span></p>
<div class="bdet" id="bdet" aria-live="polite"></div>
</div></section>
<section class="band" style="padding-top:0" id="maps-sec"><div class="wrap card">
<h3>Regional snow maps</h3><p class="note">Model-median snowfall across the Cascades, Inland Northwest and Panhandle, built from the same five-model data. Compare Schweitzer with the other mountains before you pick where to ski.</p>
<div class="tabs" id="smtabs" role="tablist"></div><div class="tabs" id="smmodels" role="group" aria-label="Model"></div>
<img id="smimg" class="smimg" alt="">
</div></section>
<section class="band" style="padding-top:0" id="ev-sec" hidden><div class="wrap card">
<div class="evhead"><h3>Coming up at Schweitzer</h3><span class="note">Every event the resort has posted. Swipe for the whole season.</span><span class="evnav"><button type="button" class="evb" data-d="-1" aria-label="Earlier">‹</button><button type="button" class="evb" data-d="1" aria-label="Later">›</button></span></div>
<div class="evs" id="evs"></div>
</div></section>
<section class="band" style="padding-top:0" id="lifts-sec"><div class="wrap card">
<div class="lghead"><h3>Lifts and grooming</h3><span class="note" id="lgupd"></span></div>
<div class="lg"><div><h4>Lifts</h4><ul class="lifts" id="lifts"></ul><p class="note" id="liftorder"></p><details class="srep"><summary>Today's snow report from Schweitzer</summary><p id="srep"></p></details></div>
<div><h4>Runs</h4><p class="note" style="margin:0 0 8px">Pick a chair (or tap one on the left), then filter. Which runs belong to each chair comes from the trail map.</p><div class="chips" id="chips" role="group" aria-label="Filter runs"></div><input class="search" id="search" type="search" placeholder="Find a run" aria-label="Find a run"><ul class="runs" id="runs"></ul></div></div>
<p class="note" id="lgfail" hidden>The lift and grooming feed didn't load on this run. Check <a href="https://www.schweitzer.com/mountain-info/mountain-report">Schweitzer's mountain report</a>.</p>
</div></section>


<section class="band" style="padding-top:0"><div class="wrap grid2">
<div class="card" style="grid-column:1/-1"><h3>Live cams</h3><p class="note">Check the zone you're targeting before you drive up. They open in YouTube or Roundshot, since this page can't play other sites' video.</p><ul class="cams" id="cams"></ul></div>
<div class="card"><h3>National Weather Service</h3><div id="afd"></div><details><summary>Point forecast near the village</summary><ul id="nws"></ul></details></div>
</div></section>

<section class="band" style="padding-top:0" id="avy-sec"><div class="wrap"><details class="card"><summary><span class="avsum">Avalanche: IPAC, Selkirk Mountains</span> <span id="avyhead"></span></summary>
<p class="note">This forecast covers the backcountry, including terrain beyond Schweitzer's boundary gates. Ski patrol manages avalanche risk inside the boundary. Read it as what the snowpack is doing, and as the rule for anything past the ropes.</p>
<div id="avy"></div>
</details></div></section>
<section class="band" style="padding-top:0" id="score-sec"><div class="wrap card"><h3>Model scorecard</h3><p class="note">Each morning the page logs every model's 24-hour summit snow forecast. The next day it grades them against the resort's 24-hour report.</p><div id="scorebox"></div></div></section>
<section class="band" style="padding-top:0"><div class="wrap"><details class="card"><summary>How this is made</summary>
<p>The model numbers come from Open-Meteo: ECMWF IFS (25 km), GFS global, HRRR (3 km, first 48 hours), Canadian GEM and German ICON. Each block shows the model median. "Show every model" breaks it out by model. Outback figures use the Outback base (3,960 ft), village figures use the village (4,700 ft), and summit figures use the top of Lakeview (6,389 ft). Each point uses its own grid cell, adjusted to its true elevation. The freezing level is worked out from the base and summit temperatures, so treat it as approximate. Gusts are model gusts at 10 m, not lift anemometer readings.</p>
<p>Verdicts follow fixed rules. Skip means rain at the village, median gusts of 55 mph or more, or an NWS wind alert. A powder day needs 6 inches or more overnight plus morning. Good needs 2 inches or more. Confidence comes from how far apart the models are on the day's total.</p>
<p>Best-snow ranking starts from new snow. It adds wind loading when ridge-level winds (800 hPa, about 6,400 ft) of more than 15 mph blow across available snow, from the evening before through 4 PM. Slopes facing away from the wind collect snow, and slopes facing into it get scoured. Rain crust takes points off zones that reach below the rain line. This is a rule of thumb from wind, aspect and temperature. It is not an observation.</p>
<p id="errs"></p></details></div></section>

<script type="application/json" id="data">__DATA__</script>
<script>
{
const D = JSON.parse(document.getElementById('data').textContent);
const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const VC = {"Powder day":"pow","Good":"good","Firm":"firm","Skip":"skip"};
const sn = (x) => x == null ? "—" : (x < 0.05 ? "0" : x.toFixed(1)) + "″";
const f0 = (x) => x == null ? "—" : Math.round(x) + "";
const fz = (x) => x == null ? "—" : (Math.round(x/100)*100).toLocaleString() + " ft" + (x < 3960 ? " (below base)" : "");
const ZN = Object.fromEntries(D.zones.map(z => [z.id, z]));
const RC = ["#8b5cf6","#ec4899","#2dd4bf","#6b6b7b","#6b6b7b"];
// After the lifts close (4 PM PT) today is done: the page leads with tomorrow, and today's tile turns into a recap.
const CLOSED = (() => { const p = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/Los_Angeles', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23'}).formatToParts(new Date()), g = t => (p.find(x => x.type === t) || {}).value;
  const day = g('year') + '-' + g('month') + '-' + g('day'); return D.report.length > 1 && (day > D.report[0].day || (day === D.report[0].day && +g('hour') >= 16)); })();
const LATE = (() => { const p = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/Los_Angeles', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23'}).formatToParts(new Date()), g = t => (p.find(x => x.type === t) || {}).value;
  return g('year') + '-' + g('month') + '-' + g('day') === D.report[0].day && +g('hour') >= 13; })();
const STALE = CLOSED && D.report[1] && new Intl.DateTimeFormat('en-CA', {timeZone: 'America/Los_Angeles'}).format(new Date()) >= D.report[1].day, EVE = CLOSED && !STALE;
let sel = CLOSED ? 1 : 0, showModels = false, hiZone = null;
try { const s = localStorage.getItem('schw-day'); if (s && +s < D.report.length && +s >= (CLOSED ? 1 : 0)) sel = +s; } catch (e) {}

$('gen').textContent = "Updated " + D.generated_label + " · 5 models, NWS, IPAC";
if (D.alerts.length) { $('alertbar').hidden = false; $('alertbar').textContent = "NWS alert for the resort: " + D.alerts.join(", "); }
if (D.errors.length) $('errs').textContent = "Sources that failed on this run: " + D.errors.join(", ") + ".";

const board = $('board');
const GW = s => s <= 1 ? 'Sucks' : s <= 3 ? 'Meh' : s <= 5 ? 'Decent' : s <= 7 ? 'Hell yes' : s <= 9 ? 'Send it' : 'Holy shit';
const GC = s => s <= 1 ? '#ff4d5e' : s <= 3 ? '#ff8a3d' : s <= 5 ? '#ffc53d' : s <= 7 ? '#2dd4bf' : s <= 9 ? '#a78bfa' : '#f472b6';
function buildBoard() {
  board.replaceChildren();
  D.report.forEach((r, i) => {
    const k = stokeScore(i), tsn = daySnow(i).snow, b = el('button', 'tile'); b.type = 'button'; b.style.setProperty('--c', GC(k.s));
    const tc = el('span','tc'); const nc = {High:3, Medium:2, Low:1}[r.conf] || 0; for (let q = 0; q < 3; q++) tc.append(el('i', q < nc ? 'on' : null)); tc.title = r.conf + ' confidence';
    b.setAttribute('aria-label', r.label + ': ' + k.s + ' out of 10, ' + GW(k.s) + ', ' + sn(tsn) + ', ' + r.conf + ' confidence');
    const g = el('b', 'tg'); g.append(String(k.s), el('small', null, '/10'));
    if (CLOSED && i === 0) b.classList.add('recap');
    b.append(el('span','dn', CLOSED && i === 0 ? 'Recap' : EVE && i === 1 ? 'Tmrw' : r.dow), el('span','dd',r.short), g, el('span','tw', GW(k.s)), el('span','ts', '❄ ' + sn(tsn)), tc);
    b.setAttribute('aria-pressed', i === sel);
    b.addEventListener('click', () => { pick(i); stoke(); });
    board.append(b);
  });
}

let selB = -1;
function firstOf(i) { const n = Date.now(), G = TL.filter(x => x.gday >= 0); let k = G.findIndex(x => x.gday === i && x.end > n); if (k < 0) k = G.findIndex(x => x.gday === i); return k; }
function jump(smooth) {
  const sc = $('gscroll'), t = $('grid5'), c = t.querySelector('td[data-i="' + selB + '"]'), lab = t.querySelector('tbody td'); if (!c) return;
  sc.scrollTo({left: Math.max(0, c.offsetLeft - (lab ? lab.offsetWidth : 0) - 4), behavior: smooth ? 'smooth' : 'auto'});
}
function pick(i) { sel = i; try { localStorage.setItem('schw-day', i); } catch (e) {} selB = firstOf(i); render(); grid5(); jump(true); stoke(); lede(); }
function pickB(k) { selB = k; const G = TL.filter(x => x.gday >= 0); if (G[k] && G[k].gday !== sel && G[k].gday < D.report.length) { sel = G[k].gday; try { localStorage.setItem('schw-day', sel); } catch (e) {} render(); stoke(); lede(); } grid5(); }
$('gprev').addEventListener('click', () => { const s = $('gscroll'); s.scrollBy({left: -(s.clientWidth * 0.7), behavior: 'smooth'}); });
$('gnext').addEventListener('click', () => { const s = $('gscroll'); s.scrollBy({left: s.clientWidth * 0.7, behavior: 'smooth'}); });
// Stoke lines: a pool per mood. The pick rotates with the calendar date and the day you're viewing,
// so it changes every morning and two days in the same mood never show the same line.
const SAY = {
  couch: ["Nothing's open. You're fucked. Couch.", "Zero runs. Go buy a new beanie and cry.", "Mountain's closed. Netflix and wax your skis.", "Nada. Zip. Go shovel your driveway, at least that's snow.",
    "Closed. Go stare longingly at the webcam like a weirdo.", "The lifts are napping. So should you.", "No chairs, no runs, no hope. Tune your skis and pray.", "Mountain's closed. Fire up PornHub and find a new kink.", "Zero runs. Perfect day to clear your browser history."],
  ribbon: ["White ribbon of death. This sucks ass.", "One groomer and a thousand Jerrys. Pass.", "Lap the ribbon, eat a burrito, go home.", "It's a skating rink with a chairlift. Enjoy.", "Bring your knee pads and lower your expectations.",
    "One run. Every gaper in Sandpoint. What could go wrong.", "A conga line with a lift ticket. Hard pass.", "It's less a ski day, more a hostage situation on a groomer."],
  ribbonRain: ["White ribbon of death in the rain. You're fucked.", "One run and it's raining. Who hurt you?", "Wet groomer laps. Bring a trash bag poncho.", "Rain on the ribbon. Hard pass, dude.",
    "One wet run. Mother Nature is trolling you personally.", "One wet run. Stay home and let PornHub teach you a new kink instead."],
  bed: ["Snooze button day. Mash it.", "Even the lifties are hungover.", "Go look at the lake from a warm couch.", "Stay in bed. It sucks.", "Hit snooze. Hit it again.", "Your skis don't want to go either.", "Not worth the gas money. Go back to sleep.", "Today's a hard no. Make pancakes.",
    "Your bed is softer than the snow. Stay there.", "Skip it. Even the ravens are taking a sick day.", "Save your knees for a day that deserves them.", "Total shit show. Stay in bed, open PornHub, find a new kink.", "Skip it. Spend the day exploring things you'll never tell your ski buddies about.", "This day is so bad your PornHub history is more exciting. Go make it worse."],
  wet: ["You'll be wetter than a Lake Pend Oreille dock.", "Rain gear day. Leave the good gloves at home.", "Wet, gross, sucks ass.", "Gore-Tex test day. You'll fail.", "Soggy as hell. Bring three pairs of gloves.", "Cascade concrete with a side of drizzle. Yum.", "Swamp skiing. Bring a snorkel.",
    "It's raining on a ski hill. Read that again.", "Pacific Northwest special: liquid snow. Gross.", "Raining on the hill. Stay home, close the blinds, get weird.", "Only thing getting wet today should be indoors. Draw your own conclusions."],
  meh: ["It's skiing. Shitty skiing is still skiing.", "Average as fuck. Bring a flask.", "Not epic. Not tragic. Just Tuesday energy.", "Meh. A shitty ski day still beats work.", "Groomer cruising and hot cocoa. Fine.", "Edges sharp, ego low. Go anyway.", "Not great, not terrible. Get some vert in.", "Corduroy and chill. It'll do.", "Low bar, but it clears it. Barely.",
    "Mid. Like your buddy's 'secret stash.'", "It's a participation trophy of a ski day.", "Skiable. That's the nicest thing anyone will say about it.", "Your Instagram won't care, but your legs might."],
  laps: ["Not bad. Better than your inbox.", "Ski a few, eat a burger, call it a win.", "Worth a few laps. Don't get your hopes up.", "Decent. Not life changing, but decent.", "Sneak out for a few hours. Nobody will notice.", "Some soft turns out there if you look.", "Solid B-minus day. Go earn the beer.",
    "Good enough to lie about at the bar later.", "Long lunch energy. Tell your boss it's a 'site visit.'", "Not a hero day, but you'll look like one on the groomers."],
  good: ["Wake up, it's game day.", "Good enough to fake a dentist appointment.", "Hell yeah. Get after it.", "Wax up, it's on.", "Pow turns are happening. Don't be late.", "Rope drop or regret it.", "This is the good shit. Send it.",
    "If you're reading this in the lift line, respect.", "Your excuses are weaker than the snowpack. Go.", "Leave the laptop. Bring the snack bag."],
  sick: ["Phone in a sick day, put on your goggles.", "Your PTO was made for this.", "Call in sick, you degenerate.", "Fake a cough. Grab your skis.", "Your boss will understand. Probably.", "Face shots incoming. Cancel everything.", "Tell work your grandma died. Again.",
    "Cough twice on the 7 AM call. Hang up. Drive.", "Out of office: 'family emergency.' Family = snow.", "Your boss skis too. They'll be in the line ahead of you."],
  epic: ["Holy shit. Blower day. Sell the car.", "Snorkel day. Clear your calendar for a week.", "Bottomless. You will cry happy tears.", "Quit your job. This is the one.", "Legendary. Tell your grandkids about it.",
    "This is why you live in North Idaho. Go.", "Divorce-level powder. Worth it."]
};
// 12/16 Ryan: more sass.
SAY.couch.push("Lifts are closed. Go yell at a cloud. It's the only thing up there working.", "Nothing's spinning. Take your skis on a walk around the block like a sad dog.");
SAY.ribbon.push("One run open. It's less skiing, more waiting in line with extra steps.", "The ribbon is open. So is the bar. Choose wisely.");
SAY.bed.push("Even the snowcat driver called in sick.", "Skiing today is like dating your ex. You know how it ends.", "Conditions are so bad your skis filed a restraining order.", "It's worse than a soggy sandwich. Stay home, get weird, tell no one.");
SAY.wet.push("Rain on snow. Like pissing in the pool, but the whole mountain did it.", "Wetter than a Sandpoint bachelorette party. Stay inside.");
SAY.meh.push("It's fine. Like a lukewarm Rainier. You'll drink it, you won't love it.", "Mediocre, but so is your carving. Fair fight.", "Groomers and good vibes. Lower the bar and you'll clear it.", "Nobody's posting this one. Ski it anyway.");
SAY.laps.push("A solid 'eh, why not.' Your desk chair won't notice you left.", "Fun enough to ditch your Zoom. Mute yourself and go.", "Good enough. Like gas station sushi on a road trip.");
SAY.good.push("Grab your shit and go. The Jerrys are already in the lot.", "It's good. Tell your boss the Wi-Fi died.", "Sharpen your edges and your excuses.", "Real snow, real turns, real reason to lie to your boss.");
SAY.sick.push("Somebody's grandma is about to die. Again. Tragic.", "Your PTO balance just got a hard-on.", "Text your boss from the lift line. Bold move. Respect.");
SAY.epic.push("Clear your schedule, your marriage, and your conscience.", "Face shots so deep you'll need a snorkel and a cigarette after.", "You'll be telling this story at Pucci's until you die.");
// 12/26 Ryan: lines about PTO, bosses and desks only make sense on a workday. Weekends and holidays drop them.
const WORKRX = /\b(raspy voice|zoom|inbox|laptop|your job|phone in sick|sneak out|PTO|sick day|sick voice|call(ed|ing)? in sick|phone in a sick|fake (the plague|cough)|boss|cowork\w*|desk|meeting|vacation day|HR\b|emails?|spreadsheets?|out of office|clock in|office|paycheck|grandma died|Monday-morning|sniffle|dentist|stuck behind a semi|tell work|at work|beats work|go to work|worked today|work you)/i;
function offDay(iso) {
  if (!iso) return false; const d = new Date(iso + 'T12:00:00Z'), dw = d.getUTCDay(), m = d.getUTCMonth() + 1, dd = d.getUTCDate();
  const nth = (mon, wd, n) => { let c = 0; for (let k = 1; k <= 31; k++) { const x = new Date(Date.UTC(d.getUTCFullYear(), mon - 1, k)); if (x.getUTCMonth() !== mon - 1) break; if (x.getUTCDay() === wd && ++c === n) return k; } return -1; };
  return dw === 0 || dw === 6 || (m === 12 && (dd === 24 || dd === 25 || dd === 31)) || (m === 1 && dd === 1) || (m === 1 && dd === nth(1, 1, 3)) || (m === 2 && dd === nth(2, 1, 3)) || (m === 11 && dd === nth(11, 4, 4)) || (m === 5 && dw === 1 && dd > 24) || (m === 7 && dd === 4) || (m === 9 && dd === nth(9, 1, 1));
}
function wk(P, iso) { if (!offDay(iso)) return P; const f = P.filter(l => !WORKRX.test(typeof l === 'function' ? l.toString() : l)); return f.length ? f : P; }
// 12/26 Ryan: no two days on the page get the same line. Each pick skips lines already given to another day, and sticks once made.
const _uq = {};
function uniq(tag, P, start, i) {
  const M = _uq[tag] || (_uq[tag] = {});
  if (M[i] && P.includes(M[i])) return M[i];
  const used = new Set(Object.entries(M).filter(([j]) => +j !== i).map(([, v]) => v));
  for (let n = 0; n < P.length; n++) { const c = P[(start + n) % P.length]; if (!used.has(c)) return (M[i] = c); }
  return (M[i] = P[start % P.length]);
}
// 12/29 Ryan: 15 sayings for every Stoke number, 0 to 10, approved for the website. Ribbon, rain and wet-snow lines still win,
// because they say why the day is bad. SAYN_APP is the app's version (Apple 1.4.3: no heavy-drinking lines); the app
// keeps the old SAY pools until the app thread flips APP_SAYN after the age rating is set.
// 12/29 Ryan: app goes 18+, so SAYN_APP only swaps the heavy-drinking lines (Apple 1.4.3 at any rating). 5 raunchier lines per score added for both.
const SAYN = [["Nothing's open. You're fucked. Couch.", "Zero chairs spinning. Go shovel your driveway, at least that's snow.", "Mountain's closed. Stare at the webcam like a creep.", "No lifts, no runs, no hope. Wax your skis and weep.", "Closed. Sweatpants, Netflix and a deep sense of betrayal.", "The lifts are napping. Take the hint.", "Mountain's shut. Fire up PornHub and find a new kink.", "Zero runs. Great day to clear your browser history.", "Nothing's open. Walk your skis around the block like a sad dog.", "Closed. Go yell at a cloud, it's the only thing up there working.", "The mountain's closed and so is your future. Day drink.", "No chairs today. Tune your skis, tune your liver.", "Shut down. Even the ravens drove to Spokane.", "Nothing spinning but your head. Back to bed.", "Closed. Go ski the frozen aisle at Costco.", "Mountain's closed. Your ex is getting more action than the lifts.", "No lifts. Stay in bed and make it worth it.", "Zero runs. Finally text back that Tinder match.", "Closed. The only thing getting ridden today is your couch.", "Nothing's open. Netflix, chill, and zero skiing."],
  ["Stay in bed. It sucks.", "Total shit show. Mash snooze until spring.", "Not worth the gas money. Go back to sleep.", "Your bed is softer than the snow. Stay there.", "Even the lifties are calling in hungover.", "Conditions are so bad your skis filed a restraining order.", "Skiing today is like texting your ex. You know how it ends.", "Total dogshit. Open PornHub, find a new kink, tell no one.", "This day is so bad your browser history is more exciting.", "Hard no. Make pancakes and question your life choices.", "You'd have more fun getting a root canal at Costco.", "Ice, wind and regret. Pass.", "The mountain is closed for business, emotionally.", "Save your knees for a day that isn't a dumpster fire.", "Even the snowcat driver is already drinking.", "Conditions are drier than your love life.", "Stay in bed. Somebody in there will appreciate you more than the mountain.", "Hardpack and no foreplay. Pass.", "Skiing today is a bad hookup. Quick, painful, regret by noon.", "The mountain has a headache. Don't push it."],
  ["Skip it. Even the ravens took the day off.", "Hard pass. This day smells like a wet dog in a Subaru.", "Shitty. Bring a flask and drop your expectations through the floor.", "Two out of ten, and that's being generous.", "It's skiing the way warm Busch Light is beer. Technically.", "Go if you hate yourself. Stay home if you love yourself.", "Boilerplate and broken dreams. Pucci's opens at 11.", "Your edges will scream. So will you.", "Sad laps for sad people. You know who you are.", "Ski it once for the shame, then bail to the bar.", "This day sucks harder than a shop vac.", "Cheaper to stay home and throw ice cubes at your own shins.", "Not even worth the selfie at the summit sign.", "Go get hammered at Taps and lie about how good it was.", "Two laps max, then a stool and a pitcher. Doctor's orders.", "Ice so hard it's basically a chastity belt.", "Two out of ten. Like sex with socks on. Technically counts.", "You'll get more action at Pucci's than on the hill.", "Firm enough to bounce a quarter off, and not in the fun way.", "Hard and unforgiving. Save it for the bedroom."],
  ["It's skiing. Shitty skiing is still skiing.", "Average as fuck. Bring a flask.", "Mid. Like your buddy's 'secret stash.'", "A participation trophy of a ski day.", "Skiable. That's the nicest thing anyone will say about it.", "Like a lukewarm Rainier. You'll drink it, you won't love it.", "Corduroy and chill. It'll do.", "Low bar, and it barely clears it.", "Not great, not terrible. Get some vert and shut up.", "Groomers and good vibes. Lower the bar and step over it.", "Mediocre, but so is your carving. Fair fight.", "Nobody's posting this one. Ski it anyway.", "Meh. A shitty ski day still beats the office.", "The missionary position of ski days. Gets the job done.", "Bland as hotel coffee. Still caffeine.", "Like a quickie. Short, fine, nobody's bragging.", "Get in, get off, go home. Groomers only.", "Meh. Fake it till you make it, like you do at home.", "Lukewarm and a little sticky, like the hot tub at the end of spring break.", "It's a pity lap kind of day. You know all about those."],
  ["Not bad. Better than your inbox.", "Ski a few, eat a burger, call it a win.", "Worth a few laps. Don't get your hopes up.", "Some soft turns out there if you look.", "Good enough to lie about at the bar later.", "Gas station sushi of ski days. Sketchy but satisfying.", "B-minus. Your mom would still put it on the fridge.", "Decent enough to put pants on for.", "Not a hero day, but the groomers will make you look like one.", "Fun if you don't overthink it. So don't.", "A solid 'eh, fuck it, why not.'", "Like a first date at Applebee's. Pleasant, forgettable, you might get lucky.", "Ski till lunch, then hunt for sunshine and a beer.", "A few laps, then the hot tub. Respectable.", "Mostly fine. Your knees will thank you.", "Not bad. Like a second date. Things might happen.", "Soft spots out there if you're patient and gentle.", "Buy the mountain a drink and see where it goes.", "Good enough to take home, not good enough to introduce to your mom.", "Foreplay day. The good stuff comes later in the week."],
  ["Decent. Not life-changing, but decent.", "Sneak out for a few hours. Nobody will notice.", "Ski it, earn the burger, skip the salad.", "Middle of the road, and the road's pretty fun.", "Mute the Zoom and go. Nobody's watching anyway.", "Fun enough to call your buddy, not fun enough to call your mom.", "Find the soft stuff and keep your mouth shut about it.", "Coin-flip day that landed on 'fuck it, go.'", "Not a powder day, but no reason to be a whiny little shit about it.", "Smooth enough to make you think you're good. You're not.", "Pack a lunch, take your time, ski like a grown-up.", "Half-decent. Like the chili at the Yurt.", "You'll grin a couple times. Count them.", "Respectable. Nobody's writing songs about it.", "Good, not great. Like a three-beer buzz.", "Ski it like a booty call. Show up, have fun, leave before it gets weird.", "The mountain's giving mixed signals. Go find out.", "Half-decent. Like a hot tub with strangers. Fun if you don't think about it.", "A one-night stand you'd actually call again.", "It'll put a little bounce in your step and a little ache in your thighs."],
  ["Hell yeah. Get after it.", "Wax up, it's on.", "This one's worth putting real pants on for.", "Good enough to fake a dentist appointment.", "Grab your shit and go. The Jerrys are already in the lot.", "Sharpen your edges and your excuses.", "Real turns out there. Quit scrolling.", "Pucci's can wait. Go ski.", "Better than average and twice as fun as your job.", "Leave the laptop. Bring the snack bag.", "Rope drop or regret it.", "Your thighs are about to file a complaint. Good.", "Get up there and put a smile on that ugly face.", "Solid. Ski hard, drink harder.", "Above average, like your ego on a groomer.", "The mountain's flirting. Flirt back.", "Good enough to cancel your Hinge date.", "It's getting steamy up there. Go see.", "Ride it hard and don't apologize.", "Sweaty goggles, shaky legs, big grin. You know the drill."],
  ["Wake up, it's game day.", "This is the good shit. Send it.", "If you're reading this in the lift line, respect.", "Your excuses are weaker than the snowpack. Go.", "Pow turns are happening. Don't be late.", "Get there early or eat the Jerrys' leftovers.", "Text the crew: first chair or you're dead to me.", "Stoke's up. So is your blood pressure. Go.", "You'll be grinning like an idiot by 10 AM.", "Leave the dog, leave the dishes, leave the guilt.", "Fresh enough to make your knees forget how old they are.", "This one gets a beer and a high five.", "Ski like you stole something.", "Absolute hoot. Hoot responsibly. Or don't.", "This day's got some fucking teeth. Bite back.", "Pow turns so good you'll make noises in the lift line.", "Get there early. The good stuff goes fast, kind of like you.", "This one leaves you sweaty, sore and smiling.", "Tell your partner you'll be home late and satisfied.", "Wet dreams are for spring. This is the dry, fluffy kind."],
  ["Phone in sick, put on your goggles.", "Face shots incoming. Cancel everything.", "Fake a cough. Grab your skis.", "Your boss skis too. They'll be in line ahead of you.", "Call in sick, you degenerate.", "Practice your raspy voice. Hang up. Drive.", "Out of office: 'family emergency.' Family = snow.", "Big day. Big snow. Big dumb grin.", "This is the stuff that ruins marriages. Worth it.", "Beat the Spokane mob to the lot or cry in traffic.", "Pow so good you'll forget your kids' names.", "Cancel brunch. Brunch is for people who hate powder.", "Deep enough to make a grown man giggle.", "You'll need a cigarette after this one, and you don't even smoke.", "The mountain's putting out. Don't leave it hanging.", "Deep enough you'll need a safe word.", "Every lap is a happy ending.", "Ski till your legs shake. Then go one more.", "The mountain's in the mood. Don't be the one who falls asleep.", "Face shots so good you'll forget your partner's name."],
  ["Snorkel day. Clear your calendar.", "Bottomless. You'll cry happy tears.", "Divorce-level powder. Worth it.", "Clear your schedule, your marriage and your conscience.", "Face shots so deep you'll need a snorkel and a smoke after.", "Sell the car. Buy a pass. Move here.", "This is why you live in North Idaho. Go.", "Ditch the kids at grandma's and don't look back.", "You'll be telling this one at Pucci's until you die.", "Holy shit. Holy shit. Holy shit.", "Stoke so high you'll need a ride home.", "Miss this and you lose the right to bitch all season.", "Deeper than your excuses and twice as fun.", "Powder so good it should come with a warning label.", "Blower so light you'll swear you're flying. You're not. Watch the trees.", "Deep, soft and begging for it. The snow, you pervert.", "This is the stuff you'll be moaning about for weeks.", "Tell your partner you're seeing someone. Their name is Schweitzer.", "So deep you'll need a cigarette and a cuddle.", "Bottomless and not one bit shy. Go get some."],
  ["Holy shit. Blower day. Sell the car.", "Quit your job. This is the one.", "Legendary. Tell your grandkids, then lie and make it deeper.", "Ten. Ten. Fucking ten. Go.", "The greatest day of your miserable life. Act like it.", "Bottomless blower. Bring a snorkel and spare underwear.", "You'll need a therapist and a chiropractor after this.", "This is the day they put on the brochure. Be in it.", "Burn every sick day you have. Burn the ones you don't.", "Snow so deep the chairlift is jealous.", "Mother Nature just went full send. Match her energy.", "Drop everything. Literally. Leave it on the floor.", "This is the one they'll mention at your funeral.", "Ten out of ten. Your knees will hate you. Your soul won't.", "Not on first chair? You're dead to us.", "Ten. Better than your best sex, and it lasts all day.", "Snow so good it should come with a safe word.", "This is the day you'll think about in the shower for years.", "Call your partner and say you met someone. It's the Bowl.", "The mountain is wide open and wants you bad. Go."]];
const SAYN_APP = [["Nothing's open. You're fucked. Couch.", "Zero chairs spinning. Go shovel your driveway, at least that's snow.", "Mountain's closed. Stare at the webcam like a creep.", "No lifts, no runs, no hope. Wax your skis and weep.", "Closed. Sweatpants, Netflix and a deep sense of betrayal.", "The lifts are napping. Take the hint.", "Mountain's shut. Fire up PornHub and find a new kink.", "Zero runs. Great day to clear your browser history.", "Nothing's open. Walk your skis around the block like a sad dog.", "Closed. Go yell at a cloud, it's the only thing up there working.", "The mountain's closed and so is your future. Day drink.", "No chairs today. Tune your skis and your attitude.", "Shut down. Even the ravens drove to Spokane.", "Nothing spinning but your head. Back to bed.", "Closed. Go ski the frozen aisle at Costco.", "Mountain's closed. Your ex is getting more action than the lifts.", "No lifts. Stay in bed and make it worth it.", "Zero runs. Finally text back that Tinder match.", "Closed. The only thing getting ridden today is your couch.", "Nothing's open. Netflix, chill, and zero skiing."],
  ["Stay in bed. It sucks.", "Total shit show. Mash snooze until spring.", "Not worth the gas money. Go back to sleep.", "Your bed is softer than the snow. Stay there.", "Even the lifties are calling in hungover.", "Conditions are so bad your skis filed a restraining order.", "Skiing today is like texting your ex. You know how it ends.", "Total dogshit. Open PornHub, find a new kink, tell no one.", "This day is so bad your browser history is more exciting.", "Hard no. Make pancakes and question your life choices.", "You'd have more fun getting a root canal at Costco.", "Ice, wind and regret. Pass.", "The mountain is closed for business, emotionally.", "Save your knees for a day that isn't a dumpster fire.", "Even the snowcat driver is already drinking.", "Conditions are drier than your love life.", "Stay in bed. Somebody in there will appreciate you more than the mountain.", "Hardpack and no foreplay. Pass.", "Skiing today is a bad hookup. Quick, painful, regret by noon.", "The mountain has a headache. Don't push it."],
  ["Skip it. Even the ravens took the day off.", "Hard pass. This day smells like a wet dog in a Subaru.", "Shitty. Bring a flask and drop your expectations through the floor.", "Two out of ten, and that's being generous.", "It's skiing the way warm Busch Light is beer. Technically.", "Go if you hate yourself. Stay home if you love yourself.", "Boilerplate and broken dreams. Pucci's opens at 11.", "Your edges will scream. So will you.", "Sad laps for sad people. You know who you are.", "Ski it once for the shame, then bail to the bar.", "This day sucks harder than a shop vac.", "Cheaper to stay home and throw ice cubes at your own shins.", "Not even worth the selfie at the summit sign.", "Go hide at Taps and lie about how good it was.", "Two laps max, then a burger. Doctor's orders.", "Ice so hard it's basically a chastity belt.", "Two out of ten. Like sex with socks on. Technically counts.", "You'll get more action at Pucci's than on the hill.", "Firm enough to bounce a quarter off, and not in the fun way.", "Hard and unforgiving. Save it for the bedroom."],
  ["It's skiing. Shitty skiing is still skiing.", "Average as fuck. Bring a flask.", "Mid. Like your buddy's 'secret stash.'", "A participation trophy of a ski day.", "Skiable. That's the nicest thing anyone will say about it.", "Like a lukewarm Rainier. You'll drink it, you won't love it.", "Corduroy and chill. It'll do.", "Low bar, and it barely clears it.", "Not great, not terrible. Get some vert and shut up.", "Groomers and good vibes. Lower the bar and step over it.", "Mediocre, but so is your carving. Fair fight.", "Nobody's posting this one. Ski it anyway.", "Meh. A shitty ski day still beats the office.", "The missionary position of ski days. Gets the job done.", "Bland as hotel coffee. Still caffeine.", "Like a quickie. Short, fine, nobody's bragging.", "Get in, get off, go home. Groomers only.", "Meh. Fake it till you make it, like you do at home.", "Lukewarm and a little sticky, like the hot tub at the end of spring break.", "It's a pity lap kind of day. You know all about those."],
  ["Not bad. Better than your inbox.", "Ski a few, eat a burger, call it a win.", "Worth a few laps. Don't get your hopes up.", "Some soft turns out there if you look.", "Good enough to lie about at the bar later.", "Gas station sushi of ski days. Sketchy but satisfying.", "B-minus. Your mom would still put it on the fridge.", "Decent enough to put pants on for.", "Not a hero day, but the groomers will make you look like one.", "Fun if you don't overthink it. So don't.", "A solid 'eh, fuck it, why not.'", "Like a first date at Applebee's. Pleasant, forgettable, you might get lucky.", "Ski till lunch, then hunt for sunshine and a beer.", "A few laps, then the hot tub. Respectable.", "Mostly fine. Your knees will thank you.", "Not bad. Like a second date. Things might happen.", "Soft spots out there if you're patient and gentle.", "Buy the mountain a drink and see where it goes.", "Good enough to take home, not good enough to introduce to your mom.", "Foreplay day. The good stuff comes later in the week."],
  ["Decent. Not life-changing, but decent.", "Sneak out for a few hours. Nobody will notice.", "Ski it, earn the burger, skip the salad.", "Middle of the road, and the road's pretty fun.", "Mute the Zoom and go. Nobody's watching anyway.", "Fun enough to call your buddy, not fun enough to call your mom.", "Find the soft stuff and keep your mouth shut about it.", "Coin-flip day that landed on 'fuck it, go.'", "Not a powder day, but no reason to be a whiny little shit about it.", "Smooth enough to make you think you're good. You're not.", "Pack a lunch, take your time, ski like a grown-up.", "Half-decent. Like the chili at the Yurt.", "You'll grin a couple times. Count them.", "Respectable. Nobody's writing songs about it.", "Good, not great. Like a three-beer buzz.", "Ski it like a booty call. Show up, have fun, leave before it gets weird.", "The mountain's giving mixed signals. Go find out.", "Half-decent. Like a hot tub with strangers. Fun if you don't think about it.", "A one-night stand you'd actually call again.", "It'll put a little bounce in your step and a little ache in your thighs."],
  ["Hell yeah. Get after it.", "Wax up, it's on.", "This one's worth putting real pants on for.", "Good enough to fake a dentist appointment.", "Grab your shit and go. The Jerrys are already in the lot.", "Sharpen your edges and your excuses.", "Real turns out there. Quit scrolling.", "Pucci's can wait. Go ski.", "Better than average and twice as fun as your job.", "Leave the laptop. Bring the snack bag.", "Rope drop or regret it.", "Your thighs are about to file a complaint. Good.", "Get up there and put a smile on that ugly face.", "Solid. Ski hard, brag harder.", "Above average, like your ego on a groomer.", "The mountain's flirting. Flirt back.", "Good enough to cancel your Hinge date.", "It's getting steamy up there. Go see.", "Ride it hard and don't apologize.", "Sweaty goggles, shaky legs, big grin. You know the drill."],
  ["Wake up, it's game day.", "This is the good shit. Send it.", "If you're reading this in the lift line, respect.", "Your excuses are weaker than the snowpack. Go.", "Pow turns are happening. Don't be late.", "Get there early or eat the Jerrys' leftovers.", "Text the crew: first chair or you're dead to me.", "Stoke's up. So is your blood pressure. Go.", "You'll be grinning like an idiot by 10 AM.", "Leave the dog, leave the dishes, leave the guilt.", "Fresh enough to make your knees forget how old they are.", "This one gets a beer and a high five.", "Ski like you stole something.", "Absolute hoot. Hoot responsibly. Or don't.", "This day's got some fucking teeth. Bite back.", "Pow turns so good you'll make noises in the lift line.", "Get there early. The good stuff goes fast, kind of like you.", "This one leaves you sweaty, sore and smiling.", "Tell your partner you'll be home late and satisfied.", "Wet dreams are for spring. This is the dry, fluffy kind."],
  ["Phone in sick, put on your goggles.", "Face shots incoming. Cancel everything.", "Fake a cough. Grab your skis.", "Your boss skis too. They'll be in line ahead of you.", "Call in sick, you degenerate.", "Practice your raspy voice. Hang up. Drive.", "Out of office: 'family emergency.' Family = snow.", "Big day. Big snow. Big dumb grin.", "This is the stuff that ruins marriages. Worth it.", "Beat the Spokane mob to the lot or cry in traffic.", "Pow so good you'll forget your kids' names.", "Cancel brunch. Brunch is for people who hate powder.", "Deep enough to make a grown man giggle.", "You'll need a cigarette after this one, and you don't even smoke.", "The mountain's putting out. Don't leave it hanging.", "Deep enough you'll need a safe word.", "Every lap is a happy ending.", "Ski till your legs shake. Then go one more.", "The mountain's in the mood. Don't be the one who falls asleep.", "Face shots so good you'll forget your partner's name."],
  ["Snorkel day. Clear your calendar.", "Bottomless. You'll cry happy tears.", "Divorce-level powder. Worth it.", "Clear your schedule, your marriage and your conscience.", "Face shots so deep you'll need a snorkel and a smoke after.", "Sell the car. Buy a pass. Move here.", "This is why you live in North Idaho. Go.", "Ditch the kids at grandma's and don't look back.", "You'll be telling this one at Pucci's until you die.", "Holy shit. Holy shit. Holy shit.", "Stoke so high you'll need a ride home.", "Miss this and you lose the right to bitch all season.", "Deeper than your excuses and twice as fun.", "Powder so good it should come with a warning label.", "Blower so light you'll swear you're flying. You're not. Watch the trees.", "Deep, soft and begging for it. The snow, you pervert.", "This is the stuff you'll be moaning about for weeks.", "Tell your partner you're seeing someone. Their name is Schweitzer.", "So deep you'll need a cigarette and a cuddle.", "Bottomless and not one bit shy. Go get some."],
  ["Holy shit. Blower day. Sell the car.", "Quit your job. This is the one.", "Legendary. Tell your grandkids, then lie and make it deeper.", "Ten. Ten. Fucking ten. Go.", "The greatest day of your miserable life. Act like it.", "Bottomless blower. Bring a snorkel and spare underwear.", "You'll need a therapist and a chiropractor after this.", "This is the day they put on the brochure. Be in it.", "Burn every sick day you have. Burn the ones you don't.", "Snow so deep the chairlift is jealous.", "Mother Nature just went full send. Match her energy.", "Drop everything. Literally. Leave it on the floor.", "This is the one they'll mention at your funeral.", "Ten out of ten. Your knees will hate you. Your soul won't.", "Not on first chair? You're dead to us.", "Ten. Better than your best sex, and it lasts all day.", "Snow so good it should come with a safe word.", "This is the day you'll think about in the shower for years.", "Call your partner and say you met someone. It's the Bowl.", "The mountain is wide open and wants you bad. Go."]];
const APP_SAYN = true;
const APP_BAR_SKIP = /Drink your feelings/;
function sayIt(k, i, sc) {
  const app = typeof window !== 'undefined' && window.__app, over = /^(ribbon|ribbonRain|wet)$/.test(k), n = k === 'couch' ? 0 : sc;
  const pool = over || n == null ? SAY[k] : app ? (APP_SAYN ? SAYN_APP[n] : SAY[k]) : SAYN[n];
  const P = wk(pool, (D.report[i] || {}).day), d0 = new Date(D.report[0].day + 'T12:00:00'), doy = Math.floor((d0 - new Date(d0.getFullYear(), 0, 0)) / 864e5);
  return uniq('say', P, doy * 3 + i, i);
}
// Bail-out spots for shit days (names from schweitzer.com's restaurant list). The Yurt (Rowdy Grouse) and Sky House
// sit up the hill, so today they only show when an upper lift is actually running.
const BARS = {
  low: ["Go drink at Pucci's.", "Pucci's Pub. You know what to do.", "Bail to Taps Bar and lie about how good it was.", "Taps Bar, now. Beer beats skiing this.", "Powder Hound Pizza and a pitcher. Day saved.", "Two laps, then a stool at Pucci's.", "Go eat your feelings at Gourmandie.", "Taps Bar has beer and no ice. Do the math.", "Pizza at Powder Hound beats crust at Schweitzer.", "Pucci's, a burger, and pretend it was epic."],
  up: ["It's a Yurt day. Drink your feelings at the Rowdy Grouse.", "Yurt day. Beers at the Rowdy Grouse, maybe a lap after.", "Ride up for the view, drink at Sky House, ski down once."]
};
function barTip(i, salt) {
  const L = i === 0 && D.resort ? liftsNow() : null, P = BARS.low.concat(!L || L.up.length ? BARS.up : []).filter(l => !(window.__app && APP_SAYN && APP_BAR_SKIP.test(l)));
  const d0 = new Date(D.report[0].day + 'T12:00:00'), doy = Math.floor((d0 - new Date(d0.getFullYear(), 0, 0)) / 864e5);
  return P[(doy * 5 + i * 2 + (salt || 0)) % P.length];
}

// ---- Live inputs shared by every output (all recomputed from the latest feed pull) ----
function reportInfo() {
  const R = D.resort; if (!R || !R.report) return null;
  const txt = R.report.replace(/\s+/g, ' ').trim();
  const re = /((?:[A-Z][a-z]+day,? )?(?:\d{1,2}\/\d{1,2},? )?\d{1,2}(?::\d\d)?\s?[ap]\.?m\.? update:)/i;
  const split = t => { const bits = t.split(new RegExp(re.source, 'gi')), u = [];
    for (let k = 0; k < bits.length; k++) { const b = bits[k].trim(); if (!b) continue; if (re.test(b) && b.endsWith(':')) { u.push([b.replace(/:$/, ''), (bits[k + 1] || '').trim()]); k++; } else if (!u.length) u.push(['', b]); } return u; };
  const ups = split(txt);
  // Earlier versions of today's report (kept by the build): a later update that drops the inches can't erase them.
  const allUps = ups.concat(...(R.report_history || []).slice().reverse().map(t => split(t.replace(/\s+/g, ' ').trim())));
  const first = ups[0] || ['', txt], body = first[1].split(/Mountain Deals:/i)[0].trim(), main = txt.split(/Mountain Deals:|As a friendly reminder/i)[0].toLowerCase();
  const base = n => n.replace(/\s*\((lower|middle|upper)\)$/i, ''), openN = [...new Set(R.trails.filter(t => t.status === 'open').map(t => base(t.name)))];
  // 12/19: only names in a sentence that says it opens (today), not every run the report mentions ("Cruise Gypsy..." isn't an opening).
  const liftN = R.lifts.filter(l => l.status === 'open' || l.status === 'scheduled').map(l => l.name);
  const opSents = body.split(/(?<=[.!?])\s+/).filter(t => /\b(open(s|ing|ed)?|debut\w*|(now|is|are) (spinning|turning|running|cranking))\b/i.test(t) && (/\btoday\b/i.test(t) || !new RegExp('\\b(tomorrow|next week|soon|' + ['sunday','monday','tuesday','wednesday','thursday','friday','saturday'].filter(w => w !== new Date(D.report[0].day + 'T12:00:00Z').toLocaleDateString('en-US', {weekday: 'long', timeZone: 'UTC'}).toLowerCase()).join('|') + ')\\b', 'i').test(t)));  // 12/26: "Stella is spinning. The T-Bar is turning"
  const esc = n => n.replace(/[.*+?^${}()|[\]\\']/g, '.'), short = n => n.replace(/\s+(Express|Quad|Triple|Double|T-Bar|Chair)$/i, '');
  const named = [...new Set([...liftN, ...openN].filter(n => n.length > 3 && opSents.some(t => new RegExp('\\b' + esc(short(n)) + '\\b', 'i').test(t) || (/T-Bar$/i.test(n) && /\bthe T-Bar\b/i.test(t)))))];
  // New snow the resort reports in words ("an inch of new snow on the village stake", "picked up 2”", "just a dusting"),
  // from today's newest update only, sentence by sentence. Skips recaps ("we reported 4 inches yesterday") and forecasts.
  let newIn = null, newWhere = null, newUpd = null, newTop = null, newVil = null;
  if (String(R.updated || '').slice(0, 10) === D.report[0].day) {
    const W = {one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, fifteen: 15, eighteen: 18, twenty: 20};
    const md = (() => { const d = new Date(D.report[0].day + 'T12:00:00Z'); return (d.getUTCMonth() + 1) + '/' + d.getUTCDate(); })();
    const seen = new Set();
    for (const [hdr, body0] of allUps) {
      if (seen.has(hdr + body0.slice(0, 40))) continue; seen.add(hdr + body0.slice(0, 40));
      // stop at an update stamped with another date (yesterday's text left in the report)
      const dm = /(\d{1,2})\/(\d{1,2})/.exec(hdr + ' ' + body0.slice(0, 20)); if (dm && dm[1] + '/' + dm[2] !== md) break;
      // 12/27: judge clauses, not whole sentences: "cleared 3 inches at 3 p.m. yesterday, and then 5 more inches fell overnight" is 5 new.
      const sents = body0.split(/Mountain Deals:|As a friendly reminder/i)[0].replace(/\b([ap])\.m\./gi, '$1m').split(/(?<=[.!?])\s+/).flatMap(t => t.split(/,?\s+(?:and then|then|but then)\s+|;\s+/i));
      let yCtx = false;  // 12/16: "Yesterday was one for the brave. The storm added another 4 inches..." is a recap, not overnight
      for (const st of sents) {
        if (/\byesterday\b/i.test(st)) yCtx = true;
        if (yCtx && !/\b(overnight|last night|this morning|since the lifts closed|since close)\b/i.test(st)) continue;
        if (/\b(storm total|total|season)\b/i.test(st) && !/\b(overnight|last night|this morning)\b/i.test(st)) continue;
        if (/\b(yesterday|weekend|last week|this week|season|expect(ing|ed)?|forecast\w*|predicted|next \d+ days|over the next|storm (warning|watch)|tonight|tomorrow|could|might|calling for)\b/i.test(st)) continue;
        if (!/\b(stake|overnight|last night|new|fresh|picked up|since|storm|this morning|on the ground|fell|dropped|up top|so far|dumping)\b/i.test(st)) continue;
        // 12/25: "another 4” overnight, bringing the 24-hour snow total to 9”" is 4 new: drop the running-total clause.
        const st0 = st.replace(/,?\s*\b(bringing|which brings|making it|for an? (?:\d+[- ]hour |storm |new )?total)\b.*$/i, '').replace(/\b(?:\d+[- ]hour |storm |snow )*totals? (?:of|to|is|at)\b.*$/i, '');
        let v = null; const ms = [...st0.matchAll(/(\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|eighteen|twenty)\s*(?:more\s+|new\s+|fresh\s+)?(?:"|”|″|''|-?\s?inch(?:es)?)/gi)];
        if (ms.length) v = Math.max(...ms.map(m => isNaN(+m[1]) ? W[m[1].toLowerCase()] : +m[1]));
        else if (/\b(an|one) inch\b/i.test(st)) v = 1; else if (/\bhalf an inch\b/i.test(st)) v = 0.5; else if (/\b(dusting|skiff|trace)\b/i.test(st)) v = 0.3;
        const wh = /\b(up top|summit)\b/i.test(st) ? 'up top' : /\b(village|down low)\b/i.test(st) ? 'village' : null;
        if (v != null && wh === 'up top' && (newTop == null || v > newTop)) newTop = v;
        if (v != null && wh === 'village' && (newVil == null || v > newVil)) newVil = v;
        if (v != null && (newIn == null || v > newIn)) { newIn = v; newWhere = wh; newUpd = hdr; }
      }

    }
  }
  // Terrain the report says opens tomorrow: "tomorrow" or tomorrow's weekday, never a dated header about today.
  const tw = D.report[1] ? new Date(D.report[1].day + 'T12:00:00Z').toLocaleDateString('en-US', {weekday: 'long', timeZone: 'UTC'}).toLowerCase() : 'tomorrow';
  // Terrain the report says opens tomorrow: "tomorrow" or tomorrow's weekday, judged clause by clause so "X opened today, Y opens
  // tomorrow" counts Y. Names the lifts/runs when the clause names them.
  const tmrRe = new RegExp('\\b(tomorrow|' + tw + ')\\b(?!\\s+\\d)[^.]{0,80}\\b(open|spin|debut)|\\b(open(s|ing)?|spin(s|ning)?|debuts?|scheduled to open)\\b[^.]{0,80}\\b(tomorrow|' + tw + ')\\b');
  const tClauses = main.split(/[.!?;]+|,\s*(?:and\s+)?|\s+(?:but|and)\s+/).filter(c => !/\btoday\b/.test(c) && tmrRe.test(c));
  const opensTmrw = [...new Set([...R.lifts.map(l => l.name), ...openN].filter(n => n.length > 3 && tClauses.some(c => c.includes(n.toLowerCase()))))];
  const openTmrw = tClauses.length > 0;
  return {openTmrw, opensTmrw, newIn, newWhere, newTop, newVil, upd: newUpd || first[0], txt, ups, first, body, named, firm: /\b(boilerplate|refrozen|ice rink|icy|crunchy|(hard|firm)[- ]?(pack(ed)?|snow|surface|conditions|groom\w*|spots?|and fast|in the morning))\b/.test(main) && !/\b(not|no longer|isn.t)\s+(icy|firm|hard)/.test(main), lowtide: /low.?tide|low snow|obstacle|\brocks?\b|stumps?/.test(main),
    buff: /wind.?buff/.test(main), graupel: /graupel/.test(main), rain: /\brain\b/.test(main) && !/no rain/.test(main), pow: /\b(powder day|fresh snow|new snow|face shots?)\b/.test(main)};
}
// Today's terrain picture. cap = the best score this much open terrain can support.
function terrain() {
  const R = D.resort; if (!R) return null;
  const OR = openRuns(), L = liftsNow(), acres = +R.open_acres || 0, total = +R.total_acres || 0;
  const frac = total ? acres / total : OR.length / Math.max(1, R.trails.length);
  const groomed = OR.filter(t => t.groomed !== 'No').length, holds = R.lifts.filter(l => /hold/i.test(l.status || '')).map(l => l.name);
  let cap = !OR.length ? 0 : OR.length <= 4 ? 2 : Math.round(3 + 7 * Math.sqrt(Math.min(1, frac / 0.7)));
  return {OR, L, acres, total, frac, groomed, holds, cap, rep: reportInfo()};
}
// NWS point forecast snow for day i's window (the night before + the day), parsed from the period text.
function nwsSnow(i) {
  if (!D.nws || !D.nws.length || !D.report[i]) return null;
  const wd = j => new Date(D.report[j].day + 'T12:00:00Z').toLocaleDateString('en-US', {weekday: 'long', timeZone: 'UTC'});
  const amt = t => { const m = /accumulation of (?:(\d+) to (\d+)|around (\d+)|less than (?:one|1|a half|half an)) inch/i.exec(t);
    if (!m) return /accumulation/i.test(t) ? null : [0, 0];
    return m[1] ? [+m[1], +m[2]] : m[3] ? [+m[3], +m[3]] : /half/i.test(m[0]) ? [0, 0.5] : [0, 1]; };
  const find = re => D.nws.find(p => re.test(p.name));
  const night = i === 0 ? find(/^Overnight$/i) : i === 1 ? (find(/^Tonight$/i) || find(new RegExp('^' + wd(0) + ' Night$', 'i'))) : find(new RegExp('^' + wd(i - 1) + ' Night$', 'i'));
  const day = i === 0 ? (find(/^(Today|This Afternoon)$/i) || find(new RegExp('^' + wd(0) + '$', 'i'))) : find(new RegExp('^' + wd(i) + '$', 'i'));
  if (!night && !day) return null;
  const n = night ? amt(night.text) : null, d = day ? amt(day.text) : null;
  if ((night && !n) || (day && !d)) return null;
  const lo = (n ? n[0] : 0) + (d ? d[0] : 0), hi = (n ? n[1] : 0) + (d ? d[1] : 0);
  const rng = a => a[0] === a[1] ? a[0] + '″' : (a[0] === 0 ? '<' + a[1] : a[0] + '–' + a[1]) + '″';
  const txt = [n && n[1] > 0 ? rng(n) + ' ' + (i === 1 ? 'tonight' : 'overnight') : null, d && d[1] > 0 ? rng(d) + ' ' + (i === 1 ? 'tomorrow' : 'by day') : null].filter(Boolean).join(' + ');
  return {lo, hi, mid: (lo + hi) / 2, full: !!night && !!day, txt};
}
// Snow that fell (or will) in day i's window: overnight + day blocks. Today swaps the model's overnight for what the resort measured.
const _ds = {};
function daySnow(i) {
  if (_ds[i]) return _ds[i];
  const r = D.report[i], isToday = i === 0 && !!D.resort, TR = isToday ? terrain() : null, hosed = isToday && !TR.L.up.length;
  const BL = [r.ov, ...['AM','Mid','PM'].map(k => r.blocks[k])].filter(Boolean);
  let snow = BL.reduce((a, b) => a + (hosed ? b.sv : b.ss), 0), ob = null, rIn = null, src = null, prior = null, summitOK = null;
  // Overnight truth, in order: the resort's written update today, then the "since lifts closed" stakes. The summit stake
  // only counts when something backs it (village stake, models, report): it often doesn't reset and then reads yesterday's
  // storm as overnight. Multi-day totals (24/48 h) are kept separate and only feed the carry-forward.
  if (isToday && D.resort.snow) {
    const num = v => (v == null || v === '' || v === '--' || isNaN(+v)) ? null : +v;
    const SS = D.resort.snow.summit || {}, VA = D.resort.snow.village || {}, rp0 = TR.rep;
    const modelOv = r.ov ? (hosed ? r.ov.sv : r.ov.ss) : 0;
    const vS = num(VA.SinceLiftsClosedIn), sS = num(SS.SinceLiftsClosedIn), s24 = num(SS.Last24HoursIn), s48 = num(SS.Last48HoursIn);
    rIn = rp0 && rp0.newIn != null ? rp0.newIn : null;
    const stuck = sS > 0 && sS === s24 && s24 === s48 && !(vS > 0);
    summitOK = sS != null && !stuck && (modelOv >= 1 || vS >= 1 || (rIn != null && rIn >= sS / 2));
    if (EVE) { // after close the stakes are measuring TONIGHT; today's snow is the 24 h total minus what fell since close
      ob = rIn != null ? rIn : Math.max(0, (num(VA.Last24HoursIn) || 0) - (vS || 0)); src = rIn != null ? 'resort report' : 'village 24 h, minus tonight';
    } else if (rIn != null) { ob = summitOK && !hosed ? Math.max(rIn, sS) : rIn; src = ob === rIn ? 'resort ' + (rp0.upd ? rp0.upd.replace(/update/i, '').trim() + ' update' : 'report') + (rp0.newWhere === 'up top' ? ', up top' : '') : 'summit stake'; }
    else if (summitOK && !hosed) { ob = Math.max(sS, vS || 0); src = sS >= (vS || 0) ? 'summit stake' : 'village stake (summit stake reads ' + sS + '″)'; }
    else if (vS != null) { ob = vS; src = 'village stake'; }
    else ob = 0;
    const v48 = num(VA.Last48HoursIn), sumMulti = !stuck && !hosed && s48 != null, p48 = sumMulti ? Math.max(s48, v48 || 0) : v48;  // 24/48 h totals are past snow, fine to use from a summit stake that isn't stuck
    if (EVE) { if (v48 != null) prior = {tot: Math.max(0, v48 - (vS || 0)), where: 'village', v24: null}; }
    else if (p48 != null) prior = {tot: p48, where: sumMulti && s48 > (v48 || 0) ? 'summit' : 'village', v24: num(VA.Last24HoursIn)};
    snow = snow - modelOv + ob;
    // The measured number already includes day blocks that ended before the report was written: don't count them twice.
    const uh = +(String(D.resort.updated || '').slice(11, 13)) || 0, gone = [['AM', 10], ['Mid', 14], ['PM', 18]].filter(([k, h]) => uh >= h && r.blocks[k]).map(([k]) => k);
    if (ob > 0) snow -= gone.reduce((a, k) => a + (hosed ? r.blocks[k].sv : r.blocks[k].ss), 0);
  }
  // Future days: average the model median with the NWS point forecast when NWS covers the whole window.
  let nws = null, tonight = null;
  if (i >= 1) { nws = nwsSnow(i); if (nws && nws.full) snow = (snow + nws.mid) / 2; }
  // Evening: what's on the stakes since the lifts closed (info line only).
  if (EVE && i === 1 && D.resort && D.resort.snow) {
    const num = v => (v == null || v === '' || v === '--' || isNaN(+v)) ? null : +v, d0 = daySnow(0);
    const vS = num((D.resort.snow.village || {}).SinceLiftsClosedIn), sS = num((D.resort.snow.summit || {}).SinceLiftsClosedIn);
    // Only count it when the resort's snow report was itself updated after the lifts closed today. A report stamped
    // before 4 PM still carries last night's "since lifts closed" number (12/15: a 3:10 PM report showed 4″ and turned Wed into a phantom 8/10).
    const ru = String((D.resort || {}).updated || ''), ptDay = new Date(Date.now() - 8 * 3600e3).toISOString().slice(0, 10);
    const fresh = ru.slice(0, 10) === ((D.report && D.report[0] && D.report[0].day) || ptDay) && (+ru.slice(11, 13) || 0) >= 16;
    tonight = fresh ? (d0.summitOK && sS != null ? Math.max(sS, vS || 0) : vS) : null;
    // Ryan 12/15: "A snow stake is not a forecast." Future days score on models + NWS only; the stake is shown as info, never scored.
  }
  // A real melt: the village well above freezing, or rain that isn't just mixing at 32.
  const vObs = i === 0 && D.resort && D.resort.obs && D.resort.obs.village ? +D.resort.obs.village.TemperatureF : null;
  const melt = BL.some(b => b.tv > 34 || (b.rv >= 0.1 && b.tv > 33)) && !(i === 0 && ob >= 3 && vObs != null && vObs <= 32);
  return (_ds[i] = {snow, ob, rIn, src, prior, summitOK, hosed, melt, nws, tonight, model: BL.reduce((a, b) => a + (hosed ? b.sv : b.ss), 0)});
}
// The build's verdict only sees model snow. Today, if the resort measured enough new plus recent soft snow, it isn't "Firm".
function vdict(i) { const r = D.report[i]; if (r.verdict !== 'Firm' || (i === 0 && !D.resort)) return r.verdict; const k = stokeScore(i); return k.snow >= 1.5 || k.why2.some(w => /still soft/.test(w)) ? 'Good' : r.verdict; }
// Guard: if today's score falls 3+ points versus an earlier version of today's report, and nothing actually got worse
// (rain, wind holds, closures), hold the earlier score and say so. Born from 12/15: a 1 PM update with no inches took 8/10 to 2/10.
let _held = null;
// 1/1 Ryan: "started socked in and then turned out to be a beautiful day." Live sky beats the morning cloud model, today only.
// Cleared = the resort's written report says the clouds broke / fog lifted / gave way to sun, OR after 10 AM PT both sensors read
// sunny, clear or partly cloudy AND the models break up (under 85% cloud) in at least one of today's blocks still ahead (so a brief
// sun break while the models keep fog all day doesn't count). Fog coming back (sensors back to cloudy/fog) puts the penalty back on the next build.
function skyCleared() {
  const R = D.resort; if (!R) return false;
  const txt = [R.report || ''].concat((R.report_history || []).map(h => typeof h === 'string' ? h : (h && h.t) || '')).join(' ');
  if (/\b(clouds?|fog|inversion|overcast)\b[^.]{0,80}\b(broke|broken up|lifted|burn(ed|t) off|cleared|gave way|parted)\b|\bgave way to (abundant |bright |blue |some )?(sun|blue)|\bsun (broke|came|popped) (out|through)/i.test(txt)) return true;
  const O = R.obs || {}, ok = v => /sunny|clear|partly cloudy/i.test(String((v || {}).Skies || '')) && !/fog|mostly cloudy/i.test(String((v || {}).Skies || ''));
  const h = +new Intl.DateTimeFormat('en-US', {timeZone: 'America/Los_Angeles', hour: 'numeric', hourCycle: 'h23'}).format(new Date());
  const nowT = Date.now(), rest = TL.filter(q => q.gday === 0 && q.k !== 'ov' && q.end > nowT && q.b.cc != null);
  return h >= 10 && ok(O.summit) && ok(O.village) && rest.some(q => q.b.cc < 85);
}
function stokeScore(i) {
  const k = stokeScore0(i);
  if (i !== 0 || !D.resort || CLOSED || !(D.resort.report_history || []).length) return k;
  if (_held === null) {
    const cur = D.resort.report, bad = x => x.why2.some(w => /gusts|nothing open|on hold|rain/.test(w)); let best = null;
    try { for (const t of D.resort.report_history) { D.resort.report = t; for (const x in _ds) delete _ds[x]; const kk = stokeScore0(0); if (!best || kk.s > best.s) best = kk; } }
    finally { D.resort.report = cur; for (const x in _ds) delete _ds[x]; }
    _held = best && best.s - k.s >= 3 && !(bad(k) && !bad(best)) ? Object.assign({}, best, {held: k.s}) : false;
  }
  return _held || k;
}
// Soft snow still lying around at the start of day i (i >= 1): yesterday's snow plus what survived from before it.
const _sb = {};
function softBank(i) {
  if (i in _sb) return _sb[i];
  let v;
  if (i <= 0) v = 0;
  else {
    const p = daySnow(i - 1), r = D.report[i - 1], BL = ['AM','Mid','PM'].map(k => r.blocks[k]).filter(Boolean);
    const before = i - 1 === 0 ? (p.prior ? todayBank() : 0) : softBank(i - 1);
    const warm = BL.length ? Math.max(...BL.map(b => b.tv)) : 0;
    const keep = p.melt ? 0 : warm <= 25 ? 0.75 : 0.55;
    v = p.melt && p.snow < 3 ? 0 : keep * (p.snow + before) + (p.melt ? p.snow * 0.5 : 0);
  }
  return (_sb[i] = v);
}
// Soft snow from before today still lying around this morning: the stakes' 24/48/72 h buckets, each a day older than the last.
// The windows roll with the clock, so after noon each bucket is treated as one day younger (the morning's math holds all day).
// Biggest recent stake total (48 or 72 h) for copy, so a storm aging out of the 48 h window doesn't vanish from the words.
function recentTot() {
  const d = daySnow(0); if (!d.prior) return null;
  const S = D.resort && D.resort.snow ? (d.prior.where === 'summit' ? D.resort.snow.summit : D.resort.snow.village) || {} : {}, h72 = +S.Last72HoursIn;
  return !EVE && h72 > d.prior.tot ? {tot: h72, span: 'last 3 days', h: 72} : {tot: d.prior.tot, span: 'last 48 h', h: 48};
}
function todayBank() {
  const d = daySnow(0), S = D.resort && D.resort.snow ? (d.prior && d.prior.where === 'summit' ? D.resort.snow.summit : D.resort.snow.village) || {} : {};
  const num = v => (v == null || v === '' || isNaN(+v)) ? null : +v, h24 = num(S.Last24HoursIn), h48 = num(S.Last48HoursIn), h72 = num(S.Last72HoursIn);
  if (h48 == null) return d.prior ? Math.max(0, d.prior.tot - (d.ob || 0)) : 0;
  const cold = (D.report[0].blocks.Mid || D.report[0].ov || {}).tv <= 25, k = cold ? 0.75 : 0.55, hr = +(String(D.resort.updated || '').slice(11, 13)) || 6, pm = 0.5 + Math.max(0, Math.min(0.75, (hr - 6) / 24));
  const b1 = Math.max(0, (h24 || 0) - (d.ob || 0)), b2 = Math.max(0, h48 - (h24 || 0)), b3 = h72 != null ? Math.max(0, h72 - h48) : 0;
  return b1 * Math.pow(k, 1 - pm) + b2 * Math.pow(k, 2 - pm) + b3 * Math.pow(k, 3 - pm);
}
function cornDay(i) {
  const r = D.report[i], BL = ['AM','Mid','PM'].map(k => r.blocks[k]).filter(Boolean);
  if (!BL.length || !r.ov) return false;
  const hi = Math.max(...BL.map(b => Math.max(b.tv, b.ts))), lo = Math.min(r.ov.tv, r.ov.ts);
  const wet = BL.some(b => b.rv >= 0.03), cc = BL.map(b => b.cc).filter(v => v != null).sort((a, b) => a - b)[Math.floor(BL.length / 2)];
  return !wet && daySnow(i).snow < 1 && lo <= 28 && hi >= 36 && hi <= 55 && cc != null && cc < 60;
}
// Spring slush: warm day after a night that never really froze. Sloppy but fun, not boilerplate.
function slushDay(i) {
  const r = D.report[i], BL = ['AM','Mid','PM'].map(k => r.blocks[k]).filter(Boolean);
  if (!BL.length || !r.ov || BL.some(b => b.rv >= 0.03) || daySnow(i).snow >= 1) return false;
  return Math.min(r.ov.tv, r.ov.ts) > 28 && Math.max(...BL.map(b => b.tv)) >= 40;
}
function stokeScore0(i) {
  const r = D.report[i], isToday = i === 0 && !!D.resort, TR = D.resort ? terrain() : null, OR = isToday ? TR.OR : null, L = TR ? TR.L : null;
  const BL = [r.ov, ...['AM','Mid','PM'].map(k => r.blocks[k])].filter(Boolean), why2 = [];
  const DS = daySnow(i), snow = DS.snow, ob = DS.ob, P48 = D.past48;
  // Recent snow still sitting there (cold, no melt since): half of yesterday's, a quarter of the day before.
  let carry = 0;
  // A thaw or rain early in the 48 h window doesn't matter once 3″+ of new snow has buried it.
  const buried = i === 0 && (ob >= 3 || (DS.prior && (DS.prior.v24 || 0) >= 3));
  // 12/23: today's carry is the same decaying soft-snow bank the later days use, built from the 24/48/72 h stakes. A raw 48 h
  // total fell off a cliff mid-afternoon when Monday's 15″ rolled out of the window (6/10 at 6 AM, 3/10 at 3 PM, nothing changed).
  if (i === 0) carry = (P48 || DS.prior) && (buried || !P48 || !(P48.tvmax > 33 || P48.rv > 0.05)) ? Math.min(5, 0.6 * (DS.prior ? todayBank() : (P48.ss || 0))) : 0;
  // 12/22 Ryan: score the skiing, not just the new snow. Recent snow stays soft in the trees and on shaded aspects for days
  // when it stays cold, so later days keep a decaying bank of it (75% survives a cold day, 55% a mild one, none after a melt).
  else carry = DS.melt ? 0 : Math.min(5, 0.6 * softBank(i)) * (snow >= 6 ? 0.5 : 1);  // a thaw day turns old pow to mush or corn
  const eff = snow + carry;
  if (isToday && ob != null) why2.push(ob >= 1 ? ob + '″ new ' + (/stake/.test(DS.src) ? 'overnight' : 'today') + ' (' + DS.src + ')' : ob > 0 ? 'a dusting overnight (' + DS.src + ')' : 'no new snow overnight (' + DS.src + ')');
  else if (snow >= 0.3) why2.push(sn(snow) + ' new' + (DS.nws && DS.nws.full && DS.nws.hi > 0 ? ' (NWS + models)' : ''));
  if (isToday && DS.prior && DS.prior.tot >= 1) why2.push((DS.prior.v24 != null && DS.prior.where === 'village' ? DS.prior.v24 + '″ last 24 h, ' : '') + DS.prior.tot + '″ last 48 h' + (recentTot().h === 72 ? ', ' + recentTot().tot + '″ in 72 h' : '') + ' at the ' + DS.prior.where + (carry >= 1 ? ', still soft' : ''));
  else if (carry >= 1) why2.push('recent snow still soft (cold, no thaw since)');
  // Surface: a thaw or rain with less than 3 inches on top since then skis like boilerplate.
  const thaw48 = !!P48 && (P48.tvmax > 33 || P48.rv > 0.05);
  const prevMelt = i === 0 ? thaw48 && !buried : daySnow(i - 1).melt || (i === 1 && thaw48 && daySnow(0).snow < 3);
  // Spring: a hard overnight refreeze, then sun and 36-55°F by day = corn. That's great skiing, not boilerplate.
  const corn = cornDay(i), slush = !corn && slushDay(i);
  const firmRisk = !corn && !slush && (prevMelt || (isToday && TR && TR.rep && TR.rep.firm)) && eff < 3;
  const rain = ['AM','Mid','PM'].some(k => r.blocks[k] && r.blocks[k].rv >= 0.03 && r.blocks[k].sv < 0.05);
  let gust = Math.max(...BL.map(b => b.g || 0));
  if (isToday) { const og = ((D.resort.obs || {}).summit || {}).WindGustsMph; if (og != null && L.up.length) gust = Math.max(gust, +og); }
  const holdRep = isToday && TR && TR.rep && /wind.?hold/i.test(TR.rep.txt.split(/Mountain Deals:|As a friendly reminder/i)[0]) && !/no wind.?hold/i.test(TR.rep.txt);
  const cold = BL.reduce((a, b) => a + b.ts, 0) / BL.length <= 24;
  // Baseline 3 = an ordinary packed day with lifts spinning. Snow adds, rain and wind subtract.
  const wetSnow = snow >= 2 && ['AM','Mid','PM'].map(k => r.blocks[k]).filter(Boolean).every(b => b.tv >= 31);
  let s = 3 + Math.min(eff, 14) * (wetSnow ? 0.4 : 0.5) + (snow >= 3 && cold ? 1 : 0) - (rain ? 2.5 : 0) - (gust >= WH || holdRep ? 1.5 : 0);
  if (wetSnow && !rain) why2.push('heavy, wet snow');
  if (rain) why2.push('rain'); if (gust >= WH) why2.push('gusts ' + f0(gust) + ' mph'); else if (holdRep) why2.push('resort reports wind holds');
  let cap = 10, why = '';
  if (r.verdict === 'Skip' && eff < 3) cap = 3;
  if (TR) {
    // Terrain moves the score both ways today; later days start from today's terrain with room to grow.
    cap = Math.min(cap, isToday ? TR.cap : Math.min(10, TR.cap + 2 + i));
    if (isToday) {
      if (!OR.length) { cap = 0; why = 'couch'; } else if (OR.length <= 4) { cap = Math.min(cap, 2); why = 'ribbon'; }
      why2.push(OR.length + ' runs, ' + (TR.acres ? TR.acres.toLocaleString() + ' of ' + TR.total.toLocaleString() + ' acres' : Math.round(TR.frac * 100) + '% of the mountain'));
    }
    // Upper lifts on today's schedule carry forward; nothing up high costs today only.
    if (L.up.length) { s += 0.5; if (i <= 1) why2.push(L.up.join(', ') + (isToday ? ' spinning' : ' on the schedule')); } else if (isToday && OR.length) { s -= 0.5; why2.push('nothing up high'); }
    const rp = TR.rep;
    if (isToday && rp && rp.named.length) { s += 0.5; why2.push('fresh terrain just opened'); }
    if (i === 1 && rp && rp.openTmrw) { s += 0.5; why2.push(rp.opensTmrw.length ? rp.opensTmrw.join(', ') + ' opens' : 'more terrain opening'); }
    if (isToday && rp && rp.buff) s += 0.25;
    // The feed clears grooming in the afternoon for tonight's plan, so an empty list after noon means nothing.
    if (isToday && OR.length && !TR.groomed && eff < 2 && (+(String(D.resort.updated || '').slice(11, 13)) || 0) < 12) { s -= 0.5; why2.push('nothing groomed'); }
    if (isToday && TR.holds.length) { s -= 0.5; why2.push(TR.holds.join(', ') + ' on hold'); }
  }
  if (corn) { s += 2; why2.push('corn cycle (refreezes overnight, softens by late morning)'); }
  else if (slush) { s += 0.5; why2.push('spring slush (no real refreeze)'); }
  // 12/22 pressure test: wind and brutal cold were weightless unless they closed chairs.
  if (!(gust >= WH || holdRep) && gust >= 35 && snow < 2) { s -= 0.5; why2.push('windy (gusts ' + f0(gust) + ' mph), scoured and cold on the chairs'); }
  const vHi = BL.length ? Math.max(...['AM','Mid','PM'].map(k => r.blocks[k]).filter(Boolean).map(b => b.tv)) : 20;
  if (vHi <= 5) { s -= 1; why2.push('brutal cold (high ' + f0(vHi) + '°F at the village)'); }
  if (firmRisk) { s -= 1.5; why2.push(isToday ? (prevMelt ? 'boilerplate (thaw or rain, nothing new on top)' : 'resort calls it firm') : 'firm from the melt'); }
  else if (isToday && ob != null && ob < 0.3 && eff < 1) s -= 0.5;
  // Crowds: today trusts the resort's parking lots; other days go by the calendar.
  const lots = isToday && D.resort && D.resort.parking ? D.resort.parking : [];
  const full = lots.filter(l => l.status === 'full').length, nearly = lots.filter(l => /nearly/.test(l.status)).length;
  if (isToday && (full || nearly)) { s -= full ? 1 : 0.5; why2.push(full ? full + ' parking lot' + (full > 1 ? 's' : '') + ' full' : 'parking nearly full'); }
  else { const C = crowd(r.day, eff), cw = C[0], cwhy = (/\(([^)]+)\)/.exec(C[1]) || [, ''])[1]; if (cw === 'Zoo') { s -= 1; why2.push('zoo crowds (' + cwhy + ')'); } else if (cw === 'Busy') { s -= 0.5; why2.push(cwhy + ' crowds'); } }
  // Sky: bluebird lifts a day, flat light drags a no-new-snow day. Sun can't rescue a firm day past 3.
  const DB = ['AM','Mid','PM'].map(k => r.blocks[k]).filter(Boolean), ccs = DB.map(b => b.cc).filter(v => v != null).sort((a, b) => a - b);
  const ccm = ccs.length ? ccs[Math.floor(ccs.length / 2)] : null, skyObs = isToday ? String(((D.resort.obs || {}).summit || {}).Skies || '') : '';
  const blue = (isToday && /sunny|clear/i.test(skyObs) && !/partly|mostly cloudy/i.test(skyObs)) || (ccm != null && ccm < 30);
  let skyCap = 10;
  // 1/1: a foggy-model morning that the sensors show clear by afternoon is 'fog early, then sun', not a bluebird day.
  if (isToday && blue && ccm != null && ccm >= 85 && snow < 3 && skyCleared()) { s -= 0.25; why2.push('fog early, then sun'); }
  else if (blue && gust < 30) { s += 1.5; why2.push('bluebird'); if (firmRisk) skyCap = 3; }
  else if (ccm != null && ccm < 50 && !rain) s += 0.5;
  else if (ccm != null && ccm >= 85 && snow < 3) { if (isToday && skyCleared()) { s -= 0.25; why2.push('fog early, then sun'); } else { s -= 0.5; why2.push('flat light'); } }  // 1/1 Ryan: fog docks soft-snow days too, not 3″+ powder days
  const P = D.snowpack;
  if (P && P.pct != null) { if (P.pct < 60) { s -= 0.5; if (isToday) why2.push('thin snowpack'); } else if (P.pct > 120) s += 0.5; }
  s = Math.max(why === 'couch' ? 0 : 1, Math.min(cap, skyCap, Math.round(s)));
  if (why === 'couch') why2.splice(0, why2.length, 'nothing open');
  if (TR && isToday && cap < 10 && s >= cap && why !== 'couch' && why !== 'ribbon') why2.push('open terrain caps today at ' + cap);
  const line = sayIt(why === 'couch' ? 'couch' : why === 'ribbon' ? (rain ? 'ribbonRain' : 'ribbon') :
    s <= 1 ? 'bed' : s <= 3 ? (rain ? 'wet' : 'meh') : s <= 5 ? 'laps' : s <= 7 ? 'good' : s <= 9 ? 'sick' : 'epic', i, s);
  const line2 = (s <= 3 && why !== 'couch') ? line + ' ' + barTip(i) : line;
  return {s, line: line2, rain, snow: eff, why, why2};
}
// What's actually happening for the picked day, in the resort's and NWS's own words: openings, snow on the way, the resort's take.
function dayStory(i) {
  const out = [], rp = D.resort ? terrain().rep : null, DS = daySnow(i), r = D.report[i];
  const upd = rp && rp.upd ? ' (resort ' + rp.upd.replace(/update/i, '').trim() + ' update)' : ' (resort report)';
  if (i === 0 && rp && rp.named.length) out.push(['Just opened:', rp.named.slice(0, 6).join(', ') + upd]);
  if (i === 1 && DS.tonight > 0) out.push(['Already on the stake:', DS.tonight + '″ since the lifts closed']);
  if (i === 1 && rp && rp.openTmrw) out.push(['Opening:', (rp.opensTmrw.length ? rp.opensTmrw.join(', ') + ' scheduled to open' : 'more terrain scheduled') + upd]);
  if (i === 0 && CLOSED && rp) { const lw = (rp.first[1] || '').split(/Mountain Deals:|As a friendly reminder/i)[0].split(/(?<=[.!?])\s+/).filter(t => /\btoday\b/i.test(t) && !/\b(tomorrow|NOAA|NWS|tonight)\b/i.test(t)).slice(0, 2).join(' ');
    if (lw) out.push(['How it went:', '“' + lw + '”' + upd]); }
  if (i === 0 && DS.ob != null && !(EVE && !DS.ob)) out.push([EVE || !/stake/.test(DS.src || '') ? 'New snow today:' : 'Overnight:', (DS.ob > 0 ? DS.ob + '″ (' + DS.src + ')' : 'nothing new (' + DS.src + ')') + (DS.prior ? ' · ' + DS.prior.tot + '″ in the last 48 h at the ' + DS.prior.where : '')]);
  if (i >= 1) {
    const N = DS.nws;
    out.push(['Snow on the way:', N && N.hi > 0 ? 'NWS ' + N.txt + ' · models ' + sn(DS.model) + ' up top for the day · scoring it at ' + sn(DS.snow)
      : DS.model >= 0.3 ? sn(DS.model) + ' model median up top' + (N ? ', NWS says little or none' : '') : 'nothing worth mentioning']);
  }
  if (i === 1 && rp) {
    const tm = (rp.first[1] || '').split(/Mountain Deals:|As a friendly reminder/i)[0].split(/(?<=[.!?])\s+/).filter(t => /\btomorrow\b/i.test(t) && !/\b(NOAA|NWS|inches|”|")/i.test(t));
    if (tm.length) out.push(['Schweitzer says:', '“' + tm.slice(0, 2).join(' ') + '”']);
  }
  const gust = Math.max(...[r.ov, ...['AM','Mid','PM'].map(k => r.blocks[k])].filter(Boolean).map(b => b.g || 0));
  // Today: never show less than what the summit sensor reads right now (12/18: page said 35 while the sensor read 40).
  const sg = i === 0 && !CLOSED && D.resort && D.resort.obs && D.resort.obs.summit ? Math.max(+D.resort.obs.summit.WindGustsMph || 0, +D.resort.obs.summit.WindStrengthMph || 0) : 0;
  const gmax = Math.max(gust, sg);
  if (gmax >= 30) out.push(['Wind:', 'gusts to ' + f0(gmax) + ' mph up top' + (sg >= gust && sg > 0 ? ' (summit sensor now)' : '') + (gmax >= WH ? ', upper chairs could go on hold' : '')]);
  return out;
}
function stoke() {
  const r = D.report[sel], k = stokeScore(sel), s = k.s, line = k.line, snow = k.snow;
  $('skn').textContent = s; $('skline').textContent = sel === 0 && LATE && !CLOSED && s >= 6 ? wk(FOMO.miss, D.report[0].day)[(Math.floor(new Date(D.report[0].day + 'T12:00:00') / 864e5) + 2) % wk(FOMO.miss, D.report[0].day).length] : line; $('skbar').style.width = (s * 10) + '%';
  const st = $('stoke'); st.style.setProperty('--c', GC(s)); st.classList.toggle('epic', s >= 8);
  $('skday').textContent = 'Stoke meter · ' + (sel === 0 ? (CLOSED ? 'today, the recap' : 'today') : sel === 1 && EVE ? 'tomorrow, ' + r.label.split(' ')[0] : r.label.split(' ')[0]) + (sel > 0 && D.resort ? ' (open and scheduled terrain plus room to grow)' : '');
  $('skwhy').textContent = (k.why2 && k.why2.length ? 'Why: ' + k.why2.join(' · ') : '') + (k.held != null ? ' · Holding at ' + k.s + ': the latest feed says ' + k.held + ' but nothing actually got worse' : '');
  $('skstory').replaceChildren(...dayStory(sel).map(([h, t]) => { const li = el('li'); li.append(el('b', null, h), t); return li; }));
  // weather loop
  const fx = $('fx'); fx.replaceChildren(); fx.className = 'fx';
  const now = TL.find(x => x.gday === sel && x.end > Date.now()) || TL.find(x => x.gday === sel);
  const b = now ? now.b : null, mode = b ? ((b.rv >= 0.02 && b.sv < 0.05) ? 'rain' : (b.ss >= 0.2 || snow >= 1) ? 'snow' : '') : '';
  if (mode) { fx.classList.add(mode); const n = mode === 'rain' ? 40 : Math.min(70, 18 + Math.round(snow * 8));
    for (let k = 0; k < n; k++) { const i = el('i'), sz = 2 + Math.random() * 4; i.style.left = (Math.random() * 100) + '%'; i.style.width = i.style.height = sz + 'px';
      i.style.animationDuration = (mode === 'rain' ? 0.7 + Math.random() * 0.5 : 6 + Math.random() * 6) + 's'; i.style.animationDelay = (-Math.random() * 10) + 's'; fx.append(i); } }
}
function wchill(T, V) { return T > 50 || V < 3 ? T : 35.74 + 0.6215 * T - 35.75 * Math.pow(V, 0.16) + 0.4275 * T * Math.pow(V, 0.16); }
const COLD = {
  cold: ["Wind chill hits {c}° up top. Bundle up and don't be a puss.", "{c}° wind chill on the chair. Neck gaiter, hand warmers, harden the fuck up.",
    "Feels like {c}° up top. Layers on, big-kid pants on.", "{c}° with the wind. Toe warmers aren't for wimps, they're for people who like their toes.",
    "Cold as a witch's tit up top ({c}° wind chill). Bundle up, buttercup.", "{c}° wind chill. Goggles on, gaiter up, quit your whining.",
    "It's {c}° with the wind up top. Dress like you mean it and stop bitching.", "{c}° wind chill. Cold builds character. You could use some."],
  brutal: ["Frostbite weather: {c}° wind chill up top. Cover every inch of skin and send it anyway.", "{c}° wind chill. Duct tape your face if you have to. Quitting is for Applebee's.",
    "{c}° with the wind. Your nose will turn white before you notice. Check your buddy's face on the chair."],
};
// Coldest summit wind chill across the day's blocks, when it's 5°F or colder (falls back to air temp on older data).
function coldChill(i) {
  const r = D.report[i], BL = ['AM','Mid','PM'].map(k => r.blocks[k]).filter(Boolean); if (!BL.length) return null;
  const c = Math.min(...BL.map(b => b.wcs != null ? b.wcs : b.ts)); return Math.round(c) <= 5 ? c : null;
}
function rot(P) { const d = Math.floor(new Date(D.report[0].day + 'T12:00:00') / 864e5); return P[d % P.length]; }
function sick() {
  const A = D.alert, box = $('sick'); box.replaceChildren(); if (!A) { box.hidden = true; return; }
  box.hidden = false;
  // The alert is model-only. Weigh in the NWS point forecast: a real NWS call for 6″+ (night + day) lifts a NOPE to a MAYBE.
  // 12/18 Ryan: the verdict must agree with the page. It uses the same snow number as tomorrow's tile (models + NWS) and the
  // same Stoke score, never the raw model median alone.
  const N = nwsSnow(1), t = daySnow(1).snow, s1 = stokeScore(1).s, k0 = stokeScore(0).s;
  const wkend = /^(Sat|Sun)/.test(A.dow) || offDay(D.report[1].day);  // holidays get the weekend wording too
  const lvl = wkend ? (s1 >= 6 ? 'yes' : s1 >= 4 ? 'maybe' : 'no')
    : (A.level === 'yes' || t >= 6 || s1 >= 8 ? 'yes' : A.level === 'maybe' || t >= 3 || s1 >= 6 ? 'maybe' : 'no');
  const ans = {yes: wkend ? 'HELL YES' : 'YES', maybe: 'MAYBE', no: 'NOPE'}[lvl];
  const later = D.report.map((_, i) => ({i, s: stokeScore(i).s})).slice(2).filter(x => x.s >= 5 && x.s > s1).sort((a, b) => b.s - a.s)[0];
  const laterTxt = later ? ` ${D.report[later.i].label.split(" ")[0]} looks better (${later.s}/10).` : '';
  const todayTxt = !CLOSED && k0 > s1 && k0 >= 6 ? 'Today\'s the better day. ' : '';
  const src = N && N.full && N.hi > 0 ? ' (NWS ' + N.txt + ', models ' + sn(daySnow(1).model) + ')' : '';
  const head = `${D.report[1].label.split(" ")[0]}: ${s1}/10, ${sn(t)} new up top${src}. `;
  const w = todayTxt + head + (lvl === 'yes' ? (wkend ? 'Set the alarm early and beat the parking lot.' : (A.level === 'yes' ? `${A.n6} of ${A.n} models say 6″+. ` : '') + rot(['Fake the plague and send it. Your coworkers will survive.', 'Practice your sick voice tonight. Raspy, but not too raspy.', 'Spreadsheets will still suck on Friday. Pow won\'t wait.', 'Tell HR it\'s a mental health day. Technically true.']))
    : lvl === 'maybe' ? (wkend ? 'Go if you were going anyway.' : rot(['Keep a fake cough in your back pocket.', 'Leave the Monday-morning sniffle on standby.', 'Coin flip. Pack the car anyway, you degenerate.'])) + laterTxt
    : (wkend ? (later ? 'Sleep in.' : 'Groomer day if you go.') : rot(['Go to work, nerd. Answer some emails. Feel nothing.', 'Save the sick day. You\'ll want it when it actually dumps.', 'Go to work and pretend to care. The mountain will still be here.', 'Clock in, zone out, daydream about face shots that aren\'t coming.'])) + laterTxt);
  const TR = D.resort ? terrain() : null;
  let cav = '';
  if (lvl !== 'no' && TR) {
    if (TR.OR.length <= 4) cav = ' Only matters if they open more than one groomer.';
    else if (TR.frac < 0.25) cav = ' Catch: only ' + (TR.acres ? TR.acres.toLocaleString() + ' of ' + TR.total.toLocaleString() + ' acres are' : Math.round(TR.frac * 100) + '% of the mountain is') + ' open right now, so most of that pow sits behind ropes.';
    else if (!TR.L.up.length) cav = ' Catch: nothing up high is spinning yet.';
  }
  box.append(el('span','q', (wkend ? 'Worth it tomorrow (' : 'Call in sick tomorrow (') + A.dow + ')?'), el('span','a ' + lvl, ans), el('span','w', w + cav));
}
// Bias alone hides misses that cancel out (+3 one storm, -3 the next averages to 0). Only a small average miss earns "Dead on".
function lean(r) {
  const b = r.bias, m = r.mae;
  if (m < 1 && Math.abs(b) < 0.5) return 'Dead on';
  if (Math.abs(b) < m / 2) return 'Swings both ways';
  return b > 0 ? 'Too snowy by ' + b + '″' : 'Stingy by ' + (-b) + '″';
}
function scorecard() {
  const S = D.score, box = $('scorebox'); box.replaceChildren(); if (!S) { box.append(el('p','note',"Scorecard didn't load on this run.")); return; }
  if (!S.table.length) { box.append(el('p', null, `Tracking started. ${S.tracked} forecast${S.tracked === 1 ? '' : 's'} logged, waiting on the resort's next 24-hour snow report to grade them. A storm needs an inch or more up top to count.`)); return; }
  box.append(el('p', null, S.best ? `After ${S.table[0].n} storms, trust ${S.best} at Schweitzer. It's been closest on summit snow.` : `Only ${S.table[0].n} storm${S.table[0].n === 1 ? '' : 's'} graded so far, so no winner yet. Needs three.`));
  const t = el('table','score'), th = el('thead'), hr = el('tr'); ['Model','Storms','Avg miss','Leans'].forEach(c => hr.append(el('th', null, c))); th.append(hr); t.append(th);
  const bd = el('tbody'); for (const r of S.table) { const tr = el('tr'); tr.append(el('td', null, r.model), el('td', null, r.n), el('td', null, r.mae + '″'), el('td', null, lean(r))); bd.append(tr); }
  t.append(bd); const w = el('div','scroll'); w.append(t); box.append(w);
}
// Tapping a day swaps the headline paragraph for that day's story: score, snow, what's opening, sky and wind, the plan, a parting shot.
const WH = 55; // mph summit gust that actually threatens wind holds at Schweitzer (Ryan 12/15: ~40 isn't enough)
const SUMQ = {
  low: ["Lower your expectations and your center of gravity.", "Bring a flask and a sense of humor.", "It's a ski day the way a gas station hot dog is dinner.", "Skiable, technically. Like how a Honda Civic is a race car."],
  mid: ["Not a story you'll tell, but a day you won't regret.", "Solid. Go earn the burger.", "Good enough to ditch a meeting, not good enough to ditch your kid's recital.", "B-grade fun. Still beats every day you spend in an office."],
  good: ["Go. Leave your excuses in the truck.", "Worth burning a vacation day on. Barely, but yes.", "Good enough to make your coworkers hate you.", "Skip the gym. This counts as leg day."],
  high: ["Charge your phone, wax your boards, lie to your boss.", "This is the one you'll brag about at Pucci's.", "Set three alarms. The first chair waits for no one.", "If you miss this, sell your skis on Facebook Marketplace."]
};
// Build-side tips can send you to a zone whose chair isn't running. Tomorrow (lift schedule known): reroute to the best zone
// that is. Later days: say it depends on the chair.
function planFix(i, r, t) {
  if (!D.resort) return t;
  // Ryan's rule: closed terrain doesn't get mentioned until it's open or the resort says it's opening.
  t = t.replace(/^.*?would ski best, but (?:it's|they're) closed today\.\s*/i, '');
  const z = r.zones.find(z => t.includes(ZN[z.id].name)); if (!z || zoneOpenOn(z.id, i)) return t;
  const alt = r.zones.find(q => zoneOpenOn(q.id, i)); if (!alt) return null;
  return /first chair|untracked/i.test(t) ? 'Be on the first chair and go straight to ' + ZN[alt.id].name + ' while it\'s untracked.' : 'Best open terrain: ' + ZN[alt.id].name + '.';
}
// Afternoon and recap of a good day: rub it in, then send everyone to the bar.
const FOMO = {
  miss: ["If you didn't ski today, you missed a pant-shitting good time.", "Didn't ski today? Delete your Epic Pass app and think about your choices.", "If you sat at a desk today, that's on you. Live with it.", "Anyone who skipped today owes the mountain an apology."],
  bar: ["Cap it off with beers at Pucci's with the crew.", "Now go lie about your best line over a pitcher at Pucci's.", "Close it out at Pucci's. First round's on whoever got the deepest face shot.", "Pucci's, beers, and a crew that won't shut up about the Bowl. Perfect."]
};
SUMQ.low.push("Skiable, the way a rental car is a sports car.", "Like a first date at Applebee's. Technically a date.");
SUMQ.mid.push("Solid C-plus. Your mom would still be proud.", "Fun enough to brag about. Don't oversell it.");
SUMQ.good.push("Get up there before the Spokane crowd finds out.", "Call in 'stuck behind a semi on 95.' Nobody checks.");
SUMQ.high.push("This is the stuff dreams, divorces and Pucci's tabs are made of.", "Your boss has already called in sick. Beat them to the lot.");
FOMO.miss.push("Skipped today? Your skis are filing for divorce.", "If you worked today, hope the paycheck tastes like face shots.");
FOMO.bar.push("Pucci's is calling. Answer it and lie about the cliff you didn't hit.", "Beers at Pucci's with the crew. Loser buys, and you know who you are.");
function fomo(i) { const d0 = Math.floor(new Date(D.report[0].day + 'T12:00:00') / 864e5), M = wk(FOMO.miss, D.report[0].day); return M[d0 % M.length] + ' ' + FOMO.bar[(d0 + 1) % FOMO.bar.length]; }
function daySum(i) {
  const r = D.report[i], k = stokeScore(i), DS = daySnow(i), rp = D.resort ? terrain().rep : null, dn = r.label.split(' ')[0];
  const recap = CLOSED && i === 0, name = recap ? "Today's recap" : EVE && i === 1 ? 'Tomorrow' : dn, out = [];
  out.push(name + (recap ? ': it was ' + (k.s === 8 ? 'an ' : 'a ') : ': ') + k.s + '/10, ' + GW(k.s).toLowerCase() + '.');
  if (recap) {
    if (DS.ob > 0) out.push(DS.ob + '″ fell (' + DS.src + ').');
    const lw = rp ? (rp.first[1] || '').split(/Mountain Deals:|As a friendly reminder/i)[0].split(/(?<=[.!?])\s+/).filter(t => /\btoday\b/i.test(t) && !/\b(tomorrow|NOAA|NWS|tonight)\b/i.test(t))[0] : null;
    if (lw) out.push('The resort says: “' + lw + '”');
  } else {
    const N = DS.nws, carry = k.why2.find(w => /still soft/.test(w));
    if (i === 0 && !CLOSED && DS.ob > 0 && DS.snow - DS.ob >= 0.3) out.push(DS.ob + '″ new so far' + (DS.src ? ' (' + DS.src + ')' : '') + ', plus about ' + sn(DS.snow - DS.ob) + ' more on the way today (' + sn(DS.snow) + ' total).');
    else if (DS.snow >= 0.3) out.push(sn(DS.snow) + ' of new snow' + (N && N.full && N.hi > 0 ? ' (NWS calls ' + N.txt + ', models ' + sn(DS.model) + ')' : '') + (DS.tonight > 0 ? ', and ' + DS.tonight + '″ is already on the stake' : '') + '.');
    else { const pv = i > 0 ? daySnow(i - 1) : null, pn = i > 0 ? (i === 1 && !CLOSED ? 'today' : D.report[i - 1].label.split(' ')[0]) : null;
      const soft = !carry ? null : i === 0 && DS.prior && recentTot().tot >= 1 ? 'the ' + recentTot().tot + '″ from the ' + recentTot().span + ' is' : 'the last few days\' snow is';
      // 12/26 Ryan: back-to-back days can't read the same. Later days rotate wording, and the leftovers thin out as they age.
      const cv = k.snow - DS.snow, SOFT = cv >= 2.5 ? ["No new snow, but the last few days' snow is still soft in the trees and the shady stuff.", "Nothing new, but the stashes in the trees are still holding.", "No refill, but the shady aspects are still hanging onto the goods.", "Dry day. The leftovers in the trees and on the north-facing stuff are still cold and soft."]
        : ["No new snow and the leftovers are getting thin. Poke into the trees for the last soft pockets.", "Nothing new. It's mostly tracked out now, but the trees still hide a few soft pockets.", "Dry, and the old snow's getting picked over. Hunt the shady edges for what's left."];
      out.push(soft ? (i === 0 ? 'No new snow, but ' + soft + ' still soft.' : uniq('soft', SOFT, i, i)) : uniq('cord', ['No new snow. Corduroy and whatever the cats left you.', 'Nothing falling. Fresh cord early, then whatever the crowd leaves.', 'Dry day. Groomers first thing, before they get scraped.'], i, i)); }
    if (i === 1 && rp && rp.openTmrw) out.push((rp.opensTmrw.length ? rp.opensTmrw.join(' and ') + (rp.opensTmrw.length > 1 ? ' open' : ' opens') : 'More terrain opens') + ', so there\'s fresh real estate to burn.');
    if (i === 0 && rp && rp.named.length) out.push('Just opened: ' + rp.named.slice(0, 4).join(', ') + '.');
  }
  const flag = w => k.why2.find(x => x.startsWith(w));
  if (flag('bluebird')) out.push(recap ? 'Bluebird, at least.' : 'Bluebird, so bring the good sunglasses.');
  else if (flag('fog early')) out.push(recap ? 'Schweitzer Sunshine early, then it broke to sun.' : uniq('fogclr', ['Socked in early, now the fog is breaking. Get up high.', 'Schweitzer Sunshine burned off. Real sun now, go get it.', 'Fog early, sun now. The good light is up top.'], i, i));
  else if (flag('flat light')) out.push(recap ? 'Schweitzer Sunshine all day. Skiing by Braille.' : uniq('fog', ['Schweitzer Sunshine on tap (fog and flat light), so ski the trees or ski by Braille.', 'Schweitzer Sunshine all day. Stick to the trees, the only place you can see shit.', 'Socked in with Schweitzer Sunshine. Glades or Braille, your call.', 'Fog and flat light up top. Hug the trees and trust your knees.', 'Pea soup on the hill. Ski the trees, where you get some contrast.'], i, i));
  const g = flag('gusts'); if (g && !recap) out.push(g.replace('gusts', 'Gusts') + ' up top, so upper chairs could go on wind hold.');
  if (!recap && (flag('boilerplate') || flag('resort calls it firm'))) out.push('It\'s firm. Sharpen your edges or sharpen your excuses.');
  if (flag('rain')) out.push('And it\'s raining. On a ski hill. Cool cool cool.');
  if (!recap && !(i === 0 && LATE)) { const tips = vdict(i) !== r.verdict ? r.tips.filter(t => !/^Firm day/.test(t)) : r.tips, t0 = tips.find(t => !/^Flat light|^No zone/.test(t)); const pf = t0 ? planFix(i, r, t0.split(/ Running:/)[0]) : null; if (pf) out.push('Plan: ' + pf); }
  // 12/26 Ryan: cold days get a "bundle up, don't be a puss" line (never a lower score). Number = coldest summit wind chill in the grid.
  if (!recap) { const c = coldChill(i); if (c != null) { const P = c <= -10 ? COLD.brutal.concat(COLD.cold) : COLD.cold, d0c = Math.floor(new Date(D.report[0].day + 'T12:00:00') / 864e5); out.push(uniq('cold', P, d0c + i, i).split('{c}').join(f0(c))); } }
  if (i === 0 && (recap || LATE) && k.s >= 6) { out.push(fomo(i)); return out.join(' '); }
  const Q = wk(SUMQ[k.s <= 3 ? 'low' : k.s <= 5 ? 'mid' : k.s <= 7 ? 'good' : 'high'], r.day), d0 = Math.floor(new Date(D.report[0].day + 'T12:00:00') / 864e5);
  out.push(uniq('sumq', Q, d0 + i, i));
  return out.join(' ');
}
function lede() {
  const b0 = CLOSED ? 1 : 0, t = D.report[b0], k0 = stokeScore(b0), sc = D.report.map((_, i) => stokeScore(i).s);
  let s = EVE ? "Lifts are closed. Tomorrow's a " + k0.s + "/10" : STALE ? "Today's a " + k0.s + "/10" : "Today's a " + k0.s + "/10. ";
  if (CLOSED) { const r0 = (k0.why2.find(w => /new|soft|opens|terrain/.test(w)) || '').replace(/^on top of /, 'riding on '); s += (r0 ? ': ' + r0 + '. ' : '. ') + (!EVE ? '' : k0.s >= 7 ? 'Set the alarm and go to bed, you animal. ' : k0.s <= 3 ? 'Sleep in. ' : ''); }
  const OR = D.resort ? openRuns() : null, rainFlag = (t.flags || []).find(f => /Rain on snow/.test(f));
  if (!CLOSED && OR && OR.length && OR.length <= 4) s += 'One chair, ' + OR.length + ' runs' + (rainFlag ? ', and rain on snow below about ' + ((rainFlag.match(/about ([\d,]+) ft/) || [])[1] || '?') + ' ft' : '') + ". It sucks. ";
  else if (rainFlag) s += rainFlag + '. Gross. ';
  else if (!CLOSED && k0.s >= 7) s += "Quit reading and go. ";
  const RI = D.resort ? reportInfo() : null; if (!CLOSED && RI && RI.named.length) s += 'Just opened: ' + RI.named.join(', ') + '. ';
  let ahead = '';
  let bi = -1; for (let i = b0 + 1; i < sc.length; i++) if (bi < 0 || sc[i] > sc[bi]) bi = i;
  if (bi > b0) {
    // Name the best day ahead and the reason, rotating the wording so it never reads the same twice in a row.
    const kb = stokeScore(bi), dn = D.report[bi].label.split(' ')[0], sb = kb.s;
    const rsn = (kb.why2.find(w => /new|soft|bluebird|terrain|schedule|opens/.test(w)) || (D.report[bi].tmed >= 0.3 ? sn(D.report[bi].tmed) + ' in the forecast' : 'nothing falling, just cord')).replace(/^on top of /, 'riding on ');
    const W = sb >= 7 ? ["Circle " + dn + ": " + rsn + ". That's a " + sb + "/10, so start practicing your fake cough.", dn + " is the one (" + sb + "/10): " + rsn + ". Tell work you've got 'a thing.'", "Save your sick day for " + dn + ". " + rsn.replace(/^./, c => c.toUpperCase()) + ", " + sb + "/10. Act surprised when it dumps.", dn + " (" + sb + "/10): " + rsn + ". If you miss it, that's a you problem."]
      : sb >= 4 ? ["Next shot worth the gas: " + dn + " (" + sb + "/10), " + rsn + ".", "Keep " + dn + " open: " + rsn + ", " + sb + "/10. Don't schedule a dentist appointment.", dn + " pencils out at " + sb + "/10 with " + rsn + ". Not a hall-of-famer, but it'll do.", "If you can only go once, make it " + dn + " (" + sb + "/10). " + rsn.replace(/^./, c => c.toUpperCase()) + "."]
      : ["Slim pickings ahead. " + dn + " edges it at " + sb + "/10 with " + rsn + ".", "The models are snoring. Least-bad day: " + dn + " (" + sb + "/10), " + rsn + ".", "Nothing big on the radar. " + dn + " wins a weak field at " + sb + "/10. Participation trophy."];
    const wl = sb === k0.s ? dn + " matches it at " + sb + "/10: " + rsn + ". Two shots, no excuses." : wk(W, D.report[bi].day)[(Math.floor(new Date(D.report[0].day + 'T12:00:00') / 864e5) + bi) % wk(W, D.report[bi].day).length];
    ahead = (k0.s > sb ? (EVE ? "Tomorrow" : "Today") + " beats anything else on the radar. After that, " + (/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)/.test(wl) ? wl : wl.replace(/^./, c => c.toLowerCase())) : wl);
    s += ahead;
  }
  if (!CLOSED && k0.s <= 3 && k0.why !== 'couch') s += (bi > b0 && stokeScore(bi).s >= 5 ? ' Consolation prize while you wait: ' : ' Plan B: ') + barTip(0, 1);
  const pb = !CLOSED && k0.s <= 3 && k0.why !== 'couch' ? (bi > b0 && stokeScore(bi).s >= 5 ? ' Consolation prize while you wait: ' : ' Plan B: ') + barTip(0, 1) : '';
  $('lede').textContent = sel === b0 ? (EVE ? 'Lifts are closed. ' : '') + daySum(b0) + (ahead ? ' Looking ahead: ' + ahead : '') + pb : daySum(sel);
}

// Ryan's own trail maps (12/28). Outlines and lift ends are in image pixels, MAPW x MAPH; lift ends come from the map file itself,
// except by the village, where three are nudged off the printed Musical Carpet label.
// A new image needs a new file name (installed copies keep saved images) and new outlines; also list the file in static/sw.js.
const MAPW = 2000, MAPH = 1434, MAPIMG = {bowl: 'trail-bowl.jpg', outback: 'trail-outback.jpg'};
const ZPOLY = {"bowl": {"bowl": [[140, 450], [185, 410], [300, 408], [460, 405], [515, 392], [715, 357], [1100, 254], [1200, 330], [1400, 480], [1590, 588], [1862, 588], [1810, 640], [1750, 860], [1705, 968], [1600, 1012], [1480, 1036], [1255, 1018], [1115, 892], [1005, 878], [905, 882], [830, 940], [680, 945], [480, 912], [375, 888], [300, 948], [238, 952], [190, 900], [150, 770], [106, 645]]}, "outback": {"lakeside": [[745, 480], [872, 335], [1280, 272], [1318, 292], [1235, 408], [1090, 545], [905, 655], [862, 640], [815, 575], [748, 512]], "northridge": [[1345, 310], [1510, 352], [1640, 445], [1678, 487], [1798, 598], [1700, 762], [1530, 848], [1460, 925], [1285, 948], [1335, 890], [1368, 815], [1312, 622], [1360, 555], [1330, 400]], "cedar": [[1245, 415], [1300, 400], [1345, 560], [1300, 620], [1350, 790], [1310, 885], [1150, 905], [960, 1000], [865, 1082], [850, 975], [900, 800], [1050, 590], [1160, 480]], "stella": [[345, 682], [480, 612], [610, 562], [740, 520], [865, 690], [888, 800], [822, 935], [850, 1070], [828, 1200], [796, 1250], [680, 1212], [500, 1272], [345, 1245], [208, 1010], [272, 925], [300, 835]]}};
// Where each rank badge sits: inside its zone, clear of the lift tap areas.
const BADGE = {bowl: [840, 590], lakeside: [945, 420], northridge: [1510, 640], cedar: [1215, 735], stella: [445, 930]};
// Part of each lift line (0 to 1 from its first end) where the map prints the lift's name, left clear so it stays readable.
const LIFTGAP = {"Lakeview Triple": [0.222, 0.773], "Basin Express": [0.397, 0.644], "Great Escape Quad": [0.36, 0.64], "Creekside Express": [0.319, 0.77], "Sunnyside Double": [0.388, 0.61], "Colburn Triple": [0.598, 0.882], "Cedar Park Express": [0.369, 0.631], "Stella Express": [0.431, 0.564], "Idyle Our T-Bar": [0.075, 0.929]};
const LIFTLINES = {"bowl": {"Lakeview Triple": [[183, 427], [420, 587]], "Basin Express": [[476, 544], [978, 892]], "Great Escape Quad": [[1024, 861], [1107, 264]], "Creekside Express": [[1236, 1272], [1045, 932]], "Sunnyside Double": [[1255, 1007], [1582, 596]], "Musical Carpet": [[1048, 868], [1048, 868]]}, "outback": {"Colburn Triple": [[1321, 292], [895, 633]], "Cedar Park Express": [[1244, 419], [899, 1039]], "Stella Express": [[480, 624], [796, 1243]], "Idyle Our T-Bar": [[1678, 487], [1795, 597]]}};
const liftStatus = (n) => { const R = D.resort; if (!R) return null; const l = R.lifts.find(x => x.name.toLowerCase() === n.toLowerCase()); return l || null; };
const sCls = (s) => s === 'open' ? 's-open' : s === 'scheduled' ? 's-sched' : /hold/.test(s || '') ? 's-hold' : 's-closed';
const sCol = {"s-open":"#22c55e","s-sched":"#22c55e","s-hold":"#f59e0b","s-closed":"#8a96a0"};
const sTxt = (l) => !l ? 'status unknown' : l.status === 'scheduled' ? 'scheduled' + (l.hours ? ', ' + l.hours : '') : l.status + (l.hours && l.status === 'open' ? ', ' + l.hours : '');
const MAPZONE = {bowl:"bowl", lakeside:"outback", northridge:"outback", cedar:"outback", stella:"outback"};
let mapSel = null;
function drawMap(r) {
  const ZR = zonesRanked(r), rank = Object.fromEntries(ZR.map((z, i) => [z.id, i]));
  if (!hiZone || !rank.hasOwnProperty(hiZone)) hiZone = (ZR.find(z => !zoneShut(z.id, r)) || ZR[0]).id;
  if (!mapSel || mapLock !== hiZone) { mapSel = MAPZONE[hiZone]; mapLock = hiZone; }
  document.querySelectorAll('.tab').forEach(t => t.setAttribute('aria-selected', t.dataset.m === mapSel));
  const box = $('map'), lcap = $('liftcap'); box.replaceChildren(lcap);
  const img = new Image(); img.src = MAPIMG[mapSel]; img.alt = (mapSel === 'bowl' ? 'Schweitzer Bowl' : 'Outback Bowl') + ' trail map'; box.append(img);
  const ns = "http://www.w3.org/2000/svg", s = document.createElementNS(ns, 'svg');
  s.setAttribute('viewBox', '0 0 ' + MAPW + ' ' + MAPH); s.setAttribute('preserveAspectRatio', 'none');
  s.setAttribute('role', 'img'); s.setAttribute('aria-label', 'Zones ranked: ' + ZR.map((z,i) => (i+1) + '. ' + ZN[z.id].name).join(', '));
  let h = '';
  for (const [id, pts] of Object.entries(ZPOLY[mapSel])) {
    const c = RC[rank[id]], d = 'M' + pts.map(p => p.join(' ')).join(' L') + ' Z';
    h += `<path class="zfill${hiZone && hiZone !== id ? ' dim' : ''}" data-z="${id}" d="${d}" fill="${c}" fill-opacity="${zoneShut(id, r) ? .14 : .34}" stroke="${c}" stroke-width="10" stroke-linejoin="round"${zoneShut(id, r) ? ' stroke-dasharray="30 20"' : ''}/>`;
    const [cx, cy] = BADGE[id];
    const shut = zoneShut(id, r);
    h += `<g class="badge" data-z="${id}" style="cursor:pointer"><circle cx="${cx}" cy="${cy}" r="${hiZone === id ? 96 : 82}" fill="${c}" stroke="#fff" stroke-width="${hiZone === id ? 16 : 10}"/><text x="${cx}" y="${cy + 36}" text-anchor="middle" class="bn">${shut ? '–' : rank[id] + 1}</text></g>`;
  }
  for (const [nm, [p1, p2]] of Object.entries(LIFTLINES[mapSel])) {
    const l = liftStatus(nm), c = sCol[sCls(l && l.status)];
    const at = t => (p1[0] + (p2[0] - p1[0]) * t).toFixed(1) + ' ' + (p1[1] + (p2[1] - p1[1]) * t).toFixed(1), g = LIFTGAP[nm], d = g ? `M${at(0)}L${at(g[0])}M${at(g[1])}L${at(1)}` : `M${at(0)}L${at(1)}`;
    const dots = (r, f) => [p1, p2].map(p => `<circle cx="${p[0]}" cy="${p[1]}" r="${r}" fill="${f}"/>`).join('');
    h += `<g class="lift" data-l="${nm}" style="cursor:pointer"><path d="${d}" stroke="#fff" stroke-width="22" stroke-linecap="round"/>${dots(20, '#fff')}<path d="${d}" stroke="${c}" stroke-width="12" stroke-linecap="round"${l && l.status === 'closed' ? ' stroke-dasharray="6 24"' : ''}/>${dots(14, c)}<path d="M${at(0)}L${at(1)}" stroke="transparent" stroke-width="70" stroke-linecap="round"/></g>`;
  }
  s.innerHTML = h;
  s.querySelectorAll('.lift').forEach(g => g.addEventListener('click', (e) => { e.stopPropagation(); const l = liftStatus(g.dataset.l), lc = $('liftcap'); lc.textContent = g.dataset.l + ': ' + sTxt(l); lc.hidden = false; clearTimeout(lc._t); lc._t = setTimeout(() => lc.hidden = true, 3500); }));
  s.querySelectorAll('.zfill, .badge').forEach(p => p.addEventListener('click', () => { hiZone = p.dataset.z; render(); $('zrep').scrollIntoView({block:'nearest', behavior:'smooth'}); }));
  box.append(s);
  zoneReport(r, rank);
  const t = r.transport, w = $('wind'); w.replaceChildren();
  if (t && t.mag >= 20) {
    const c = document.createElementNS(ns, 'svg'); c.setAttribute('viewBox', '-20 -20 40 40'); c.setAttribute('aria-hidden', 'true');
    c.innerHTML = `<circle r="18" fill="none" stroke="var(--line)" stroke-width="2"/><text y="-11" text-anchor="middle" font-size="7" fill="var(--mut)">N</text><g transform="rotate(${t.to})"><path d="M0 12 L0 -10" stroke="var(--acc)" stroke-width="3.5" stroke-linecap="round"/><path d="M-5 -6 L0 -13 L5 -6" fill="none" stroke="var(--acc)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/></g>`;
    w.append(c, el('span', null, cmp(t.frm) + ' wind, loading ' + cmp(t.to) + ' slopes'));
  } else w.append(el('span', null, 'Light ridge winds'));
}
document.querySelectorAll('.tab').forEach(t => t.addEventListener('click', () => { const r = D.report[sel], zs = Object.keys(ZPOLY[t.dataset.m]); hiZone = zonesRanked(r).map(z => z.id).find(id => zs.includes(id)); mapSel = t.dataset.m; mapLock = hiZone; render(); }));
let mapLock = null;
const ZCHAIRS = {bowl: ["Lakeview Triple", "Basin Express", "Great Escape Quad", "Sunnyside Double", "Creekside Express"], lakeside: ["Colburn Triple"], northridge: ["Idyle Our T-Bar", "Cedar Park Express"], cedar: ["Cedar Park Express"], stella: ["Stella Express"]};
// Today, zones you can actually ski rank ahead of closed ones (closed zones keep their order behind them).
function zonesRanked(r) { const z = r.zones.slice(); if (D.resort) z.sort((a, b) => zoneShut(a.id, r) - zoneShut(b.id, r)); return z; }
function zoneOpenOn(id, i) {
  if (!D.resort) return true;
  const live = (ZCHAIRS[id] || []).some(n => { const l = liftStatus(n); return l && (l.status === 'open' || l.status === 'scheduled'); });
  const rp = terrain().rep, soon = i >= 1 && rp && (ZCHAIRS[id] || []).some(n => rp.opensTmrw.includes(n));
  return live || soon;
}
function zoneShut(id, r) { return !zoneOpenOn(id, Math.max(0, D.report.indexOf(r))); }
function zoneReport(r, rank) {
  const box = $('zrep'); box.replaceChildren(); const id = hiZone; if (!id) return;
  const Z = ZN[id], zr = r.zones.find(z => z.id === id) || {why: []}, today = D.report.indexOf(r) === 0 && D.resort, shut = zoneShut(id, r);
  const hd = el('div','zrh'), bd = el('span','zrb', shut ? '–' : rank[id] + 1); bd.style.background = RC[rank[id]];
  const tt = el('div'); tt.append(el('b', null, Z.name), el('small', null, 'Faces ' + Z.faces)); hd.append(bd, tt); box.append(hd);
  const why = zr.why.join(' ').toLowerCase(), lines = [];
  const loaded = /loading/.test(why), scoured = /scour/.test(why), crust = /rain crust/.test(why) && !(D.resort && D.report.indexOf(r) <= 1 && (daySnow(0).ob || 0) >= 3);
  if (shut) lines.push(rot(["Not open. We'll get excited when the resort says it's spinning.", "Not open. Stop staring at it like an ex's Instagram.", "Not open yet. Patience, grasshopper. Go ski something with a chair.", "Not spinning. Ropes are ropes, Jerry."]));
  else if (today && openRuns().length <= 4 && D.resort.trails.some(t => t.status === 'open' && (t.zone === id || (id === 'bowl' && ZCHAIRS.bowl.includes(t.chair))))) { box.append(el('p','zrt', ribbon(openRuns()))); }
  else if (r.tie) lines.push("Nothing special anywhere, so this is as good as the rest.");
  if (!shut && !(today && openRuns().length <= 4)) {
    if (loaded) lines.push("Wind's been stacking snow in here, so it's deeper and wind-packed. This is where the goods are, so go get some.");
    if (scoured) lines.push('Wind is stripping it, so expect firm, scraped snow up top.');
    if (crust) { const L = today ? liftsNow() : null, upHere = L ? L.up.filter(n => (ZCHAIRS[id] || []).includes(n)) : null;
      lines.push(L && !upHere.length ? 'Rain crust down low, and ' + (L.ch.filter(n => (ZCHAIRS[id] || []).includes(n)).join(' and ') || 'nothing running') + " doesn't get you above it. You're fucked." : 'Rain crust down low, so keep it up high' + (L ? ' on ' + upHere.join(' and ') : ' where you can') + '.'); }
    // 12/19: the zone note reads the same snow the score uses (measured today + what's still soft), not the raw model median.
    const zi = D.report.indexOf(r), zds = zi >= 0 && zi < 5 ? daySnow(zi) : null, zk = zi >= 0 && zi < 5 ? stokeScore(zi) : null;
    const zFresh = (zds && zds.snow >= 2) || (zk && zk.why2.some(w => /still soft/.test(w))) || r.tmed >= 2;
    if (!loaded && !scoured && !crust) lines.push(zFresh ? 'Fresh snow, no wind bullshit. Go ski it.' : 'Nothing special. Ski it for the terrain, because the snow sure as hell isn\'t the draw.');
  }
  if (lines.length) box.append(el('p','zrt', lines.join(' ')));
  // lifts
  const lw = el('div','zrl');
  for (const n of ZCHAIRS[id] || []) { const l = liftStatus(n), c = el('span','lchip'); c.append(el('i','dot ' + sCls(l && l.status)), n.replace(/ (Triple|Quad|Double|Express|T-Bar)$/, '')); if (today) c.title = sTxt(l); lw.append(c); }
  if (today) box.append(lw);
  // runs to poke into
  const picks = (Z.lifts.split(':')[1] || '').split(',').map(s => s.trim()).filter(Boolean);
  let runs = [];
  if (today) { runs = D.resort.trails.filter(t => (t.zone === id || (id === 'bowl' && (ZCHAIRS.bowl.includes(t.chair)))) && t.status === 'open');
    runs.sort((a, b) => (b.groomed !== 'No') - (a.groomed !== 'No')); }
  const pw = el('div','zrp');
  if (runs.length) { pw.append(el('span','zrk','Poke into')); runs.slice(0, 10).forEach(t => pw.append(el('span','rchip' + (t.groomed !== 'No' ? ' g' : ''), t.name + (t.groomed !== 'No' ? ' · groomed' : '')))); }
  else if (picks.length && !shut) { pw.append(el('span','zrk', today ? 'Poke into' : 'Where to look')); picks.forEach(p => pw.append(el('span','rchip', p))); }
  box.append(pw);
  if (/past the boundary/i.test(why)) box.append(el('p','zri', 'Out the gates, this is exactly where IPAC flags slab problems. Inside the ropes, patrol has it.'));
}
const DIRS = ["N","NE","E","SE","S","SW","W","NW"];
const cmp = (d) => DIRS[Math.floor(((d % 360) + 22.5) / 45) % 8];

// Timeline of thirds across all days, as absolute times (Pacific is UTC-8 in ski season; PDT handled by offset of the date).
const ptOffset = (iso) => { const d = new Date(iso + 'T12:00:00Z'); const s = d.toLocaleString('en-US', {timeZone:'America/Los_Angeles', timeZoneName:'short'}); return /PDT/.test(s) ? 7 : 8; };
const at = (iso, h) => Date.parse(iso + 'T00:00:00Z') + (h + ptOffset(iso)) * 3600e3;
const TL = [];
D.report.forEach((d, i) => {
  const prev = new Date(Date.parse(d.day + 'T12:00:00Z') - 864e5), prevLab = prev.toLocaleDateString('en-US', {weekday:'short', month:'short', day:'numeric', timeZone:'UTC'});
  const dl = new Date(d.day + 'T12:00:00Z').toLocaleDateString('en-US', {weekday:'short', month:'short', day:'numeric', timeZone:'UTC'});
  if (d.ov) TL.push({day:i, gday:i-1, k:'ov', lab:'Night', hrs:'6 PM–6 AM', date: prevLab, start: at(d.day, -6), end: at(d.day, 6), b: d.ov});
  [['AM','AM','6–10',6,10],['Mid','Midday','10–2',10,14],['PM','PM','2–6',14,18]].forEach(([k, lab, hrs, h0, h1]) => { if (d.blocks[k]) TL.push({day:i, gday:i, k, lab, hrs, date: dl, start: at(d.day, h0), end: at(d.day, h1), b: d.blocks[k]}); });
});
function grid5() {
  const t = $('grid5'); t.replaceChildren();
  const nowT = Date.now();
  const dh = el('tr','dh'), bh = el('tr','bh'); dh.append(el('th')); bh.append(el('th'));
  const GT0 = TL.filter(x => x.gday >= 0); if (selB < 0 || selB >= GT0.length) { selB = firstOf(sel); if (selB < 0) selB = Math.max(0, GT0.findIndex(x => x.end > nowT)); }
  const GT = TL.filter(x => x.gday >= 0);
  D.report.forEach((d, i) => { const cols = GT.filter(x => x.gday === i); if (!cols.length) return;
    const th = el('th', null, new Date(d.day + 'T12:00:00Z').toLocaleDateString('en-US', {weekday:'short', month:'short', day:'numeric', timeZone:'UTC'})); th.colSpan = cols.length;
    const v = el('span', 'gw', GW(stokeScore(i).s)); v.style.background = GC(stokeScore(i).s); th.append(v); /* same word and color as the score tile */ th.className = 'dclick' + (i === sel ? ' dsel' : ''); th.tabIndex = 0; th.setAttribute('role','button');
    th.addEventListener('click', () => pick(i)); th.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(i); } }); dh.append(th);
    cols.forEach((x, j) => { const k = GT.indexOf(x), h = el('th', (j === 0 ? 'g0 ' : '') + 'bclick' + (k === selB ? ' selc' : '') + (x.start <= nowT && x.end > nowT ? ' curh' : ''), x.lab); h.dataset.i = k; h.tabIndex = 0; h.setAttribute('role','button'); h.setAttribute('aria-pressed', k === selB);
      h.addEventListener('click', () => pickB(k)); h.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pickB(k); } }); bh.append(h); }); });
  const hd = el('thead'); hd.append(dh, bh); t.append(hd);
  const br = el('tr','bars'); br.append(el('th', null, 'Summit snow'));
  const mx = Math.max(1, ...GT.map(x => x.b.ss || 0));
  GT.forEach((x, k) => { const td = el('td', (x.k === 'AM' ? 'g0 ' : '') + (k === selB ? 'selc ' : '') + (x.end <= nowT ? 'past' : '')), bar = el('i'); bar.style.height = Math.max(x.b.ss >= 0.05 ? 3 : 0, Math.round((x.b.ss || 0) / mx * 40)) + 'px'; if (x.b.rv >= 0.02 && x.b.sv < 0.05) bar.className = 'rn'; td.append(bar); td.dataset.i = k; td.addEventListener('click', () => pickB(k)); br.append(td); });
  hd.append(br);
  
  const body = el('tbody');
  const snowBg = (v) => v < 0.05 ? 'color:var(--mut)' : `background:color-mix(in srgb,var(--pow) ${Math.min(18 + v * 16, 80)}%,transparent);font-weight:700`;
  const snv = (v) => v < 0.05 ? '–' : sn(v);
  const tempBg = (v) => v == null ? '' : v > 32 ? 'color:var(--warm);font-weight:700' : '';
  const RAIN = 'color:var(--warm);font-weight:700';
  const rows = [
    ['Summit', x => [snv(x.b.ss), snowBg(x.b.ss)]],
    ['Village', x => x.b.rv >= 0.02 && x.b.sv < 0.05 ? ['rain', RAIN] : [snv(x.b.sv), snowBg(x.b.sv)]],
    ['Outback', x => x.b.rb >= 0.02 && x.b.sb < 0.05 ? ['rain', RAIN] : [snv(x.b.sb), snowBg(x.b.sb)]],
    ['Summit', x => [f0(x.b.ts) + '°', tempBg(x.b.ts)], false, 'Temp °F'],
    ['Village', x => [f0(x.b.tv) + '°', tempBg(x.b.tv)]],
    ['Outback', x => [f0(x.b.tb) + '°', tempBg(x.b.tb)]],
    ['Summit', x => [x.b.wcs == null ? '—' : f0(x.b.wcs) + '°', x.b.wcs != null && x.b.wcs <= -10 ? 'color:var(--pow);font-weight:700' : ''], false, 'Wind chill °F'],
    ['Village', x => [x.b.wcv == null ? '—' : f0(x.b.wcv) + '°', x.b.wcv != null && x.b.wcv <= -10 ? 'color:var(--pow);font-weight:700' : '']],
    ['Outback', x => [x.b.wcb == null ? '—' : f0(x.b.wcb) + '°', x.b.wcb != null && x.b.wcb <= -10 ? 'color:var(--pow);font-weight:700' : '']],
    ['Freezing', x => [x.b.fz == null ? '—' : (Math.round(x.b.fz / 100) / 10).toFixed(1) + 'k', x.b.fz > 4700 ? 'color:var(--warm);font-weight:700' : ''], false, 'Freezing & wind'],
    ['Summit gust', x => [f0(x.b.g), x.b.g >= WH ? 'color:var(--warm);font-weight:700' : '']]];
  const gh = (lab) => { const tr = el('tr','grp'), td = el('td', null, lab); tr.append(td); const f = el('td'); f.colSpan = GT.length; tr.append(f); body.append(tr); };
  gh('Snow, inches');
  rows.forEach(([name, fn, , grp]) => {
    if (grp) gh(grp);
    const tr = el('tr'); tr.append(el('td', null, name));
    GT.forEach((x, j) => { const [txt, st] = fn(x), td = el('td', (x.k === 'AM' ? 'g0 ' : '') + (j === selB ? 'selc ' : '') + (x.end <= nowT ? 'past' : ''), txt); if (st) td.style.cssText = st; td.dataset.i = j; td.addEventListener('click', () => pickB(j)); tr.append(td); });
    body.append(tr);
  });
  t.append(body);
  detail(GT[selB]);
}
const UPPER = ["Lakeview Triple", "Great Escape Quad", "Colburn Triple", "Idyle Our T-Bar", "Stella Express"];
function liftsNow() { const R = D.resort; if (!R) return null; const ch = R.lifts.filter(l => (l.status === 'open' || l.status === 'scheduled') && !/Carpet/.test(l.name)).map(l => l.name); return {ch, up: ch.filter(n => UPPER.includes(n))}; }
function dens(T) { return T <= 15 ? [5, 'cold smoke'] : T <= 22 ? [7, 'blower'] : T <= 27 ? [9, 'creamy'] : T <= 31 ? [12, 'heavy'] : [16, 'glue']; }
function crowd(iso, snow) {
  const d = new Date(iso + 'T12:00:00Z'), dw = d.getUTCDay(), m = d.getUTCMonth() + 1, dd = d.getUTCDate();
  const nth = (mon, wd, n) => { const x = new Date(Date.UTC(d.getUTCFullYear(), mon - 1, 1)); let c = 0; for (let k = 1; k <= 31; k++) { x.setUTCDate(k); if (x.getUTCMonth() !== mon - 1) break; if (x.getUTCDay() === wd && ++c === n) return k; } return -1; };
  const holiday = (m === 12 && dd >= 19) || (m === 1 && dd <= 4) || (m === 1 && dd === nth(1, 1, 3)) || (m === 2 && dd === nth(2, 1, 3)) || (m === 11 && dw === 5 && dd - 1 === nth(11, 4, 4));
  let lv = (dw === 0 || dw === 6 || holiday) ? 1 : 0; if (snow >= 6) lv++;
  const why = [dw === 0 || dw === 6 ? 'weekend' : null, holiday ? 'holiday' : null, snow >= 6 ? 'powder day' : null].filter(Boolean).join(' + ');
  return [['Chill', 'Crowds: chill. Walk-on laps.'], ['Busy', 'Crowds: busy (' + why + '). Get there early.'], ['Zoo', 'Crowds: a fucking zoo (' + why + '). First chair or don\'t bother.']][Math.min(lv, 2)];
}
function openRuns() { return D.resort ? D.resort.trails.filter(t => t.status === 'open') : null; }
function ribbon(OR) {
  const g = OR.filter(t => t.groomed !== 'No').map(t => t.name), u = OR.filter(t => t.groomed === 'No').map(t => t.name);
  let s = "You're fucked. Have fun skiing the white ribbon of death (" + (g.length ? g.join(', ') : OR.map(t => t.name).join(', ')) + ').';
  if (g.length && u.length) s += ' The only other open runs are ungroomed: ' + u.join(', ') + '.';
  return s + ' ' + barTip(0, 4);
}
// Snow-feel lines for the forecast blocks: a pool per surface, rotated by date and block so neighbouring
// blocks never read the same. n = amount string (e.g. 1.2″). Keep adding lines; never collapse a pool to one.
const FEEL = {
  groom: ["Cold, packed, and fast. Corduroy that holds an edge all day.", "Carve it up before the Spokane crowd shows up and scrapes it off.", "Fast cord, cold snow. Go put a bend in your skis.", "Cold groomers. Go fast, scare a ski patroller, then go hunt stashes in the trees.", "Packed and cold. Ski it like you stole it.",
    () => 'Corduroy day. Fresh cord at 9, hardpack by 11. Get there early or ski scraped-off moguls with the Jerrys.',
    () => 'Chalky and fast. Arc it, lean on it, pretend you\'re on the World Cup until a kid in a pizza wedge cuts you off.',
    () => 'Packed powder, edges bite. Carve the groomers, then go dig in the trees where the locals hide the goods.',
    () => 'Dry, grippy groomers. Speed check optional. Ski patrol\'s radar gun is not.',
    () => 'Hardpack hero turns. Good day to work on your form instead of blaming the snow.',
    () => 'Groomers are buttery. Off-piste is tracked up where the tourists go, so ski where they don\'t.'],
  hero: ["{n} of fresh on a soft base. Grippy, forgiving, and you'll brag about it at Pucci's.", "Hero conditions: {n} of fresh. Ski the stuff you usually sideslip.", "Soft and grippy with {n} of fresh. Even Jerry from Spokane is linking turns.", "Confidence snow. {n} of fresh. Go take the line you've been chickening out of.",
    n => n + ' of soft fresh on a good base. Even your buddy who "used to race" looks decent.',
    n => 'Recycled-pow vibes. ' + n + ' of fresh fills in the tracks. Low-tide powder, high-tide ego.',
    n => n + ' of new. Not a face shot, but it\'s ankle-tickle soft. Take it.',
    n => 'Freshies lite: ' + n + '. Enough to make the bumps forgiving and your knees grateful.',
    n => n + ' of soft stuff on top of packed. Hit the bumps while they\'re still pillowy.',
    n => 'Dust that skis bigger than it is. ' + n + ' over a soft base. Confidence-boosting turns all day.'],
  dense: [n => n + ' of dense fresh. Soft but sticky.',
    n => n + ' of heavy fresh. Skis like cake batter. Keep your weight centred or it\'ll grab your tips.',
    n => n + ' of thick stuff. Fat skis and strong thighs. Tomorrow you\'ll feel every turn.',
    n => n + ' of wet-ish fresh. Dial back the speed or it\'ll throw you over the bars.',
    n => n + ' of sticky snow. Groomers are fine. Off-piste is a leg-burner.'],
  dust: [n => 'Dust on crust. ' + n + ' of fresh over a refrozen layer. Looks great, skis like a cheese grater where it\'s tracked. Fall and it\'ll take your ass off.',
    n => n + ' of fresh frosting on a frozen cake. First run is fun. Third run is ice-skating in a nightclub.',
    n => 'Dust on crust: ' + n + ' over boilerplate. Every turn sounds like ripping Velcro. Sharpen your edges.',
    n => 'Lipstick on a pig. ' + n + ' covering a rain crust. Stay on the groomers if you like your ACL.',
    n => n + ' hiding a crust. Fine until it isn\'t. Ski it like a trust fall with a stranger.',
    n => 'Pretty on top, mean underneath: ' + n + ' over ice. Like a dating profile.'],
  mank: [h => h ? 'Mank. Warm, gray, and it sucks ass. Everything open is mashed potatoes turning to Slurpee.' : 'Mank. Warm and gray, so it\'s mashed potatoes up top and a Slurpee down low.',
    h => 'Mank. Gray, warm, and heavy. You\'ll come home soaked from the inside out.',
    h => 'Snow-cone season. Wet slop that grabs your skis and steals your joy.',
    h => 'Warm and gray, so it skis like wet cement. Your quads will file a complaint.',
    h => 'Mank: snow the texture of a Starbucks Frappuccino. Tastes worse.'],
  corn: [() => "Corn cycle. Sleep in, the E–S faces aren't worth a damn until late morning.",
    () => 'Spring-ish corn. Ice at 9, butter at noon, mashed potatoes by 3. Time your laps.',
    () => 'Corn harvest. Wait for the sun to cook the E faces, then pounce before it turns to slush.',
    () => 'Sun-softened corn on the sunny side. Bring sunscreen and a can of PBR for the lift line.'],
  ice: [() => 'Firm and fast. The old rain crust is locked up like a hockey rink underneath, so sharpen your edges or eat shit.',
    () => 'Boilerplate. If you can hear your edges, so can everyone in the lift line.',
    () => 'Ice coast vibes in Idaho. Fresh tune or bust. Your hip pads need a workout too.',
    () => 'Refrozen and bulletproof. Ski it like you owe it money: quiet, careful, and quick.',
    () => 'Hard as a frozen Costco chicken. Stay on the groomed stuff, which is only mostly ice.'],
  crustsoft: [() => 'Refrozen crust. It may soften a bit on sunny faces.',
    () => 'Crusty early, maybe a little give by noon on the sunny side. Don\'t bet the farm.',
    () => 'Breakable crust in the shade, corn-ish in the sun. Follow the light.'],
  wind: [() => 'Wind buff and chalk on the ridges, packed powder on the groomers.',
    () => 'Wind-buffed chalk up top. Fast, smooth, carvable, and someone\'s goggles are blowing off the chair.',
    () => 'Wind did the grooming up high: chalky, fast and edgy. Lee pockets might hold a soft surprise.',
    () => 'Sastrugi on the ridges, chalk in the lees. Pick your line, don\'t just point it.'],
  leftover: [n => "The storm's " + n + " is still out there. Groomers are soft, the trees and the edges still have stashes if you know where to dig.",
    n => "Day-after leftovers from " + n + ". The obvious lines got chopped, so go hunting in the trees and off the cat tracks.",
    n => n + " from the storm means soft chop today. Pow hogs ate the front, the stashes are hiding where the tourists are scared to go.",
    n => "Second-day pow off " + n + ". Chalky chop on the groomers' edges, untracked pockets for anyone who skis to them."],
  firm: [() => 'Packed and firm.',
    () => 'Firm and scraped. Groomers ski fine, everything else is a moguled mess of yesterday\'s regrets.',
    () => 'Hardpack. Good day for laps, technique, and a long lunch.',
    () => 'Firm, fast and a little scratchy. Edges sharp, expectations moderate.'],
  flat: [() => "Flat light. Trees help, if they're open.",
    () => 'Flat light. Skiing inside a ping-pong ball. Trees give you contrast, if they\'re open.',
    () => 'Flat light, so you\'ll find every bump with your knees. Hug the tree line if it\'s open.',
    () => 'Vertigo special: white sky, white snow. Stick near trees or something with edges you can see.',
    () => 'Schweitzer Sunshine. You can\'t see your own tips, so ski the trees and let the trunks tell you which way is down.',
    () => 'Full Schweitzer Sunshine: fog so thick you\'ll find the moguls with your teeth. Tree line or bust.',
    () => 'Classic Schweitzer Sunshine. Ski by Braille and follow the fall line by vibes.',
    () => 'Socked in with Schweitzer Sunshine. Stay near the trees and pray someone groomed it.'],
  blower: ["Holy shit. Blower pow, {d}{p} ({n}).", "{n} of cold smoke{p}. {d}. Cancel your therapist, this is cheaper.", "Blower. {d}{p}, {n}. Breathe through your teeth.", "This is why you moved to North Idaho. {n} of blower{p}, {d}.", "{d} cold smoke{p} ({n}). The Spokane crowd is still scraping their windshields. Go.", "Champagne pow. {n}{p}, {d}. Tell no one. Not your boss, not your buddy, nobody.", "Dumb deep and dumb light. {n}{p}, {d}.", "{n} of fluff{p}, {d}. You'll be coughing snow out of your lungs at lunch."],
  creamy: ["Hell yes. Creamy pow, {d}{p} ({n}).", "{n} of buttery goodness{p}. {d}. You'll think about these turns at work for a week.", "Creamy, {d}{p} ({n}). Surfy, forgiving, stupid fun.", "Cream cheese pow. {n}{p}, {d}. Point 'em and grin.", "{d} and creamy{p} ({n}). Even your buddy who \"mostly snowboards now\" will look good.", "Prime Inland Northwest goods. {n} of creamy{p}, {d}.", "{n} of the good stuff{p}. {d}. Smooth as a lake morning."],
  heavy: ["Heavy pow, {d}{p} ({n}). Mashed potatoes by afternoon.", "{n} of dense fresh{p}. {d}. Your quads will file a complaint by noon.", "Thick, {d}{p} ({n}). Ski it early before it turns to oatmeal.", "{n}{p}, {d}, and heavy as a wet golden retriever. Still pow, though.", "Heavy but honest. {n}{p}, {d}. Bring legs and Advil.", "Dense fresh, {d}{p} ({n}). Lean back and you're done."],
  concrete: ["Cascade concrete, {d}{p} ({n}). Wet and grabby.", "{n} of wet cement{p}. {d}. Knee ligaments, say your goodbyes.", "Glue. {n}{p}, {d}. It stops you dead and laughs about it.", "It's snowing, technically. {n} of soggy cement{p}, {d}.", "Heart-attack snow. {n}{p}, {d}. Shovel it, don't ski it.", "{n} of wet sludge{p}, {d}. Your skis weigh 40 pounds after one turn."],
  soft: ["Soft refresh, not a fucking dump. {n} of {q} snow{p}.", "{n} of {q} snow{p}. Enough to soften the groomers, not enough to brag about.", "A little love from the sky: {n}{p}, {q}. Not call-in-sick material.", "{n} of {q}{p}. Fun on the groomer edges, bony in the trees.", "Topped off with {n} of {q} snow{p}. Instagram will call it a powder day. Instagram lies.", "Refresh day. {n}{p}, {q}. Hunt the stashes, skip the tracked crap.", "{n} of {q}{p}. Like a fresh coat of paint on a beater car."],
  // 12/29 Ryan read "Overnight reload: 1.5″" as snow that already fell. These are forecasts for the coming night: say so.
  reload: ["Forecast tonight: {n} of {q}, ready for first chair in the morning.", "Models call for {n} of {q} tonight. Set an alarm.", "Tonight's night shift should deliver {n} of {q}. First chair or you're a loser.", "{n} of {q} forecast tonight. Be in line before the coffee kicks in."],
  boiler: ["Quiet night. Today's slop freezes into boilerplate by morning, so bring edges or bring excuses.", "Clear and cold overnight. Today's mush is tomorrow's ice rink.", "Overnight refreeze. First chair is going to sound like nails on a chalkboard.", "Everything locks up overnight. Sleep in and let it soften."],
  tooHosed: ["Nothing's open. You're fucked. Wax your skis and sulk.", "Nothing's spinning. Go to Sandpoint and stare at the lake.", "Lifts are closed. Tune your skis and pretend."],
  quiet: [() => 'Quiet night.', () => 'Quiet night. Groomers get their beauty sleep.', () => 'Nothing falling overnight. Cats go to work.', () => 'Dry night. Same snow, fresh cord.']
};
FEEL.softDeep = FEEL.soft.filter(l => !/bony|not a fucking dump|Instagram lies|beater car/.test(l));
function vary(k, x, a) {
  const P = wk(FEEL[k], x && D.report[x.gday] ? D.report[x.gday].day : null), G = TL.filter(q => q.gday >= 0), i = Math.max(0, G.indexOf(x));
  const d0 = new Date(D.report[0].day + 'T12:00:00'), doy = Math.floor((d0 - new Date(d0.getFullYear(), 0, 0)) / 864e5);
  const f = P[(doy * 3 + i) % P.length];
  if (typeof f === 'function') return f(a && a.n !== undefined && typeof a === 'object' ? a.n : a);
  const v = typeof a === 'object' && a ? a : {n: a};
  let t = f; for (const k in v) t = t.split('{' + k + '}').join(v[k]);
  return t.replace(/(^|[.!?:] )([a-z])/g, (m, x, y) => x + y.toUpperCase()).replace(/^[a-z]/, c => c.toUpperCase());
}
function skier(x) {
  const b = x.b, out = [], night = x.k === 'ov';
  const G = TL.filter(q => q.gday >= 0), i = G.indexOf(x), back = (n) => G.slice(Math.max(0, i - n), Math.max(0, i));
  const L = liftsNow(), today = x.gday === 0 && !!L, hosed = today && !L.up.length;
  const OR = today ? openRuns() : null, few = !!OR && OR.length > 0 && OR.length <= 4;
  const lowOnly = hosed && !night, S = q => lowOnly ? (q.b.sv || 0) : (q.b.ss || 0), place = lowOnly ? " on what's open" : ' up top';
  const recent = back(3).reduce((a, q) => a + S(q), 0), now = S(x); let tot = now + recent;
  // 3″+ measured today buries whatever thaw or rain the models had earlier: no crust/boilerplate talk through tomorrow.
  const _d0 = D.resort ? daySnow(0) : null, buriedNow = !!_d0 && x.gday >= 0 && x.gday <= 1 && ((_d0.ob || 0) >= 3 || (!EVE && x.gday === 0 && _d0.prior && (_d0.prior.v24 || 0) >= 3) || (_d0.prior && ((_d0.prior.tot || 0) >= 6 || (!EVE && todayBank() >= 5))));  // 12/23: a storm aging out of the 48 h window is still there if it stayed cold  // 12/19 Ryan: 10″ in 48 h = stashes for locals, never 'fat skis away'
  // 12/27 Ryan: today's notes must use the measured overnight (5″ on the stake), not the model's overnight block.
  if (x.gday === 0 && !night && _d0 && (_d0.ob || 0) > 0) tot = Math.max(tot, _d0.ob + (x.k === 'AM' ? now : back(3).filter(q => q.k !== 'ov' && q.gday === 0).reduce((a, q) => a + S(q), 0) + now));
  // 12/31 Ryan ("put all this together much better", 106% snowpack, 13″ in 48 h, "all time" skiing): today's note says the
  // measured snow fell overnight, stacks it on the still-soft 48 h total, and never calls a deep base "bony".
  const ovn = x.gday === 0 && !night && !!_d0 && (_d0.ob || 0) > 0, RT = ovn && buriedNow ? recentTot() : null;
  const stack = ovn ? Math.max(tot, RT ? RT.tot || 0 : 0) : tot, SP = D.snowpack;
  const deep = (SP && SP.pct >= 85) || stack >= 6 || (D.resort && D.resort.snow && +((D.resort.snow.village || {}).Last7DaysIn) >= 15);
  const P48 = D.past48, crust = !buriedNow && (back(8).some(q => q.b.tv > 32.5 || (q.b.rv >= 0.02 && q.b.sv < 0.05)) || (i < 6 && !!P48 && (P48.tvmax > 33 || P48.rv > 0.05) && back(8).reduce((a, q) => a + (q.b.ss || 0), 0) < 3)) && b.tv < 32;
  const windy = back(3).concat([x]).some(q => q.b.g >= 25);
  const T = lowOnly ? b.tv : b.ts, rainV = b.rv >= 0.02 && b.sv < 0.05, rainB = b.rb >= 0.02 && b.sb < 0.05;
  let feel;
  if (ovn && _d0.ob >= 3 && stack >= 6 && stack > tot) {  // 1/1: 1″ on top of an old 14″ is leftovers, not boot-top blower
    feel = vary(T <= 20 ? 'blower' : T <= 27 ? 'creamy' : T <= 31 ? 'heavy' : 'concrete', x, {d: stack >= 12 ? 'boot-top' : 'shin-deep', p: _d0.prior && _d0.prior.where === 'summit' ? place : ' at the village', n: sn(RT.tot) + ' in ' + RT.h + ' h'}) + ' ' + sn(_d0.ob) + ' of it fell overnight.';
  } else if (tot >= 6) {
    feel = vary(T <= 20 ? 'blower' : T <= 27 ? 'creamy' : T <= 31 ? 'heavy' : 'concrete', x, {d: tot >= 12 ? 'face-shot deep' : tot >= 8 ? 'boot-top' : 'shin-deep', p: place, n: sn(tot) + (ovn ? ' overnight' : now >= 0.3 && recent >= 0.3 ? ' storm total' : '')});
  } else if (tot >= 3) {
    feel = (ovn ? 'Fell overnight: ' : '') + vary(deep ? 'softDeep' : 'soft', x, {n: sn(tot), q: T <= 20 ? 'light, dry' : T <= 27 ? 'creamy' : T <= 31 ? 'dense' : 'wet, sticky', p: place}) + (crust ? ' A crust lurks underneath, so stay light on your edges.' : '');
  } else if (tot >= 0.3) {
    feel = vary(crust ? 'dust' : T <= 28 ? 'hero' : 'dense', x, sn(tot));
  } else if (b.tv > 34 || rainV) {
    feel = b.cc >= 70 ? vary('mank', x, hosed) : vary('corn', x);
  } else if (crust) {
    feel = vary(b.tv < 28 ? 'ice' : 'crustsoft', x);
  } else if (buriedNow && (x.gday === 1 || (_d0.ob || 0) < 3)) {
    feel = vary('leftover', x, sn(Math.max(_d0.ob || 0, _d0.prior ? recentTot().tot || 0 : 0)));
  } else if (windy && T <= 26 && !hosed) {
    feel = vary('wind', x);
  } else feel = vary(T <= 26 ? 'groom' : 'firm', x);
  // The amount in a note is a 24 h running total (this block plus the three before it), so say so when most fell earlier.
  if (!night && tot >= 0.3 && tot < 6 && Math.abs(tot - now - recent) < 0.01 && recent >= 0.3)
    feel += " That's over 24 hours, with " + (now >= 0.05 ? sn(now) : 'nothing new') + ({AM: ' in the morning.', Mid: ' at midday.', PM: ' in the afternoon.'}[x.k] || '.');
  if (tot >= 3 && !night) { const [pc, w] = dens(T); feel += ' Call it ~' + pc + '% water, ' + w + '.'; }
  if (now >= 0.5 && i > 0) { const pv = G[i - 1], pT = lowOnly ? pv.b.tv : pv.b.ts;
    if (crust && T < 32) feel += " Bond's shit: it's sitting on a rain crust, so it'll slide on anything steep.";
    else if (S(pv) >= 0.5 && T > pT + 3) feel += ' Upside-down storm: warming as it snows, dense on top of light. Grabby as hell.';
    else if (S(pv) >= 0.5 && T < pT - 3) feel += ' Right-side-up storm: cooling as it snows. The good stuff.'; }
  if (night) {
    if (now >= 0.3) out.push((now >= 6 ? 'Fuck yes. ' : '') + vary('reload', x, {n: sn(now), q: T <= 20 ? 'blower' : T <= 27 ? 'creamy fresh' : 'dense snow'}));
    else out.push(vary(!buriedNow && back(4).some(q => q.b.tv > 32.5 || (q.b.rv >= 0.02 && q.b.sv < 0.05)) && b.tv < 31 ? 'boiler' : 'quiet', x));
    return out.join(' ');
  }
  if (today && (!L.ch.length || (OR && !OR.length))) return feel + ' ' + vary('tooHosed', x);
  out.push(feel);
  if (few) { out.push((rainV ? "And it's about to piss on you. " : '') + ribbon(OR)); }
  else if (rainV) out.push(hosed ? "You're fucked. " + (L.ch.length === 1 ? 'One chair' : 'Only ' + L.ch.join(' and ')) + ", nothing up high, and you're about to get pissed on. Lap it early, then bail. " + barTip(x.gday, 2) : (/^Mank|Snow-cone|wet cement|Frappuccino/.test(feel) ? 'Rain at the village and below.' : 'Rain at the village and below. Mank down low.') + (today ? ' Stay up on ' + L.up.join(' and ') + '.' : ' Stay high, if the upper lifts are open.'));
  else if (rainB && !(today && !L.ch.includes('Stella Express'))) out.push('Rain at the Outback base. A soggy run-out.');
  else if (b.fz > 4700) out.push('Snow below about ' + (Math.round(b.fz / 100) * 100).toLocaleString() + ' ft turns heavy' + (hosed ? ", and nothing open gets you above it." : '.'));
  const day = D.report[x.gday];
  if (today && !few) {
    // Powder: ungroomed runs first. Firm: groomers first. Only name the chairs when it's a short list (no 9-lift run-on).
    // 12/31 Ryan: the runs must match the day's best bet, not the first four on the resort's list.
    const bz = day && !day.tie ? zonesRanked(day).find(z => zoneOpenOn(z.id, 0)) : null, BZ = bz ? OR.filter(t => (ZCHAIRS[bz.id] || []).includes(t.chair)) : [];
    const pow = tot >= 3 || stack >= 3, pick = (BZ.length >= 2 ? BZ : OR).slice().sort((a, c) => pow ? (a.groomed !== 'No') - (c.groomed !== 'No') : (c.groomed !== 'No') - (a.groomed !== 'No')).slice(0, 12).filter((t, j, A) => { const st = ({AM: 0, Mid: 4, PM: 8}[x.k] || 0); return A.length - st >= 4 ? j >= st : true; }).slice(0, 4).map(t => t.name + (pow ? '' : t.groomed !== 'No' ? ' (groomed)' : ''));
    out.push('Go: ' + (BZ.length >= 2 ? ZN[bz.id].name + ' (' + pick.join(', ') + ')' : pick.join(', ')) + (L.ch.length && L.ch.length <= 3 ? ' off ' + L.ch.join(' and ') : '') + '.');
  } else if (!today && day && !day.tie) { const best = (day.zones || []).find(z => zoneOpenOn(z.id, x.gday));
    if (best) out.push('Go: ' + ZN[best.id].name + '.'); }
  const tr = day && day.transport;
  if (b.g >= WH) out.push('Gusts near ' + f0(b.g) + ' mph. ' + (hosed ? 'Even ' + L.ch[0] + ' could go on wind hold.' : 'Wind holds are likely on Lakeview and Great Escape.'));
  else if (b.g >= 28 && tr && tr.mag >= 60 && !hosed) out.push('Ridge wind is scouring the ' + cmp(tr.frm) + ' faces and loading pockets on the ' + cmp(tr.to) + '-facing lees.');
  if (b.vt != null && b.vt < b.tv - 1) out.push(b.vlc >= 60 && b.cc < 60 ? "Inversion: town's socked in fog while you're in the sun. Gloat accordingly." : "Inversion: it's warmer up here than in town.");
  if (b.cc < 50 && b.tv >= 30 && tot < 1 && !rainV) out.push('Sun clock: E faces soften around 10, S by 12:30, W after 2. Chase it clockwise.');
  if (b.cc >= 85 && !(today && x.k !== 'AM' && skyCleared())) out.push(today ? (OR.some(t => t.glades) ? "Schweitzer Sunshine, so you can't see a thing. Hide in the trees." : "Schweitzer Sunshine, so you can't see a thing. No trees open to hide in, so squint and pray you don't eat shit.") : vary('flat', x));
  if (x.k === 'PM' && tot < 3 && (rainV || crust || few || b.tv > 34) && !out.some(t => /Pucci|Taps|Yurt|Sky House|Powder Hound/.test(t))) out.push('Après early: ' + barTip(x.gday, 3));
  return out.join(' ');
}
function detail(x) {
  const box = $('bdet'); box.replaceChildren(); if (!x) return;
  const b = x.b, h = el('div','bdh'); h.append(el('b', null, x.date + ' · ' + x.lab), el('span', null, x.hrs + ' PT'));
  const G = TL.filter(q => q.gday >= 0), pi = G.indexOf(x);
  const sum = el('p','bsum', skier(x));
  const lv = el('div','blv');
  for (const [nm, ft, sk, tk, rk] of [["Summit","6,389 ft","ss","ts",null],["Village","4,700 ft","sv","tv","rv"],["Outback","3,960 ft","sb","tb","rb"]]) {
    const L = el('div','bl'), n = el('span','nm', nm); n.append(el('small', null, ft)); L.append(n);
    const v = el('span','bv'); if (rk && b[rk] >= 0.02 && b[sk] < 0.05) { v.textContent = b[rk].toFixed(2) + '″ rain'; v.classList.add('rn'); } else v.textContent = sn(b[sk]);
    L.append(v, el('span', 'bt' + (b[tk] > 32 ? ' warm' : ''), f0(b[tk]) + '°')); if (b[sk] >= 0.5) { const [pc, w] = dens(b[tk]); L.append(el('small','bn dn2', '~' + pc + '% · ' + w)); } lv.append(L);
  }
  const ms = Object.entries(b.models), nm = ms.length;
  // rain agreement note on the cards
  [['rv','sv',1],['rb','sb',2]].forEach(([rk, sk, idx]) => { const n = ms.filter(([, v]) => v[rk] >= 0.02 && v[sk] < 0.05).length;
    if (n && !(b[rk] >= 0.02 && b[sk] < 0.05)) lv.children[idx].append(el('small','bn', n + ' of ' + nm + ' models: rain')); });
  const ft = el('p','bft'); ft.append('Freezing level ', el('b', null, fz(b.fz)), '  ·  Summit gust ', el('b', null, f0(b.g) + ' mph'));
  const mk = (title, cols, cell, medCell) => {
    const w = el('div','mtw'), t = el('table','mt'), th = el('thead'), hr = el('tr'); hr.append(el('th', null, title)); cols.forEach(c => hr.append(el('th', null, c))); th.append(hr); t.append(th);
    const bd = el('tbody'), mr = el('tr','med'); mr.append(el('td', null, 'Median')); medCell.forEach(c => mr.append(c)); bd.append(mr);
    for (const [m, v] of ms) { const rr = el('tr'); rr.append(el('td', null, m)); cell(v).forEach(c => rr.append(c)); bd.append(rr); }
    t.append(bd); w.append(t); return w; };
  const snowTd = (s, rn) => rn != null && rn >= 0.02 && s < 0.05 ? el('td','rn', 'rain') : el('td', s >= 0.05 ? 'sn' : 'z', s >= 0.05 ? sn(s) : '–');
  const tmpTd = (v) => el('td', v > 32 ? 'rn' : null, f0(v) + '°');
  const g = el('div','mgrid');
  g.append(mk('Snow', ['Summit','Village','Outback'], v => [snowTd(v.ss), snowTd(v.sv, v.rv), snowTd(v.sb, v.rb)], [snowTd(b.ss), snowTd(b.sv, b.rv), snowTd(b.sb, b.rb)]));
  g.append(mk('Temp', ['Summit','Village','Outback'], v => [tmpTd(v.ts), tmpTd(v.tv), tmpTd(v.tb)], [tmpTd(b.ts), tmpTd(b.tv), tmpTd(b.tb)]));
  const fk = v => v == null ? '—' : (Math.round(v / 100) / 10).toFixed(1) + 'k';
  g.append(mk('Freezing & wind', ['Level','Gust'], v => [el('td', v.fz > 4700 ? 'rn' : null, fk(v.fz)), el('td', v.g >= WH ? 'rn' : null, f0(v.g))], [el('td', b.fz > 4700 ? 'rn' : null, fk(b.fz)), el('td', b.g >= 40 ? 'rn' : null, f0(b.g))]));
  let note = '';
  if (nm >= 3) { const vals = ms.map(([, v]) => v.ss).sort((a, c) => a - c), med = vals[Math.floor(vals.length / 2)], far = ms.reduce((a, c) => Math.abs(c[1].ss - med) > Math.abs(a[1].ss - med) ? c : a);
    if (Math.abs(far[1].ss - med) >= 0.5) note = 'Outlier: ' + far[0] + ' has ' + sn(far[1].ss) + ' on the summit, vs ' + sn(med) + ' median.'; }
  const nerd = el('details','nerd'), ns = el('summary', null, 'Model breakdown, for weather nerds'); nerd.append(ns, g);
  box.append(h, sum, lv, ft, nerd); nerd.append(el('p','note', 'Snow in inches, temps in °F, freezing level in thousands of feet, gusts in mph at the summit. Orange is rain, above freezing, freezing level over the village, or gusts of 40+.' + (note ? ' ' + note : '')));
}
function snowCell(b) {
  const td = el('td');
  [["sb","rb"],["sv","rv"],["ss",null]].forEach(([k, rk], i) => {
    if (i) td.append(el('small', null, " · "));
    if (rk && b[rk] >= 0.02 && b[k] < 0.05) td.append(el('span','rain', b[rk].toFixed(2) + "″ rain"));
    else td.append(sn(b[k]));
  });
  return td;
}
function tempCell(b) { return el('td', null, [b.tb, b.tv, b.ts].map(x => f0(x) + "°").join(" · ")); }
function render() {
  const r = D.report[sel];
  board.querySelectorAll('.tile').forEach((b, i) => b.setAttribute('aria-pressed', i === sel));
  $('dtitle').textContent = r.label;
  $('dverdict').textContent = GW(stokeScore(sel).s); $('dverdict').className = 'vd gw'; $('dverdict').style.background = GC(stokeScore(sel).s);
  const ds0 = sel === 0 && D.resort ? daySnow(0) : null;
  $('dconf').textContent = r.conf + " confidence · " + (ds0 && ds0.ob != null ? (ds0.ob > 0 ? ds0.ob + "″ measured " + (/stake/.test(ds0.src || "") ? "overnight" : "today") + " (" + ds0.src + ") + " : "nothing measured overnight + ") + sn(Math.max(0, ds0.snow - ds0.ob)) + " more in the day forecast" : sn(r.tmed) + " model median, overnight plus day" + (sel > 0 && daySnow(sel).nws && daySnow(sel).nws.hi > 0 ? " · NWS " + daySnow(sel).nws.txt : ""));
  const cw = crowd(r.day, daySnow(sel).snow); $('dflags').replaceChildren(...r.flags.map(f => el('li', null, f)), Object.assign(el('li', 'crowd c' + cw[0], cw[1])));
  const tips = (vdict(sel) !== r.verdict ? r.tips.filter(t => !/^Firm day/.test(t)) : r.tips).map(t => planFix(sel, r, t)).filter(Boolean);
  $('tips').replaceChildren(...(tips.length ? tips : ["Nothing special. Ski what's groomed and enjoy it."]).map(t => el('li', null, t)));
  const t = r.transport;
  $('windline').textContent = t && t.mag >= 20 ? `Ridge-level winds out of the ${cmp(t.frm)}, pushing snow toward ${cmp(t.to)}-facing slopes.` : "Light winds. Not much snow is moving around.";
  drawMap(r);
}

function avy() {
  const A = D.avy, box = $('avy');
  if (!A) { box.textContent = "The IPAC forecast didn't load on this run. Check idahopanhandleavalanche.org."; return; }
  const lvl = {"Low":1,"Moderate":2,"Considerable":3,"High":4,"Extreme":5};
  { const cur = A.danger.current || {}, top = ["upper","middle","lower"].reduce((a, b) => (lvl[cur[b]]||0) > (lvl[cur[a]]||0) ? b : a);
    if (cur[top]) { const h = $('avyhead'); h.className = 'c d' + (lvl[cur[top]]||0); h.textContent = cur[top] + ' ' + {upper:'above',middle:'near',lower:'below'}[top] + ' treeline'; } }
  const wrap = el('div','avy'), left = el('div');
  const dg = el('div','dg'); dg.append(el('span'), el('b',null,'Today'), el('b',null,'Tomorrow'));
  for (const band of ["upper","middle","lower"]) {
    dg.append(el('span', null, {upper:"Above treeline",middle:"Near treeline",lower:"Below treeline"}[band]));
    for (const d of ["current","tomorrow"]) { const v = (A.danger[d]||{})[band] || "No rating"; dg.append(el('span','c d' + (lvl[v]||0), v)); }
  }
  left.append(dg);
  const p = el('p'); p.textContent = A.bottom; left.append(p);
  const a = el('a', null, "Read the full IPAC forecast"); a.href = A.link; const lp = el('p','links'); lp.append(a); left.append(lp);
  const right = el('div'); right.append(el('b', null, "Avalanche problems"));
  const grid = el('div','probs');
  for (const pr of A.problems) {
    const c = el('div','prob'); c.append(el('div','zn',pr.name), el('div','zl', "Likelihood: " + (pr.likelihood||"?") + " · Size " + (pr.size||[]).join("–")));
    c.append(rose(pr.location));
    if (pr.discussion) { const d = el('details'); d.append(el('summary', null, 'Details'), el('p','note', pr.discussion)); c.append(d); }
    grid.append(c);
  }
  right.append(grid); wrap.append(left, right); box.replaceChildren(wrap);
}
function rose(locs) {
  const ns = "http://www.w3.org/2000/svg", s = document.createElementNS(ns,'svg'); s.setAttribute('viewBox','-60 -60 120 120');
  const names = ["north","northeast","east","southeast","south","southwest","west","northwest"], R = {upper:[0,18], middle:[18,36], lower:[36,54]};
  s.setAttribute('role','img'); s.setAttribute('aria-label','Aspects and elevations: ' + locs.join(', '));
  let h = '';
  names.forEach((n, i) => { const a0 = (i*45-22.5-90)*Math.PI/180, a1 = (i*45+22.5-90)*Math.PI/180;
    for (const band in R) { const [r0,r1] = R[band], on = locs.includes(n + " " + band);
      const pt = (r,a) => `${(r*Math.cos(a)).toFixed(1)} ${(r*Math.sin(a)).toFixed(1)}`;
      h += `<path d="M${pt(r0,a0)} L${pt(r1,a0)} A${r1} ${r1} 0 0 1 ${pt(r1,a1)} L${pt(r0,a1)} ${r0?`A${r0} ${r0} 0 0 0 ${pt(r0,a0)}`:''}Z" fill="${on?'#f7941e':'var(--line)'}" stroke="var(--card)" stroke-width="1"/>`; } });
  h += `<text x="0" y="-55" text-anchor="middle" font-size="9" fill="var(--mut)">N</text>`;
  s.innerHTML = h; return s;
}
function nws() {
  if (D.afd_key.length) { $('afd').append(el('b', null, "Spokane forecast discussion, key messages")); const u = el('ul'); D.afd_key.forEach(k => u.append(el('li', null, k))); $('afd').append(u); }
  D.nws.forEach(p => { const li = el('li'); li.append(el('b', null, p.name + ": "), p.text); $('nws').append(li); });
}
function cams() {
  D.cams.forEach(c => { const li = el('li'), a = el('a'); a.href = c.url; a.target = "_blank"; a.rel = "noopener";
    const t = el('span', null, c.title.replace(/^Cam \d+: /, '')); if (c.zone) t.append(el('small', null, "Shows: " + ZN[c.zone].name)); a.append(t); li.append(a); $('cams').append(li); });
}
const DIFF = {"Easy":"easy","Intermediate":"int","Difficult":"adv","Expert":"exp","Terrain Park":"park"};
function diffIcon(d) {
  const ns = "http://www.w3.org/2000/svg", s = document.createElementNS(ns,'svg'); s.setAttribute('viewBox','0 0 20 20'); s.setAttribute('class','df'); s.setAttribute('role','img'); s.setAttribute('aria-label', d || 'Unrated');
  const k = DIFF[d];
  s.innerHTML = k === 'easy' ? '<circle cx="10" cy="10" r="8" fill="#16a34a"/>' : k === 'int' ? '<rect x="2.5" y="2.5" width="15" height="15" fill="#2563eb"/>' : k === 'adv' ? '<path d="M10 1 L19 10 L10 19 L1 10Z" fill="currentColor"/>' : k === 'exp' ? '<path d="M5.5 3 L10 10 L5.5 17 L1 10Z M14.5 3 L19 10 L14.5 17 L10 10Z" fill="currentColor"/>' : '<rect x="2" y="5" width="16" height="10" rx="5" fill="#f97316"/>';
  return s;
}
let runFilter = 'all', runQuery = '', runChair = 'all';
function liftsSec() {
  const R = D.resort;
  if (!R) { $('lgfail').hidden = false; return; }
  $('lgupd').textContent = 'Resort feed, updated ' + (R.updated ? new Date(R.updated).toLocaleString('en-US', {timeZone:'America/Los_Angeles', weekday:'short', hour:'numeric', minute:'2-digit'}) + ' PT' : '');
  const ul = $('lifts'); ul.replaceChildren();
  const toMin = h => { const m = /(\d+):(\d+)\s*(AM|PM)/.exec(h || ''); return m ? (+m[1] % 12 + (m[3] === 'PM' ? 12 : 0)) * 60 + +m[2] : 9e9; };
  const ord = R.lifts.filter(l => (l.status === 'open' || l.status === 'scheduled') && l.hours).sort((a, b) => toMin(a.hours) - toMin(b.hours));
  $('liftorder').textContent = ord.length ? 'Opening order: ' + ord.map(l => l.name + ' ' + l.hours.split('–')[0].replace(':00', '').replace(' ', '')).join(', ') + '. The feed has no rope-drop times, so watch the resort\'s socials for those.' : '';
  for (const l of R.lifts) { const li = el('li'), dt = el('span','dot ' + sCls(l.status)), nb = el('button','lbtn', l.name); nb.type = 'button'; nb.setAttribute('aria-pressed', runChair === l.name); nb.addEventListener('click', () => { runChair = runChair === l.name ? 'all' : l.name; liftsSec(); }); li.append(dt, nb, el('span','st', sTxt(l))); const H = D.logs && D.logs.holds && D.logs.holds[l.name]; if (H && H.windy >= 3) li.append(el('small','wh', 'Closed ' + H.closed_windy + ' of ' + H.windy + ' windy days')); ul.append(li); }
  $('srep').textContent = R.report || 'No report text today.';
  const ch = $('chips'); ch.replaceChildren();
  const chairs = R.lifts.map(l => l.name).filter(n => R.trails.some(t => t.chair === n));
  const sel1 = el('select','dash-sel'); sel1.setAttribute('aria-label','Chair');
  sel1.append(new Option('All chairs', 'all'), ...chairs.map(n => { const l = R.lifts.find(x => x.name === n); return new Option(n + (l ? ' (' + (l.status === 'scheduled' ? 'scheduled' : l.status) + ')' : ''), n); }));
  sel1.value = runChair; sel1.addEventListener('change', () => { runChair = sel1.value; liftsSec(); });
  ch.append(sel1);
  for (const [k, t] of [['all','All'],['open','Open'],['closed','Closed'],['groomed','Groomed'],['ungroomed','Not groomed']]) { const b = el('button','chip', t); b.type = 'button'; b.setAttribute('aria-pressed', runFilter === k); b.addEventListener('click', () => { runFilter = k; liftsSec(); }); ch.append(b); }
  const list = $('runs'); list.replaceChildren();
  const q = runQuery.toLowerCase();
  const rows = R.trails.filter(t => (runChair === 'all' || t.chair === runChair) && (runFilter === 'all' || (runFilter === 'open' && t.status === 'open') || (runFilter === 'closed' && t.status !== 'open') || (runFilter === 'groomed' && t.groomed !== 'No') || (runFilter === 'ungroomed' && t.groomed === 'No')) && (!q || t.name.toLowerCase().includes(q)))
    .sort((a, b) => (b.status === 'open') - (a.status === 'open') || (b.groomed !== 'No') - (a.groomed !== 'No') || a.name.localeCompare(b.name));
  for (const t of rows) {
    const li = el('li', t.status === 'open' ? null : 'closed'), nm = el('div','rn2', t.name);
    nm.append(el('small', null, [t.chair || t.area, t.zone && ZN[t.zone] && ZN[t.zone].name !== t.area ? ZN[t.zone].name : null, t.glades ? 'glades' : null, t.moguls ? 'moguls' : null, (D.logs && D.logs.since && t.groomed === 'No' && D.logs.since[t.name] >= 1) ? D.logs.since[t.name] + '″ since last groom' : null].filter(Boolean).join(' · ')));
    const bd = el('div','badges'); bd.append(el('span','bd' + (t.status === 'open' ? ' op' : ''), t.status === 'open' ? 'Open' : 'Closed'));
    if (t.groomed !== 'No') bd.append(el('span','bd gr', t.groomed === 'Yes' ? 'Groomed' : 'Groomed ' + t.groomed));
    li.append(diffIcon(t.diff), nm, bd); list.append(li);
  }
  if (!rows.length) list.append(el('li', null, 'No runs match.'));
}
$('search').addEventListener('input', (e) => { runQuery = e.target.value; liftsSec(); });
function nowStrip() {
  const R = D.resort; if (!R) return;
  const box = $('now'), o = R.obs || {}, S = o.summit || {}, V = o.village || {}, sv = (R.snow || {}).village || {}, ss = (R.snow || {}).summit || {};
  const open = R.lifts.filter(l => l.status === 'open' || l.status === 'scheduled').length;
  const wind = w => w.WindStrengthMph == null ? '–' : (w.WindDirection || '') + ' ' + w.WindStrengthMph + ' mph';
  const gust = w => w.WindGustsMph == null ? null : 'gusts ' + w.WindGustsMph;
  const inch = v => v == null || v === '' ? '–' : v + '″';
  const ob = S.FeedSavedTime || V.FeedSavedTime;
  const hd = el('div','nh'); hd.append(el('h2', null, 'Right now'), el('span', null, ob ? 'Resort sensors, ' + new Date(ob).toLocaleTimeString('en-US', {hour:'numeric', minute:'2-digit', timeZone:'America/Los_Angeles'}) + ' PT' : 'Resort report'));
  const t = el('table'), th = el('thead'), hr = el('tr'); hr.append(el('th'), el('th', null, 'Summit'), el('th', null, 'Village')); th.append(hr); t.append(th);
  const tb = el('tbody');
  const row = (k, a, b, as, bs) => { const tr = el('tr'), x = el('td'), y = el('td'); x.append(a); if (as) x.append(el('small', null, as)); y.append(b); if (bs) y.append(el('small', null, bs)); tr.append(el('th', null, k), x, y); tb.append(tr); };
  // 12/26 Ryan: wind chill next to the real temp (NWS formula, sensor temp + sustained wind; only when it actually bites).
  const wcNow = w => { const T = +w.TemperatureF, V = +w.WindStrengthMph; if (w.TemperatureF == null || isNaN(T)) return null; const c = wchill(T, isNaN(V) ? 0 : V); return c <= T - 2 ? 'wind chill ' + f0(c) + '°' : null; };
  row('Temp', S.TemperatureF != null ? S.TemperatureF + '°' : '–', V.TemperatureF != null ? V.TemperatureF + '°' : '–', wcNow(S), wcNow(V));
  row('Wind', wind(S), wind(V), gust(S), gust(V));
  const ds0 = D.report && D.report.length ? daySnow(0) : {}, sBad = ds0.summitOK === false && +ss.SinceLiftsClosedIn > 0;
  // Overnight = since lifts closed. Before close, the resort's written update today beats a stake feed that lags it.
  const rp0 = D.report && D.report.length ? terrain().rep : null, rpU = rp0 && rp0.upd ? 'resort ' + rp0.upd.replace(/update/i, '').trim() + ' update' : 'resort report';
  const ovC = (rep, feed) => !CLOSED && rep != null && rep > (+feed || 0) ? [rep + '″', rpU + ' (stake feed: ' + inch(feed) + ')'] : [inch(feed), null];
  const oT = ovC(rp0 && rp0.newTop, ss.SinceLiftsClosedIn), oV = ovC(rp0 && rp0.newVil, sv.SinceLiftsClosedIn);
  row('Overnight', oT[0], oV[0], oT[1] || (sBad ? 'stake looks stuck, not counted' : 'since lifts closed'), oV[1] || 'since lifts closed');
  // One truth for snow: when the resort's own update today says more than its stake feed, show the update's number.
  const rp = D.report && D.report.length ? terrain().rep : null, num = v => v == null || v === '' || isNaN(+v) ? null : +v;
  const top = rp && rp.newTop != null && !CLOSED ? rp.newTop : null, vil = rp && rp.newVil != null && !CLOSED ? rp.newVil : null;
  const s24 = num(ss.Last24HoursIn), v24 = num(sv.Last24HoursIn), upd = rp && rp.upd ? 'resort ' + rp.upd.replace(/update/i, '').trim() + ' update' : 'resort report';
  const cell = (rep, feed) => rep != null && (feed == null || rep > feed) ? rep + '″' : inch(feed);
  const note = (rep, feed, f48) => rep != null && (feed == null || rep > feed) ? upd + ' (stake feed: ' + inch(feed) + ')' : inch(f48) + ' in 48 h';
  row(top != null || vil != null ? 'New today' : 'Last 24 h', cell(top, s24), cell(vil, v24), note(top, s24, ss.Last48HoursIn), note(vil, v24, sv.Last48HoursIn));
  row('Snow depth', inch(ss.BaseIn), inch(sv.BaseIn));
  t.append(tb);
  const nf = el('div','nf'), chip = (lab, v) => { if (!v) return; const c = el('span'); c.append(lab + ' ', el('b', null, v)); nf.append(c); };
  chip('Lifts', open + ' of ' + R.lifts.length);
  chip('Surface', R.surface ? R.surface.toLowerCase() : null);
  chip('Terrain', R.open_acres ? R.open_acres + ' of ' + Number(R.total_acres).toLocaleString() + ' acres' : null);
  chip('Season', R.season_in ? R.season_in + '″' : null);
  const P = D.snowpack, sp = [];
  if (P && P.pct != null) {
    const v = P.pct < 60 ? 'Thin as hell. Rocks are lurking, ski like you own your bases.' : P.pct < 85 ? 'Below normal. Watch for sharks in the low-tide spots.' :
      P.pct <= 115 ? 'Right about normal. Carry on.' : P.pct <= 140 ? 'Above normal. Fat base, send it.' : 'Stupid deep year. Bow down.';
    const p = el('p','spk'); p.append(el('b', null, 'Snowpack ' + P.pct + '% of normal. '), v + ' ',
      el('small', null, `${P.swe}″ of water vs ${P.median}″ median (1991–2020), ${P.depth != null ? P.depth + '″ deep, ' : ''}${P.wk >= 0 ? '+' : ''}${P.wk}″ water this week. Schweitzer Basin SNOTEL.`));
    sp.push(p);
  }
  box.replaceChildren(hd, t, nf, ...sp); box.hidden = false;
}

// Schweitzer's own written report: latest update up front, a ski-bum translation, runs it says just opened
// (only if the lift feed agrees), and the full text behind a tap. Rebuilt with every feed pull.
function says() {
  const R = D.resort, box = $('says'), I = reportInfo(); if (!I) { box.hidden = true; return; }
  const hd = el('div','nh'); hd.append(el('h2', null, 'Schweitzer says'), el('span', null, R.updated ? 'Updated ' + new Date(R.updated).toLocaleTimeString('en-US', {hour:'numeric', minute:'2-digit', timeZone:'America/Los_Angeles'}) + ' PT' : 'Resort report'));
  const out = [hd], st = el('p','st'); if (I.first[0]) st.append(el('b', null, I.first[0].replace(/^./, c => c.toUpperCase()) + ': ')); st.append(I.body.length > 420 ? I.body.slice(0, 400).replace(/\s\S*$/, '') + '…' : I.body); out.push(st);
  if (I.named.length) { const j = el('div','jo'); I.named.forEach(n => j.append(el('span', null, n + ' · open'))); out.push(j); }
  const dt = el('details'); dt.append(el('summary', null, 'Full report' + (I.ups.length > 1 ? ' (' + I.ups.length + ' updates today)' : '')), el('p', null, I.txt)); out.push(dt);
  box.replaceChildren(...out); box.hidden = false;
}
let smSel = 'total';
function snowMaps() {
  const M = D.snowmaps || []; const sec = $('maps-sec'); if (!M.length) { sec.hidden = true; return; }
  const days = M.filter(m => /^d\d$/.test(m.id) || m.id === 'total'), models = M.filter(m => m.id.startsWith('total-'));
  const t = $('smtabs'); t.replaceChildren();
  for (const m of days) { const b = el('button','tab', m.id === 'total' ? '5-day total' : m.label); b.type = 'button'; b.setAttribute('role','tab'); b.setAttribute('aria-selected', smSel === m.id || (m.id === 'total' && smSel.startsWith('total'))); b.addEventListener('click', () => { smSel = m.id; snowMaps(); }); t.append(b); }
  const mm = $('smmodels'); mm.replaceChildren(); mm.hidden = !smSel.startsWith('total');
  if (!mm.hidden) { const mk = (id, lab) => { const b = el('button','chip', lab); b.type = 'button'; b.setAttribute('aria-pressed', smSel === id); b.addEventListener('click', () => { smSel = id; snowMaps(); }); mm.append(b); };
    mk('total', 'Median'); models.forEach(m => mk(m.id, m.label)); }
  const cur = M.find(m => m.id === smSel) || M[0]; $('smimg').src = cur.file + '?v=' + encodeURIComponent(D.generated); $('smimg').alt = 'Snowfall map: ' + cur.label;
}
// Upcoming events (Ryan 12/21): every event the resort posts, horizontally scrollable for the whole season.
// Events inside the 5-day forecast get that day's Stoke score, so you know if Santa's skiing in pow or on boilerplate.
function events() {
  const E = (D.events || []).filter(e => (e.end || e.start) >= D.report[0].day), sec = $('ev-sec'); if (!E.length || !sec) return;
  sec.hidden = false; const box = $('evs'); box.replaceChildren(); let lastM = null;
  const MON = ['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
  for (const e of E) {
    const d = new Date(e.start + 'T12:00:00Z'), m = MON[d.getUTCMonth()];
    if (m !== lastM) { box.append(el('span', 'evm', m)); lastM = m; }
    const a = el('a', 'ev'); a.href = e.url; a.target = '_blank'; a.rel = 'noopener';
    // Text only (Ryan 12/28): no resort event photos.
    const hd = el('div', 'evhd'), dt = el('div', 'evdt'); dt.append(el('small', null, m), String(d.getUTCDate())); hd.append(dt, el('b', null, e.name));
    const bd = el('div', 'evbd'); bd.append(hd); if (e.sub) bd.append(el('span', 'evsub', e.sub)); bd.append(el('span', 'evwhen', e.date));
    const di = D.report.findIndex(r => r.day >= e.start && r.day <= (e.end || e.start));
    if (di >= 0) bd.append(el('span', 'evsk', (di === 0 ? 'Today' : D.report[di].label.split(' ')[0]) + ': Stoke ' + stokeScore(di).s + '/10'));
    if (e.tags && e.tags.length) { const tg = el('div', 'evtg'); e.tags.forEach(t => tg.append(el('span', null, t))); bd.append(tg); }
    a.append(bd); box.append(a);
  }
  document.querySelectorAll('.evb').forEach(b => b.onclick = () => box.scrollBy({left: +b.dataset.d * box.clientWidth * 0.85, behavior: 'smooth'}));
}
// 12/18 Ryan: "find where things would contradict and ensure that never happens again anywhere". One number per fact:
// every place that states a day's score, snow, verdict or wind must match the single source (stokeScore/daySnow/sensors).
// Returns a list of contradictions; the regression test fails on any, and the live page logs them to the console.
function consistency() {
  const bad = [], txt = id => ($(id) ? $(id).innerText || $(id).textContent || '' : ''), names = D.report.map(r => r.label.split(' ')[0]);
  const near = (a, b) => Math.abs(a - b) < 0.06;
  D.report.forEach((r, i) => {
    const k = stokeScore(i), ds = daySnow(i), sum = daySum(i);
    const m = /([\d.]+)″ of new snow/.exec(sum) || /\(([\d.]+)″ total\)/.exec(sum);
    if (m && !near(+m[1], +sn(ds.snow).replace('″', ''))) bad.push(names[i] + ' summary says ' + m[1] + '″, tile says ' + sn(ds.snow));
    const ms = /: (\d+)\/10/.exec(sum); if (ms && +ms[1] !== k.s) bad.push(names[i] + ' summary score ' + ms[1] + ' vs tile ' + k.s);
    const tile = board.children[i]; if (tile && !new RegExp(': ' + k.s + ' out of 10, ').test(tile.getAttribute('aria-label'))) bad.push(names[i] + ' tile score mismatch');
    if (i === 0 && ds.ob != null) { const w = /(\d+(?:\.\d+)?)″ new (today|overnight)/.exec(k.why2.join(' | ')); if (w && +w[1] !== ds.ob) bad.push('Why line says ' + w[1] + '″ new, measured ' + ds.ob + '″'); }
  });
  // Any "<Day> (N/10)" or "<Day>: N/10" anywhere in the headline, verdict and week line must match that day's score.
  const all = [txt('lede'), txt('sick'), txt('skstory'), txt('skline')].join(' \n ');
  names.forEach((n, i) => { for (const mm of all.matchAll(new RegExp('\\b' + n + '(?: \\(|: |, )(\\d+)/10', 'g'))) if (+mm[1] !== stokeScore(i).s) bad.push(n + ' shown as ' + mm[1] + '/10 but scores ' + stokeScore(i).s); });
  if (+txt('skn') !== stokeScore(sel).s) bad.push('Stoke meter ' + txt('skn') + ' vs ' + stokeScore(sel).s);
  // Verdict vs score: never NOPE on a 6+, never YES on a 3 or less.
  const sk = $('sick'), ans = sk && !sk.hidden ? (sk.querySelector('.a') || {}).textContent : null, s1 = D.report[1] ? stokeScore(1).s : null;
  if (ans === 'NOPE' && s1 >= 6) bad.push('Verdict NOPE but ' + names[1] + ' scores ' + s1);
  if (/YES/.test(ans || '') && s1 <= 3) bad.push('Verdict YES but ' + names[1] + ' scores ' + s1);
  if (ans) { const v = /([\d.]+)″ (?:of )?new up top/.exec(txt('sick')); if (v && !near(+v[1], +sn(daySnow(1).snow).replace('″', ''))) bad.push('Verdict says ' + v[1] + '″, ' + names[1] + ' tile says ' + sn(daySnow(1).snow)); }
  // Wind today never below what the summit sensor reads now.
  if (sel === 0 && !CLOSED && D.resort && D.resort.obs && D.resort.obs.summit) {
    const sg = Math.max(+D.resort.obs.summit.WindGustsMph || 0, +D.resort.obs.summit.WindStrengthMph || 0), wm = /gusts to (\d+) mph/.exec(txt('skstory'));
    if (wm && +wm[1] < sg) bad.push('Wind says ' + wm[1] + ' mph, summit sensor reads ' + sg);
  }
  // Every open run on the Outback side belongs to a ranked zone (12/19: Cedar Park opened and its runs sat on no zone).
  if (!CLOSED && D.resort) { const lost = D.resort.trails.filter(t => t.status === 'open' && !t.zone && t.chair && t.chair !== 'Musical Carpet' && !(ZCHAIRS.bowl || []).includes(t.chair)); if (lost.length >= 3) bad.push('Open runs with no map zone: ' + lost.slice(0, 5).map(t => t.name).join(', ')); }
  // Right now panel shows the same measured number the score uses.
  if (!CLOSED && D.resort && daySnow(0).rIn != null && !txt('now').includes(daySnow(0).rIn + '″')) bad.push('Right now panel is missing the measured ' + daySnow(0).rIn + '″');
  return bad;
}
buildBoard(); lede(); render(); grid5(); jump(false); stoke(); sick(); scorecard(); snowMaps(); avy(); nws(); cams(); liftsSec(); nowStrip(); says(); try { events(); } catch (e) { console.warn("events", e); }
try { const _c = consistency(); if (_c.length) console.warn('Page contradictions:', _c); window.__contradictions = _c; } catch (e) { console.warn('consistency check failed', e); }
setInterval(() => { const s = $('gscroll'), keep = s.scrollLeft; render(); grid5(); s.scrollLeft = keep; }, 5 * 60e3);
}
</script><script src="leaflet.js" defer></script><script src="radar.js" defer></script><script>addEventListener('load',()=>{try{window.initRadar&&initRadar(document.getElementById('radar'))}catch(e){console.warn('radar',e)}});</script></body></html>'''
