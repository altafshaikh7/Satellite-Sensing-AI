# Final outstanding blockers | ISRO PS 26167

## Decision boundary

Base 579f1f7818aadfc1ccd6675e02cb6f8bc203d246, 14 December 2026. Historical Windows release evidence was 598 passes, 95 viewport checks across 19 routes, five approved local integrations and private demonstration records. This follow-up preserves those receipts. Current scope is supervised experimental use.

| Decision | Verdict and evidence |
|---|---|
| Software implementation | VERIFIED for the tested Windows release scope only. |
| Five-model integration | VERIFIED on Windows CPU and CUDA for the five local specialists, including the separate experimental Fusion worker. All 50 specialist browser runs and two automatic plans returned successful receipts. Scientific quality is assessed separately. |
| Frontend and backend | VERIFIED for the authenticated launch, upload, job, history and download scenarios exercised. |
| Automatic orchestration | PARTIALLY VERIFIED. Bounded plans and refusals work. Language coverage remains limited. |
| Local readiness | Ready for supervised Windows demonstration within the registered input contracts. |
| ISRO mandatory functionality | PARTIALLY VERIFIED. Single and paired workflows exist. Evidence quality, transfer and complete benchmarks remain open. |
| Scientific benchmarks | PARTIALLY VERIFIED. Real samples, no complete prescribed benchmark result. |
| Production security | BLOCKED. Dependency migration, identity, isolation and recovery gates remain. |
| Linux portability | PARTIALLY VERIFIED. Clean application build, live loopback and persistence. Linux trained-model provisioning and device tests remain open. |
| Experimental GitHub release | VERIFIED engineering and privacy checks for experimental public source only. See [release decision](FINAL_GITHUB_PUBLICATION_REPORT.md) and the independently issued post-push receipt for branch verification. |
| Public deployment | BLOCKED. No deployment attempted. |
| Full scientific acceptance | BLOCKED. No authorized target-sensor evaluation or calibrated correctness claim. |

## Reproducible execution

Run from the application root with the private Windows provisioning intact. Use a fresh temporary directory name for each pytest run. Never initialize a second configuration over an existing one.

~~~powershell
.venv/Scripts/python.exe -m pytest -q tests --tb=short --basetemp=.cache/accepted628 --junitxml=.cache/blockers/final.xml
.venv/Scripts/python.exe -m pip check
Push-Location apps/web
npm.cmd audit
npm.cmd run typecheck
npm.cmd exec --yes --package=oxlint@1.30.0 -- oxlint app components features lib
npm.cmd run build
node browser-smoke.mjs
node analysis-ux-smoke.mjs
Pop-Location
git diff --check
~~~

Choose one launcher. Stop the server before switching device.

~~~powershell
powershell.exe -NoProfile -File scripts/start-local.ps1 -Device cpu -Port 8000
powershell.exe -NoProfile -File scripts/start-local.ps1 -Device cuda -Port 8000
~~~

For the isolated Ubuntu base see [operator instructions](LOCAL_APPLICATION.md). The [test report](FINAL_A_TO_Z_TESTING_REPORT.md) identifies failed attempts, corrections, commands and receipt locations. The [security review](PRE_DEPLOYMENT_READINESS_REPORT.md) records deployment boundaries, budgets and candidate versions. Model-wise adaptation, licensing, storage, validation, resource, recovery and approval gates are in the [scientific plan](SCIENTIFIC_MODEL_IMPROVEMENT_PLAN.md). No new training or weights.

## Actual measurements

Final Windows run 628 passes, zero failures, errors or skips and five fixture warnings in 560.04 seconds. Ubuntu expanded 291 passes and two warnings, then 81 focused passes after the last language fixes. TypeScript, lint, production build, both 19-by-5 browser runs, two specialist UX runs, all three pip checks and npm audit passed within scope. See final.xml, lastbrowser.log, lastux.log and ubuntu_final.log under the ignored .cache/blockers directory. Security hardening is local only.

* Raw vs assisted. Automatic inference yielded 11 completed steps from eight accepted CPU plans across five specialists. One request for unsupported grounding was correctly refused. Measured VV agreed with the independent statistics tool. This establishes consistency of encoded arithmetic only. Raw answers remain intact even on abstention. No combined accuracy is defined.
* Software corrections include singleton header handling, validation redaction, bearer priority, limited worker environments, exit monitoring, signed isolated database restore, Ubuntu startup behavior, spectral band consistency, statement warnings and bounded routing. A single process and a trusted filesystem are still required. Snapshot tests verified two independently signed owners, corrupted payload and receipt rejection, no overwrite, and recovery of one job while retaining two in the live fixture.
* The 36 earlier kit cases and 20 earlier challenge cases passed. For 20 additional prompts there were 17 exact dispatch matches before correction. The other three initially returned ambiguity. The router now classifies direct location requests, descriptive SAR and explicit future-event questions. All 20 passed replay after modification. This is no longer a blind score. The signed CPU run preceded those three narrow rule changes. The original five problem-statement prompts did not change. An additional task-family replay on genuine benchmark text found 197/400 temporal requests before linguistic fixes and 400/400 afterwards. The latter is a regression result only.
* Optical V4 scored 4/22 sampled VRSBench answers. RSVQA LR exact matches were 27/100. Five of five captions contained unsupported location and season. CDVQA V1 sampled validation recomputed 222/400. CD-V1 historical generic SECOND F1 62.29%, distinct building diagnostic F1 8.98%. SAR-V1 historical 531/800 and water positives 0/8. Experimental Fusion V1 historical native 4,565/8,831, neither joint superiority nor calibrated reliability established. [Scores and qualifications](FINAL_MODEL_ACCURACY_AND_BENCHMARK_REPORT.md).
* The existing private kit still has 80 inputs, 30 pairs and 211 historical records. Strict D01–D10 independent ground truth remains missing. The additional, separately verified building supplement contains ten new paired RGB crops and ten independently sourced footprint-difference references. Neither predictions nor scene tags became ground truth. A private 515-entry archive was verified byte for byte, leaving both earlier archives intact. No restricted material belongs in Git.

## Traceability against unchanged acceptance tests

The acceptance column is copied verbatim from the first table in [ISRO requirements](ISRO_REQUIREMENTS.md). Verdicts here reflect the whole criterion, including residual scientific limits. Grounding remains an alternative to captioning.

| ID | Original acceptance test | Implementation and observed evidence | Limitation | Verdict |
|---|---|---|---|---|
| R01 | Optical, multispectral, and SAR fixtures each complete inference; incompatible models reject inputs | Optical and SAR adapters, guarded indices. CPU automatic runs and multispectral metadata tests. | No learned band-aware VQA on the entire spectrum. | PARTIALLY VERIFIED |
| R02 | Known-pixel/coordinate round trips; large tiled, malformed, and ungeoreferenced cases | Raster reader, geospatial and alignment tests. Ubuntu real TIFF upload, preview and persisted statistics. Native CD artifacts reopened. | Large arbitrary scenes and unreviewed sensor encodings excluded. | PARTIALLY VERIFIED |
| R03 | Approved fixture accepted; arbitrary PNG/JPEG and spoofed provenance rejected | API and pipeline tests enforce TIFF user uploads and benchmark-only raster registry. Pinned VRSBench examples were read offline only. | Benchmark authorization remains operator-owned. No widened upload route. | VERIFIED |
| R04 | Held-out RSVQA/VRSBench accuracy by category; shuffled-image and question-only controls | Optical LoRA 04437, private CPU VRSBench and RSVQA LR runs, existing controls. | Sampled evaluation, weak open answers, no full official category score. | PARTIALLY VERIFIED |
| R05 | VRSBench grounding IoU/accuracy and coordinate checks; caption metrics if enabled | Optical description through VQA. Five caption comparisons, explicit grounding refusal. | Captioning is the supported alternative. All five unsupported geography claims. No learned bounding boxes. | PARTIALLY VERIFIED |
| R06 | CDVQA held-out VQA, unchanged/reversed-date controls and pair validation | Signed temporal jobs, actual CDVQA plus generic CD mask, prior repeated-frame and swapped controls, 400-row replay rejoined. | No Test/Test2 pairs. Direction answer insufficient. | PARTIALLY VERIFIED |
| R07 | Joint vs single-modality baselines and ablations; reject misregistration | Separate Fusion worker, both modalities, alignment and ordering checks, recorded eight ablations. | Complementary information gain unproven. Only matched training encoding. | PARTIALLY VERIFIED |
| R08 | Training logs, changed weights, dataset manifest and held-out pre/post metrics | Original LoRA hashes, U-Net source and safe export, signed registry, five real executions and historical training reports. | Incomplete original base revisions, provenance and controlled before/after adaptation comparisons. | PARTIALLY VERIFIED |
| R09 | Routing confusion matrix and end-to-end dispatch tests including ambiguous queries | service.py lexical router, labelled challenge and three corrections. Real sequences included metadata, statistics and Optical, also CDVQA followed by CD. | Constrained vocabulary. Corrections are development replay. An unsupported request must not be answered with a different specialist. | PARTIALLY VERIFIED |
| R10 | Invalid CRS/band/polarization/date/overlap cases rejected with reasons | Raster validation, pair validator, alignment, SAR and Fusion contracts, new contradictory reflectance and band order tests. | Some provenance relies on declarations. No authorized target-sensor testing. | PARTIALLY VERIFIED |
| R11 | Spatial correctness and evidence faithfulness checks; unsupported claims abstain | Result assessment, signed input hashes, verified mask overlay and new independent footprint comparison. | Claim screening is heuristic. Regional terms, unsupported cases and semantic errors remain. | PARTIALLY VERIFIED |
| R12 | Reliability plots, ECE/Brier and risk/coverage; no invented probability from prose | Explicit uncertainty, direction and geographic abstentions. No invented numeric confidence. | No independent calibration partition with comparable model scores. Uncertainty communication only. | BLOCKED |
| R13 | Complete/replayable trace for success, failure and unavailable-model cases | Signed lifecycle records, real plans, failure, unsupported routing, recovery and history tests. | Re-execution requires approved identical dependencies, private inputs and state. | PARTIALLY VERIFIED |
| R14 | Browser upload-to-result and error/accessibility tests | 19 routes by five widths, specialist interactions, keyboard probe and authenticated browser jobs. | Limited to tested browsers and viewport set. No formal accessibility certification. | PARTIALLY VERIFIED |
| R15 | Download integrity, provenance, uncertainty and coordinate inclusion tests | Authenticated report downloads, cross-owner denial, Ubuntu replay and change artifact checks. | Coordinate evidence only when applicable. Independent offline report replay remains limited. | PARTIALLY VERIFIED |
| R16 | Pinned manifests, official splits, scripts, category metrics and limitations | Bounded VRSBench and RSVQA test diagnostics, CDVQA sampled validation and historical specialist results. | No full prescribed or official aggregate. Additional CDVQA rights and matching imagery required. | PARTIALLY VERIFIED |
| R17 | Authorized unseen pair tests, shift analysis and registration checks; samples unavailable | CRS, dimensions, grid, pair and unit checks only. | No permission-reviewed Cartosat-2S/RISAT bundle with matched references and specifications. | BLOCKED |
| R18 | Fresh-environment setup and repeatable seeded evaluation/demo | Clean Linux base, Windows release tests, private reproducible archive checks and source locks. | No clean registered Linux five-model evaluation or fully distributable evaluation package. | PARTIALLY VERIFIED |

## Changed source and documents

- `.gitignore`
- `backend/app/pipeline/backup.py`
- `backend/app/pipeline/runner.py`
- `backend/app/api.py`
- `backend/app/local.py`
- `scripts/start-local.sh`
- `backend/app/geospatial/indices.py`
- `backend/app/service.py`
- `tests/test_blocker_resolution.py`
- `docs/LOCAL_APPLICATION.md`
- `docs/PRE_DEPLOYMENT_READINESS_REPORT.md`
- `docs/SCIENTIFIC_MODEL_IMPROVEMENT_PLAN.md`
- `docs/FINAL_MODEL_ACCURACY_AND_BENCHMARK_REPORT.md`
- `docs/FINAL_A_TO_Z_TESTING_REPORT.md`
- `docs/ISRO_REQUIREMENTS.md`
- `docs/FINAL_ISRO_PS_26167_COMPLIANCE_REPORT.md`
- `docs/FINAL_AUDIT_PROGRESS.md`
- `docs/FINAL_COMPLETION_PROGRESS.md`
- `docs/FINAL_PROJECT_COMPLETION_REPORT.md`
- `docs/COMPLETE_PROJECT_EXPLANATION.md`
- `docs/PROJECT_VIVA_AND_JUDGING_GUIDE.md`
- `docs/FINAL_OUTSTANDING_BLOCKER_REPORT.md`
- `README.md`
- `PROJECT_PROGRESS.md`
- `docs/FINAL_BLOCKER_RESOLUTION_PROGRESS.md`
- `docs/FINAL_GITHUB_PUBLICATION_REPORT.md`

## Remaining work only

| Task | Current status | Exact blocker | Required resource | Exact next action | User approval required |
|---|---|---|---|---|---|
| Complete official benchmarks | Requires additional dataset and rights review | Five VRSBench images and a stratified LR sample do not cover all official questions. CDVQA Test and Test2 images absent. | VRSBench full evaluation images with approved upstream terms, complete scoring protocols, 968 matching paired filenames plus labels for CDVQA | Pin provider revisions, verify official scoring and split leakage, then process the complete approved sets under an agreed compute budget | Yes for restricted data or extra compute |
| Independent generic CD evaluation | Requires additional dataset | No binary ground truth on the original ten dates. Footprint differences cover buildings only. | Independent paired change annotations or licensed SECOND held-out scenes | Acquire correct date pairs, taxonomy and ignore masks. Verify native grids before frozen inference. | Yes for licensing or annotation |
| Reliable confidence | Requires additional dataset | Free text and thresholded masks do not supply validated probabilities. No linked separate calibration and test groups | Disjoint labeled scenes and compatible logits | Freeze evaluation split, fit on calibration only, evaluate reliability and risk curves as specified in the plan | Yes before fitting |
| Improve learned quality | Requires model training or fine-tuning | Weak caption grounding, unsupported claims, insensitive temporal answers, missed water and uncertain paired gain | Approved model-specific balanced training sets and GPU pilot | Conduct frozen comparisons first, then request individual adaptations. No model replacement until blind tests and registration. | Yes |
| Spectral learning and optional phrase grounding | Requires model training or independently approved specialist | Only deterministic spectral tools and RGB interpretation, no region detector | Band-aware and phrase-box labels with compatible encoders | Pilot the separate plan if required. Captioning remains the supported R05 choice. | Yes |
| R17 target transfer | Requires user permission and dataset | No authorized Cartosat-2S/RISAT acquisitions or reference data | Sensor calibration, acquisition time, orbit, polarization, CRS, co-registration tolerances, held-out masks, boxes and answers | Obtain written access and evaluate by track, geography and resolution against frozen source controls | Yes |
| Linux trained inference | Requires infrastructure and approval | Clean base lacks native signed runtime, approved private provisioning and compatible verified CUDA | Dedicated Linux CPU/CUDA environments, separate Fusion runtime and private storage | Resolve exact native wheels and driver, provision new local keys/registrations under review and repeat the five-device workflows | Yes for GPU provisioning or new approvals |
| Production safeguards | Requires infrastructure and permission | Unmigrated advisory versions, local identity and quotas, no independent hard isolation or full-store recovery exercise | Verified dependency clones, encrypted storage, dedicated identities, sandboxed workers and monitoring | Validate the upgrade matrix then exercise multi-tenant access and disaster recovery offline | Yes |
| Public deployment | Requires permission and infrastructure | No verified no-cost service meeting compute, protection, licensing and durability requirements | Reviewed architecture, terms and authorized budget | Obtain a separate deployment decision after all gates | Yes |

## Follow-up on the frozen release · 14 December 2026

The [follow-up review](FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md) supersedes the previous lack of complete LR coverage and the absence of any candidate calibration partition. Two compatible multispectral dates now produce signed measurements, previews and downloads. R12 remains partial. No confidence score transfers to general answers. Outstanding inputs include the complete HR archive, VRSBench permission clarification, SECOND temporal images and masks, authorized ISRO pairs and annotations. The additional private bundle does not resolve D01–D10 reference absence. Serial operation remains required.
