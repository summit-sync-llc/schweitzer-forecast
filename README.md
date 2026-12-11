# Schweitzer ski forecast: hosted site

Static site for `ski.vexoapp.ai`. A GitHub Actions job rebuilds it every 30 minutes and publishes it to GitHub Pages.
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

## One-time setup (Ryan)

1. Create a **public** GitHub repo (e.g. `schweitzer-forecast`) and push this folder to `main`.
   Public = free unlimited Actions minutes and free Pages. Private Pages needs a paid GitHub plan.
2. Repo Settings > Secrets and variables > Actions: add `MTNPOWDER_KEY` (the lift/grooming feed key).
3. Repo Settings > Pages > Source: **GitHub Actions**.
4. Run the workflow once (Actions tab > Build and deploy forecast > Run workflow). Check `https://<user>.github.io/schweitzer-forecast/`.
5. GitHub account Settings > Pages > **Verify** `vexoapp.ai` (adds one TXT record). This blocks anyone else from claiming your subdomains on GitHub.
6. DNS for vexoapp.ai (wherever it lives, possibly Netlify DNS): add **one** record, `CNAME ski -> <user>.github.io`. Nothing else changes.
7. Repo Settings > Pages > Custom domain: `ski.vexoapp.ai`, then tick **Enforce HTTPS** once the cert issues (can take up to an hour).

## Rollback

Delete the `ski` CNAME record and disable the workflow. The VEXO app is never involved.
