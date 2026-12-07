# Contributing

Read [licensing status](LICENSE_STATUS.md) before reuse or contributing material. Licensing is undecided; do not add an open-source license or claim rights on behalf of other contributors.

Use a focused branch, preserve working CLI APIs and run:

```bash
python -m pip install -e '.[demo,test]'
ruff format src scripts app tests
ruff check src scripts app tests
python -m pytest -q
python scripts/smoke_test.py
python scripts/check_public_assets.py
```

Add tests for behavioral changes, particularly validity masks and coordinate transforms. CPU fixtures must remain small. MPS checks can run locally. Keep original benchmark metrics immutable; report a new experiment under a new run directory with seed, configuration, scene groups, checkpoint selection and measured results.

Never contribute private imagery, geographic metadata, credentials, farm boundaries, unapproved model outputs, large checkpoints, or data without explicit redistribution rights. `.private/`, local runs and raw imagery stay ignored. Use documented synthetic fixtures for GIS tests. Before committing, inspect staged paths/content and run the privacy checker. Do not force-add ignored material.

Mark uncertain claims, include source links, and distinguish predictions, candidate zones and approved equipment prescriptions. Do not add equipment exporters without a verified format specification and tests. Real screenshots must use the public sample registry with private review disabled.

Individual roles are not inferred from account names. Git commit authorship records actual contributions; a contributor list can be expanded when people confirm their names and roles.
