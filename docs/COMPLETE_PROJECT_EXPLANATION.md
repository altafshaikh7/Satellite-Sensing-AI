# SatQuery AI · how to explain and operate the project

## Problem and design

ISRO PS 26167 asks for a text interface to remote sensing. A user can recognize a satellite scene but may need separate tools to inspect the grid, compare dates or query radar. An ordinary image chatbot can generate plausible answers while losing band meaning, time order and coordinates. SatQuery keeps those constraints visible. It aims to connect language requests to a small set of approved models and measurable operations with inspectable outputs.

The engineering contribution is the connection between modality checks, a reviewable plan, private checkpoint execution and a result trace. SmolVLM, LoRA and U-Net are established methods. This implementation does not claim invention of those architectures. Applications include exploratory land-cover inspection, triaging candidate changes and teaching radar interpretation. Require independent verification before environmental, cadastral or emergency decisions.

## Vertical architecture

~~~text
scripts/start-local.ps1
    ↓
backend.app.local on loopback
    ↓
One-time ticket exchange and private browser session
    ↓
Next static pages from apps/web/out
    ↓
Upload and preview via FastAPI
    ↓
Staged asset and authenticated manifest
    ↓
Query → bounded steps reviewed by operator
    ↓
Approved registry entries and raster operations
    ↓
Durable jobs with resource admission and cancellation
    ↓
Validated inputs, CPU or CUDA, task-specific postprocessing
    ↓
Results, spatial artifacts, history and downloadable JSON
~~~

### Interface and identity

Use PowerShell in the repository root and run .\scripts\start-local.ps1 -Device cpu. For the registered GPU use -Device cuda. The launcher checks the CUDA environment before starting. Use the browser tab it opens. A copied home URL alone cannot authenticate a fresh browser. Do not share the launch URL. Stop the local process with Ctrl+C before switching device.

Next.js App Router static pages under apps/web/app share session, upload, viewer and result components. The five specialist pages request explicit tasks through features/analysis.tsx. Workspace in features/workspace.tsx offers the automatic planner and separate scientific tools. The multispectral page offers bounded raster processing. Data & Images reuses owned uploads, supports removal subject to active references and separates selection from deletion. Results reopens stored analyses. Evaluation can score submitted prediction files. That interface does not prove that a model produced those files.

The API serves the export through web_static.py. local_sessions.py checks loopback and issues short-lived one-time tickets. The browser exchanges a ticket for an HttpOnly session. api.py validates origin and selects the owner's service. The local database is SQLite. pipeline/state.py uses versioned, authenticated records for configuration, plans, jobs and assets. The operator key derives a per-user secret. Staged inputs and artifacts are separate files. Signed records help detect modification. They do not make the disk immutable.

### Upload and preprocessing

~~~text
Choose .tif or .tiff, then send file bytes with extension header
    ↓
Bound size and stage under generated identity
    ↓
Inspect driver, bands, masks, acquisition tags, affine and CRS
    ↓
Compute digest and bind owner and manifest
    ↓
Check model-specific recipe and ordered roles
    ↓
Recheck inputs in worker and decode only permitted data
~~~

A TIFF stores arrays. A GeoTIFF may also describe map placement. A CRS identifies the coordinate system. The affine transform maps pixels to grid coordinates. Same dimensions alone do not prove registration. Inspect overlap, timestamps, transforms, resolution and residual displacement. Keep categorical masks separate from continuous intensities during resampling. NoData denotes missing measurements. It cannot be treated as dark water. Public benchmark PNG/JPEG needs operator-controlled enrollment outside the normal upload path.

Optical RGB uses unambiguous band metadata or color interpretation. Eight-bit display composites can be read directly. Other supported numeric data may receive a documented percentile visualization. This does not recover reflectance. Longer edges are bounded for the RGB LoRAs. NDVI uses (NIR − red)/(NIR + red) and NDWI here uses (green − NIR)/(green + NIR). Identified calibrated surface reflectance, valid denominators and valid pixels matter. A three-channel composite does not provide NIR.

### Automatic workflow

~~~text
Question plus selected asset IDs
    ↓
Reject unsupported or ambiguous syntax
    ↓
Split ordered clauses and check the four-step limit
    ↓
Apply modality and role checks
    ↓
Resolve one approved capability or block
    ↓
Review plan and submit once
    ↓
Run dependencies in order, stop on failure
    ↓
Show separate measurements and model responses
~~~

The rule-based classifier in service.py does not call a general-purpose language agent. A descriptive optical request can reach Optical via the VQA adapter. A generic question on a declared SAR image can reach SAR. A temporal question asking where change occurred can schedule CDVQA followed by change detection. These models see the same dated pair. The mask is not conditioned on the words in the first response. A request to highlight water requires an unavailable grounding capability. Joint prompts need explicit encoding and alignment confirmation. Missing metadata can block a seemingly sensible query. Reusing the original query text for every step was corrected by preserving each clause separately.

A model card declares task, version, input contracts and files. Approval gates adapter execution. Registry resolution and runtime recheck identity and digest. A worker receives a pinned job, not an arbitrary command. The service reserves capacity, records attempts, verifies outputs and exposes cancellation or explicit retry. Disk/RAM monitoring is cooperative. The separate Fusion interpreter can reuse a leased process. Ordinary specialist startup may dominate inference. Avoid simultaneous GPU jobs on the 4 GB workstation.

## What each model learned

Each vision-language model converts image features into representations used with text tokens. Attention relates context while the decoder generates tokens. LoRA adapts selected weight projections through a low-rank update. A trained adapter depends on its base weights, image processor, tokenizer and template. An unmodified base or differently ordered pair would test another system.

| Path | Data, procedure and checkpoint | Output and evaluation |
|---|---|---|
| Optical V4 | SmolVLM-256M, rank 8, BigEarthNet.txt, 17,667 completed rows, 04437 | Single RGB VQA and descriptions. 77.89% development binary. Captions can invent details |
| Change VQA | Two ordered RGB frames, SmolVLM-256M, rank 8, 65,967 CDVQA rows, 16492 | Text answer. 55.50% controlled sampled validation, unchanged errors |
| CD-V1 | Two shared encoder passes and spatial decoder, SECOND-derived pairs, BCE plus Dice, epoch 28 | Binary mask with threshold 0.5, overlay and counts. 62.29% internal change F1 |
| SAR-V1 | SmolVLM-500M rank 16, EuroSAT-SAR and ONERA. Second run 8,422 draws from 7,530 unique records and 1,645 images, seed 43, effective batch 12, LR 0.00005, 00702 | 66.375% with unsupported controls. Do not equate backscatter with a fixed land class |
| Fusion V1 | SmolVLM-500M rank 8, 28,891 paired training records, two epochs, 3612 | Experimental paired VQA 51.69% overall. Controlled paired accuracy 48.24% on a smaller set |

CD accepts aligned RGB bytes, native 512 square and bounded tiling up to 896 per axis with the launcher. It outputs 0 unchanged, 1 changed, 255 invalid, an RGBA visualization and a blend on the second image. Predicted fractions use jointly valid pixels. They cannot establish the cause of change. SAR needs 64 square Sentinel-1 VV then VH in dB, known product tags and float32. Fixed normalization uses VV, VH and their difference, with a floor rule. Fusion needs 120 square encoded RGB and encoded SAR, using an integer mean as the third radar channel. The SAR specialist's dB file is incompatible with that byte encoding.

## Evaluation, trace and handover

Every demo should show the upload, task, answer, one failure case and the report. Read the plan, input hashes, device, model identity, preprocessing, duration, status and evidence. If confidence is unavailable, say so. Training accuracy is never an answer probability. Compare with a held-out reference when present and leave other outputs unscored. Distinguish software tests, saved validation metrics, small private checks and independent target evaluation.

The [benchmark report](FINAL_MODEL_ACCURACY_AND_BENCHMARK_REPORT.md) details denominators, training configurations, controls, hash lineage and failure modes. The [test report](FINAL_A_TO_Z_TESTING_REPORT.md) gives commands and check boundaries. The [matrix](FINAL_ISRO_PS_26167_COMPLIANCE_REPORT.md) preserves all original criteria. The [hosting assessment](PRE_DEPLOYMENT_READINESS_REPORT.md) gives the proposed gateway and isolated worker design.

Next priorities are permission-reviewed full benchmark splits, matched change masks, blinded sensor testing, trustworthy spatial grounding, model calibration and broader routing tests. Public deployment additionally requires identity, privacy, license, operational and dependency review. Keep the kit private and use its COMPLETE_PROJECT_DEMO_GUIDE.md for the live walkthrough.

## From question to evidence · completion update

~~~text
Authenticated TIFF upload and validated 201 manifest
    ↓
Ordered image IDs, declared modalities, bounded clause classifier
    ↓
Pair, metadata, contract and approval checks
    ↓
Durable job, pinned adapter or deterministic statistics
    ↓
Original prediction and independent review
    ↓
Result view and authorized JSON export
~~~

A paired presence question requires optical then SAR metadata, a reviewed 120 × 120 encoding and alignment confirmation. Two optical dates need temporal wording. Ambiguous presence questions request clarification. Identical input hashes cannot support change VQA. Metadata is not proof of physical registration. New Fusion records retain the measured encoded means from the exact input bytes. A direction question answered only with yes is preserved but the evidence review abstains.

Optical uses display RGB from identified red/green/blue or named Sentinel-2 B04/B03/B02. Conflicting Sentinel identities are rejected. Byte displays use division by 255. Other supported RGB data use a display percentile stretch with scale and offset, not learned multispectral reasoning. Index tools require verified surface reflectance and calibration metadata, B08 plus B04 for NDVI or B03 for NDWI. Raw SAR, arbitrary units and unsupported channels must not be relabeled. See the [improvement plan](SCIENTIFIC_MODEL_IMPROVEMENT_PLAN.md).

## What a completed analysis proves

~~~text
Authenticated owner and signed inputs
                 |
                 v
Clause classification and input contracts
                 |
                 v
Approved specialist or deterministic operation
                 |
                 v
Signed raw result, hashes and execution history
                 |
                 v
Separate claim assessment and measured evidence
                 |
                 v
Browser result and owner-authorized download
~~~

The router treats a land-cover question about bare ground differently from a request to outline a feature. A temporal answer may be flagged for insufficient direction. An overlapping binary mask cannot assign object identity to the change. The application displays the generation without silently changing it. An authenticated SQLite snapshot can verify history in a new directory but does not contain raster assets or restore model permissions. See the [current decision](FINAL_OUTSTANDING_BLOCKER_REPORT.md).

## Multispectral workflow · 14 December 2026

~~~text
Surface reflectance and quality bands
    ↓
Validated single grid or ordered pair of matching grids
    ↓
Scale and offset, valid pixels, cloud screening
    ↓
Windowed spectral operation selected from the question
    ↓
Source-grid GeoTIFF and histograms
    ↓
Workspace legend, overlay where RGB is valid, report and download
~~~

A threshold fraction divides strictly exceeding pixels by eligible pixels. It is not a surveyed class area. In the Pune case 1,472 of 13,167 pixels exceeded 0.4 NDVI. The learned optical adapter continues to consume RGB. The [frozen evaluation](FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md) explains why calibration stays offline and why further validation is necessary.
