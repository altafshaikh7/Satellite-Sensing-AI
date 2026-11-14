# Model research and adaptation strategy

Audit date: 2026-11-12. All local model execution, adaptation, checkpoints and evaluation are NOT_STARTED. Public model-card existence is verified only where linked. Memory figures below are engineering estimates, not measured fits or vendor guarantees.

Master-directive update (2026-11-13): user reports SmolVLM-256M/BigEarthNet.txt LoRA
experiments: a first pilot underperformed baseline; balanced V2 base 52.5% vs
fine-tuned 51.5% on 200 internal development questions. This is not an improvement,
official benchmark or independently verified result. User also reports a
SiameseChangeNet prototype with internal pixel F1 approximately 0.5830 and IoU 0.4114,
plus evaluation on 400 official validation pairs; no results artifact/checkpoint was
delivered for local inspection. Pixel metrics are not CDVQA answer accuracy. Reported
Kaggle weights were later missing. No compatible weights found in the workspace
search; production adapter catalog remains empty. These reports do not change local
scientific capability status or approve a checkpoint/license.

## Verified pretrained candidates

| Candidate/source | Verified scope and license | Proposed role and compute estimate |
|---|---|---|
| [reBEN ResNet-18 S1+S2 v0.2.0](https://huggingface.co/BIFOLD-BigEarthNetv2-0/resnet18-all-v0.2.0) | Published 11.2M-parameter land-cover classifier, MIT card license; pretrained on S1 and S2. [Publisher overview](https://huggingface.co/BIFOLD-BigEarthNetv2-0) also links S1-only/S2-only checkpoints and version-specific band order | Best initial small RS encoder candidate. CPU or 4 GB GPU patch inference and small-batch frozen-encoder/head training are plausible; actual fit untested. Roughly 45 MB FP32 parameters alone, excluding activations/runtime. Classification alone does not satisfy VQA |
| [Qwen2.5-VL-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct) and [actual LICENSE](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/raw/main/LICENSE) | General RGB vision-language candidate; this exact 3B checkpoint uses Qwen Research License, with non-commercial research/evaluation definition. Do not label it Apache-2.0 or assume unrestricted deployment | Optional optical VQA/grounding/caption baseline and RS adapter research. ~6 GB for 3B BF16 weights alone; 4-bit nominal ~1.5 GB before vision/activation/KV/quantization overhead. 4 GB fit is not guaranteed, especially with display use. Prefer 12–16 GB inference and 24–48 GB adapter-training budget; profile exact image token count/runtime |
| [Prithvi-EO-2.0-300M](https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-300M) | Apache-2.0 card; ViT/MAE EO backbone supports temporal image structure. Not a native question-answering system or verified SAR-language model | Optional multispectral/temporal feature backbone. ~0.6 GB BF16 weights alone. Small-tile inference may fit 4 GB but is untested; budget 8–16 GB for experiments and 24+ GB for larger temporal fine-tuning. Verify required band semantics, normalization and temporal settings before use |

The [VRSBench reference implementation](https://github.com/lx709/VRSBench) benchmarks LLaVA-1.5, MiniGPT-v2, Mini-Gemini and GeoChat. These are secondary research leads, not locally verified deployable checkpoints in this project. Their exact weights, upstream base-model terms, quantization support and reproducible loading must be audited before adoption. No single candidate is proven to cover optical, SAR, temporal change and joint analysis.

## Proposed dedicated adaptation

1. Establish a compact image-conditioned VQA baseline: freeze a verified RS encoder, train a question encoder and fusion/answer head on actual RSVQA and BigEarthNet.txt training splits. Closed-vocabulary predictions are learned outputs, with declared answer coverage; do not substitute a question lookup or hardcoded answers. Small heads offer a realistic local starting point; broaden to open-ended generation later.
2. Train grounding explicitly using BigEarthNet.txt referring expressions and VRSBench boxes; include spatial features or a learned decoder. A classifier with global pooling cannot be assumed to localize. Captioning requires an adapted decoder/VLM if selected; grounding is the prioritized additional task for R05.
3. Train separate SAR and optical feature paths, then cross-attention or gated fusion with a question representation. Compare S1-only, S2-only and fused outputs on fixed splits. The published concatenated-band ResNet is an encoder baseline; its existence does not prove language-based fusion. Preserve VV,VH and optical band order from the chosen revision.
4. Build a shared-weight bi-temporal encoder plus difference/fusion and VQA head only after CDVQA image access is resolved. Train on genuine before/after pairs; identical or swapped pairs are essential controls. Generic multi-image prompting is not proof of change understanding.
5. If more GPU becomes available, evaluate LoRA/QLoRA optical VLM adaptation on RS instruction data. SAR/multispectral use requires a separately trained modality adapter or encoder, not colorizing SAR and asserting physical understanding. Domain adaptation to Cartosat/RISAT requires actual sensor specifications and authorized data.
6. Train/evaluate a task classifier and capability-aware router separately. Calibrate supported answer heads on held-out validation; use empirical abstention thresholds and OOD indicators. Generation token scores must not be presented as calibrated answer correctness.

## Evidence required for genuine fine-tuning

Record base and resulting checkpoint hashes, trainable parameter names/count, data version/license/split hashes, preprocessing, optimizer, seed, steps/epochs, loss logs, device/runtime and failures. Demonstrate parameter changes and held-out pre/post improvement without benchmark contamination. Include question-only/image-ablation controls. Publisher metrics are third-party results and must never be reported as SatQuery metrics.

## Hardware decision

Detected RTX 2050: 4,096 MiB VRAM, about 1,097 MiB occupied at audit; system RAM ~11.78 GiB with ~1.28 GiB free at one snapshot. This is suitable for environment/geospatial work and likely small-encoder experiments after freeing memory; not evidence of capacity for full VLM training. Limit patch size, batch size and concurrent GPU jobs, cache frozen features where justified, and profile memory before expanding. Full 3B VLM fine-tuning is not a realistic default on this laptop. Remote 24–48 GB GPU access is a proposed option, not provisioned or benchmarked.

NVIDIA driver 581.86 advertises CUDA 13.0 capability. nvcc is absent and PyTorch is absent in active Python. Driver-reported CUDA is not an installed toolkit or verified torch CUDA runtime. CUDA wheel compatibility, Python version and Windows geospatial binary compatibility must be checked in Phase 1 before choosing a pinned environment. Proposed Python 3.11/3.12 is a compatibility hypothesis, not an installed dependency claim.

## Compatibility and selection review — 2026-11-13

No final checkpoint is selected for production or evaluation. Preferred **experiment candidate** remains reBEN ResNet-18, pending load tests and source/dependency license checks. Host HF API confirms card license MIT and revision `ef959b5f06e98860945e3b7fe4749b1d609b123a`. Its configuration specifies `channels=12`, `image_size=120`, `classes=19`, `visual_features_out=512`, `timm_model_name=resnet18`. It cannot directly accept an arbitrary 3-channel optical or 2-channel SAR image without a separately suitable checkpoint/adapter. Publisher band order for v0.2.0 is VV,VH,B02,B03,B04,B05,B06,B07,B08,B8A,B11,B12; verify normalization in the implementation before loading. Its config uses numeric class names, so the published semantic label mapping must be retained explicitly. configilm, timm and publisher model code are required; no successful imports/load or weight hashes exist locally. Raw config fetch through the web reader failed; the host resolve URL succeeded.

The Qwen LICENSE recheck explicitly limits the grant to non-commercial use and requires a separate commercial license; notices and attribution obligations also apply. This candidate remains research-only pending intended-use review. Its [config](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/raw/main/config.json) declares three vision input channels and BF16 weights; it is not a native 12-band or SAR model. Do not infer a supported runtime version solely from the config's transformers_version field. Windows quantization kernel support, GPU dtype support, memory fit and loading are unverified.

Prithvi's current publisher card confirms six HLS reflectance channels in order: Blue, Green, Red, Narrow NIR, SWIR1, SWIR2. Sentinel bands must be mapped/resampled and radiometrically validated; RGB, Cartosat or SAR are not drop-in inputs. The card declares Apache-2.0; full runtime/load compatibility is untested. These source checks verify constraints, not an operational model.

Local 4 GB training plan: start at 120-pixel RS patches, freeze the encoder and cache features in bounded shards, train a compact question/fusion/answer head with microbatch 1–4 and gradient accumulation only after profiling. Use train-only statistics, fixed validation splits, real checkpoint/log retention and a small overfit sanity check followed by held-out evaluation. Grounding needs spatial feature grids rather than global cached vectors. Profile one specialist at a time; reduce microbatch/tile size or use CPU if memory fails. Mixed precision is conditional on device/runtime tests. These sizes are starting experiments, not measured guarantees.

Optional cloud plan: 24–48 GB GPU for adapter-based VLM or larger temporal/fusion experiments, with pinned Linux/CUDA environment, licensed data, storage budget, privacy controls and exported checkpoints/evaluation logs. No account, GPU, budget or transfer is provisioned. Full VLM training remains outside the realistic local plan. Phase 1 should validate environment/ingestion only; training belongs to a separately authorized phase.
