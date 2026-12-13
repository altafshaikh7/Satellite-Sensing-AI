# Phase 2A — internal model integration

**Latest, 2026-11-20:** CDVQA executed all 16 supplied questions on the genuine
`02180.png` pair, scoring 15/16 normalized exact matches. The archive has three image
annotation records but one unique pair. Ten false positives occurred in each identical-image
control; Q7's incorrect `yes` was reproduced with the original processor and standard PEFT
loader. This is a scientific limitation, not corrected by changing predictions.
See [question-level evidence](CDVQA_ONE_PAIR_20261120.md). The former missing-any-real-pair
blocker is resolved; three distinct pairs, geographic split audit and broad accuracy are not.

**Current update, 2026-11-19:** the historical foundation descriptions below are retained.
Two real user-owned LoRA adapters now execute through the existing runtime and API on
CPU. See [Two-model verification](TWO_MODEL_VERIFICATION.md) for exact source/checkpoint
hashes, notebook prompt parity, actual outputs, commands and remaining blockers.
The normal local operator registry contains Optical V4 and CDVQA V1 under private
research approval. Genuine CDVQA validation is BLOCKED on a missing real paired subset;
synthetic/API checks and an incorrect identical-image control are not accuracy evidence.
No SAR/fusion/change-mask specialist is enabled. Scientific requirements remain incomplete.
Final verification: 442 Python tests passed, zero failed/skipped; production build and
TypeScript passed; 95 responsive route checks passed; four actual-weight browser jobs
passed with zero page errors. Both repeated-question flows retained uploaded image IDs.
These verify software execution, not prediction accuracy. Full evidence is in the report above.

Date: 2026-11-13. This is a tested integration foundation, not a trained satellite
model. No production adapter, trained export, model download, PyTorch installation,
HTTP endpoint or AI demonstration is supplied. `ADAPTERS` is an empty immutable
mapping. Production inference currently fails explicitly with `MODEL_UNAVAILABLE`.
Software fixtures and deterministic adapter doubles exist only in tests.

## Interfaces and registry

Source: `backend/app/schemas/models.py` and `backend/app/ai/`.
`ModelMetadata` separates identity/version, tasks, input contracts, preprocessing,
data-only artifact inventory, training/license provenance, runtime requirements and
confidence method. Unknown schema fields are forbidden by the shared contract.
`ModelAdapter` has `load(metadata, directory)`, `infer(request, inputs)` and `close()`;
only reviewed application code may enter the static adapter catalog. A card cannot
import Python, select a module, execute commands or install dependencies.

`ModelRegistry(storage).register(metadata, approval)` stores an immutable version
in the existing authenticated SQLite catalog under `model:<id>@<version>`. Approval
is trusted local operator configuration, not an end-user assertion. License/source
review is required to register. An artifact being present or structurally valid
does not certify training, accuracy, licensing or scientific suitability.

Artifacts are operator-provisioned under
`<storage-root>/models/<sha256("model:" + model_id + "@" + version)>/`.
Use `registry.directory(model_id, version)` to obtain this path. Registration does
not copy files, download weights or implement a transactional model importer.
Provisioning must occur offline under the trusted owner, within aggregate capacity;
unknown files are included in existing root accounting. No automatic model deletion
or registration update is provided. Register a new version for any change.

`status()` reports `registered`, `metadata_validated`, artifact state
(`unavailable`, `invalid`, `validated`), `available`, reasons and contract digest.
SHA-256/byte counts and bounded format inspection are checked on status and execution.
Accepted weights: `.safetensors`; supporting data: `.json` and UTF-8 `.txt`.
Tensor headers, dtype/shape/byte extents, gaps, overlap and duplicate JSON keys are
checked without deserializing tensor values. Pickle, `.pt`, `.pth`, executable model
code and arbitrary remote-code loading are not supported. File hashes identify bytes,
not trustworthy authors. Nested paths reject traversal, alternate streams, symlinks,
junctions and reparse points using the existing controlled-root utilities.

Availability additionally requires a trained export, operator verification and
execution approval, a reviewed adapter, exact installed dependency versions, supported
CPU execution and no hard-isolation requirement. CUDA readiness is unverified.
`candidates(task, manifests)` returns compatibility and availability per version;
`resolve()` returns sorted available matches or raises `MODEL_UNAVAILABLE`. The caller
must choose an explicit version. There is no natural-language classifier or AI agent.

## Input and preprocessing contracts

Each input declares role, representation/modality, unique named bands and 1-based
indices, extra-band policy, size limits, optional exact size/CRS/resolution/sensor,
resolution provenance, nodata policy, and per-channel scale/offset/mean/std.
Numeric transformation is `(raw * scale + offset - mean) / std`, to float32.
No resizing, resampling, color conversion or SAR calibration is silently performed.
Use existing inspect/reproject/align operations explicitly before inference.

- RGB: exactly three explicitly mapped channels and `sRGB` or `sensor_rgb`
  assumption. Multispectral-to-RGB selection requires an explicit contract mapping.
- Multispectral: explicit Sentinel-2 identities B01–B12/B8A in declared order.
  Native resolution differences must be resolved upstream and documented; the
  processing tag is an observation, not authenticated operation lineage.
- SAR: explicit VV/VH/HH/HV labels and `linear_amplitude`, `linear_power` or `db`
  units from observed or trusted application metadata. Missing/conflicting units
  or polarization fail; no physics or sensor identity is guessed.
- Temporal: distinct before/after inputs, ordered observed acquisition dates,
  compatible CRS/resolution/bands and aligned grids through the existing pair validator.
- Optical–SAR: optical/multispectral first, SAR second; both inputs required and
  pair compatibility checked. Grid agreement is not image-content co-registration.

Raw declarations cannot supply missing trusted band identities. File metadata is
an observation, not proof of sensor origin. Missing optional metadata stays unknown.
Actual arrays have a conservative memory estimate, validity mask and finite-value
check; nodata rejects by default, or is zero-filled with a separate explicit mask.
No georeference is synthesized for benchmark RGB or ungeoreferenced TIFF.

## Inference lifecycle and security

Internal entry point: `JobExecutor(storage)` with `Job(operation='infer',
image_ids=[...], inference=InferenceRequest(...))`. Nested request schema `1.0`
requires explicit model ID/version/task/preprocessing version and question where
appropriate; binary/MCQ declare answer format/options. Caller supplies existing
staged image IDs, never a model path or Python callback. Submit pins the canonical
model-card digest. A request submitted without a known card stays unavailable;
it cannot silently pick up a subsequently registered version.

Inference reuses durable submission, attempt IDs, retry/cancellation/recovery,
cross-process admission, storage reservations, timeouts and cleanup. Parent verifies
signed inputs and constructs the worker bundle. The fixed subprocess checks model
hashes, input paths/hashes and freshly observed raster metadata, prepares the inputs,
and only then invokes a reviewed adapter if available. It rechecks hashes afterward.
The parent independently validates prediction structure/provenance before signing the
output manifest. Durable commit controls publication; no incomplete prediction is
successful. Failed attempts have no prediction and include a structured error code.
Old raster requests/manifests remain readable through optional additive fields.

Results are embedded in the existing bounded signed manifest. Existing HMAC keys
are not passed to workers. No new secret or fallback key is introduced. HMAC is
local integrity/authentication, not proof against an owner holding the signing key.
Model inspection/loading has path-check races against hostile same-user modification;
pre/post hashes detect persistent changes but cannot prevent transient replacement.
Trusted ownership is mandatory. Model adapter review remains a code security task.

Memory/disk polling and estimates can overshoot; subprocesses inherit user privileges.
These are not OS-enforced RAM/GPU quotas, a sandbox, immutable filesystem storage or
network confinement. Requests requiring hard isolation fail explicitly. Public
deployment remains BLOCKED pending OS isolation, effective ACL verification,
production key provisioning/rotation, authentication and operational review.

## Predictions, evidence and provenance

`RawPrediction` separates answer, selected MCQ option, visual caption, external
context, boxes, change reference, confidence and raw scores. Validation enforces:

- All consumed image IDs appear exactly once as evidence, including both pair inputs.
- Binary output is yes/no; MCQ index and text match declared options; blank text fails.
- Caption external sensor/date claims match both value and recorded metadata source.
  Structural checks cannot certify that generated visual prose contains no hallucination.
- Grounding uses positive-area `xyxy_pixel_edges` boxes within original dimensions.
  Polygons use the actual affine transform and CRS only when georeferencing exists;
  projected coordinates are not relabeled latitude/longitude.
- Change output requires correct before/after IDs, supported classes and a separately
  verified aligned mask. The validator has a trusted mask-proof seam; no production
  mask writer/verifier is integrated yet, so production change-mask results fail
  `UNVERIFIED_CHANGE_MASK`. This phase implements the contract, not change inference.
- Confidence is unavailable by default. Raw/normalized/calibrated are distinct;
  declared method identity is checked, calibrated probability additionally requires
  a hashed calibration artifact and trusted calibration review. Calibration is not
  established merely by schema validation. Raw scores remain separately labeled.

`ValidatedPrediction` includes question, raw prediction, spatial evidence, limitations
and `InferenceProvenance`: model/version/contract digest, artifact hashes, preprocessing
version and actual recipes, input hashes, adapter ID, execution times and environment.
The outer signed operation manifest also records installed geospatial software.
Structure validation never certifies answer correctness or model scientific accuracy.

## Exact Kaggle-to-backend handoff

No model family or artifact filename has been selected. Deliver a directory of
data-only files plus a JSON object accepted by `ModelMetadata.model_validate_json`.
The normative machine-readable schema is reproducibly obtained with
`ModelMetadata.model_json_schema()`; no placeholder hashes or invented metrics are
accepted as actual export evidence. The JSON fields are:

| Field | Required content |
|---|---|
| schema_version | `1.0` |
| model_id, version, adapter_id | Lowercase identifier, explicit `major.minor.patch` version, reviewed application adapter identifier; never a module path |
| artifact_kind | `trained_export` for an actual export; tests use `software_test_fixture` |
| tasks | Exact subset of vqa/caption/grounding/sar_interpretation/multispectral_interpretation/optical_sar/change_detection/change_vqa |
| inputs | Ordered ModelInput objects described below |
| preprocessing_version | Explicit semantic version |
| output_schema | `satquery.prediction.v1` |
| files | Every weight/config/processor/tokenizer/preprocessing/calibration file: `path`, `role`, `format`, lowercase 64-character `sha256`, positive byte count `bytes` |
| provenance | `source`, `license`, `license_reference`, actual `training_run`, pinned `base_model_revision` where applicable, `dataset_split_reference`, `split_manifest_sha256`, `validation_reference`, numeric `metrics`, `metrics_scope=reported_not_locally_reproduced` |
| runtime | `device` cpu/cuda, measured minimum `memory_bytes`, exact dependency name/version map (include python), `requires_hard_isolation`, measured hardware/dtype/batch assumptions in `notes` |
| confidence_method | Null unless supported; otherwise `method_id`, `kind`, `validation_reference`, and `calibration_sha256` for calibrated probability |
| change_classes | Explicit class IDs if change_detection; otherwise empty |

Each input object contains `role`, `representation`, `modality`, `bands`,
`band_indices`, `allow_extra_bands`, `sensor` (or null), `min_width`, `min_height`,
`max_width`, `max_height`, `exact_width`/`exact_height` (or null), `require_crs`,
`source_resolution` (or null), `resolution_notes`, `color_space` (or null),
`sar_representation` (or null), `nodata_policy`, and `scaling`. Scaling has `version`,
`source=raw_samples`, equal-length numeric `scale`, `offset`, `mean`, `std` arrays,
and `provenance`. Use actual training normalization and band order, not defaults
copied from a generic vision model. Output resize/box transforms require adapter review.

Supply hashed JSON supporting records (inventory role `config`) with the actual
training notebook/source revision, command/config, seed, optimizer/schedule, epochs,
hardware/software versions, base checkpoint hashes/license, training logs, dataset
revisions/licenses, split membership/grouping and geographic separation evidence,
leakage controls, held-out evaluation procedure, per-task/category metrics and failures.
Reference these records from provenance fields; also inventory their files/hashes.
Export processor/tokenizer/config resources actually needed by the chosen model,
including weight-shard index JSON if applicable. Binary tokenizers and new tensor
formats require a separately reviewed extension; do not rename them as text.

Backend acceptance order: review license and provenance; validate metadata; review
adapter and dependencies; provision files offline within storage budget; register
with separate `RegistrationApproval(reviewed_by, reference, license_reviewed,
trained_export_verified, execution_approved, calibration_verified)`; inspect hashes;
reproduce preprocessing against Kaggle reference samples; measure actual memory;
perform real load/inference/evaluation before enabling execution. Approval flags are
operator decisions, never trusted simply because they appear in the export. No
checkpoint is selected or approved by this phase. Do not set execution approval
before actual adapter verification and trained-export review.

## Kaggle status and verification boundary

User reports notebook `SatQuery-AI-Training` and subsets of BigEarthNet.txt,
BigEarthNet v2 S1/S2, VRSBench, RSVQA and CDVQA. Candidate: 110,037 QA/caption
records / 7,050 images; binary+MCQ training: 5,779 images / 83,695 QA; internal
validation: 1,271 / 19,292; reported image/scene-group overlap zero. Captioning
excluded pending location/season/climate leakage review. These are user reports,
not locally inspected datasets, verified split metrics or training results.
No trained model has been exported. See PROJECT_PROGRESS.md for actual software
test commands/counts. Tests use small synthetic rasters and explicitly test-only
tensor/adapter fixtures; they measure software behavior, not satellite AI accuracy.

Final Phase 2A software evidence: full suite **272 passed, 0 failed, 0 skipped**
(209 previous + 63 new) in 209.36s; one expected synthetic PNG georeference warning.
The host run used `.venv/Scripts/python.exe -m pytest -q tests --tb=short
--basetemp=.cache/phase2a-full-01`; dependency check passed. A sandbox run had a
fixture-creation permission failure, preserved in PROJECT_PROGRESS.md. No test was
skipped or weakened to bypass that restriction. Phase 2A is VERIFIED within the
foundation scope; no production AI capability is declared ready.

## Master directive extension — operator import

`backend/app/ai/importer.py::import_model` now implements a bounded reviewed local
directory import; no archives, downloads or executable artifacts. It validates the
existing metadata/approval, reserves existing staging capacity, copies only declared
files, checks source and copied hashes/sizes/format, marks files read-only, publishes
to the generated managed model path and registers the immutable version. Duplicate
locations/versions and unreviewed licenses fail. Tests import only safe tensor fixtures
and demonstrate that imported fixtures remain unavailable for execution.

CLI (project .venv Python): `-m backend.app.local import-model --user operator
--source <absolute-export-directory> --manifest <metadata-json> --approval <operator-review-json>`.
Manifest/approval use the exact existing schemas documented above. No web model-import
endpoint exposes this trusted operation. Approval assertions must be made by the
operator after real review; schema validation cannot establish trained-model quality.

Publication across filesystem rename and registry transaction is not one atomic
transaction. A process/power interruption can leave unregistered managed bytes and/or
staging reservations; recovery must reconcile these conservatively. Existing versions
are never overwritten. Read-only attributes are not filesystem immutability. No
checkpoint-specific adapter, preprocessing parity or genuine inference smoke test is
claimed without actual artifacts. Full handoff requirements remain unchanged.

## Continuation: gated optical candidate and recovery checks

`smolvlm.py` implements offline merged optical VQA/caption generation with explicit
output validation. `handoff.py` adds exact tensor-header name/shape checks and numeric
preprocessing-parity comparison. `adapter_runtime_verified` defaults false; only a
trusted positive runtime review enables the fixed optical candidate, with all other
availability requirements intact. The local ML dependencies and recovered weights
are absent, so no executable model or actual inference is verified. Tests cover
guards, conversion math, answer parsing and inventories only. Full details and exact
missing Siamese architecture/export information: [RECOVERED_MODEL_HANDOFF.md](RECOVERED_MODEL_HANDOFF.md).

### Review update — 2026-11-14

Quantized model configurations are explicitly refused by the candidate CPU adapter.
Preprocessing parity rejects complex arrays rather than discarding imaginary values.
The 18 continuation software tests include optical conversion/parser/approval gates,
export inventory and reference parity checks; they do not execute a trained model.
Project interpreter discovery still finds no torch, transformers, safetensors or PIL.
No recovered trained artifact is locally provisioned/approved. Keep runtime approval
false until genuine load/generation/parity evidence exists. See PROJECT_PROGRESS.md
for the complete regression/build/browser evidence and retained initial failure.

Final software verification (2026-11-14): 315 passed, 0 failed/skipped; Next production build, TypeScript and real browser smoke passed. Actual model loading/generation and scientific benchmark evaluation remain unverified. Exact commands and limitations: PROJECT_PROGRESS.md.

## Multi-page/provisioning update — 2026-11-14

Model pages now show actual registry execution readiness and declared input/runtime
contracts. No UI approval control exists. Optional Kaggle exact-version discovery and
hash-checked quarantine are implemented separately from import and runtime approval;
see RECOVERED_MODEL_HANDOFF.md for V3 identifiers, missing credentials and exact limits.
A downloaded LoRA file cannot be loaded by the merged-export CPU candidate without
reviewed base/processor/merge parity. No model dependencies or weights were installed.
No local model execution, LoRA merge, Siamese conversion or scientific evaluation is
claimed. The evaluation form computes scores from supplied predictions and always
marks inference_reproduced=false; it does not turn external metrics into local evidence.

Final master-increment verification (2026-11-14): 332 Python tests passed, 0 failed/skipped; Next production build and TypeScript passed; real browser suite passed with zero page errors and 19 routes at five widths. Scientific AI execution and remote Kaggle acquisition remain unverified. Exact evidence: PROJECT_PROGRESS.md.

## Training-to-serving handoff — 2026-11-15

training/handoff.py validates a merged export against ModelMetadata: exact file list,
hashes, base revision, dataset manifest hash and preprocessing must match. It accepts
only the existing smolvlm_merged_cpu_v1 single-optical candidate and returns approval
and runtime verification false. It does not invoke RegistrationApproval or expose an
HTTP promotion operation. Actual runtime dependencies, preprocessing parity and real
load/generation remain required before the existing operator can enable execution.
The training runner's two-image branch does not create a reviewed local temporal
adapter; SAR/fusion/grounding remain unsupported model work. See TRAINING_WORKFLOWS.md.


## Focused analysis UX continuation — 2026-11-27

The focused Optical and CDVQA pages combine existing plan/submit/run into one user click,
verify the planned exact model ID, show genuine answers and retain original input IDs for
follow-up questions. Four real-weight browser jobs and two actual-launch Optical jobs
passed in this continuation; raw hallucinations and unsupported claims remain in evidence.
Neither prompts, processors nor weights were changed. Other three specialist pages cannot
execute unavailable AI. Scientific limits remain unchanged. Full evidence and commands:
ANALYSIS_UX_VERIFICATION_20261127.md.


## Final UX verification — 2026-12-06

Final simplified-UX checks passed with the existing real adapters: two Optical and two
CDVQA browser answers, plus two real GeoTIFF Optical answers through the normal launcher.
No prompts, processor configuration, checkpoint weights or model-generated text were changed.
The full 484-test regression passed. Raw hallucinations and synthetic-pair limitations remain
explicit. See ANALYSIS_UX_VERIFICATION_20261127.md for provenance and exact artifacts.


### CD-V1 private integration, December 2026

The third registered model satquery-cd-v1 1.0.0 uses the siamese_unet_cd_v1 adapter for change_detection only. The private source-to-safetensors handoff and CPU verification are described in [CD-V1 integration](CD_V1_INTEGRATION_VERIFICATION.md). Neither the SAR-V1 release nor fusion is enabled. The authenticated CPU runtime is separate from the offline CUDA experiments. No public distribution approval is implied.

### December 2026 extension

The reviewed SAR-V1 specialist is documented in [SAR verification](SAR_V1_INTEGRATION_VERIFICATION.md). Use the signed local importer and explicit SAR analysis task. Registry and worker checks remain mandatory. Do not infer installed availability from this source tree. The operator launcher supports an isolated CUDA runtime and bounded CD-V1 tiling. See [four-model evidence](FOUR_MODEL_END_TO_END_VERIFICATION.md) for the test matrix and [CD verification](CD_V1_INTEGRATION_VERIFICATION.md) for limits. Earlier CPU-only and exact-size descriptions apply to the original cards. The operator launcher extends them without mutating signed records.

### Fifth registered specialist — experimental only

`satquery-fusion-v1@1.0.0` uses `fusion_v1`, task `optical_sar`. The two expected inputs are encoded optical and encoded radar, not SAR-V1 dB data. Include the chosen `fusion_task` and the signed plan declarations described in [the operator guide](LOCAL_APPLICATION.md). The registry holds hash-pinned adapter and standalone index; the reviewed isolated interpreter verifies the complete private inventory before loading. Use the existing local import-model gate. No HTTP model import, model ZIP extraction, arbitrary model code selection or scientific approval is provided. See [evidence](FUSION_V1_FINAL_INTEGRATION_REPORT.md).
