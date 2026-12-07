# Complete model audit and verification — 2026-12-07

Overall scientific status: IN_PROGRESS. This document distinguishes software verification from independent model validation. The audit began at clean, synchronized commit `3fce705cb253c54c8ef2ea9e512a69d79867e9b7`.

## Model integrity and execution contracts

Both original checkpoint audits passed using `audit_checkpoint` with canonical absolute paths. An initial operator command containing `..` was correctly rejected as `UNSAFE_PATH`; resolving the operator path fixed the invocation without changing security code.

| Model | Checkpoint | Adapter SHA-256 |
|---|---|---|
| Optical V4 | checkpoint_04437 | 757e10ceec44e5d2e0b725cf7a8fb2d59882182e318e1020e7d3d0254bb47e1f |
| CDVQA V1 | checkpoint_16492 | 38f866240256638e90d9f55ff9b04c5756f2fd998640143a406e99110611d554 |

Base: HuggingFaceTB/SmolVLM-256M-Instruct; locally pinned serving revision `d039ab0d4b9311b617e8ffec1d06c8464364aeb3`. The original training base revision remains absent from the saved training sources. LoRA rank 8, alpha 16, q_proj/v_proj targets. Both saved processor/tokenizer/template contracts match the fixed registry hashes. CDVQA has an additional checkpoint manifest that verified; Optical lacks that optional manifest and is checked against the explicit pinned resource hashes.

The loader uses local safetensors, disables remote code/downloads, verifies all 168 applied adapter tensors against supplied weights, and never falls back to base-only inference. Notebook source inspection confirms BEFORE/image/AFTER/image/question ordering and matching prompt text. Saved RGB preparation uses no image splitting, longest edge 512, mean/std 0.5 and 64 image tokens per image. Greedy decoding uses one beam; Optical allows 192 output tokens, CDVQA 48. Unknown locations, areas and counts remain unverified generated claims.

Environment: Python 3.12.14, Node v24.21.0, torch 2.9.1+cpu; `torch.cuda.is_available()` returned false. GPU inference is BLOCKED in the installed environment. No CUDA packages, weights or datasets were downloaded. Available RAM at the initial snapshot was 1,716,633,600 bytes, not total machine RAM. Model tests run sequentially to avoid concurrent memory pressure. No unmeasured caching/precision optimization was introduced; per-job process isolation remains intact.

## Evaluation resources and validity

The supplied ZIP is still one unique pair (`02180.png`, im1 BEFORE and im2 AFTER), three annotation records and 16 questions. SHA-256 `fd754f830347ac191d0b66ca93ff0f703da5e2dea82b6b2e5040d7c26ac2231d`. Member safety, PNG decode, dimensions, hashes, role order and annotation joins verify internal consistency; the manifest is unsigned and does not independently authenticate download origin.

Recovered `0002_Train_images.json` contains 25,600 records and no exact filename `02180.png`. This is only a filename check against a historical recovered annotation file. Full training pixels and matching current split lineage are absent, so decoded-duplicate, near-duplicate and geographic independence remain unverified.

The Kaggle notebook expects `Val_images.json`, `Val_questions.json`, `Val_answers.json` and matching `im1/<file_name>` and `im2/<file_name>` images. The exact 400-question sample with all 255 unique pairs is not locally available. The reported 220/400 (55%) cannot be reproduced from this one-pair archive. Independent Optical V4 category accuracy, hallucination rates and split-contamination metrics also lack an authenticated held-out image/reference set. No accuracy is inferred from browser smoke questions.

## Implemented evaluation changes

`scripts/evaluate-cdvqa-subset.py` adds an explicit reversed-image control, raw/normalized exact match, per-question-type counts, binary confusion, precision/recall/F1, false-positive/negative rates, load time and generation latency summaries. Reversed controls are deliberately unscored: temporal question semantics cannot inherit original or identical-image references. Non-binary answers are recorded separately rather than silently folded into a binary confusion cell. Existing raw predictions and notebook normalization are preserved.

`tests/test_evaluation_metrics.py` covers confusion errors, non-binary responses, unscored controls, normalization and empty denominators. The focused evaluator/archive suite passed 13 tests. Raw controls do not apply identity-based answer rewriting. No preprocessing, prompt, decoding or checkpoint changes were justified by this audit.

Reproduction from repository root:

```powershell
& .\.venv\Scripts\python.exe scripts/evaluate-cdvqa-subset.py --zip ..\TrainingSources\satquery_cdvqa_validation_3pairs.zip --export .cache/lora-cdvqa-v1 --output .cache/<new-output-directory> --controls --reversed-control
& .\.venv\Scripts\python.exe -m pytest -q tests --tb=short
```

Outputs are create-only. Use a new output directory; preserve earlier evidence. The output contains private/local provenance and should not be committed wholesale.

## Application and geospatial boundaries

The normal launcher remains `scripts/start-local.ps1`, serving the built Next.js frontend and FastAPI with private sessions. Optical V4 and CDVQA use their distinct registry IDs; repeat questions reuse upload IDs. RGB identities, NoData, pair dates and grids are checked before model execution. An RGB-trained model is not a quantitative multispectral or SAR model. Arbitrary PNG/JPEG browser uploads remain rejected; operator benchmark evaluation is separate.

The genuine CDVQA PNG pair lacks the dated geospatial metadata required by the normal paired GUI. Therefore a genuine-pair GUI demonstration remains BLOCKED, while synthetic dated raster pairs can test actual adapter/API/browser plumbing without claiming scientific validation. No dates, CRS or imagery were invented to evade this restriction.

Secure owner-scoped storage, signed manifests, bounded workers, duplicate-job coalescing, referenced-image deletion protection, CSRF and fixed public errors remain unchanged. Cooperative memory monitoring is not OS-enforced hard sandbox isolation. No universal error-free or secure-public-deployment claim is made.

## Pending specialists

Recovered historical `0005_best_model.pt` hashes to `29f80e2b689476f22d0f695027984714c87460df80af22efea1d5c5ff95721fe`, matching its associated report. That report names SiameseChangeNet_v1, 1,280 training pairs plus 320 development pairs, and five epochs. It is not evidence for the requested 783,425-parameter Siamese U-Net with 1,599/400/968 splits. It remains an external, unapproved artifact; pickle contents were not executed. Its reported pixel F1 is not CDVQA answer accuracy. SAR/fusion and the requested pixel-change specialist remain unavailable and produce no fabricated outputs.

## R01–R18 traceability

Exact acceptance criteria in ISRO_REQUIREMENTS.md are unchanged. R02/R03 retain raster/benchmark-policy evidence. This audit contributes limited execution/evaluation evidence to R01/R04/R06/R08/R09/R10/R13/R14/R16/R18, without completing their broad scientific criteria. R05/R07/R11/R12 still lack verified grounding, joint optical–SAR reasoning and calibrated uncertainty. R15 retains existing report-download evidence only. R17 remains blocked on authorized unseen sensor products and evaluation. No requirement is upgraded solely because this document exists.

## Verification results

Fresh execution artifacts and final results are appended below after completion. Earlier results in other documents remain historical evidence, not substitutes for this audit.

### Fresh genuine CDVQA and controls

All 64 requested generations executed successfully; zero execution failures and zero non-binary responses. Raw and normalized temporal exact match are both **15/16 (93.75%)** on this single correlated scene, all questions type change_or_not. Confusion: TP=9, TN=6, FP=1, FN=0; precision=0.9, recall=1.0, F1=0.947368, FPR=1/7 (14.2857%), FNR=0. Q7 remains the false positive. These are sample descriptions, not overall accuracy or a comparison with the 400-question 55% baseline.

BEFORE/BEFORE and AFTER/AFTER each produced 10 false positives out of 16 no-change controls (62.5%); 6/16 correct. Reversed images were unscored. All 16 raw answers were unchanged across each control variant relative to the genuine temporal run. This is direct evidence of poor image sensitivity on these questions; it does not establish a universal causal explanation for all model behavior. No answer rewriting or learned-accuracy mitigation is claimed.

Adapter load: 54.917 s; total evaluator time: 292.649 s. Generation-only temporal latency: mean 3.565 s, minimum 2.948 s, maximum 5.163 s. BEFORE/BEFORE mean 3.576 s; AFTER/AFTER 3.689 s; reversed 3.700 s. These are warm-model generation measurements, not HTTP end-to-end timings, memory peaks or GPU benchmarks. No performance improvement claim.

Evidence: `.cache/model-audit-20261207-cdvqa/{audit.json,predictions.jsonl,report.json}`; input/checkpoint sources unchanged.

### Fresh real-weight browser execution

`node lora-browser-smoke.mjs` passed four genuine adapter jobs with zero page errors in `.cache/lora-browser-1796584034082/`. Optical questions reused one uploaded real RGB scene (historical training imagery, not an independent evaluation example): vegetation answer `yes` (3.994 s generation); description generation 10.096 s. That description asserted Finland, summer, climate and square-metre areas without verified supporting metadata. Those are unsupported model claims, not measurements. CDVQA consumed both ordered synthetic technical images and returned `yes` (8.595 s) and `green` (8.939 s). These outputs verify plumbing, not scientific correctness. No answers were corrected or hidden.

Screenshots retained privately in that evidence directory: `optical-result.png`, `cdvqa-technical-result.png`, `mobile-result.png`. They are not republished because source imagery redistribution permissions have not been established.

### Fresh supported-launcher verification

`node actual-launch-smoke.mjs` passed the real `scripts/start-local.ps1` launch path and all 19 routes, with zero unexpected page/console/HTTP errors. `.cache/actual-launch-1796584184352/evidence.json` records original RGB.byte.tif rejection as INPUT_NODATA, successful genuine RGB.valid-crop.tif upload/preview, repeated Optical V4 answers `no` for vegetation and buildings, and corrupt/expired-session upload errors. Generation times were 4.109 s and 4.399 s. These two results have no independent reference labels. The original full raster remains valid for inspection; inference correctly requires a valid RGB view.

Private screenshot `optical-geotiff-result.png` was visually inspected alongside the labelled synthetic temporal browser screenshot. Neither was altered.

### Final regression and recovered execution evidence

The interrupted command chain completed after inference. Its original terminal session was no longer resumable (`Unknown process id 61735`); durable artifacts were inspected rather than rerunning completed tests. JUnit `.cache/model-audit-20261207/regression.xml` records **487 tests, zero failures, zero errors, zero skips**, 377.386 seconds. The three added metric tests increase the prior 484-test baseline. The separate evaluator/archive run passed 13 tests. TypeScript and Next.js production build passed during this audit; dependency consistency was reconfirmed after recovery (`No broken requirements found`). `git diff --check` passed.

Responsive browser evidence: `.cache/browser-1796584660042/`, 19 routes at five widths (95 checks), saved history, reports, upload/preview, source downloads and session transitions. The sequential command only starts the following UX test if this browser command exits zero; that following run completed and wrote PASS. Five-module evidence `.cache/analysis-ux-1796584697410/evidence.json` records all five modules, metadata tools, three viewport widths each, safe deletion, retained preview protection, selection persistence and interrupted submission recovery, with zero page errors. Its isolated fixture store intentionally contains no approved models; actual model execution is covered by the separate real-weight run above.

No application integration failure was reproduced by these fresh checks. Evaluation reporting gaps were fixed; learned false positives and unsupported Optical descriptions remain unresolved. Scientific status is PARTIAL PASS, not an error-free or independently validated model claim.

### Changed files and publication boundary

- scripts/evaluate-cdvqa-subset.py: reversed controls and explicit scoring/performance summaries.
- tests/test_evaluation_metrics.py: three meaningful metric correctness tests.
- docs/COMPLETE_MODEL_AUDIT_AND_VERIFICATION.md: audit, execution results, limitations and reproduction.
- docs/ARCHITECTURE.md: link offline evaluation boundaries to the existing serving architecture.
- docs/ISRO_REQUIREMENTS.md: add evidence without changing R01–R18 acceptance.
- PROJECT_PROGRESS.md: record this completed engineering audit and unresolved scientific prerequisites.

Original model weights, base cache, training notebooks, validation archive, private configuration and historical evidence are preserved. No training, downloads, precision changes, public deployment or benchmark answer rewriting occurred. Private runtime stores, screenshots and evaluation artifacts remain ignored. Safe source/tests/documentation alone are eligible for the authorized individual commits and normal GitHub push.

### Manual retest and next action

Run `& 'E:\SatQuery-AI\SatQuery-AI\scripts\start-local.ps1'`. Use its authenticated browser. On Optical Analysis upload the existing `.cache/optical-valid-20261120/RGB.valid-crop.tif`, ask a question, then ask another without re-uploading. Treat the answers as uncalibrated research predictions. The original RGB.byte.tif can be inspected but its NoData view is rejected for inference.

For a scientific temporal GUI test, obtain genuine ordered RGB GeoTIFFs with compatible grids and verified acquisition dates. Until then use the supplied PNG pair only through the bounded benchmark CLI above. Do not invent metadata. Next scientific work requires the exact held-out optical/CDVQA manifests and imagery, independently verified split/duplicate checks, and improved training data for image-sensitive temporal reasoning; retraining is not performed by this audit. GPU work requires a separately approved compatible environment. SAR/fusion/CD-V1 approval and calibration/grounding remain separate prerequisites.
