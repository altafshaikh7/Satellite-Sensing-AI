# ISRO PS 26167 · independent local acceptance review

14 December 2026. **Partial engineering compliance. Scientific acceptance blocked.** Source baseline 1fc8c40866c4db7dd10d4755e1875c61b3ffa648 plus the uncommitted audit fixes. The owner-supplied PS and [original tests](ISRO_REQUIREMENTS.md) control this review. No official judging weights or hidden labels were available. A passing software test does not relax an acceptance condition.

Each test below refers to the corresponding full acceptance cell in the original matrix. Paths under backend/app and tests are relative. In the two status columns V means VERIFIED, P means PARTIALLY VERIFIED, B means BLOCKED, F means FAILED, N means NOT IMPLEMENTED and — means NOT APPLICABLE because the row tests software rather than a scientific prediction.

| ID and acceptance focus | Implementation and test evidence | Engineering | Scientific | Outstanding condition and overall status |
|---|---|---|---|---|
| R01 single modalities | ai/optical.py, ai/sar.py, geospatial/indices.py. test_sar_integration, test_lora_integration, auto1 and auto7 | P | P | Reflectance indices do not provide learned multispectral inference. PARTIALLY VERIFIED |
| R02 TIFF/GeoTIFF | geospatial/validation.py and raster_reader.py. test_geospatial, test_alignment, test_upload_diagnostics and kit verifier | V | — | Known pixels, plain TIFF, grids, malformed and bounded reads covered within declared profiles. VERIFIED |
| R03 restricted formats | geospatial/validation.py, api.py, test_pipeline and test_geospatial | V | — | TIFF web admission separate from hash-reviewed benchmark paths. No blanket PNG permission. VERIFIED |
| R04 single VQA | ai/optical.py and registry.py. O01 CUDA and auto6 CPU, development 1768/2270 | V | B | RSVQA/VRSBench split, category and complete control coverage outstanding. PARTIALLY VERIFIED |
| R05 caption or grounding | service.py and optical adapter. auto1 generated caption, auto2 refused highlight | P | P | Caption path exists. Grounding N, no box evaluation. Template overlap and hallucinations limit interpretation. PARTIALLY VERIFIED |
| R06 temporal | geospatial/pair_validator.py, ai/optical.py. test_alignment, test_cdvqa_archive, 222/400 and auto3 | V | P | Incorrect controls and direction answers, sampled validation only. PARTIALLY VERIFIED |
| R07 joint analysis | ai/fusion.py and fusion_release.py, test_fusion, F01–10 and ablations | V | P | Both inputs consumed. Physical alignment and complementary advantage unproven. PARTIALLY VERIFIED |
| R08 adaptation | training/, ai/registry.py and pinned adapters, test_training and test_provisioning | V | P | Genuine saved updates and evaluated weights. No matched held-out pre/post package for every specialist. PARTIALLY VERIFIED |
| R09 automatic selection | service.py, apps/web/features/workspace.tsx. test_application and test_final_routing. 35/36 after fixes, auto3 and auto6 | P | P | Lexical planner, no trained router or independent natural prompt set. PARTIALLY VERIFIED |
| R10 metadata and pairs | geospatial/validation.py, pair_validator.py. test_alignment, test_fusion, test_sar_integration | V | P | Declared bands and grid checks cannot authenticate calibration or physical registration. PARTIALLY VERIFIED |
| R11 evidence | ai/change.py and apps/web/components/results.tsx. test_change_integration, downloaded mask and traces | P | F | Spatial artifacts available for CD. Unsupported optical claims and no spatial VQA attribution. PARTIALLY VERIFIED |
| R12 confidence | schemas/models.py, test_models and trace confidence fields | P | N | Unavailable reason and refusal only. No independent calibration set, scores, reliability, Brier, ECE or risk-coverage. NOT IMPLEMENTED for calibrated uncertainty |
| R13 execution summaries | service.py, pipeline/jobs.py, api.py. test_application, test_pipeline, private traces | V | — | Hash-linked plan, versions, ordered jobs and failures available for local inspection. No cross-host deterministic replay guarantee. VERIFIED for execution summaries |
| R14 interactive app | apps/web/app and features, api.py. browser-smoke.mjs, analysis-ux-smoke.mjs and real Edge captures | V | — | Local GUI workflows verified at tested widths. Formal assistive technology review outstanding. PARTIALLY VERIFIED against full accessibility scope |
| R15 downloadable reports | api.py and service.trace. test_application and actual browser JSON downloads | P | — | Provenance and uncertainty provided. PDF and coordinates for all evidence types incomplete. PARTIALLY VERIFIED |
| R16 prescribed benchmarks | evaluation.py, benchmark.py, training/scientific.py. test_evaluation_metrics, per-question receipts | P | B | Sampled CDVQA only. Full pinned VRSBench, RSVQA and CDVQA evaluations outstanding. BLOCKED |
| R17 Cartosat-2S / RISAT | Existing TIFF checks only. No approved target test fixtures | N | B | Target data, reference labels, calibration and domain validation missing. BLOCKED |
| R18 reproduction | scripts/start-local.ps1, dependency locks, tests/test_environment.py, private kit verifier | P | P | Current machine verified. Clean restore, permissions and full training lineage unresolved. PARTIALLY VERIFIED |

## Decision and sensor protocol

P0 for public operation is lack of production trust boundaries and permission clearance. P1 gaps are formal benchmarks and target data, unsupported learned multispectral tasks, reliable grounding or validated captioning, calibrated scores, router generalization, spatial attribution and reproducibility. P2 includes poor water recall, identical-pair errors, unreliable captions, long worker delays and incomplete accessibility evidence. P3 includes report presentation refinements.

Before R17, obtain permission and product specifications for paired Cartosat-2S optical and RISAT imagery. Freeze acquisition times, processing levels, optical response and gain, radar mode, polarization, calibration coefficients, incidence geometry and radiometric units. Verify orthorectification, overlap, CRS, affine transforms, NoData, cloud, layover and shadow masks. Validate residual registration against independent tie points and declare a tolerance in native pixels before inspecting predictions. Match resolution using a documented physical resampling protocol. Never assign Sentinel tags to RISAT. Reject unsupported input until a reviewed adapter and reference mapping exist.

Reserve geography, dates and sensor products disjoint from development and calibration. Hash originals, references, preprocessing and predictions. Double-review object annotations, paired transitions and unchanged controls. Score per sensor, geography and task, with cluster intervals, missingness, question-only and swapped controls. Evaluate calibration on disjoint scores, then freeze thresholds before a blind test. Obtain owner approval for any adaptation. No such test was performed here.

See [model evidence](FINAL_MODEL_ACCURACY_AND_BENCHMARK_REPORT.md), [execution](FINAL_A_TO_Z_TESTING_REPORT.md) and [deployment decision](PRE_DEPLOYMENT_READINESS_REPORT.md).

## Post-audit changes

The [completion report](FINAL_PROJECT_COMPLETION_REPORT.md) supersedes the routing count for the development set. R09 dispatch improved to 36/36, with a separate 20/20 challenge. R11 now includes deterministic stored means for new Fusion responses and direction abstention. R12 remains uncalibrated. These changes do not establish scientific accuracy, grounding, operational deployment or sensor compatibility.

## Blocker-resolution evidence

Refer to the [latest matrix](FINAL_OUTSTANDING_BLOCKER_REPORT.md) for unchanged acceptance tests and current evidence. The earlier absence of external optical tests is superseded by bounded VRSBench and RSVQA inference. CDVQA official imagery, original generic references, independent calibration and authorized target sensors remain unavailable. The added building-change masks do not label the original scenes. The captioning alternative executes, with repeated unsupported location and seasonal claims. No semantic grounding claim.

## Superseding evidence · 14 December 2026

See the [complete unchanged-criteria review](FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md). Numerical Sentinel calculations and static-export browser downloads passed. The full LR test, two held-out binary categories and a target acquisition review supersede prior availability statements. R12 moves from blocked to partial for the narrow evaluation. R17 remains blocked. Successful model execution did not establish image dependence, calibrated factual correctness or fusion superiority.
