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

## 15 December 2026 | Temporary Windows session

IN_PROGRESS from 21129a8. Original nine gateway commits retained. The original Windows advisory gate blocked startup. Local review of 148 package-version advisory records found 147 unique record IDs and 104 groups linked by advisory aliases. Building two isolated Windows environments without changing the running service. An offline Git bundle restored all 444 commits on the separate prepublication branch. No deletion or deployment.

Clean Edge reproduced unused analysis stylesheet preloading. The requested CSS was present and returned 200. An isolated launch also found an actual incompatibility between the Vercel copies and the FastAPI Flight mapper. Testing the identical-copy correction and preserving the conflict check. Hosted tests remain BLOCKED pending clearance and authorization.

Continuation. The signed model inventories and the 31-file Fusion manifest matched. A deep Torch license path exceeded the Windows maximum, so the dedicated Fusion install uses a shorter private root. The 59 exact releases in each isolated profile passed pip consistency and the online advisory gate. First CUDA attempt passed CD-V1. The API default budget refused the four 3 GiB cards. Rechecking with the existing Windows launcher's 3 GiB single-worker policy. Both browser profiles passed 95 layout checks each. The Windows suite initially passed 680 and failed two, then all 13 environment and Flight tests passed in the checkout's own environment. Full confirmation in progress. The old service still requires authentication on loopback. No external listener authorized.

## 15 December 2026 | Windows qualification complete, exposure blocked

- Passed 690 Windows tests, 0 failed, 0 skipped, 18 warnings. Passed 9 Node tests and a separate 11 focused Python checks under the isolated Node 24.24.0 toolchain. Production export, typecheck, lint, 19 aliases and npm audit passed.
- All five model IDs and original weights verified. Ten real application runs on CPU and CUDA succeeded. Identical text responses on the four sampled questions. CD-V1 disagreed on three pixels out of 262,144. No new accuracy claim. Dedicated store provisioned without original user data. Local relay and isolated API passed 5/5 transport cases and the synthetic upload persisted after restart.
- BLOCKED for external exposure. Windows rejected the attempted agent archive. Do not use it. The installed Store 3.39.11.0 is below the security floor and the startup guard refused it. Require an approved Store update, current security checks, owner data and account review and separate consent. No branch deletion or deployment. Preserve the original web service. The source-only synchronization receipt is separate from runtime authorization.
- See [qualification evidence](TEMPORARY_LAPTOP_DEPLOYMENT_FINAL_REPORT.md) and [manual instructions](TEMPORARY_LAPTOP_GATEWAY.md). Next resume at the Windows Store agent check. No model retraining or scientific audit rerun.

## 15 December 2026 | Cloudflare Quick Tunnel option

Local compatibility VERIFIED. Default ngrok remains blocked. Cloudflared 2026.12.0 passed the pinned vendor hash, signature, version and configuration checks. No public tunnel was started. Local testing passed 12 Node and 41 focused Python tests including real FastAPI workflows on both simulated transports. Typecheck, build, scoped lint and dependency checks passed. Preserve the previous full regression and hardware evidence.

External acceptance remains BLOCKED until explicit owner approval and an end-to-end provider test. Follow the [Quick Tunnel runbook](CLOUDFLARE_QUICK_TUNNEL.md), including the locked listener before starting the agent, exact URL pin and fresh Vercel Production configuration on each restart. No model, frontend design or hosting account changes.
