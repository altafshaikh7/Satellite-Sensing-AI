# Tracked project structure

343 files at the documentation release. Regenerate the inventory with `git ls-files` on main. Local generated and private assets are outside this tree.

~~~text
Satellite-Sensing-AI/
├── apps/
│   └── web/
│       ├── api/
│       │   └── relay.mjs
│       ├── app/
│       │   ├── analysis/
│       │   │   ├── change-detection/
│       │   │   │   └── page.tsx
│       │   │   ├── change-vqa/
│       │   │   │   └── page.tsx
│       │   │   ├── fusion/
│       │   │   │   └── page.tsx
│       │   │   ├── multispectral/
│       │   │   │   └── page.tsx
│       │   │   ├── optical/
│       │   │   │   └── page.tsx
│       │   │   └── sar/
│       │   │       └── page.tsx
│       │   ├── dashboard/
│       │   │   └── page.tsx
│       │   ├── evaluation/
│       │   │   └── page.tsx
│       │   ├── help/
│       │   │   └── page.tsx
│       │   ├── images/
│       │   │   ├── detail/
│       │   │   │   └── page.tsx
│       │   │   └── page.tsx
│       │   ├── jobs/
│       │   │   └── page.tsx
│       │   ├── models/
│       │   │   └── page.tsx
│       │   ├── reports/
│       │   │   └── page.tsx
│       │   ├── results/
│       │   │   ├── detail/
│       │   │   │   └── page.tsx
│       │   │   └── page.tsx
│       │   ├── settings/
│       │   │   └── page.tsx
│       │   ├── workspace/
│       │   │   └── page.tsx
│       │   ├── layout.tsx
│       │   ├── page.tsx
│       │   ├── reference.css
│       │   └── style.css
│       ├── components/
│       │   ├── auto-preview.tsx
│       │   ├── change-result.tsx
│       │   ├── dialog.tsx
│       │   ├── icon.tsx
│       │   ├── results.tsx
│       │   ├── scientific-summary.tsx
│       │   ├── session.tsx
│       │   ├── shell.tsx
│       │   ├── ui.tsx
│       │   ├── upload.tsx
│       │   └── viewer.tsx
│       ├── features/
│       │   ├── analysis.css
│       │   ├── analysis.tsx
│       │   ├── catalog.tsx
│       │   ├── evaluation.tsx
│       │   ├── image-library.tsx
│       │   ├── reference-home.tsx
│       │   ├── support.tsx
│       │   └── workspace.tsx
│       ├── lib/
│       │   ├── errors.ts
│       │   ├── laptop.mjs
│       │   └── types.ts
│       ├── public/
│       │   ├── illustrations/
│       │   │   ├── earth.jpg
│       │   │   ├── forest.jpg
│       │   │   ├── optical.jpg
│       │   │   ├── radar.jpg
│       │   │   ├── satellite.png
│       │   │   └── sources.json
│       │   └── logo/
│       │       └── ISRO logo.webp
│       ├── actual-launch-smoke.mjs
│       ├── AGENTS.md
│       ├── analysis-ux-smoke.mjs
│       ├── browser-smoke.mjs
│       ├── local-launch-smoke.mjs
│       ├── lora-browser-smoke.mjs
│       ├── next-env.d.ts
│       ├── next.config.mjs
│       ├── package-lock.json
│       ├── package.json
│       ├── relay.test.mjs
│       ├── spectral-smoke.mjs
│       ├── static-export.mjs
│       ├── three-model-smoke.mjs
│       ├── tsconfig.json
│       └── vercel.json
├── backend/
│   ├── app/
│   │   ├── ai/
│   │   │   ├── __init__.py
│   │   │   ├── change.py
│   │   │   ├── change_export.py
│   │   │   ├── fusion.py
│   │   │   ├── fusion_pool.py
│   │   │   ├── fusion_release.py
│   │   │   ├── fusion_worker.py
│   │   │   ├── handoff.py
│   │   │   ├── importer.py
│   │   │   ├── kaggle_auth.py
│   │   │   ├── lora.py
│   │   │   ├── lora_export.py
│   │   │   ├── optical.py
│   │   │   ├── preprocessing.py
│   │   │   ├── provisioning.py
│   │   │   ├── registry.py
│   │   │   ├── results.py
│   │   │   ├── runtime.py
│   │   │   ├── sar.py
│   │   │   ├── sar_export.py
│   │   │   └── smolvlm.py
│   │   ├── geospatial/
│   │   │   ├── __init__.py
│   │   │   ├── alignment.py
│   │   │   ├── band_utils.py
│   │   │   ├── indices.py
│   │   │   ├── metadata.py
│   │   │   ├── pair_validator.py
│   │   │   ├── preview.py
│   │   │   ├── raster_reader.py
│   │   │   ├── reprojection.py
│   │   │   ├── sensor_adapters.py
│   │   │   ├── statistics.py
│   │   │   └── validation.py
│   │   ├── pipeline/
│   │   │   ├── __init__.py
│   │   │   ├── backup.py
│   │   │   ├── files.py
│   │   │   ├── jobs.py
│   │   │   ├── lifecycle.py
│   │   │   ├── locks.py
│   │   │   ├── relocation.py
│   │   │   ├── runner.py
│   │   │   ├── security.py
│   │   │   ├── state.py
│   │   │   ├── storage.py
│   │   │   └── worker.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── alignment.py
│   │   │   ├── models.py
│   │   │   ├── operations.py
│   │   │   ├── pipeline.py
│   │   │   └── raster.py
│   │   ├── __init__.py
│   │   ├── api.py
│   │   ├── benchmark.py
│   │   ├── deployment.py
│   │   ├── evaluation.py
│   │   ├── hub_store.py
│   │   ├── image_management.py
│   │   ├── local.py
│   │   ├── local_sessions.py
│   │   ├── provision_space.py
│   │   ├── public_errors.py
│   │   ├── recovery.py
│   │   ├── service.py
│   │   ├── space.py
│   │   ├── vault.py
│   │   └── web_static.py
│   └── __init__.py
├── deploy/
│   ├── laptop/
│   │   ├── boundary.test.mjs
│   │   ├── check.py
│   │   ├── gateway.mjs
│   │   ├── gateway.test.mjs
│   │   ├── serve.py
│   │   ├── start.ps1
│   │   ├── test_gateway.py
│   │   ├── test_qualification.py
│   │   ├── verify-tools.ps1
│   │   └── windows-cu126.lock.txt
│   ├── native/
│   │   ├── account.py
│   │   ├── gate.py
│   │   ├── requirements.txt
│   │   ├── satquery-native.service
│   │   ├── service.py
│   │   ├── test_hub.py
│   │   └── test_recovery.py
│   ├── space/
│   │   └── check_release.py
│   ├── private.example.json
│   ├── satquery.service
│   └── service.env.example
├── docs/
│   ├── readme/
│   │   ├── animations/
│   │   │   ├── application-demo.gif
│   │   │   ├── cd-v1-workflow.gif
│   │   │   ├── cdvqa-v1-workflow.gif
│   │   │   ├── deployment-workflow.gif
│   │   │   ├── end-to-end-workflow.gif
│   │   │   ├── fusion-v1-workflow.gif
│   │   │   ├── geospatial-processing.gif
│   │   │   ├── model-routing.gif
│   │   │   ├── model-training-pipeline.gif
│   │   │   ├── optical-v4-workflow.gif
│   │   │   └── sar-v1-workflow.gif
│   │   ├── diagrams/
│   │   │   ├── backend-architecture.svg
│   │   │   ├── cd-v1-workflow.svg
│   │   │   ├── cdvqa-v1-workflow.svg
│   │   │   ├── database-architecture.svg
│   │   │   ├── deployment-architecture.svg
│   │   │   ├── deployment-workflow.svg
│   │   │   ├── end-to-end-workflow.svg
│   │   │   ├── fastapi.svg
│   │   │   ├── frontend-architecture.svg
│   │   │   ├── fusion-v1-workflow.svg
│   │   │   ├── geospatial-processing.svg
│   │   │   ├── git.svg
│   │   │   ├── huggingface.svg
│   │   │   ├── kaggle.svg
│   │   │   ├── mobile-stack.svg
│   │   │   ├── model-benchmarks.svg
│   │   │   ├── model-routing.svg
│   │   │   ├── model-training-pipeline.svg
│   │   │   ├── numpy.svg
│   │   │   ├── optical-v4-workflow.svg
│   │   │   ├── pytest.svg
│   │   │   ├── pytorch.svg
│   │   │   ├── react.svg
│   │   │   ├── sar-v1-workflow.svg
│   │   │   ├── security-architecture.svg
│   │   │   ├── sqlite.svg
│   │   │   ├── stack.svg
│   │   │   ├── status.svg
│   │   │   ├── system-architecture.svg
│   │   │   └── vercel.svg
│   │   ├── results/
│   │   │   ├── cd-v1-after.png
│   │   │   ├── cd-v1-before.png
│   │   │   ├── cd-v1-change-mask.png
│   │   │   ├── cd-v1-change-overlay.png
│   │   │   ├── cd-v1-result.png
│   │   │   ├── cdvqa-v1-result.png
│   │   │   ├── fusion-v1-result.png
│   │   │   ├── optical-v4-result.png
│   │   │   └── sar-v1-result.png
│   │   ├── screenshots/
│   │   │   ├── home.png
│   │   │   ├── mobile.png
│   │   │   ├── models.png
│   │   │   ├── optical.png
│   │   │   └── workspace.png
│   │   ├── brand.mjs
│   │   ├── CREDITS.md
│   │   ├── draw.cjs
│   │   └── PROJECT_STRUCTURE.md
│   ├── ANALYSIS_UX_VERIFICATION_20261127.md
│   ├── APPLICATION_VERIFICATION_20261120.md
│   ├── ARCHITECTURE.md
│   ├── CD_V1_INTEGRATION_VERIFICATION.md
│   ├── CDVQA_ONE_PAIR_20261120.md
│   ├── CLOUDFLARE_QUICK_TUNNEL.md
│   ├── COMPLETE_MODEL_AUDIT_AND_VERIFICATION.md
│   ├── COMPLETE_PROJECT_EXPLANATION.md
│   ├── DATASET_PLAN.md
│   ├── EXECUTION_RESUME_STATE.md
│   ├── FINAL_A_TO_Z_TESTING_REPORT.md
│   ├── FINAL_AUDIT_PROGRESS.md
│   ├── FINAL_BLOCKER_RESOLUTION_PROGRESS.md
│   ├── FINAL_COMPLETION_PROGRESS.md
│   ├── FINAL_DEPLOYMENT_PROGRESS.md
│   ├── FINAL_DEPLOYMENT_READINESS_REPORT.md
│   ├── FINAL_GITHUB_PUBLICATION_REPORT.md
│   ├── FINAL_ISRO_PS_26167_COMPLIANCE_REPORT.md
│   ├── FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md
│   ├── FINAL_MODEL_ACCURACY_AND_BENCHMARK_REPORT.md
│   ├── FINAL_OUTSTANDING_BLOCKER_REPORT.md
│   ├── FINAL_PROJECT_COMPLETION_REPORT.md
│   ├── FINAL_REQUIREMENT_COMPLETION_PROGRESS.md
│   ├── FOUR_MODEL_END_TO_END_VERIFICATION.md
│   ├── FRONTEND_ARCHITECTURE.md
│   ├── FUSION_V1_FINAL_INTEGRATION_REPORT.md
│   ├── FUSION_V1_INTEGRATION_PROGRESS.md
│   ├── GEOSPATIAL_ALIGNMENT.md
│   ├── GEOSPATIAL_PROCESSING.md
│   ├── INPUT_PIPELINE.md
│   ├── ISRO_REQUIREMENTS.md
│   ├── LOCAL_APPLICATION.md
│   ├── MODEL_INTEGRATION.md
│   ├── MODEL_RESEARCH.md
│   ├── PRE_DEPLOYMENT_READINESS_REPORT.md
│   ├── PROJECT_VIVA_AND_JUDGING_GUIDE.md
│   ├── RECOVERED_MODEL_HANDOFF.md
│   ├── SAR_V1_INTEGRATION_VERIFICATION.md
│   ├── SCIENTIFIC_MODEL_IMPROVEMENT.md
│   ├── SCIENTIFIC_MODEL_IMPROVEMENT_PLAN.md
│   ├── TEMPORARY_LAPTOP_DEPLOYMENT_FINAL_REPORT.md
│   ├── TEMPORARY_LAPTOP_GATEWAY.md
│   ├── THREE_MODEL_END_TO_END_VERIFICATION.md
│   ├── TRAINING_WORKFLOWS.md
│   ├── TWO_MODEL_VERIFICATION.md
│   └── WORKSPACE_MIGRATION.md
├── scripts/
│   ├── evaluate-cdvqa-subset.py
│   ├── evaluate-image-sensitivity.py
│   ├── export-cdvqa-validation-subset.py
│   ├── install-dependencies.ps1
│   ├── prepare-optical-validation-crop.py
│   ├── provision-lora-local.py
│   ├── setup-environment.ps1
│   ├── setup-gpu.ps1
│   ├── setup-kaggle.ps1
│   ├── start-local.ps1
│   ├── start-local.sh
│   ├── verify-cd-v1.py
│   ├── verify-cdvqa-parity.py
│   ├── verify-environment.ps1
│   ├── verify-fusion-worker.py
│   ├── verify-gpu-environment.py
│   ├── verify-lora-api.py
│   └── verify-lora-inference.py
├── tests/
│   ├── browser_server.py
│   ├── local_launch_server.py
│   ├── lora_browser_server.py
│   ├── operational_process.py
│   ├── test_alignment.py
│   ├── test_application.py
│   ├── test_blocker_resolution.py
│   ├── test_cdvqa_archive.py
│   ├── test_change_integration.py
│   ├── test_change_model.py
│   ├── test_completion.py
│   ├── test_continuation.py
│   ├── test_deployment.py
│   ├── test_empty_store_relocation.py
│   ├── test_environment.py
│   ├── test_evaluation_metrics.py
│   ├── test_final_routing.py
│   ├── test_flight_export.py
│   ├── test_fusion.py
│   ├── test_geospatial.py
│   ├── test_image_deletion.py
│   ├── test_job_coalescing.py
│   ├── test_local_sessions.py
│   ├── test_lora_integration.py
│   ├── test_models.py
│   ├── test_multipage.py
│   ├── test_operations.py
│   ├── test_pipeline.py
│   ├── test_provisioning.py
│   ├── test_sar_integration.py
│   ├── test_scientific.py
│   ├── test_space.py
│   ├── test_spectral.py
│   ├── test_status_snapshot.py
│   ├── test_training.py
│   ├── test_training_precision.py
│   ├── test_upload_diagnostics.py
│   ├── test_validation_subset_export.py
│   └── test_web_static.py
├── training/
│   ├── __init__.py
│   ├── audit.py
│   ├── change_model.py
│   ├── contracts.py
│   ├── exports.py
│   ├── handoff.py
│   ├── kaggle-tools.lock.txt
│   ├── kaggle.py
│   ├── objectives.py
│   ├── precision.py
│   ├── prepare_experiment.py
│   ├── scientific.py
│   └── train_vlm.py
├── .env.example
├── .gitattributes
├── .gitignore
├── AGENTS.md
├── PROJECT_PROGRESS.md
├── README.md
├── requirements-inference-cpu.lock.txt
├── requirements-inference-gpu.lock.txt
├── requirements-linux-cpu.lock.txt
├── requirements.in
└── requirements.lock.txt
~~~
