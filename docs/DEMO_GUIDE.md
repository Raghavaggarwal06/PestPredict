# Reliable public demonstration

Use the committed public registry only. Before presenting:

1. Start in a normal local terminal using [QUICK_START.md](QUICK_START.md), with private review **disabled**.
2. Run `python scripts/smoke_test.py` and check the public screenshots against the working app.
3. Keep the three real examples and bundled checkpoint local; no internet/data download is required during inference. Install dependencies beforehand.
4. Choose the mixed or dense real scene, run inference, inspect probability/overlay and the measured evaluation domain. Include the difficult early-season example.
5. For geographic operations use the explicitly synthetic GIS sandbox. The actual model output there is empty at 0.5. Switch to the visibly labeled synthetic **reference mask** to demonstrate nonempty polygons, filtering, buffers and GeoJSON export. Never describe that geometry as a trained-model detection.
6. Explain that real geographic orthomosaic processing has been implemented, while the public fixture isolates the mechanics without disclosing real field coordinates. No equipment prescription is generated.

Saved predictions remain available if a live analysis is interrupted. Do not pretend the fallback was a live run. Public UI captures in `docs/images/` were taken with real Chrome from public-safe assets, not designed mockups. See [BROWSER_QA.json](BROWSER_QA.json) for exercised steps.

**Never show the private-data view or its outputs while publication/competition permissions are pending.** Full local audit history was preserved outside the publishable document set. Local review opt-in is not a public permission grant.
