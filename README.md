# SatQuery AI — Satellite Sensing AI

A local research application for ISRO/SIH problem statement 26167. Ask questions about satellite imagery, compare dates, or inspect predicted change masks. Five trained specialists ran on the private installation. **This repository distributes application code, not trained weights, datasets, approvals or a hosted service.** Without approved artifacts the interface reports unavailable models.

## Current release | 15 December 2026

**Experimental source only.** Five trained specialists have run on a private Linux CPU installation. This checkout includes the model integration code and a separately qualified [native FastAPI runtime](deploy/native/service.py). No public service, guaranteed free host or ISRO scientific approval is available. The Windows launcher and the existing interface remain supported.

- **Backend** | Single-writer SQLite admission, isolated tenant access, upload limits, model manifest checks and authenticated recovery. The optional encrypted snapshot path has passed offline restoration. Live cloud durability still needs verification.
- **Frontend** | Local uploads remain direct. The optional [server-side relay](apps/web/api/relay.mjs) uses bounded uploads and asynchronous status polling. The [Vercel configuration](apps/web/vercel.json) requires separately approved private infrastructure. Keep credentials on the server.
- **Security** | Use the hash-pinned Linux CPython 3.12.12 CPU environment and `python -B -m deploy.native.gate`. The Gradio deployment candidate remains excluded after a dependency security failure. The native release does not clear that candidate.
- **Evidence** | The separated source passed 44 focused tests on each of Windows and Ubuntu, three relay tests, TypeScript, production build and 19 Flight alias checks. Earlier coverage of 666 Windows and 334 Ubuntu cases spans several runs. These counts overlap.

See the [verification log](docs/FINAL_DEPLOYMENT_PROGRESS.md), [installation and recovery guide](docs/FINAL_DEPLOYMENT_READINESS_REPORT.md) and [scientific limitations](docs/FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md). Third-party dependencies retain their own licenses. Model files, datasets, operational credentials and redistribution rights are outside this release.

## Models and supported inputs

| Specialist | Input in the analysis page | Output |
|---|---|---|
| Optical V4 | One identified optical RGB TIFF or GeoTIFF | Image question answering and descriptions |
| CDVQA V1 | Compatible optical pair in dated BEFORE → AFTER order | Question answering about change |
| CD-V1 | Aligned, dated uint8 optical RGB pair; native 512 × 512 or bounded tiling from 512 to 896 pixels per axis | Binary change mask, AFTER overlay, valid-pixel statistics and downloads |
| SAR-V1 | One tagged 64 × 64 Sentinel-1 float32 VV/VH patch in calibrated dB, EuroSAT-SAR or S1_GRD_LC | Scene questions |
| Optical–SAR Fusion V1 | Two encoded 120 × 120 uint8 patches: optical B04/B03/B02 first, then SAR VV/VH | Binary, multiple choice, diagnostic, caption or official caption |

**Fusion V1 is an experimental research prototype.** Confirm the encoded band order. An optional third SAR channel must equal the floored mean of VV and VH; it is not a physical band. Both patches must have valid pixels and matching grids, or be plain TIFFs explicitly confirmed as already aligned. Grid agreement cannot prove physical co-registration. The SAR-V1 dB patch is not interchangeable with a Fusion input. Arbitrary raw satellite TIFFs are unsupported; the app does not silently calibrate or resample them for Fusion.

## Architecture and inference flow

```text
Next.js static export • React / TypeScript • local browser session
  ↓ authenticated same-origin requests
FastAPI • session and ownership checks • bounded TIFF uploads
  ↓ SHA-256 staging and signed manifests
Rasterio / GDAL / pyproj • metadata, bands, masks, grid and date checks
  ↓ explicit module or bounded query routing
Model registry • approved version, artifact hashes and preprocessing contract
  ↓ signed plan and durable SQLite job state
Monitored raster worker • deadlines, cancellation and memory checks
  ↓ selected PyTorch specialist
Optical / CDVQA / CD-V1 / SAR  or  isolated persistent Fusion LoRA worker
  ↓ validated answer or mask with input and model provenance
Private results • analysis history • authenticated JSON and artifact downloads
```

The launcher serves both the frontend and API on loopback. Neural jobs are serialized within the server. Fusion uses a separate private interpreter, reuses its loaded model and releases it when switching specialists. Resource monitoring is not hard OS isolation. [Architecture](docs/ARCHITECTURE.md) · [Model registration](docs/MODEL_INTEGRATION.md)

## Install and run on Windows

For a fresh checkout, install Git, PowerShell, uv and Node.js with npm (tested with Node 24). Run from the repository root:

```powershell
& .\scripts\setup-environment.ps1
& .\scripts\install-dependencies.ps1
& .\.venv\Scripts\python.exe -m pip install --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
& .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-inference-cpu.lock.txt
& .\.venv\Scripts\python.exe -m pip check
Push-Location apps/web
npm.cmd ci
npm.cmd run typecheck
npm.cmd run build
Pop-Location
& .\scripts\start-local.ps1 -Device cpu
```

The first launch initializes private local configuration if absent and opens a single-use authenticated link. Do not reinitialize an existing workspace. Stop the launcher before switching devices. For a compatible NVIDIA installation, run the setup once and then start the CUDA launcher:

```powershell
& .\scripts\setup-gpu.ps1
& .\scripts\start-local.ps1 -Device cuda
```

An operator must separately provision and approve the trained models. Follow the [local installation guide](docs/LOCAL_APPLICATION.md#fusion-v1-private-installation) for the Fusion release tree, dedicated Python 3.12 interpreter, environment overrides and import checks. Never import an already registered version again. Keep private data outside the checkout. Select an available module, upload its inputs, choose a query type where applicable, and click Analyze. CD-V1 needs no question.

## Reported model evaluations

These are historical results on different tasks and splits, not fresh evaluations, comparable rankings or confidence scores for a new answer.

| Model and source | Reported result | Interpretation |
|---|---|---|
| [Optical V4](docs/TWO_MODEL_VERIFICATION.md) | Internal development binary accuracy 77.89%; caption ROUGE-L F1 54.60% | Generated location, season and area claims can be false. |
| [CDVQA V1](docs/TWO_MODEL_VERIFICATION.md) | 55% exact match on 400 sampled questions across 255 pairs | [Identical-image controls](docs/COMPLETE_MODEL_AUDIT_AND_VERIFICATION.md) exposed false changes. |
| [CD-V1](docs/CD_V1_INTEGRATION_VERIFICATION.md) | Internal 968-scene holdout: change IoU 0.45230, F1 0.62287 | Predicted pixels are not surveyed changes. |
| [SAR-V1](docs/SAR_V1_INTEGRATION_VERIFICATION.md) | 531/800 overall; 431/700 grounded | Positive permanent-water recall was 0/8. |
| [Fusion V1](docs/FUSION_V1_FINAL_INTEGRATION_REPORT.md) | Independent benchmark: VQA 51.69%, binary 60.22%, MCQ 36.76%; official caption token F1 9.97%, ROUGE-L F1 7.33% | Superiority over single modalities and caption correctness are unverified. |

## Engineering verification — December 13, 2026

**560 Python tests passed**, none failed or skipped. The responsive suite checked 19 routes at five widths (95 checks). Three successful browser sessions completed 19 real inference jobs: two CPU sessions with five Fusion jobs each and one CUDA session with five Fusion jobs plus one job per earlier specialist. Fusion used synthetic TIFFs with actual trained weights. Both devices incorrectly called a SAR mean of 126.7225 high against a threshold of 141. Matching answers demonstrate reproducibility, not accuracy.

[Final report and reproduction commands](docs/FUSION_V1_FINAL_INTEGRATION_REPORT.md) · [Four-model evidence](docs/FOUR_MODEL_END_TO_END_VERIFICATION.md) · [ISRO requirements](docs/ISRO_REQUIREMENTS.md)

Scientific acceptance remains open, including permission-reviewed real Fusion pairs, independent sensor transfer, calibration and evaluation on unseen ISRO imagery.

## Local completion review · 14 December 2026

Read the [current evidence and release gates](docs/FINAL_PROJECT_COMPLETION_REPORT.md) and [research plan](docs/SCIENTIFIC_MODEL_IMPROVEMENT_PLAN.md) alongside the earlier engineering baseline. Five local specialists remain experimental. There is no authorized public service.

In the automatic workspace select compatible optical and SAR patches in that order, then ask “Using both images, is water present?” Confirm encoded order and plain-grid alignment only when documented. Temporal, unknown and reversed inputs require clarification. For a quantitative check select just the SAR patch and request “What is the mean VV intensity?” Statistics report all stored bands. Do not interpret encoded means as physical units. The evidence review preserves the model output, including unsupported answers.

The private Demo Kit supplement covers 160 additional CPU prompts. See 10_Completion/ALL_CASES.csv in the sibling kit. No dataset, model, API token or private receipt is supplied by the repository. The Windows launcher remains scripts/start-local.ps1. The Linux shell launcher is a preparation aid. The separate native CPU profile is documented above. Read [deployment readiness](docs/PRE_DEPLOYMENT_READINESS_REPORT.md) before attempting portability work.

## Independent verification after the experimental release

The Windows application integrates five local specialists. The latest diagnostics include **4/22 VRSBench VQA**, **27/100 RSVQA LR** and **8.98% F1 on a separate building-footprint change comparison**. Each covers a different task and selection. Neither integration nor a high background pixel accuracy establishes scientific validity. The [earlier acceptance report](docs/FINAL_OUTSTANDING_BLOCKER_REPORT.md) records that verification stage. See [Linux and recovery notes](docs/LOCAL_APPLICATION.md) for the verified base setup. Private models, data, registrations and demonstration archives remain separate. No production deployment or ISRO approval.

## Frozen-model scientific update · 14 December 2026

For the latest evidence use the [completion report](docs/FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md). The five trained specialists remain unchanged. Use Workspace with a named, calibrated Sentinel-2 or compatible Landsat 8/9 surface-reflectance stack. Ask “NDVI above 0.4”, “Generate a false-color composite” or, with ordered compatible Sentinel scenes, “Compare vegetation conditions between two compatible dates.” Inspect the quality mask, distribution, measurements and downloadable raster before interpretation. No arbitrary TIFF compatibility or universal class threshold is implied.

Optical V4 exact match was 3,733/10,004 on the RSVQA LR test split. The separate binary calibration experiment did not justify live answer probabilities. HR imagery, VRSBench rights, CDVQA test pairs, native change references and target-sensor validation remain unresolved. Experimental local use only.
