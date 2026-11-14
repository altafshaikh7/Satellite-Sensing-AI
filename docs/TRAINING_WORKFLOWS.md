# Reusable training, Kaggle execution and export workflows

2026-11-15. Software tooling is implemented; GPU training and real-model execution
remain BLOCKED. Nothing in this document claims an executed training run. The existing
349-test application and approved UI/session architecture are preserved.

## Private Kaggle tools

`training/kaggle-tools.lock.txt` records the actual isolated Windows installation:
kaggle 2.2.5, kagglesdk 0.1.38 and resolved dependencies. The CLI has an undeclared
`six` import; six 1.17.0 was added and both environments pass pip check. This lock is
for operator tools, **not** a tested CUDA/ML training environment.

```powershell
& .\scripts\setup-kaggle.ps1
& .\.venv\Scripts\python.exe -m training.kaggle check
```

Actual result: KAGGLE_AUTH_REQUIRED. The owner must configure authentication privately
using the installed CLI's `auth login`, a private ~/.kaggle/access_token file, legacy
kaggle.json, or supported environment variables. Never paste credentials into chat,
source, configs, notebook cells or frontend forms. Credential discovery recognizes
OAuth credentials.json, access_token/access_token.txt, KAGGLE_API_TOKEN,
KAGGLE_API_V1_TOKEN, and the legacy environment/file mechanism. Presence is not proof
of successful authentication. Execution separately checks the authenticated username
is altafshaikh7781. CLI errors/logs are not printed by the wrapper; successful CLI
output is kept under ignored .cache/kaggle-evidence and must be reviewed privately.
Default help attempted to create ~/.kaggle and was sandbox-denied. Help was verified
using a process-local KAGGLE_CONFIG_DIR under .cache; no global credential directory
or policy was changed. Help printed authentication guidance, not authenticated access.

```powershell
& .\.venv\Scripts\python.exe -m training.kaggle list
& .\.venv\Scripts\python.exe -m training.kaggle files --notebook altafshaikh7781/satquery-ai-training --version 1
& .\.venv\Scripts\python.exe -m training.kaggle pull --notebook altafshaikh7781/satquery-ai-training --version 1 --directory .cache/recovered-v1
& .\.venv\Scripts\python.exe -m training.kaggle status --notebook altafshaikh7781/satquery-ai-training --version 1
& .\.venv\Scripts\python.exe -m training.kaggle logs --notebook altafshaikh7781/satquery-ai-training --version 1
```

Version 1 above demonstrates syntax, not a claim that it contains V3. Pull requires a
new directory. Files lists at most 100 entries per invocation; use the official CLI's
page-token option for further inventory. Never infer absent artifacts from one page.
The existing bounded provisioning CLI now accepts `--notebook` for new owned jobs,
with exact version/file/member/hash still required. Downloaded bytes remain quarantine.
The existing recovery path uses pinned SDK session-output requests for bounded signed
URL retrieval; CLI pull/status/log interfaces are public. Neither route is remotely
verified yet. Do not equate a successful push/status with scientific completion.
Kaggle `quota` in this client describes model-proxy spending, not notebook GPU hours;
GPU allocation/quota must be checked in the account and measured in the actual run.

## Dataset contract and audit

`training.contracts.Manifest` requires source/revision/license reference, explicit
license-review assertion, group definition, preprocessing ModelInput and records.
Each record supplies id, group, official split, task, pixel-answerability review,
question/reference/options and one image (or ordered before/after images). Each image
requires relative path, SHA-256 and byte count; temporal images require timezone-aware
ordered dates. Do not invent these fields from filenames or general knowledge.

The input root is read-only in the Kaggle launcher. Only bounded TIFFs (at most four
million pixels per image) are decoded. Hashes, sizes, bands/descriptions, sensor when
specified, dimensions, CRS requirement, resolution, nodata and finite numeric values
are checked. RGB uses explicit scale/offset/mean/std and rejects out-of-range values;
there is no automatic contrast stretching or guessed SAR-to-RGB conversion.

```powershell
& .\.venv\Scripts\python.exe -m training.audit --manifest artifacts/reviewed-manifest.json --root datasets/reviewed --output artifacts/audit.json
```

Audit rejects repeated IDs, cross-split groups/hashes/decoded pixels, same-CRS geographic
intersection and mismatched temporal grids. Repeated questions on an image within one
split are allowed. It reports records/images/groups/task counts and a canonical manifest
hash. Source licenses, answerability and group semantics still require human/source
review. Perceptual near-duplicates and cross-CRS spatial overlap are NOT fully audited;
these are explicit limitations, not a leakage-free certification. Grid equality does
not establish image-content registration. Actual Kaggle inputs/counts remain unknown.

## Optical VQA/caption and temporal candidate runner

`training/train_vlm.py` is an executable, resource-gated LoRA experiment implementation,
not an executed model. It accepts a curated offline built-in Idefics3/SmolVLM base,
its complete hash inventory plus 40-character revision, reviewed dataset manifest and
an Experiment config. Obtain exact schema definitions from training/contracts.py;
unknown paths, revisions and dataset hashes must be filled from real audited resources.
The config must pin the actual reviewed runtime's torch, transformers, peft,
safetensors and Pillow versions. No ML version lock or CUDA compatibility is verified
here; discover/review those versions in Kaggle before submission. Record the complete
Kaggle environment and stage compatible dependencies as authorized inputs if needed.
The runner does not pip-install packages, contact Hugging Face or silently download bases.

Implemented training logic: deterministic task-balanced draws, answer-only token loss
with strict chat-prefix validation, bounded generation, gradient accumulation, finite
loss/gradient/parameter checks, clipped gradients, validation predictions and category
exact-match/valid-answer rates, validation-loss early stopping, safe adapter checkpoints,
resume state and a merged unapproved export. Captions retain generated predictions;
no established caption-quality score is fabricated. SGD with momentum zero is an
explicit initial experimental choice enabling pickle-free optimizer resume; this does
NOT reproduce V3's optimizer or justify replacing V3. Evaluate the existing recovered
V3 before scheduling replacement training. New experiments have separate identities.

Single-image experiments may mix binary/MCQ/open VQA and captions. Temporal experiments
are separate and consume two ordered optical RGB inputs with a before/after prompt;
they are NOT an executed CDVQA model or a locally supported temporal inference adapter.
SAR and optical-SAR fusion are explicitly refused by this runner. Dedicated sensor
specialists, dual-encoder learning and ablation execution remain unfinished.

```powershell
& .\.venv\Scripts\python.exe -m training.train_vlm --config artifacts/experiment.json --manifest artifacts/reviewed-manifest.json --root datasets/reviewed --base artifacts/reviewed-base --base-inventory artifacts/base-inventory.json --output artifacts/new-experiment
# Resume accepts only compatible safe checkpoint state; use a new output directory:
# append --resume artifacts/prior-experiment/checkpoint-50
```

Actual CUDA execution, PEFT loading, loss/label parity, resume equivalence, merged-output
parity and resource use remain IMPLEMENTED_UNVERIFIED. No trained parameters or metrics
were produced here. The runner preserves checkpoint/data files on failure. Validation
loss can select the unadapted initial adapter if training never improves; an export
must not be called successfully adapted merely because optimizer steps ran. Full source
review, before/after predictions, actual weight changes and independent evaluation are
mandatory before scientific acceptance. Official test records never enter optimizer
or checkpoint-selection evaluation; reading them during integrity audit is not training.

## Private immutable job bundles

Create a reviewed launch JSON containing config, manifest, root, base and base_inventory
paths under /kaggle/input/. Optional resume also points to a mounted checkpoint. These
are real mounted resource paths, not guessed dataset names. `--dataset` lists actual
licensed Kaggle inputs. The data/base hashes detect source version changes even though
Kaggle's dataset_sources metadata names an input by owner/slug.

```powershell
& .\.venv\Scripts\python.exe -m training.kaggle prepare --launch artifacts/launch.json --dataset OWNER/REVIEWED-DATASET --directory .cache/new-training-job
& .\.venv\Scripts\python.exe -m training.kaggle submit --directory .cache/new-training-job
```

Prepare embeds only repository backend/training Python source into a standalone script,
records hashes, creates a unique satquery-experiment-<UUID> identity, enables GPU,
disables internet, and makes the notebook private. It never overwrites the original
satquery-ai-training notebook. Submission rejects altered/extra files and original
notebook IDs. An exclusive attempt receipt prevents accidental retry after uncertainty;
inspect actual saved versions before preparing another submission. CLI completion is
not run completion. Status/log commands require an exact saved version. Unknown GPU
quota and runtime dependencies remain preflight blockers, not assumed available.

## Export and application handoff

`training.exports` reuses the application's bounded safetensors/JSON/text structural
validator. It rejects pickle/Python resources, symlinks/junctions, missing/extra/tampered
files, secret-like filenames, oversized inventories and incomplete provenance. It
never executes checkpoint objects. Export integrity is not an authenticity signature;
trusted acquisition hashes/source review and existing operator approval remain necessary.

```powershell
& .\.venv\Scripts\python.exe -m training.exports --directory artifacts/new-experiment/merged --inventory artifacts/new-experiment/export.json
& .\.venv\Scripts\python.exe -m training.handoff --card artifacts/reviewed-model-card.json --directory artifacts/new-experiment/merged --export artifacts/new-experiment/export.json
```

Handoff binds inventory, preprocessing, base revision and dataset hash to the existing
ModelMetadata contract and accepts only the current smolvlm_merged_cpu_v1 single-image
candidate. It returns approved=false and runtime_verified=false. Then use the existing
reviewed importer/RegistrationApproval workflow only after real local load/generation,
reference preprocessing parity and independent evaluation. No API approval bypass,
automatic registry promotion or fabricated local inference was added.

## Sources reviewed

- Kaggle CLI 2.2.5 wheel source and installed help; https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md
- Authentication: https://github.com/Kaggle/kaggle-cli/blob/main/docs/README.md
- Notebook metadata: https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md
- Model card (Apache-2.0 declaration; not a license review of recovered derivatives): https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct
- Processor export compatibility source: https://github.com/huggingface/transformers/blob/v4.57.1/src/transformers/processing_utils.py
- PEFT serialization source: https://github.com/huggingface/peft/blob/main/src/peft/peft_model.py

Upstream main URLs are research references, not pinned training runtime dependencies.
