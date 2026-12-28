"""Turns the artifact page (render.py output) into the hosted-site page.
Run after build.py with the same OUT_DIR. Keeps render.py identical to the claude.ai artifact copy,
so fixes there can be copied straight over.

Adds: live cam embeds (tap to load, so six streams don't eat a phone's data), auto-refresh when a new
build lands, unlisted tags (noindex) so search engines skip it, and the installable app (name, icons, offline copy)."""
import json, os, re, sys

OUT = os.environ.get("OUT_DIR") or sys.argv[1]
p = os.path.join(OUT, "index.html")
page = open(p).read()
data = json.load(open(os.path.join(OUT, "latest.json")))

def sub(old, new, count=1):
    global page
    if old not in page:
        sys.exit(f"site_patch: anchor not found, render.py changed? -> {old[:60]!r}")
    page = page.replace(old, new, count)

# Unlisted: shareable by link, hidden from search.
sub('<meta charset="utf-8">', '<meta charset="utf-8"><meta name="robots" content="noindex,nofollow">'
    '<meta name="theme-color" content="#0b1220">')
page = re.sub(r'<meta name="claude:search"[^>]*>', '', page, count=1)

# Installable app: name, icon, full-screen. The files live in static/ (manifest.webmanifest, sw.js, icons).
sub('<title>Schweitzer ski forecast</title>', '<title>Schweitzer Forecast</title>'
    '<link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="apple-touch-icon.png">'
    '<link rel="icon" type="image/png" href="icon-192.png">'
    '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">'
    '<meta name="apple-mobile-web-app-title" content="Schweitzer">'
    '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">')
sub('content="width=device-width,initial-scale=1"', 'content="width=device-width,initial-scale=1,viewport-fit=cover"')
sub('<h1>Schweitzer ski forecast</h1>', '<h1>Schweitzer Forecast</h1>')

# Cam card copy.
page = re.sub(r"(<h3>Live cams</h3><p class=\"note\">)[^<]*(</p>)",
              r"\1Check the zone you're targeting before you drive up. Tap a cam to play it.\2", page, count=1)

CSS = """
.cams{grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}
.cam{border:1px solid var(--line);border-radius:10px;overflow:hidden}
.cam .ph{position:relative;aspect-ratio:16/9;background:#000 center/cover no-repeat;cursor:pointer;border:0;width:100%;padding:0;display:block}
.cam .ph::after{content:"▶";position:absolute;inset:0;margin:auto;width:56px;height:56px;border-radius:50%;background:rgba(0,0,0,.55);color:#fff;font-size:22px;display:grid;place-items:center}
.cam iframe{display:block;width:100%;aspect-ratio:16/9;border:0}
.cam.pano iframe{aspect-ratio:auto;height:420px}
.cam .cap{display:flex;justify-content:space-between;gap:8px;padding:8px 12px;font-size:.9em}
.cam .cap small{display:block;opacity:.75}
.cams .cam .cap a{white-space:nowrap;display:inline;border:0;padding:0;min-height:0}
.cams .cam .cap a::before{display:none}
.oldbar{position:fixed;z-index:1000;left:12px;right:12px;bottom:calc(env(safe-area-inset-bottom) + 12px);margin:0;padding:10px 14px;border-radius:10px;text-align:center;box-shadow:0 4px 20px #000a;background:#ffd166;color:#1b1503;font-size:14px;font-weight:600}
.oldbar[hidden],.addapp[hidden]{display:none}
.addapp{display:flex;align-items:center;gap:12px;margin:0 0 14px;padding:10px 12px;border-radius:12px;background:#ffffff12;border:1px solid #ffffff22;font-size:14px;color:#e6f2f6}
.addapp img{width:36px;height:36px;border-radius:9px}.addapp span{flex:1}
.addapp button{border:0;background:none;color:inherit;font-size:20px;min-width:44px;min-height:44px;cursor:pointer}
@media (display-mode:standalone){.hero{padding-top:calc(env(safe-area-inset-top) + 16px)}body{padding-bottom:env(safe-area-inset-bottom)}}
@supports (padding:max(0px)){.band{padding-left:max(5vw,16px,env(safe-area-inset-left));padding-right:max(5vw,16px,env(safe-area-inset-right))}}
"""
sub("</style>", CSS + "</style>")

JS = r"""
function cams() {
  D.cams.forEach(c => {
    const li = el('li'); li.className = 'cam';
    const yt = (c.url.match(/[?&]v=([A-Za-z0-9_-]{11})/) || [])[1];
    const pano = /roundshot/.test(c.url);
    if (pano) li.classList.add('pano');
    const ph = el('button'); ph.className = 'ph'; ph.type = 'button';
    ph.setAttribute('aria-label', 'Play ' + c.title);
    if (yt) ph.style.backgroundImage = "url('https://i.ytimg.com/vi/" + yt + "/hqdefault_live.jpg')";
    else ph.style.background = 'linear-gradient(135deg,#1d3557,#457b9d)';
    ph.onclick = () => {
      const f = el('iframe');
      f.src = yt ? 'https://www.youtube-nocookie.com/embed/' + yt + '?autoplay=1&mute=1&playsinline=1' : c.url;
      f.allow = 'autoplay; fullscreen; picture-in-picture'; f.allowFullscreen = true; f.title = c.title;
      ph.replaceWith(f);
    };
    const cap = el('div'); cap.className = 'cap';
    const t = el('span', null, c.title.replace(/^Cam \d+: /, '')); if (c.zone) t.append(el('small', null, 'Shows: ' + ZN[c.zone].name));
    const a = el('a', null, 'Open ↗'); a.href = c.url; a.target = '_blank'; a.rel = 'noopener';
    cap.append(t, a); li.append(ph, cap); $('cams').append(li);
  });
}
function _artifactCams() {"""
sub("function cams() {", JS)

# Reload when a newer build is published (checks every 5 min while the tab is visible, and on return to the tab).
sub("</body>", '<p class="oldbar" id="oldbar" role="status" hidden></p></body>')
# In the installed app the same check also runs once shortly after opening, in case a slow connection opened the saved copy.
REFRESH = """<script>
(function(){const cur=%s,label=%s;
async function chk(first){if(document.hidden)return;try{const r=await fetch('version.json?t='+Date.now(),{cache:'no-store'});const v=await r.json();old(false);
if(v.generated&&v.generated!==cur){if(first===true){if(sessionStorage.getItem('schw-rl')===v.generated)return;sessionStorage.setItem('schw-rl',v.generated);}location.reload();}}catch(e){old(true);}}
// Never let an old forecast pass for a fresh one: say so when there's no signal or the page is over 3 hours old.
function old(off){const b=document.getElementById('oldbar'),h=(Date.now()-new Date(cur))/36e5;b.hidden=!(off||h>3);
b.textContent=(off?'No signal. ':'This forecast is running late. ')+'Showing the forecast from '+label+'.';}
setInterval(chk,5*60e3);document.addEventListener('visibilitychange',()=>chk());addEventListener('online',()=>chk());addEventListener('offline',()=>old(true));
old(navigator.onLine===false);setTimeout(chk,4000,true);
if('serviceWorker' in navigator&&/^http/.test(location.protocol))navigator.serviceWorker.register('sw.js',{updateViaCache:'none'}).catch(()=>{});
// One-time install tip on phones, gone for good once closed or installed.
try{const ua=navigator.userAgent,ios=/iPhone|iPod/.test(ua),and=/Android/.test(ua),app=navigator.standalone||matchMedia('(display-mode:standalone)').matches,box=document.getElementById('addapp');
if((ios||and)&&!app&&!localStorage.getItem('schw-noapp')){box.querySelector('span').textContent=ios?'Get the app: tap Share, then Add to Home Screen.':'Get the app: open the browser menu, then Add to Home screen.';
box.hidden=false;box.querySelector('button').onclick=()=>{box.hidden=true;localStorage.setItem('schw-noapp','1');};}}catch(e){}
})();
</script></body>""" % (json.dumps(data["generated"]), json.dumps(data["generated_label"]))
sub('<div class="sick" id="sick" hidden></div>', '<div class="sick" id="sick" hidden></div><div class="addapp" id="addapp" hidden>'
    '<img src="apple-touch-icon.png" alt=""><span></span><button type="button" aria-label="Close">×</button></div>')
sub("</body>", REFRESH)

open(p, "w").write(page)
json.dump({"generated": data["generated"], "label": data["generated_label"], "errors": data["errors"]},
          open(os.path.join(OUT, "version.json"), "w"))
print("site_patch ok")

# Data feed for the iPhone app. Never allowed to stop the site from publishing.
try:
    import app_feed
    print(app_feed.run(OUT))
except Exception as e:
    print("app feed skipped:", e)
