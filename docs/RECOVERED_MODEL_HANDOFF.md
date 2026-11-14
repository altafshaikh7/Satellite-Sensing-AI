# Recovered Kaggle artifacts and adapter boundary

2026-11-13. No recovered checkpoint is present locally; torch, transformers,
safetensors and Pillow are absent from the project environment. No model dependency,
weight or dataset was downloaded in this continuation. Actual model inference is
BLOCKED. Software contract tests are not inference or scientific accuracy evidence.

## SmolVLM implementation

`backend/app/ai/smolvlm.py` implements local merged Idefics3/SmolVLM optical VQA and
caption loading/generation. It calls the installed Transformers processor and model
with local_files_only=True, trust_remote_code=False and use_safetensors=True. Only
CPU float32 is implemented; no quantization, remote base resolution, dynamic modules
or unmerged LoRA loading. Complete declared file inventory is required; undeclared
files and adapter_config.json fail. Model config must declare built-in idefics3.

The input contract is one optical red/green/blue image whose prepared CHW values
are finite in [0,1], with all pixels valid. Adapter converts to rounded uint8 HWC;
the exported processor performs its documented model preprocessing. Export parity
must explicitly test this quantization/normalization path. Generation is deterministic
(do_sample=False), capped at 128 generated tokens and 8192 input tokens. Responses
must be nonempty; binary must be exactly yes/no; MCQ must exactly match an option.
No score is presented as calibrated confidence. Caption instruction excludes inferred
location/date/season/climate, but a prompt is not proof of hallucination-free output.

Source implementation is a candidate, not an executable approved model by default.
Trusted RegistrationApproval adds `adapter_runtime_verified=false`. Only operator
recorded true enables the fixed `smolvlm_merged_cpu_v1` candidate in adapter_catalog;
all existing artifact/training/execution/license/device/dependency checks still apply.
The card must pin torch, transformers, safetensors and Pillow versions. Do not set the
flag until an isolated real-load/generation/parity smoke test succeeds and its evidence
is retained in the approval reference. No such verification occurred here. The
existing default ADAPTERS catalog remains empty. This extension is integrated into
registry availability and worker selection, not exposed as arbitrary plugin loading.

Reference implementation/API consulted:
[publisher model card](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct),
[Transformers SmolVLM docs](https://huggingface.co/docs/transformers/model_doc/smolvlm).
The publisher card labels the base Apache-2.0; this is not a license approval for an
unseen fine-tuned export, training dataset or redistribution bundle.

## Required offline export directory

The production importer continues to accept only safetensors weights and declared
JSON/text resources. Use the actual chosen filenames; the following are roles, not
invented recovered files:

- Existing ModelMetadata JSON with immutable ID/version, exact inventory SHA-256/
  byte counts, input/scaling/task contracts, CPU/runtime versions and provenance.
- Separate operator RegistrationApproval JSON, not model-supplied trust assertions.
- Complete merged SmolVLM config.json, processor/tokenizer/chat-template/configuration
  resources and all weight shards/index files actually needed by the pinned loader.
- Source/license/base revision and hashes; dataset revisions/licenses/split hashes;
  actual training logs, seeds/hardware/config, held-out predictions and evaluation
  reports with explicit scope/sample counts. Record failed experiments faithfully.
- Reviewed architecture handoff: family (`smolvlm_merged` or `siamese_change`),
  implementation_revision, source_sha256, tensor_shapes mapping each exact parameter
  name to its dimensions, forward_contract, preprocessing_reference, output_semantics.
- Small independently generated preprocessing reference values for parity checks,
  with source input hashes, channel order, scaling, resizing, normalization and mask
  conventions. Include actual expected values, never manufactured passing references.

`ai/handoff.py::verify_tensor_inventory` compares all safely parsed weight headers
against the exact name/shape map, rejecting missing/extra/duplicate tensors across
shards. `verify_preprocessing_parity` compares finite matching arrays with recorded
bounded absolute tolerance and reports the measured maximum error. It does not load
a model or certify the architecture's forward graph.

## Siamese recovery: essential missing information

The name SiameseChangeNet does not specify layers, feature dimensions, shared weights,
normalization, interpolation, decoder, output logits/classes or threshold. No model
architecture was invented to fit that name. A concrete Siamese forward adapter,
mask writer/verifier, class-aware mask evidence and actual inference remain BLOCKED
pending recovered source/config and compatible weights. Grounding/SAR/fusion likewise
require actual compatible architectures; SmolVLM is never substituted for them.

Reported recovery of saved Kaggle Version 1 is user-provided information, not local
file availability. User reports optical V1 fine-tuned 37.5% vs base 50% on 40 questions;
V2 fine-tuned 51.5% vs base 52.5% on 200 internal questions: neither improved baseline.
Reported Siamese data: 1,280 training/320 internal development pairs; pixel F1 ~0.5830,
IoU ~0.4114, plus reported independent validation. All remain unreproduced here;
segmentation metrics are not CDVQA answer accuracy.

## Pickle and conversion policy

Production .pt/.pth loading remains prohibited. No local pickle converter was added.
Prefer exporting safetensors directly from the original trusted training model's
state_dict in the recovered notebook, with its exact architecture/source and hashes.
If only a serialized checkpoint remains, conversion requires an isolated, explicitly
trusted offline environment with a reviewed patched PyTorch version and source;
weights_only=True alone is not an untrusted-code sandbox. Do not add arbitrary safe
globals or fall back to weights_only=False to make an unknown file load.
See [PyTorch serialization security](https://docs.pytorch.org/docs/stable/notes/serialization)
and [the publisher's weights-only advisory](https://github.com/pytorch/pytorch/security/advisories/GHSA-v32g-mr63-3j83).
Conversion/inference is not claimed complete merely because the handoff is specified.

## Completion review — 2026-11-14

The candidate now explicitly rejects quantization_config. Reference parity rejects
complex values. Both are compatibility/validation protections, not inference evidence.
No actual SmolVLM runtime or Siamese checkpoint was loaded. The documented external
Kaggle recovery claims remain unverified locally. Complete regression results are
recorded separately in PROJECT_PROGRESS.md; passing software tests cannot authorize
adapter_runtime_verified or certify a model's source, license or remote-sensing skill.

## V3 provisioning boundary — 2026-11-14

The latest user supplies optical V3 ZIP name SatQuery_Optical_V3_9727394a530a.zip and
checkpoint member optical_vlm_multitask_v3/checkpoint_400/adapter_model.safetensors,
SHA-256 9727394a530ac70c6f1301f504626f6e77a2c89809cf4aff3b3d603824761e0d.
These identify an expected external artifact, not a locally verified file. The hash
is for the adapter checkpoint, NOT the ZIP. Saved notebook version containing V3 is
unknown; Version 1 recovery does not establish V3 persistence.

User-reported V3 development results: 3,200 training images, 120 development questions,
base 25%, tuned 40.83%, binary 63.33%, MCQ 18.33%. Not locally reproduced, independent,
or unseen-GeoTIFF accuracy. These numbers are intentionally absent from live UI metrics.

ai/provisioning.py adds exact-version discovery and minimal named-file quarantine
acquisition against the publisher Kaggle client API. Optional client reviewed against
publisher source version 2.2.5; it is not installed/pinned into the core runtime lock.
Credential presence checks found no configured standard environment/file credentials.
Actual --version 1 discovery exits KAGGLE_AUTH_REQUIRED before network access.
Remote discovery/download compatibility remains IMPLEMENTED_UNVERIFIED until real
credentials and a reviewed optional dependency lock are provided.

Acquisition validates bounded ZIP inventory, traversal/duplicate/symlink entries and
expected safetensors member hash. The archive is not extracted or deserialized; a
successful hash comparison does not prove safetensors structure, license, training,
base/processor identity or architecture. Failed bytes remain quarantined and explicitly
unapproved. Reviewed exact export inventory, existing safe importer, source/license
review and runtime approval are still required before any production registration.

V3 is a LoRA adapter, while the existing candidate supports complete merged CPU
exports only. No silent base download, adapter merge, pickle conversion or false
runtime approval was added. Exact base revision, processor, preprocessing references,
Siamese architecture/source and real weights remain scientific blockers.

Publisher sources consulted:
- https://github.com/Kaggle/kaggle-cli/blob/main/src/kaggle/api/kaggle_api_extended.py
- https://github.com/Kaggle/kaggle-cli/blob/main/src/kaggle/__init__.py
- https://github.com/Kaggle/kaggle-cli/blob/main/pyproject.toml

Source URLs track upstream main; remote integration is not certified by reading them.

## Model-access decision — 2026-11-15

User explicitly requested: continue with model access blocked. No Kaggle token was
provided or printed; no weights, training dependencies or datasets were acquired.
Local package discovery did not find torch, transformers, safetensors, PIL or kaggle.
Provisioning still reported KAGGLE_AUTH_REQUIRED. No checkpoint is locally verified,
approved, loaded or executable. The existing registry/importer and gated merged
SmolVLM runtime remain; LoRA recovery and Siamese implementation cannot be certified
without exact artifacts, compatible base/processor revisions, architecture and licenses.
UI capability labels remain unavailable. No pixel statistics, NASA illustration,
software-fixture metric or reference screenshot is model evidence. Recover and verify
actual artifacts privately, then run strict parity/load/inference and independent
geographically separated evaluation before promoting any scientific requirement.

## Training directive follow-through — 2026-11-15

Existing V1/V2/V3 and Siamese artifacts were not overwritten, retrained, retrieved or
promoted. Recovered V3 adapter hash remains
9727394a530ac70c6f1301f504626f6e77a2c89809cf4aff3b3d603824761e0d;
Siamese .pt expectation remains
1476820b900a60dfbcd5c060b32c5d904ed7fa5cf45edd3d6d9a3e2adf41eea9.
These are reported expectations, not locally measured artifacts. Saved notebook
versions and mounted data remain unverified because authentication is unavailable.
The local operator CLI now has a reproducible isolated installation, exact-version
source/status/log commands, new private job bundles, and contract/export validation.
No Kaggle submission or .pt deserialization occurred. See TRAINING_WORKFLOWS.md.
