# Reviewed dataset catalog

Snapshot: December13,2026. Source survey revision: `ad1da4f2231df92b662d8d2bb040ed0c234f5cfa`.

The [survey by Deng, Lu and Xu](https://github.com/AgFood-Sensing-and-Intelligence-Lab/Weed-Datasets-Survey) accompanies *Weed database development: An updated survey of public weed datasets and cross-season weed detection adaptation*, Ecological Informatics81,102546,2024. Its bibliography is adapted here with our triage/evidence/limitations. The source repository's [Apache2.0 license](SURVEY_LICENSE-APACHE-2.0.txt) is retained; that license does not cover the separate linked datasets, this project's original code, or new model weights.

- `survey_entries.json`:53 main references and14 supplement references with exact source locations. Weed25 repeats; aggregates/mirrors are not independent datasets.
- `source_checks.json`:primary metadata request/cache status, resolved URLs and cached-text hashes. Metadata200 or a JavaScript shell does not prove payload availability.
- `triage.json`:reviewed source decisions; E includes unresolved access/rights, not necessarily permanent unavailability.
- `current_collection.json`:41 current members at the moving aggregate link, with only public name/ID/listing date. Historical ten-member membership is not reconstructed.
- `collection_checks.json`:all41 member metadata requests returned403; no account action or access-control bypass occurred.
- `dataset_catalog.csv`:109 reference rows:67 survey +41 current aggregate members +1 separately marked rice fallback. Known duplicates are explicit. All25 requested attributes have columns; extra numeric scope/verification/selection columns prevent counting instances or source-advertised masks as downloaded frames.
- `catalog_summary.json`:count definitions and conservative verified-payload totals.

A/B/C/D/E are explained in the [master audit](../../docs/WEED_DATASET_MASTER_AUDIT.md). `unknown` means not verified, never zero or permission granted. Numeric count columns are populated only for the inspected local source families; other paper-reported counts remain in the descriptive count column with their audit depth. Download verification is a conservative lower bound, not a claim that excluded downloads are impossible.

Run `python scripts/audit_weed_survey.py --fetch` after cloning the pinned survey locally, then review any changes before rebuilding with `python scripts/build_dataset_catalog.py`. These commands write metadata caches under ignored `data/raw/`; no images or geographic coordinates belong here. The catalog generator uses reviewed triage plus checked-in sanitized collection metadata. Future live data/license changes require a new review and new study manifest rather than silently altering a locked experiment.
