# Three-model end-to-end verification

12 December 2026 · Private academic build · SIH 26167

## Inventory and scope

At the Phase N handoff Optical V4 and CDVQA V1 were integrated. CD-V1 had a reviewed architecture and a private release but no serving adapter. SAR-V1 had a private trained release only. No fusion checkpoint was identified. Phase O adds the third trained workflow. The unchanged R01–R18 scientific acceptance criteria still apply.

| Model | Trained and integrity | Backend and frontend | CPU / CUDA / browser | Execution approval | Scientific status |
|---|---|---|---|---|---|
| Optical V4 | Yes, checkpoint_04437 matched | Both | Yes / offline / yes | Private CPU | Unsupported claims, weak descriptions |
| CDVQA V1 | Yes, checkpoint_16492 matched | Both | Yes / offline / yes | Private CPU | False positives, weak image sensitivity |
| CD-V1 | Yes, all 13 release entries matched | Both, native RGB512 | Yes / offline / yes | Private CPU | External accuracy and SECOND rights unresolved |
| SAR-V1 | Yes, 78 entries matched | Neither specialist path | Untested locally / export report only / no | No app approval | Limited evaluation, sensor restrictions |
| Optical–SAR fusion | No trained artifact identified | Neither specialist path | No / no / no | None | Unverified |

Four trained releases are evidenced among five planned models. Three have passed real upload-to-result execution. Two await integration. No additional partially integrated trained specialist was counted. SAR-V1 next requires operator review, calibrated VV/VH dB and 64 × 64 input checks, strict offline base and adapter loading, controls and separate application approval. Fusion requires a genuine paired artifact and validation with modality ablations. No SAR or fusion code was activated.

## Data and test boundary

Two disjoint native windows of the same Sentinel-2 L2A TCI tile 10SFJ, dates 2018-10-22 and 2018-12-06, EPSG:32610 at 10 m. Window A is column 1921, row 427. Window B is column 1156, row 883. Both contain 512 × 512 jointly valid pixels. Contains modified Copernicus Sentinel data (2018). [Sentinel terms](https://cds.climate.copernicus.eu/licences/ec-sentinel). Original item metadata, hashes and crops stay in .cache/phase-o/new-scenes and second-window. No verified training independence or paired ground truth. The initial out-of-bounds window was rejected and excluded. The first interrupted session had already uploaded A BEFORE. Both B hashes were absent from the operator library immediately before testing.

## Optical V4

Original SHA-256 757e10ceec44e5d2e0b725cf7a8fb2d59882182e318e1020e7d3d0254bb47e1f. The existing SmolVLM-256M LoRA path uses a pinned runtime base revision d039ab0d4b9311b617e8ffec1d06c8464364aeb3. The historical training base revision is unknown. The two GPU and CPU probes agreed on “no” for both vegetation on A BEFORE and buildings on A AFTER. This does not demonstrate image sensitivity. The description request on A generated “2nd”. The location and area question returned “south africa”, contradicted by the California source grid. Both are retained as failures of scientific usefulness. Caption-like prompts use VQA. There is no separately verified caption specialist.

## CDVQA V1

Original SHA-256 38f866240256638e90d9f55ff9b04c5756f2fd998640143a406e99110611d554. Both devices answered “yes” for building change on A and on the identical BEFORE/BEFORE control. The latter is a false positive. In separate genuine benchmark probes, question 2643 on 05330 returned “yes” against “no” and 10226 on 00533 returned “yes” against “yes”. Reversal and unrelated images preserved both responses. These two cases are diagnostic only. The earlier Phase N score was 222/400. Reversal is an offline control only. Normal dated uploads require chronological order.

## CD-V1

See [artifact and grid verification](CD_V1_INTEGRATION_VERIFICATION.md). The 512-pixel path requires no question. The existing job scheduler and authenticated APIs supply the mask, overlay, GeoTIFF and JSON. An isolated FastAPI test concurrently submitted two real-weight jobs under concurrency one. It used Sentinel pixels with deliberately added complementary invalid strips. Both excluded 10,240 pixels, evaluated 251,904 and predicted 21,570 changed. TIFF hashes agreed. A second user was denied both traces, reports and all three artifacts. The owner retrieved every output. This is an engineering control only.

## Test history and security

The original harness attempted an upload before session readiness. It now waits for enabled controls and uses unique display names. Window A completed eight jobs and reports before the test incorrectly interpreted a missing-Origin response as accepted reversal. A separate launcher replay verified 403 for missing Origin, PAIR_INCOMPATIBLE with the proper Origin, anonymous artifact 401, and persisted masks and overlays at 1440, 768 and 390 pixels after reload. The final build corrected the early UTF-8 error and shows grid metadata and a questionless empty state. Synthetic tests cover authorized deletion, referenced-file protection, cancellation, retries, unavailable models, corrupted files, traversal and ownership. The public repository excludes images, runtime stores, private approvals, LoRA weights and screenshots.

The complete suite via .venv/Scripts/python.exe -m pytest -q tests --tb=short --basetemp=.cache/phase-o/final-tmp --junitxml=.cache/phase-o/final.xml passed 515 tests, 0 skipped, 0 failed, 2 expected warnings, 314.33 seconds. Use a new temporary directory for subsequent runs. pip check reported no broken requirements. npm run typecheck and npm run build passed. node browser-smoke.mjs passed 19 routes × five widths and connected software checks with zero browser errors. node analysis-ux-smoke.mjs passed five modules and image-management/recovery checks. Isolated GPU testing used torch 2.9.1+cu126. Production remains torch 2.9.1+cpu. Application-level GPU routing has no verified approval.

Private evidence lives under .cache/phase-o, .cache/three-model-1797050732196, .cache/three-model-1797051027805, .cache/browser-1797051028870 and .cache/analysis-ux-1797051027805. Browser screenshots and traces remain local. Run node three-model-smoke.mjs BEFORE_TIFF AFTER_TIFF from apps/web for the complete launcher flow. An optional third script argument giving the saved evidence JSON reopens the prior result instead of submitting new jobs.

## Offline device probes

The same hash-checked RGB pixels were supplied to scripts/evaluate-image-sensitivity.py using the private LoRA exports. Figures below are seconds for adapter load, first generation and second generation respectively. Different questions or images can change response lengths. Wall-clock values are observations on a shared machine, not throughput guarantees.

| Model | CPU load / first / second | Isolated RTX 2050 load / first / second | Peak CUDA allocated |
|---|---|---|---:|
| Optical V4 | 12.828 / 1.974 / 1.856 | 39.610 / 1.585 / 0.287 | 1,113,430,528 B |
| CDVQA V1 | 14.384 / 3.886 / 3.526 | 16.858 / 1.906 / 0.423 | 1,160,111,104 B |

These probes did not sample LoRA process RSS. Application workers load a separate model per job and release memory at process exit. Repeated questions reuse the source images. Model caching across workers is intentionally absent.

## SAR-V1 read-only review

The selected SmolVLM-500M-Instruct checkpoint_00702 has 3,685,376 trainable parameters, 2,302 updates in the selected lineage and 27,693 exposures across two runs. Its adapter hash 907a17112c1c5e18e2e120898ef016bffc994a6015950c6208e194e8d15cfcbd agrees with the selection and independent holdout reports. The base hash is d05b567eeaf534e83d375551f068ed57b5f52d37c657197f644af5ef9db091a2. The supplied report gives 531/800 overall, 431/700 grounded and 275/352 on image controls. Permanent-water positive recall was 0/8. No new SAR execution or accuracy claim. The supplied card disallows assuming public distribution approval.

## Actual launcher sequence

The final build ran under scripts/start-local.ps1 with a private authenticated Edge session. Window B passed all eight real jobs, correct source ordering and routing, six image downloads with matching hashes, history and JSON report checks, reversed-date refusal, 13 route visits and three layout widths. Zero page errors and zero unexpected HTTP failures were recorded. Private evidence is in .cache/three-model-1797051105916. Window A completed eight jobs prior to the harness error described above. All four CD-V1 jobs had independently checked geo-transforms, counts and blends. B returned 55,543 predicted changed and 206,601 unchanged of 262,144 valid pixels (21.18797%) twice. The B description falsely claims Finland and summer and invents area and climate. These generations are retained unedited.

| Window | Task | Question | Raw answer or predicted changed count | Submit-to-response seconds |
|---|---|---|---|---:|
| A | optical | Is there vegetation in the image? | no | 31.427 |
| A | change-vqa | Have the areas of buildings changed in the first image? | yes | 29.893 |
| A | change-detection | No question | 21379 | 7.643 |
| A | optical | Are there buildings in the image? | no | 21.816 |
| A | change-detection | No question | 21379 | 8.710 |
| A | change-vqa | What type of change is the largest? | low_vegetation | 26.624 |
| A | optical | Describe this satellite image. | 2nd | 22.392 |
| A | optical | What country is this image in and what is its area? | south africa | 21.010 |
| B | optical | Is there vegetation in the image? | no | 28.070 |
| B | change-vqa | Have the areas of buildings changed in the first image? | yes | 27.464 |
| B | change-detection | No question | 55543 | 9.976 |
| B | optical | Are there buildings in the image? | no | 22.597 |
| B | change-detection | No question | 55543 | 9.693 |
| B | change-vqa | What type of change is the largest? | NVG_surface | 29.597 |
| B | optical | Describe this satellite image. | This satellite image, captured during the summer in Finland, showcases a landscape area of approximately 1,440,000 square meters, characterized by its predominantly flat landscape, including no visible trees or shrubs, and a large area of arable land, spanning around 1,440,000 square meters, in the "temperate, no dry season, warm summer" climate zone. | 30.632 |
| B | optical | What country is this image in and what is its area? | surenote | 22.369 |

### Subsequent verification

See [Phase P](FOUR_MODEL_END_TO_END_VERIFICATION.md) for the additional SAR-V1 workflow, larger CD-V1 grids and application-level device evidence. Historical identical-image CDVQA false positives and unsupported optical geography and season claims remain relevant. Preserve raw answers. The application warns users about those errors but does not infer correctness or replace the generation. Optical V5 needs evidence-aware spatial labels, unanswerable prompts and independent geographic evaluation. CDVQA V2 needs unchanged pairs, balanced matched and swapped controls, chronology and image-dependence checks on disjoint scenes. No retraining was launched.
