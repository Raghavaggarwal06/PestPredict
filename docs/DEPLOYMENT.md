# Existing public Render deployment

Production URL: **https://pestpredict-team-demo.onrender.com/**. Teammates need only a browser. This is the existing service; no second website, paid database, worker or storage service is required.

## Public and private features

The public Streamlit workspace includes Dashboard, Field Analysis, Interactive Map, Treatment Zones, **Farmer Savings**, **Operator Economics**, Model Evaluation and Research / About. Financial pages update when inputs change and provide charts, actual saved candidate-area imports, uploaded area-summary/GeoJSON support, and CSV/JSON exports. Example prices and savings remain illustrative; products/rates are never recommended and label compliance is unverified.

The internal subscription/SaaS/inference-cost/data-acquisition/reinvestment simulator remains **local only** at `app/internal_finance.py`. It is not registered as a public Streamlit page or a second Render entry. There is no `app/pages` directory or URL-driven Python script selector. `?page=internal_finance` and similar query strings cannot dispatch to it.

The hosted entry forces `PESTPREDICT_HOSTED=1`, `PESTPREDICT_PRIVATE_REVIEW=0`, `PESTPREDICT_INTERNAL_FINANCE=0` and removes local telemetry configuration. The internal guard rejects hosted mode even if another environment flag asks to enable it. Static file serving is explicitly disabled in configuration and the Render start command; repository Python/JSON files and private runtime directories are not served by a source-file route. Browser route checks must verify that guessed internal URLs do not expose internal controls or private configuration; a generic Streamlit shell at an unknown path does not mean that Python file was executed.

The Dhyan review module is imported only after the local private-review gate. No private imagery is tracked, fetched or required by public startup or examples. Public reports contain user-entered assumptions and whitelisted scalar area provenance, not field geometries. This public demo is not an authenticated private farm-data service: upload only public/explicitly authorized data.

## Actual service configuration

Inspected in the signed-in Render dashboard on December 6, 2026:

- Existing service: `pestpredict-team-demo`, Free Python web service in Oregon, Blueprint managed.
- Linked GitHub repository: `Raghavaggarwal06/PestPredict`.
- Deployment branch: **`feature/competition-ready-mvp`**. The financial branch is integrated into this branch by pull request, retaining its history and any teammate commits.
- Auto-deploy: **Off**. A GitHub push or passing CI does not by itself publish the change.
- Prior successful live revision: `24d9c93595034f3d22818ba5a8a525f2e3d7e830`.

Use the existing service and these settings:

| Setting | Value |
|---|---|
| Plan | Free; do not upgrade silently |
| Python | `PYTHON_VERSION=3.12.12` |
| Build | `pip install --no-cache-dir -r requirements-hosted.txt` |
| Start | `python -m streamlit run app/hosted_app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true --browser.gatherUsageStats false --server.maxUploadSize 20 --server.enableStaticServing false --server.fileWatcherType none` |
| Health check | `/_stcore/health` |
| Auto-deploy | Off; deploy deliberately after CI passes |

`render.yaml` is the source configuration. It sets hosted/private flags, one-thread CPU libraries, bounded GDAL cache and non-public error detail. `requirements-hosted.txt` selects Linux CPU-only PyTorch and Streamlit; the financial catalog is included as package data, and pandas is part of the demo dependencies. No build/start command references a developer's home directory or localhost. The service binds to `0.0.0.0` on Render's assigned `PORT`; loopback is only for local testing.

Static serving is off and file watching is disabled to avoid unnecessary runtime scanning. The public footer displays a validated 12-character `RENDER_GIT_COMMIT` revision so a browser can distinguish deployed code from pushed code. The dashboard's deploy record provides the full revision and linked branch. Only the public commit ID is exposed; environment/configuration values are not dumped.

## Safe deployment workflow

1. Fetch `origin`, inspect both branch heads, and preserve teammate changes. Work on the feature branch; do not force-push or reset production.
2. Run the checks below, review the staged diff, and run the publication/privacy checker. Do not stage private imagery, coordinates, credentials, telemetry or actual business assumptions.
3. Push the feature branch and open a PR targeting `feature/competition-ready-mvp`. Wait for CPU validation on the exact PR head; merge normally with an expected head SHA. Do not merge into policy-only `main` merely to deploy.
4. In Render, open the **existing** `pestpredict-team-demo` service. Confirm its branch and Free plan. If the Blueprint configuration has pending updates, sync the same Blueprint, or update the existing service's start command to the command above. Keep auto-deploy Off and internal/private controls disabled. Do not create preview instances.
5. Select **Manual Deploy → Deploy latest commit** after the merge. Alternatively deploy the tested specific production commit. Record the full Git SHA and Render deploy result; wait until Render says Live. Successful build/upload alone is not success.
6. Open the real HTTPS URL in a fresh browser session. Confirm the public build footer matches the intended deploy revision, not a cached local page. Run the live checklist below.
7. Record actual checks and remaining limitations. If deployment fails, inspect its build/runtime logs, fix on a feature branch and repeat the reviewed workflow. To recover, redeploy the previous known-good commit on this same service. Do not change the plan or add paid infrastructure as a workaround.

Render's official [deployment documentation](https://render.com/docs/deploys) describes the linked branch, manual deployments and auto-deploy behavior. [Static serving](https://docs.streamlit.io/develop/concepts/configuration/serving-static-files) is an opt-in Streamlit feature; this application leaves it disabled. Reviewed December 6, 2026.

## Automated checks

```bash
python -m pytest -q
ruff check src scripts app tests
ruff format --check src scripts app tests
python -m compileall -q src scripts app
python scripts/smoke_test.py
python scripts/hosted_smoke.py
python scripts/check_public_assets.py
```

GitHub Actions runs Python 3.12 with CPU PyTorch, unit/UI tests, actual inference and synthetic GIS smoke tests, and privacy checks. `hosted_smoke.py` also verifies the farmer positive/negative examples, operator example and saved GIS-area import. Local AppTest checks are necessary but do not establish deployment success.

## Live acceptance checklist

Use only bundled licensed public samples and explicitly synthetic GIS output.

- HTTPS Dashboard and `/_stcore/health` load. Farmer Savings and Operator Economics appear; private navigation does not.
- Farmer: 320 acres, 20% proposed treatment, $20 chemical expense/treated acre, $15 conventional/field acre, $18 AI/field acre, one application and no extras → **$11,200 / $7,040 / $4,160 / 37.14% / 85% break-even**. Changing AI fee to $40 gives **−$2,880** savings.
- Crop/weed/product choices, prices, coverage and charts update. Catalog identity is distinguished from custom/unverified products; missing optional catalog/GIS data gives guidance rather than a crash.
- Farmer JSON/CSV downloads contain inputs, area provenance, source context, label warnings and results. Downloaded files open successfully.
- Operator: default 10 equal 320-acre jobs, $15/$18 field-acre billing, $155 variable cost/job and explicit manual $399 subscription expense → **$9,201 incremental monthly contribution**. This $399 is an example expense, not an automatically computed invoice: proposed Professional at 3,200 mapped acres would be $1,059; using that expense gives $8,541. Treated-acre billing at $18 produces a worse result, as it should.
- Actual bundled-image inference succeeds; saved threshold changes work. Synthetic reference GIS generates four valid unapproved candidate polygons and downloads successfully. Farmer can consume saved candidate area without using weed-pixel share.
- Guessing private page/source/static URLs and query parameters never exposes internal controls or private JSON. The app remains the public entry; source files are not executed or returned.
- Narrow/mobile layout remains usable with the sidebar closed. Check for significant application errors, not just an HTTP 200 response.

## Resource limits, temporary files and troubleshooting

The service accepts at most 20 MiB / 360,000-pixel analysis images; reject oversized images from headers before decoding. Larger orthomosaics belong in the local windowed pipeline. Inference/rethreshold/GIS share a nonblocking single-job slot; busy visitors receive a retry message. Hosted GIS caps highly fragmented masks at 5,000 components. The interactive map uses a bounded preview while preserving export geometry.

Each browser session owns a temporary output directory; **Clear my session files** affects only that session. Render's filesystem is ephemeral, so restart/sleep/redeploy discards generated files. Download results before leaving. No durable retention or immediate deletion-on-tab-close guarantee is made. Financial settings/reports are session inputs, not server-side customer storage. No public inference telemetry is collected.

A cold free instance can take time to wake; wait for both health and browser readiness. Do not add keep-alive services. For build failures inspect Python version, CPU wheel/dependency resolution, checked-in sample/package-data availability and the exact deployed SHA. For startup failures inspect `PORT`, start command and memory logs. For calculator absence inspect the **linked deployment branch and live SHA**; a pushed feature branch does not update an off/manual service. For broken uploads/downloads check the session hasn't been cleared or restarted and data is within limits.

For a memory failure, inspect the workload/logs and maintain the small-image limits. Local process peak RSS is not the same as Linux deployed memory. Do not claim a production reliability/load guarantee from a smoke test. [Render Free service behavior](https://render.com/docs/free), [Python version](https://render.com/docs/python-version), [Blueprint reference](https://render.com/docs/blueprint-spec). No paid resources are requested.

## Verification record

The calculator UX redesign is **Live and verified December 6, 2026** at runtime **`dc450db6a2907d2565cd9c811aa0c87c15fca8ef`**. [PR #4](https://github.com/Raghavaggarwal06/PestPredict/pull/4) introduced the simplified forms and [PR #5](https://github.com/Raghavaggarwal06/PestPredict/pull/5) completed the narrow-window layout and plain-language limitations. Both feature heads, both PRs and both production merges passed CPU CI; [final production validation](https://github.com/Raghavaggarwal06/PestPredict/actions/runs/47737910743).

The final manual specific-commit deployment, `dep-dcb1si2vcj2c73bnrjo0`, reported **Deploy succeeded | Live**. Actual Chrome HTTPS checks showed footer **`dc450db6a290`**, the full farmer example and −$2,880 fee variant, operator $9,201 default contribution and $8,541 at a $1,059 subscription. Both calculators' live JSON/CSV downloads were parsed and preserved their complete assumptions, results and limitations. The expanded public limitations use plain cost-estimate wording. HTTPS health returned `200 ok`; all nine read-only private/source-route checks returned public Streamlit HTML shells with no source/configuration contents. The public/internal entry guards and unchanged ML/GIS pipeline passed automated tests and hosted/CPU smoke checks.

Safari preview checks covered wide desktop and a configured 390×844 responsive viewport. A subsequent actual Chrome 1045px window exposed truncated two-column totals; the final layout stacks calculator columns below 1100px, and the corrected preview showed full readable totals. No physical phone was tested. See [research and public-safe screenshots](CALCULATOR_UX_RESEARCH.md) and [structured final verification](CALCULATOR_UX_QA.json). Local tests: **111 passed**; lint, format, compile and publication checks passed. The same service, URL, Free plan, production branch and manual-deploy policy were preserved; confidential internal tools remain blocked. No full training or model change occurred.

The earlier initial redesign deployment `dep-dcb1p47lk1mc73c0clc0` at `eaea693` also reached Live, but was superseded by the final release above. Documentation-only follow-up commits do not change the running revision while auto-deploy is Off.

### Earlier financial release

The December 3 baseline at `24d9c93` passed live inference, threshold and four-polygon GIS checks. The December 6 financial deployment is **Live and verified** at runtime commit **`89c0217a219b3c6cab213ec2dacdd6f63154d610`**, merged by [PR #2](https://github.com/Raghavaggarwal06/PestPredict/pull/2) into `feature/competition-ready-mvp`. Render deployment `dep-dcb06se7bikc73e0k0kg` reported **Deploy succeeded | Live** after a manual specific-commit deploy; its public footer displayed `89c0217a219b`. The existing URL, service, Free plan and manual-deploy policy were preserved. The reviewed start command was saved directly on the existing service and its persisted value was checked against `render.yaml`.

Actual Safari HTTPS checks passed the complete farmer example, the $40 negative-savings example, crop/weed/sourced-product selection, updated cost/sensitivity chart marks, downloaded/parsed farmer and operator JSON/CSV reports, default operator contribution ($9,201), and the $1,059 subscription-expense variant ($8,541). Real CPU inference completed, the saved threshold changed to 0.60, and the synthetic map/probability toggle and four-polygon export worked. Downloaded geometries were valid and explicitly unapproved/synthetic. The farmer imported its saved summary only after denominator confirmation; exported financial acreage/coverage matched the actual downloaded GIS summary.

Safari Responsive Design Mode at **390×844** showed a usable stacked form, readable result cards and cost chart with the sidebar closed. No physical phone was tested. No significant application errors were observed in these workflows. Browser attempts at `/internal_finance` and private-page/script query parameters showed only the public Dashboard and public build footer. A nine-route read-only HTTP audit confirmed guessed private/source/config URLs returned public HTML shells rather than source/config files; the server-side guards also passed automated tests. Unknown SPA URLs returning HTTP 200 do not execute a different Python entry.

Local validation after adding the repeatable route audit: **109 tests passed**, lint/format/compile and publication checks passed. The deployed runtime and exact feature head also passed GitHub CPU CI; hosted/CLI smoke checks passed. See [LIVE_FINANCIAL_QA.json](LIVE_FINANCIAL_QA.json) for the structured evidence and `scripts/check_public_routes.py` for the read-only HTTP audit. Run it only against the authorized existing service or loopback.

Follow-up documentation/test-only commits may be newer than the **running** revision above because auto-deploy is Off. The footer and Render deploy record remain the authority for what is live. Do not redeploy just to change a historical verification record or confuse a later GitHub push with a changed runtime. No manual deployment steps remain for this release.
