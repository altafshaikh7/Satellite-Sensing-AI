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
