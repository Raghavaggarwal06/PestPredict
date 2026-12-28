# AgriGuard landing release

Verification date: December 27, 2026 (America/Chicago).

| Purpose | Public URL | Hosting |
|---|---|---|
| YC company website | https://agriguard-ai.raghavaggarwal7606.chatgpt.site/ | ChatGPT Sites / Cloudflare |
| YC working product demo | https://pestpredict-team-demo.onrender.com/ | Existing free Render Python service |

Both URLs were opened in separate fresh unauthenticated Chrome contexts. They are independent sites; the landing page prominently opens the MVP. The deployed MVP still lacks the new backlink until its tested UI patch is released on Render. This is recorded as `mvp_backlink_present: false` in the production report, rather than treating a GitHub push as deployment.

## Delivered

Responsive forest-green/off-white landing page with all requested sections, real before/after image slider, actual MVP screenshot tabs, implemented/planned feature labels, operator subscription model, qualified research progress, founders and confirmed contact links. SEO title/description, canonical/OG/social metadata, original favicon, sitemap, lazy product images and reduced-motion support are included. There is no visitor form, analytics library or new paid service.

The MVP patch rebrands its title/sidebar to AgriGuard and adds the visible landing-page link. A sidebar button contrast issue observed in screenshots was corrected. Inference, model checkpoint, benchmark figures, menus, geospatial processing, calculators, protected private views and Render runtime settings are unchanged.

## Evidence

- Full final suite: 115 tests passed, including four new landing tests (asset provenance/pixel equality, local links and dimensions, content/privacy, actual AppTest backlink).
- Local fresh-context Chrome: desktop/mobile navigation, keyboard image slider, tabs, images, local destinations and confirmed mailto links passed; no page or landing-console errors.
- Local public-mode AppTest: inference, threshold update, four synthetic geographic candidates, GIS area import, farmer calculator ($4,160 default and -$2,880 higher-fee scenario), operator calculator ($9,201 illustrative contribution), cleanup and private-view suppression passed.
- Production fresh-context Chrome: both public pages load without authentication; real public-sample inference, four-feature synthetic GIS download, calculators, evaluation navigation and private-menu suppression passed; no page errors. Backlink remains pending Render deployment.
- Original/model imagery provenance is in `landing/assets.json`. No accuracy improvement, field savings or independent-farm performance was evaluated or claimed.

Reports: [local](LANDING_LOCAL_QA.json), [production](LANDING_PRODUCTION_QA.json). These reports distinguish runtime verification from a future deployment.

Screenshots: [landing desktop](images/landing/production-desktop.png), [landing mobile](images/landing/production-mobile.png), [production MVP](images/landing/mvp-production.png). Captures use public licensed research imagery only.

## Deployment record and remaining action

Initial Site version 1 published successfully from hosting-source commit `6da9bcff44c8e5b507ee358b16e553664e0ec2bf`, deployment `appgdep_6b31e6a459148191bfc562d52a2c9233`. The platform returned the public URL and terminal `succeeded`. Later release entries below supersede this initial version.

The existing Render service is healthy. Publishing the MVP patch requires its authenticated dashboard or connector. Browser control could not safely act while the user was changing Safari; the Render connector is not connected in this session. No credentials were copied or exposed. The tested patch and PR can be released once that access is available.

Use the two URLs above in YC's company-website and product-demo fields. The demo is a research prototype; new-field predictions and candidate treatment zones require review. Render can sleep on the free plan, so allow a cold-start delay.

Local commands, source provenance, safe publishing and maintainer instructions: [landing/README.md](../landing/README.md).

Final landing version 2 published successfully from hosting-source commit `e143c16b354a21d5b0d56cabfb0552a2a7366b0f`, deployment `appgdep_6b31e87e5f7c81919f2679210766c2b8`. All five optimized public asset hashes match the final source when fetched from the production URL. GitHub implementation: [PR #10](https://github.com/Raghavaggarwal06/PestPredict/pull/10), branch `feature/agriguard-landing-page`.

## Render release procedure

After PR #10 is integrated and its required checks pass:

1. Open the existing Render web service dashboard: `https://dashboard.render.com/web/srv-dc8e3h6i0phs73ccch1g`.
2. Confirm the repository branch is `feature/competition-ready-mvp`, the instance remains Free, and no runtime/settings change is requested.
3. Use **Manual Deploy**, select **Deploy latest commit** (or select the reviewed PR merge commit explicitly), and verify the commit before starting. Do not change the start command or create another service.
4. Wait for **Live**. Open the public MVP in a fresh session. Its title/sidebar should say AgriGuard and the sidebar's **AgriGuard website** button should open the landing page.
5. Run `python scripts/landing_browser_smoke.py --production --output /tmp/agriguard-production-qa` and `python scripts/check_public_routes.py --url https://pestpredict-team-demo.onrender.com/`. The standard browser command requires the backlink; `--allow-pending-backlink` is only for documenting an incomplete release.
6. Replace the production QA report and screenshots with these actual post-release artifacts, record the verified runtime revision, and remove the pending-release note. A failed deployment should leave the previous working service available; inspect logs instead of changing paid plans.
