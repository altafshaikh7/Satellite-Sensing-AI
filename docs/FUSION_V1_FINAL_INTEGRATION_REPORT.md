# Fusion V1 integration — 2026-12-13

## Scope and identity

Private experimental research prototype for SIH 26167. Baseline main 5db3bd1 was clean. The existing Next.js static export, FastAPI local session, owned uploads, immutable model registration, signed workflow records, worker slots, trace/history and JSON reports were used. No retraining, merging, public deployment, checkpoint replacement or scientific acceptance.

- Model satquery-fusion-v1, version 1.0.0, checkpoint 3612, SmolVLM-500M-Instruct revision 753c1752602b5e739af7a7fa6947a635051897a3 plus trained LoRA.
- Adapter ae7fcbd18f293af93b26c88371c57088feba1f2be934d84b0e415ae0f2b99633.
- Standalone manifest b72194255ead63a5d46448e32a506773faf49f5d23696c6f029643c23605155f. SHA-256 checks matched 31/31 files before and after inference. Standalone ZIP f264ec2c681b305490c9db249f522734023254a9e2f594d77ee2c2e6a37d8ec5 matched separately. Prior standalone reports recorded 144 verified adapter tensors. This integration rehashed the files rather than repeating training/evaluation.
- Local contract 8f5a13d4913d078b077adff727d742ae250f37cabe82ee9fffa241244439a87c. Relative import with traversal refused; absolute path succeeded. Scope of approval is private experimental inference requested by the owner, not redistribution. Original release flags are unmodified.

## Execution and evidence

See [vertical architecture](ARCHITECTURE.md), [operator instructions](LOCAL_APPLICATION.md#fusion-v1-private-installation) and [registry notes](MODEL_INTEGRATION.md). The parent keeps one offline Fusion worker. Only encoded pixel bytes, question and task are sent over dedicated stdio after normal leased-worker checks. Local private workspace exchange files are removed after use. Data order: optical first, SAR second; third SAR byte = floor((uint16(VV)+VH)/2), never a physical band. No calibration, interpolation or resizing of uploaded rasters. The original release chat template, deterministic generation and 128 image tokens are preserved. Limits are 24 generated tokens for binary, MCQ and diagnostic, 96 for both caption modes. Answer text is recorded verbatim; no fake grounding or confidence.

Actual Edge runs via the loopback launcher (time in seconds from button click to run response, including admission). Fusion used the supplied **synthetic** encoded fixture TIFFs; no reviewed genuine encoded optical/SAR pair was identified in the private Fusion test inventory. The first four questions matched the previous device-specific standalone answers. Official caption additionally exercised the 96-token route with the same caption question, without an independent baseline.

| Task | CPU | CUDA | Generated text on both devices |
|---|---:|---:|---|
| Binary | 35.980 | 23.539 | no |
| MCQ | 10.200 | 4.670 | a |
| Diagnostic | 10.017 | 4.836 | optical high, sar high |
| Caption | 12.042 | 5.908 | Mapped land-cover classes include Coniferous forest; Inland wetlands. |
| Official caption | 11.817 | 5.289 | Mapped land-cover classes include Coniferous forest; Inland wetlands. |

**Diagnostic failure:** encoded green mean 125.6254 ≥ 104; encoded VV mean 126.7225 < 141. Correct diagnostic is optical high, SAR low. Model incorrectly called SAR high. Standalone parity does not imply scientific validity. No actual forest or wetland labels exist for the synthetic pixels.

Both sessions selected the Fusion route, uploaded two files, checked previews, loading and raw answer rendering, reused the same process for four follow-ups, downloaded JSON, reopened history, removed and replaced the SAR selection and rejected a shifted grid. Tested 390, 768 and 1440 widths. Peak Fusion CUDA allocation 1,103,024,128 bytes (PyTorch allocator, not total VRAM). CUDA then switched to the private Phase O/P inputs: Optical V4 "no" (vegetation), CDVQA V1 "yes" (building areas changed), CD-V1 55,541 predicted changed pixels and three hash-checked downloads, SAR-V1 "annual crop". The SAR example is a prior held-out patch converted to TIFF. These are execution checks, not five new scientific evaluations.

Local evidence directories beneath ignored .cache (never publish session captures):
- fusion-cpu-1797177046211: PASS, five jobs, eight readable PNGs.
- fusion-cuda-1797177175748: PASS, nine jobs, 14 readable PNGs including rendered change artifacts. See 1-fusion.png through 5-fusion.png, fusion-390.png, fusion-768.png, fusion-1440.png and 6-optical.png through 9-sar.png.
- browser-1797177043579: 19 routes × five widths, zero browser errors. analysis-ux-1797177103694: five unavailable-model workflows, selection/deletion and interruption recovery.
- fusion-v1/api.log: private temporary two-user FastAPI TestClient with synthetic plain TIFFs. Missing confirmation blocked, unauthenticated 401, cross-owner 404, actual running job cancellation acknowledged and worker terminated. New confirmed job produced "no"; verified task alignment, exchange cleanup and no vault root in the report.
- fusion-v1/lifecycle.log: standalone worker supervisor deadline and cancellation signals reaped real processes; restarted on verified three-band SAR, returned "no", then shutdown and temporary cleanup passed. No forced GPU exhaustion, OS isolation or concurrent multi-server load test. CUDA OOM fallback is opt-in and unexercised.

## Failures retained

1. First Fusion CPU run 1797176883583 failed during AutoProcessor import. PyTorch attempted Unix pwd on Windows after the restricted environment omitted USERNAME. Restoring that single key resolved the failure.
2. Default sandbox temp paths caused Windows lock-file creation failures (431 passed, 75 failed, 40 errors). A short fresh repository-local basetemp yielded 545 passes and one actual regression. The CUDA refusal test passed no model card; the new conditional accessed adapter_id before refusing unavailable CUDA. Fixed null-safe gating. Original test and 14 new tests passed together, no weakened assertions.
3. No npm lint script existed. Pinned standalone Oxlint initially flagged two unused imports. Removed both; 40 files, 0 errors and 0 warnings. TypeScript and Next.js 16.4.6 production build succeeded, including the final CSS cleanup. pip check in all three interpreters reported no broken requirements.

## Scientific boundary

Reported independent benchmark, not rerun: 1,082 pairs, 8,831 native questions, 6,144 ablation assignments, 970 official captions and 15,433 unique predictions. Overall VQA 51.69%, binary 60.22%, MCQ 36.76%, paired native VQA 48.24%, paired joint diagnostic 43.36%, official caption token F1 9.97% and ROUGE-L F1 7.33%. These are not confidence scores. No established superiority over single modalities, semantic caption verification, hallucination rate, calibrated uncertainty, arbitrary raw TIFF support or unseen ISRO sensor validation. Grid matching and user-confirmed order cannot establish physical registration. Earlier optical hallucinations, CDVQA false positives, SAR confusion and CD threshold differences remain documented in [four-model evidence](FOUR_MODEL_END_TO_END_VERIFICATION.md).


## Reproduction

Start in the repository root with the [approved local setup](LOCAL_APPLICATION.md#fusion-v1-private-installation). For manual use run just one start-local command. For automation the Node harness starts and stops its own launcher. Use a new short, disposable pytest base directory on each run.

```powershell
& .\scripts\start-local.ps1 -Device cpu
# alternatively:
& .\scripts\start-local.ps1 -Device cuda
# after stopping manual launch:
& .\.venv\Scripts\python.exe scripts/verify-fusion-worker.py
& .\.venv\Scripts\python.exe -m pytest -q tests --basetemp=.cache/fusion-v1/new-test-run --tb=short
$env:SATQUERY_FUSION_TESTS=(Resolve-Path '..\SatQuery-ModelVault\Fusion-V1\local_tests').Path
Set-Location apps/web
npm.cmd run typecheck
npm.cmd run build
npm.cmd exec --yes --package=oxlint@1.30.0 -- oxlint app components features lib *.mjs
node browser-smoke.mjs
node analysis-ux-smoke.mjs
$fixtures=@('../../.cache/phase-p/sar_sample_a.tif','../../.cache/phase-p/sar_sample_b.tif','../../.cache/phase-p/large/before.tif','../../.cache/phase-p/large/after.tif')
node three-model-smoke.mjs ../../.cache/phase-o/second-window/before.tif ../../.cache/phase-o/second-window/after.tif cpu @fixtures
node three-model-smoke.mjs ../../.cache/phase-o/second-window/before.tif ../../.cache/phase-o/second-window/after.tif cuda @fixtures
```

The harness requires private inputs and Edge, writes local session material to ignored .cache and creates real retained analyses. Do not share evidence directories wholesale.

## Files

Created: .env.example; backend/app/ai/{fusion,fusion_release,fusion_worker,fusion_pool}.py; tests/test_fusion.py; scripts/verify-fusion-worker.py; docs/FUSION_V1_INTEGRATION_PROGRESS.md and this report.

Modified: .gitignore, README.md, PROJECT_PROGRESS.md; backend/app/{public_errors,service,schemas/models,pipeline/runner,ai/preprocessing,ai/registry,ai/runtime}.py; apps/web/features/{analysis.tsx,analysis.css,catalog.tsx,workspace.tsx}; apps/web/three-model-smoke.mjs; docs/{ARCHITECTURE,ISRO_REQUIREMENTS,LOCAL_APPLICATION,MODEL_INTEGRATION,EXECUTION_RESUME_STATE}.md. Private registrations, test logs and screenshots excluded.

### Fusion V1 — 2026-12-13 final verification

VERIFIED for experimental private application execution; R07 and scientific acceptance remain IN_PROGRESS. Five trained specialists ran through Edge and FastAPI on CUDA. Fusion checkpoint 3612 also ran on CPU. Final pytest (-q tests --basetemp=.cache/fusion-v1/t4 --tb=short --junitxml=.cache/fusion-v1/final.xml): 560 passed, 0 failed/errors/skipped, 5 warnings (duplicate ZIP and four unreferenced fixtures), 327.62 s. TypeScript, production build, pinned Oxlint (40 files, no warnings/errors), all three pip checks, 95 responsive checks and five isolated UX modules passed. The full regression includes the 14 new Fusion tests.

Final CPU .cache/fusion-cpu-1797177555781 PASS (five real jobs on final build, no HTTP or page errors); CUDA .cache/fusion-cuda-1797177175748 PASS (nine jobs before final checkbox styling and unused import cleanup). Earlier successful CPU 1797177046211 also retained. 31 release files rehashed after the last run. Confirmed real cancellation, recovery, private report ownership and cleanup. No additional training or weight changes. Do not reimport existing private registration. The integration run did not publish code or deploy the application.

Synthetic Fusion diagnostic VV classified high despite measured mean 126.7225 below 141. No approved real encoded Fusion pair found; next scientific action is independent permission-reviewed paired validation and ablation testing, not a production release. Earlier model limitations remain. See FUSION_V1_FINAL_INTEGRATION_REPORT.md for file inventory, procedures, timings, failed attempts and limitations.

Final-build screenshots are private and excluded from Git. The operator verified three PNGs (1440 × 2181, 768 × 2151 and 390 × 2791) showing synthetic inputs and genuine model output.
