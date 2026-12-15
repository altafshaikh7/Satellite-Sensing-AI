# Deployment progress, public source edition

## 15 December 2026 | R18

**VERIFIED locally.** Previous Windows coverage totals 666 distinct cases across runs. Ubuntu coverage totals 334 on the earlier CPU profile. The separate 129-test native selection overlaps other runs. Earlier responsive checks covered 19 routes at five widths. All five trained specialists ran on private Linux CPU inputs. Historical observations, limits and errors are in the [readiness report](FINAL_DEPLOYMENT_READINESS_REPORT.md).

Database admission now serializes writers before transaction entry. The server lease prevents two configured processes sharing a store. Earlier recovery tests exposed missing lease metadata and preview persistence. Both fixes were exercised on warm and cold recovery. Offline encrypted restoration and authenticated restart succeeded. Remote bucket durability is unverified.

**BLOCKED for hosting.** The separate Gradio build remains quarantined. The independent native runtime rejects that environment. A private Space healthcheck, successful CLI login and a quota read do not prove private API scope, Docker entitlement or full application inference. No free independent environment has passed the required tests. Await written grant terms or institutional approval. Preserve the current healthcheck.

## Separate source publication checks

The publication branch retains the first 13 original commits, restores the eligible implementation and tests byte for byte from the reviewed history, and uses public documentation in place of private operational notes. The original mixed branch remains local. No model, training, deployment or site design changes.

- CPython 3.12.12 on Ubuntu x86-64 passed pip check and the unchanged live native gate for all 62 versions. The two Linux locks contain 59 and 62 entries with 62 unique package/version pairs. Public package metadata listed no active advisories at verification time. This is a point-in-time package check.
- `python -B -m pytest -q -p no:cacheprovider tests/test_deployment.py tests/test_space.py tests/test_local_sessions.py deploy/native --tb=short` passed 44 on Linux in 21.21 s and 44 on Windows in 24.19 s. The base Windows environment initially failed collection because cryptography was missing. The rerun used the existing Windows test libraries including cryptography 51.0.1, cffi 2.1.1 and pycparser 3.12. Both environments passed pip check. The two runs cover the same cases.
- In apps/web, `node --test relay.test.mjs` passed 3/3. npm audit reported zero vulnerabilities. TypeScript and the relay production build passed. `node static-export.mjs` verified 19 Flight aliases.
- Gitleaks scanned the original 50 local commits with no findings. The release excludes the private Gradio candidate and the unrelated local environment edit. No model licenses, upload rights, public hosting authorization or full scientific acceptance are inferred.

Next verify the published Git ref separately. Before any hosted use, clear the identity, isolation, licensing, cost and recovery gates in the readiness report and complete all five real workflows from an independent device.
