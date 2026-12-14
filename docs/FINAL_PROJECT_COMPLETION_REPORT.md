# Final project completion and acceptance · 14 December 2026

Base release faf840b included five trained specialists, 571 tests, 95 responsive checks, 50 primary demonstrations and 35/36 development routing. This review preserves that evidence and the realistic satellite. It adds independent local checks, no new training. See the [ledger](FINAL_COMPLETION_PROGRESS.md), [testing record](FINAL_A_TO_Z_TESTING_REPORT.md), [deployment decision](PRE_DEPLOYMENT_READINESS_REPORT.md), [model plan](SCIENTIFIC_MODEL_IMPROVEMENT_PLAN.md) and [publication decision](FINAL_GITHUB_PUBLICATION_REPORT.md).

## Decisions

| Scope | Verdict and boundary |
|---|---|
| Software implementation | Local regression verified. Long-run testing is reported separately below. No production guarantee. |
| Five-model integration | All five remain registered and executed on CPU. See device checks below. |
| ISRO mandatory functionality | Partial. Restricted input products, incomplete report and evidence requirements and prescribed evaluation gaps remain. |
| Scientific benchmark evaluation | Blocked for official full splits. Internal metrics remain valid only for their named protocols. |
| Public-service security | Blocked. A loopback trust boundary cannot be used as an Internet security architecture. |
| Experimental deployment | NOT READY FOR DEPLOYMENT. Continue supervised local operation. |
| Full scientific acceptance | BLOCKED pending independent annotations, sensor-specific validation, uncertainty and reproducibility work. |

## R01–R18

The [original matrix](ISRO_REQUIREMENTS.md) and [independent assessment](FINAL_ISRO_PS_26167_COMPLIANCE_REPORT.md) retain the full acceptance tests. This table describes residual conditions. Local checks never imply scientific verification.

| Requirement | Engineering | Scientific or remaining requirement |
|---|---|---|
| R01 single imagery | Partial | Optical RGB, SAR profiles and calibrated indices. No learned full-spectrum analysis. |
| R02 TIFF | Verified in scope | Validated products only. No universal raw decoding guarantee. |
| R03 benchmark formats | Verified in scope | PNG/JPEG still require approved registry entries. |
| R04 VQA | Verified in scope | Official performance blocked. |
| R05 caption or grounding | Partial | Description via Optical VQA. Grounding explicitly refused. |
| R06 temporal | Verified in scope | Direction errors, unchanged controls and missing reference masks remain. |
| R07 joint | Verified in scope | Experimental Fusion consumes both patches. No established superiority. |
| R08 adaptation | Verified in scope | Checkpoint evidence preserved. Residual split overlap and source revision risks. |
| R09 agent | Partial | Bounded dispatch 36/36 development and 20/20 authored challenge. No blind language generalization claim. |
| R10 validation | Verified in scope | Input order, band conflict and duplicate rejection. Physical registration still needs independent checks. |
| R11 evidence | Partial | Measurements and generic masks are separate. Unsupported claims persist. |
| R12 uncertainty | Partial | Explicit limitations and selective format refusal. Calibrated confidence not implemented. |
| R13 auditability | Verified in scope | Job provenance and evidence review. New assessments are derived on read, not signed historical model claims. |
| R14 GUI | Verified in scope | 19 routes, specialist and responsive tests. No complete accessibility certification. |
| R15 reports | Partial | Authenticated JSON and artifacts available. Original full report acceptance remains open. |
| R16 benchmarks | Partial | Internal results only. Complete official tests blocked. |
| R17 ISRO sensors | Blocked | No authorized Cartosat-2S/RISAT validation package. |
| R18 reproducibility | Partial | Fresh Windows base verified. Original private resources still necessary. Linux inference and complete clean model provisioning unverified. |

## Scientific evidence

These are historical scoped scores. See [benchmark definitions, denominators and current demonstration results](FINAL_MODEL_ACCURACY_AND_BENCHMARK_REPORT.md).

| Specialist | Reference score | Primary limitation |
|---|---|---|
| Optical V4 | Binary 77.89%, caption ROUGE-L F1 54.60% | Hallucinated geographic context |
| CDVQA V1 | 222/400 replay vs 220/400 original | False positives and direction errors |
| CD-V1 | 968 internal scenes, positive F1 62.29%, IoU 45.23% | Generic changes only |
| SAR-V1 | 531/800 overall, 431/700 grounded questions | 0/8 positive water controls, no spatial grounding |
| Fusion V1 | 4,565/8,831 native VQA, 51.69%. Joint diagnostic 43.36% | Incomplete complementary reasoning |

No new official benchmark score. Local search did not identify a new approved full package. Access gates:

- [VRSBench](https://vrsbench.github.io/) requires authorized image archives, matching task JSON and official held-out evaluation code. [RSVQA](https://rsvqa.sylvainlobry.com/) requires the selected resolution release, all corresponding images, split question and answer files and official scoring conventions.
- [CDVQA](https://github.com/YZHJessica/CDVQA) requires a complete official paired split, image ID to filename joins, im1/im2 assets and question/answer annotations. The previously identified repeated-filename ZIP and sampled validation records cannot support that claim.
- [BigEarthNet.txt](https://txt.bigearth.net/) requires matching [BigEarthNet](https://bigearth.net/) products, approved paired splits, references and task protocols. Existing training and validation subsets are not independent official tests.
- Confirm licensing and redistribution rights before acquisition. Cross-check exact hashes, geographic overlap, date pairs, split provenance and near-duplicates against training. For Cartosat/RISAT follow the [sensor protocol](FINAL_ISRO_PS_26167_COMPLIANCE_REPORT.md). No Sentinel result is transferable as validation.
- Request independent geospatial labels, chosen calibration probability outputs and geographically separate calibration/test sets. Current free-text output has no verified semantic probabilities. ECE, Brier, reliability plots and selective risk are unavailable. No evaluated agent accuracy uplift is claimed. See the five-model proposal for work requiring owner-approved training.

## Reproduction on the registered Windows host

From the application checkout:

~~~powershell
powershell.exe -NoProfile -File .\scripts\start-local.ps1 -Device cpu -Port 8000
~~~

Stop the local launcher before switching devices. Use the same command with -Device cuda on the approved GPU host. The browser uses a single-use link. Keep secrets, model vault, reports and kit outside public tracking. For the separate browser harness use the existing approved model environments. Do not run two full model batches simultaneously on the 4 GB GPU.

The sibling SatQuery-Demo-Kit has 80 genuine inputs and 30 pairs. Original SHA256_MANIFEST.json and MASTER_TEST_CASES.csv are preserved. The private supplement 10_Completion/ALL_CASES.csv provides current results for all 211 rows, including 50 original primary, one historical, and 160 CPU replays. Ten reference masks are still missing. No prediction is an annotation. The additional 449-entry same-owner archive was checked file by file against disk. Verify SatQuery-Demo-Kit-Completion.zip against its .sha256 sidecar before extracting to a separate private directory. The original verified ZIP remains intact.

## Final acceptance evidence

- Fresh host run: 598 passed, 0 failures, 0 errors, 0 skipped, 5 fixture warnings, 243.86 s. 26 completion tests plus a new registry contention regression. Earlier failed and intermediate runs retained in the testing report.
- Production typecheck, lint, build, 95 responsive route checks, five specialist UX flows and clean base browser passed. Auth, cross-user access, tampering, cancellation, job recovery and downloads are exercised by local tests. The three original environment pip checks passed. npm audit reported zero. No claim that Python, OS or native libraries are vulnerability-free.
- Rechecked the four LoRA hashes against registered run evidence. CD source PT matched its independent source pin, converted safetensors matched the signed model record and source audit. Fusion verified all 31 standalone manifest files. No model replacement.
- Private evidence under .cache/completion includes focused.log, full.log, host.xml, host2.xml, clean2.log, clean-browser.log, routes.json, identity.log, advisories.json, candidates.json, types3.log, lint3.log, build3.log, keyboard3.log, browser3.log, ux3.log, questions.log and auto1.json through auto9.json. The training and input data are not published. Run the [test commands](FINAL_A_TO_Z_TESTING_REPORT.md) using new output paths and avoid overwriting evidence.

## Final post-fix verification

Final host regression: **598 passed, 0 failed, 0 errors, 0 skipped**, 5 fixture warnings in 243.86 seconds. JUnit host2.xml. The additional test reproduced the registry lookup failure under a pending writer before the fix and verified the committed read afterwards. The 40-case and 10-case authenticated CUDA batches then completed with zero recorded page errors or HTTP responses at 400 or above. These bounded results do not rule out failures under concurrent heavy processes. The exact mixed CPU/CUDA workload at the earlier failure was not reproduced on the final build.

| CUDA module | Completed | Reference agreement | Median seconds from Analyze to result checks |
|---|---:|---|---:|
| Optical |10|8/10|15.91|
| SAR |10|5/10|20.17|
| CDVQA |10|Unscored|31.57|
| CD |10|Unscored|6.77|
| Fusion |10|9/10|4.71|

The timings exclude upload and report download. The private verification rejoined model IDs, ordered inputs, report identities and device fields. CD downloads matched all 30 artifact hashes. A separate CUDA browser workspace run confirmed both an automatic temporal two-model workflow and a confirmed pair-presence Fusion workflow. The VV measurement matched the single-input statistics tool. CPU and CUDA runs demonstrate execution, not scientific equivalence. No new accuracy is inferred from duplicate cases.

Private receipts are in .cache/completion/final40.log, final10.log and workspace.log. Their first lines point to the original evidence directories. Earlier failures are preserved in first.log and second.log (private harness path check, corrected before launch), F.log and OSCD.log (first Fusion pass and subsequent durable transaction failure). See auto.log for CPU plans. Keep session capture directories private. Recheck saved results from repository root without repeating inference:

~~~powershell
.venv/Scripts/python.exe .cache/completion/receipts.py final40 final10 workspace
~~~

To generate separate new captures only on the provisioned operator machine, run each command serially. They create private jobs and require sufficient storage. The scripts are private local verification utilities.

~~~powershell
node .cache/completion/final.mjs cuda OSCD
node .cache/completion/final.mjs cuda F
node .cache/completion/workspace.mjs cuda DF
~~~


## Local file inventory

- PROJECT_PROGRESS.md
- README.md
- apps/web/app/reference.css
- apps/web/components/results.tsx
- apps/web/components/session.tsx
- apps/web/components/upload.tsx
- apps/web/features/analysis.tsx
- apps/web/features/workspace.tsx
- apps/web/lib/types.ts
- backend/app/ai/fusion.py
- backend/app/ai/fusion_release.py
- backend/app/ai/optical.py
- backend/app/ai/registry.py
- backend/app/api.py
- backend/app/pipeline/state.py
- backend/app/service.py
- docs/COMPLETE_PROJECT_EXPLANATION.md
- docs/FINAL_A_TO_Z_TESTING_REPORT.md
- docs/FINAL_ISRO_PS_26167_COMPLIANCE_REPORT.md
- docs/FINAL_MODEL_ACCURACY_AND_BENCHMARK_REPORT.md
- docs/ISRO_REQUIREMENTS.md
- docs/PRE_DEPLOYMENT_READINESS_REPORT.md
- docs/PROJECT_VIVA_AND_JUDGING_GUIDE.md
- requirements.lock.txt
- tests/test_status_snapshot.py
- .gitattributes
- docs/FINAL_COMPLETION_PROGRESS.md
- docs/FINAL_GITHUB_PUBLICATION_REPORT.md
- docs/FINAL_PROJECT_COMPLETION_REPORT.md
- docs/SCIENTIFIC_MODEL_IMPROVEMENT_PLAN.md
- scripts/start-local.sh
- tests/test_completion.py

## Superseding acceptance boundary

The [blocker report](FINAL_OUTSTANDING_BLOCKER_REPORT.md) gives the current release decision. Confirmed engineering corrections cover session ambiguity, environment exposure, Linux exit handling, isolated recovery and input-aware routing. The newly measured 4/22 VRSBench and 27/100 RSVQA answers and 8.98% external footprint F1 limit the claims that can be made about model quality. No test result constitutes production approval. Retain the earlier report for historical comparison.
