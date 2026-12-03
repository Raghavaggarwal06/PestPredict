# Free teammate deployment

**Live website: [pestpredict-team-demo.onrender.com](https://pestpredict-team-demo.onrender.com/).** Teammates can use the small-image demo in a browser without installing Python. It identifies potential weeds present in supplied imagery, not future weed growth.

The application has a separate public hosting entry point, `app/hosted_app.py`, and a single-service [Render Blueprint](../render.yaml). Render reported the first successful deployment from commit `24d9c93`; the public app was then exercised directly. The original checkpoint and historical benchmark remain unchanged.

## Executed live checks

The initial live workflow was checked in Safari on December 3, 2026, using the deployed `24d9c93` application.

- Public HTTPS root and `/_stcore/health` returned HTTP 200; health body was `ok`.
- The public dashboard loaded with private navigation absent. Actual automatic inference on the bundled licensed dense scene completed successfully on the free CPU service.
- Applying a review threshold of 0.57 updated the saved result and overlay without retraining; this did not change the benchmark's fixed 0.5 threshold.
- The synthetic map rendered, its probability layer toggled, and its hover softmax values displayed. The actual synthetic model prediction remained empty at 0.5.
- The explicitly labeled synthetic-reference GIS route generated four candidate polygons. The exact live download was fetched over HTTPS and parsed: all four geometries were valid WGS84 polygons with `source_kind=synthetic_reference` and `operator_approved=false`.
- Only bundled public/synthetic data were used. No private image or coordinate file was uploaded. Production uploads of other imagery and sustained concurrent use were not load-tested.

The expanded local/Linux suite has 46 passing tests, including hosted limits, job-slot release, session isolation/cleanup, private-view blocking, frozen CPU output agreement and map payload fidelity. This live smoke establishes the demonstrated workflow, not independent-field accuracy or a production reliability guarantee.

## Render setup

Use the GitHub repository `Raghavaggarwal06/PestPredict`, branch `feature/competition-ready-mvp`. Main is policy-only until the existing PR is merged. Create one Python web service from the Blueprint or use these exact settings:

| Setting | Value |
|---|---|
| Plan | **Free**, never a paid instance |
| Python | `PYTHON_VERSION=3.12.12` |
| Build | `pip install --no-cache-dir -r requirements-hosted.txt` |
| Start | `python -m streamlit run app/hosted_app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true --browser.gatherUsageStats false --server.maxUploadSize 20` |
| Health check | `/_stcore/health` |
| Auto-deploy | Off; deploy deliberately after checks, avoiding unnecessary builds |

The Blueprint declares the public-mode, thread/cache and error-display settings. It requests no database, persistent disk, worker or custom domain. CPU-only Linux PyTorch avoids CUDA dependency downloads. No external imagery/model API or dataset download is needed at startup. The bundled checkpoint and licensed public samples supply the demo.

For a strict $0 deployment, use the free Hobby workspace without a payment method; do not enable paid resources or supplementary spending. A preexisting workspace with billing attached needs its included-usage/overage policy reviewed before promising zero cost. Render's free service can suspend at monthly limits, sleeps after idle time and loses generated local files on restart. Do not add keep-alive services to bypass the idle policy. [Official free plan and overage behavior](https://render.com/docs/free), [compute limits](https://render.com/docs/compute-plans), [Python version](https://render.com/docs/python-version), [Blueprint reference](https://render.com/docs/blueprint-spec). Checked December 2, 2026.

## Public hosting behavior

- The public entry forces hosted mode and disables Dhyan/private review even if the private-review environment flag was set. No private files are bundled or fetched.
- The free server accepts images up to **20 MiB and 360,000 pixels** (for example 600×600). Oversized inputs are rejected from headers before decoding. Use the local windowed CLI for larger imagery.
- CPU inference uses one Torch thread. Inference, rethresholding and polygon export share a nonblocking job slot, so another visitor gets a retry message rather than a simultaneous model/GIS memory peak.
- Highly fragmented masks are limited to 5,000 connected regions before geometry assembly. The limit bounds the small hosted GIS job; it does not alter the local pipeline's normal component policy or the benchmark.
- The hosted interactive map uses a maximum 320-pixel-side preview. Hover softmax values are transferred as binary float32 rather than a large decimal JSON array; source probabilities and full-resolution geographic exports are preserved.
- Each browser session owns a separate temporary working directory. **Clear my session files** removes that session's generated files; there is no shared project browser. Python cleans up temporary-directory objects when released, and Render restart/sleep discards generated files. No durable retention or immediate automatic deletion-on-tab-close guarantee is offered. Download results before leaving.
- The app states that uploads are processed on the hosting server. Use only public/explicitly authorized imagery. Never upload Dhyan's files, private field coordinates or confidential farm imagery. This public demo has no account-based access control and is not a private data platform.

The inference threshold still defaults to 0.5; threshold review does not replace the published benchmark. The map/export demo explicitly distinguishes synthetic reference polygons from model predictions and from approved prescriptions.

## Verification and troubleshooting

```bash
python -m pytest -q
python scripts/smoke_test.py
python scripts/hosted_smoke.py
```

The hosted smoke exercises actual model inference, saved-probability threshold adjustment, four synthetic reference GIS zones, private-view blocking and session cleanup, and reports its process peak memory. AppTest peak memory is not the same as deployed server memory. CPU CI runs the same smoke on Linux; the live workflow above was also checked. The free instance's small memory/CPU means this remains a small-image research demo, not a large-orthomosaic or high-concurrency service.

To test the public profile locally, use an available port:

```bash
python -m streamlit run app/hosted_app.py --server.address 127.0.0.1 \
  --server.port 8506 --server.headless true --browser.gatherUsageStats false \
  --server.maxUploadSize 20
```

If a free instance exhausts memory, inspect logs and reduce the workload or choose another genuinely free host with more available memory; do not silently upgrade to paid compute. A sleeping app may take about a minute to wake. Save outputs locally because server files are temporary. Viewer access is by the actual deployed HTTPS URL; localhost addresses cannot be sent to teammates as a hosted service.
