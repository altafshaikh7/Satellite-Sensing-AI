# ISRO requirements and traceability

Audit date: 2026-11-12; completion review: 2026-11-13 (Asia/Calcutta). Project: SatQuery AI; PS 26167; ISRO — Department of Space; Software; Space Technology.

## Authority and scope

The 18 requirements below transcribe the mandatory scope supplied by the user. An independently retrievable official PS document was not located during this audit (search for `site.sih.gov.in "26167"` returned no results). Consequently, this is the project acceptance baseline, not a claim that the official wording was independently authenticated. Obtain the authoritative PS page/PDF and reconcile differences before final competition acceptance. Phase 1B implementation and evidence are recorded below; model requirements remain unimplemented.

## Traceability matrix

The acceptance column describes the full target. Current Phase 1B evidence is linked in the evidence section below; partially addressed requirements remain IN_PROGRESS.

| ID | Mandatory requirement | Technical implementation plan | Acceptance test | Expected source-code modules (proposed) | Required dataset/model | Status |
|---|---|---|---|---|---|---|
| R01 | Single optical/multispectral or SAR image support | Modality-specific loaders, band adapters, and specialists | Optical, multispectral, and SAR fixtures each complete inference; incompatible models reject inputs | services/api/ingestion/modalities.py; ml/registry.py | Optical/multispectral/SAR fixtures; matched modality encoders | IN_PROGRESS |
| R02 | GeoTIFF/TIFF input processing | Rasterio/GDAL windowed reader retaining CRS, affine transform, nodata and bands; plain TIFF requires sidecar where needed | Known-pixel/coordinate round trips; large tiled, malformed, and ungeoreferenced cases | services/api/ingestion/raster.py; tests/geospatial/ | Small GeoTIFF/TIFF fixtures with known coordinates; Rasterio/GDAL | VERIFIED |
| R03 | PNG/JPEG only for approved benchmark inputs | Benchmark allowlist with provenance and content hashes, separate from user GeoTIFF ingestion | Approved fixture accepted; arbitrary PNG/JPEG and spoofed provenance rejected | services/api/ingestion/benchmark_policy.py; configs/benchmarks/ | Approved VRSBench/RSVQA/CDVQA manifests and hashes | VERIFIED |
| R04 | Mandatory single-image VQA | Question encoder plus image-conditioned answer model trained on RS data | Held-out RSVQA/VRSBench accuracy by category; shuffled-image and question-only controls | ml/tasks/vqa.py; ml/training/vqa.py; evaluation/vqa.py | RSVQA/VRSBench/BigEarthNet.txt; RS encoder plus trained question/fusion head | IN_PROGRESS |
| R05 | Additional captioning or text-guided grounding | Prioritize grounding head with pixel boxes and geospatial conversion; captioning is additional candidate | VRSBench grounding IoU/accuracy and coordinate checks; caption metrics if enabled | ml/tasks/grounding.py; services/api/evidence/coordinates.py | VRSBench/BigEarthNet.txt boxes; trained grounding head | IN_PROGRESS |
| R06 | Bi-temporal change description or change VQA | Shared temporal encoders, feature differences and question fusion | CDVQA held-out VQA, unchanged/reversed-date controls and pair validation | ml/tasks/change_vqa.py; evaluation/change.py | CDVQA plus separately verified paired imagery; temporal encoder/head | IN_PROGRESS |
| R07 | Co-registered optical–SAR joint analysis using both modalities | Separate S1/S2 encoders and learned fusion with modality masks | Joint vs single-modality baselines and ablations; reject misregistration | ml/tasks/joint_vqa.py; ml/encoders/fusion.py | Co-registered BigEarthNet S1/S2 plus text; modality-specific encoders/fusion | IN_PROGRESS |
| R08 | Genuine RS adaptation/fine-tuning using BigEarthNet.txt or suitable open training data | Train adapters/heads on versioned RS splits; save real checkpoints | Training logs, changed weights, dataset manifest and held-out pre/post metrics | ml/training/; configs/training/; evaluation/adaptation.py | Versioned RS training splits; base weights and actual adapted checkpoints | IN_PROGRESS |
| R09 | Automatic query classification and specialist selection | Task classifier plus capability-aware registry and explicit abstention | Routing confusion matrix and end-to-end dispatch tests including ambiguous queries | ml/routing/classifier.py; ml/registry.py; evaluation/routing.py | Labeled task/query set; trained classifier and capability registry | IN_PROGRESS |
| R10 | Metadata, modality, pair compatibility validation | Validate sensor/bands, units, CRS/grid, overlap, time, registration and quality | Invalid CRS/band/polarization/date/overlap cases rejected with reasons | services/api/contracts/metadata.py; services/api/validation/pairs.py | Known-valid and invalid sensor/grid/date/polarization fixtures; no AI required | IN_PROGRESS |
| R11 | Evidence-grounded responses and spatial outputs | Evidence references to tiles/boxes/masks; GeoJSON and overlays linked to answers | Spatial correctness and evidence faithfulness checks; unsupported claims abstain | services/api/evidence/; ml/tasks/grounding.py | Ground-truth boxes/masks; task-specific trained evidence outputs | IN_PROGRESS |
| R12 | Confidence/uncertainty | Held-out calibration, OOD checks, task-specific scores and abstention | Reliability plots, ECE/Brier and risk/coverage; no invented probability from prose | ml/uncertainty/calibration.py; evaluation/calibration.py | Held-out validation/OOD sets; each task checkpoint and calibration artifact | IN_PROGRESS |
| R13 | Auditable execution summaries | Structured execution manifest and artifact hashes | Complete/replayable trace for success, failure and unavailable-model cases | services/api/audit/manifest.py; tests/audit/ | Successful/failed execution fixtures and model/config hashes | IN_PROGRESS |
| R14 | Interactive GUI/web app | Next.js upload, question, pair selection, map/evidence and job status views | Browser upload-to-result and error/accessibility tests | apps/web/; tests/browser/ | Small authorized fixtures; actual backend/model for final end-to-end acceptance | IN_PROGRESS |
| R15 | Downloadable analysis reports | JSON plus PDF report generated from persisted execution artifacts | Download integrity, provenance, uncertainty and coordinate inclusion tests | services/api/reports/; tests/reports/ | Persisted execution/evidence artifacts; deterministic report rendering | IN_PROGRESS |
| R16 | Testing on VRSBench, RSVQA, CDVQA and applicable public sets | Dataset-specific adapters and reproducible offline evaluation | Pinned manifests, official splits, scripts, category metrics and limitations | evaluation/datasets/; evaluation/run.py; configs/evaluation/ | VRSBench, RSVQA, CDVQA and justified public sets; pinned checkpoints | IN_PROGRESS |
| R17 | Prepare for unseen SAC/ISRO Cartosat-2S optical and RISAT SAR pairs | Sensor schema, calibration adapters, resolution/domain checks and held-out evaluation protocol | Authorized unseen pair tests, shift analysis and registration checks; samples unavailable | configs/sensors/; services/api/ingestion/isro.py; evaluation/unseen_sensors.py | Authorized Cartosat-2S/RISAT specs and unseen pairs; validated sensor adapters | NOT_STARTED |
| R18 | Reproducible source/model setup/evaluation/demos | Version control, locks, configuration, manifests, setup and demo instructions | Fresh-environment setup and repeatable seeded evaluation/demo | scripts/; configs/; evaluation/; docs/setup/; docs/demos/ | Pinned dependency/model/data manifests; fresh test environment | IN_PROGRESS |

## Acceptance boundaries and gaps

AI and full-system acceptance gaps remain open; R02/R03 have Phase 1B processing-policy evidence. GeoTIFF decoding alone does not prove R01/R04/R07. Land-cover classifiers do not answer arbitrary questions. A generic VLM is not RS fine-tuning. Saliency is not automatically faithful spatial evidence. Sentinel results do not verify Cartosat/RISAT performance. Joint S1/S2 data are not automatically a bi-temporal change dataset. Metadata-derived answers must identify their metadata source rather than imply visual inference.

Source gaps: authoritative PS wording; unseen ISRO sensor/product specifications, access terms and samples; CDVQA imagery; final licenses and evaluation protocols. Resolve them without dropping the corresponding requirements.

## Completion review — 2026-11-13

All 18 user-supplied mandatory requirements have an ID, implementation plan, proposed module path, acceptance test, dataset/model dependency and NOT_STARTED status. Module paths are future locations, not existing code. Independent completeness against an official PS document remains unverified until that document is obtained.

## Phase 1B implementation evidence — 2026-11-13

Current source placement is backend/app/geospatial and backend/app/schemas, superseding the proposed services/api paths for raster functionality. Verification command: `.venv/Scripts/python.exe -m pytest -q tests/test_geospatial.py tests/test_environment.py`: **68 passed, 0 failed** (57 new processing tests plus 11 Phase 1A tests). [Geospatial test source](../tests/test_geospatial.py); [limitations and operations](GEOSPATIAL_PROCESSING.md).

| ID | Actual implementation and evidence | Remaining scope |
|---|---|---|
| R01 | [reader](../backend/app/geospatial/raster_reader.py), test_modalities_and_native_samples: optical/pan/multispectral/SAR-declared decoding | Specialist inference, actual sensor product validation |
| R02 | [validation](../backend/app/geospatial/validation.py), [metadata](../backend/app/geospatial/metadata.py), [reader](../backend/app/geospatial/raster_reader.py); test_metadata, test_window_selected_bands, test_sparse_large_raster_small_window, test_nodata, test_internal_mask, corrupt-input tests | VERIFIED for bounded affine TIFF/GeoTIFF processing; GCP/RPC and external-sidecar adapters remain outside supported scope |
| R03 | [BenchmarkRegistry and admission](../backend/app/geospatial/validation.py); test_benchmark_allowlist[PNG/JPEG] verifies content hashing and ordinary-upload rejection | Policy VERIFIED; actual dataset enrollment remains future work |
| R06 | [pair validator](../backend/app/geospatial/pair_validator.py); temporal dates, bands, timezone, declared-date tests | Change model, analysis and CDVQA imagery/evaluation |
| R07 | [pair validator](../backend/app/geospatial/pair_validator.py); test_joint_aligned, misaligned/different-CRS/non-overlap/rotated tests | Image-content co-registration, optical–SAR model fusion and ablations |
| R10 | [schemas](../backend/app/schemas/raster.py), [validation](../backend/app/geospatial/validation.py), [band selection](../backend/app/geospatial/band_utils.py); metadata conflicts, missing fields and pair tests | Sensor-specific units/calibration/product checks, empirical registration tolerances |
| R18 | Existing setup/lock plus runnable Phase 1B tests and processing documentation | Complete model/data/evaluation/demo reproduction |

The earlier Phase 0 review is historical. R04/R05/R08/R09/R11/R12/R13/R14/R15/R16/R17 remain NOT_STARTED. No model requirement is marked complete.

## Phase 1C traceability — 2026-11-13

No additional full ISRO requirement is marked complete. R02/R03 retain their scoped VERIFIED status; R01/R06/R07/R10/R18 remain IN_PROGRESS. Model-related rows remain uncompleted. Source: [alignment contracts](../backend/app/schemas/alignment.py), [sensor adapters](../backend/app/geospatial/sensor_adapters.py), [reprojection](../backend/app/geospatial/reprojection.py), [pair alignment](../backend/app/geospatial/alignment.py). Evidence: [51 new tests](../tests/test_alignment.py), combined **119 passed, 0 failed**, including the previous 68.

| Requirement | Verified Phase 1C contribution | Remaining acceptance gap |
|---|---|---|
| R01/R10 | Sentinel-1/2 and generic metadata adapters preserve evidence, unknowns and conflicts; adapter/provenance/fallback tests | Real vendor product ingestion, trusted metadata authentication and sensor validation |
| R02/R10 | GDAL warps to explicit CRS/affine/dimensions with limits, band/nodata retention and read-back grid checks; analytic coordinate/resampling/unsafe-target tests | Complex/GCP/RPC processing and production worker isolation |
| R06 | Deterministic temporal-pair intersection grid alignment using existing temporal eligibility checks; aligned/partial/different-resolution/rotated/different-CRS tests | Change inference, CDVQA evaluation and image-content registration |
| R07 | Optical–SAR grids aligned and masks measured; joint-pair test | Scientific cross-modal compatibility, SAR calibration, actual co-registration and model fusion |
| R10 | Measured coverage, source/target geometry and explicit registration status in quality report; nodata/report tests | Empirical sensor accuracy and registration acceptance thresholds |
| R18 | Versioned source layout, reproducible synthetic fixtures, commands and [alignment guide](GEOSPATIAL_ALIGNMENT.md) | Complete data/model/evaluation/demo reproduction |

The quality report is a geospatial operation record, not completed R13 system-wide execution auditing or R15 downloadable analysis reporting. Cartosat-2S/RISAT support is an extensible interface only; R17 remains NOT_STARTED pending verified specifications and authorized products.


## Phase 1D traceability — 2026-11-13

Source: [pipeline contracts](../backend/app/schemas/pipeline.py), [storage](../backend/app/pipeline/storage.py), [jobs](../backend/app/pipeline/jobs.py), [worker monitor](../backend/app/pipeline/runner.py), [fixed worker](../backend/app/pipeline/worker.py). Evidence: [pipeline tests](../tests/test_pipeline.py), [security and operational limits](INPUT_PIPELINE.md). Final executed counts are in PROJECT_PROGRESS.md.

| ID | Phase 1D contribution | Status and remaining acceptance |
|---|---|---|
| R02/R03 | Immutable snapshots reuse real TIFF validation and hash-allowlisted PNG/JPEG admission; corrupt/oversize/benchmark tests | Retain previous scoped VERIFIED; full product coverage is not claimed |
| R10 | Signed metadata manifests separate observations, application trust, user claims and unknowns; source/content integrity verified before processing | IN_PROGRESS; vendor authentication, calibration and real registration criteria remain |
| R13 | Versioned input/output manifests, hashes, parameters, software, timestamps and structured real failure/timeout records | IN_PROGRESS (previously NOT_STARTED); system-wide model/routing/evidence audit remains unimplemented |
| R18 | Deterministic fixtures, fixed process entry point, reproducible parameters, software versions, signed result integrity and documented commands | IN_PROGRESS; full data/model/evaluation/demo replay remains |

All R01–R18 remain individually tracked above. R01/R06/R07 retain IN_PROGRESS; R04/R05/R08/R09/R11/R12/R14/R15/R16/R17 remain NOT_STARTED. Input/output manifests are internal operation records, not downloadable final AI analysis reports. No HTTP upload security, scientific sensor origin, inference or hard OS sandbox is marked complete.


Phase 1D final evidence: **50 pipeline tests + all previous 119 = 169 passed,
0 failed, 0 skipped**. The full command, host/sandbox distinction and signing-key
limitations are recorded in PROJECT_PROGRESS.md and INPUT_PIPELINE.md. R13's
IN_PROGRESS status is also reflected in the permanent progress checklist.


## Phase 1E traceability — 2026-11-13

No R01–R18 status is promoted to VERIFIED by operational infrastructure. Sources:
[operational schemas](../backend/app/schemas/operations.py),
[authenticated state](../backend/app/pipeline/state.py),
[locks](../backend/app/pipeline/locks.py),
[lifecycle](../backend/app/pipeline/lifecycle.py),
[deployment observations](../backend/app/pipeline/security.py).
Evidence: [operational tests](../tests/test_operations.py), independent process
helper and full regression commands/results recorded in PROJECT_PROGRESS.md.

| ID | Phase 1E contribution | Remaining acceptance |
|---|---|---|
| R02/R03 | Existing raster and benchmark admission paths integrated with coordinated staging/jobs | Retain previously scoped VERIFIED; operational tests do not extend sensor/data coverage |
| R10 | Signed state/manifests, consistent attempt references, explicit integrity failures and deployment trust boundaries | IN_PROGRESS; real sensor/product/registration validation still required |
| R13 | Durable lifecycle, recovery decisions, attempts, authenticated publication references and retention audit records | IN_PROGRESS; full model/routing/evidence execution audit remains future |
| R18 | Versioned local state, reproducible retry/coordination behavior, operational configuration and independent-process tests | IN_PROGRESS; complete model/data/evaluation/demo reproduction remains future |

R01/R06/R07 remain IN_PROGRESS. R04/R05/R08/R09/R11/R12/R14/R15/R16/R17 remain
NOT_STARTED. All 18 requirements remain individually listed in the primary matrix.
No AI/VLM, multimodal reasoning, agent orchestration, ISRO evaluation or public-service
security requirement is completed by these infrastructure tests.


Final Phase 1E evidence: **40 new tests + 169 prior regressions = 209 passed,
0 failed, 0 skipped**; dependency check passed. These verify the infrastructure
contributions above only. All primary requirement statuses remain unchanged from
Phase 1D; no public-deployment or AI acceptance is inferred.

## Phase 2A traceability — 2026-11-13

Implemented sources: [model contracts](../backend/app/schemas/models.py),
[registry/resolver](../backend/app/ai/registry.py),
[preprocessing](../backend/app/ai/preprocessing.py),
[result validation](../backend/app/ai/results.py),
[adapter boundary](../backend/app/ai/runtime.py), and existing durable pipeline modules.
Evidence: [software tests](../tests/test_models.py); commands/counts are preserved in
PROJECT_PROGRESS.md. [Handoff and limitations](MODEL_INTEGRATION.md).

| IDs | Implemented contribution | Remaining acceptance |
|---|---|---|
| R01 | Explicit single optical/RGB, multispectral and SAR input contracts and real array preparation | Actual modality-specific inference and sensor evaluation; IN_PROGRESS |
| R02/R03 | Existing raster/benchmark admission reused unchanged | Retain prior scoped VERIFIED; no new dataset/sensor acceptance |
| R04 | VQA/binary/MCQ request, result and versioned inference-job contracts | Moves to IN_PROGRESS; no trained VQA adapter or held-out accuracy |
| R05 | Caption context separation and bounded grounding geometry contracts | Moves to IN_PROGRESS; real caption/grounding inference and evaluation absent |
| R06 | Ordered temporal pair validation and change result/mask contracts | IN_PROGRESS; no production mask writer/verifier or change model/evaluation |
| R07 | Optical plus SAR contracts require both compatible input references | IN_PROGRESS; no fusion inference, ablations or scientific registration proof |
| R08 | Export provenance fields and handoff only | NOT_STARTED locally; user-reported Kaggle preparation is not verified adaptation |
| R09 | Deterministic registered-capability compatibility and availability resolver | Moves to IN_PROGRESS; query classification/agent orchestration absent |
| R10 | Bands, units, channels, dimensions, geometry and pairs validated before adapter boundary | IN_PROGRESS; vendor authenticity/calibration/real sensor criteria remain |
| R11 | Evidence references, bounds, affine spatial outputs and input/model hashes validated | Moves to IN_PROGRESS; semantic faithfulness and actual model evidence not verified |
| R12 | Unavailable/raw/normalized/calibrated score distinction and calibration review gate | Moves to IN_PROGRESS; no calibrated model, reliability/OOD evaluation |
| R13 | Pinned model/preprocessing versions, real failures, signed inference manifests | IN_PROGRESS; successful real-model execution audit remains pending |
| R14/R15 | No GUI or downloadable analysis report implemented | NOT_STARTED |
| R16/R17 | No benchmark runs or unseen ISRO samples processed | NOT_STARTED |
| R18 | Reproducible contracts/tests and model handoff | IN_PROGRESS; full model/data/evaluation/demo reproduction pending |

All 18 requirements remain individually tracked. No additional requirement becomes
VERIFIED. The earlier NOT_STARTED summaries describe earlier phases; the primary
matrix above reflects the Phase 2A contract contributions. Contract tests are not
satellite prediction, adaptation, accuracy, calibration or evaluation evidence.

Final Phase 2A evidence: **63 new tests + all previous 209 = 272 passed, 0 failed,
0 skipped**; pip check successful. The Windows host run executed the real reparse
test that sandbox permissions prevented. No scientific benchmark metrics were produced.

## Master end-to-end directive — 2026-11-13

Sources: [local API](../backend/app/api.py), [orchestration](../backend/app/service.py),
[artifact importer](../backend/app/ai/importer.py), [NDVI](../backend/app/geospatial/indices.py),
[previews](../backend/app/geospatial/preview.py), [evaluation helpers](../backend/app/evaluation.py),
[Next.js workspace](../apps/web/app/page.tsx), [application tests](../tests/test_application.py),
[browser smoke](../apps/web/browser-smoke.mjs). Run commands/limitations:
[LOCAL_APPLICATION.md](LOCAL_APPLICATION.md). Final results: PROJECT_PROGRESS.md.

| IDs | Contribution | Status / acceptance still required |
|---|---|---|
| R01 | Owned raster uploads, modality validation, first-band visualization, strict NDVI summary | IN_PROGRESS; real specialists absent |
| R02/R03 | Existing TIFF/benchmark policies preserved; HTTP TIFF-only upload | Prior scoped VERIFIED retained; no new benchmark enrollment |
| R04/R05 | Query routes and UI explicitly refuse unavailable VQA/caption/grounding | IN_PROGRESS; real inference/evaluation absent |
| R06/R07 | Temporal/joint plan validation and ordered pair viewer | IN_PROGRESS; learned change/fusion and scientific registration absent |
| R08 | Safe export importer and handoff; user-reported Kaggle experiments recorded as unverified | NOT_STARTED locally; actual export/training evidence required |
| R09 | Bounded deterministic query classification, dependency order, model resolver and signed plan traces | IN_PROGRESS; limited lexical coverage, no full query-classifier evaluation |
| R10 | Authenticated input ownership, scientific pair checks and reflectance gate | IN_PROGRESS; real vendor calibration/authentication still required |
| R11/R12 | Existing evidence/confidence validation preserved; UI reports unavailable models | IN_PROGRESS; actual faithful predictions/calibrated uncertainty absent |
| R13 | Plan -> durable job -> result -> trace/report connected | IN_PROGRESS; real model trace/evaluation remains |
| R14 | Responsive connected Next.js workspace; actual browser workflow and mobile checks | IN_PROGRESS (from NOT_STARTED); full model-dependent upload-to-answer flow absent |
| R15 | Authorized downloadable JSON from verified persisted operation records | IN_PROGRESS (from NOT_STARTED); completed AI/PDF report and uncertainty evidence absent |
| R16 | Exact-match VQA/per-task/invalid rate, segmentation, box IoU and group-separation helpers | IN_PROGRESS (from NOT_STARTED); no official benchmark adapters/runs |
| R17 | No unseen Cartosat/RISAT specifications or samples acquired | NOT_STARTED |
| R18 | Pinned frontend lockfile, local launch/import/recovery commands, API/browser tests | IN_PROGRESS; full real-model evaluation/demo reproduction absent |

No additional full requirement is marked VERIFIED. Original full acceptance criteria
in the primary matrix remain unchanged. Preview, NDVI and software fixture metrics
are never presented as learned predictions or official ISRO results.

## Continuation review — 2026-11-14

Original R01-R18 acceptance criteria above are unchanged. Current source paths below
supplement the historical proposed module paths. No additional full requirement is VERIFIED.

| IDs | Actual contribution / verification boundary | Status |
|---|---|---|
| R01 | geospatial/statistics.py and indices.py: real raster statistics/NDWI; complex-sample rejection; no learned modality specialist | IN_PROGRESS |
| R02/R03 | Existing bounded TIFF and benchmark allowlist behavior retained under full regression | VERIFIED (prior scoped acceptance only) |
| R04/R05 | ai/smolvlm.py candidate, ai/handoff.py, runtime/registry approval gates; software guard/parsing tests only, no weights/load/generation | IN_PROGRESS |
| R06/R07 | Existing paired validation/alignment and refusal preserved; no invented Siamese, SAR or fusion forward graph | IN_PROGRESS |
| R08 | Recovered checkpoint/training claims remain external until source/license/hash/training evidence is actually provisioned | NOT_STARTED locally |
| R09 | service.py routes statistics/NDWI and explicit raster plans; unavailable specialists still abstain | IN_PROGRESS |
| R10 | Complex samples explicitly rejected where real arithmetic is required; calibration and pair gates preserved | IN_PROGRESS |
| R11/R12 | api.py signed-result/hash-verified owned TIFF downloads; no new learned spatial evidence or calibrated probabilities | IN_PROGRESS |
| R13 | pipeline lifecycle/storage/runner: signed active cancellation, atomic queued cancellation, cleanup and bounded retry; actual child failure tests | IN_PROGRESS |
| R14 | page.tsx cancellation/retry/tools/downloads and overlapping-request busy state; real browser smoke covers raster workflow | IN_PROGRESS |
| R15 | Existing verified JSON report plus authorized raster artifacts; portable signed/PDF AI report still absent | IN_PROGRESS |
| R16 | benchmark.py manifest CLI checks split/group/hash separation, answer validity and provenance; software fixtures only, official dataset adapters/runs missing | IN_PROGRESS |
| R17 | No authorized unseen Cartosat/RISAT samples or product-specific validation acquired | NOT_STARTED |
| R18 | Preserved locked local setup, continuation tests and handoff specification; no fresh real-model reproduction | IN_PROGRESS |

Evidence: tests/test_continuation.py; apps/web/browser-smoke.mjs; exact commands,
failures/fixes and final test/build counts in PROJECT_PROGRESS.md dated 2026-11-14.
Software fixture metrics are not scientific benchmark results. Generic normalized
manifest scoring does not certify CDVQA ingestion, temporal inference or official scoring.

Final software verification (2026-11-14): 315 passed, 0 failed/skipped; Next production build, TypeScript and real browser smoke passed. Actual model loading/generation and scientific benchmark evaluation remain unverified. Exact commands and limitations: PROJECT_PROGRESS.md.

## Multi-page master directive — 2026-11-14

Original R01-R18 definitions and acceptance criteria are unchanged. All prior scoped
statuses remain; no scientific requirement is promoted based on new pages/tests.

| Requirement | Status | New evidence / remaining acceptance |
|---|---|---|
| R01 | IN_PROGRESS | Dedicated optical/SAR/multispectral routes and metadata; specialist inference absent |
| R02 | VERIFIED | Prior bounded TIFF scope retained; authorized source download byte-integrity tested |
| R03 | VERIFIED | Prior benchmark allowlist retained; HTTP TIFF-only upload preserved |
| R04 | IN_PROGRESS | Optical query, binary/MCQ controls and model availability connected; no real weights/inference |
| R05 | IN_PROGRESS | Caption/grounding routing and refusal preserved; no real model/spatial output evaluation |
| R06 | IN_PROGRESS | Temporal routes, pair validation and synchronized zoom; no model masks or CDVQA answers |
| R07 | IN_PROGRESS | Fusion route validates ordered modalities via existing pair validator; no fusion checkpoint |
| R08 | NOT_STARTED | Optional exact-version artifact quarantine added; external training metrics not reproduced |
| R09 | IN_PROGRESS | Shared query-plan-execute workflow retains bounded router and explicit model refusal |
| R10 | IN_PROGRESS | Authenticated pair-validation endpoint, metadata renderer and guarded index controls |
| R11 | IN_PROGRESS | Actual statistics/indices, hash-verified exports and provenance views; learned evidence missing |
| R12 | IN_PROGRESS | No invented confidence; calibrated uncertainty and real risk/coverage evaluation missing |
| R13 | IN_PROGRESS | Owned paginated durable history and result reopening across navigation; real-model audit absent |
| R14 | IN_PROGRESS | 19 exported routes and browser-tested local raster workflows; model-dependent end-to-end acceptance still missing |
| R15 | IN_PROGRESS | Reports archive, JSON and source/output TIFF downloads; PDF and completed AI reports missing |
| R16 | IN_PROGRESS | Authenticated recomputation of supplied-prediction metrics, hashes and explicit provenance; official dataset inference absent |
| R17 | NOT_STARTED | No authorized unseen ISRO sensor products or actual pair evaluation |
| R18 | IN_PROGRESS | Same local launch, shared components, expanded tests and provisioning boundaries documented; fresh-machine/scientific reproduction pending |

Evidence: tests/test_multipage.py, tests/test_provisioning.py, expanded browser-smoke.mjs,
FRONTEND_ARCHITECTURE.md and the final dated PROJECT_PROGRESS.md commands/results.

Final master-increment verification (2026-11-14): 332 Python tests passed, 0 failed/skipped; Next production build and TypeScript passed; real browser suite passed with zero page errors and 19 routes at five widths. Scientific AI execution and remote Kaggle acquisition remain unverified. Exact evidence: PROJECT_PROGRESS.md.

## Reference interface/local launch evidence — 2026-11-15

R01–R18 original acceptance criteria and matrix statuses remain unchanged. This increment
adds software evidence for R02 (validated TIFF admission/display names), R10 (unchanged
metadata validation), R13 (owned actual history), R14 (reference UI and opt-in secure
local launch) and R18 (reproducible launch/security checks). R02 retains its prior scoped VERIFIED status; R10/R13/R14/R18 stay IN_PROGRESS;
local API tests do not establish scientific completion. R15 remains JSON/source/output
TIFF only; no PDF claim. R16 remains supplied-prediction scoring, not benchmark inference.
R17 remains NOT_STARTED. Genuine model adaptation, VQA, SAR understanding, co-registered
fusion, temporal inference, grounding and calibrated uncertainty are not promoted.
All prior 332 tests were rerun before edits. New security, filename and actual-launch
browser evidence and final regression totals are recorded in PROJECT_PROGRESS.md.

Final 2026-11-15 verification: 349 Python tests passed, 0 failed/skipped; 19-route
browser checks at five widths passed with zero page errors; actual CLI launch passed.
These checks do not change scientific requirement statuses. See PROJECT_PROGRESS.md.

## AI training directive evidence map — 2026-11-15

Original requirement wording and acceptance criteria above remain unchanged. No actual
training/inference/independent evaluation artifact is available for any new row below.
Frontend routes remain the same 19-route application. Software fixtures are not model
acceptance. Training workflow details: TRAINING_WORKFLOWS.md; actual commands/counts:
PROJECT_PROGRESS.md.

| ID | Status retained | Increment evidence and remaining acceptance |
|---|---|---|
| R01 | IN_PROGRESS | Explicit training preprocessing contract; no trained optical/SAR/multispectral specialist execution |
| R02 | VERIFIED | Prior scoped TIFF processing acceptance retained; training audit adds bounded TIFF/hash/band checks |
| R03 | VERIFIED | Existing approved-benchmark policy unchanged; new trainer accepts curated TIFF only |
| R04 | IN_PROGRESS | Optical LoRA answer-only training code; no GPU run/checkpoint/held-out VQA execution |
| R05 | IN_PROGRESS | Caption objective/prediction contract; no executed captions, established caption metric or grounding |
| R06 | IN_PROGRESS | Ordered paired optical training branch and grid checks; no trained CDVQA/local temporal adapter |
| R07 | IN_PROGRESS | Existing paired application validation retained; no fusion training, paired inference or ablations |
| R08 | NOT_STARTED | Reusable training code exists; actual RS adaptation execution/weight-change proof absent |
| R09 | IN_PROGRESS | Existing bounded capability router unchanged; no newly executable specialist |
| R10 | IN_PROGRESS | Dataset hash/split/grid/band audits with synthetic tests; sensor-product scientific validation remains |
| R11 | IN_PROGRESS | Existing deterministic raster evidence retained; learned spatial output absent |
| R12 | IN_PROGRESS | No confidence invented; calibration/OOD experiments absent |
| R13 | IN_PROGRESS | Experiment hashes/log/export code and private Kaggle receipts; actual training trace absent |
| R14 | IN_PROGRESS | Approved frontend unchanged; real model-output browser acceptance still blocked |
| R15 | IN_PROGRESS | Existing JSON/TIFF reports retained; no new trained-model report/PDF |
| R16 | IN_PROGRESS | Split leakage audit and generated-prediction scoring code; official independent inference absent |
| R17 | NOT_STARTED | No authorized unseen Cartosat-2S/RISAT execution |
| R18 | IN_PROGRESS | Isolated CLI lock, reusable commands and security tests; GPU/fresh-machine scientific reproduction absent |

Mandatory master-directive A–J acceptance: A VQA, B captioning, C temporal, D fusion,
E real specialist orchestration, F learned visual evidence, G model-containing report,
H unseen compatible GeoTIFF and J scientific reproducibility are BLOCKED by absent
approved models/data/evaluation. I failure safety has passing existing software tests
for malformed/incompatible/missing-model inputs, ownership, cancellation and budgets;
this is scoped software PASS, not proof of actual model OOM/cancellation behavior.


## Two real adapters — 2026-11-19

R01–R18 requirements and exact acceptance tests above are preserved. R08 changes from
NOT_STARTED to IN_PROGRESS because original trained LoRA artifacts, training/evaluation
notebook outputs and real adapted CPU execution are now inspected. This is not a local
training run or independent pre/post adaptation evaluation. No additional full requirement
is VERIFIED. Exact evidence and commands: [TWO_MODEL_VERIFICATION.md](TWO_MODEL_VERIFICATION.md).

| IDs | Actual contribution | Remaining acceptance |
|---|---|---|
| R01, R02, R10 | Bounded metadata-mapped RGB TIFF processing, native dtypes, radar/ambiguity/conflict refusal, unchanged geospatial pair validator | Broader sensor validation, unsupported calibration/product cases |
| R03 | Existing benchmark-only PNG/JPEG admission preserved; smoke scripts are operator tools | Actual approved benchmark subset enrollment/evaluation |
| R04, R05, R08 | Real Optical V4 LoRA executes; inspected source includes binary/caption training; raw answers and failures retained | Held-out RS accuracy, faithfulness, independent caption/grounding acceptance, geographic leakage/pre-post checks |
| R06 | Real CDVQA adapter consumes two tensors; canonical notebook prompt/processor parity; synthetic API and identical-image controls | Genuine paired validation BLOCKED; incorrect positive unchanged-image response unresolved scientifically |
| R07, R17 | Existing SAR/fusion/sensor pages and validation retained, no false readiness | Trained fusion/SAR specialists and unseen ISRO pairs remain unavailable |
| R09 | Explicit task dispatch on optical/CDVQA pages plus existing capability-aware orchestration | Routing evaluation across full mandatory specialist scope |
| R11, R12, R13 | Input/model hashes, actual recipes, raw answers, task/device/timing provenance; unavailable calibrated confidence | Spatial grounding, evidence faithfulness and calibration; generated numbers are not measurements |
| R14, R15 | Existing UI/job/report flow consumes actual predictions; no design rewrite | Genuine valid-pair CDVQA end-to-end evidence and full scientific report scope |
| R16, R18 | Pinned inference environment, original source hashes, repeatable smoke/API/parity/export tools | Independent complete benchmark reproduction, exact historical base revision, representative unseen validation |

### Genuine one-pair and application audit — 2026-11-20

R06/R16: actual CDVQA inference now runs on one complete user-supplied validation pair
with all 16 question references. 15 matches and one false positive; identical-image
controls yield ten false positives each. This resolves the missing-any-genuine-pair
execution blocker, not independent temporal accuracy. R18 gains a corrected distinct-filename
exporter and bounded archive evaluator. R02/R10 retain NoData and modality safeguards;
R14 gains verified exported Flight URL mapping and useful upload errors. Acceptance
criteria are unchanged and no full scientific requirement is promoted to VERIFIED.
Evidence: CDVQA_ONE_PAIR_20261120.md and APPLICATION_VERIFICATION_20261120.md.


## Focused analysis UX continuation — 2026-11-27

R14 gains the consistent five-module upload/question/Analyze/result flow and central
image-management menus; R10 preserves modality, temporal-order, NoData and geospatial
checks. R13/R15 preserve signed traces/report exports while protecting all historical
input references from deletion. R04/R06 retain genuine adapter execution; R07 specialist
availability remains blocked. R01–R18 IDs and exact acceptance criteria above are unchanged.
No additional full scientific requirement is promoted to VERIFIED. Scoped UX/security
verification is recorded in ANALYSIS_UX_VERIFICATION_20261127.md.


## Final UX verification — 2026-12-06

R14 scoped UX/security checks now pass: five consistent analysis modules, secure central
image deletion, 19 preserved routes and 95 responsive checks. R04/R06 real-adapter browser
execution and repeat-question input reuse were reverified; R13 signed audit/history and
R15 downloads remain intact. Full regression is 484 passes. These results do not establish
full scientific acceptance for R04–R12/R16/R17; no R01–R18 acceptance text or full-requirement
status is changed here. Evidence: ANALYSIS_UX_VERIFICATION_20261127.md, final December section.


## Model audit continuation — 2026-12-07

[Complete model audit](COMPLETE_MODEL_AUDIT_AND_VERIFICATION.md) adds fresh exact-checkpoint execution, one-pair temporal/reversed/identical-image controls, and application verification. R01–R18 acceptance criteria and statuses are unchanged. One-scene 15/16 exact match and 10/16 identical-image false positives cannot certify R04/R06/R16; independent optical/CDVQA samples and stronger image conditioning remain required. GPU execution is unavailable in installed CPU-only PyTorch. Unapproved historical segmentation artifacts do not satisfy R07 or constitute the requested trained CD-V1 specialist.


### Phase N evidence — December 12, 2026
R01–R18 acceptance criteria and completion statuses are unchanged. R04/R06 gain recovered and fresh controlled evaluation evidence (CDVQA 222/400; unchanged false positives remain). R08/R16 gain dataset identity/split audits and versioned training preflight support; no new training completion. R10 gains a genuine aligned Sentinel-2 pair and successful authenticated workflow. New user-supplied CD-V1/SAR-V1 artifacts are present but not integrated or approved in Phase N. See SCIENTIFIC_MODEL_IMPROVEMENT.md.


### Phase O evidence, December 2026

R06 and R09–R15 gain private application evidence for routing, alignment, binary spatial predictions, signed history, display and reports. R16 and R18 gain reproducible control runs and hardware comparisons. [Three-model evidence](THREE_MODEL_END_TO_END_VERIFICATION.md) distinguishes actual outputs from supplied evaluation results. No R01–R18 acceptance criterion or status changes. Binary segmentation alone cannot answer temporal questions or establish grounding, calibration, generalization or ISRO sensor readiness.

### Additive Phase P trace, original acceptance criteria unchanged

R01/R02/R09/R10/R13/R14/R15 gain one reviewed Sentinel-1 dual-polarization TIFF route with explicit product checks, ownership, task matching, recorded input and model identity, device and report. R06/R11 gain bounded CD-V1 tiling on an aligned native optical grid with binary mask, overlay and predicted statistics. R04/R05 model text remains fallible. R07 remains pending. R12 still lacks independent calibration. R08/R16/R17 need broader independent evidence, permissions and target-sensor validation. R03 benchmark restrictions remain. R18 private reproduction requires separately approved artifacts. See FOUR_MODEL_END_TO_END_VERIFICATION.md. No requirement is promoted solely from these engineering checks.

### 2026-12-13 — Fusion V1 evidence

R07 IN_PROGRESS: actual joint input execution confirmed for encoded optical and encoded VV/VH patches with ordered image references. The application validates matching grids or requires explicit plain-pair alignment; neither establishes content registration. See [experimental Fusion evidence](FUSION_V1_FINAL_INTEGRATION_REPORT.md). R09/R10/R11/R13/R14/R15/R18 gain private workflow evidence. R12 lacks calibrated confidence. Independent real pair validation, transfer and scientific advantage remain open. No acceptance criteria changed.

### 2026-12-14 — independent final review

See [current R01–R18 findings](FINAL_ISRO_PS_26167_COMPLIANCE_REPORT.md) for separate engineering and scientific decisions against the original acceptance column. Historical phase status is preserved. R07 IN_PROGRESS now includes ten genuine validation-pair browser tests. R09 IN_PROGRESS includes ordered automatic CDVQA and CD dispatch. R16 and R17 BLOCKED for full prescribed and blind sensor evaluations. No acceptance criteria were changed.

## Completion evidence · 14 December 2026

No original acceptance criterion changed. See [completion review](FINAL_PROJECT_COMPLETION_REPORT.md). R09/R10 use metadata-gated paired routing, ordered confirmations, duplicate-content refusal and stricter named Sentinel-2 bands. R11–R13 use a separate assessment and signed input provenance. R14/R15 retain history and report downloads. R16/R17 remain blocked for official claims. R18 includes isolated base verification and a Linux launcher with unverified Linux inference. See tests/test_completion.py and tests/test_status_snapshot.py.

## Follow-up evidence without a change of acceptance criteria

The [current matrix](FINAL_OUTSTANDING_BLOCKER_REPORT.md#traceability-against-unchanged-acceptance-tests) retains all eighteen original test descriptions. R04–R07 and R16 now have more external diagnostic evidence. R09 includes temporal noun and relative-position regressions. R10 checks contradictory unit and band metadata. R11–R12 preserve model outputs alongside limited claim warnings. R13–R15 and R18 include authenticated Linux restart, recovery and report checks. R17 remains BLOCKED. No new full scientific acceptance.

## Frozen-model review · 14 December 2026

The [updated R01–R18 decisions](FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md#r01r18-acceptance) retain every original acceptance test. R01 gains independently measured deterministic spectral tools and R02 has tested grid-preserving exports. R04 and R16 now include every RSVQA LR test question. R12 has partial offline binary evidence only. R17 remains blocked on authorized Cartosat-2S and RISAT imagery. The earlier planning statuses are historical.
