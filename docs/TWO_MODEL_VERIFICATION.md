# Optical V4 / CDVQA V1 integration evidence — 2026-11-19

**Current continuation, 2026-11-20:** a genuine user-supplied CDVQA pair has now been
executed and scored. The ZIP contains one distinct pair, not three. All 16 questions
ran: 15 matched references, with one false positive. Both identical-image controls
produced the same answers and ten false positives each. See
[the complete question-level evaluation](CDVQA_ONE_PAIR_20261120.md) and
[application reliability verification](APPLICATION_VERIFICATION_20261120.md).
The earlier missing-any-pair blocker below is historical; a corrected three-distinct-pair
export, independent evaluation and scientific reliability remain unresolved.

Historical verdict (2026-11-19): **PARTIAL**. Scoped software integration is VERIFIED for the tested
private CPU workflow. Both real adapters execute locally; genuine CDVQA validation
is BLOCKED on missing complete imagery. Runtime availability is not scientific validation.
The existing frontend design, sessions, signed durable jobs and original checkpoints were preserved.

## Exact identities and resources

Originals remain at:

- `E:\SatQuery-AI\SatQuery-ModelVault\cdvqa_v1\satquery_optical_v4_stable\checkpoint_04437`
- `E:\SatQuery-AI\SatQuery-ModelVault\optical_v4\satquery_cdvqa_v1\checkpoint_16492`

Outer folder labels are reversed. Selection is bound to model ID and exact hashes, not those labels.

| Resource | Verified SHA-256 |
|---|---|
| Optical adapter, 3,047,000 bytes | `757e10ceec44e5d2e0b725cf7a8fb2d59882182e318e1020e7d3d0254bb47e1f` |
| CDVQA adapter, 3,047,000 bytes | `38f866240256638e90d9f55ff9b04c5756f2fd998640143a406e99110611d554` |
| Pinned base, 513,028,808 bytes | `74dea5904032e5ae99a2e0eef5179e6ac0f1dedc3ab0c7c2a5d4d387c843203e` |

Optical's adapter digest file matched; all nine CDVQA manifest entries matched their
sizes/hashes (including trainer state as opaque bytes only). No `.pt` deserialization.
Base: [SmolVLM-256M-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct/tree/d039ab0d4b9311b617e8ffec1d06c8464364aeb3),
revision `d039ab0d4b9311b617e8ffec1d06c8464364aeb3`. Its repository LFS SHA matched the download.
Base card declares Apache-2.0. Adapter READMEs are incomplete templates; training-data
redistribution terms are not independently established. Approval is for the owner's
explicitly requested **private local research**, not public redistribution or certified analysis.

The checkpoint revision fields and notebook loading calls are unpinned. A recovered CDVQA vault `optical_v4/__huggingface_repos__.json` explicitly records the same base commit selected locally, supporting this choice; it does not independently prove the historical loaded bytes for both runs. Architecture
and tensor compatibility are demonstrated; byte identity to the historical Kaggle base
and CUDA FP16 numerical equivalence remain unverified.

## Training-source cross-check

Read-only inspection of all four originals in `E:\SatQuery-AI\TrainingSources`:

| Notebook | SHA-256 |
|---|---|
| satquery-ai-optical-v4-full-training.ipynb | `76ac36c5f7a6b7a31d4770eefb6611438065e6772787ea429211ac168b4decd2` |
| satquery-ai-optical-v4-evaluation.ipynb | `d6f47493a364d5b90b8d98e9ec842c248b38d1036d253e8ff6c4b78d8cf3f026` |
| satquery-ai-cdvqa-v1-run2.ipynb | `020388d36d55020b3f50e3a7e3889c4fa3bfbf014addddb351a81824c1f3e728` |
| satquery-ai-cdvqa-v1-evaluation.ipynb | `d15e010b899c1dd390141dcb2b84e77e1dbc3b3ed4ecce4aa1200305cdbbe8b9` |

Optical `build_batch/build_inputs`: RGB image then unchanged question, using saved chat
template and generation prefix. Training included binary questions and caption prompts;
unrestricted reasoning/grounding was not established. CDVQA `prepare_batch/build_user_message`:

1. Text `BEFORE image (earlier):`, first image.
2. Text `AFTER image (later):`, second image.
3. `Compare the two satellite images carefully. Answer the change-detection question briefly and precisely. Question: {question}`

Both: PIL RGB, image splitting false, longest edge/max image size 512, image_seq_len 64,
rescale 1/255, mean/std 0.5. These match the saved processor bytes. LoRA r=8, alpha=16,
dropout=0.05, q_proj/v_proj, no bias. All 168 adapter tensors matched names/shapes and
loaded values, with finite-value checks. Fixed application code constructs PEFT config;
artifact `auto_mapping` cannot select executable code. All resource hashes are inventoried.

Local generation: CPU float32, batch one, greedy/one beam, cache enabled, no sampling.
Optical: <=1024 prompt tokens, <=192 generated tokens (caption limit from evaluation);
CDVQA: <=512 prompt tokens, <=48 generated tokens. Image tokens must be exactly 64/128
with one/two pixel tensors. No silent truncation, unadapted fallback or alternate adapter.

Notebook outputs report optical internal-dev binary accuracy 0.7788546255506608 and
caption ROUGE-L F1 0.545987912615092; CDVQA reports 400 questions /255 pairs /0.55 exact match.
These are inspected historical notebook outputs, NOT locally reproduced benchmark scores.
CDVQA notebook split audit is NOT_AUDITED. No independent scientific requirement is completed.

## Actual local inference and reliability

Python 3.12.14; torch 2.9.1+cpu; Transformers 5.22.2; PEFT 0.21.2; safetensors 0.8.0;
Pillow 12.0.0. `requirements-inference-cpu.lock.txt` records the full resolved environment.
NVIDIA RTX 2050 4096 MiB was detected, driver 581.86. CUDA is false in the selected CPU
PyTorch build; no CUDA toolkit was installed. CPU was used intentionally, not an unreported fallback.

Real image: `kaggle-debug/satquery_training/cdvqa_train_images/im1/00003.png`, SHA
`1a6b894cd6024317237920562e11cf2aa6e83c93aadeb18d221594930e993b11`.
This is a historical training-subset image, not independent validation.

| Check | Genuine decoded answer | Interpretation |
|---|---|---|
| Optical: What is visible in this satellite image? | `no` | Poor open-question answer; do not conceal |
| Optical: Is there vegetation in the image? | `yes` | Runtime smoke, not ground-truth validation |
| CDVQA identical-image control: Have the areas of buildings changed in the first image? | `yes` | Incorrect positive on unchanged input |
| CDVQA identical-image control: What type of change is the largest? | `NVG_surface` | Unsupported change claim |
| API synthetic temporal pair, building-change question | `yes` | Actual weights/API, synthetic technical test only |
| API synthetic temporal pair, largest-change question | `green` | Actual raw output, not corrected to a category |

Optical API description also generated unsupported claims about Finland, summer, climate
and areas (~1,440,000/~122,000 sqm). The raw text is preserved in the report. No location,
season, area measurement, confidence, box or mask was independently produced. The UI
labels the output as uncalibrated model generation and warns about unverified claims.

Measured smoke peak process RSS: optical 1,417,125,888 bytes; CDVQA 1,498,771,456 bytes.
API generation times: 4.33/9.06 seconds optical; 7.74/7.68 seconds synthetic CDVQA.
These are individual CPU measurements, not worst-case guarantees or end-to-end latency.

`scripts/verify-cdvqa-parity.py` compared the reviewed notebook's pure message builder,
AutoProcessor and standard PeftModel load against serving. Exact equality passed for
input_ids, attention_mask, pixel_values and pixel_attention_mask. Standard generation
also returned `yes` on the identical-image control. This implicates model behavior under
the tested CPU/base configuration rather than an observed prompt, tensor or decoding
discrepancy. It does not prove historical base/FP16 parity or general change accuracy.

## Supported application flow and limitations

Existing endpoints handle upload -> owned image ID -> explicit vqa/change_vqa plan ->
signed durable job -> isolated worker -> persisted prediction/report. Existing lexical
orchestration remains for general workspace tools. The two analysis pages explicitly
request their task, so 'Describe…' and arbitrary paired questions cannot route to the
wrong specialist. Repeated questions retain upload IDs and clear stale displayed answers.

TIFF content/size/dimensions/block checks remain. RGB mapping requires explicit names,
RGB color interpretation, or reliable Sentinel-2 identity with named B04/B03/B02 channels.
Band numbers are mapped to file indices. Conflicting metadata, SAR/polarizations, complex
values, ambiguous channels and invalid pixels reject. Uint8 RGB is preserved; other types
use recorded per-channel display percentiles, not invented reflectance calibration.
The whole-scene view downsamples to <=512 pixels with aspect ratio preserved. This can
lose small objects; it is not tiled full-resolution analysis. NoData is conservatively
rejected in the selected view, not silently painted into evidence. Preview is metadata-mapped
RGB where possible and otherwise explicitly labelled first-band visualization.

Ordinary CDVQA uploads must have two distinct IDs, ordered acquisition dates, compatible
bands and an explicitly aligned geospatial grid under the existing validator. Unregistered
PNG pairs are not smuggled into the HTTP TIFF flow or given fabricated CRS/dates. The
operator smoke tool can examine approved benchmark imagery directly. Real validation-pair
admission/evaluation is pending the subset. SAR, fusion and pixel change-mask specialists
remain unavailable. VQA prose is not quantitative multispectral or SAR analysis.

Only the two reviewed IDs are available in the normal local operator registry. Runtime
approval does not mark scientific validation complete. Original files stay in the vault;
curated read-only-by-policy copies use the existing hashed managed model directories.
Worker policy: one per user, 300s timeout, 3 GiB polled memory budget. No hard OS memory
sandbox, network confinement or globally pooled GPU limit is claimed. Each job loads its
own adapter and releases it at exit; uploads are reused, model instances are not retained
across worker jobs. This deliberate isolation preserves cancellation and timeout behavior.

## Relocation repair

The normal operator store still had its old absolute root in the signed marker and row
HMAC domain. Inspection found exactly one configuration row and zero uploads/jobs.
`pipeline/relocation.py` verifies old signatures and refuses nonempty stores, preserves a
backup, then rebinds that empty store with the same key and store ID. Three tests cover
successful repair, data refusal and authentication refusal. Configuration gained worker
budgets only; all credential fields compared equal to the preserved pre-change copy.
Backups remain under ignored `secrets/`. DB/marker publication is not cross-file atomic;
interrupted repair requires restoration of both backup files. This is not a general data migration.

## Commands and evidence

All project commands run from `E:\SatQuery-AI\SatQuery-AI` unless specified.

```powershell
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m pytest -q tests --tb=short --basetemp=.cache/lora-final-full-02
& .\.venv\Scripts\python.exe scripts/verify-lora-inference.py --export .cache/lora-optical-v4 --images kaggle-debug/satquery_training/cdvqa_train_images/im1/00003.png --question 'Is there vegetation in the image?' --output .cache/new-optical-evidence.json
& .\.venv\Scripts\python.exe scripts/verify-lora-api.py --root .cache/new-api-check --optical .cache/lora-optical-v4 --temporal .cache/lora-cdvqa-v1 --optical-image kaggle-debug/satquery_training/cdvqa_train_images/im1/00003.png
```

From `apps/web`: `npm.cmd run typecheck`, `npm.cmd run build`, `node browser-smoke.mjs`,
`node local-launch-smoke.mjs`, `node lora-browser-smoke.mjs`. Real-model browser checks
use actual weights in isolated storage and clearly synthetic temporal fixtures.

Initial relocated baseline: 399 passed /0 failed /0 skipped, 2 warnings, 336.01s.
First integration full regression: 434 passed /0 failed /0 skipped, 1 warning, 298.50s.
Latest focused checks including relocation/export: 43 passed /0 failed /0 skipped, 5.10s.
Final complete suite: **442 passed /0 failed /0 skipped**, one expected synthetic PNG georeference warning, 296.96s. Production build and separate TypeScript passed.
Final existing browser regression passed 19 routes x5 widths (95 checks), zero page errors,
plus launcher bootstrap/reload/replay checks. Evidence `.cache/browser-1795102648600`
and `.cache/cli-launch-1795102683541`.
Final real-model browser check PASSED four genuine generation jobs (two per adapter),
correct model/task routing, exact raw-answer rendering, repeated questions without
re-upload, stale-answer clearing, mobile overflow check and zero page errors. Evidence:
`.cache/lora-browser-1795102510881/evidence.json`. Desktop optical and mobile temporal
screenshots were inspected. Temporal imagery is explicitly synthetic; this does not
remove the genuine-pair validation blocker. All final commands exited zero.

Initial new browser attempts exposed harness timing races (login integrity scan and
upload before session restoration); fixed by waiting for authenticated/enabled states,
without removing assertions. Positional asset selection also chose an incompatible pair
and was correctly rejected; the check now selects visible filenames in before/after order.
Earlier build approval failed because of a usage limit;
the resumed authorized build executed successfully. No earlier blocked command is counted as a pass.

Actual real-weight evidence: `.cache/lora-optical-smoke-01.json`,
`.cache/lora-cdvqa-identical-control-01.json`, `.cache/lora-api-01/evidence.json`,
`.cache/cdvqa-parity-01.json`. These retain poor answers and uncertainty, not curated successes.

## Launch and reproduction

```powershell
Set-Location E:\SatQuery-AI\SatQuery-AI
& .\scripts\start-local.ps1
```

This serves the built Next.js export and FastAPI together on loopback port 8000 and
opens the existing private session launcher. Do not reinitialize secrets. Rebuild after
UI edits with `npm.cmd run build` in `apps/web`. No separate frontend server is required.
Provisioning script: `scripts/provision-lora-local.py --approve-private-research` uses
the preserved vault, pinned cached base and immutable importer; no retraining/download.
Do not repeat the relocation flag on an already repaired store.

For a fresh optional inference environment, install torch 2.9.1+cpu from
`https://download.pytorch.org/whl/cpu`, then the complete inference lock. Global Python
and PowerShell policy were not changed. Original minimal foundation lock is retained.

## Genuine CDVQA subset — exact handoff

Local searches found only `im1` in the historical download; the recovery ZIP has 23
members and no complete pair. Searches included current workspace, SatQuery-Backup,
older Satellite Sensing AI workspace and Downloads. The user confirmed the incompleteness.
Do not rely on `cdvqa_train_image_report.json` as present-file evidence.

Evaluation notebook source mount:
`/kaggle/input/notebooks/altafshaikh7781/satquery-ai-datasets/cdvqa`.
Notebook metadata lists kernelVersion **369113535** for data and datasetVersion
**22275933** for the checkpoint input. These IDs are observed notebook metadata;
remote accessibility was not reverified.

Required files for each real validation pair are:

- `cdvqa_val_subset/im1/<file_name>.png` (before)
- `cdvqa_val_subset/im2/<the-same-file_name>.png` (after)
- `annotations/Val_images.json`: image `id` -> `file_name`
- `annotations/Val_questions.json`: `img_id` -> image ID, question `id`, `type`, `question`, `answers_ids`
- `annotations/Val_answers.json`: answer `id` -> answers_ids, matching `question_id`, reference `answer`

Use a CPU Kaggle notebook with the **SatQuery-AI-Datasets** output attached. Add the
small repository script `scripts/export-cdvqa-validation-subset.py` and run:

```text
python /kaggle/working/export-cdvqa-validation-subset.py --count 3
```

It selects three complete annotated pairs by sorted actual image ID, copies only six
images, records all matching questions/references and SHA-256/size/order in manifest.json,
and creates `/kaggle/working/satquery_cdvqa_validation_3pairs.zip`. Download just that ZIP
to `E:\SatQuery-AI\TrainingSources`. It refuses missing counterparts and overwrite.
No filename can be honestly specified before the actual Val_images inventory is available;
the script prints the exact selected filenames. No full dataset or GPU is needed to export.
This export has been tested with synthetic files only; no remote Kaggle export was run.

On receipt: verify manifest hashes and source/split joins, preserve before/after order,
run real CDVQA questions with the exact processor, record raw answers/errors and controls,
then assess correctness. Three pairs establish a genuine integration smoke, not the
reported 400-question score or broad generalization. Full independent evaluation and
geographic split/leakage audit remain required.


## Exact implementation file inventory

Created:

- `backend/app/ai/lora.py`, `lora_export.py`, `optical.py`
- `backend/app/pipeline/relocation.py`
- `scripts/verify-lora-inference.py`, `verify-lora-api.py`, `verify-cdvqa-parity.py`, `provision-lora-local.py`, `export-cdvqa-validation-subset.py`
- `tests/test_lora_integration.py`, `test_empty_store_relocation.py`, `test_validation_subset_export.py`, `lora_browser_server.py`
- `apps/web/lora-browser-smoke.mjs`
- `requirements-inference-cpu.lock.txt`, `docs/TWO_MODEL_VERIFICATION.md`

Modified:

- `backend/app/ai/preprocessing.py`, `registry.py`, `results.py`, `runtime.py`
- `backend/app/api.py`, `service.py`, `geospatial/preview.py`
- `apps/web/app/analysis/optical/page.tsx`, `analysis/change-vqa/page.tsx`
- `apps/web/components/results.tsx`, `viewer.tsx`, `features/workspace.tsx`, `browser-smoke.mjs`
- `PROJECT_PROGRESS.md`, `docs/MODEL_INTEGRATION.md`, `ARCHITECTURE.md`, `ISRO_REQUIREMENTS.md`, `LOCAL_APPLICATION.md`

Existing `apps/web/next-env.d.ts` build declaration change and untracked logo assets were
present before this task and preserved. No navbar/logo redesign. Ignored local writes:
pinned base cache, curated exports, registered managed model copies, verification fixtures,
evidence/screenshots and the backed-up configuration budget/empty-state repair. No secrets,
weights or datasets were added to Git; no commit or push occurred.


## Focused analysis UX continuation — 2026-11-27

Both original checkpoint hashes were rechecked unchanged. Fresh simplified-UX execution:
four actual-weight browser jobs (two Optical, two CDVQA) and two actual-launch Optical
jobs passed. Repeated questions reused the same image IDs; generated answers were shown
verbatim with warnings, no mock/base-only fallback or spatial annotations. The original
RGB.byte.tif still correctly rejects inference for NoData; its documented valid crop works.
CDVQA browser fixtures are synthetic integration checks, not renewed genuine-pair accuracy.
One-pair evaluation and false-positive evidence above remain historical and unaltered.
See ANALYSIS_UX_VERIFICATION_20261127.md for actual outputs and final software checks.


## Final UX verification — 2026-12-06

Fresh real-weight browser run: .cache/lora-browser-1796545156951, four successful jobs,
zero page errors, same Optical image ID and same ordered CDVQA pair reused for follow-ups.
Actual launcher: .cache/actual-launch-1796545699858, two real Optical answers on the valid
GeoTIFF crop, NoData refusal preserved, 19 routes and zero unexpected HTTP/console/page errors.
Optical generated yes plus an unsupported Finland/season/area caption in the harness;
CDVQA generated yes/green on synthetic fixtures; real-crop Optical answers were no/no.
These are unaltered predictions, not ground truth. Full regression 484/0/0 pass/fail/skip;
scientific evaluation limits remain unchanged. Complete report: ANALYSIS_UX_VERIFICATION_20261127.md.
