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

- Existing suite: 111 tests passed before adding landing tests; four new landing tests passed (asset provenance/pixel equality, local links and dimensions, content/privacy, actual AppTest backlink).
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
