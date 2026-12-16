<p align="center"><img src="apps/web/public/illustrations/satellite.png" width="146" alt="SatQuery orbital satellite"></p>
<h1 align="center">SatQuery AI</h1>
<p align="center"><strong>An interactive multimodal vision-language assistant for remote sensing</strong></p>
<p align="center">Ask a question about a satellite scene, compare two dates or inspect a predicted change mask.<br>Five trained specialists share a workspace with geospatial tools, traceable inputs and downloadable evidence.</p>
<p align="center"><picture><source media="(max-width: 640px)" srcset="docs/readme/diagrams/mobile-stack.svg"><img src="docs/readme/diagrams/stack.svg" width="930" alt="Python, TypeScript, JavaScript, React, Next.js, Node.js, HTML, CSS, PyTorch, Hugging Face, Transformers, PEFT, LoRA, SmolVLM, CUDA, Kaggle, FastAPI, Pydantic, SQLite, NumPy, Pillow, Rasterio, GDAL, PROJ, pytest, Playwright, Oxlint, PowerShell, Git, GitHub, Vercel and Cloudflare"></picture></p>
<p align="center"><img src="docs/readme/diagrams/status.svg" width="660" alt="Five trained models · local CPU and CUDA · research prototype · remote demo offline"></p>
<p align="center"><a href="#deployment-and-hosting">Demo status</a> · <a href="docs/ARCHITECTURE.md">Documentation</a> · <a href="#specialist-ai-models">AI models</a> · <a href="#system-architecture">Architecture</a> · <a href="#getting-started">Install</a> · <a href="#inference">Results</a> · <a href="https://github.com/altafshaikh7/Satellite-Sensing-AI/issues">Issues</a></p>

## Contents

| Explore | Build | Evaluate |
|---|---|---|
| [Problem](#problem-statement) · [Solution](#solution) · [Features](#key-features) | [Frontend](#frontend-architecture) · [Backend](#backend-architecture) · [API](#api-reference) | [Performance](#model-performance-and-evaluation) · [Screens](#application-interface) |
| [Workflow](#workflow) · [Stack](#technology-stack) | [Storage](#database-and-storage) · [Security](#security-architecture) · [Structure](#project-structure) | [Tests](#testing-and-verification) · [Applications](#real-world-applications) |
| [Routing](#routing) · [Training](#model-development-and-training) · [Raster tools](#geospatial) | [Setup](#getting-started) · [Usage](#how-to-use-satquery-ai) · [Contribute](#contributing) | [Limitations](#scientific-limitations) · [Roadmap](#roadmap) · [References](#references) |

## Problem Statement

**ISRO · Department of Space · PS 26167** asks how people can extract useful information from remote sensing imagery through text. This independent academic implementation uses the [project's transcription of the requirements](docs/ISRO_REQUIREMENTS.md). Official title wording, judging weights and institutional acceptance have not been independently confirmed.

An analyst asking whether buildings changed must distinguish appearance from physical change. A displaced pixel grid can create edges everywhere. Optical reflectance and radar backscatter respond to different properties of the same scene. A natural-language answer alone cannot locate the change or establish its cause.

The research question is whether students, GIS users and domain researchers can move between questions, imagery and measurable evidence without manually operating a different tool for every sensor. The target includes single-image VQA, captioning or grounding, temporal and joint optical–SAR reasoning, automatic specialist selection and accountable outputs on unseen imagery.

<a id="solution"></a>
## Our Solution — SatQuery AI

Upload once, inspect the detected metadata and ask follow-up questions against stored image IDs. Choose a specialist directly or let Workspace plan compatible steps. The server checks the plan against the registered models, executes the approved operations and keeps the original prediction with the evidence.

| Existing challenge | SatQuery AI approach | Implemented outcome | Current limitation |
|---|---|---|---|
| Different sensor encodings | Separate input contracts | Explicit rejection or a compatible adapter | Tags cannot establish calibration |
| Two dates, two questions | Separate temporal language and segmentation steps | Answer and spatial evidence can be inspected together | Mask has no semantic class |
| Misleading precision | Separate measurements from predictions | Valid pixels and index distributions remain inspectable | Text confidence is uncalibrated |
| Reproducing an answer | Hash inputs and record execution | Per-analysis JSON and supported artifacts | Private model packages required |

## Key Features

| Capability | Status | Boundary |
|---|---|---|
| Optical scene questions and captions | Verified locally | RGB display imagery, no learned box grounding |
| Temporal VQA and pixel localization | Verified locally | Ordered frames for language, binary change for segmentation |
| SAR interpretation and paired fusion | Experimental | Fixed radar encodings, limited category reliability |
| TIFF inspection, previews, overlap and alignment | Implemented | Reprojection requires an explicit operation |
| Multispectral indices, composites and temporal NDVI | Implemented | Deterministic calculations on calibrated bands |
| Manual selection and automatic routing | Implemented | Rules can abstain or misclassify |
| Image reuse, deletion, history and exports | Verified locally | Owner-scoped, retention constraints apply |
| Responsive authenticated workspace | Verified locally | CPU or CUDA, private weights |
| Remote demonstration | Blocked | Public tunnel DNS failed |

## Workflow

![Animated vertical workflow from upload to model evidence and export](docs/readme/animations/end-to-end-workflow.gif)

[Static workflow](docs/readme/diagrams/end-to-end-workflow.svg) · Uploads are validated before analysis. The question and image roles select a model or tool. Each completed step contributes a result or an explicit error to the trace.

~~~mermaid
flowchart TD
    A[Choose imagery] --> B[Authenticated upload and metadata checks]
    B --> C[Question and image roles]
    C --> D{Compatible plan?}
    D -->|No| E[Explain missing conditions]
    D -->|Yes| F[Submit and run steps]
    F --> G[Model prediction or raster measurement]
    G --> H[Inspect images and evidence]
    H --> I[Download report and available artifacts]
~~~

## System Architecture

![Application layers from browser to private result delivery](docs/readme/diagrams/system-architecture.svg)

~~~mermaid
flowchart TD
    UI[Static Next.js client] --> API[FastAPI and session boundary]
    API --> S[Operator service]
    S --> P[Signed plans and job lifecycle]
    P --> W[Monitored workers]
    W --> R[Rasterio and PROJ tools]
    W --> M[Registry and PyTorch adapters]
    M --> F[Dedicated Fusion process]
    S --> DB[(SQLite records)]
    W --> FS[Private imagery and outputs]
    FS --> V[Integrity and output checks]
    V --> S
~~~

## Technology Stack

The [technology strip](docs/readme/diagrams/stack.svg) uses Simple Icons where available and type for the other tools. The web [manifest](apps/web/package.json) and [lock](apps/web/package-lock.json) pin the frontend. The workstation, laptop qualification and Linux profiles have separate Python locks.

| Layer | Technology | Purpose | Actual usage |
|---|---|---|---|
| Frontend | <img src="docs/readme/diagrams/react.svg" alt="" width="18"> Next.js 16.4.6, React 19.3.1, TypeScript 5.9.3 | Browser interface | Static App Router pages, HTML and responsive CSS |
| Backend | <img src="docs/readme/diagrams/fastapi.svg" alt="" width="18"> Python, FastAPI, Pydantic, Uvicorn | Typed API | Validate requests and serve loopback HTTP |
| AI | <img src="docs/readme/diagrams/pytorch.svg" alt="" width="18"> PyTorch, NVIDIA CUDA | Tensor execution | CPU or explicit GPU profile |
| Vision-language | <img src="docs/readme/diagrams/huggingface.svg" alt="" width="18"> SmolVLM, Transformers | Decode visual questions | Ordered image and text prompts |
| Adaptation | <img src="docs/readme/diagrams/huggingface.svg" alt="" width="18"> Hugging Face PEFT, LoRA | Learn task-specific projections | Four adapter families |
| Computer vision | <img src="docs/readme/diagrams/numpy.svg" alt="" width="18"> Pillow, NumPy, Siamese U-Net | Pixel processing | RGB inputs, masks, statistics |
| Geospatial | <img src="docs/readme/diagrams/numpy.svg" alt="" width="18"> Rasterio, GDAL, pyproj, PROJ | Grids and coordinate systems | Band reads, transforms and exports |
| Storage | <img src="docs/readme/diagrams/sqlite.svg" alt="" width="18"> SQLite and filesystem | Durable state | Authenticated records and hashed files |
| Authentication | <img src="docs/readme/diagrams/fastapi.svg" alt="" width="18"> Python and Node cryptography | Limit access | Local sessions, bearer verification and relay HMAC |
| Testing | <img src="docs/readme/diagrams/pytest.svg" alt="" width="18"> pytest, Playwright, TypeScript, Oxlint | Validate integrations | API, browser and scoped static checks |
| Deployment | <img src="docs/readme/diagrams/vercel.svg" alt="" width="18"> Vercel, Microsoft Dev Tunnels, Cloudflare, Node.js 24 | Optional remote path | Private Microsoft HTTPS tested with synthetic data |
| Development | <img src="docs/readme/diagrams/git.svg" alt="" width="18"> Git, GitHub, PowerShell, npm, uv | Maintain the build | Versioned source and isolated installs |
| Training | <img src="docs/readme/diagrams/kaggle.svg" alt="" width="18"> Kaggle notebooks and offline scripts | Adapt and evaluate | Export separately reviewed packages |

## Specialist AI Models

Four language adapters share a model family. Each has its own task vocabulary, input order and preprocessing contract. The fifth network produces a spatial raster directly. Selecting by these contracts avoids asking a text generator to invent change polygons.

| Model | Architecture | Input | Task | Training data | Metric | Result | Scientific status |
|---|---|---|---|---|---|---|---|
| Optical V4 | SmolVLM 256M | RGB | VQA, caption | BigEarthNet.txt | RSVQA-LR exact | 37.32% | Transfer gaps |
| CDVQA V1 | SmolVLM 256M | Two dates | Temporal VQA | CDVQA | Sample exact | 55.50% | Control failures |
| CD-V1 | Siamese U-Net | RGB pair | Change mask | SECOND-derived | Change F1 | 62.29% | Internal holdout |
| SAR-V1 | SmolVLM 500M | VV, VH | Scene QA | EuroSAT-SAR, ONERA | Internal exact | 66.375% | Class-sensitive |
| Fusion V1 | SmolVLM 500M | Optical + radar | Joint QA | BigEarthNet patches and text | Native VQA | 51.69% | Experimental |

### Optical V4

For initial scene inspection, [Optical V4](backend/app/ai/lora.py) binds a single PIL RGB image and the original question to the saved chat template. The vision encoder supplies 64 image tokens. The processor uses a 512-pixel longest-edge setting without splitting. Greedy decoding produces a short answer or caption. Location, season and area statements need outside evidence.

### CDVQA V1

To ask about the direction of change, [the temporal adapter](docs/TWO_MODEL_VERIFICATION.md) places the earlier frame first, with 128 image tokens across the pair and a 48-token generation cap. Reversing the dates changes the question. A positive answer on identical images is a documented false alarm. Use this output to prioritize visual review.

### CD-V1

For localization, the [shared encoder](training/change_model.py) extracts four feature scales from both dates. Absolute differences feed a bridge and three bilinear upsampling blocks with skip connections. A single-channel head predicts change. This symmetric comparison loses direction. The [adapter](backend/app/ai/change.py) supports native 512-pixel windows and explicit overlapping tiles with averaged logits. Threshold 0.5 yields a masked GeoTIFF and PNG views. Count × projected pixel area estimates grid area only where units permit.

### SAR-V1

Radar can reveal surface structure when optical views are obscured. [SAR-V1](backend/app/ai/sar.py) requires finite 64 × 64 float32 dB patches in VV, VH order. It applies the training floor rule and percentile normalization to VV, VH and their difference. The image encoder and question drive greedy generation up to 48 tokens. Scene labels do not delineate individual parcels or water boundaries.

### Fusion V1

[The isolated Fusion runtime](backend/app/ai/fusion.py) consumes two ordered 120 × 120 encoded RGB composites. Optical comes first, then the radar display representation. Verify grids or explicitly confirm prealignment of plain TIFFs and confirm the encoding. Both images enter the prompt for questions or captions. This **experimental research prototype** has no demonstrated consistent benefit over the stronger single input.

<a id="inference"></a>
## Qualitative Results — Real AI Inference

Local Edge captures from the 16 December documentation run. The browser loaded the published source's static export and sent authenticated requests to the real loopback API. The capture checked the returned specialist and CUDA device. Previews use mapped RGB where available or a first-band stretch. They are distinct from the model tensors. Reference labels are identified where available.

### Optical V4 · local CUDA

![Optical V4 application result with one sentinel-2 true-color crop](docs/readme/results/optical-v4-result.png)

**Optical V4** · One Sentinel-2 true-color crop. **Request** — Is there vegetation in the image?
**Output** — `no`. This negative response is questionable given the visible vegetation-like texture. No field labels establish the answer.

<details><summary>Optical V4 animated processing path</summary>

![Optical V4 input, processing and output](docs/readme/animations/optical-v4-workflow.gif)

[Static Optical V4 architecture](docs/readme/diagrams/optical-v4-workflow.svg)
</details>

### CDVQA V1 · local CUDA

![CDVQA V1 application result with october then december 2018, same optical window](docs/readme/results/cdvqa-v1-result.png)

**CDVQA V1** · October then December 2018, same optical window. **Request** — Have the areas of buildings changed in the first image?
**Output** — `yes`. A change assertion alone gives neither location nor amount. No building annotation verifies it.

<details><summary>CDVQA V1 animated processing path</summary>

![CDVQA V1 input, processing and output](docs/readme/animations/cdvqa-v1-workflow.gif)

[Static CDVQA V1 architecture](docs/readme/diagrams/cdvqa-v1-workflow.svg)
</details>

### CD-V1 · local CUDA

![CD-V1 application result with a separate aligned sentinel-2 window from the same two dates](docs/readme/results/cd-v1-result.png)

**CD-V1** · A separate aligned Sentinel-2 window from the same two dates. **Request** — Analyze Changes (button, no language prompt)
**Output** — `55,541 changed pixels (21.19%)`. 206,603 unchanged, 262,144 valid and zero excluded. Color and illumination differences can trigger false positives. No independent mask is available for this pair.

| Earlier preview | Later preview | Predicted mask | Overlay |
|---|---|---|---|
| ![Earlier](docs/readme/results/cd-v1-before.png) | ![Later](docs/readme/results/cd-v1-after.png) | ![Binary prediction](docs/readme/results/cd-v1-change-mask.png) | ![Overlay on later date](docs/readme/results/cd-v1-change-overlay.png) |

<details><summary>CD-V1 animated processing path</summary>

![CD-V1 input, processing and output](docs/readme/animations/cd-v1-workflow.gif)

[Static CD-V1 architecture](docs/readme/diagrams/cd-v1-workflow.svg)
</details>

### SAR-V1 · local CUDA

![SAR-V1 application result with eurosat-sar highway patch](docs/readme/results/sar-v1-result.png)

**SAR-V1** · EuroSAT-SAR Highway patch. **Request** — What is the primary scene category in this SAR image?
**Output** — `permanent crop`. Incorrect. The dataset scene label is Highway. The label does not describe every pixel.

<details><summary>SAR-V1 animated processing path</summary>

![SAR-V1 input, processing and output](docs/readme/animations/sar-v1-workflow.gif)

[Static SAR-V1 architecture](docs/readme/diagrams/sar-v1-workflow.svg)
</details>

### Fusion V1 · local CUDA

![Fusion V1 application result with paired bigearthnet optical and radar displays](docs/readme/results/fusion-v1-result.png)

**Fusion V1** · Paired BigEarthNet optical and radar displays. **Request** — Does this satellite image include pastures?
**Output** — `yes`. Matches the validation answer. The pair shares a documented grid. One match cannot establish that both modalities contributed.

<details><summary>Fusion V1 animated processing path</summary>

![Fusion V1 input, processing and output](docs/readme/animations/fusion-v1-workflow.gif)

[Static Fusion V1 architecture](docs/readme/diagrams/fusion-v1-workflow.svg)
</details>

[Image sources, modifications and terms](docs/readme/CREDITS.md) · Contains modified Copernicus Sentinel data (2018) for the optical and temporal examples. No raw TIFF, private evaluation archive or checkpoint is included.

## Model Performance and Evaluation

The [five-model recount](docs/FINAL_MODEL_ACCURACY_AND_BENCHMARK_REPORT.md) and [later frozen-model evaluation](docs/FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md) use different populations. The public LR test supersedes the older 100-question sample. These historical results are independent project measurements, without official leaderboard or ISRO certification.

| Model | Base | Modality | Task | Evaluation | Sample count | Metric | Verified score | Status |
|---|---|---|---|---|---|---|---|---|
| Optical V4 | 256M | RGB | Binary QA | Internal development | 2,270 | Exact | 1,768 correct (77.89%) | Development |
| Optical V4 | 256M | RGB | Caption | Internal development | 1,135 | Mean ROUGE-L F1 | 54.60% | Development |
| Optical V4 | 256M | RGB | Open QA | RSVQA-LR test | 10,004 on 100 images | Exact, macro | 3,733 correct (37.32%), 26.72% macro | Full LR split |
| Optical V4 | 256M | RGB | QA and caption | VRSBench | 22 questions, 5 captions | Exact, ROUGE-L F1 | 4/22, 15.00% | Diagnostic |
| CDVQA V1 | 256M | Temporal | QA | CDVQA validation | 400 on 255 pairs | Normalized exact | 222 correct, 178 wrong | Sample replay |
| CD-V1 | U-Net | Temporal | Segmentation | SECOND-derived | 968 scenes | Change F1, IoU | 62.29%, 45.23% | Held out internally |
| SAR-V1 | 500M | Radar | QA | Mixed holdout | 800 | Exact | 531 correct, 269 wrong | Internal |
| Fusion V1 | 500M | Paired | QA | Native questions | 8,831 across 1,082 pairs | Accuracy | 4,565 correct, 4,266 wrong | Separate project evaluation |

- **Optical.** Trimmed, case-folded LR answers include 888 invalid predictions counted wrong. Presence 49.34%, comparison 54.95%, counting 2.58%, rural/urban 0/100. ROUGE-L compares subsequences and cannot certify factual accuracy. All five diagnostic VRSBench captions had unsupported geography or season details.
- **Temporal.** The original run scored 220/400. The controlled replay normalized references and predictions symmetrically. Binary 107/150 included 22 false positives and 21 misses. Several questions share one pair.
- **Masks.** Pooled counts give precision 62.62%, recall 61.96%, mean two-class IoU 64.12% and pixel accuracy 85.10%. Accuracy credits unchanged background. Change F1 is 2TP/(2TP+FP+FN), and change IoU is TP/(TP+FP+FN). Counts were recounted from scene records, with no full independent mask regeneration.
- **Radar.** The 100 unsupported prompts all matched. Removing them gives 431/700 (61.57%). Per 100, scene binary 88, scene class 77, coverage binary 82, dominant cover 56, scene caption 72, multilabel 27 and land-cover caption 29. Permanent-water positive recall was 0/8. These questions have no box-grounding score.
- **Fusion.** Binary 3,385/5,621 and multiple choice 1,180/3,210. On 970 captions, token F1 was 9.97% and ROUGE-L F1 7.33%. Paired minus radar-only on matched questions had a 95% interval of −4.10 to +3.48 percentage points. No overall project accuracy is meaningful.

![Matched Fusion ablation. Paired 247, optical 234, radar 249 and question only 189 out of 512](docs/readme/diagrams/model-benchmarks.svg)

## Application Interface

| Home and model choices | Registered capabilities |
|---|---|
| ![Home](docs/readme/screenshots/home.png) | ![Models](docs/readme/screenshots/models.png) |
| **Upload a single scene** | **Automatic Workspace** |
| ![Upload](docs/readme/screenshots/optical.png) | ![Workspace](docs/readme/screenshots/workspace.png) |

[Mobile home at 390 px](docs/readme/screenshots/mobile.png) · [Illustration sources](apps/web/public/illustrations/sources.json)

<a id="routing"></a>
## Intelligent Model Routing and Orchestration

The [planner](backend/app/service.py) matches question clauses to known intents, checks image count and modality and consults the [registry](backend/app/ai/registry.py). A manual task still passes compatibility checks. An ordered pair can support a temporal answer followed by a change mask. A quantitative index goes to raster code. Missing inputs or unsupported grounding can block the plan. This is deterministic routing. The corrected 36- and 20-case development replays measure dispatch on known cases, separately from answer quality.

![Rule-based branch selection](docs/readme/animations/model-routing.gif)

[Static decision flow](docs/readme/diagrams/model-routing.svg)

## Model Development and Training

![Offline model development, split checks, optimization, export and integration](docs/readme/animations/model-training-pipeline.gif)

[Static training flow](docs/readme/diagrams/model-training-pipeline.svg) · Image and reference joins precede task formatting. Review duplicate images, geography and time across splits. Adapters store learned changes to frozen bases. The segmentation network learned from paired masks. Checkpoint restoration requires matching optimizer and schedule state for training. Serving only imports reviewed inference files.

| Model | Dataset | Architecture | Training method | Parameters | Epochs | Selected checkpoint | Evaluation protocol |
|---|---|---|---|---|---|---|---|
| Optical | BigEarthNet.txt, 17,667/17,745 completed, 78 skipped | 256M Instruct | FP16 Q/V LoRA rank 8, alpha 16 | 755,712 saved adapter elements | Schedule recorded | 04437 | Development and external LR |
| CDVQA | 65,967 temporal QA rows | 256M Instruct | FP16 Q/V LoRA 8/16 | 755,712 saved elements | Schedule recorded | 16492 | Sampled validation |
| CD | SECOND-derived 1,599 training, 400 development | Siamese U-Net | From scratch | 783,425 | 30 configured | Best development IoU, epoch 28 | 968 internal holdout |
| SAR | 3,000 EuroSAT-SAR + 1,046 ONERA S1_GRD_LC images | 500M Instruct | LoRA 16/32 | 3,685,376 adapter elements | One initial + targeted pass | v2 00702 | Mixed 800 |
| Fusion | 2,615 train pairs, 80 development, 28,891 rows per epoch | 500M Instruct | LoRA 8/16 | 917,504 trainable | 2 | 3612 | Separate 1,082 pairs |

Optical and temporal used learning rate 5e−5, accumulation 4 and training lengths 384/512. The original base commit and complete optimizer lineage remain unconfirmed. The serving revision begins `d039ab0d`. CD used AdamW 0.001, batch 8, 256 crops, BCE with logits plus Dice and cosine scheduling. SAR used 19,271 balanced QA records followed by 8,422 draws (7,530 unique rows), batch 4 × 3, learning rates 2e−4 and 5e−5. Fusion used AdamW 1e−4, batch 4 × 4, seed 42 and 57,782 presentations. The 500M family uses revision `753c1752`. SAR verifies 507,482,304 base parameters. Adapter counts exclude the base. A matched hash verifies identity, while independent data are needed to test generalization.

<a id="geospatial"></a>
## Geospatial Intelligence and Image Processing

![From raster inspection to validated model inputs and derived products](docs/readme/animations/geospatial-processing.gif)

[Static processing flow](docs/readme/diagrams/geospatial-processing.svg) · [Band rules and QA](backend/app/geospatial/indices.py)

| Format | Input type | Operations | Required metadata | Limits |
|---|---|---|---|---|
| TIFF | Optical display or encoded patch | Preview, supported inference | Correct band identity, dtype and encoding | No inferred CRS |
| GeoTIFF | Single or paired | Grid checks, alignment, statistics, model-specific inference | Transform, CRS, dimensions, valid coverage and roles | Decoding cannot certify sensor compatibility |
| Multispectral TIFF | Surface reflectance | Composites, indices and deltas | Multispectral modality, radiometric unit, calibration reference and identified bands | Some tools require sensor tags |
| Radar TIFF | Backscatter or encoded composite | SAR or Fusion under distinct contracts | Polarization and units or verified display encoding | No arbitrary raw SAR conversion |
| PNG/JPEG | Approved benchmarks | Controlled evaluation only | Authorized benchmark provenance | Excluded from normal uploads |

Compare resolution, overlap, affine, CRS and order before analysis. Apply explicit reprojection where supported. NoData, masked cells, nonfinite values and invalid denominators are excluded. Reflectance must be in [0,1]. Apply available quality masks. Missing QA leaves cloud contamination possible. Preserve the source grid for scientific exports. Display subsampling never determines reported counts.

| Tool | Formula using NIR N, red R, green G, blue B, SWIR S1/S2 and red edge E |
|---|---|
| NDVI / NDRE | (N−R)/(N+R) or (N−E)/(N+E) |
| NDWI / MNDWI | (G−N)/(G+N) or (G−S1)/(G+S1) |
| NDBI / NBR | (S1−N)/(S1+N) or (N−S2)/(N+S2) |
| SAVI | 1.5(N−R)/(N+R+0.5) |
| EVI | 2.5(N−R)/(N+6R−7.5B+1) |
| Temporal vegetation | Later NDVI minus earlier NDVI on valid overlap |

True and false color use RGB and NIR/red/green respectively. These are deterministic band operations. A high index alone cannot establish a semantic class.

## Frontend Architecture

![Static pages, session state, typed requests and output views](docs/readme/diagrams/frontend-architecture.svg)

The [App Router](apps/web/app) exports static pages with trailing slashes. The layout shares navigation, CSS and a session provider. The upload component streams file bytes and exposes progress. Feature pages track selections, disable actions during execution and surface validation failures. The local server resolves exported pages and Flight resources. The optional Vercel relay is server-side.

| Route | Page | Purpose | Component or feature | API dependency |
|---|---|---|---|---|
| `/` | Home | Select a task | ReferenceHome | History |
| `/dashboard` | Dashboard | Inspect activity | Dashboard | Overview |
| `/workspace` | Workspace | Automatic planning | Workspace | Images, plans |
| `/analysis/optical` | Optical | Single frame | Analysis | VQA |
| `/analysis/change-vqa` | Temporal | Ordered questions | Analysis | Change VQA |
| `/analysis/change-detection` | Detection | Compare pixels | Analysis | Change mask, artifacts |
| `/analysis/sar` | Radar | Scene queries | Analysis | SAR interpretation |
| `/analysis/fusion` | Fusion | Confirm paired encoding | Analysis | Optical–SAR |
| `/analysis/multispectral` | Laboratory | Spectral tools | Workspace | Raster operations |
| `/models` | Models | Check readiness | Models | Capabilities |
| `/images` | Library | Manage uploads | Library | Images, deletion |
| `/images/detail` | Image | Inspect an asset | AssetDetail | Metadata, preview |
| `/jobs` | Jobs | Monitor, cancel, retry | HistoryList | Analyses |
| `/results` | Results | Browse executions | HistoryList | History |
| `/results/detail` | Result | Inspect a trace | ResultsDetail | Analysis and artifacts |
| `/reports` | Reports | Download JSON | HistoryList | Report |
| `/evaluation` | Evaluation | Score submitted predictions | Evaluation | Scoring |
| `/settings` | Settings | Manage access | Settings | Session and status |
| `/help` | Help | Usage and credits | Help | Static content |

## Backend Architecture

![Authenticated request lifecycle](docs/readme/diagrams/backend-architecture.svg)

[FastAPI](backend/app/api.py) selects an owner service after authentication. Pydantic contracts constrain tasks and options. The service references existing image hashes, plans steps and persists submissions. Running an analysis executes monitored jobs. Read the trace for per-step failure even after an HTTP success. A retry is an explicit operation. Neural execution is serialized in the qualified profile. Fusion can reuse its private worker and releases it when switching specialists.

## API Reference

Prefix each path with `/api`. **Owner** means a valid local session or an authorized bearer with the request marker `X-SatQuery-Request: 1`. Browser mutations must pass origin checks. **Local** refers to the launcher's private browser flow. Use the [session client](apps/web/components/session.tsx) and [wire types](apps/web/lib/types.ts) for the exact request context.

| Method | Endpoint | Purpose | Auth | Request | Response |
|---|---|---|---|---|---|
| POST | `/session/bootstrap` | Exchange launch ticket | Local | Ticket JSON | Session cookie |
| POST | `/session/logout` | End session | Local | Session | Cookie clearing |
| GET | `/status` | Check limits | Owner | — | Service flags |
| GET | `/capabilities` | Inspect registry | Owner | — | Availability and contracts |
| GET | `/overview` | Activity totals | Owner | — | Counts and snapshot |
| GET | `/images` | List assets | Owner | — | Image array |
| POST | `/images` | Validate and stage | Owner | TIFF bytes | 201 image record |
| GET | `/images/{image_id}` | Inspect | Owner | Path | Metadata |
| GET | `/images/{image_id}/preview` | Display | Owner | Path | PNG |
| GET | `/images/{image_id}/download` | Original | Owner | Path | TIFF |
| DELETE | `/images/{image_id}` | Request removal | Owner | Path | Deletion result |
| GET | `/images/deletions` | Check pending work | Owner | — | Deletion states |
| POST | `/pairs/validate` | Check alignment | Owner | Align Job | Pair validation |
| POST | `/plans` | Route intent | Owner | Query JSON | Plan or refusal |
| POST | `/operations/plan` | Explicit tool | Owner | Job JSON | Plan |
| POST | `/plans/{plan_id}/submit` | Persist plan execution | Owner | Path | 201 analysis |
| GET | `/analyses` | Page history | Owner | offset, limit | Items and total |
| GET | `/analyses/{id}` | Poll execution | Owner | Path | Trace |
| POST | `/analyses/{id}/run` | Execute | Owner | Path | Execution trace |
| POST | `/analyses/{id}/cancel` | Request cancellation | Owner | Path | State |
| POST | `/analyses/{id}/retry` | Retry eligible failure | Owner | Path | Retry result |
| GET | `/analyses/{id}/report` | Export trace | Owner | Path | JSON download |
| GET | `/analyses/{id}/artifacts/{step}/{artifact}` | Fetch verified output | Owner | Zero-based indices | Binary file |
| POST | `/evaluations/score` | Score predictions | Owner | Manifest, predictions, split | Metrics only |

Send raw `application/octet-stream` with `X-Raster-Extension` set to `.tif` or `.tiff`. Optional `X-Raster-Name` carries the URL-encoded basename. The upload is not multipart. Insert the returned ID into this illustrative plan request, then submit the returned plan ID, run the analysis and inspect its trace.

~~~json
{"image_ids":["<returned-image-id>"],"task":"vqa","question":"Is there vegetation in the image?"}
~~~

Example authenticated GET of `/api/status` from this isolated documentation session. Always read the active limit. The schema default is 512 MiB and operators can configure a smaller budget.

~~~json
{"service":"SatQuery AI","public_ready":false,"model_execution_available":true,"upload_limit_bytes":33554432}
~~~

The server disables Swagger, ReDoc and public OpenAPI routes. Consult the [route definitions](backend/app/api.py) and [query schema](backend/app/service.py) locally. Submission persists work. Explicitly call run, which can hold the connection through execution. Another authorized request can read the trace while a job is active. Poll with backoff, stop on a terminal state and inspect the trace before retrying an interrupted request.

Omit the task for automatic interpretation. Never assume a blocked plan can be submitted. Distinguish missing access (401/403), absent records (404), incompatible state (409), unsupported type (415) and schema errors (422). A score request cannot reproduce inference by itself.

## Database and Storage

![Logical record relationships within one operator store](docs/readme/diagrams/database-architecture.svg)

These are logical references. [SQLite](backend/app/pipeline/state.py) stores named payloads and MACs in a records table. Read-only snapshots keep status queries separate from write transactions.

| Store | Data | Technology | Lifecycle | Access |
|---|---|---|---|---|
| Asset store | TIFFs and metadata | Files, signed manifests | Validated intake, owner deletion with reference checks | Private |
| State | Asset, model, plan, analysis and job references | SQLite | Durable transactions and recovery | Private |
| Outputs | Masks, indices, PNGs | Hash-checked files | Linked to steps | Private |
| Reports | Execution and provenance | Trace serialized on demand | Reconstructed from records | Private |
| Model packages | Weights, processors, approvals | Versioned directories | Verify before load | Private |
| Recovery | Store snapshot and encrypted objects | Backup and recovery utilities | Test restoration separately, keep keys apart | Private |

See [backup](backend/app/pipeline/backup.py), [recovery](backend/app/recovery.py) and [recovery test scope](docs/FINAL_DEPLOYMENT_READINESS_REPORT.md). Never assume deleting an upload purges backups. Keep databases, tokens, model packages, restricted imagery and raw evaluations outside Git.

## Security Architecture

![Local and optional remote trust boundaries](docs/readme/diagrams/security-architecture.svg)

The launcher binds loopback. A five-minute single-use ticket establishes a browser session lasting up to eight hours or restart. Advanced operator access keeps the bearer in memory. Signed manifests protect integrity subject to signing-key security. File and byte limits, deadlines and monitored workers reduce risk. They do not provide a hard OS sandbox.

The optional relay checks the exact site and owner digest. A fresh proof precedes forwarding. HMAC-SHA256, timestamp, nonce, host, path and body checks restrict requests. The gateway limits requests to 240/minute and job starts to six/minute. Proof exchanges consume capacity. Never expose the API port, reuse stale tunnel settings or place secrets in browser variables. Recheck release signatures and dependency advisories before exposure.

## Deployment and Hosting

**Remote demo offline · 16 December 2026.** The intended host `satellite-sensing-ai.vercel.app` returned HTTP 404. The prior Cloudflare tunnel registered, but its hostname returned NXDOMAIN at both authoritative DNS servers and public resolvers. Cloudflare HTTPS rejection could not be verified. Deployment was withheld. No remote inference was demonstrated. Additional hosting spend during the attempt was ₹0.

**Private Microsoft alternative.** [Manual PowerShell commands and verification](docs/MICROSOFT_DEV_TUNNELS.md) cover connect-only access and the two-hour gateway. The real Microsoft edge passed a synthetic TIFF upload, metadata job, polling, report and original download from a locally executed relay. Vercel and remote neural inference remain unverified. The diagram below documents the earlier Cloudflare path.

![Intended owner demo path, blocked at public DNS](docs/readme/animations/deployment-workflow.gif)

[Static deployment boundaries](docs/readme/diagrams/deployment-architecture.svg) · [Runbook](docs/CLOUDFLARE_QUICK_TUNNEL.md)

| Component | Location | Technology | Responsibility | Status |
|---|---|---|---|---|
| Local web app | Workstation | Static export and FastAPI | UI and authenticated API | Local only |
| Hosted frontend | Vercel Hobby | Static assets, server relay | Origin and owner checks | Configured project, no working deployment |
| Private tunnel | Microsoft Dev Tunnels | Connect token + signed requests | Synthetic round trip passed, test resource removed |
| Tunnel | Cloudflare | Temporary HTTPS | Connect gateway on 8787 | DNS blocked, stopped |
| Gateway | Laptop | Node.js | Pin one origin and sign exchanges | Two-hour session, stopped |
| Inference | Awake laptop | PyTorch CPU or CUDA | Run trained models | Locally qualified |
| Independent hosting | Future host | Native Linux candidate | Remove laptop dependency | Capacity and approvals pending |

Quick Tunnels have no uptime guarantee, use a new hostname each session and lack SSE. The relay uses polling and 3 MiB upload pieces within a 32 MiB TIFF limit. Remote deadlines and output limits need live tests. No permanent free GPU service is assumed.

## Project Structure

[Full tracked tree](docs/readme/PROJECT_STRUCTURE.md) · Selected working paths

~~~text
Satellite-Sensing-AI/
├── apps/
│   └── web/
│       ├── api/relay.mjs
│       ├── app/
│       ├── components/
│       ├── features/
│       ├── lib/
│       ├── public/
│       └── vercel.json
├── backend/
│   └── app/
│       ├── ai/
│       │   ├── registry.py
│       │   └── runtime.py
│       ├── geospatial/
│       ├── pipeline/
│       │   └── state.py
│       ├── schemas/
│       ├── api.py
│       ├── local_sessions.py
│       └── service.py
├── deploy/
│   ├── laptop/
│   ├── native/
│   └── space/
├── docs/
│   └── readme/
│       ├── animations/
│       ├── diagrams/
│       ├── results/
│       └── screenshots/
├── scripts/
├── tests/
├── training/
├── .env.example
├── requirements.lock.txt
└── README.md
~~~

### Frontend components

| Path under apps/web | Technology | Purpose | Function |
|---|---|---|---|
| app, features | Next.js | Route wrappers and views | Bind tasks to Analysis and Workspace |
| components/session.tsx, upload.tsx | React | Shared client | Authenticate, abort and track uploads |
| lib/types.ts, errors.ts | TypeScript | API contract | Typed records and user errors |
| public, static-export.mjs | Assets and Node | Bundle illustration and pages | Resolve static Flight aliases |

### Backend components

| Path under backend/app | Technology | Purpose | Function |
|---|---|---|---|
| api.py, local.py | FastAPI | Initialize a private workspace | Serve the export and typed endpoints |
| schemas, service.py | Pydantic | Validate and plan | Select legal operations and combine traces |
| pipeline/runner.py, worker.py | Python | Execute bounded jobs | Monitor and validate outputs |

### Model integration

| Module under backend/app/ai | Framework | Responsibility | Workflow |
|---|---|---|---|
| importer.py, registry.py | Metadata contracts | Approve identity and task | Provisioning |
| runtime.py, lora.py | Transformers and PEFT | Load approved adapters | Optical and temporal |
| change.py, sar.py | PyTorch | Mask inference and radar scaling | Detection, SAR |
| fusion.py, fusion_pool.py, fusion_worker.py | Private interpreter | Isolate paired runtime | Fusion |

### Geospatial components

| Module under geospatial | Technology | Responsibility | Input → output |
|---|---|---|---|
| raster_reader.py, metadata.py, validation.py | Rasterio | Decode safely | TIFF → raster metadata |
| pair_validator.py, alignment.py, reprojection.py | PROJ | Compare grids | Pair → checks or aligned raster |
| indices.py, statistics.py, preview.py | NumPy, Pillow | Measure and display | Valid bands → summaries and imagery |

### Database components

| Module | Technology | Responsibility | Data |
|---|---|---|---|
| pipeline/state.py, storage.py | SQLite and files | Records, reservations and access | Durable state |
| pipeline/lifecycle.py, jobs.py | Job contracts | State changes and retry | Job receipts |
| image_management.py, recovery.py | Storage operations | Controlled removal and restoration | Private data |

### Deployment components

| Path | Technology | Responsibility | Environment |
|---|---|---|---|
| scripts/start-local.ps1, start-local.sh | Shell | Launch UI and API | Local workstation |
| deploy/laptop, apps/web/api/relay.mjs | PowerShell and Node | Qualification and authenticated forwarding | Optional demonstration |
| deploy/native, deploy/space | Python | Service and release checks | Candidate hosting only |

### Tests and documentation

| Path | Purpose | Verification |
|---|---|---|
| tests, deploy/laptop, deploy/native | Regression suites | API contracts, validation, storage and boundaries |
| apps/web/*smoke.mjs | Browser workflows | Routes, access and specialist outputs |
| training, scripts | Offline preparation | Objectives, handoff and checkpoint checks |
| docs, PROJECT_PROGRESS.md | Research record | Acceptance scope and dated evidence |

## Getting Started

Start with Git, Node 24 and npm. Windows uses PowerShell and uv to provision CPython 3.12.14. The separate Ubuntu x86-64 CPU lock targets CPython 3.14. For a single-user pilot budget two CPU cores, 8 GiB service RAM plus system headroom and 30 GiB free disk plus backup space. These are [planning values](docs/FINAL_DEPLOYMENT_READINESS_REPORT.md). GPU runs require a compatible NVIDIA driver. The 4 GiB RTX 2050 qualification is specific to the tested profiles.

~~~sh
git clone https://github.com/altafshaikh7/Satellite-Sensing-AI.git
cd Satellite-Sensing-AI
cd apps/web
npm ci
npm run typecheck
npm run build
node static-export.mjs
cd ../..
~~~

A clone supplies the UI, raster tools and model integration code. It cannot reproduce trained answers until an authorized operator provisions the private releases. The following workstation profiles are for local development. Review current advisories before using historical locks. The frontend is served by the backend after export.

### Windows workstation

~~~powershell
& .\scripts\setup-environment.ps1
& .\scripts\install-dependencies.ps1
& .\.venv\Scripts\python.exe -m pip install --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
& .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-inference-cpu.lock.txt
& .\.venv\Scripts\python.exe -m pip check
& .\scripts\start-local.ps1 -Device cpu
~~~

First launch initializes storage and opens the browser. Stop it with Ctrl+C before changing devices. For a compatible GPU use the separate environment.

~~~powershell
& .\scripts\setup-gpu.ps1
& .\scripts\start-local.ps1 -Device cuda
~~~

### Ubuntu CPU workstation

~~~sh
python3.14 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements-linux-cpu.lock.txt
.venv/bin/python -m pip check
# New workspace only
.venv/bin/python -m backend.app.local init
sh scripts/start-local.sh cpu
~~~

Use an interactive desktop for automatic browser launch. On headless machines use the documented private operator connection. Never publish a launch URL. Linux CUDA requires a separately provisioned compatible environment. Do not reuse Windows binaries.

### Authorizing checkpoints

Read [model integration](docs/MODEL_INTEGRATION.md), [training handoff](docs/TRAINING_WORKFLOWS.md) and [local installation](docs/LOCAL_APPLICATION.md). On a new initialized workspace, obtain the exact release, metadata and independently reviewed approval for each version. Verify license, hash, preprocessing, version, task and runtime. For a prepared package in PowerShell, set local path variables interactively and import once.

~~~powershell
$source = Read-Host 'Authorized model directory'
$manifest = Read-Host 'Reviewed metadata JSON path'
$approval = Read-Host 'Private approval JSON path'
& .\.venv\Scripts\python.exe -m backend.app.local import-model --source $source --manifest $manifest --approval $approval
~~~

Fusion needs its separate interpreter and release tree. Follow the [Fusion instructions](docs/LOCAL_APPLICATION.md#fusion-v1-private-installation). Do not overwrite an existing registration. Restart, check Models for all five available IDs and repeat the examples below with authorized inputs. Inspect device, version, image IDs and trace. A green inventory alone cannot establish inference.

| Variable | Purpose | Required | Default or example | Sensitive |
|---|---|---|---|---|
| SATQUERY_DEVICE | Select runtime | Launcher | cpu or cuda | No |
| SATQUERY_CD_TILING | Large CD windows | For tiling | 1 via launcher | No |
| SATQUERY_FUSION_ROOT | Standalone release parent | If nonstandard | Private absolute directory | Private path |
| SATQUERY_CONFIG | Configured API settings | Service mode | Private JSON path | Yes |
| SATQUERY_OPEN_BROWSER | Linux browser policy | Optional | auto | No |
| NEXT_PUBLIC_SATQUERY_RELAY | Build relay UI | Hosted only | 1 | No |
| SATQUERY_SITE, SATQUERY_TUNNEL | Exact origin and provider | Relay only | Approved site, devtunnel or cloudflare | Server config |
| SATQUERY_DEVTUNNEL_TOKEN | Connect-only token for pinned port | Microsoft relay only | Current session | Server secret |
| SATQUERY_LAPTOP | Pinned temporary endpoint | Relay only | Current verified origin | Private |
| SATQUERY_BRIDGE, SATQUERY_CLIENT_HASHES | Request signing and owner check | Relay only | Independent secret and digest | Yes |

| Problem | Likely cause | Resolution |
|---|---|---|
| Missing wheels or native imports | Wrong Python profile | Recreate the intended isolated environment and run pip check |
| CUDA refused | Wheel or driver mismatch | Verify the dedicated profile or explicitly start CPU |
| Model unavailable | Missing approval or wrong digest | Review the original release and registry status |
| Port busy | Existing listener | Identify it before stopping or use `-Port 8001` |
| Unsupported TIFF | Band order, invalid pixels or grid mismatch | Inspect metadata and supply valid data without guessing calibration |
| Authentication expired | Session ended | Relaunch or reconnect securely |
| Missing pages | Incomplete export | Run the web commands above and check the 19 aliases |

## How to use SatQuery AI

1. Open the launcher session, verify the connection and inspect Models.
2. Choose Workspace or a specialist. Upload the required TIFFs in the specified order.
3. Inspect metadata, previews and compatibility messages. Only confirm alignment when source records establish it.
4. Ask a question or choose mask generation. Start analysis once and follow execution in Jobs.
5. Compare the response with the imagery and limitations. Reuse stored images for follow-ups.
6. Open Results or Reports. Download the JSON and supported artifacts, then disconnect.

![Local optical workflow from the home screen to the generated answer, with wait time condensed](docs/readme/animations/application-demo.gif)

[Static result sequence](#inference) · Screen captures condensed for viewing. Timing is illustrative.

| Model | Required input | Example request | Output type |
|---|---|---|---|
| Optical V4 | Optical RGB | Is there vegetation in the image? | Generated answer |
| CDVQA V1 | Earlier and later optical | Have the areas of buildings changed in the first image? | Temporal answer |
| CD-V1 | Aligned RGB pair | Analyze Changes | Mask, overlay and counts |
| SAR-V1 | VV and VH dB | What is the primary scene category in this SAR image? | Scene text |
| Fusion V1 | Optical and encoded radar | Does this satellite image include pastures? | Experimental binary answer |

## Testing and Verification

| Category | Count | Result | Environment | Evidence |
|---|---|---|---|---|
| Regression | 690 | Passed, 0 failures or skips, 18 warnings | Windows, 668 tests + 13 native + 9 laptop | [Qualification](docs/TEMPORARY_LAPTOP_DEPLOYMENT_FINAL_REPORT.md) |
| Real specialist executions | 5 CPU + 5 CUDA | Passed locally | Qualified Windows environments | [Qualification](docs/TEMPORARY_LAPTOP_DEPLOYMENT_FINAL_REPORT.md) |
| Responsive coverage | 19 × 5 per profile | 95/95 per tested profile | Edge, 320–1440 px | [Browser findings](docs/TEMPORARY_LAPTOP_DEPLOYMENT_FINAL_REPORT.md) |
| Web checks | 41 linted files, 19 aliases | TypeScript, Oxlint, production build passed, npm audit reported zero at review | Node 24 | [Dated checks](PROJECT_PROGRESS.md) |
| Relay and boundary | 12 Node, 41 focused Python | Passed, overlapping coverage | Local transport | [Rehearsal](PROJECT_PROGRESS.md) |
| Documentation run | 19 aliases, 5 specialist pages | Clean export and local CUDA captures | Windows Edge | [Results](#inference) |
| Public endpoint | 0 remote model runs | Blocked | DNS and Vercel | [Status](#deployment-and-hosting) |

The clean Edge regression reported no console errors on checked loads. Rapid navigation also produced canceled requests. Historical checks are separate from this documentation build. Use a provisioned test environment with the inference and private recovery test dependencies before running the extended suite.

~~~powershell
& .\.venv\Scripts\python.exe -m pytest -q tests deploy/native deploy/laptop --tb=short
node --test apps/web/relay.test.mjs deploy/laptop/gateway.test.mjs deploy/laptop/boundary.test.mjs
npm.cmd --prefix apps/web run typecheck
npm.cmd --prefix apps/web audit
~~~

## Real-World Applications

| Application | Workflow | Potential benefit | Limitation |
|---|---|---|---|
| Agriculture and forests | NDVI, NDRE, NBR | Compare canopy signals | Season and cloud confounding |
| Urban growth and infrastructure | CD-V1 and CDVQA | Prioritize changed windows | No verified building attribution |
| Flood and disaster review | Radar, NDWI | Screen for follow-up | Water misses preclude safety decisions |
| Land use and environment | Optical and Fusion | Explore scene hypotheses | Class and geographic transfer gaps |
| Water resources | MNDWI and valid coverage | Inspect water-sensitive response | Thresholds require local labels |
| Research and education | All workflows | Compare tools and model errors | Private packages restrict replication |

## Scientific Limitations

The [original acceptance matrix](docs/ISRO_REQUIREMENTS.md) and [latest requirement review](docs/FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md) distinguish working software from scientific acceptance. The binary calibration experiment reduced Brier score from 0.3726 to 0.2477 on 318 questions, with **zero retained answers at 70% confidence**. Historical accuracy cannot be attached to an individual answer.

| Requirement | Status | Evidence | Remaining work |
|---|---|---|---|
| R01 single inputs | Partial | Optical, radar and spectral tools | Learned multispectral evaluation |
| R02 TIFF | Verified in scope | Grid and mask tests | Maintain format boundaries |
| R03 benchmark PNG/JPEG | Verified in scope | Registry and refusal tests | Review each source |
| R04 single VQA | Partial | Full LR test | Counts and VRSBench |
| R05 caption or grounding | Partial | Caption metrics | Factuality, optional learned boxes |
| R06 temporal | Partial | 400 questions | Date controls and official test |
| R07 joint inputs | Partial | Paired ablation | Demonstrate robust dependence |
| R08 adaptation | Partial | Four LoRAs and U-Net | Complete split and training lineage |
| R09 selection | Partial | Rule replays | Independent mixed-intent set |
| R10 validation | Partial | Metadata and pair checks | Sensor provenance |
| R11 evidence | Partial | Masks and statistics | Link language claims to regions |
| R12 uncertainty | Partial | Offline calibration | Transfer and selective coverage |
| R13 audit | Partial | Signed traces | Independent replay |
| R14 GUI | Partial | Edge route checks | Broader accessibility review |
| R15 reports | Partial | JSON and downloads | Validate external workflows |
| R16 benchmarks | Partial | LR complete | HR, VRSBench and official CDVQA |
| R17 target imagery | Blocked | No approved target references | Cartosat-2S and RISAT paired tests |
| R18 reproduction | Partial | Locks and integration tests | Authorized portable releases |

## Roadmap

1. Prioritize count failures, unsupported captions, temporal false positives and radar water misses. Freeze geographic splits before comparison.
2. Test region grounding, learned multispectral inputs and calibration on independent sensors. Compare paired fusion against unimodal and question-only controls.
3. Complete authorized benchmarks and obtain target-sensor labels and masks. Check alignment, radiometry and seasonal shift before drawing conclusions.
4. Qualify durable independent hosting, load limits, recovery and external authentication. No guaranteed permanent free GPU deployment.

## Contributing

Start with [architecture](docs/ARCHITECTURE.md) and [progress](PROJECT_PROGRESS.md). Reproduce a bug with a public or synthetic fixture, record expected and observed behavior, and open a [sanitized issue](https://github.com/altafshaikh7/Satellite-Sensing-AI/issues). Keep changes reviewable. **One file = one commit.**

- Add views in `apps/web/features` with route wrappers and shared session handling. Check keyboard access, mobile widths and genuine failure states.
- Extend request schemas, service validation and API responses together with client types. Test wrong-owner access, invalid inputs and cancellation.
- For a specialist, define metadata, hashes, legal input roles and preprocessing in the [model contract](backend/app/schemas/models.py). Add a trusted adapter, registry/runtime dispatch, explicit approval and resource checks. Update planner, capabilities, interface, smoke tests and model documentation. Retain unavailable states.
- For a tool, specify required bands, units, mask behavior and output schema, then test known arrays, invalid pixels and grid consistency. Preserve historical evidence. Never commit private test data.

## References

- [PS 26167 scope and acceptance criteria](docs/ISRO_REQUIREMENTS.md) · [Project training workflows](docs/TRAINING_WORKFLOWS.md) · [Dataset plan](docs/DATASET_PLAN.md)
- [BigEarthNet.txt paper](https://arxiv.org/abs/2603.29630) · [BigEarthNet v2](https://zenodo.org/records/10891137) · [EuroSAT-SAR](https://huggingface.co/datasets/wangyi111/EuroSAT-SAR) · [SECOND and Siamese change analysis](https://captain-whu.github.io/SCD/)
- [RSVQA-LR](https://zenodo.org/records/6344334) · [VRSBench](https://huggingface.co/datasets/xiang709/VRSBench) · [CDVQA](https://github.com/YZHJessica/CDVQA)
- [SmolVLM 256M](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct) · [SmolVLM 500M](https://huggingface.co/HuggingFaceTB/SmolVLM-500M-Instruct) · [LoRA](https://arxiv.org/abs/2106.09685) · [PEFT](https://huggingface.co/docs/peft/index) · [U-Net](https://arxiv.org/abs/1505.04597)
- [Rasterio](https://rasterio.readthedocs.io/en/stable/) · [PROJ](https://proj.org/) · [PyTorch](https://pytorch.org/) · [FastAPI](https://fastapi.tiangolo.com/) · [Next.js](https://nextjs.org/docs)

## License

No repository-wide license file was present at review. Public visibility does not grant a blanket right to reuse the source, trained weights, imagery or marks. Obtain permission where required. [Figure attribution and terms](docs/readme/CREDITS.md) apply separately.

## Author and Acknowledgements

**Altaf Shaikh** · Independent academic project addressing ISRO PS 26167. Thanks to the dataset authors, Copernicus contributors and the maintainers of the cited software. Agency branding visible in the application identifies the problem context. No official endorsement, certification or operational approval is claimed.
