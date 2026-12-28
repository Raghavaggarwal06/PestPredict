# AgriGuard public landing page

Landing: **https://agriguard-ai.raghavaggarwal7606.chatgpt.site/**  
Working MVP: **https://pestpredict-team-demo.onrender.com/**

Buildless HTML/CSS/JavaScript, published with ChatGPT Sites on Cloudflare infrastructure. The MVP stays on its existing free Render service. Streamlit's `server.baseUrlPath` mounts its application as a whole; it does not add an independent static root. Separating the sites avoids a proxy and preserves the current start command, health check, uploads and WebSocket routing.

## Local development

From the repository root:

```bash
python -m http.server 8765 --bind 127.0.0.1 --directory landing/dist
```

Open http://127.0.0.1:8765/. Serve **only `landing/dist`**, never the repository root. No npm installation, build, analytics service or form backend is needed.

To check both sites locally, use a second terminal with the project's Python environment:

```bash
python -m streamlit run app/hosted_app.py --server.address 127.0.0.1 \
  --server.port 8502 --server.headless true --browser.gatherUsageStats false \
  --server.enableStaticServing false
python -m pytest tests/test_landing.py -q
node --check landing/dist/site.js
python scripts/landing_browser_smoke.py
```

The optional browser checks require the `qa` extra and Google Chrome. They open fresh unauthenticated contexts and save screenshots plus a JSON report to `/tmp/agriguard-browser-qa`. They exercise real public-sample inference, synthetic GIS export and both calculators. They never open private data. After publishing:

```bash
python scripts/landing_browser_smoke.py --production --output /tmp/agriguard-production-qa
python scripts/check_public_routes.py --url https://pestpredict-team-demo.onrender.com/
```

The production check requires the MVP backlink by default. Before the Render release, use `--allow-pending-backlink` only to record an explicitly incomplete deployment; the report still records the missing backlink. Passing inference checks alone does not establish the backlink is present.

## Content and assets

- `dist/index.html`: full landing page, before/after slider, keyboard-accessible product tabs and mobile navigation.
- `dist/privacy.html`, `dist/credits.html`: hosting/email privacy information, actual-image attribution and limitations.
- `assets.json`: SHA-256 provenance for each optimized image. WebP conversions are lossless; tests compare their decoded pixels to the reviewed public sources.
- Hero: actual existing frozen U-Net output at threshold 0.5 on public WeedsGalore sample `2023-06-15_0735`. No model change, retraining or new benchmark.
- Detection screenshot: real working interface on licensed public imagery. Map screenshot: explicitly synthetic GIS fixture, not real-field inference. Savings screenshot: illustrative assumptions, not measured savings.
- Only confirmed founder contact addresses are used. Ownership of the Purdue address was not inferred for Sannidhi. Mail links do not send anything automatically.
- No private imagery, private derived outputs, field coordinates, confidential financial simulator, model weights or credentials belong in `dist`.
- Original code licensing remains undecided. Public research imagery remains CC BY 4.0 with attribution. No institutional endorsement, signed partnership, paid customer or completed pilot is claimed.

## Publishing and maintenance

The tracked `.openai/hosting.json` identifies the existing Site. **Reuse this identity**, retain public access, and avoid registering a duplicate Site for updates. Use the Sites skill workflow: obtain short-lived source access, synchronize only this allowlisted landing directory into an isolated hosting checkout, package the exact pushed source commit, save the archive-backed version, deploy, and inspect the terminal result. Keep credentials in session memory/stdin, never Git or shell arguments. The GitHub repository remains the maintainable source; the separate Site repository is a deployment mirror.

The static host's platform headers/cookies apply. `_headers` is a best-effort static-host configuration: the current Sites publication did **not** return these custom headers in HTTP verification. Do not rely on that file as proof of a deployed CSP or access control. This site contains only public static material and needs no secrets, login or form submission. Cloudflare may set essential security cookies.

Render uses `feature/competition-ready-mvp` with automatic deployment disabled. Review and merge the feature PR, then explicitly deploy the tested production commit through the existing service. Keep `render.yaml`, service plan, start command, upload limits and private-feature guards unchanged. Check the public build revision, health endpoint and browser report after deployment. A GitHub push does not publish Render.

If changing either URL, update all canonical/social/sitemap links, this README, the root README, `src/pestpredict/ui.py` and the browser test constants together. Run both-site QA again. Public-safe screenshots are in `docs/images/landing/`; the production report states the exact verification limits.
