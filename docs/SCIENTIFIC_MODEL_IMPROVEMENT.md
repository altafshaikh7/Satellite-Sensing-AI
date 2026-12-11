# Phase N scientific model improvement

2026-12-07 — IN_PROGRESS. Engineering and scientific acceptance are separate.

## Baselines

See [completed audit](COMPLETE_MODEL_AUDIT_AND_VERIFICATION.md). Both adapters execute real LoRA weights. Optical unsupported country/season/area descriptions and CDVQA identical-image false positives remain. Raw outputs must never be rewritten into expected labels. Previous one-pair 15/16 is not broad accuracy; the 400-question 55% Kaggle result is historical, not locally reproduced.

## Exact recovery targets

CDVQA evaluation notebook mounts `/kaggle/input/notebooks/altafshaikh7781/satquery-ai-datasets/cdvqa`, validation annotations and `val_dir/im1`, `val_dir/im2`. Eligible manifest: 16,441 questions / 400 pairs. Selection: 50 questions per eight types, sorted IDs, string seed `42:<type>` per group, integer seed 42 final shuffle. Recover saved selected manifest, predictions, report and 255 matching pairs before claiming historical reproduction.

Optical manifests: `/kaggle/input/notebooks/altafshaikh7781/satquery-ai-training/satquery_optical_v4/{train,dev}.jsonl`; images: `satquery-ai-datasets/sentinel2_subset/data/train-00000-of-00032.parquet`. Evaluation covers 3,405 development records, binary generation limit 16 / caption 192, greedy, processor max image size 512 / 64 image tokens / image splitting disabled. Trace upstream permissions before redistribution or new training. Internal dev evaluation is not independent geographic holdout.

## Investigation protocol

Preserve references, raw answers, normalized scores, all input/model/processor hashes and generation settings separately. Compare genuine pairs against identical, reversed, unrelated and question-only controls. Question-only is out-of-distribution. Reversed directional questions need separately reviewed references; symmetric questions may legitimately remain unchanged. Compare matched questions with opposing reference labels. Prediction invariance alone does not establish a causal language-only shortcut.

Optical: compare original/swapped images with identical questions. Separate visible land-cover references from country/date/climate/area claims unsupported by pixels alone. Recover supervision to test whether captions themselves include such metadata. Use unseen geography and reviewed labels for independent claims.

## Resources and development

Working CPU environment and models preserved. GPU setup under investigation; driver detection is not CUDA execution. Existing Kaggle tools interpreter is stale; separate tools environment provisioning started, authentication still unverified.

Existing `training/train_vlm.py` has answer-only masking, deterministic sampling, accumulation, safe adapter resume, validation selection and hashed unapproved export. It uses float32; mixed precision and additional scientific preflight remain. V5/V2 must be separate versioned experiments. Genuine PNG benchmarks must not receive invented timestamps to satisfy geospatial training contracts.

Expected CD-V1: Siamese U-Net / 783,425 parameters / 1599 train / 400 validation / 968 holdout. Historical recovered SiameseChangeNet differs and stays unapproved. SAR/fusion remain unavailable.

## Research sources

- [PyTorch installation](https://pytorch.org/get-started/locally/) and [official versions](https://pytorch.org/get-started/previous-versions/): source for compatible CUDA packages.
- [Planetary Computer public APIs](https://planetarycomputer.microsoft.com/docs/) and [Sentinel-2 collection](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-2-l2a): possible bounded temporal COG source. Collection license field is `proprietary` with linked Sentinel terms; do not relabel CC-BY or claim reviewed permissions yet. No imagery acquired at this checkpoint.
- [CDVQA upstream](https://github.com/YZHJessica/CDVQA): provenance starting point, not proof of unrestricted redistribution.

## Remaining verification

Exact recovery, permissions/leakage audit, controlled measurements, temporal GeoTIFF workflow, CUDA smoke, training readiness and safe Git delivery remain. No accuracy improvement or new trained checkpoint claimed. See [resume state](EXECUTION_RESUME_STATE.md) for interruption recovery.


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
