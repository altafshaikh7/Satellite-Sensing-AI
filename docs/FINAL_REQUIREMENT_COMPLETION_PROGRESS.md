# Frozen-model requirement completion · 14 December 2026

IN_PROGRESS. Local, tracking and live main started at b79dce635c9c71103efb122bb697abee063fc0eb. Existing .env.example and PROJECT_PROGRESS.md edits preserved. Read the release reports, requirements and Optical preparation findings. No training or deployment. Next run full RSVQA LR and separately scored calibration, then implement spectral tools. Private evidence is under ignored .cache/requirements. No publication yet.

## Spectral and inference checkpoint

Changed indices, worker, job contract and planning service. Initial focused pytest had 35 passes and 38 deselections. Private cog.py acquired two Copernicus Sentinel-2B L2A windows using public Earth Search COGs. Frozen CUDA bench.py wrote 43 calibration and 159 assessment scene files and is processing 100 LR test scenes. No redistribution of source imagery in Git. Next run pytest on the new spectral suite, validate outputs and score private receipts.

## Scoring and UI checkpoint

22 spectral tests passed in 8.79 s. Ubuntu WSL base passed 318 in 110.09 s. Windows full pytest in flight. TypeScript, static export, oxlint 40 files, npm audit, browser-smoke.mjs (19 × 5) and analysis-ux-smoke.mjs passed after a sandboxed Edge registration failure. Controlled browser launch outside sandbox worked for these isolated tests. CPU browser review initially unavailable. CPU service and CUDA specialist tests started. Added Workspace controls and summary with preview, overlay and histogram.

Private bench.py finished on CUDA. score.py verified 10,004 LR rows and scored 3,733 exact, 888 invalid. Calibration-only block CV chose bounded temperature 20. Independent 318-prompt Brier 0.37256 to 0.24769, zero retained at 0.7. No probability release. reference.py passed all 11 full raster comparisons on two Sentinel windows. Next run node spectral-smoke.mjs ../../.cache/requirements from apps/web. No Git publication yet.

## Regression and evidence checkpoint

Windows regression.xml 645 passed, five Windows link fixture failures in sandbox, zero skips/errors, 640.77 s. The shell log reader failed after pytest so use the XML. Host retry links.xml passed the same five in 15.23 s, verified by node identity. Private spectral2.log verifies both report and GeoTIFF download paths via Edge. CPU device.py completed all five models. Concurrent CUDA operator test returned STATE_DATABASE. Retry serially. reverify.py checked original adapters, 78 SAR, 13 CD and 31 Fusion manifest entries and rescored archived predictions. HR publisher metadata retrieved and matched MD5. VRS rights conflict, SECOND Test pairs and target permissions remain open. Next check the stricter B8 alias gate, serial GPU receipts, kit and release review.

## Release checks in progress

Serial CUDA passed O01, C01, D01, S01 and F01 and two automatic Workspace plans. verified-identity.log compares every registered artifact with CPU. Targeted alias changes first regressed the missing-band error code. Restored rejection priority and reran 59 focused Windows and 25 Ubuntu checks successfully. Private spectral-final.log confirms the final download checks. New independent QA joins verified 328,331 HR and 70,722 CDVQA test references, no inference on those splits. No approved target pair. Both legacy and new kit digests checked. Original D01–D10 generic masks still missing.

Current combined Windows run uses .venv/Scripts/python.exe -m pytest -q tests --tb=short --basetemp=.cache/requirements/accepted --junitxml=.cache/requirements/accepted.xml. Next read accepted.log, check the report and exact outgoing changes. No source push yet.

## Accepted engineering snapshot

Windows accepted.xml and accepted.log recorded 652 passes, zero errors, failures or skips, 18 warnings in 506.05 s. Ubuntu expanded and focused, routing, dependency, TypeScript, build, Edge and all five model checks are detailed in [test evidence](FINAL_A_TO_Z_TESTING_REPORT.md#frozen-model-verification--14-december-2026). Source changes cover indices, pipeline schema and worker, service, ScientificSummary, Workspace, spectral-smoke and test_spectral. Documentation changes cover README, project log, requirements, compliance, benchmarks, testing, outstanding blockers, readiness, release decision, project explanation and viva guide plus this file and the [completion report](FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md).

Private execution from repository root used `../.venv-sar-gpu/Scripts/python.exe -B .cache/requirements/bench.py` and the repository interpreter on score.py, reference.py, reverify.py, hr.py, hrqa.py, cdqa.py and package.py in the same private directory. A bounded hrarchive.py 4 probe retrieved 32 MiB. No target rights were granted. The 889-entry ZIP and sidecar were checked. Legacy reference masks remain missing. R12 remains partial. R17 remains blocked. Scientific next actions are to finish the HR archive on sustained infrastructure, secure the remaining image permissions and obtain authorized paired evaluation references.

Publication checkpoint before individual commits. Base b79dce6 matched live main. Exclude the unrelated environment template. On interruption use `git status --short`, `git log --oneline b79dce6..HEAD` and compare the one-file range with the post-push receipt under the private requirements folder before any further Git action. No deployment or model update.
