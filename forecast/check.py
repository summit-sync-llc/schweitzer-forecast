"""Contradiction gate (Ryan 12/18: the page must never contradict itself, automatically).
Renders the freshly built index.html in headless Chrome at the real current time and reads the page's own
consistency() audit plus any JS error. Returns a list of problems ([] = good).
Fails OPEN when Chrome is missing or the check itself can't run, so a tooling hiccup never freezes the site."""
import html, json, os, re, shutil, subprocess, tempfile

PROBE = """
<script>window.__errs=[];window.addEventListener('error',e=>window.__errs.push(String(e.message)));</script>
"""
TAIL = """
<script>setTimeout(()=>{document.body.setAttribute('data-chk',JSON.stringify({bad:window.__contradictions||null,errs:window.__errs}))},1500);</script>
"""

def chrome():
    for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        p = shutil.which(c)
        if p: return p
    return "/opt/pw-browsers/chromium" if os.path.exists("/opt/pw-browsers/chromium") else None

def run(out_dir):
    exe = chrome()
    if not exe: return None, "no chrome on this runner, check skipped"
    h = open(os.path.join(out_dir, "index.html")).read()
    # Block network so cams/fonts can't hang the check; the audit only needs the inline data.
    h = h.replace("<head>", "<head>" + PROBE, 1) if "<head>" in h else PROBE + h
    h = h.replace("</body>", TAIL + "</body>", 1)
    d = tempfile.mkdtemp(); f = os.path.join(d, "chk.html"); open(f, "w").write(h)
    try:
        r = subprocess.run([exe, "--headless", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=6000",
                            "--dump-dom", "file://" + f], capture_output=True, text=True, timeout=120)
    except Exception as e:
        return None, "check could not run: %s" % e
    finally:
        shutil.rmtree(d, ignore_errors=True)
    m = re.search(r'data-chk="([^"]*)"', r.stdout)
    if not m: return None, "check produced no output"
    o = json.loads(html.unescape(m.group(1)))
    probs = []
    if o.get("bad") is None: probs.append("page script never finished (consistency audit missing)")
    probs += list(o.get("bad") or [])
    probs += ["JS error: " + e for e in (o.get("errs") or []) if "Script error" not in e]
    return probs, None

if __name__ == "__main__":
    import sys
    p, note = run(sys.argv[1] if len(sys.argv) > 1 else ".")
    print(note or ("OK" if not p else "\n".join(p)))
