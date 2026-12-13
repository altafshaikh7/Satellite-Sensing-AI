# Phase N execution resume state

Updated 2026-12-07. Status: IN_PROGRESS. Starting main commit: `f13fa7715d237d1b7534b4eb7913ae9d59d12be9`, previously pushed and synchronized.

## Completed

- Read Phase N directive, AGENTS, progress, model audit, training contracts/runner and original evaluation notebooks. Working application and original checkpoints preserved.
- Historical baseline: 487 Python tests, production build, 95 responsive checks, 19 routes, six real-model jobs. Not repeated for Phase N.
- Exact CDVQA sampling recovered: seed 42, eight sorted question types, question-ID sorting followed by `Random("42:<type>").shuffle`, 50/type, then `Random(42).shuffle`. Requires original 16,441-record manifest and 400 available pairs; historical selection has 255 unique pairs.
- Optical evaluation uses train/dev JSONL from `satquery-ai-training/satquery_optical_v4` and first parquet shard from `satquery-ai-datasets/sentinel2_subset/data`. This is internal development evaluation, not RSVQA/VRSBench.
- RTX 2050 detected: driver 581.86, 4096 MiB total / 3113 MiB free at inspection. Production torch remains 2.9.1+cpu.
- Private Kaggle credential source present. Existing `.cache/kaggle-tools` cannot start because its base Python path predates workspace restructuring. Authentication NOT yet verified. Preserved old environment; provisioning `.cache/kaggle-tools-phasen` from existing exact lock.

## Next action

Inspect `.cache/kaggle-phasen-install.log` and provisioning result. Run `training.kaggle list --python .cache/kaggle-tools-phasen/Scripts/python.exe` after pip check. Fetch metadata and small exact evaluation outputs before imagery. Do not download whole notebook outputs blindly.

Then recover data, add sensitivity controls/training preflights, attempt bounded legitimate temporal COG acquisition and isolated CUDA setup. Evidence goes in ignored `.cache/phase-n/`.

## Preserved limitations

Supplied ZIP contains ONE distinct pair. Prior temporal 15/16; identical controls each 10/16 false positives; reversed answers all unchanged. Reversal alone does not prove ordering defect. Original base-training revision unrecorded. Genuine dated GeoTIFF pair missing. Historical SiameseChangeNet is not requested 783,425-parameter CD-V1. No new training, improved weights, independent score or CUDA execution claimed.

## Git delivery

No Phase N commits yet. Private caches, data, credentials, notebooks and checkpoints stay excluded. Individual safe source/document commits and normal push authorized after verification; never force push or rewrite historical evidence.

## 2026-12-09 continuation checkpoint

The older next-action list above is superseded by these completed recoveries:
- Authenticated Kaggle access VERIFIED with separately pinned `.cache/kaggle-tools-phasen`; production environment untouched.
- Recovered CDVQA annotations, all 16,441 eligible questions, exact selected 400 questions / 255 pairs, and 510 RGB images (204,600,489 bytes). Original selection reproduced exactly; recovered historical predictions recompute to 220/400. This is historical evidence, not fresh inference.
- Recovered Optical train 17,745 / dev 3,405 rows and exact 388,032,645-byte shard, SHA-256 458186ae2a7e7d593ccb3bb275aca2b24f3a9f4f383d39274d386171d58a2c16; 7,434 decoded RGB images. No train/dev image-ID, geo-group or decoded-pixel overlap; one average-hash collision candidate needs visual review. No overlap under a 1,200m footprint assumption; not proof of independence from all upstream data.
- Every recovered optical training caption contains climate and summer text; supervision encourages metadata claims beyond pixels. Source is BigEarthNet.txt + matched timm BigEarthNet RGB shard.
- Genuine Sentinel-2 TCI crops acquired with source dates/grids. First after-image smoke-obscured, retained. Clearer pair `.cache/phase-n/temporal-clear`: 2018-10-22 / 2018-12-06, EPSG:32610, 10m, 256x256, aligned and all valid pixels. Browser/model test pending.
- Exact CD-V1 notebook recovered. Saved cell reports 783,425 params, 30 epochs / 6,000 updates and best val IoU 0.43525087; no committed notebook output files or owned CD-V1 checkpoint dataset available. Original output explicitly says committed verification pending. Do not claim checkpoint recovered or approved.
- Separate CUDA environment installation finished per pip log. Fresh pip/CUDA check is running; do not infer success from installation alone.
- Added offline controls and historical sampling; 59 training/scientific tests passed Dec 7. Added opt-in static-scaled float16 autocast; real training still unexecuted. New sensitivity harness execution pending.

Evidence: `.cache/phase-n/{recovered-audit,image-audit,optical-image-inventory}.json`, Kaggle sources/outputs/inventories, GPU logs, temporal provenance. Pending: controlled real inference, GPU consistency, temporal browser, train readiness, final checks/docs/commits/push. Nine pending tracked/untracked source/document entries; no Phase N commits yet.

### Experiment checkpoint (December 9)

CUDA torch 2.9.1+cu126 and actual RTX2050 execution VERIFIED. Pip check passed in isolated GPU env. CDVQA exploratory matched-reference cases: 6/12 correct, unrelated swaps 12/12 unchanged, question-only 4/12 unchanged; actual vision features shape [2,1024,768] and 128 image tokens recorded. CPU/GPU answers identical 12/12; mean generation 6.13s CPU versus 0.768s GPU (not controlled system-load benchmark). Optical 3/4 scored binary references, 18 generations including unscored captions/controls; CPU/GPU original answers identical 6/6. Both remain scientifically limited.

Small synthetic FP32/FP16 update check passed with max weight delta 9.69e-8; no satellite training. Added opt-in answer balancing, static loss scaling and legacy float32 resume-hash compatibility. Added exact untrained CD-V1 architecture with parameter-count/symmetry tests. Focused 66 tests passed before the final legacy-hash test; rerun remaining final checks. TypeScript/build passed. New GPU lock/setup script preserves CPU production.

Temporal browser first failed because of an Edge inspector cache eviction; retry revealed genuine MISSING_MODALITY rejection. Separate application-ready derivatives now carry source-documented optical/MSI/platform tags; original files/pixels preserved. Actual launcher inference retry running. Do not claim browser PASS yet.

Fresh 400-question GPU evaluation is running at .cache/phase-n/cdvqa-400-gpu (do not repeat completed rows blindly). Recovered genuine unchanged pair 05330 PNG hashes match prepared CD-V1 manifest with zero changed pixels; offline control evaluation next. Partial attempts and failures retained in private logs.


## Final recovered evidence — 2026-12-12

This section supersedes the earlier in-progress resource notes. Engineering verification is VERIFIED in the tested scope; scientific reliability remains IN_PROGRESS / PARTIAL. No model retraining or new runtime integration was performed.

- Complete regression: 504 passed, 0 failed/errors/skipped, two expected fixture warnings; `.cache/phase-n/regression.xml` includes the legacy resume-hash test. TypeScript and production build passed on December 9. These are recovered persisted results, not new December 12 reruns.
- CDVQA fresh GPU evaluation: 222/400 (55.5%), exact historical selected question/pair identities. Historical 220/400. Only IDs 7778 (60_to_70 -> 80_to_90, both incorrect), 11203 (no -> yes, corrected) and 3046 (0_to_10 -> 10_to_20, corrected) differ. Original training base revision remains unrecorded; runtime/device/library differences are plausible, not proven causes. No trained-weight improvement claimed.
- Matched-question controls: 6/12 correct; unrelated swaps preserve all 12 answers despite different visual features. Question-only preserves 4/12. Genuine unchanged pair 05330: 8/14 correct, six false positives. Its two decoded hashes match the recovered prepared SECOND manifest using shape+dtype+pixel hashing; earlier raw-byte-only hash comparison failed because it used a different algorithm. No failure was hidden.
- Optical: 3/4 selected binary references correct. Captions still infer country, climate, season and area. All 5,915 training captions contain climate/summer language. This supervision mismatch is demonstrated; exclusive causal attribution is not. CPU/GPU outputs agree 6/6 Optical and 12/12 CDVQA. Both adapters have 48 vision and 120 language/other LoRA tensors; actual vision extraction is recorded.
- Recovered 255 historical CDVQA pairs plus one unchanged pair; 512 images match prepared-manifest decoded hashes, no overlap against reported training-image hashes. Training pixels were not independently re-downloaded; geographic independence remains unverified. Optical exact shard has 7,434 images; no cross-split decoded duplicates. One average-hash collision is two visually similar water patches 30 km apart, not an exact duplicate; exhaustive near-duplicate clearance is not claimed.
- GPU: isolated torch 2.9.1+cu126 works on RTX2050. CDVQA peak allocated 1,160,111,104 bytes; Optical 1,113,430,528 bytes. CPU environment unchanged. Synthetic AMP update check passed; satellite training not executed. `scripts/setup-gpu.ps1` and exact GPU lock reproduce the separate environment.
- Genuine Sentinel-2 TCI pair: 2018-10-22 / 2018-12-06, 256x256, EPSG:32610, 10m, identical grids and fully valid pixels. Application-ready derivatives add documented optical/MSI/platform tags without changing pixels. Two authenticated CDVQA browser jobs passed, no browser errors, evidence `.cache/phase-n/temporal-browser-1796817714477/`. Surface appearance visibly differs, but no independent masks/quantitative change labels exist. First smoke-obscured pair and missing-modality refusal retained.

### Permissions and newly available models

BigEarthNet.txt is CC-BY-4.0 per its dataset card; the timm RGB shard card declares CDLA-Permissive-1.0. CDVQA repository is Apache-2.0; that does not establish SECOND imagery redistribution permission. SECOND formal permission and geographic split evidence remain unresolved. Sentinel derivatives retain `Contains modified Copernicus Sentinel data (2018)` under the Copernicus Sentinel notice. Raw data, signed URLs, credentials and model artifacts remain private.

Sources: https://huggingface.co/datasets/BIFOLD-BigEarthNetv2-0/BigEarthNet.txt ; https://huggingface.co/datasets/timm/bigearthnet-v2-rgb-nir-swir ; https://github.com/YZHJessica/CDVQA/blob/main/LICENSE ; https://captain-whu.github.io/SCD/ ; https://cds.climate.copernicus.eu/licences/ec-sentinel .

December 12 inventory supersedes the earlier missing-checkpoint statement: sibling ModelVault now contains CD-V1/SatQuery-CD-V1-Final.zip and CD-V1/release_v1, plus SAR-V1/SAR_V1_FINAL_OFFLINE.zip and SAR-V1/release_v1. Read-only inspection found CD-V1 weights, manifest and holdout report (968 samples, reported IoU .452300775/F1 .622874797); SAR offline report includes one incorrect forest reference prediction despite inference parity. These are supplied reports, not Phase N execution of those models. Preserve all artifacts; package integrity approval and all-five-model integration belong to the separate authorized follow-up. Do not describe these trained artifacts as nonexistent or automatically runtime-approved.

### Training preparation and exact remaining steps

V5/V2 preparation is implemented, not trained: `python -m training.prepare_experiment --version optical-v5|cdvqa-v2 --manifest MANIFEST --root DATA_ROOT --dependencies DEPENDENCIES_JSON --base-revision REVIEWED_40_HEX_REVISION --base-license LICENSE_REFERENCE --output NEW_DIRECTORY`. Supply real reviewed values, not placeholders. Output is a four-step preflight config and audit; never auto-submitted. Optional answer-balanced sampling, float16/static loss scale, overflow refusal, answer-only loss, deterministic SGD resume and safe hashed exports preserve baseline models. Legacy float32 config hashes remain accepted only when mathematical settings are unchanged.

The current training contract requires geospatial TIFFs, actual temporal dates and reviewed licenses; recovered benchmark PNGs cannot be used directly or assigned invented dates. A dedicated reviewed benchmark-training contract is still needed for V2 PNG retraining. V5 needs pixel-answerable caption supervision and independent held-out geography. Run no V5/V2 training in this task. On free Kaggle T4: mount reviewed manifest/images, pinned base inventory and exact dependencies; prepare a new private job using `training.kaggle prepare`; inspect its generated source/config and only submit under a later explicit training task. Existing export/resume tooling remains available. CD-V1 and SAR-V1 user training must not be repeated. SAR/fusion runtime availability is unchanged.

Remaining scientific blockers: unresolved SECOND imagery permissions, unseen-domain validation, calibrated uncertainty/grounding, reversed direction-specific reference labels, broader near-duplicate/geographic audits and model false positives/hallucinations. R01–R18 acceptance criteria remain unchanged.

Final responsive regression passed December 12: 95 route/viewport checks, connected workflows, zero browser errors. No inference experiment needs repetition. Next action: finish safe individual commits and normal push, verify HEAD equality, then retain this file as the Phase N handoff. Scientific blockers above remain; do not launch training or integrate five models in this task.


## 2026-12-12 — Phase O CD-V1 integration IN_PROGRESS
Fresh original ZIP and all 13 manifest hashes verified. Restricted CPU load: 783,425 parameters. Genuine 02180 benchmark pair: 63,304 / 262,144 predicted changed pixels; identical control zero; reversed mask identical. No new accuracy claim or reference segmentation mask. Private evidence: `.cache/phase-o/artifact-cpu-audit.json`. Initial audit failed due to a stale dataset path; corrected to preserved report capture images. Safe safetensors derivative has exact tensor equality; original weights untouched.
Implementation underway: reviewed adapter, native RGB512 validation, mask/overlay exports, parent artifact checks and frontend integration. These are IMPLEMENTED_UNVERIFIED pending tests. CPU production environment preserved. Formal SECOND permissions unresolved; no public weight redistribution or deployment approval. No SAR/fusion integration or retraining. Continue from current diff, not Phase N.

### Phase O recovery checkpoint, 12 December 2026

IN_PROGRESS. Verified CD-V1 13/13 and SAR-V1 78/78 inventory hashes and sizes. The previous regression completed 515 passes. Current source uses explicit FP32 division by 255. Fresh regression log in .cache/phase-o/final.log. The private local registry accepted the tensor-identical CD-V1 export. Original operator store preserved. All three models have completed at least one real launcher job in .cache/three-model-1797050732196. Full sequence, final frontend rerun and publication pending. Isolated CUDA CD-V1 mask differed from CPU at two threshold pixels. Do not retrain or activate SAR or fusion.

### 12 December 2026 — Phase O private workflow VERIFIED, scientific validation IN_PROGRESS

Verified the paired CD-V1 adapter, safe export, registry, native optical preprocessing, signed job outputs, authenticated PNG/TIFF downloads, questionless analysis and saved result viewer. Preserved both original LoRAs and verified SAR-V1 without activating it. Four trained releases, three integrated and exercised in the browser, two pending (SAR and fusion). No retraining. Restricted to native RGB512, CPU application and separate offline RTX 2050 verification. SECOND rights, geographic generalization, calibration, optical hallucinations and CDVQA false positives remain open.

The final browser sequence passed eight jobs on a fresh pair in .cache/three-model-1797051105916. Earlier eight jobs and the failed missing-Origin assertion remain in .cache/three-model-1797050732196. Corrected authenticated reversal and anonymous rejection checks passed. Two concurrent real jobs with controlled invalid strips verified counts and cross-user denial. Final pytest via the project interpreter passed 515 with zero failures/skips and two expected warnings. TypeScript, build, pip check, 95 responsive checks and five-module UX passed. See docs/CD_V1_INTEGRATION_VERIFICATION.md and docs/THREE_MODEL_END_TO_END_VERIFICATION.md for commands, R06/R09–R16/R18 evidence and limitations. All R01–R18 criteria unchanged.

The private publication ledger is .cache/phase-o/commits.json. Check .cache/phase-o/delivery.json and compare Git HEAD to origin/main for the post-documentation push receipt. Preserve the existing operator registration and stored results. A future SAR integration requires separate authorization.


## Phase P — 2026-12-12

IN_PROGRESS. Recovered clean 931dee2 and all four Phase O receipts. Checked the existing launcher, model cards, private SAR release, preprocessing and separate CUDA environment. Next verify bounded tiling, explicit device selection, private SAR loader and actual browser execution. Preserve all earlier results.

### Phase P private runtime checkpoint

IN_PROGRESS on main after 931dee2. Both interpreters ran .cache/phase-p/probe.py with cpu and cuda respectively (exit 0, cpu1.log and cuda1.log). Both matched release generations on two byte-preserving TIFF conversions. Annual crop correct, forest misclassified as herbaceous vegetation. Private export and local import-model succeeded with contract fccb7ae21d4eb6ecc4ce8567b6306c46b68b7740cede3d39e842e308fec732c8. Do not reimport. Application changes cover ai/sar.py, sar_export, preprocessing, registry, runtime, change, lora, service, start-local, analysis, change-result and three-model-smoke. Typecheck and build returned 0. pytest tests/test_sar_integration.py tests/test_change_integration.py returned 0 with 36 passes. Inspect .cache/four-model-*/evidence.json and .cache/phase-p/reg1.log next. CPU browser, complete GPU workflows, regressions, final docs and individual Git delivery pending. No calibration or redistribution approval.

### Phase P switching checkpoint

IN_PROGRESS. Private .cache/four-model-cuda-1797052417822/evidence.json records the eight requested switches with six uploads and correct CUDA device, adapter and source identities. .cache/phase-p/check.py verified both downloaded grids, hashes and overlay blends. .cache/phase-p/tiles.py passed the CPU overlap, repeat and missing-tile checks. From apps/web, node browser-smoke.mjs and node analysis-ux-smoke.mjs both exited 0 (95 viewport checks and five modules). Both environments passed pip check. Additional SAR refusal tests brought the dedicated file to 26 passes. Git fetch returned 0, divergence 0/0 before new commits. Resume from the actual evidence files. Check remaining CUDA reports, build with the added sensor readout, run CPU browser and final pytest, then review and publish safe files.

### December 12 recovery after CUDA verification

CUDA evidence .cache/four-model-cuda-1797052417822/evidence.json ended PASS with 10 real jobs, six artifact downloads, 13 routes and no page or HTTP errors. .cache/phase-p/reg2.xml records 546 passed, zero failures, errors or skips in 437.55 s. TypeScript and production build passed with the final sensor readout. Final responsive and isolated UX runs exited 0 in .cache/browser-1797057160503 and .cache/analysis-ux-1797057204916. First 12 single-file commits end at 3c0294c3b. Check .cache/four-model-cpu-1797057134238/evidence.json for the ongoing CPU sequence. Keep .cache/phase-p/commits.json as the private publication ledger.

### Final Phase O/P verification - 2026-12-12 (supersedes interim checkpoints)

VERIFIED for private application execution only. Scientific validation remains PARTIAL. Four trained specialists integrated and tested on both devices: Optical V4, CDVQA V1, CD-V1 and SAR-V1. Fusion remains unavailable and outside scope. No retraining or original weight changes.

The CPU run `.cache/four-model-cpu-1797057134238/evidence.json` ended PASS (12 jobs); CUDA `.cache/four-model-cuda-1797052417822/evidence.json` ended PASS (10). Each checked 13 routes, history and reports, six downloads and reversed chronology refusal with no recorded HTTP or page errors. CPU additionally verified two follow-ups reusing the SAR upload and tiled history with anonymous access denied (401). `.venv/Scripts/python.exe .cache/phase-p/verify_runs.py` checked job identities, devices, matching questions, model and preprocessing hashes. CUDA ran before the final sensor readout and planner I/O optimization. Final CPU and responsive checks used the updated build.

Final regression: 546 passed, 0 failed/errors/skipped, two warnings (duplicate ZIP fixture and missing georeferencing), 437.55 s. Both pip checks, TypeScript, production build, 95 responsive checks and five analysis UX workflows passed. See [four-model evidence](FOUR_MODEL_END_TO_END_VERIFICATION.md) for commands and raw outputs. No GPU exhaustion or parallel load claim. Optical invented location and extent; temporal VQA has false positives and unusable text; SAR misclassified forest; binary masks differ slightly between devices. Independent holdouts, reference masks, calibration, transfer evaluation and SECOND rights remain unresolved. No public model or dataset distribution.

Publication base: `931dee22dd260aa0a8c52bc553c772c2ad3e6c18`. Use the ignored `.cache/phase-p/commits.json` and `publication.md` for per-file history and `delivery.json` for post-push verification. If interrupted, fetch origin and check `git rev-list --left-right --count HEAD...origin/main` before any retry. Do not repeat import or training.

### Fusion V1 — 2026-12-13 final verification

VERIFIED for experimental private application execution; R07 and scientific acceptance remain IN_PROGRESS. Five trained specialists ran through Edge and FastAPI on CUDA. Fusion checkpoint 3612 also ran on CPU. Final pytest (-q tests --basetemp=.cache/fusion-v1/t4 --tb=short --junitxml=.cache/fusion-v1/final.xml): 560 passed, 0 failed/errors/skipped, 5 warnings (duplicate ZIP and four unreferenced fixtures), 327.62 s. TypeScript, production build, pinned Oxlint (40 files, no warnings/errors), all three pip checks, 95 responsive checks and five isolated UX modules passed. The full regression includes the 14 new Fusion tests.

Final CPU .cache/fusion-cpu-1797177555781 PASS (five real jobs on final build, no HTTP or page errors); CUDA .cache/fusion-cuda-1797177175748 PASS (nine jobs before final checkbox styling and unused import cleanup). Earlier successful CPU 1797177046211 also retained. 31 release files rehashed after the last run. Confirmed real cancellation, recovery, private report ownership and cleanup. No additional training or weight changes. Do not reimport existing private registration. The integration run did not publish code or deploy the application.

Synthetic Fusion diagnostic VV classified high despite measured mean 126.7225 below 141. No approved real encoded Fusion pair found; next scientific action is independent permission-reviewed paired validation and ablation testing, not a production release. Earlier model limitations remain. See FUSION_V1_FINAL_INTEGRATION_REPORT.md for file inventory, procedures, timings, failed attempts and limitations.
