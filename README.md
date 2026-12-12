# Northside Engine Company No. 4 — website

Static site for https://www.northsideenginecompany.org, hosted on GitHub Pages (served from `/docs`).

- Edit page content in `src/build.py` and styles in `src/styles.css`, then run `python3 src/build.py` to regenerate `docs/`.
- Or edit the HTML files in `docs/` directly.
- Design source: Figma file "Northside Engine Co. No. 4 – Website".
- `assets.txt` + the "Copy images from old Weebly site" Action pulled the original photos from Weebly (one-time).

## Santa tracker

**Currently hidden.** `PUBLIC = False` in `src/santa.py`: no home banner or Links button, and `santa.html` is noindexed and left out of the sitemap (still reachable by direct link for testing). To launch, set `PUBLIC = True`, run `python3 src/build.py`, and push.

- Public page: `santa.html` (live map). Crew page in the truck: `santa-driver.html` (PIN-protected, not linked or indexed).
- A home-page banner and a Links-page button show Dec 1–25 (add `?santa=1` to preview).
- Location API: `api/santa.js` runs as a Vercel Function, so it only works on the Vercel project ("northside").
  1. In Vercel → northside → Storage, add **Upstash for Redis** (free tier is plenty). It sets `KV_REST_API_URL` and `KV_REST_API_TOKEN`.
  2. Add an environment variable `SANTA_PIN` (the crew PIN for the driver page) and redeploy.
  3. While the public domain is still on GitHub Pages, set `SANTA_API` in `src/santa.py` to the Vercel URL and rebuild. Once the domain points at Vercel, leave it `""`.
- Santa disappears from the map 10 minutes after the last update, or right away when the driver taps End Run. Cocoa Break hides him until Resume.
