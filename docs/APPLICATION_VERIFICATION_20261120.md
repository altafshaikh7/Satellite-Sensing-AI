# Application reliability and genuine validation — 2026-11-20

Overall verdict: **PARTIAL**. Tested supported local software workflows are VERIFIED.
Independent scientific reliability remains IN_PROGRESS, and the corrected three-distinct-pair
Kaggle export remains BLOCKED on its remote execution/download. The supplied one-pair
inference is VERIFIED as execution, not broad model accuracy.

## Confirmed defects and disposition

| Observation / reproduction | Root cause and impact | Repair and verification |
|---|---|---|
| GET `/models/__next.models.__PAGE__.txt` returned 404 while `/models/__next.models/__PAGE__.txt` returned 200 | Next 16.4.6's installed segment encoder substitutes dots for slashes; Windows static export has nested segment files. Generic StaticFiles did not map these URLs. Direct-page checks and pageerror-only checks missed failed prefetch resources. | Inventory-derived alias mapping in ExportedFrontend; exact payload bytes and text/x-component type tested across all actual segment files. Actual launcher traversed 19 routes/internal Home links with zero unexpected HTTP errors, console errors or page errors. Prefetch stays enabled. |
| `/favicon.ico` returned 404 | No default ICO resource or explicit favicon metadata | Existing `/logo/ISRO logo.webp` is used via metadata and fallback redirect, with image/webp content type. No new artwork or navbar/logo change. |
| Malformed TIFF upload showed only a status code, then generic INVALID_RASTER | XHR discarded JSON diagnostics; the worker collapsed specific inspection codes | Worker preserves the first error's structured code. API maps codes to fixed explanations without native paths; XHR/fetch display them. Actual browser malformed upload returns 409 CORRUPT_RASTER with a readable explanation; no image enrollment. |
| User reports RGB.byte.tif upload failure | The specific transfer failure was NOT reproduced: actual backend and native file-picker workflows returned 201. Original TIFF has NoData=0 and invalid selected pixels; its later inference refusal is reproducible and correct. Its observed NoData refusal must not be assumed to explain every earlier manual failure. | Original uploads/previews; inference explicitly returns INPUT_NODATA. Separate valid-data crop uploads, previews and completes two real Optical V4 questions. Validation was not weakened. |
| Old 3pairs ZIP has only two PNGs | Exporter counted annotation image IDs; IDs 0/1/2 all name 02180.png | Group by filename, retain associated records, validate readable paired PNGs/dimensions/joins, reject conflicting IDs and overwrite. Synthetic tests prove exactly three distinct pairs/six images. Remote corrected ZIP is still required. |
| CDVQA genuine Q7 and identical controls falsely report change | Notebook/standard PEFT parity reproduces the answers; no observed serving discrepancy | Retain raw predictions. Report 15/16 temporal matches and 10/16 false positives per identical control. No invented integration repair or hardcoded no-change answer. |
| “No matching tab found” | Not found in application source and not reproduced in controlled browsers; original tool/extension origin is unconfirmed | No unrelated application workaround. Original browser diagnostics would be needed to attribute it precisely. |

## Actual local launcher and GeoTIFF evidence

The controlled browser invoked the existing `scripts/start-local.ps1 -Port <unused-port>`
with the preserved operator configuration. This executes the same `backend.app.local
serve --open-browser` path as the user's default port-8000 launch. The only test hook
captures the browser-open URL privately instead of opening an uncontrolled desktop tab.
No application/authentication handler is replaced. The HttpOnly session bootstrap, API,
signed jobs and static frontend are real. Browser contexts and test-started process trees
are closed afterward; pre-existing user processes are not stopped.

The normal operator store gained named verification uploads (`RGB.byte.tif` and
`RGB.valid-crop.tif`) and their jobs. Failed attempts and repeated uploads are preserved;
no user records, configuration or secrets were removed or reinitialized.

Original sample at `C:/Users/Altaf Shaikh/Downloads/RGB.byte.tif`:

- SHA-256 `d7cbe932c7ed74a627706a9e9df99f706df3e5abc7d45a49e9d00677a6b09eb4`, 1,745,956 bytes.
- 791 x 718; three uint8 bands; no descriptions, explicit red/green/blue color interpretation.
- CRS EPSG:32618; NoData=0. Jointly valid RGB pixels: 382,405 of 567,938.
- Upload HTTP 201 and bounded preview passed. Whole-view inference rejected INPUT_NODATA.

The explicit crop `.cache/optical-valid-20261120/RGB.valid-crop.tif` contains real source
pixels from window `[592,112,128,128]` (col,row,width,height). CRS and window transform,
RGB color interpretation, dtype and NoData policy are retained. Every selected pixel is
valid. No tags are cleared to force admission and no geography is fabricated. SHA-256:
`ceb52b3b8c60d72b1e3035f6e3102ae314689d041f334bf92fd7014b6e41b991`.
The first attempted 256-pixel crop search found none; the script explicitly searches
256/128/64 sizes and records the actual result. Source remains unchanged.

Actual Optical V4 answers on this crop:

| Question | Raw answer |
|---|---|
| Is there vegetation in the image? | no |
| Are there buildings in the image? | no |

These are actual generations, not externally validated labels. Both used the same uploaded
image ID and checkpoint_04437. Preview, metadata and output provenance were displayed.
Expired authentication rejected upload with 401 and disabled the upload input; corrupt
content rejected with a specific explanation. No stale answer was presented for a new query.
Evidence: `.cache/actual-launch-1795120843398/evidence.json` and its screenshots.

## Verification commands and fresh results

Repository root: `E:/SatQuery-AI/SatQuery-AI`.

```powershell
& .\.venv\Scripts\python.exe -m pytest -q tests --tb=short --basetemp=.cache/regression-20261120-final
& .\.venv\Scripts\python.exe -m pip check
# From apps/web:
npm.cmd run build
npm.cmd run typecheck
node browser-smoke.mjs
node local-launch-smoke.mjs
node actual-launch-smoke.mjs
node lora-browser-smoke.mjs
```

| Check | Actual result |
|---|---|
| Final complete Python suite | **465 passed, 0 failed, 0 skipped**, 281.29 seconds |
| Warnings | Two expected fixture warnings: deliberately duplicated ZIP member and synthetic ungeoreferenced PNG |
| New archive/export/static focused run | 21 passed before the additional six-image inventory test |
| Worker/upload/pipeline focused run | 56 passed, one expected fixture warning |
| pip check | No broken requirements found |
| Final Next 16.4.6 production build | PASS; all 19 application routes preserved |
| Final separate TypeScript | PASS |
| Final responsive browser suite | 19 routes x5 widths =95 checks; zero page errors; upload/preview/statistics/history/download/report/evaluation/authentication flows passed |
| Actual PowerShell launcher | 19 routes plus internal navigation, favicon, uploads/preview/real inference, corrupt/expired-session refusals; zero unexpected network/console/page errors |
| Existing CLI security suite | PASS: one-time bootstrap, reload, authenticated API, replay rejection |
| Existing real-model browser suite | PASS: four real jobs, both adapters, repeated questions, correct model/task/input ordering, zero page errors |
| Genuine CDVQA evaluation | 48 generations: 16 real-pair questions plus 32 identical-image controls; no inference failures |
| Genuine Q7 canonical parity | Message and all four input tensor equality checks passed; standard PEFT and serving both output yes |

Final UI build includes a punctuation-only UTF-8 correction discovered in screenshot review.
The 95-check browser suite was rerun after that correction; model execution behavior was
unchanged. The original optical/CDVQA outputs (including hallucinations) remain in evidence.

Evidence directories:

- `.cache/browser-1795121032473` — latest production UI regression.
- `.cache/cli-launch-1795120446642` — existing launcher security regression.
- `.cache/actual-launch-1795120843398` — actual PowerShell launcher and real GeoTIFF flow.
- `.cache/lora-browser-1795120844111` — four real-model browser jobs.
- `.cache/cdvqa-genuine-20261120-host` — archive audit, all 48 raw predictions, summary and Q7 parity.

Historical failures in this continuation are retained, not counted as passes: first full
regression was 463 passed/1 failed because corrupt input surfaced INVALID_RASTER; the worker
code propagation fix resolved it. Earlier launcher harness attempts hit Chromium's
Network.getResponseBody eviction for XHR uploads. Upload verification now asserts HTTP 201,
the visible uploaded confirmation and exactly one newly persisted owned asset with matching
byte size. Corrupt response verification uses visible parsed diagnostics. No functional
assertion was dropped. Sandbox TestClient execution stalled; host execution completed.
The first evaluation invocation rejected a relative model path; the absolute path fix
preceded the completed run. No blocked/failed command is counted as successful.

## Exact continuation file inventory

New in this continuation (relative to repository root):

- `backend/app/web_static.py`
- `backend/app/public_errors.py`
- `apps/web/lib/errors.ts`
- `apps/web/actual-launch-smoke.mjs`
- `scripts/evaluate-cdvqa-subset.py`
- `scripts/prepare-optical-validation-crop.py`
- `tests/test_cdvqa_archive.py`
- `tests/test_web_static.py`
- `tests/test_upload_diagnostics.py`
- `docs/CDVQA_ONE_PAIR_20261120.md`
- `docs/APPLICATION_VERIFICATION_20261120.md`

Modified existing files, including files already untracked from the earlier integration:

- `backend/app/api.py`
- `backend/app/pipeline/worker.py`
- `apps/web/app/layout.tsx`
- `apps/web/components/upload.tsx`
- `apps/web/components/session.tsx`
- `scripts/export-cdvqa-validation-subset.py`
- `scripts/verify-cdvqa-parity.py`
- `tests/test_validation_subset_export.py`
- `PROJECT_PROGRESS.md`
- `docs/TWO_MODEL_VERIFICATION.md`
- `docs/MODEL_INTEGRATION.md`
- `docs/LOCAL_APPLICATION.md`
- `docs/ISRO_REQUIREMENTS.md`
- `docs/ARCHITECTURE.md`
- `apps/web/next-env.d.ts` — generated by Next build.

All earlier uncommitted integration changes and logo assets remain. Git branch `main`;
no staged changes, commit, push, reset, clean or repository initialization. Ignored cache
and operator-store additions contain test evidence, input copies and job records.
Original Optical adapter SHA remains `757e10ceec44e5d2e0b725cf7a8fb2d59882182e318e1020e7d3d0254bb47e1f`;
CDVQA remains `38f866240256638e90d9f55ff9b04c5756f2fd998640143a406e99110611d554`.

## Remaining limits and next actions

No unresolved reproducible defect remains in the tested supported flows. This is not a
claim of zero errors on all sensors, files, browsers or deployments. The earlier manual
upload failure itself was not reproduced as a transfer failure. “No matching tab found”
has no established application origin. NoData/ambiguous bands, unaligned temporal grids,
unsupported modalities and unavailable specialists still refuse honestly.

SAR/fusion/pixel-change models remain unavailable. Optical prose can hallucinate location,
season and area; CDVQA controls demonstrate false positives. Model memory budgets remain
polled rather than OS hard isolation, and models reload per worker. Public redistribution,
historical FP16 parity and geographic split independence remain unverified.

Use [LOCAL_APPLICATION.md](LOCAL_APPLICATION.md) for exact manual retest instructions and
[CDVQA_ONE_PAIR_20261120.md](CDVQA_ONE_PAIR_20261120.md) for all sixteen answers and the
revised Kaggle command producing `satquery_cdvqa_validation_3distinct_v2.zip`.
Do not overwrite the original ZIP. Three distinct genuine pairs have not been evaluated.
R01–R18 acceptance criteria are preserved; no full scientific requirement is promoted.
