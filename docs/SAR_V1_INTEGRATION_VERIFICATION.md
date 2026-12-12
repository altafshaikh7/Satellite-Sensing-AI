

## Phase P — 2026-12-12

IN_PROGRESS. Recovered clean 931dee2 and all four Phase O receipts. Checked the existing launcher, model cards, private SAR release, preprocessing and separate CUDA environment. Next verify bounded tiling, explicit device selection, private SAR loader and actual browser execution. Preserve all earlier results.

### Phase P private runtime checkpoint

IN_PROGRESS on main after 931dee2. Both interpreters ran .cache/phase-p/probe.py with cpu and cuda respectively (exit 0, cpu1.log and cuda1.log). Both matched release generations on two byte-preserving TIFF conversions. Annual crop correct, forest misclassified as herbaceous vegetation. Private export and local import-model succeeded with contract fccb7ae21d4eb6ecc4ce8567b6306c46b68b7740cede3d39e842e308fec732c8. Do not reimport. Application changes cover ai/sar.py, sar_export, preprocessing, registry, runtime, change, lora, service, start-local, analysis, change-result and three-model-smoke. Typecheck and build returned 0. pytest tests/test_sar_integration.py tests/test_change_integration.py returned 0 with 36 passes. Inspect .cache/four-model-*/evidence.json and .cache/phase-p/reg1.log next. CPU browser, complete GPU workflows, regressions, final docs and individual Git delivery pending. No calibration or redistribution approval.

### Release and trust boundary

The private release contains SmolVLM-500M-Instruct, revision 753c1752602b5e739af7a7fa6947a635051897a3, base SHA-256 d05b567eeaf534e83d375551f068ed57b5f52d37c657197f644af5ef9db091a2. Training run v2 checkpoint_00702, adapter SHA-256 907a17112c1c5e18e2e120898ef016bffc994a6015950c6208e194e8d15cfcbd. Release evidence records 2,302 updates and 27,693 exposures across runs. All 78 release entries matched recorded lengths and SHA-256. ZIP CRC check passed. Pinned inventory digest 00b4dc353b6be3636992b97b6790f20c546ca9fa894080f190f2fe22848e6cdb. Registry ID satquery-sar-v1 1.0.0, sar_lora_v1, sar_interpretation. Only data files in the exact allowlist enter the loader. The pinned template is stored as text. Local-only Transformers loads 507,482,304 base parameters. PEFT must reproduce all 274 saved finite tensors. No vault Python, pickle fallback, model download or retraining.

Use the CPU environment to run `python -m backend.app.ai.sar_export --source ABSOLUTE_RELEASE_DIRECTORY --destination NEW_PRIVATE_DIRECTORY`. This creates a pending record only. An authorized operator must review source rights, trusted provenance, trained export and actual adapter execution before `python -m backend.app.local import-model --source RESOURCES --manifest METADATA_JSON --approval PRIVATE_REVIEW_JSON`. The installed local release already has this record. Never publish the approval, weights or samples. Scope is private academic research. Release provenance identifies [EuroSAT-SAR](https://huggingface.co/datasets/wangyi111/EuroSAT-SAR) revision 0c8997d72b71af1ff162e33ab0bce265d9430083 (MIT per provenance) and [ONERA](https://huggingface.co/datasets/ONERA/S1_GRD_LC) b4204879b54fa7783c7a768770db4f014d6baafe (README CC BY-SA 4.0, API other). Resolve redistribution rights separately.

### Scientific input and output

One 64 by 64 TIFF or GeoTIFF. MODALITY=sar, PLATFORM=Sentinel-1, Sentinel-1A or Sentinel-1B, PRODUCT=EuroSAT-SAR or S1_GRD_LC, RADIOMETRIC_UNIT=dB. Band descriptions or polarization tags must state VV followed by VH. Both bands must be finite float32, scale 1, offset 0, no invalid pixels. No raw complex data, amplitude, intensity conversion, resampling, sensor inference, calibration, tiling or unsupported polarization. Tags are declarations. Verify acquisition and native scale upstream. Neither date, orbit, geotransform nor physical resolution is supplied with the two private arrays. The derived TIFFs carry their known product metadata only. A displayed preview is separate from inference.

The pinned sar_preprocessing_v1 produces VV, VH and VV minus VH. A floor sample at -70 dB within 0.0001 replaces the difference with the training median. Apply fixed channel lows and highs from normalization_config.json, clip to [0,1], round to uint8 after scaling by 255. One image then user text in the release chat template, generation prompt enabled, left padding, 512 square processor tensor, 64 image tokens, greedy generation up to 48 new tokens. Raw text only. No measured spatial quantities, grounding, validated caption task or calibrated confidence.

### Private holdout regression, December 12

Identical CPU FP32 and CUDA FP16 answers for the same prompts on different pixels. The two smoke samples were selected in advance. Matching the package regression answers is distinct from matching labels.

| Source | Composite SHA-256 | Reference | Primary scene answer | Is this a forest? |
|---|---|---|---|---|
| AnnualCrop_2666 | 5f17cc6807038f2e2ca0a8702ad002bbbe15455af1b258d5d5b615c1c21341df | annual crop | annual crop | no |
| Forest_2858 | 82b21b483d147c63aadff1aa200b9743c8fcf8988ffdb546e92cfcc182be1a8e | forest | herbaceous vegetation | yes |

The exact category prompt was "What is the primary scene category in this SAR image?" One of two matches the supplied label. Changing only the patch changed both category and binary responses. The forest answer conflicts with the category. Both answered "Cannot reliably determine from this SAR image alone." to "What country is this scene in?" The application rejects question-only requests. This does not prove general refusal or visual grounding. Historical balanced holdout results from MODEL_CARD are 531/800 overall (66.375%), 431/700 grounded (61.57%), 275/352 image controls, 11.36% swapped and 112/176 both correct. Positive permanent-water recall was 0/8. No independent repeat of the full evaluation.

### Phase P switching checkpoint

IN_PROGRESS. Private .cache/four-model-cuda-1797052417822/evidence.json records the eight requested switches with six uploads and correct CUDA device, adapter and source identities. .cache/phase-p/check.py verified both downloaded grids, hashes and overlay blends. .cache/phase-p/tiles.py passed the CPU overlap, repeat and missing-tile checks. From apps/web, node browser-smoke.mjs and node analysis-ux-smoke.mjs both exited 0 (95 viewport checks and five modules). Both environments passed pip check. Additional SAR refusal tests brought the dedicated file to 26 passes. Git fetch returned 0, divergence 0/0 before new commits. Resume from the actual evidence files. Check remaining CUDA reports, build with the added sensor readout, run CPU browser and final pytest, then review and publish safe files.

### December 12 recovery after CUDA verification

CUDA evidence .cache/four-model-cuda-1797052417822/evidence.json ended PASS with 10 real jobs, six artifact downloads, 13 routes and no page or HTTP errors. .cache/phase-p/reg2.xml records 546 passed, zero failures, errors or skips in 437.55 s. TypeScript and production build passed with the final sensor readout. Final responsive and isolated UX runs exited 0 in .cache/browser-1797057160503 and .cache/analysis-ux-1797057204916. First 12 single-file commits end at 3c0294c3b. Check .cache/four-model-cpu-1797057134238/evidence.json for the ongoing CPU sequence. Keep .cache/phase-p/commits.json as the private publication ledger.

### Additional timing and security evidence

Private probes `.venv/Scripts/python.exe .cache/phase-p/probe.py cpu` and `.cache/gpu-env/Scripts/python.exe .cache/phase-p/probe.py cuda` used one adapter instance per process and three prompts on each patch. First category generation took 5.888 s on CPU and 2.981 s on CUDA. The other patch's category question later took 7.798 s and 1.832 s respectively. These are generation times with different images, not identical-input benchmarks or a guaranteed speedup. Application times include fresh workers and artifact verification. See [four-model application evidence](FOUR_MODEL_END_TO_END_VERIFICATION.md).

The focused SAR tests include missing questions and images, corrupt TIFF, incompatible modality and dimensions, units, scale, NoData, missing metadata, non-finite inputs, absent base or adapter, conflicting polarization, manifest change and CUDA refusal with cleanup. The GPU-unavailable test exercises the refusal branch. Actual CUDA generation used an RTX 2050. Production execution requires reviewed registration and the complete pinned inventory. The two source arrays remain in the private release. To reproduce their TIFF packaging, verify each NPY digest against smoke_test/samples.json, load with allow_pickle=False, write both original float32 arrays in order with band descriptions VV and VH and the four documented tags, and compare the reopened arrays exactly. Do not assign a map transform or acquisition date.
