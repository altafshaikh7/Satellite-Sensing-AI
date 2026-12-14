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
