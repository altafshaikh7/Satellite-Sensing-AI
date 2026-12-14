# A-to-Z test record · 14 December 2026


## Checks and reproduction

Run commands from the repository root. Use a fresh short basetemp on reproduction, never point it at saved evidence.

~~~powershell
.venv\Scripts\python.exe -m pip check
.cache\gpu-env\Scripts\python.exe -m pip check
..\SatQuery-ModelVault\Fusion-V1\.venv-fusion\Scripts\python.exe -m pip check
Push-Location apps/web
npm.cmd run typecheck
npm.cmd run build
npm.cmd exec --yes --package=oxlint@1.30.0 -- oxlint app components features lib
npm.cmd audit --json
node browser-smoke.mjs
node analysis-ux-smoke.mjs
Pop-Location
git diff --check
~~~

- Original release XML .cache/fusion-v1/final.xml recounted 560 with no failures, errors or skips. First audit run 568 passed in 886.54 s. Five warnings from the deliberate duplicate ZIP member and four unreferenced raster tests. Later runs below supersede this number.
- Three environments returned no broken dependencies. TypeScript, production static export and Oxlint passed, 40 files and no lint warnings. npm audit zero reported advisories. See hosting report for Python advisory findings. Git path and pattern scan covered 226 project files at that checkpoint. One URL match was an intentional invalid URL test in tests/test_provisioning.py. No secrets found by this limited scan. git diff --check passed with a line-ending notice.
- The browser regression passed all 95 checks at five widths with no reported errors. Routes /, /dashboard, /evaluation, /help, /images, /images/detail, /jobs, /models, /reports, /results, /results/detail, /settings, /workspace and /analysis/{optical,multispectral,change-detection,change-vqa,sar,fusion}. Verified mobile navigation, session clearing, synthetic upload and preview, inspection, statistics, result reopen, authenticated downloads, scoring and explicit unavailable-model handling. The UX regression passed five unavailable-specialist screens at 1440, 390 and 320 px, cancellation of deletion, idempotent deletion, protected references, library selection and lost-submit recovery. These suites use isolated test stores. They do not establish learned-model correctness or formal accessibility conformance.
- Actual private Edge capture used the PowerShell launcher in CUDA mode. The first run completed ten Fusion jobs and downloaded reports, then recorded two HTTP 409 polls and a 409 run on Optical. The initial harness then attempted to read a missing steps array. It did not record the body. The subsequent capture resumed without replaying those ten completed cases, checking HTTP status before dereferencing, source hashes, returned image order, previews, selected adapter, visible result, screenshots and report ID. Nonzero HTTP failures are retained even when later steps succeed.
- Source review covered app routes, frontend features and session provider, backend API, storage, state, locks, worker, lifecycle, registry, inference adapters, geospatial processing, training evidence, provisioning and launch scripts. Earlier records in README, PROJECT_PROGRESS, ARCHITECTURE, MODEL_INTEGRATION, LOCAL_APPLICATION, TWO_MODEL_VERIFICATION, COMPLETE_MODEL_AUDIT_AND_VERIFICATION, CD_V1_INTEGRATION_VERIFICATION, SAR_V1_INTEGRATION_VERIFICATION, FOUR_MODEL_END_TO_END_VERIFICATION, FUSION_V1_FINAL_INTEGRATION_REPORT and EXECUTION_RESUME_STATE refer to different dates. Later original receipts supersede early missing-data and missing-model statements.

## Automatic planner

Exact ordered labels on 36 manually labeled development prompts improved from 33 to 35 matches after rule changes. The confusion matrix reports development performance only.


| Reference | Predicted counts | Precision | Recall |
|---|---|---:|---:|
| vqa | vqa 5 |1|1|
| sar_interpretation | same 4 |1|1|
| optical_sar | same 3, AMBIGUOUS_QUERY 1 |1|0.75|
| change_detection | same 3 |1|1|
| change_vqa | same 4 |1|1|
| change_vqa + change_detection | same 1 |1|1|
| grounding | same 2 |1|1|
| statistics | same 2 |1|1|
| ndvi | same 1 |1|1|
| ndwi | same 1 |1|1|
| inspect | same 2 |1|1|
| inspect + statistics + vqa | same 1 |1|1|
| AMBIGUOUS_QUERY | same 3 |0.75|1|
| UNSUPPORTED_QUERY | same 3 |1|1|

“Using both images, is water present?” still abstains. Explicitly name optical and SAR and confirm order and alignment. Recognition of a grounding request scores as routing, even though execution then refuses it. Automatic rules do not read user-supplied filenames as sensor proof. service.py now preserves question clauses and uses a generic SAR prompt with declared radar, optical descriptions via VQA and automatic temporal two-step proposals. Workspace now supports explicit Fusion confirmations. The mask and text are separate evidence, not a learned multimodel synthesis.

## Representative queries and actual outcomes

The CPU service attempted five representative requests. The description contained unsupported geography and area. Grounding was refused. The temporal text and mask executed without proof of semantic correspondence. Fusion produced incomplete text without region geometry. The direction query failed to choose a direction. Two additional statistics and SAR workflows completed.

Six of seven plans ran, nine completed steps, one appropriate refusal. Both multi-step cases executed, including one two-model workflow. Semantic correctness of that combination remains unverified.

## Failures, controls and fixes

P1 router defects and P2 lock contention were reproduced. tests/test_status_snapshot.py holds a reserved write and reads committed analysis and job status concurrently. Before correction the read requested BEGIN IMMEDIATE and raised STATE_DATABASE with database is locked. Now state.transaction(read_only=True) uses query_only and a deferred transaction, retains authenticated configuration and record checks, and leaves writes serialized. The focused run of test_status_snapshot, test_job_coalescing, test_application and test_final_routing passed 37 in 101.61 s. This isolates one proven failure mechanism. It cannot retrospectively prove the reason for every browser 409 or rule out slow writes.

The security regression covers cross-origin and invalid-host denial, token and session ownership, upload rejection, symlink and reparse protection, signatures and tampering, cancellation, timeout, cleanup, missing approvals, artifact integrity and worker behavior. Deadline enforcement differs from polling-based memory and disk limits. No claim of complete sandbox protection, independent penetration test, load certification, screen-reader audit or deployment readiness.





## Batch outcomes

The two long runs failed their strict HTTP assertions. The first encountered a missing trace after a 409. The second completed 40 cases but recorded five HTTP 409 status polls. The summary covers successful individual cases across runs. Durations include rendering checks and CD artifact checks, excluding upload. These samples do not estimate overall accuracy.

### Breakdown

- O · 10 cases, 8 correct, 2 incorrect, 0 unscored. Median 22.15 s, range 20.63 to 120.47 s.
- C · 10 cases, 0 correct, 0 incorrect, 10 unscored. Median 23.36 s, range 22.22 to 81.05 s.
- S · 10 cases, 5 correct, 5 incorrect, 0 unscored. Median 27.41 s, range 25.47 to 92.54 s.
- D · 10 cases, 0 correct, 0 incorrect, 10 unscored. Median 9.08 s, range 8.21 to 38.77 s.
- F · 10 cases, 9 correct, 1 incorrect, 0 unscored. Median 11.00 s, range 4.88 to 85.62 s.

## Final audit, 14 December 2026

Five trained specialists executed locally. The final Python regression passed 571 tests with zero failures, errors or skips and five fixture warnings. TypeScript, Next production build, lint and 95 responsive checks covering 19 routes passed. Automatic routing matched 35/36 development prompts. CPU automatic temporal VQA followed by mask generation completed.

All 50 genuine primary demonstration cases produced individual results. Two long browser batches failed strict network checks due to HTTP 409 responses. Three post-fix sessions passed. Long-run recurrence is unverified. Reference masks were unavailable for ten demonstration pairs. No operational accuracy or Fusion superiority is claimed.

Scientific acceptance remains partial. Full prescribed benchmarks, target-sensor evaluation, calibration and public security review remain outstanding. No deployment was performed. Private evidence and test inputs are excluded from this source release.

## Completion run · 14 December 2026

Commands from the repository root, using unused test paths and isolated stores. No real training is required.

~~~powershell
.venv/Scripts/python.exe -m pytest -q tests/test_completion.py tests/test_status_snapshot.py --tb=short
.venv/Scripts/python.exe -m pytest -q tests --tb=short --junitxml=.cache/completion/replay.xml
.venv/Scripts/python.exe -m pip check
.cache/gpu-env/Scripts/python.exe -m pip check
../SatQuery-ModelVault/Fusion-V1/.venv-fusion/Scripts/python.exe -m pip check
.venv/Scripts/python.exe ../SatQuery-Demo-Kit/verify.py --strict
git diff --check
~~~

The initial sandbox test run had 590 passes and five failures in Windows hard-link and junction creation. Permission denial occurred in test setup. Rerunning on the host with two additional tests passed 597 with five warnings. The first long replay completed 10 Fusion jobs. A second captured 16 successful jobs then S07 failed inside the result with STATE_DATABASE. The HTTP error list was empty. No cause is inferred for every prior 409. The specific registry writer reservation reproduced STATE_DATABASE under an outstanding write in test_status_snapshot.py. Retrieval now uses an authenticated committed snapshot. Per-directory checks replace repeated per-file ancestor walks without removing quota accounting, signature checks or link rejection. Both snapshot tests then passed. The [final completion report](FINAL_PROJECT_COMPLETION_REPORT.md) records the later retest.

TypeScript, oxlint 1.30.0 (40 files), production export, 19 routes at five widths and specialist UX smoke passed. Test stores exercised upload, previews, statistics, reconnect, history, report and source downloads, blocked model states, deletion, retry after lost submission and mobile navigation. Seven Edge views sampled 56 Tab stops with solid 2px outlines. Four contrast issues included sidebar attribution, step numbers, homepage credit and workspace placeholder text. After targeted color changes no subthreshold values remained in 206 sampled text elements with opaque CSS backgrounds. Gradients, images, screen-reader interactions and full WCAG conformance were not certified. Satellite PNG digest remained eed95472d462b7ac8cf9d6d10864f24e9738ebf750bec21ad34ab1cc8cde9784.

Clean Windows Python 3.12 venv installation initially lacked cached wheels, then succeeded with the package registry. A second check verified the updated lock after pip 26.3.1. Isolated base tests passed 42 checks with one Starlette TestClient deprecation warning. The same fresh base and existing static export passed browser-smoke using test-only fixture storage. Private model provisioning, inference, GPU and browser batch runs use the original registered workstation, not a second clean machine.

### Automatic CPU service

Original prompts and input identities replayed against the prior analysis records. The four generated text answers remained identical. Model scores are kept separate from the evidence review. No independent labels are available for these exact five prompts.

| Query | Execution and before/after comparison | Verdict |
|---|---|---|
| Describe land cover and major objects | Optical generated the same unsupported location, season and area claims. Review warns against reliance on them. | PARTIAL |
| Highlight the water body | Grounding identified but unavailable on both attempts. No spatial mask produced. | BLOCKED |
| What changed and where? | CDVQA identified buildings and CD-V1 independently predicted 55,543 changed pixels. No semantic link is verified. | PARTIAL |
| Identify built-up and water with both modalities | Fusion again gave only a built-up answer. Added stored means do not supply the missing water answer or positions. | FAIL |
| Direction of built-up change | CDVQA again failed to choose a direction. New review explicitly abstains. | FAIL for model response |

Eight of nine requested plans executed, eleven steps completed, one appropriate grounding refusal. Two multi-step plans completed including inspection → statistics → VQA and temporal VQA → generic mask. A confirmed joint presence question returned a negative answer without a verified reference. Stored VV mean agreed with the independent statistics operation. One arithmetic agreement is not a measure of semantic system accuracy.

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

## Blocker-resolution verification | 14 December 2026

All paths below are relative to the repository. Private scripts, receipts and machine-specific logs under .cache/blockers/ are operator evidence and excluded from Git. Dates and scope matter. Old runs have not been silently replaced.

### Regression and security

- Windows short path. The default sandbox temp path caused three setup errors and one upload FileNotFoundError among 45 checks. A host run using a short isolated --basetemp passed all 45. First full run 618 passes. The next, after extra routing tests, had 620 passes and one failure. The negative test incorrectly expected an executable step for a future request. The application correctly returned UNSUPPORTED_QUERY. The corrected assertion requires an empty step list and that exact code. Focused 14 passed, 11 deselected. Intermediate full run 623 passed. Five more tests cover temporal nouns and relative locations.
- Final command .venv/Scripts/python.exe -m pytest -q tests --tb=short --basetemp=.cache/accepted628 --junitxml=.cache/blockers/final.xml. **628 passed, zero failures, zero errors, zero skipped, five warnings, 560.04 seconds**. Warnings arose from intentional duplicate archive metadata and unreferenced raster fixtures. Compare full.xml, regression.xml, accept.xml and final.xml. Counts overlap. The baseline was 598. Do not add these runs together.
- Included 30 new regression checks, 40 operations, 50 pipeline, 17 local session, 18 deletion, 51 alignment, 57 geospatial, 25 application and additional model, validation, browser resource and evaluation cases. Verified duplicate headers, protected request bodies, independent owners, worker environment, signed backup, corrupt snapshot and foreign restore refusal, worker exit race, routing, abstention and contradictory reflectance units. These are defensive local checks. No hostile network test or certification.
- Three original runtime pip checks passed. npm audit returned zero. The complete public-version scan of installed packages and isolated candidate trial are detailed in [security readiness](PRE_DEPLOYMENT_READINESS_REPORT.md). Hash probes of the tracked realistic satellite asset matched the earlier release.

### Ubuntu scope

A native Ubuntu x86-64 user installation under WSL used verified pip and Node distributions. Python 3.14.4 locked base pip check and npm ci, TypeScript and Next production build succeeded. The first 87 tests found three failures. A Linux exiting process can lose memory counters before waitpid returns. The monitor now waits briefly for confirmed exit or fails closed. Two auth failures identified an over-broad mixed-cookie rejection in the first patch. One explicit bearer remains authoritative and cannot fall back to the cookie. Recheck passed 88, expanded run 178 and later expanded run **291 passed in 105.09 s** with a Starlette deprecation and an unreferenced synthetic raster warning. The final language changes had 81 focused passes in 16.37 s with one deprecation warning. See ubuntu.log, node.log, linux.log, recheck.log, more.log, ubuntu_final.log and last.log.

A real HTTP test launched scripts/start-local.sh twice, required 401 without credentials and 200 authenticated, loaded the export, posted a synthetic GeoTIFF, verified PNG preview, ran inspection and statistics, downloaded the exact report and reloaded it after restart. The original headless URL handler printed a one-use launch fragment into the private log. The process ended, the fragment was redacted, and headless/WSL launch now defaults to no ticket. Repeat checks produced no launch URL and three 0600 credential/config files. No model approvals or secrets migrated.

### Representative queries on the registered CPU application

Reproduction in the provisioned private checkout uses .venv/Scripts/python.exe .cache/blockers/auto.py with fresh output paths and previously signed input IDs, then evidence.py to verify the saved traces. Original image hashes mapped to kit records in ordered query ID order. Raw answers and file paths remain private. No task-specific reference exists for these five exact prompts. Nearest scene-level labels do not establish a location, area, class-specific change or temporal direction.

| Request | Automatic operation, evidence and result | Assessment |
|---|---|---|
| Describe land cover and objects | Optical V4 on the earlier temporal image. The raw caption added country, season and area. The separate assessment abstained on unsupported claims. | PARTIAL. Caption executed, factual support inadequate. |
| Highlight water | Same scene, grounding route. No approved specialist. No overlays invented. | BLOCKED. Correct refusal, no requested delineation. |
| What changed and where | Ordered earlier and later images, CDVQA then CD-V1. A class word and generic mask were generated. The mask covers 21.188% of valid pixels. | PARTIAL. No class attribution or measured physical area. |
| Identify built-up and water-covered regions using both sensors | Fusion V1 on confirmed, aligned encoded inputs. The answer covered one class only. Encoded green and VV means 129.0390 and 129.1351. | FAIL for request completeness. No region evidence or independent joint superiority. |
| Increased, decreased or unchanged built-up area | Same temporal pair. CDVQA produced a binary answer. The review abstained instead of selecting a direction. | FAIL for answer format. No direction inferred. |

auto1.json through auto9.json contain eight executed plans and one refusal. Additional workflows cover inspection then statistics then VQA, automatic SAR, pair-presence Fusion and separate statistics. Eleven completed steps. The Fusion VV intensity matched the raw statistic. Preprocessing and greedy decoding were unchanged. cpu model load and generation times are in evidence.log, under concurrent verification load. For example the first Optical load took 81.89 seconds and generation 57.12 seconds. The later Optical run took 13.67 and 4.98 seconds respectively on a different question. These are not controlled warm-cache measurements. The CPU plans ran before the last language-only corrections.

### Browser and local evidence

Windows typecheck, oxlint 1.30.0 on 40 files with 89 rules and zero warnings/errors, and Next.js production build passed. See types3.log, lint3.log and build3.log. Browser smoke passed 19 routes across five widths with report downloads, capability refusal, navigation and real synthetic-raster processing. The separate five-module UX smoke included submission recovery and image deletion protections. Keyboard inspection sampled seven pages, with no recorded script errors. See browser3.log, ux3.log and keyboard3.log. No formal accessibility audit is claimed.

The private evaluation harness uses sn7.py then masks.py, vrs.py then opt.py vrs, selectlr.py then opt.py lr and score.py. Output receipts include hashes, runtimes, prompts and answers. The first diagnostic export correctly rejected a relative output directory. Repeating with an absolute controlled path produced all ten complete records. Original kit verify.py --strict passed 284 hashes, 80 inputs, 30 pairs and 50 contracts but still rejects missing references for the original ten specific scenes. The independent supplement checks a different target and does not disable that failure.

### Long-run device confirmation

On the verified local environment, node .cache/completion/final.mjs cuda OSCD then node .cache/completion/final.mjs cuda F drove real uploads through the normal private launcher. The 40- and 10-case batches both passed. The receipt check rejoined report IDs, ordered raster hashes, device provenance, model identities and all 30 exported CD artifact hashes. There were zero recorded HTTP responses at 400 or higher and zero page errors in these two captures. The final responsive and analysis UX repeats both exited zero (lastbrowser.log and lastux.log). These are bounded engineering checks under concurrent load.

| Specialist | CUDA completions | Demo exact agreement | Median Analyze-to-result seconds | Largest reported CUDA allocation in bytes |
|---|---:|---|---:|---:|
| Optical | 10 | 8/10 | 26.219 | 1113428992 |
| SAR | 10 | 5/10 | 34.202 | 1178652672 |
| CDVQA | 10 | No references for these cases | 63.850 | 1160109568 |
| CD | 10 | No generic mask truth | 17.611 | 229678592 |
| Fusion | 10 | 9/10 | 12.123 | 1103024128 |

Fusion recorded nine reuses after the initial load. Allocations are framework-reported peaks, not complete process VRAM. Timing excludes upload and final report download. The first Fusion request took 92.687 seconds. Neither agreement nor response time extrapolates to a new domain, full system throughput or a public SLA.

Automatic browser confirmation used node .cache/completion/workspace.mjs cuda DF. Two automatically planned requests executed three steps. The temporal plan selected CDVQA then CD-V1. The joint plan selected the separate Fusion worker after input confirmation. Both downloaded reports exactly matched their complete traces. Each prediction referenced two inputs, recorded CUDA and completed. No recorded HTTP or page errors. Run .venv/Scripts/python.exe .cache/blockers/receipts.py final40 final10 workspace against the private saved logs for hash, lifecycle, device, analysis-ID and artifact checks. All passed. Execution does not supply missing ground truth.

Final linguistic replay used .cache/blockers/natural.py on benchmark text with known input modalities. Before correction, 49 temporal questions involving ground were misclassified as grounding, and 154 were treated as single-image questions. One relative-position prompt was sent to grounding. The corrected code distinguishes ground as a verb, handles singular change, and routes relative-position descriptions to VQA. See natural.log and natural2.log. The final 81-test Ubuntu subset checked the changed files after the broader 291-test run.

## Frozen-model verification · 14 December 2026

Windows final accepted.xml and accepted.log under ignored .cache/requirements recorded 652 passes, zero failures, errors or skips, 18 warnings (duplicate ZIP fixture and ungeoreferenced TIFF/PNG operations), 506.05 s. Baseline 628 plus 24 new spectral tests. Initial sandbox run on 650 cases returned 645 passes and five fixture permission failures, followed by 5/5 host passes. A later stricter alias check rejected a missing NDVI band with the wrong code. Moved missing-band checks before alias rejection. Focused retest 59 passes, 38 deselected. Ubuntu 318 passes, 15 warnings in 110.09 s, then 25 passes, 17 deselected and 14 warnings in 5.28 s. No Linux model provisioning.

The first sandboxed Edge launch failed at its registration pipe. Isolated host reruns passed 19 routes × 5 widths and all five specialist UI states including error and deletion flows. The spectral harness initially exhausted a five-second UI wait while a job was pending. It now waits for the run response, rendered preview, opacity change, downloaded report and SHA-256 equality. Both Sentinel cases passed. Production static export, TypeScript, lint, npm audit and three Windows dependency checks passed.

CPU authenticated owner service context executed 7 steps across 4 automatic plans, including 5 trained predictions. These were direct service calls. The first concurrent CUDA browser attempt returned STATE_DATABASE. On exclusive retry the authenticated launcher passed five specialist runs including three CD artifacts and two automatic plans including CDVQA followed by CD. No HTTP or page errors on the accepted receipts. The independent hash comparison waited for final status before acceptance. These runs do not certify simultaneous launcher safety.

~~~powershell
.venv/Scripts/python.exe -m pytest -q tests --tb=short --basetemp=.cache/requirements/accepted --junitxml=.cache/requirements/accepted.xml
.venv/Scripts/python.exe -m pip check
Push-Location apps/web
npm.cmd run typecheck
npm.cmd run build
npm.cmd exec --yes --package=oxlint@1.30.0 -- oxlint app components features lib
npm.cmd audit --json
node browser-smoke.mjs
node analysis-ux-smoke.mjs
node spectral-smoke.mjs ../../.cache/requirements
Pop-Location
~~~

Use fresh temp and XML names for later reruns. The last command takes the private supplement path as an alternative. Private operator checks, one process at a time, used `.venv/Scripts/python.exe -B .cache/requirements/device.py cpu`, `node .cache/completion/batch.mjs cuda OCDSF one` and `node .cache/completion/workspace.mjs cuda DF one`. Original browser logs remain private. See [measurements and scope](FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md).
