# ISRO PS 26167 · Frozen-model completion review

14 December 2026 · Experimental source only · Base b79dce635c9c71103efb122bb697abee063fc0eb

**Functional scope** — Tested Windows CPU and CUDA paths for all five existing specialists, plus deterministic multispectral analysis. Supervised use on registered inputs only. No changes to model parameters, V5 preparation, branding or deployed infrastructure.

**Scientific validation** — Partial. Full LR test coverage exposes severe count and rural/urban failures. Binary calibration reduces overconfidence on one small geographically held-out slice. It does not establish dependable answer selection. Other prescribed test sets and target-sensor transfer remain open.

**ISRO acceptance** — PARTIALLY VERIFIED against the owner-supplied scope and existing acceptance matrix. No official judging thresholds were inferred. Production security and public deployment remain BLOCKED. No public deployment was performed.

## Actual analysis workflow

~~~text
Private Workspace upload and signed input hashes
    ↓
Named channels, grid, scale, units, provenance and pair checks
    ↓
Lexical task classification and ordered, reviewed plan
    ↓
Bounded worker executing the selected tool or pinned model
    ↓
Result validation, assessment and per-artifact SHA-256
    ↓
Preview on source grid, measurements or unaltered prediction
    ↓
Owner-authorized JSON report and applicable raster downloads
~~~

## Spectral implementation

In Workspace select one calibrated stack and ask for an index or a composite. Select two in ascending order for a vegetation comparison. `backend/app/service.py` routes the question, `schemas/pipeline.py` constrains parameters, `pipeline/worker.py` invokes `geospatial/indices.py` under the existing budgets. The Workspace and ScientificSummary components show the map, signed result data, 16-bin histograms, legend, optional RGB opacity control and downloads. The map is a subsampled visualization. Measurements run on every valid source pixel. The downloadable float32 raster retains source affine and CRS, invalid cells NaN. Plain TIFFs do not acquire a CRS by inference.

Require observed MODALITY=multispectral, RADIOMETRIC_UNIT=surface_reflectance and a nonempty CALIBRATION_REFERENCE. Identify bands by description or BAND_NAME. Require explicit sensor metadata for the extended tools. Legacy B04/B08 or B03/B08 index inputs can use the exact zero-padded Sentinel convention. Unqualified B8 and Landsat SR_B aliases cannot assert Sentinel identity. Never infer wavelengths from band count. Use explicit scaling and offset before the math. Require aligned bands with RESAMPLING provenance on mixed or non-native grids. No implicit upsampling, atmospheric correction or radiometric calibration. For paired NDVI use the same sensor family, dates, dimensions, CRS and transform on a compatible temporal pair.

| Product | Formula in surface reflectance | Use and limitation |
|---|---|---|
| True and false color | R,G,B and N,R,G | Display stretch 0–0.35, no stretch in exported values |
| NDVI | (N−R)/(N+R) | Vegetation contrast |
| NDWI | (G−N)/(G+N) | McFeeters green variant, not vegetation moisture |
| MNDWI | (G−S1)/(G+S1) | Xu green and SWIR variant |
| NDBI | (S1−N)/(S1+N) | Bare soil can resemble built-up areas |
| SAVI | 1.5(N−R)/(N+R+0.5) | Fixed L = 0.5 |
| EVI | 2.5(N−R)/(N+6R−7.5B+1) | Three-band formulation |
| NBR | (N−S2)/(N+S2) | Contrast only, no fire attribution |
| NDRE | (N−RE)/(N+RE) | First Sentinel red edge |
| Delta NDVI | NDVI after − NDVI before | Jointly valid observations only |

B,G,R,N,S1,S2,RE map to Sentinel-2 B02/03/04/08/11/12/05. Landsat 8/9 OLI uses 2/3/4/5/6/7 and lacks RE. See [Digital Earth Australia formulas](https://knowledge.dea.ga.gov.au/_modules/dea_tools/bandindices/), [USGS EVI](https://www.usgs.gov/landsat-missions/landsat-enhanced-vegetation-index) and [USGS NBR](https://www.usgs.gov/landsat-missions/landsat-normalized-burn-ratio). Apply dataset masks, NoData, finite reflectance in [0,1], denominator magnitude above 1e−8. Retain SCL 4/5/6, QA_PIXEL bits 0–5 clear, QA_RADSAT zero or CLOUD_MASK zero when supplied. Missing QA cannot guarantee cloud-free imagery. Tags and resampling claims are observations, not authenticated sensor provenance. Unrecognized encodings require upstream review. No index threshold proves object identity, change cause or physical area.

**Independent numerical verification — VERIFIED for the tested deterministic workflow.** Contains modified Copernicus Sentinel data (2021) via [Earth Search Sentinel-2 L2A COGs](https://registry.opendata.aws/sentinel-2-l2a-cogs/). Two 128 × 128 windows near Pune, S2B tile 43QCA on 13 and 23 February, baseline 02.14, UTM 43N at 20 m. Independent array calculations from source windows used explicit four-pixel averaging for the 10 m bands, scale 0.0001 and SCL. All 11 outputs agreed on masks, valid counts, means, grids and per-pixel values within 1e−6. First-date NDVI 0.235673, 1,472/13,167 strictly above 0.4 (11.1795%). Delta +0.030741 across 12,925 samples. Edge verified both exported rasters by hash and both JSON reports. Landsat support has synthetic controls only. [TorchGeo](https://docs.torchgeo.org/en/stable/api/models.html) lists Sentinel-2 encoders such as 13-channel DECUR under Apache-2.0. A feature encoder provides neither a compatible QA head nor validated transfer to these ten-channel stacks. No additional model was installed.

## Frozen Optical V4 results

Adapter checkpoint 04437, SHA-256 `757e10ceec44e5d2e0b725cf7a8fb2d59882182e318e1020e7d3d0254bb47e1f`. Original chat processor, native 256 × 256 RGB, 64 image tokens, cached per-scene embeddings, FP32 CUDA, batch 20, left padding, greedy single beam capped at 16 new tokens. Verified template tokenization on the first prompt of each image and compared two generated answers against the uncached path. Partial parity checks do not prove full numerical identity across hardware.

[RSVQA LR 1.0](https://zenodo.org/records/6344334), CC BY 4.0, Lobry et al., Copernicus and OpenStreetMap contributors. Verified publisher MD5, ZIP CRC, active image/question/answer joins and unique hashes. All 100 test images, zero missing. Exact match after trim and case folding, invalid outputs counted wrong. This is an independent run on a published split, not an official leaderboard result.

| Task | Questions | Correct | Incorrect | Invalid | Exact |
|---|---:|---:|---:|---:|---:|
| Presence | 2,955 | 1,458 | 1,497 | 0 | 49.34% |
| Comparison | 4,002 | 2,199 | 1,803 | 0 | 54.95% |
| Count | 2,947 | 76 | 2,871 | 788 | 2.58% |
| Rural/urban | 100 | 0 | 100 | 100 | 0% |
| Total | 10,004 | 3,733 | 6,271 | 888 | 37.32% |

Macro 26.72%, invalid 8.88%. Count sensitivity with bins 0, 1–10, 11–100, 101–1000, >1000 gives 437/2,947. All 10,004 natural questions routed to the VQA task with a declared optical modality. This is a single-family routing test. The older CPU 27/100 sample overlaps this set and cannot be added. Location, season, count-format and direction checks mark suspect answers for review without editing the raw response. They cannot catch every false claim.

## Binary reliability experiment

The generative adapters expose text and provenance in normal use. Offline Optical V4 supplied a reproducible next-token margin for space-prefixed yes vs no. Compare only these two candidates. CDVQA, SAR and Fusion lack equivalent independent, matched score partitions. CD-V1 sigmoid values precede thresholding, but the reference masks and separate calibration scenes needed for validated pixel probabilities are missing. No live model receives a numerical factual confidence. Raw outputs, explicit uncalibrated assessments and limited rule-based abstentions remain separate.

RSVQA train-derived, preparation-only partitions. Rejoined every included reference and source image to original annotations and hashes. Of 172 calibration records use 86 binary questions from 43 scenes (48 positive, 17 spatial blocks, tile T31UFV). Of 636 assessment records use 318 from 159 other scenes (154 positive, 29 blocks, T31UET). Equal numbers of presence and comparison questions per split. Verified disjoint IDs and image hashes including official test. No known exact V4 overlap from preparation checks. Incomplete training lineage, repeated templates, perceptual collisions, OSM incompleteness and geographic clustering prevent a guarantee of full independence.

Calibration-only leave-one-block-out mean natural log loss was 1.47461 raw, 0.69844 temperature and 0.70179 positive-slope Platt. Selected temperature 20 at the search boundary (inverse scale 0.05–5). Platt intercept range −3 to 3. No isotonic fit with this small sample. No tuning on assessment. Private calibration.json stores the fit, counts, confidence vs accuracy bins and selective risk separately from the models. reliability.svg contains both diagrams. ECE is the count-weighted absolute gap between mean P(yes) and observed positive rate across ten equal bins.

| Independent subset | Accuracy | ECE before → after | Brier before → after | NLL before → after |
|---|---:|---:|---:|---:|
| All 318 | 53.14% | .3323 → .0108 | .3726 → .2477 | 1.4783 → .6885 |
| Presence 159 | 52.83% | .3908 → .1953 | .4107 → .2508 | 1.7994 → .6948 |
| Comparison 159 | 53.46% | .3064 → .1877 | .3345 → .2446 | 1.1572 → .6822 |

Paired assessment-block bootstrap, 5,000 replicates, seed 26167, fixed fit. 95% percentile intervals for after minus before were [−.1631, −.0866] Brier and [−.9916, −.5853] NLL. Raw confidence ≥.70 retained 256/318 with 46.48% risk. Scaled confidence ≥.70 retained zero, so conditional risk is undefined. At .50 both retain all, risk 46.86%. The aggregate ECE hides subgroup errors. Scaling shrank extreme scores toward chance and did not improve accuracy. Deploying this as general confidence or a useful selective policy is unsupported.

## Remaining benchmarks and permissions

* [RSVQA HR 1.0](https://zenodo.org/records/6344367) is accessible and CC BY 4.0. Verified all six published test JSON checksums and joined standard 222,684 questions on 2,226 images and Philadelphia 105,647 on 1,056. Standard comparison/presence/count/area counts 72,923/58,545/58,149/33,067, Philadelphia 35,019/27,535/27,558/15,535. Scored zero. Only the first 33,554,432 of 13,534,444,032 Images.tar bytes transferred in the bounded probe (71.23 seconds). Neither a complete checksum nor all test pixels are available. The remaining transfer and 328,331 generations require a sustained offline job. At the measured LR rate, inference alone would take over five hours before allowing for different HR geometry. Resume the range downloader in the private workspace, check publisher MD5 e16c21a040ef4a17afe2d20dffe7758b, inspect native dimensions and filenames, validate resizing and area scoring, then run both splits separately. Do not treat the LR-only runner as HR compatible.
* [VRSBench pinned files](https://huggingface.co/datasets/xiang709/VRSBench/tree/6cee2968fd752a6d51c6cb2d18dded2bc0baa218) contain 37,409 VQA rows on 9,349 names and 9,350 captions. The [card](https://huggingface.co/datasets/xiang709/VRSBench/raw/main/README.md) still combines BY metadata and BY-NC terms. Obtain written clarification including underlying DIOR/DOTA imagery before acquiring the remaining Images_val.zip members. Prior five-image diagnostic only, 4/22 exact (18 wrong, 3/6 binary), quantity 0/1, existence 2/5, position 0/4, scene type 0/1. Five captions, BLEU-1 .1812, BLEU-4 zero, ROUGE-L F1 .1500, five unsupported geography/season claims. Remaining 37,387 questions and 9,345 captions unscored. No full invalid rate or learned grounding score.
* [CDVQA pinned repository](https://github.com/YZHJessica/CDVQA/tree/cc5893123dd32326de38745b65d2ffe45055937b). Rejoined Test and Test2 questions and answers to 15,488 image records each. The same 968 unique filenames cover 39,686 and 31,036 questions respectively. Both scored zero cases. Need matching im1 and im2, explicit date order, confirmed correspondence and image permission. The [SECOND site](https://captain-whu.github.io/SCD/) links to a [training RAR](https://drive.google.com/file/d/1QlAdzrHpfBIOZ6SK78yHF2i1u6tikmBc/view?usp=sharing). It does not establish authorized matching test pixels. Obtain source split metadata, true change labels and usage terms from the authors. No validation substitution. Rescored archived sampled validation 222/400 across 255 pairs (55.50%). Binary 107/150, TP 40, TN 67, FP 22, FN 21. Change presence 36/50, increase 34/50, decrease 37/50, destination 35/50, ratio 16/50, ratio types 35/50, largest 17/50 and smallest 12/50. Identical-frame hallucination remains a model failure.
* CD-V1 epoch 28. Summing 968 archived internal per-scene confusion records reproduced TP 31,231,383, TN 184,705,360, FP 18,640,246, FN 19,178,403. Precision 62.62%, recall 61.96%, F1 62.29%, change IoU 45.23%, mean IoU 64.12%, accuracy 85.10%. No new mask-level score. Need native reference masks, ignore codes and class legend for the exact scenes. SECOND semantic transitions and change/unchanged encoding must be checked against original labels before binarizing. SpaceNet building-only diagnostic F1 8.98% stays separate.
* SAR-V1 archived exact 531/800 (431/700 excluding unsupported), dominant cover 56/100, multilabel 27/100. Water binary references in the main file were all negative, with 3/14 false alarms. The separate paired controls had eight misses and three false alarms out of eight negatives. Fusion V1 checkpoint 3612 archived native 4,565/8,831. Matched 512-row native ablation counts for paired, optical only, SAR only, question only, optical swap, SAR swap, both swap and reverse were 247, 234, 249, 189, 232, 239, 226 and 238. Joint diagnostic paired 111/256. Caption token F1 .0997 and ROUGE-L .0733 on 970. Verified model linkage and recomputed archived summaries. Fresh S01 and F01 reference matches check runtime only. No new independent labeled population, spatial water validation or fusion superiority. Preserve SAR encoding and Fusion optical-first pairing gates. Never relabel tool-assisted statistics as predictions.

## Target data admission decision

BLOCKED. No approved local bundle with sensor metadata, temporal identities, co-registration and references. Zero target inferences. [Bhoonidhi samples](https://bhoonidhi.nrsc.gov.in/bhoonidhi/help/sampleProducts.html) list Cartosat-2S PAN and MX and EOS-04 products, without establishing rights to evaluate or that scenes correspond. The [specification](https://bhoonidhi.nrsc.gov.in/bhoonidhi_resources/help/sampleprods/Cartosat-2S/C2S-Specs.pdf) distinguishes 0.6 m PAN from 1.6 m MX. Check the [product disclaimer](https://bhoonidhi.nrsc.gov.in/bhoonidhi_resources/help/sampleprods/Cartosat-2S/Disclaimer/C2S-PAN%26MX_Products-Disclaimer.pdf) for band offsets. Neither Bhuvan nor the inspected research sources provided a verified paired benchmark. No purchase, registration, access request or restricted image download.

1. Owner or institution must confirm intended RISAT platform and product with SAC, obtain permission and supply task-specific references. Follow [NRSC registration](https://bhoonidhi.nrsc.gov.in/bhoonidhi/registration.html), [terms](https://bhoonidhi.nrsc.gov.in/bhoonidhi/htmls/TnC.html) and [FAQ](https://bhoonidhi.nrsc.gov.in/bhoonidhi/htmls/FAQ2.html). Confirm verifiable credentials and institutional declaration where applicable. Finer than 5 m is generally priced for non-government entities. Do not rely on an assumed academic exemption.
2. Request georeferenced MX with explicit wavelengths, gain, offset, level, cloud masks, time and CRS. PAN alone cannot yield genuine RGB. For the approved radar product require band, polarization, orbit, look direction, incidence grid, calibration LUTs, noise, terrain correction, linear or dB units and valid masks. Review the [EOS-04 handbook](https://bhoonidhi.nrsc.gov.in/imgarchive/bhoonidhi_videos_help/EOS-04_Handbook.pdf) only if that is the required platform. Do not reuse Sentinel transforms or encoded SAR ranges without validation.
3. Hash and freeze unseen geographic groups. Verify dates, footprint, CRS, pixel centers, terrain effects and residual alignment on independent tie points. Set tolerances in advance with the evaluator. Document every warp, nearest resampling for labels and appropriate aggregation for continuous calibrated data. Retain source and joint validity masks. Reject unsupported encodings. Require separately approved same-sensor date pairs for CDVQA and CD.
4. Check original experts' labels, captions, answers, boxes or masks. Compare against independent baselines and image-swap controls, publish error strata and spatially grouped intervals. Reassess calibration separately. Future retraining for counting, caption faithfulness, temporal specificity, water sensitivity, learned multispectral VQA or reliable modality gain needs explicit owner approval.

## Verification and reproducibility

Private receipts under `.cache/requirements` include original failure logs. The [testing report](FINAL_A_TO_Z_TESTING_REPORT.md) records execution details. CPU service ran four plans and seven steps including all five specialists. CUDA browser ran O01, C01, D01, S01, F01 plus two automatic workflows. Verified identical registered artifact maps across CPU and CUDA. Rehashed Optical and CDVQA source adapters, 78 SAR entries, 13 CD entries and 31 Fusion entries. The CD runtime uses the reviewed safe export. The real image outputs are execution checks, not extra benchmark points. One concurrent CPU/CUDA store attempt failed with STATE_DATABASE. Serial rerun passed. Do not run simultaneous launchers on shared state.

**Engineering checks** — Windows 652 passed with 18 warnings and no failures, errors or skips in 506.05 seconds. Ubuntu expanded 318 and focused 25 passes, no trained Linux worker. TypeScript, Oxlint (40 files), static build, npm audit, three pip checks, 19 routes × 5 widths, five-module UX smoke and two authenticated spectral browser cases passed. Python advisory review retains deployment blockers. See [readiness](PRE_DEPLOYMENT_READINESS_REPORT.md) for worker, dependency, identity and recovery boundaries.

**Private kit** — New 12_Frozen_Evidence supplement has 373 hashed files and a separate digest manifest. SatQuery-Demo-Kit-Frozen-Evidence.zip contains the prior 515 unchanged members plus 374 new members. Every archive member compared by digest, 889 total. Original ten generic masks remain missing. Kit, checksum, screenshots, inputs, references, predictions, calibration parameters and logs remain outside public Git. Run the supplement verifier beside the existing verifier. Validate the external checksum before use. Neither verifier turns a missing reference into a label.

**Publication** — Only reviewed source, tests and reports are eligible, one file per commit. Release status and proof must come from the post-push remote comparison. Scientific and production gates remain open regardless of source publication.

## R01–R18 acceptance

The original tests below are copied from [traceability](ISRO_REQUIREMENTS.md). Each verdict concerns this entire test, including its scientific component. Optional specialist upgrades and hosting are separate from the ISRO scope.

| ID | Original requirement | Original acceptance test | Implementation and evidence | Limitation | Verdict |
|---|---|---|---|---|---|
| R01 | Single optical/multispectral or SAR image support | Optical, multispectral, and SAR fixtures each complete inference; incompatible models reject inputs | Optical and SAR specialist jobs plus two Sentinel stacks, 11 verified deterministic products, negative sensor tests. | No learned whole-spectrum answer path. | PARTIALLY VERIFIED |
| R02 | GeoTIFF/TIFF input processing | Known-pixel/coordinate round trips; large tiled, malformed, and ungeoreferenced cases | Raster validation, tile and coordinate suites plus two actual reopened, hash-verified UTM exports. | Within tested formats, sizes and bounds only. | VERIFIED |
| R03 | PNG/JPEG only for approved benchmark inputs | Approved fixture accepted; arbitrary PNG/JPEG and spoofed provenance rejected | Authenticated uploads, benchmark registry and spoof rejection. LR ZIP read offline. | Registry approval and licensing still operator responsibilities. | VERIFIED |
| R04 | Mandatory single-image VQA | Held-out RSVQA/VRSBench accuracy by category; shuffled-image and question-only controls | Optical 04437 scored 3,733/10,004 LR. Prior internal real/question-only/swapped 179/206/175 of 636. | VRSBench incomplete. Counts and rural/urban failures. | PARTIALLY VERIFIED |
| R05 | Additional captioning or text-guided grounding | VRSBench grounding IoU/accuracy and coordinate checks; caption metrics if enabled | Optical captions, five references, .1500 ROUGE-L F1. Unsupported grounding is refused. | Unsupported geography in five of five. Captioning is the implemented alternative. | PARTIALLY VERIFIED |
| R06 | Bi-temporal change description or change VQA | CDVQA held-out VQA, unchanged/reversed-date controls and pair validation | CDVQA 222/400. Signed pair checks, temporal controls and live sequential CD mask. | False positive on identical scenes, missing official test pixels. | PARTIALLY VERIFIED |
| R07 | Co-registered optical–SAR joint analysis using both modalities | Joint vs single-modality baselines and ablations; reject misregistration | Fusion 3612, registered dual input checks, pairing confirmations and eight archived controls. | Paired 247 vs SAR only 249 of 512. No proven gain. | PARTIALLY VERIFIED |
| R08 | Genuine RS adaptation/fine-tuning using BigEarthNet.txt or suitable open training data | Training logs, changed weights, dataset manifest and held-out pre/post metrics | Hashed trained adapters and encoder-decoder export, local inference and original training records. | Missing complete lineage and controlled before/after comparisons. | PARTIALLY VERIFIED |
| R09 | Automatic query classification and specialist selection | Routing confusion matrix and end-to-end dispatch tests including ambiguous queries | Planner, 36 + 20 routing replays, 10,004 LR task-family matches, two live GPU plans including CDVQA → CD. | Lexical planner. Development replay and single-family testing do not establish independent multi-task generalization. | PARTIALLY VERIFIED |
| R10 | Metadata, modality, pair compatibility validation | Invalid CRS/band/polarization/date/overlap cases rejected with reasons | Modality, grid, CRS, band, temporal, SAR, rejection and scale tests including new B8 collision protection. | Source claims need external verification. No target transfer proof. | PARTIALLY VERIFIED |
| R11 | Evidence-grounded responses and spatial outputs | Spatial correctness and evidence faithfulness checks; unsupported claims abstain | Overlay, preview, persisted provenance, format abstention and bounded claim checks. | Heuristics miss unsupported open claims. No validated semantic localization. | PARTIALLY VERIFIED |
| R12 | Confidence/uncertainty | Reliability plots, ECE/Brier and risk/coverage; no invented probability from prose | Offline binary reliability, risk and Brier measured. Raw generation with explicit uncertainty in application. | Zero selective coverage at .70 and uncontrolled sensor transfer. No calibrated general answer confidence. | PARTIALLY VERIFIED |
| R13 | Auditable execution summaries | Complete/replayable trace for success, failure and unavailable-model cases | Signed input and operation records, failure/recovery tests, CPU and CUDA provenance, download replay. | Replay requires original private state and matched environments. | PARTIALLY VERIFIED |
| R14 | Interactive GUI/web app | Browser upload-to-result and error/accessibility tests | Authenticated 19-route responsive smoke, five trained specialist pages, automatic and error paths. | Tested Edge scope, no general accessibility certification. | PARTIALLY VERIFIED |
| R15 | Downloadable analysis reports | Download integrity, provenance, uncertainty and coordinate inclusion tests | Owner-only JSON reports and raster downloads verified by SHA-256. Spectral summary includes grid, dates and mask information. | No general independent offline attestation of scientific conclusions. | PARTIALLY VERIFIED |
| R16 | Testing on VRSBench, RSVQA, CDVQA and applicable public sets | Pinned manifests, official splits, scripts, category metrics and limitations | Full LR official split, HR annotations, sampled VRSBench and CDVQA validation plus pinned CDVQA test inventories. | Missing complete HR, VRSBench and CDVQA evaluations. | PARTIALLY VERIFIED |
| R17 | Prepare for unseen SAC/ISRO Cartosat-2S optical and RISAT SAR pairs | Authorized unseen pair tests, shift analysis and registration checks; samples unavailable | Metadata gates and source acquisition review only. | No authorized co-registered target pair and references. | BLOCKED |
| R18 | Reproducible source/model setup/evaluation/demos | Fresh-environment setup and repeatable seeded evaluation/demo | Private replay, isolated Ubuntu base, Windows signed model jobs and versioned kit archive. | Private weights required. No equivalent trained Linux deployment. | PARTIALLY VERIFIED |
