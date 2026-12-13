# Proposed architecture

Original design dated 2026-11-12. Phases 1B/1C implement raster validation, sensor evidence adapters and bounded grid reprojection/alignment; frontend, API endpoints, inference and training remain NOT_STARTED.

## Components and data flow

Next.js/TypeScript web client → FastAPI/Pydantic service → validated geospatial artifacts → capability-aware query router → PyTorch specialist worker → evidence/uncertainty assembler → persisted results → web view and downloadable JSON/PDF report.

The Next.js client will collect image files, declared sensor/product metadata, single/temporal/joint mode and a question. It will display job states, validation failures, imagery previews, pixel-space evidence and georeferenced overlays where available. A map library can be selected after compatibility tests. Display RGB previews without replacing the scientific band tensors.

FastAPI will own input and response contracts, upload limits, structured errors and job lifecycle. Stream uploads to local content-addressed storage; inspect magic bytes and decode safely rather than trust extensions. A bounded single-worker process is the initial deployment target for this laptop; use SQLite for job metadata and local artifact files initially. A durable queue/object store/PostgreSQL can follow when concurrency requires it. GPU inference must run outside request handling, one job at a time initially. Containerization is optional until Docker's engine works.

Rasterio/GDAL, NumPy, pyproj and optional Shapely will perform windowed TIFF reads, CRS handling, reprojection, nodata masking, tiling and pixel/world coordinate conversion. Preserve originals and record every transformation. Plain TIFF without georeferencing can support pixel-space tasks only when its metadata contract permits it; never invent a CRS. Arbitrary PNG/JPEG uploads fail unless tied to an approved benchmark manifest.

## Validation before routing

Represent assets with hash, sensor, modality, acquisition time/timezone, product level, CRS, affine transform, dimensions, resolution, bands/wavelengths or polarizations, dtype, nodata, radiometric units, quality masks and provenance. Missing essential metadata fails validation or restricts supported tasks explicitly.

Temporal pairs require common area/grid, known date order and compatible sensor/radiometry. Joint optical–SAR pairs require overlap, reference grid, registration quality, appropriate acquisition proximity and two distinct modalities. Define numerical tolerances per dataset/sensor from validation experiments; do not pretend a universal tolerance is established. Reprojection is not proof of registration. Measure residual registration against control points or a validated estimator and retain the score. Bound resampling and reject incompatible pairs.

## AI contracts

The router predicts single-image VQA, grounding/caption, temporal VQA or joint analysis, then intersects that decision with available inputs and the model registry. Low-confidence/unsupported routes request clarification or abstain. Registry entries include task, modalities, bands/order, normalization, checkpoint revision/hash, license, training lineage, device budget and calibration version. Do not route multispectral/SAR tensors into an RGB-only VLM.

Use small pretrained RS encoders plus trained question/task heads first; optical RGB VLM adaptation is a separate option. Temporal models must encode both dates. Joint specialists must fuse actual optical and SAR representations, with ablation evidence. Lazy-load specialists to avoid exhausting 4 GB VRAM. CPU fallback is allowed with explicit latency and model capability reporting, not substituted canned answers.

Return structured answers with evidence IDs, tile offsets, boxes/masks, CRS/coordinates when supported, task-specific scores, calibrated uncertainty or an explicit unavailable-calibration flag, limitations and abstention reasons. Compute area in a suitable projected/equal-area CRS; avoid interpreting degrees as metres. Grounding outputs must be transformed back from resized/tiled model coordinates.

## Auditability, reports and evaluation

Each run records input hashes, metadata, validation and registration results, question, route, model/checkpoint/config versions, preprocessing, timings, device, seeds where relevant, output evidence, uncertainty and failures. Reports are generated from those stored artifacts, not a second unconstrained model response. Keep secrets and private imagery out of logs. Define retention and local access control before multi-user deployment.

Evaluation separates geography/scene/temporal groups; preserves official splits; measures question-only/image-shuffle shortcuts, grounding accuracy, change sensitivity, multimodal ablations, calibration and unseen-sensor shift. R01–R18 acceptance evidence is specified in `ISRO_REQUIREMENTS.md`. No latency, accuracy or GPU fit has been benchmarked yet.

## Proposed repository layout and Phase 1 boundary

Future directories: `apps/web`, `services/api`, `packages/contracts`, `ml`, `evaluation`, `tests`, `configs`, `scripts`; data and weights live outside tracked source. Phase 1 should establish reproducible environments and implement ingestion/validation contracts with small fixtures after user approval. It must not claim AI capability until real model integration and evaluation occur.

## Reproducible native environment strategy — 2026-11-13

Decision: plan native Windows execution first. Docker client 29.8.0 still cannot connect to the desktop-linux named pipe; it is optional later, after an authorized Docker Desktop/WSL2 engine setup and a successful container smoke test. Do not change services, BIOS virtualization, WSL or system PATH during Phase 0. Docker GPU support remains untested.

The active interpreter is `%USERPROFILE%\AppData\Local\Programs\Python\Python314\python.exe` (3.14.7). Its `python -m pip` fails. Standalone `pip.exe` belongs to Python310/Scripts and reports Python 3.10; the expected Python310/python.exe does not exist at that path. Treat this as an orphan/mismatched package command, not a valid project environment. Python314 has venv and ensurepip with bundled pip 26.2.1 available, but neither was used to change the system.

Preferred Phase 1 baseline: isolated 64-bit Python 3.12, exact patch and installer checksum recorded when acquired. Current PyPI metadata on 2026-11-13 reports torch 2.15.0 (requires Python >=3.11) and rasterio 1.5.2 (>=3.12), each with a cp312 Windows amd64 wheel. These are compatibility observations, not dependency selections or proof of their combined operation. Audit configilm/timm/reBEN and all transitive requirements before locking versions; CUDA wheel availability must be verified separately from the generic PyPI torch wheel.

Proposed commands below are instructions for the authorized next phase, **not executed**. Once the chosen Python 3.12 is installed/located and `py -3.12` is verified:

```powershell
py -3.12 -m venv E:\SatQuery-AI\.venv
E:\SatQuery-AI\.venv\Scripts\python.exe -m pip --version
E:\SatQuery-AI\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
```

Always invoke that environment's absolute python path with `-m pip`; activation is optional. Generate and retain hash-pinned CPU/base and GPU-specific dependency locks after a resolver/wheel-only compatibility probe, then install with hashes and test imports, GeoTIFF coordinate handling and torch CPU/CUDA operations. Pin Node dependencies with a package lock and record Node/npm versions. Keep .venv and caches untracked. A 3.14 venv could bootstrap its own pip offline through ensurepip, per [Python venv documentation](https://docs.python.org/3/library/venv.html), but is not selected as the ML baseline without wheel compatibility evidence.

Host HEAD success does not establish sandbox install/dataset access. The preceding environment strategy is historical: Phase 1A created the working Python 3.12.14 .venv and pinned dependencies. Dataset transfer access remains unverified.

## Implemented Phase 1B boundary

The current source location is `backend/app/geospatial/` with Pydantic contracts in `backend/app/schemas/raster.py`, replacing the earlier proposed `services/api/ingestion` location. These modules are ordinary Python libraries with no FastAPI routes or server. [GEOSPATIAL_PROCESSING.md](GEOSPATIAL_PROCESSING.md) documents the API, resource limits, trust boundaries and tests.

Flow: local file → signature/provenance/resource validation → Rasterio metadata and bounded decode probe → structured inspection result → explicit window reads or metadata-based pair validation. Raw declarations remain separate from embedded observations. Application-controlled content hashes are required for benchmark PNG/JPEG. Pair validation checks footprints, CRS, grids, modalities, band identities and temporal ordering; every result explicitly reports that image-content co-registration is unverified.

At the Phase 1B boundary, different grids returned preprocessing-required. Phase 1C adds the explicit operation below; spectral normalization, calibration, cloud worker, model and endpoints remain unimplemented. Future ingress must stage immutable inputs and keep benchmark registries/operator verification outside user request control. Native GDAL operations require OS-level worker quotas before exposure to untrusted uploads.

## Phase 1C implemented flow

[Sensor adapters](../backend/app/geospatial/sensor_adapters.py) normalize observed file tags and application-verified product records with per-field provenance and retained conflicts. This adapter layer is separate from raster inspection and does not silently replace its observations. Sentinel-1, Sentinel-2 and generic optical/SAR adapters operate on exported raster metadata; complete SAFE/XML ingestion and ISRO-specific adapters remain future work.

[Reprojection](../backend/app/geospatial/reprojection.py) validates an explicit target grid, preflights coordinates with pyproj, constructs disk-backed joint validity masks, and reads GDAL WarpedVRT outputs in tiles into a new GeoTIFF. Categorical validity is always nearest-resampled. [Pair alignment](../backend/app/geospatial/alignment.py) selects a reference-grid crop of the footprint intersection, warps both files and verifies the persisted output grids. [Contracts](../backend/app/schemas/alignment.py) retain source/target geometry and measured nodata coverage with content registration explicitly unevaluated.

The Phase 1B validator remains a read-only compatibility check; alignment is a separate explicit mutation producing new files. Output paths cannot overwrite existing files. Disk/tile/warp budgets and rollback are part of the operation. Detailed API, bounds, provenance and validation evidence: [GEOSPATIAL_ALIGNMENT.md](GEOSPATIAL_ALIGNMENT.md). No system-level or dependency changes were required.


## Phase 1D implemented boundary

[Input pipeline](INPUT_PIPELINE.md): application-configured private storage → bounded streaming snapshot and SHA-256 → subprocess raster validation → authenticated versioned input manifest → fixed inspect/reproject/align job → private worker workspace → actual output inspection/hash verification → authenticated output manifest. The existing geospatial modules are reused without rewriting their scientific behavior.

Storage and JobExecutor are Python interfaces only, not FastAPI routes. One shared Storage/Runner limits concurrent workers (default one); each job is a new attempt with its own UUID and artifacts. The application supplies a secret for HMAC manifests and hash-bound metadata/benchmark registries. User declarations never become trusted records by claiming verification. Windows process memory/disk polling and forced child termination enforce practical bounds but are not a hard resource sandbox. No public uploads until OS isolation, ACLs and recovery/access policies are verified. Next.js, AI routing/models and system-wide analysis/report workflows remain future.


Phase 1D completion audit: 169 tests passed (50 new, 119 regression), zero failures
or skips. Signing configuration has no default key; an explicit secret or existing
application-owned key file is required. Wrong/malformed signatures fail closed.
Key rotation, ACL exclusivity and hard OS isolation are explicitly unimplemented;
see INPUT_PIPELINE.md before any public-service integration.


## Phase 1E implemented operational design

The existing Storage/JobExecutor interfaces now default to a local coordination
layer: authenticated SQLite v1 state → transactional admission/reservation →
owner lock → allowlisted subprocess with its own attempt/worker-slot locks →
validated signed artifacts → durable terminal commit. Logical jobs and attempts
have separate identities; repeated execution of a completed logical ID returns its
verified existing result, while explicit retries create bounded fresh attempts.

The durable lifecycle distinguishes queued, active, completed, failed, cancelled,
interrupted, retiring and retired. These are operational fields, not replacements
for project requirement statuses. Signed row payloads, a store identity marker and
cross-reference checks reject corrupt/inconsistent recovery state. SQLite uses
FULL synchronous transactions; filesystem publication is reconciled explicitly
because a signed file rename and database commit are not one atomic operation.
Recovery never accepts incomplete artifacts solely because their directory exists.

Independent processes coordinate through kernel-held locks and the same persisted
policy. Workers hold their own slot after parent failure. No time/PID-based stale
lease takeover is used; blocked ownership yields a bounded refusal. Root-wide
logical-byte accounting includes unknown files and outstanding reservations, with
control-plane capacity reserved in advance. Per-job monitoring remains. These are
application controls, not hard OS quotas or hostile-user process confinement.

Retention is explicit and defaults to dry-run. Authenticated expired terminal
attempts transition through a signed retiring inventory, then deletion and a durable
tombstone. Active leases, unknown files, legacy artifacts and staged inputs are
protected. Temporary-stage recovery is separate. Old Phase 1D processes must be
stopped before upgrade; signed legacy artifacts remain readable without automatic
retention enrollment. Schema/key/root migrations beyond the initial v1 bootstrap
require an explicit verified design; whole-store rollback is not prevented by HMAC.

The read-only deployment audit reports path/key/permission observations, secret
scan limitations, inherited worker privileges and missing isolation. Windows ACL
checks are conservative and cannot certify complete effective access. Public-ready
remains false. Details, configuration, source and tests: [INPUT_PIPELINE.md](INPUT_PIPELINE.md).
No AI, endpoints, frontend, data acquisition or public deployment was added.


Phase 1E final verification: 40 new operational tests plus all 169 previous tests
passed (209 total; zero failures/skips); pip check passed. Independent-process
ownership/admission/recovery and retention tests ran on Windows. The proposed real
deployment root/key remain unprovisioned, and audit reports public_ready=false.
Operational verification does not close the documented OS isolation/ACL/key-lifecycle
gaps or complete any AI requirement.

## Phase 2A — implemented internal model foundation

The existing Python library remains the only local application interface; no FastAPI
server or HTTP model/upload endpoint was introduced. `backend/app/schemas/models.py`
defines architecture-neutral metadata, input, inference, prediction and provenance
contracts. `backend/app/ai/registry.py` reuses authenticated State records and managed
root artifact validation. `preprocessing.py` explicitly validates bands, units,
dimensions, georeferencing, ordered pairs and finite normalized arrays. `results.py`
validates answer/evidence/geometry/confidence/provenance contracts. `runtime.py`
defines the reviewed adapter boundary with an empty production adapter catalog.

Flow: trusted registration -> capability compatibility/availability -> explicit
version selection -> durable Job(operation=infer) -> pinned contract digest -> signed
input verification -> fixed worker -> data-only model artifact checks -> preprocessing
and adapter availability checks -> validated result -> parent validation -> signed
manifest -> existing durable publication. Missing exports/adapters fail explicitly;
test-only adapters are never installed in the application catalog. Registry entries
are not evidence of trained models or scientific correctness.

The existing inspect/reproject/align paths and schema compatibility are preserved.
Inference shares admission, attempt recovery, quotas, timeout/cancellation and retention.
There is no separate model service, package installer, downloader or dynamic plugin
loader. CUDA and hard isolation are unavailable for approved execution. Mask-output
contracts exist but production mask writer/verifier integration awaits a real adapter.
Provisioning weights is an offline trusted-owner operation, not a transactional importer.

Detailed contracts, limitations and exact export handoff: [MODEL_INTEGRATION.md](MODEL_INTEGRATION.md).
Actual regression evidence: [PROJECT_PROGRESS.md](../PROJECT_PROGRESS.md).

## Master directive — local end-to-end application

The previous phase boundaries above are historical. The current application adds
`backend/app/api.py` (authenticated FastAPI factory), `service.py` (bounded signed
query plans and ordered execution over existing Lifecycle), and `local.py` (explicit
credential provisioning/loopback launch/recovery/model import). Separate per-user
Storage roots and domain-separated HMAC keys enforce API ownership. Worker operations
add bounded visualization and strict reflectance-gated NDVI summaries. No real model
adapter is installed. `ai/importer.py` copies reviewed data-only exports with quota,
hash/size/path/version checks into the existing registry rather than replacing it.

`apps/web` implements a responsive Next.js/React static workspace. FastAPI serves the
built export on the same loopback origin; there is no public deployment or separate
frontend proxy. Upload -> signed metadata -> plan -> durable job -> trace -> JSON
report is functional. Queued cancellation, paired previews, zoom, provenance and
unavailable-model UI are connected. Actual mask/grounding overlays await real outputs.
Offline metric helpers exist but no dataset benchmark has been executed.

Detailed run commands, endpoints, limitations and sources: [LOCAL_APPLICATION.md](LOCAL_APPLICATION.md).

## Continuation: cancellation, raster controls and benchmark commands

Active cancellation now stores a signed attempt-specific request without waiting for
the owner lock. The parent monitor checks it, terminates/reaps its child, cleans partial
work and publishes a signed CANCELLED failure with terminal cancelled lifecycle.
Acceptance of a cancellation request is not acknowledgement of termination; completion
can win a race. Recovery recognizes authenticated cancelled outcomes. Owner death
still requires existing worker deadline and explicit recovery; this is not hard OS
process-tree isolation. Cancel records remain authenticated history.

Owned analysis retry uses existing failed/interrupted retry semantics and fresh attempt
IDs; cancelled workflows require a new plan. Explicit raster-operation planning reuses
Job schemas for inspect/statistics/NDVI/NDWI/align/reproject. Artifact download requires
owned completed analysis and verified signed output hashes; no filesystem path input.
Frontend adds queued/active cancellation requests, failed-step retry, statistics/index
and temporal alignment controls, and authenticated output raster download.

Statistics scan bounded tiles with nodata/nonfinite exclusion and two-pass histograms.
NDWI uses observed surface reflectance B03/B08; no water-class or area inference.
Benchmark CLI normalizes explicit dataset manifests, validates image/group split
separation and records model/processor/preprocessing/hash provenance. No official
benchmark is run. SmolVLM candidate integration remains runtime-gated; missing Siamese
source prevents inventing a forward architecture. See recovered model handoff.

### Review corrections — 2026-11-14

Queued/interrupted cancellation transitions atomically inside the signed-state
transaction, avoiding the gap between inspection and cancellation. Active cancellation
remains attempt-specific and asynchronously monitored. UI pending-request counting
prevents a quick cancellation response from clearing busy state while the run request
is still pending; credential editing is disabled during those requests.

Complex samples are rejected in statistics, indices, preview and model preprocessing.
No imaginary component is silently discarded or interpreted as real SAR intensity.
Preprocessing parity likewise rejects complex arrays. SmolVLM quantized configurations
are unsupported and rejected; CPU float32 merged export is the only candidate path.
Verification evidence and open scientific/resource limitations: PROJECT_PROGRESS.md,
2026-11-14 continuation section. This does not establish actual model execution.

Final software verification (2026-11-14): 315 passed, 0 failed/skipped; Next production build, TypeScript and real browser smoke passed. Actual model loading/generation and scientific benchmark evaluation remain unverified. Exact commands and limitations: PROJECT_PROGRESS.md.

## Multi-page application increment — 2026-11-14

The static Next.js application now exports 19 functional route entry points; shared
session/layout, upload/viewer, metadata/result components and route-specific feature
composition replace the single root workspace. Existing root anchors forward to the
workspace. Runtime detail IDs use exported query-parameter detail routes rather than
unbuildable dynamic static paths. Same-origin FastAPI serving is retained.

Read-only owned overview/history and source retrieval, explicit pair validation and
bounded supplied-prediction scoring extend the existing API. No second job store or
model approval path was created. Scoring returns inference_reproduced=false. Actual
signed jobs, model registry and durable results remain the source of truth.

Optional operator provisioning module ai/provisioning.py discovers an exact saved
Kaggle version with the reviewed client and can acquire an exact file into quarantine.
It enforces HTTPS storage-host allowlisting, no redirects/ambient proxy credentials,
byte/time bounds, archive-path/inventory checks and an expected checkpoint hash.
It never extracts, deserializes, approves or registers model code. Actual remote
retrieval remains BLOCKED by missing credentials/client and unverified saved V3 version.

Route map, component responsibilities, data flows and explicit missing functionality:
[FRONTEND_ARCHITECTURE.md](FRONTEND_ARCHITECTURE.md). Final verification: progress file.

Final master-increment verification (2026-11-14): 332 Python tests passed, 0 failed/skipped; Next production build and TypeScript passed; real browser suite passed with zero page errors and 19 routes at five widths. Scientific AI execution and remote Kaggle acquisition remain unverified. Exact evidence: PROJECT_PROGRESS.md.

## Reference UI and local sessions — 2026-11-15

The Next.js static export now uses a navy horizontal header, light six-link primary
sidebar, compact Earth illustration banner, five workflow cards, real uploader and
owned recent-analysis history. All 19 routes remain. Additional tools are in the
sidebar's expandable group. Header and cards use Next links; detail IDs remain query
parameters. Home contains no login form. Advanced bearer connection is in Settings.

`local_sessions.py` adds an opt-in in-memory launch manager. Only CLI
`serve --open-browser` enables it; ordinary `serve` retains bearer-only operation.
The CLI binds an exclusive IPv4 loopback socket before issuing a five-minute,
single-use random ticket. The browser removes the fragment and POSTs the ticket to
`/api/session/bootstrap`. The server stores only token hashes and issues an HttpOnly,
SameSite=Strict cookie scoped to /api, expiring after eight hours or restart. Cookie
requests require a loopback peer, allowed Host, custom application header and matching
Origin for mutations; cross-site Fetch Metadata is rejected. Proxy headers are disabled.
Tickets bind the configured owner; clients cannot choose a user. Existing ownership,
per-user signing keys and bearer authentication remain. `/api/session/logout` revokes
the in-memory session. Pending launches/sessions are bounded to 8/16.

This is trusted local execution, not a secure multi-tenant web deployment: HTTP cookies
are not Secure on localhost; cookies are not port-isolated; same-user malware, browser
extensions, local software and stolen launch links remain risks. CSP still permits
inline scripts/styles for the export. No hard OS worker resource sandbox is claimed.
Browser launch uses the installed FastAPI lifespan context (not the removed legacy
add_event_handler method). The session state clears private views on disconnect and
401; the Settings form keeps its input mounted while credentials are edited.

Original upload display names are validated and stored in signed owned catalog records,
never used as filesystem paths. Immutable staging manifests/hashes remain unchanged.
Legacy records fall back to the original staging filename. UI upload limits come from
/api/status, not a duplicated constant. Both bearer and cookie uploads use the existing
bounded streaming admission, processing workers and integrity validation.

Final 2026-11-15 evidence: 349 Python tests passed, 0 failed/skipped; production build
and TypeScript passed; real Edge checks passed (19 routes x 5 widths, 0 page errors).
Actual CLI launch/reload/replay test passed. PROJECT_PROGRESS.md contains commands,
fixture screenshot paths, changed files and limitations. This verifies the software
increment only; scientific capability acceptance remains unchanged.

## Training/export tooling continuation — 2026-11-15

The application UI, local-session authentication, durable jobs and fixed adapter catalog
are unchanged. New operator-only training modules are separate from serving:
training/contracts.py, audit.py, objectives.py, train_vlm.py, exports.py, kaggle.py,
and handoff.py. The path is reviewed mounted data/base -> hash/split/metadata audit ->
explicit offline experiment -> safe adapter checkpoints/merged export -> contract
handoff -> existing operator approval/import -> existing bounded inference worker.
No training subprocess is exposed through HTTP and no experimental output is enabled
in the registry automatically. Exact implementation/limitations: TRAINING_WORKFLOWS.md.

Kaggle tools are isolated under .cache/kaggle-tools with their own actual lock file.
Credential detection now recognizes documented token-file/OAuth sources without reading
or logging secret values. Provisioning can select another owned notebook while keeping
explicit saved versions, member hashes, quarantine and approval separation. Runtime,
license and scientific acceptance remain distinct from successful integrity validation.
Kaggle/ML execution was BLOCKED at that historical entry; no model execution was claimed then.

## Two-adapter local integration — 2026-11-19

Existing API, session, Next.js pages and durable signed workers are retained. Fixed
`smolvlm_lora_cpu_v1` runtime supports exactly the reviewed Optical V4/vqa and CDVQA
V1/change_vqa identities. Registry availability validates the expected weight/config/
processor hashes; actual execution repeats full artifact and input integrity checks.
`lora_export.py` creates a data-only curated copy, while the existing importer handles
publication into managed storage. Original checkpoints and trainer states are preserved.
No model downloads occur during requests; no arbitrary remote code or pickle is loaded.

Explicit task selection on the optical/CDVQA pages avoids lexical routing ambiguity;
general orchestration and raster tools remain. `optical.py` validates metadata-mapped
RGB, rejects radar/conflicts/invalid samples, and records bounded visualization transforms.
Previews use RGB only when identified. Model outputs are shown as raw uncalibrated text,
with checkpoint/device/duration and persisted signed provenance. No generated area,
location, season or count is treated as independently measured evidence.

One worker per user, CPU float32, 3 GiB cooperative memory budget and 300-second timeout.
Separate per-job loads prevent adapter switching races and retain process termination;
no warm daemon or hard OS sandbox was introduced. Original CPU/GPU engineering limits
and scientific claims are documented in [TWO_MODEL_VERIFICATION.md](TWO_MODEL_VERIFICATION.md).

The manually relocated normal operator store required a narrow empty-store repair:
verified old-root HMAC, configuration-only/no-data checks, backup, unchanged store ID/key,
then new-root binding. This does not weaken normal marker validation or support populated
store migration. Credentials were compared before/after and remained unchanged.
# Local export serving and diagnostics — 2026-11-20

The shared FastAPI/Next static-export architecture is retained. `web_static.ExportedFrontend`
adds an inventory-derived mapping from Next's dotted Flight segment request filenames to
Windows-exported nested segment files. Unknown paths still fail; no generic HTML fallback
or blanket prefetch disablement. Flight responses use text/x-component; the existing logo
serves the favicon request. API routes retain precedence and existing local security headers.
Raster inspection workers preserve specific structured validation codes; API diagnostics
map known codes to fixed path-free explanations. Upload XHR and fetch display those
explanations, while existing CSRF, ownership, byte limits and NoData policies remain intact.
Offline CDVQA ZIP evaluation is an operator harness, not a PNG upload-policy bypass.
Evidence and exact operational limits: APPLICATION_VERIFICATION_20261120.md.


## Focused analysis UX continuation — 2026-11-27

The five analysis pages now use a shared focused client with per-module slot contracts,
exact model-ID plan checks, auto previews, guarded plan/submit/run execution and recovery
of the same plan after a lost response. Existing FastAPI orchestration, workers and model
approval remain authoritative. Central image management uses owner-scoped DELETE with
signed intent/final audit records, a per-image lock and SQLite admission guards. Referenced
inputs are protected; incomplete cleanup is retryable and blocks selection/inference.
See ANALYSIS_UX_VERIFICATION_20261127.md for boundaries and fresh evidence.


## Final UX verification — 2026-12-06

Duplicate durable-job execution now waits for the same owner for a finite worker-budget
plus control-lock interval, then authenticates/reuses its completed result. This fixes a
reproduced short-lock BUSY failure without new attempts, lock stealing or longer worker
deadlines. Control-lock waits and resource/isolation limits remain unchanged. Final scoped
UX checks: 484 Python passes, 95 responsive route checks, all five module workflows and
six successful real-model browser/launcher jobs. Full evidence: ANALYSIS_UX_VERIFICATION_20261127.md.


## Model audit continuation — 2026-12-07

The existing serving architecture and checkpoint contracts are unchanged. The offline CDVQA evaluator now separates temporal references from identical-image and unscored reversed-order controls and records confusion/latency metrics. See [complete model audit](COMPLETE_MODEL_AUDIT_AND_VERIFICATION.md). Raw model behavior remains separate from application validation; no identity-based answer replacement or learned-accuracy fix is claimed.


### Phase O — binary optical change

Explicit change_detection plans omit the question. Change VQA still requires one. The existing signed registry and isolated job worker select the reviewed CD-V1 implementation in backend/app/ai/change.py. Ordered images pass ownership, metadata, digest and alignment checks. The worker validates both the model and outputs. The parent checks hashes, reads the GeoTIFF and PNGs and verifies counts before publishing the signed manifest. Owner-scoped artifacts 0, 1 and 2 respectively serve the GeoTIFF, binary PNG and overlay PNG. The Next.js change-result component is shared by the analysis page and persisted result detail. The app runs on CPU. See [verification](CD_V1_INTEGRATION_VERIFICATION.md).

### Phase P private worker path

The explicit sar_interpretation task passes through Query, owner lookup, Sentinel-1 contract validation, matching approved registered exports, pinned plans, signed job state, isolated worker and normal evidence, report and history endpoints. Resolution omits incompatible artifacts before expensive hashing. The public candidate listing still checks every registration. Worker validation verifies staged bytes, raster metadata and managed model files before load and after execution. No model paths, device names or executable hooks accepted from job callers. SAR inference uses calibrated arrays directly, independent of the preview. CD-V1 uses bounded windows on the input grid. Fusion remains disabled.

Operator-selected device is process-wide. Existing immutable CPU cards stay pinned. Only the reviewed three adapter types can use the exact 2.9.1+cu126 substitution for 2.9.1+cpu. CUDA requires an available device and a single job slot. A worker owns one model for one job, moves weights and inputs together and releases them on exit. Device and timings in prediction provenance reflect runtime rather than card defaults. Peak allocated CUDA bytes exclude non-PyTorch use. No hard GPU quota or automatic CPU retry. Use one local server at a time.

### Experimental Fusion V1 — 2026-12-13

```text
Next.js /analysis/fusion/ (ordered encoded patches + question)
  ↓ authenticated same-origin FastAPI
Owned staged TIFF manifests and previews
  ↓ explicit optical_sar plan and operator-approved registry card
Signed analysis / durable job / monitored raster subprocess
  ↓ exact grids or confirmed plain alignment, valid pixels, encoded RGB + pseudo-RGB
Attempt-local bounded JSON → parent inference lock
  ↓ private stdin/stdout, no executable or file path in user input
Isolated Fusion Python process → pinned FusionV1 → two images / 128 tokens
  ↓ raw generation + device, task, timing, release and input hashes
Validated prediction → signed outcome → history / report / Next.js
```

The application process serializes neural inference, reuses the dedicated engine across Fusion questions and stops it before running another specialist. The normal per-store worker lease stays active. This is a single-launcher design, not a cross-host GPU scheduler. A failed exchange, cancellation or deadline terminates the dedicated process. Normal shutdown uses an exit handler; parent pipe EOF ends idle service. Verification occurs at export and cold worker initialization. The signed registry stores an adapter copy and the manifest binding the external release; the interpreter remains trusted operator infrastructure. See [Fusion report](FUSION_V1_FINAL_INTEGRATION_REPORT.md).
