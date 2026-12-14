# Local application — master directive implementation

**Current paths and models, 2026-12-06:** use `E:\SatQuery-AI\SatQuery-AI` as the repository.
Run `& .\scripts\start-local.ps1` there; it serves the built frontend and FastAPI together.
Do not reinitialize existing secrets. Optical V4 and CDVQA V1 are provisioned for private
CPU research. Both generate actual answers; one genuine CDVQA pair has now been evaluated,
but three distinct pairs and independent scientific validation remain outstanding. Upload identified optical RGB TIFF on Optical Analysis (or choose an existing image),
wait for the automatic preview, ask a question and click **Analyze Image**. Change VQA requires an ordered,
metadata-compatible pair. Reuse the selection for another question. Answers can hallucinate;
inspect the model warnings and downloadable provenance. Full current setup/evidence:
[TWO_MODEL_VERIFICATION.md](TWO_MODEL_VERIFICATION.md). Earlier sections below are historical.

Implemented 2026-11-13. Overall project status: IN_PROGRESS. This is an authenticated
trusted-local research application, not a production service or completed ISRO AI.
No trained checkpoints were found in the workspace search excluding environments,
dependency trees and test caches. No weights or satellite datasets were downloaded.

## Run locally

From E:/SatQuery-AI, using the existing project Python:

```powershell
Set-Location E:\SatQuery-AI
& .\.venv\Scripts\python.exe -m backend.app.local init
& .\.venv\Scripts\python.exe -m backend.app.local serve --port 8000
```

`init` is explicit first-time provisioning. It refuses to overwrite existing
configuration/credentials and writes ignored `secrets/local.json`, a random 32-byte
`manifest.key`, and a random token in `secrets/access-token.txt`. Read that token
locally and enter it in the workspace at http://127.0.0.1:8000. Do not paste it into
logs, commits or support requests. `scripts/start-local.ps1` wraps initialization
if missing and launch; no global execution policy is changed. No production operator
credentials were created during this implementation; tests use isolated random secrets.

The CLI always binds 127.0.0.1. One process serves both the static Next.js export and
FastAPI API, avoiding a cross-origin proxy. Build/rebuild the frontend when needed:

```powershell
Set-Location E:\SatQuery-AI\apps\web
npm.cmd ci
$env:NEXT_TELEMETRY_DISABLED='1'
npm.cmd run build
```

Node v24.21.0/npm 11.19.0 were observed. Direct dependencies: Next 16.4.6,
React/React DOM 19.3.1; TypeScript 5.9.3; Playwright 1.65.0. package-lock.json records
the resolved tree. No Python dependency changes. Generated exports, caches, fixtures,
credentials and node_modules are ignored. Static-export design follows
[Next.js documentation](https://nextjs.org/docs/app/guides/static-exports).

## Authentication and ownership

Configuration maps SHA-256 token digests to validated local user IDs. Bearer tokens
are compared using constant-time digest comparison. No cookies or automatic browser
credentials are used; the UI keeps the token in component memory, not localStorage.
Every API route requires authentication. Each identity gets a separate Storage root
and HMAC-derived key with a domain separator; no request can choose its filesystem
root, signing key, approval flags or model path. Image enrollment, plan/analysis state
and jobs are resolved within that root. Unknown/other-user IDs return NOT_FOUND.

Host and Origin checks reject foreign origins; no CORS wildcard is enabled. JSON
POSTs require Content-Length <=16 KiB. Raw uploads are streamed, bounded at 32 MiB,
time-limited and reserved in existing managed-root accounting. TIFF/GeoTIFF are the
only HTTP upload extensions; benchmark PNG/JPEG enrollment remains operator-only.
Upload reservation and subsequent staging reservation overlap conservatively.
Native decode and previews run in the existing killable worker.

Limits are per user root, not one aggregate across all users. Operator-provisioned
users must therefore be few and trusted. There is no public identity enrollment,
password login, token rotation UI, rate limiter, TLS, hard OS memory/process sandbox,
or proven exclusive ACL configuration. Never expose this service publicly. Path
checks and HMAC do not protect against an owner holding the same secrets/permissions.
Existing Phase 1E deployment blockers and monitoring limitations still apply.

## API surface

Authorization: `Authorization: Bearer <local-token>` on every API call.
The only unauthenticated content is the static application shell; it embeds no data.

| Method/path | Behavior |
|---|---|
| GET /api/status | Local readiness and upload limit; public_ready=false |
| POST /api/images | Raw TIFF bytes; X-Raster-Extension=.tif or .tiff; signed staging/enrollment |
| GET /api/images | Authorized enrolled input manifests |
| GET /api/images/{id} | Verified input metadata/hash |
| GET /api/images/{id}/preview | Worker-generated bounded PNG preview |
| POST /api/plans | Query JSON -> signed bounded plan and compatibility failures |
| POST /api/plans/{id}/submit | Idempotent plan submission -> durable analysis/job references |
| POST /api/analyses/{id}/run | Executes eligible existing durable jobs in order; synchronous request |
| GET /api/analyses/{id} | Current durable status, plan, results and trace |
| POST /api/analyses/{id}/cancel | Cancels queued/interrupted steps; active work finishes or times out |
| GET /api/analyses/{id}/report | Download JSON from authenticated verified operation records |
| GET /api/capabilities | Registered task/version/availability states; empty without imports |

Query body: `{question: string, image_ids: string[], answer_kind?: free_text|binary|mcq,
options?: string[]}`. One or two staged IDs; no paths, executable tools, trusted
metadata or checkpoint URLs. A question examples: `Inspect metadata`, `Calculate
NDVI`, `Describe the image`, `What changed?`, or `Inspect metadata then inspect
metadata`. Ambiguous/unsupported language is refused instead of guessed.

Pipeline errors return a bounded code and generic public message, without native
exception paths. Plan errors retain explicit compatibility explanations. API state
is persistent; there is no competing job queue. A run request invokes the existing
Lifecycle, and GET status can observe it concurrently. After process failure, the
operator can run `python -m backend.app.local recover` using the project interpreter;
this uses existing authenticated recovery. It does not automatically retry jobs.
Retries remain an internal Lifecycle operation, not an API/UI action yet.

## Workflow behavior and boundaries

Router `deterministic-lexical-v1` recognizes inspection, NDVI, caption, grounding,
VQA, SAR/multispectral interpretation, optical-SAR and change tasks. It is not a
general language model. Semicolon/then clauses form at most four ordered steps;
each step depends on all prior steps. Multiple conflicting task signals require
clarification. Each step uses the explicitly selected original images; arbitrary
result-to-input transformations and general reasoning graphs are not implemented.

Plans record input hashes, original query, selected task/model/job, dependencies,
errors and router version in signed state. Metadata/NDVI require no AI model.
Learned tasks require compatible available registry entries; zero entries produce
MODEL_UNAVAILABLE. Multiple available versions require clarification, not arbitrary
selection. Whole-plan blocking prevents partial execution of an unavailable compound
request. Plans have a retention-capacity bound and currently require operator archival
when full; there is no plan-retention command. Submission crash can leave inert
queued jobs, never automatically executed unrecorded workflows. Existing owner locks
serialize repeated execution and durable commits prevent duplicate publication.

The first-band PNG is a <=256-pixel contrast-stretched visualization with nodata
transparency. It is not calibrated RGB or a model input. The UI supports zoom and
side-by-side selected images, observed scientific metadata, signed-operation trace,
JSON export, and accurate unavailable/error states. No fabricated mask overlay,
grounding box or AI answer is displayed. Actual overlays require actual model output.

## Deterministic NDVI and evaluation

NDVI summary requires observed multispectral modality, uniquely named B04/B08,
`RADIOMETRIC_UNIT=surface_reflectance`, and `CALIBRATION_REFERENCE`. This strict
normalized-raster convention does not parse Sentinel SAFE calibration metadata.
Each tile uses the stored per-band scale/offset; valid reflectance is finite within
[0,1], both raster masks valid, and denominator positive. Invalid/negative/zero-sum
pixels are excluded. Report includes mean/min/max/counts, formula, scales and observed
reference. No cloud classification, vegetation class, area estimate or real sensor
calibration proof is inferred. Formula reference:
[USGS NDVI](https://www.usgs.gov/landsat-missions/landsat-normalized-difference-vegetation-index).

Offline `backend/app/evaluation.py` accepts actual caller-supplied predictions and
explicit dataset/revision/split/hash/model/scope metadata. Utilities implement trimmed
casefolded VQA exact accuracy, per-task accuracy, invalid response rate, classwise
pixel precision/recall/F1/IoU, box IoU and explicit group-overlap refusal. Undefined
class ratios return null. Tests verify arithmetic on software fixtures only. These
are not complete official dataset evaluators, caption metrics or proof of geographic
separation; callers must supply genuine scene/geography groups and dataset adapters.

## Verification and outstanding work

Actual commands, failures and final counts are in PROJECT_PROGRESS.md. Browser smoke
uses installed headless Edge, synthetic raster, isolated API/credentials, desktop
and mobile viewports; test server closes afterward. Run:

```powershell
Set-Location E:\SatQuery-AI
& .\.venv\Scripts\python.exe -m pytest -q tests --tb=short --basetemp=.cache/local-regression-unique
& .\.venv\Scripts\python.exe -m pip check
Set-Location apps\web
node browser-smoke.mjs
```

On this host, sandbox Windows asyncio socketpair initialization stalls and sandbox
reparse creation fails; host permission is needed for those tests. A repeated frontend
export also hit sandbox EPERM and succeeded on host. No test was disabled to hide it.

Remaining: actual model exports and reviewed adapters, preprocessing parity on real
reference samples, real inference/calibration/evaluation, change-mask writing and
retrieval, model overlays, explicit raster-operation UI/API, richer bounded routing,
active cancellation, retry UI, plan archival, PDF reports, scientific dataset adapters,
external security/ACL/key management and hard OS isolation. No ISRO-complete claim.

Final measured evidence: baseline 272 passed; final full suite **297 passed, zero
failures/skips in 208.99s**, two documented warnings; pip check passed. Final Next.js
production build and TypeScript checks passed. Final real Edge workflow passed with
zero browser errors, including mobile overflow and credential-change data clearing.
No backend source changed after full regression. Screenshots/report are in
`.cache/browser-1794590654709/`; all imagery there is explicitly synthetic test data.

## Continuation features and commands

Earlier limitations above are historical where superseded here:

- POST `/api/analyses/{id}/cancel` now requests active-attempt cancellation through
  signed state; monitor terminates/reaps the worker, cleans work and records cancelled.
  Poll trace for acknowledgement. Completion may win; parent failure still falls back
  to deadline/recovery. No hard process-tree confinement is claimed.
- POST `/api/analyses/{id}/retry` requeues the first failed/interrupted step using the
  existing bounded attempts. It does not retry cancelled work or invent success.
- POST `/api/operations/plan` accepts existing Job JSON for explicit inspect,
  statistics, ndvi, ndwi, align or reproject with owned input IDs. Reproject requires
  an explicit validated TargetGrid; align requires workflow and ordered pair.
- GET `/api/analyses/{id}/artifacts/{step}/{artifact}` downloads a verified TIFF output
  of a completed owned analysis. Indices are zero-based; arbitrary paths are forbidden.
- The UI offers retry, cancellation requests, explicit statistics/indices/temporal
  alignment and output downloads. Reprojection and optical-SAR alignment are available
  through the typed API; a full target-grid editor is not yet built.

Band statistics report raw-sample min/max/mean/population standard deviation, valid/
invalid counts/percentage and 16-bin histograms. Scale/offset is explicitly NOT applied;
no SAR radiometry or geographic area is inferred. At most 32 bands, tile size 128.
NDWI uses `(B03 - B08)/(B03 + B08)` with the same reflectance/calibration-reference
and validity gates as NDVI; it is an index summary, not a water mask or area estimate.
Reference: [band arithmetic NDWI documentation](https://pro.arcgis.com/en/pro-app/latest/help/analysis/raster-functions/band-arithmetic-function.htm).

Offline benchmark command (project interpreter):

```powershell
& .\.venv\Scripts\python.exe -m backend.app.benchmark --manifest dataset.json --predictions predictions.json --split test --output evaluation.json
```

DatasetManifest: schema_version=1.0, dataset/revision/license_reference/group_definition,
samples with unique id, split=train|validation|test, group, one/two image_sha256 hashes,
task=binary|mcq|vqa|change_vqa, reference and MCQ options. PredictionSet: model_sha256,
processor_revision, preprocessing_version, scope, predictions mapping IDs to strings
or null. Test/validation scoring only. Missing responses count invalid; wrong-split
IDs, cross-split group/hash reuse and malformed references fail. Output is exclusive
(never overwrites), records canonical manifest/prediction hashes and sample counts.
The manifest contains offline reference answers and must never be supplied as model
inference input. Real dataset conversion/group truth and official scoring remain
separate work; caption metrics and geographic intersection checks are not implemented.

For backup: stop the server and verify no workers/owners remain before copying each
entire user root plus its corresponding configuration/key to private offline storage.
Copying active SQLite state or only imagery loses consistency/provenance. Restoration
to a different absolute root/key requires the existing explicit migration design;
do not edit authenticated markers to force acceptance. Backup/restore rehearsal and
key rotation remain unverified; this is operational guidance, not a new backup tool.

### Verification update — 2026-11-14

Complex-valued rasters return COMPLEX_SAMPLES for preview/statistics/indices/model
preprocessing until an explicit reviewed amplitude/power conversion is implemented.
They are not silently cast to real. Pending UI requests prevent credential editing,
and overlapping cancellation/run requests retain busy state until both finish.

Continuation tests use synthetic fixtures, including actual subprocess cancellation,
crash/retry, NDWI arithmetic and output-hash download checks. Exact final regression,
Next build, TypeScript and browser results are recorded in PROJECT_PROGRESS.md.
No learned prediction, official benchmark, hard OS sandbox or checkpoint runtime
verification is implied by these software checks.

Final software verification (2026-11-14): 315 passed, 0 failed/skipped; Next production build, TypeScript and real browser smoke passed. Actual model loading/generation and scientific benchmark evaluation remain unverified. Exact commands and limitations: PROJECT_PROGRESS.md.

## Multi-page local application — 2026-11-14

The same serve/init commands above remain valid. After rebuilding, open
http://127.0.0.1:8000/ and connect using the local token. Client navigation retains the
in-memory session. Browser refresh requires reconnecting; Jobs/Results recover durable
history. No public deployment or global environment changes were made.

New endpoints: GET /api/overview; GET /api/analyses?offset=0&limit=25 (limit <=100);
POST /api/pairs/validate (existing align Job contract); GET /api/images/{id}/download;
POST /api/evaluations/score (DatasetManifest, PredictionSet, held-out split). All need
existing bearer authentication. Scoring is explicitly based on supplied predictions,
not a real-model inference run, and does not persist an evaluation archive.

Use `/images/detail/?id=<owned-image-id>` and `/results/detail/?id=<owned-analysis-id>`
via generated application links; IDs need not be typed. Query detail routes preserve
static export and refresh behavior. Read the complete route/capability boundaries in
FRONTEND_ARCHITECTURE.md. Preview/statistics/index operations do not imply AI readiness.

Optional model discovery (does not install dependencies or download implicitly):

```powershell
& .\.venv\Scripts\python.exe -m backend.app.ai.provisioning --version 1
```

Actual invocation on this date returned KAGGLE_AUTH_REQUIRED. Configure credentials
privately through Kaggle's supported environment/configuration; never paste them into
source or command arguments. The optional reviewed kaggle==2.2.5 client is not installed.
No saved version containing V3 has been established. Discovery lists names only, not
signed URLs or secrets. Acquisition additionally requires --file, --member, --sha256
and optionally --directory; successful acquisition remains unapproved quarantine.
Full setup/runtime compatibility must be verified before this optional client is used.

Final master-increment verification (2026-11-14): 332 Python tests passed, 0 failed/skipped; Next production build and TypeScript passed; real browser suite passed with zero page errors and 19 routes at five widths. Scientific AI execution and remote Kaggle acquisition remain unverified. Exact evidence: PROJECT_PROGRESS.md.

## Loginless local launch — 2026-11-15

From E:\SatQuery-AI:

```powershell
& .\scripts\start-local.ps1
# Optional alternate port:
& .\scripts\start-local.ps1 -Port 8001
# Equivalent after configuration already exists:
& .\.venv\Scripts\python.exe -m backend.app.local serve --open-browser --port 8000
```

The script initializes only when secrets/local.json is absent; it never overwrites
existing credentials. Direct serve with missing configuration now gives a concise
initialization instruction, without a traceback. Keep the terminal/server running.
The browser opens automatically with a one-time fragment credential; it is consumed
and removed from the URL. No account/signup/token form is shown on Home. Refresh
retains the HttpOnly cookie until logout, eight-hour expiry, or server restart. A
normal manually opened URL cannot self-authorize. Relaunch on expiry; if the port is
busy, stop the existing server or choose another port. Do not share launch links.
If automatic browser opening is unavailable, run ordinary serve and use Settings >
Advanced operator connection with the private access-token.txt value (never publish it).

Plain `serve` does not enable launch sessions. Bearer APIs are retained. Local sessions
require same-origin custom-header requests. Localhost HTTP/cookies are not a security
boundary against other local applications or a compromised OS account. No global
execution policy was changed. A PowerShell policy error must be resolved according to
the operator's policy; the explicit Python command avoids script activation.

Actual CLI startup is exercised by apps/web/local-launch-smoke.mjs using isolated test
secrets and browser capture; user configuration is preserved. It tests real socket
binding, bootstrap, reload, API authorization and one-time replay rejection. Browser
and Python commands with final results are recorded in PROJECT_PROGRESS.md.
# Current troubleshooting — 2026-11-20

The supported entrypoint remains `scripts/start-local.ps1`: FastAPI and the built
Next.js export share one loopback server (default port 8000). No Next development
server is needed. A separate controlled-browser check invokes that exact PowerShell
script with an unused port and the existing operator configuration; it captures only
the browser-open side effect, preserving the actual private session exchange.

On Windows, Next 16.4.6 exports some Flight segment files into nested directories but
requests their dotted URL names. `web_static.ExportedFrontend` maps only actual built
files to those URLs and serves `text/x-component`. Unknown resources remain 404;
prefetch remains enabled. `/favicon.ico` redirects to the existing ISRO WebP asset,
served with `image/webp`; layout metadata also names that asset. No branding replacement.

Upload uses raw TIFF bytes with filename/extension headers, same-origin credentials and
the existing CSRF header. It is not a multipart endpoint. Upload success enrolls a hashed,
owned image; it does not certify model compatibility. Specific raster validation codes
now survive the worker boundary, and the UI displays the server's fixed public explanation.
Native exception details and arbitrary local paths are not forwarded by this error mapper.

The user's `RGB.byte.tif` (791 x 718, uint8 RGB, EPSG:32618, NoData=0) uploads and previews,
but optical inference rejects its selected NoData pixels with `INPUT_NODATA`. Do not
clear NoData tags or fill invalid pixels to force it through. A separate documented
valid-pixel crop was generated at `.cache/optical-valid-20261120/RGB.valid-crop.tif`:
128 x 128, source window col=592,row=112, source CRS and window transform retained.
Its adjacent `.provenance.json` records hashes and the derivation. This is a real-data
technical check, not a remote-sensing accuracy benchmark.

Manual retest, from `E:\SatQuery-AI\SatQuery-AI`:

```powershell
# Stop the previous launcher with Ctrl+C before replacing its running code.
& .\scripts\start-local.ps1
```

Use the newly opened private session. Open Optical Analysis, choose the valid crop above,
wait for the uploaded confirmation, select it in the image library, generate preview,
enter a question, Review workflow, then Run approved plan. Wait for the actual model
answer and inspect its checkpoint/provenance. Change the question and repeat without
uploading again. The full original sample should upload but refuse inference explicitly.
A malformed TIFF should show `CORRUPT_RASTER` with an explanation; an expired session
requires relaunch. Raw SAR/ambiguous bands/invalid pixels are not silently converted.

If rebuilding after future frontend edits, run `npm.cmd run build` in `apps/web` before
launching; runtime serves `out`, not source TSX. No secrets need to be recreated.
“No matching tab found” was not located in application source or reproduced in controlled
browsers; its originating tool/extension remains unconfirmed, so no application workaround
was added. See [full verification and known limits](APPLICATION_VERIFICATION_20261120.md).


## Focused analysis and image management — 2026-11-27

All five analysis routes use labeled image slots and one Analyze action. Optical V4 and
CDVQA V1 use the existing real adapters; SAR/fusion/pixel-change AI stays unavailable.
Scientific tools and provenance remain in Advanced Details. Repeated questions reuse the
selection. If a response is interrupted, Resume / refresh existing analysis reuses its
plan/job; do not re-upload merely to retry. Current checks, screenshots/evidence, input
limits and manual steps: [UX verification](ANALYSIS_UX_VERIFICATION_20261127.md).

Data & Images now has per-image ⋮ actions and confirmed deletion. Only unreferenced uploads
are deletable; any saved plan/job, including a preview, protects the source. No history is
cascaded. Pending cleanup appears after reload with a retry action and is unavailable for
new analysis. To test deletion, upload a disposable fixture and delete it before previewing.
Existing user assets, secrets and checkpoints were not deleted or reinitialized.


## Final UX verification — 2026-12-06

Scoped UX acceptance is VERIFIED. Launch the existing script and use the automatic preview
and single Analyze action; do not initialize secrets again. All five module states and
central image management were tested. Full regression: 484 passed; actual launcher: 19
routes, real GeoTIFF upload, two real Optical answers and accurate rejection/session errors.
See ANALYSIS_UX_VERIFICATION_20261127.md for exact commands, screenshots and deletion policy.


### Test the private CD-V1 installation

Run scripts/start-local.ps1 from the repository. Choose Change Detection. Use .cache/phase-o/second-window/before.tif and after.tif in order, or select previously authorized images with the same native RGB512 contract. Wait for both previews, click Analyze Changes, and switch between mask and overlay. The TIFF retains the input grid. Reopen the analysis from Results to download the artifacts again. An unavailable model requires operator review and provisioning, never a fallback. See [CD-V1 verification](CD_V1_INTEGRATION_VERIFICATION.md).

### Phase P operator retest

Use PowerShell at the project root. Start one server. CPU is the default.

```powershell
& .\scripts\start-local.ps1 -Device cpu
```

Stop it with Ctrl+C before starting the separately provisioned GPU environment.

```powershell
& .\scripts\start-local.ps1 -Device cuda
```

Use the browser opened by the launcher. The one-time launch link is private. Check Models for approved availability. On this installation, private fixtures are under .cache. Do not publish them.

1. Optical Analysis, upload phase-o/second-window/before.tif. Ask "Is there vegetation in the image?" and click Analyze Image. Check the actual answer and execution device.
2. Change VQA, reuse that BEFORE and add phase-o/second-window/after.tif as AFTER. Ask "Have the areas of buildings changed in the first image?" and click Analyze Changes. The answer can be a false positive.
3. Change Detection, select the same ordered pair or phase-p/large/before.tif and after.tif. Click Analyze Changes. Switch overlay and mask, inspect counts, download the GeoTIFF and reopen the saved result. Each dimension must be 512 through 896. Use dated, co-registered uint8 optical RGB with identity scaling.
4. SAR Analysis, upload phase-p/sar_sample_a.tif or sar_sample_b.tif. Ask "What is the primary scene category in this SAR image?" and click Analyze SAR Image. Reuse the selected image for "Is this a forest?" Check history and download the JSON report. The example inputs are private holdout conversions. Never invent tags for unknown data. See SAR_V1_INTEGRATION_VERIFICATION.md.

Missing private resources, incompatible dependencies or approvals must block execution. For unavailable CUDA or device memory errors, stop the GPU server and explicitly relaunch on CPU. Large artifact verification and cold workers can take time. Check existing analysis status before resubmitting.

## Fusion V1 private installation

Current as of 2026-12-13. Use the existing private Windows workspace. Earlier model counts above are historical. The source repository does not include trained weights, access credentials or datasets.

1. Use the repository Python 3.12 environment and the existing separately provisioned CUDA environment. Use the checked-in project dependency specifications for the main installation. Install web packages with `npm.cmd ci` in apps/web on a **new** checkout; run `npm.cmd run build` there. The launcher serves the static export and API together.
2. The private operator supplies the approved standalone tree, including its interpreter, as a sibling of the repository under SatQuery-ModelVault/Fusion-V1. Override with an absolute local directory in SATQUERY_FUSION_ROOT. Never accept this setting from an HTTP request. The sample .env.example is documentation; set variables in the launcher process. Use the verified Python 3.12.14 environment with torch 2.11.0+cu128, torchvision 0.26.0+cu128, Rasterio 1.5.2 and the standalone requirements-inference.txt. Do not install this stack into the application interpreter. Verify a relocated environment before use.
3. Existing operator registration is complete on the tested installation. **Do not reimport** or replace secrets. For a new installation only, use the following from the repository after private provisioning and initializing the local workspace once:

```powershell
$env:SATQUERY_FUSION_ROOT = (Resolve-Path '..\SatQuery-ModelVault\Fusion-V1').Path
$source = Join-Path $env:SATQUERY_FUSION_ROOT 'standalone_release\model'
& .\.venv\Scripts\python.exe -m backend.app.ai.fusion_release .cache/fusion-v1
& .\.venv\Scripts\python.exe scripts/verify-fusion-worker.py
# Stop for operator review of license, source, release hashes, runtime parity and private execution.
# Only import with a separately reviewed approval.json based on approval.pending.json.
& .\.venv\Scripts\python.exe -m backend.app.local import-model --source $source --manifest .cache/fusion-v1/metadata.json --approval .cache/fusion-v1/approval.json
```

Review must identify the reviewer and reference, and explicitly approve the license, trained export, runtime and execution. Do not approve calibration. Keep approval files under ignored private storage. The source is restricted to a specific standalone release; no public redistribution is authorized.

### Start and use

```powershell
& .\scripts\start-local.ps1 -Device cpu
# Or, after stopping the CPU launcher:
& .\scripts\start-local.ps1 -Device cuda
```

Use one server at a time. Optional SATQUERY_FUSION_CPU_FALLBACK=1 permits one CPU retry on recognized CUDA memory exhaustion. Default is off. Device selection is operator-controlled. Use the one-time authenticated browser launch.

| Module | Workflow |
|---|---|
| Optical V4 | One identified optical RGB image, natural-language question. |
| Change VQA | Two compatible optical images in chronological order, question. |
| CD-V1 | Aligned, dated uint8 optical RGB pair, native 512 or bounded tiled dimensions through 896. Review predicted mask and counts. |
| SAR-V1 | One tagged 64 × 64 float32 VV/VH Sentinel-1 dB patch, scene question. |
| Fusion V1 | Encoded uint8 optical B04/B03/B02 then SAR VV/VH, each 120 × 120. Optional encoded SAR band 3 must equal floor((VV + VH)/2). |

For Fusion select binary, mcq (include choices in the question), diagnostic, caption or official_caption. Confirm the encoding and order; both plain TIFF inputs require separate confirmation of prior alignment. Ask a short question (up to 1,500 UTF-8 bytes, no template markup) and click Analyze Fusion. Inspect device, time, alignment and raw answer. Download the JSON report or reopen Results. The SAR preview can be a first-band visualization. Do not use the SAR-V1 physical dB input as a Fusion patch.

Unavailable: check local registry approval, manifest, paths, interpreter and the launch environment. Shifted/grid error: check native CRS and transform or supply correctly prepared patches; no silent resampling. Data error: verify dimensions, band tags, scale, NoData, mask and third channel. Memory error: stop and relaunch on CPU. Worker failure: verify dependencies and the pinned inventory; a subsequent request starts a fresh engine. Never resolve errors by editing weights or disabling approval. See [verification and test commands](FUSION_V1_FINAL_INTEGRATION_REPORT.md).

## Ubuntu operator notes after the blocker review

Tested x86-64 WSL Ubuntu in a clean user directory with Python 3.14.4, Node 22.22.0 and npm 10.9.4. This was the base application. Keep the Windows configuration, database, Python environments and model vault separate. Do not copy runtime approval records between systems.

For a clean private checkout with a Python installation including venv and pip, and a compatible native Node distribution, run the following from its root. Do not run init on an existing workspace.

~~~sh
umask 077
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.lock.txt
.venv/bin/python -m pip check
(cd apps/web && npm ci && npm run typecheck && npm run build)
.venv/bin/python -m backend.app.local init
SATQUERY_OPEN_BROWSER=0 sh scripts/start-local.sh cpu 8000
~~~

This Ubuntu installation lacked ensurepip. The isolated test used python3 -m venv --without-pip, verified the pip 26.3.1 universal wheel against the [publisher digest](https://pypi.org/pypi/pip/26.3.1/json), then ran PYTHONPATH="$wheel" .venv/bin/python -m pip install --no-index "$wheel" before the locked install. Use a user-owned path and verify the [Node distribution](https://nodejs.org/dist/v22.22.0/SHASUMS256.txt) before extraction. Neither system packages nor virtualization settings were changed.

The shell launcher uses bearer-only mode by default on WSL and without a display. No browser ticket is generated in this mode. Supply a local bearer in the documented API client. Do not paste it into a URL or shell history. A trusted graphical desktop with a verified private URL handler may use SATQUERY_OPEN_BROWSER=1 for the one-use browser flow. Do not use this option in headless CI, on shared desktops or with a URL handler that logs arguments. Keep loopback binding. Stop with Ctrl+C and restart without reinitializing. The Windows launcher is unchanged.

### Operator-only recovery drill

Run only from trusted operator code with a provisioned state object, its original signed configuration and a private, access-controlled backup parent outside managed storage. Use brand-new absolute directories for both copies.

~~~python
from backend.app.pipeline.backup import snapshot, restore_copy
receipt = snapshot(state, backup_directory)
copy = restore_copy(state, backup_directory, inspection_directory)
~~~

The SQLite backup API reads a committed snapshot. The restore checks the store-bound HMAC receipt and digest, verifies the new bytes before opening SQLite read-only, checks database integrity, schema, configuration, every signed record and job catalog. Never point these calls at an active data directory. The source-specific key and store identity must remain available. This helper does not recover a completely missing trust root. A failed restore may leave a private incomplete directory. Quarantine it. Do not promote a copy without offline operator review of the original key, marker, job artifacts, input manifests, model approvals and retention state. No automatic rollback, freshness protection, encryption, complete filesystem snapshot or destructive cutover is provided.
