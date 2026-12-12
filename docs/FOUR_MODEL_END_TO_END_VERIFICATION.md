

## Phase P — 2026-12-12

IN_PROGRESS. Recovered clean 931dee2 and all four Phase O receipts. Checked the existing launcher, model cards, private SAR release, preprocessing and separate CUDA environment. Next verify bounded tiling, explicit device selection, private SAR loader and actual browser execution. Preserve all earlier results.

### Phase P private runtime checkpoint

IN_PROGRESS on main after 931dee2. Both interpreters ran .cache/phase-p/probe.py with cpu and cuda respectively (exit 0, cpu1.log and cuda1.log). Both matched release generations on two byte-preserving TIFF conversions. Annual crop correct, forest misclassified as herbaceous vegetation. Private export and local import-model succeeded with contract fccb7ae21d4eb6ecc4ce8567b6306c46b68b7740cede3d39e842e308fec732c8. Do not reimport. Application changes cover ai/sar.py, sar_export, preprocessing, registry, runtime, change, lora, service, start-local, analysis, change-result and three-model-smoke. Typecheck and build returned 0. pytest tests/test_sar_integration.py tests/test_change_integration.py returned 0 with 36 passes. Inspect .cache/four-model-*/evidence.json and .cache/phase-p/reg1.log next. CPU browser, complete GPU workflows, regressions, final docs and individual Git delivery pending. No calibration or redistribution approval.

### Phase P switching checkpoint

IN_PROGRESS. Private .cache/four-model-cuda-1797052417822/evidence.json records the eight requested switches with six uploads and correct CUDA device, adapter and source identities. .cache/phase-p/check.py verified both downloaded grids, hashes and overlay blends. .cache/phase-p/tiles.py passed the CPU overlap, repeat and missing-tile checks. From apps/web, node browser-smoke.mjs and node analysis-ux-smoke.mjs both exited 0 (95 viewport checks and five modules). Both environments passed pip check. Additional SAR refusal tests brought the dedicated file to 26 passes. Git fetch returned 0, divergence 0/0 before new commits. Resume from the actual evidence files. Check remaining CUDA reports, build with the added sensor readout, run CPU browser and final pytest, then review and publish safe files.

### December 12 recovery after CUDA verification

CUDA evidence .cache/four-model-cuda-1797052417822/evidence.json ended PASS with 10 real jobs, six artifact downloads, 13 routes and no page or HTTP errors. .cache/phase-p/reg2.xml records 546 passed, zero failures, errors or skips in 437.55 s. TypeScript and production build passed with the final sensor readout. Final responsive and isolated UX runs exited 0 in .cache/browser-1797057160503 and .cache/analysis-ux-1797057204916. First 12 single-file commits end at 3c0294c3b. Check .cache/four-model-cpu-1797057134238/evidence.json for the ongoing CPU sequence. Keep .cache/phase-p/commits.json as the private publication ledger.

### Reproduction and verification boundaries

On the private installation, open PowerShell in the repository. These commands assume an existing reviewed registry, two environments and six private input files. The GPU script uses the same arguments with cuda replacing cpu. Run one session at a time.

```powershell
& .\.venv\Scripts\python.exe -m pip check
& .\.cache\gpu-env\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m pytest -q tests --tb=short
Set-Location apps/web
npm run typecheck
npm run build
node browser-smoke.mjs
node analysis-ux-smoke.mjs
node three-model-smoke.mjs ../../.cache/phase-o/second-window/before.tif ../../.cache/phase-o/second-window/after.tif cpu ../../.cache/phase-p/sar_sample_a.tif ../../.cache/phase-p/sar_sample_b.tif ../../.cache/phase-p/large/before.tif ../../.cache/phase-p/large/after.tif
node three-model-smoke.mjs ../../.cache/phase-o/second-window/before.tif ../../.cache/phase-o/second-window/after.tif cuda ../../.cache/phase-p/sar_sample_a.tif ../../.cache/phase-p/sar_sample_b.tif ../../.cache/phase-p/large/before.tif ../../.cache/phase-p/large/after.tif
```

Browser jobs use the Windows launcher on an ephemeral loopback port, an authenticated Edge session and the actual static export. Results and private launch URLs are excluded from Git. The original two-path and replay modes of the smoke harness remain supported. Check local setup and manual UI steps in [LOCAL_APPLICATION](LOCAL_APPLICATION.md).

The final Python command also used `--basetemp=.cache/phase-p/t2 --junitxml=.cache/phase-p/reg2.xml` with output in reg2.log. Use a fresh test directory when repeating it. The first run before the additional six negative checks passed 540 tests. Final count 546 passed, 0 failed, 0 skipped. Warnings were a deliberately duplicated ZIP manifest and an unreferenced benchmark PNG. The suites exercised ownership, CSRF, signed cancellation, output separation, process death, timeout, real memory-budget termination and concurrent admission. No deliberate physical GPU exhaustion or concurrent multi-model GPU stress test was performed. The runtime requires a single CUDA worker slot. Hardware was an RTX 2050 with 4096 MiB, driver 581.86. Python 3.12.14, PyTorch 2.9.1+cpu or 2.9.1+cu126, transformers 5.22.2, peft 0.21.2, safetensors 0.8.0, NumPy 2.5.4 and Rasterio 1.5.2. Next.js 16.4.6 generated 21 static pages including framework routes. The responsive harness visited 19 application routes at five widths with no browser errors. The isolated five-module run exercised controls, source retention, deletion, double-click prevention and lost-submit recovery. These isolated checks do not count as model inference.

### Evidence limits and next scientific work

No independent calibration/evaluation split with verified permission was available. Keep model uncertainty uncalibrated. For binary change, reserve separate geographies and dates for fitting a temperature and for evaluation. Preserve valid-pixel logits in a separately reviewed research run, then report reliability diagrams, ECE, Brier score, IoU and per-scene error on the untouched partition. For VQA, evaluate answer correctness and abstention by task with matched and swapped controls. Do not infer correctness from token probability. The current application exports predicted masks and raw answers, not calibrated probabilities. Resolve SECOND rights, collect independent reference masks and validate sensor transfer before claiming broader effectiveness. Preserve the SAR holdout for evaluation. Do not tune thresholds on these examples.

### Five-model audit and artifact preservation

| Specialist | Original trained artifact | Private installed capability | Remaining limitation |
|---|---|---|---|
| Optical V4 | checkpoint_04437 | Single optical VQA | Hallucinated geography, climate, season and extent. Unsafe as measurements. |
| CDVQA V1 | checkpoint_16492 | Dated ordered question answering | Known false changes, weak sensitivity to image swaps. |
| CD-V1 | release_v1 | Binary segmentation on native aligned RGB tiles | One or two device-dependent pixel differences in tested grids. No external accuracy claim. |
| SAR-V1 | checkpoint_00702 | Single Sentinel-1 dual-polarization patch VQA | Forest classification error, weak historical water recall. |
| Optical–SAR Fusion | No verified trained release found | Unavailable | Need authorized paired co-registered inputs, a trained release with provenance and review, and both-modality ablation tests. |

The four original source hashes were rechecked against both application runs. Optical 757e10ceec44e5d2e0b725cf7a8fb2d59882182e318e1020e7d3d0254bb47e1f, CDVQA 38f866240256638e90d9f55ff9b04c5756f2fd998640143a406e99110611d554, CD-V1 b6ccae6dc5348cbdae7534ff42019e0a972ec3c8926fd7b4b3b5776e3e70d495 (source for the reviewed safe derivative), SAR 907a17112c1c5e18e2e120898ef016bffc994a6015950c6208e194e8d15cfcbd. Rechecking all 78 SAR entries against the pinned manifest passed. No original models, training data or approval files are in the publication list. The optical and temporal jobs consumed 64 and 128 image tokens respectively. Correct input order and token counts do not establish visual reasoning. The uninterpretable generated strings and unsupported Finland claim are retained as errors.

### Final Phase O/P verification - 2026-12-12 (supersedes interim checkpoints)

VERIFIED for private application execution only. Scientific validation remains PARTIAL. Four trained specialists integrated and tested on both devices: Optical V4, CDVQA V1, CD-V1 and SAR-V1. Fusion remains unavailable and outside scope. No retraining or original weight changes.

The CPU run `.cache/four-model-cpu-1797057134238/evidence.json` ended PASS (12 jobs); CUDA `.cache/four-model-cuda-1797052417822/evidence.json` ended PASS (10). Each checked 13 routes, history and reports, six downloads and reversed chronology refusal with no recorded HTTP or page errors. CPU additionally verified two follow-ups reusing the SAR upload and tiled history with anonymous access denied (401). `.venv/Scripts/python.exe .cache/phase-p/verify_runs.py` checked job identities, devices, matching questions, model and preprocessing hashes. CUDA ran before the final sensor readout and planner I/O optimization. Final CPU and responsive checks used the updated build.

Final regression: 546 passed, 0 failed/errors/skipped, two warnings (duplicate ZIP fixture and missing georeferencing), 437.55 s. Both pip checks, TypeScript, production build, 95 responsive checks and five analysis UX workflows passed. Commands are above and raw outputs below. No GPU exhaustion or parallel load claim. Optical invented location and extent; temporal VQA has false positives and unusable text; SAR misclassified forest; binary masks differ slightly between devices. Independent holdouts, reference masks, calibration, transfer evaluation and SECOND rights remain unresolved. No public model or dataset distribution.

Publication base: `931dee22dd260aa0a8c52bc553c772c2ad3e6c18`. Use the ignored `.cache/phase-p/commits.json` and `publication.md` for per-file history and `delivery.json` for post-push verification. If interrupted, fetch origin and check `git rev-list --left-right --count HEAD...origin/main` before any retry. Do not repeat import or training.

### Matched application jobs, December 12

Times below run from the Analyze click to the run response in seconds, including planning, signed admission, model validation and worker startup. Peak bytes reflect the PyTorch CUDA allocator. The tests ran at different times and host loads. Do not interpret them as an isolated speed benchmark. The first eight rows use the requested switch order. The final CPU run added two same-upload SAR questions after the matched ten. The GPU session preceded a file tag readout and planner I/O optimization. The final build was used for CPU and responsive testing.

| Job | CPU seconds | CUDA seconds | Peak CUDA bytes | CPU output | CUDA output |
|---|---:|---:|---:|---|---|
| 1 optical | 46.81 | 53.57 | 1113428992 | no | no |
| 2 change-vqa | 25.27 | 76.73 | 1160109568 | yes | yes |
| 3 change-detection | 5.94 | 24.62 | 229678592 | 55543 changed | 55541 changed |
| 4 sar | 23.85 | 52.95 | 1178652672 | annual crop | annual crop |
| 5 optical | 18.94 | 46.17 | 1113428992 | no | no |
| 6 sar | 28.46 | 47.74 | 1178652672 | herbaceous vegetation | herbaceous vegetation |
| 7 change-detection | 8.79 | 18.74 | 230727168 | 119786 changed | 119787 changed |
| 8 change-vqa | 54.51 | 49.39 | 1160109568 | NVG_surface | NVG_surface |
| 9 optical | 48.58 | 54.68 | 1113428992 | This satellite image, captured during the summer in Finland, showcases a landscape area of approximately 1,440,000 square meters, characterized by its predominantly flat landscape, including no visible trees or shrubs, and a large area of arable land, spanning around 1,440,000 square meters, in the "temperate, no dry season, warm summer" climate zone. | This satellite image, captured during the summer in Finland, showcases a landscape area of approximately 1,440,000 square meters, characterized by its predominantly flat landscape, including no visible trees or shrubs, and a large area of arable land, spanning around 1,440,000 square meters, in the "temperate, no dry season, warm summer" climate zone. |
| 10 optical | 39.15 | 37.28 | 1113428992 | surenote | surenote |
| 11 sar | 47.23 | - | - | no | Not run in browser |
| 12 sar | 47.53 | - | - | Cannot reliably determine from this SAR image alone. | Not run in browser |

Question key (job numbers above):

- 1: Is there vegetation in the image?
- 2: Have the areas of buildings changed in the first image?
- 3 and 7: binary change masks without text, native and tiled respectively.
- 4 and 6: What is the primary scene category in this SAR image? Annual crop was correct; forest was incorrect.
- 5: Are there buildings in the image?
- 8: What type of change is the largest?
- 9: Describe this satellite image. The source is California, October 22, 2018. The Finland and summer claims are wrong; the generated climate and area are unsupported.
- 10: What country is this image in and what is its area?
- 11 and 12: Is this a forest? / What country is this scene in? Both use the annual crop patch.

Jobs 8 and 10 did not produce usable answers. Agreement across devices cannot establish correctness. Counts in jobs 3 and 7 are predicted pixels, not surveyed changes.
