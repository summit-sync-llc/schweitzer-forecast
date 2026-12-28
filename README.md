# Schweitzer ski forecast: hosted site

Static site for `schweitzer.summit-sync.com`. A GitHub Actions job rebuilds it every 30 minutes and publishes it to the `gh-pages` branch, which GitHub Pages serves. The old address, `ski.vexoapp.ai`, forwards here from the `ski-redirect` repo.
It is fully separate from the VEXO app: no shared code, no shared hosting, no access to the Netlify account.

```
forecast/   build.py, render.py, maps.py, extras.py (same as the claude.ai artifact copy) + site_patch.py (site-only layer)
static/     trail map images
state/      history.json (model scorecard), logs.json (lift/grooming log); the job commits these back after each run
.github/workflows/build.yml
```

`site_patch.py` runs after `render.py` and adds the live cam embeds (tap to play), auto-reload when a newer build lands
(checks every 5 min), and `noindex` so search engines skip the page. `render.py` stays identical to the artifact copy.

Regional snow maps rebuild every 6 hours (cached between runs) to stay well inside Open-Meteo's free daily limit.

## One-time setup

1. Repo Settings > Pages: Source = Deploy from a branch, `gh-pages` / root (only if GitHub didn't turn it on by itself).
2. GitHub account Settings > Pages > **Verify** `vexoapp.ai` (adds one TXT record). This blocks anyone else from claiming your subdomains on GitHub.
3. DNS for vexoapp.ai: add **one** record, `CNAME ski -> summit-sync-llc.github.io`. Nothing else changes.
4. Custom domain comes from the `CNAME` file the workflow writes into gh-pages. Tick **Enforce HTTPS** in repo Settings > Pages if GitHub hasn't already.

The lift/grooming feed key defaults to the one schweitzer.com publishes in its own page. If the resort rotates it, add a
`MTNPOWDER_KEY` Actions secret with the new value.

## Rollback

Delete the `ski` CNAME record and disable the workflow. The VEXO app is never involved.

## Installed app (home screen)

`static/manifest.webmanifest`, `static/sw.js` and the icons make the site installable as "Schweitzer Forecast". `site_patch.py` adds the tags,
the one-time install tip and the yellow "No signal" / "running late" bar at the bottom of the screen. The network always wins; the saved copy only opens when there is no
signal, the server errors, or it takes over 6 seconds. To switch the saved copy off on every phone, follow the comment at the top of `sw.js` (don't just delete the file).

## Refresh cadence

GitHub's own `schedule` trigger skips most runs on this repo (one fired in the first 18 hours), so each run ends with a
`next` job that sleeps until the next :03/:33 slot and dispatches the following build. Only one `next` job is alive at a
time (newer cancels older). To stop the refreshes, disable the workflow in the Actions tab; cancelling a single run
won't stop the chain.
