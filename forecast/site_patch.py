"""Turns the artifact page (render.py output) into the hosted-site page.
Run after build.py with the same OUT_DIR. Keeps render.py identical to the claude.ai artifact copy,
so fixes there can be copied straight over.

Adds: live cam embeds (tap to load, so six streams don't eat a phone's data), auto-refresh when a new
build lands, and unlisted tags (noindex) so search engines skip it."""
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
REFRESH = """<script>
(function(){const cur=%s;async function chk(){if(document.hidden)return;try{const r=await fetch('version.json?t='+Date.now(),{cache:'no-store'});const v=await r.json();if(v.generated&&v.generated!==cur)location.reload();}catch(e){}}
setInterval(chk,5*60e3);document.addEventListener('visibilitychange',chk);})();
</script></body>""" % json.dumps(data["generated"])
sub("</body>", REFRESH)

open(p, "w").write(page)
json.dump({"generated": data["generated"], "label": data["generated_label"], "errors": data["errors"]},
          open(os.path.join(OUT, "version.json"), "w"))
print("site_patch ok")
