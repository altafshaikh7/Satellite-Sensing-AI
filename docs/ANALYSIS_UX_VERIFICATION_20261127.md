# Focused analysis UX and image management — 2026-11-27

Scope: the five existing analysis modules and central Data & Images management.
Completed 2026-12-06. Final scoped UX/security acceptance: **VERIFIED (PASS)**. This is a
software UX/security change, not new scientific validation or new model training.
The original dashboard, navigation, ISRO branding, 19 routes, expert workspace,
multispectral page, signed jobs, private operator secrets and checkpoints are preserved.

## User workflow and module contracts

Select a module from the existing dashboard or the analysis model selector. Upload a
TIFF/GeoTIFF in its labeled slot, or use the searchable Choose Existing Image dialog.
Successful uploads select their returned asset ID and automatically generate a preview.
Replace/remove affects the current selection only; it does not delete storage.

| Module / route | Required imagery | AI execution |
|---|---|---|
| Optical / `/analysis/optical/` | One identified optical RGB image | `satquery_optical_v4`, `vqa`, checkpoint_04437; Analyze Image |
| Change VQA / `/analysis/change-vqa/` | BEFORE then AFTER, distinct IDs and valid temporal/grid metadata | `satquery_cdvqa_v1`, `change_vqa`, checkpoint_16492; Analyze Changes |
| Change Detection / `/analysis/change-detection/` | Temporal BEFORE/AFTER pair | No approved pixel-change specialist; Analyze disabled |
| SAR / `/analysis/sar/` | SAR image | No approved SAR specialist; Analyze disabled |
| Optical–SAR Fusion / `/analysis/fusion/` | Optical slot then SAR slot | No approved joint specialist; Analyze disabled |

The Analyze click creates the existing bounded plan, checks its status and exact model
ID, submits it through existing signed admission, runs the existing worker, polls actual
state and renders the returned answer. No runtime approval is invented in the browser.
Repeated clicks are guarded immediately. An interrupted submission can resume the same
plan (backend submission is idempotent); an interrupted run retrieves/resumes its existing
analysis. Inputs remain locked while recovery is pending. Cancellation uses the existing
signed API. Navigation/session changes prevent old responses appearing as new answers.

Optical displays one preview; paired modules display two ordered previews. Editing a
question or selection clears the previous answer. The result displays the exact question,
actual generated answer and model name, associated with the selected imagery. No invented
boxes, masks, coordinates, confidence percentages or change measurements are rendered.

Advanced Details & Scientific Tools retains metadata, CRS, bands, input hashes, plans,
validation details, signed traces, report/raster downloads, inspection, statistics,
NDVI/NDWI and pair alignment. The expert workspace remains linked. Tools can run without
an AI specialist; scientific guards still reject incompatible bands/calibration/grids.
A completed tool result explicitly directs the user to its actual advanced output.

## Secure deletion policy

Data & Images has a keyboard-operable three-dot disclosure per image: View Image,
View Details, Use in Analysis and Delete Image. The confirmation explains the policy.
Cancel does not send a delete request. Successful deletion refreshes the central library.
Use in Analysis fills the correct first slot, including the SAR slot in fusion.

- Only an authenticated owner's enrolled upload with a server-generated 32-hex ID is
  deletable. No filesystem path is accepted. Existing cookie Origin/header CSRF and
  cross-origin checks apply to DELETE. Other owners receive not-found.
- **Any retained plan or job reference blocks deletion**, including blocked plans,
  completed analyses, preview jobs and retired jobs. No cascade deletion is provided.
  Automatically previewing an image creates such a reference. Previously used duplicate
  images may therefore remain protected; this is deliberate historical-evidence policy.
- A per-image kernel lock serializes deletion; SQLite admission transactions serialize
  signed deletion intent against plan/job publication. Plans recheck live input ownership
  at publication and worker admission rejects signed tombstones.
- A signed intent records image ID, content SHA-256, size and request time before cleanup.
  Pending uploads disappear from selection and cannot be planned or submitted. Cleanup
  uses the existing root-bounded, reparse/symlink/hardlink-refusing remover on that upload
  directory only. It never targets model vaults, datasets, originals or job outputs.
- Success requires the directory to be absent, a signed completed tombstone and audit
  event, and removal of the asset registry row. Repeat DELETE is idempotent. An unknown
  ID remains not-found; signatures are verified before trusting tombstones/references.
- Filesystem/SQLite are not a distributed atomic transaction. A failed cleanup or final
  commit leaves a signed pending intent. `/api/images/deletions` returns only the owner's
  pending IDs; Data & Images exposes retry cleanup after reload. No success is inferred
  from partial removal. A forged or unsafe filesystem requires operator investigation.
- This remains trusted-local storage, not an OS sandbox or protection against a malicious
  administrator racing filesystem mutations. Existing ACL/key custody and cooperative
  resource-monitoring limitations still apply. HMAC provides local tamper detection,
  not public non-repudiation or protection from a stolen signing key.

New endpoints: `DELETE /api/images/{image_id}`, `GET /api/images/deletions`.
The listing endpoint returns a coherent snapshot under the same admission transaction.
No secrets are added to source, logged, regenerated, or exposed to the browser.

## November verification evidence (preserved; final December results below)

Repository commands run from `E:\SatQuery-AI\SatQuery-AI`; Node/npm commands from
`apps/web`. Test credentials and deletion targets are newly created isolated fixtures.
The actual-launch test adds verification uploads/jobs to the existing operator store;
it does not delete any existing upload or historical result.

| Check | Current result / evidence |
|---|---|
| Deletion suite | 18 passed, 0 failed, 42.08s; `.cache/delete-tests-20261127-final` |
| Full Python suite | Recovered November run: 482 passed, 1 failed, 0 skipped; `.cache/regression-20261127-ux-final.xml`; superseded by the successful December sequential run |
| Dependency integrity | `python -m pip check`: no broken requirements |
| TypeScript and production export | Passed; 19 application routes (plus framework not-found) |
| Responsive regression | 95 route/viewport checks passed, existing workflows passed, zero page errors; `.cache/browser-1795790116012` (November final build) |
| Five-module UX | Five modules passed; correct optical/temporal/SAR slots, disabled unavailable AI, actual metadata tools, deletion/cancel/reference protection, chooser/remove, double-click guard and real lost-response recovery; `.cache/analysis-ux-1795790102888` (November final wording/focus) |
| CLI security | Actual isolated init/serve, bootstrap, reload, API, replay rejection passed; `.cache/cli-launch-1795789896375` |
| Actual PowerShell launcher | All 19 routes, internal links, favicon, real file-picker uploads, previews, NoData refusal, two genuine Optical jobs, repeated-image reuse, corrupt upload and expired-session errors passed; zero unexpected network/console/page errors; `.cache/actual-launch-1795789658758` |
| Both real adapters in browser | Four successful real-weight inference jobs, zero page errors; `.cache/lora-browser-1795789276739` |

Exact commands:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q tests/test_image_deletion.py --tb=short --basetemp=.cache/delete-tests-20261127-final
& .\.venv\Scripts\python.exe -m pytest -q tests --tb=short --basetemp=.cache/regression-20261127-ux-final --junitxml=.cache/regression-20261127-ux-final.xml
& .\.venv\Scripts\python.exe -m pip check
Set-Location .\apps\web
npm.cmd run typecheck
npm.cmd run build
node browser-smoke.mjs
node analysis-ux-smoke.mjs
node local-launch-smoke.mjs
node actual-launch-smoke.mjs
node lora-browser-smoke.mjs
```

Deletion checks cover owner isolation, unauthenticated and cross-origin denial, cookie
CSRF, malformed/traversal IDs, idempotency, other-image preservation, signed audit,
blocked/ready plan references, preview/completed/queued/cancelled jobs, partial cleanup,
intent/final commit failures, restart retry, tombstone tampering, hardlinks, a real Windows
reparse point, plan-publication races, pending-worker admission and concurrent deletion.
No test deletes the user's uploads, historical jobs, training sources or model artifacts.

### Failures retained, not concealed

- Sandbox TestClient did not progress and Next's export mkdir received EPERM; host runs
  used the same code/checks and worked. No global execution-policy or Python change.
- Initial deletion runs failed on the new lock name not matching the lock allowlist.
  Added only `delete-<32 hex>`; corrected a fixture service/storage typo and exception
  case check. Final 18 tests passed without removing security assertions.
- First browser attempt used the old five-second session deadline during CPU inference;
  readiness now explicitly waits up to 60s. New test checks wait for enabled authenticated
  upload, supply the real Origin/header for direct cookie DELETE, and scope application
  alerts separately from Next's route announcer. No API denial was bypassed.
- First full suite: **479 passed, 1 failed**, two expected fixture warnings, 393.84s.
  `test_two_independent_processes_same_job_finalize_once` returned BUSY for one caller
  under concurrent model load (its lock timeout is two seconds). The unchanged focused
  test passed in 4.63s once model jobs finished. Final full run is recorded separately.

## Actual model outputs and scientific limits

All outputs below are generated text, not ground-truth measurements:

| Input / question | Actual answer |
|---|---|
| Optical smoke TIFF: Is there vegetation in the image? | `yes` |
| Same optical input: Describe this satellite image. | A paragraph claiming summer in Finland, a cold climate zone, marine waters and land areas. These unsupported claims remain visible in the raw evidence; they are not certified facts. |
| Synthetic CDVQA ordered pair: Have the areas of buildings changed in the first image? | `yes` |
| Same synthetic pair: What type of change is the largest? | `green` |
| Real RGB valid GeoTIFF crop: Is there vegetation in the image? | `no` |
| Same crop: Are there buildings in the image? | `no` |

Both repeated-question checks assert the same uploaded IDs and exact adapter/model
provenance. The real original `RGB.byte.tif` uploads but whole-view inference correctly
fails `INPUT_NODATA`; the documented valid-data crop succeeds. Arbitrary TIFF is not
guaranteed RGB-compatible, and PNG/JPEG remains operator-approved benchmark-only.

Fresh original checkpoint SHA-256 values match the preserved baseline:

- Optical: `757e10ceec44e5d2e0b725cf7a8fb2d59882182e318e1020e7d3d0254bb47e1f`.
- CDVQA: `38f866240256638e90d9f55ff9b04c5756f2fd998640143a406e99110611d554`.

No retraining, weight edits, base-only fallback, mocked predictions or model downloads.
Synthetic temporal browser tests establish integration, not CDVQA accuracy. The previous
genuine one-pair 15/16 result and false-positive controls remain historical evidence in
`CDVQA_ONE_PAIR_20261120.md`; this UX phase does not re-evaluate them or claim broad accuracy.
SAR/fusion/pixel-change specialists, grounding, uncertainty calibration and broader
independent evaluation remain unavailable/unverified. R01–R18 acceptance is unchanged.

## Exact files in this UX change

Created:

```text
apps/web/components/auto-preview.tsx
apps/web/components/dialog.tsx
apps/web/features/analysis.tsx
apps/web/features/analysis.css
apps/web/features/image-library.tsx
apps/web/analysis-ux-smoke.mjs
backend/app/image_management.py
tests/test_image_deletion.py
tests/test_job_coalescing.py
docs/ANALYSIS_UX_VERIFICATION_20261127.md
```

Modified (including files already modified/untracked before this continuation):

```text
apps/web/app/analysis/optical/page.tsx
apps/web/app/analysis/change-vqa/page.tsx
apps/web/app/analysis/change-detection/page.tsx
apps/web/app/analysis/sar/page.tsx
apps/web/app/analysis/fusion/page.tsx
apps/web/components/upload.tsx
apps/web/components/results.tsx
apps/web/features/catalog.tsx
apps/web/browser-smoke.mjs
apps/web/lora-browser-smoke.mjs
apps/web/actual-launch-smoke.mjs
backend/app/api.py
backend/app/service.py
backend/app/pipeline/lifecycle.py
backend/app/pipeline/locks.py
backend/app/public_errors.py
tests/browser_server.py
PROJECT_PROGRESS.md
docs/ARCHITECTURE.md
docs/ISRO_REQUIREMENTS.md
docs/LOCAL_APPLICATION.md
docs/MODEL_INTEGRATION.md
docs/TWO_MODEL_VERIFICATION.md
```

Build artifacts and evidence are ignored. Other existing dirty files are preserved;
they are not all attributable to this UX work. No commit/push was performed.

## Manual retest

1. Stop the old local server normally so it cannot retain stale code; preserve its store
   and secrets. In PowerShell: `Set-Location E:\SatQuery-AI\SatQuery-AI`, then
   `& .\scripts\start-local.ps1`. Use its newly opened authenticated browser session.
2. Select Optical Analysis, upload a supported RGB TIFF, wait for its automatic preview,
   ask a question and click Analyze Image. Read the actual result and warnings. Change
   only the question to run another answer on the same upload.
3. Select Change VQA, provide BEFORE and AFTER in order with valid dates/alignment, ask
   a temporal question and click Analyze Changes. Benchmark PNG pairs use the existing
   approved validation harness, not public TIFF upload bypasses.
4. Visit Change Detection, SAR and Fusion. Verify their required image slots and disabled
   AI state. Expand Advanced Details for genuine metadata/statistics/other validated tools.
5. In Data & Images upload a disposable TIFF. Before previewing/analyzing it, use ⋮ →
   Delete Image, cancel once, then confirm. It disappears from disk and the library.
   Try a previously analyzed/previewed image: deletion must explain reference protection.
6. Use View Details, View Image or Use in Analysis from another card. Reports and original
   scientific metadata remain accessible; no fabricated spatial overlays are added.


## Completion audit — 2026-12-05

The saved final November XML was inspected, not assumed successful: 483 tests,
482 passed, one failed, zero skipped, 377.060s. The same independent-process duplicate
run test returned BUSY without a competing model job. The earlier load-only explanation
was incomplete. A lifecycle execution lock spans an entire worker attempt, but previously
waited only the short control timeout. Duplicate callers could abandon a legitimate
in-progress attempt instead of retrieving its result.

`Lifecycle.run` now waits at most the configured worker timeout plus control-lock timeout
for that same owner lock. It cannot steal ownership, create a second attempt, extend a
worker's deadline, or bypass result authentication. Other lock waits and cancellation
policies are unchanged. This bounded wait can still return BUSY if an owner exceeds it;
there is no unlimited waiting or OS hard-isolation claim.

The new `tests/test_job_coalescing.py` deliberately holds the first actual raster
execution beyond the old control timeout, starts a duplicate caller, and asserts both
receive the same authenticated attempt with only one execution. It does not change the
old test, use mock predictions, or increase test timeouts. Focused checks on 2026-12-05:
20 passed in 78.11s (new overlap test, original process test, 18 deletion checks).
Evidence: `.cache/ux-focused-20261205.xml`.

Fresh production build/typecheck and pip check passed. Full Python and browser results
will be recorded here after completion. All prior successful and failed evidence remains
preserved; no original checkpoint, user image, history, or private secret was removed.


Fresh completed checks on 2026-12-05 (separate from the November evidence above):

- Production build: PASS, all 19 routes preserved; TypeScript PASS.
- `python -m pip check`: no broken requirements; `git diff --check`: no whitespace errors.
- `node browser-smoke.mjs`: 95 route/viewport checks and connected workflows PASS,
  zero page errors; `.cache/browser-1796456404544`.
- `node analysis-ux-smoke.mjs`: all five module contracts and real metadata operations
  PASS; deletion/cancel/protected references, existing selection, duplicate-click guard
  and real dropped-response recovery PASS; `.cache/analysis-ux-1796456341791`.
  This isolated harness deliberately has no approved models; actual model availability
  is checked in the separate real-weight harness and the normal operator launcher.
- `node local-launch-smoke.mjs`: private bootstrap/reload/API/replay checks PASS;
  `.cache/cli-launch-1796456422082`.


First December full run: **483 passed, one failed, zero skipped**, two expected fixture
warnings, 529.39s; `.cache/regression-20261205-ux.xml`. The duplicate-process test passed.
The cancellation test exceeded its unchanged `future.result(timeout=10)` during overlap
with browser checks. Saved output records show actual CANCELLED status and cleanup; the
same test passed alone in 3.82s. This is retained as a deadline failure, not relabeled a
pass. A fully sequential regression (no concurrent browser/model checks) is required
before final acceptance. No timeout/assertion has been loosened.


## Final verification continuation — 2026-12-06

Recovered sequential full regression: **484 passed, zero failed/errors/skipped**,
598.237 seconds in JUnit, `.cache/regression-20261205-serial.xml`. Both the duplicate-job
and cancellation tests passed without changes to existing assertions or timeouts.
This supersedes the failed concurrent runs for final regression acceptance; their failure
evidence above remains intact. No code changes were needed when resuming on December 6.
Remaining acceptance: rerun both real adapters in the browser and the supported local
PowerShell launcher, then record their actual results. No scientific accuracy claim is
inferred from passing these integration checks.

Exact successful full-suite command:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q tests --tb=short --basetemp=.cache/regression-20261205-serial --junitxml=.cache/regression-20261205-serial.xml
```


Real-weight browser completion on 2026-12-06: **four successful inference jobs, zero
page errors**, `.cache/lora-browser-1796545156951/evidence.json`. Optical answers were
`yes` and the unchanged hallucination-prone Finland/season/area caption. CDVQA answers
were `yes` and `green` on labeled synthetic technical fixtures. Exact model IDs,
question text, raw answers and input IDs were checked. Optical reused one uploaded ID;
CDVQA reused the same ordered two IDs. No prediction was rewritten or scored as accuracy.
Desktop Optical/CDVQA and mobile result screenshots are in that evidence directory.

One earlier attempt failed before application navigation because Edge closed at launch:
`.cache/lora-browser-1796545068866/failure.txt`. Blank-page probes then passed in installed
Edge 158.0.4370.61 and Chrome 158.0.8127.108. The unchanged Edge harness passed on retry;
no application workaround, browser-settings change or test bypass was introduced.


## Final acceptance — 2026-12-06: VERIFIED within the requested UX scope

| Verification | Actual final result | Evidence |
|---|---|---|
| Full Python regression, completed 2026-12-05 and recovered 2026-12-06 | 484 passed, 0 failed, 0 errors, 0 skipped; JUnit 598.237s | `.cache/regression-20261205-serial.xml` |
| Focused overlap/concurrency/deletion tests | 20 passed (includes 18 deletion tests), 78.11s | `.cache/ux-focused-20261205.xml` |
| TypeScript / Next production build / dependency consistency | Passed; 19 application routes; no broken requirements | Commands recorded above; run 2026-12-05 |
| Responsive routes and existing browser workflows | 95 route/viewport checks passed; zero page errors | `.cache/browser-1796456404544` |
| Five focused modules and image management | All five passed with correct optical, temporal and SAR slots; real inspection tools; unavailable AI disabled; delete/cancel/protected references and same-job recovery passed | `.cache/analysis-ux-1796456341791/evidence.json` |
| Launcher session security | Bootstrap, reload, API and one-time ticket replay checks passed | `.cache/cli-launch-1796456422082` |
| Real Optical V4 / CDVQA V1 browser jobs, 2026-12-06 | 4 successful real-weight jobs, retained ordered inputs, actual answers, zero page errors | `.cache/lora-browser-1796545156951/evidence.json` |
| Actual PowerShell launcher, 2026-12-06 | 19 routes, real GeoTIFF upload/preview, 2 successful Optical jobs, expected NoData refusal, corrupt-upload and expired-session handling; zero unexpected HTTP, console or page errors | `.cache/actual-launch-1796545699858/evidence.json` |

The final normal-launcher answers were `no` for vegetation and `no` for buildings, both
using the same valid-crop image ID `41d365ca3084460797280a3226f52741`. These are predictions,
not verified ground-truth labels. The original NoData-containing GeoTIFF was accepted as
an upload and correctly refused whole-view inference with `INPUT_NODATA`. No raster guard
was weakened. Corrupt TIFF still returns 409 with an explanation; expired-session upload
returns 401. The actual launcher used its existing private operator configuration, not a
Next development server or an authentication mock.

Six successful learned-model executions were verified in total in the December 6 checks:
four Optical and two CDVQA. Synthetic CDVQA pairs remain technical integration fixtures.
No new genuine-pair evaluation, broad accuracy claim, training run, grounding or confidence
calibration is asserted. Historical one-pair evaluation and failed controls are preserved.

Screenshots inspected/generated during these checks:

- `.cache/lora-browser-1796545156951/optical-result.png`
- `.cache/lora-browser-1796545156951/cdvqa-technical-result.png`
- `.cache/lora-browser-1796545156951/mobile-result.png`
- `.cache/actual-launch-1796545699858/optical-geotiff-result.png`
- `.cache/analysis-ux-1796456341791/` contains each module at 1440, 390 and 320 pixels.

No application-verification blocker remains for the tested supported workflows. Limitations:
CPU inference takes substantial time; loaded concurrent test runs previously exceeded a
cancellation assertion deadline, so the final regression was run sequentially. Referenced
images, including automatically previewed ones, cannot be deleted. Unavailable SAR/fusion/
pixel-change specialists, hallucinations, CDVQA false positives, representative evaluation,
spatial grounding and calibrated uncertainty remain scientific/project limitations.

All test-started servers were closed by the harnesses. Existing user files, private secrets,
model checkpoints, dataset artifacts and historical results were preserved. Only newly
created disposable test uploads were deleted. Git remains on `main` with unstaged/untracked
work (including earlier phases); nothing was committed or pushed. Exact file inventory and
manual retest instructions are above. R01–R18 acceptance criteria remain unchanged.
