# Five-model benchmark audit · 14 December 2026

**Scope.** Five trained specialists. No single project accuracy. Recomputed aggregates from private records in this audit. Original generations and masks were not regenerated for the full evaluations. Fresh application examples are in the testing report. None of the results below constitutes an official ISRO score.

| Specialist | Training and identity | Evaluation population | Recount | Failure and scope |
|---|---|---|---|---|
| Optical V4 | SmolVLM-256M-Instruct, BigEarthNet.txt, 17,745 scheduled, 17,667 completed, 78 skipped, checkpoint 04437 | Development, 2,270 binary and 1,135 captions | 1,768 right, 502 wrong, **77.89%**. Mean caption ROUGE-L F1 **54.60%** | Location, season and area hallucinations. No authoritative RSVQA or VRSBench score |
| CDVQA V1 | Same base family, CDVQA, 65,967 rows, checkpoint 16492 | Sampled validation, 400 questions on 255 pairs | Controlled replay file 222 right, 178 wrong, **55.50%**. Original Kaggle 220/400 | Eight balanced question groups, correlated scenes, false change on repeated frames |
| CD-V1 | Siamese U-Net from scratch, SECOND-derived cd-v1-second-1.1, 1,599 train, 400 development, epoch 28 selected | Internal held-out 968 scenes | Micro change F1 **62.29%**, change IoU **45.23%** | False changes and missed changes. No semantic transition label |
| SAR-V1 | SmolVLM-500M-Instruct, EuroSAT-SAR and ONERA S1_GRD_LC, 27,693 exposures, 2,302 updates across runs, v2 checkpoint 00702 | Internal evaluation, 800 records | 531 right, 269 wrong, **66.375%**. Excluding 100 unsupported responses, 431/700 **61.57%** | Weak multilabel predictions. The image-related subset is not box grounding |
| Fusion V1 | SmolVLM-500M-Instruct, BEN paired shards and BigEarthNet.txt, 2,615 training pairs, 28,891 rows, 80 validation pairs, checkpoint 3612 | Separate project evaluation, reported 1,082 pairs, 8,831 native questions, 970 captions | 4,565 right and 4,266 wrong, **51.69%**. Caption token F1 **9.97%**, ROUGE-L F1 **7.33%** | Experimental. No demonstrated gain against both single-modality alternatives |

Use N/A for mask metrics on VQA, sentence metrics on masks and box IoU on all five. No calibrated probabilities or pixel-level SAR labels were available for this analysis.

## Identity and reproducibility

Optical and CDVQA serving revision d039ab0d4b9311b617e8ffec1d06c8464364aeb3. Original base commit unrecorded. FP16 training, LR 0.00005, accumulation four, sequence limits 384/512 respectively, rank 8 alpha 16 Q/V adapters, 755,712 saved elements each. Ordered prompts and greedy decoding are described in TWO_MODEL_VERIFICATION.md. Training progress is evidence of completed updates, not proof that every example was unique. CDVQA records seed 42. Full per-epoch loss lineage remains incomplete.

SAR and Fusion base revision 753c1752602b5e739af7a7fa6947a635051897a3. SAR rank 16 alpha 32, 3,685,376 adapter elements, fixed normalization, greedy up to 48 tokens. Fusion rank 8 alpha 16, 917,504 adapter elements. Training schedule seed 42, two epochs, AdamW 0.0001, batch 4 × accumulation 4, 57,782 presentations including 15,435 binary, 8,226 MCQ, 2,615 caption and 2,615 diagnostic rows per epoch. All 31 pinned standalone files passed verify(). All inspected Fusion prediction rows name the selected adapter. Compare train against validation manifests for optical and SAR hashes, patch ID, tile, optical scene and grid. Zero exact intersections in each check. These checks do not exclude nearby geography, temporal correlation, reference leakage or overlap with other models. Historical CD audit matched 512 local image files against preparation hashes with zero exact training hits, a different denominator from the 255 scored pairs. Full raw training imagery, spatial buffers and lineage for all splits remain unavailable.

Checked SHA-256 against inference provenance. In order Optical, CDVQA, CD source → tensor-preserving derivative, SAR, Fusion:

~~~text
757e10ceec44e5d2e0b725cf7a8fb2d59882182e318e1020e7d3d0254bb47e1f
38f866240256638e90d9f55ff9b04c5756f2fd998640143a406e99110611d554
b6ccae6dc5348cbdae7534ff42019e0a972ec3c8926fd7b4b3b5776e3e70d495
4e22b55db4782142868c15c3910fb77a1b8dd9fac7aa1005c4fbd117ef415523
907a17112c1c5e18e2e120898ef016bffc994a6015950c6208e194e8d15cfcbd
ae7fcbd18f293af93b26c88371c57088feba1f2be934d84b0e415ae0f2b99633
~~~

## Metric detail

- Optical binary TP 727, TN 1,041, FP 232, FN 270, no invalid parsed binary rows. Positive precision 75.81%, recall 72.92%, F1 74.34%. Corpus BLEU-1 49.76%, BLEU-4 31.70% using lowercased word tokens, clipped n-grams, one reference and brevity penalty, no smoothing. This local calculation is sensitive to template repetition. No validated category labels for full presence/count/spatial analysis, METEOR or CIDEr reference implementation, independent geographic claim adjudication or grounding annotations in this evaluation.
- CDVQA used training.scientific.normalize on both prediction and all references. A preliminary one-sided normalization counted 186 and is invalid. Binary TP 40, TN 67, FP 22, FN 21, 107/150. Correct counts out of 50 each were decrease 37, increase 34, change presence 36, change-to 35, ratio 16, ratio types 35, largest 17, smallest 12. Historical single-scene 02180 control scored 15/16 on the true pair, Q7 false positive. Identical pairs invalidate the inference that a positive answer proves a change. Inspect COMPLETE_MODEL_AUDIT_AND_VERIFICATION.md and phase-n control runs for order and image swaps. Question-only attribution remains incomplete.
- CD used RGB crop 256, evaluation 512, AdamW LR 0.001, batch 8, BCE with logits plus Dice, cosine schedule, seed 42, 30 configured epochs, threshold 0.5, 783,425 parameters. Per-scene confusion sums exactly matched evaluation_report.json. TP 31,231,383, TN 184,705,360, FP 18,640,246, FN 19,178,403. Precision 62.62%, recall 61.96%, overall pixel accuracy 85.10%, mean of positive and negative IoU 64.12%. Compute positive IoU as TP/(TP+FP+FN), F1 as 2TP/(2TP+FP+FN). Control file reports zero positive pixels across 64 identical cases and zero mean reversal disagreement. Counts verified from per_scene_metrics.json, full independent mask rescoring blocked. Count × affine pixel area only supports a grid-area estimate for suitable projected grids. It is not parcel or damage truth.
- SAR exact matches per 100 were dominant land cover 56, scene binary 88, scene class 77, coverage binary 82, unsupported 100, scene caption 72, multilabel 27, land-cover caption 29. Historical permanent-water positive recall 0/8. Among binary questions containing 'water' all 14 references were negative with 3 false alarms. These are distinct denominators. 'built' had TP 6, TN 7 and 'vegetation' TP 6, TN 11, FP 4, FN 2. Keyword subsets are exploratory. Avoid operational water classification.
- Fusion binary 3,385/5,621 and MCQ 1,180/3,210. 6,144 assignment rows include 512 reused primary predictions, giving 15,433 unique generation assignments with primary and captions. Averaged supplied caption scores, no re-tokenization. 151 captions reached the recorded generation limit. Native and diagnostic score labels are read separately.

| Condition | Native correct /512 | Joint diagnostic /256 | Same parsed output as paired /512 | Paired minus condition, 95% interval in percentage points |
|---|---:|---:|---:|---|
| Paired |247|111|512|0|
| Optical only |234|51|338|−1.63 to +6.80|
| SAR only |249|88|373|−4.10 to +3.48|
| Question only |189|64|243|+6.41 to +16.27|
| Optical swapped |232|107|448|+0.38 to +5.60|
| SAR swapped |239|86|470|−0.39 to +3.59|
| Both swapped |226|112|421|+0.97 to +7.21|
| Order reversed |238|84|459|−0.57 to +3.94|

Paired 48.24%, joint diagnostic 43.36%. Matched by record ID. Bootstrap 426 target patches with replacement, retain all their questions, ratio of summed correct differences to summed counts, seed 26167, 3,000 draws, percentile limits. Exploratory comparisons, no multiplicity adjustment or spatial blocking. Images influence predictions. Joint benefit is unproven. The model generates words without a guaranteed arithmetic operation. Use deterministic band statistics for threshold checks and keep them separate from model accuracy.

## Performance and evidence

Historical first-job browser wall seconds CPU / CUDA, with CUDA generation or forward seconds and peak allocated bytes. Measurements include different system load. These are not sustained service benchmarks.

| Model | CPU | CUDA | Compute CUDA | Peak bytes |
|---|---:|---:|---:|---:|
| Optical |46.81|53.57|4.72|1113428992|
| CDVQA |25.27|76.73|4.49|1160109568|
| CD |5.94|24.62|1.51|229678592|
| SAR |23.85|52.95|3.29|1178652672|
| Fusion fixture |28.44|23.54|1.66|1102105088|

Fresh Fusion application cases took 85.616 s first and 4.885–19.660 s subsequently. F01 preprocessing 7.969 s and generation 2.466 s. Worker startup and loading can dominate. Four-model historical CUDA runtime load seconds 28.59, 31.15, 0.49, 23.01 respectively. Warm reuse for every specialist, comparable RAM peaks and sustained throughput under concurrency remain unverified.

VRSBench, RSVQA and official full CDVQA scoring remain BLOCKED. Local slides may state “Five trained pipelines executed locally. We separate repeatable engineering checks from task-specific held-out evidence and do not claim operational sensor accuracy.”

## Supplementary checks

Local one-reference CIDEr-D style score 1.484 (0–10), exact-token METEOR variant 0.5468 for the same 1,135 captions. Private caption_scores.py uses lowercased word tokens, four TF-IDF orders, clipped cosine and Gaussian length penalty with sigma 6. The exact-token variant matches from the right and penalizes chunks, with no WordNet synonyms or stemming. These are exploratory variants, not official toolkit results. Overlapping question keyword probes give 406/543 spatial and 361/446 presence. The count expression found no eligible questions. No formal category scores inferred.

Private Phase N controls rejoined by case ID against original references here. Optical binary original 3/4, question only 2/4, unrelated 1/4. CDVQA 6/12 in each setting. Unrelated pairs reproduced the exact original CDVQA answer 12/12 despite different vision features. Six positive answers among 14 unchanged negative references. This supports a concern about weak image dependence, not a causal diagnosis. CD-V1 scene-average precision 57.50%, change IoU 41.25%, mean IoU 61.65%. Micro metrics in the table pool pixels instead of weighting scenes equally. The private source preserves per-scene errors.

SAR v2 training configuration specifies 8,422 draws, 7,530 unique rows, 1,645 unique images, seed 43, LR 0.00005 and effective batch 12. Do not equate cumulative exposures with unique images. Fusion F02–F10 record process reuse. On this workstation memory sampling during concurrent browser tests showed 1,264 MiB of 4,096 MiB GPU memory in use and roughly 2.38 GiB free host RAM of 11.78 GiB. This was a machine snapshot, not a per-model peak.

## Evaluation lineage cross-check

Private evidence_chain.py verified 13 paired SHA-256 sidecars, the final report hash and byte equality of four nested ZIPs with the supplied reconstructed protocol, primary predictions, ablations and captions. These are consistency tests, not third-party digital signatures. All 8,831 distinct primary record IDs and normalized references matched HOLDOUT_NATIVE_VQA.jsonl. Direct parsed-answer equality independently gave 4,565 correct and zero unparseable rows. Category totals were adjacency 2,099/4,168, count 1,204/1,844, presence 1,046/2,167 and relative position 216/652.

Private independence.py found 857 distinct target patches among primary questions, 576 in ablations and 970 in captions. Their union is 997. Do not report the 1,082-pair evaluation pool as 1,082 patches with scored native questions. Exact evaluation target IDs intersected neither the training nor validation patch IDs. This check excludes neither near-duplicates nor a shared footprint under another date. The demonstration kit deliberately samples validation, not those independent evaluation targets.

SAR independent_image_controls/holdout_control_predictions.json contains eight positive and eight paired negative references for substantial permanent water. Eight misses, three false positives, five true negatives, no true positives. This directly confirms the 0/8 recall finding separately from the 800 main predictions.

## Benchmark acquisition gates

Reviewed the [BigEarthNet.txt paper](https://arxiv.org/abs/2603.29630), [VRSBench site](https://vrsbench.github.io/), [RSVQA datasets](https://rsvqa.sylvainlobry.com/), [CDVQA repository](https://github.com/YZHJessica/CDVQA) and [SECOND project](https://captain-whu.github.io/SCD/). These document public tasks and resources. A published link is insufficient for local sample approval. Freeze and permission-review the exact official versions including image rights, split labels, mapping keys, preprocessing and scorer before invoking the separate benchmark pathway. Evaluate VRSBench descriptions, QA and any future boxes separately. Report RSVQA LR and HR as different tasks with type-level results. Pin CDVQA image IDs to distinct ordered filenames and all acceptable answers. Check decoded image hashes, spatial groups and dates against training before grading. No full benchmark was downloaded during this audit.

## Raw prediction checks

In a second pass, raw_scores.py recomputed every Optical caption ROUGE-L and every Fusion caption ROUGE-L and token F1 from reference and generated text. All 1,135 and 970 rows respectively matched within 1e-9. The audit used lowercase alphanumeric tokens, removed an initial answer/assistant marker, and used twice LCS length or twice multiset intersection size divided by the sum of sequence lengths. Optical evaluation notebook limits are 16 new tokens for binary and 192 for captions. Fusion frozen protocol specifies 24 native/diagnostic and 96 caption tokens. Do not assume the same application generation budget.

All 6,144 ablation assignment IDs were unique. Parsed answer equality matched every native correctness flag. Matching both parsed diagnostic labels to the reference matched every joint flag. Some raw answers carry terminal punctuation. Paired individual label matches were 191 optical and 159 SAR of 256, with 111 both correct. Missing-modality diagnostic controls retain hidden reference targets, whereas supplied-image swaps use the actual supplied labels.

CD training history records train/validation loss 1.25001/1.11326 at epoch one, 0.94672/0.87295 at selected epoch 28 and 0.94500/0.87182 at epoch 30. Scene mean F1 56.08%, recall 59.99% over 967 defined scenes. One undefined recall was excluded, not set to zero.

## Live demonstration versus evaluation

The selected demonstration cases yielded Optical 8/10, SAR 5/10 and Fusion 9/10. Twenty temporal cases had no matched reference and remain unscored. Do not generalize from these samples.

## Completion supplement · 14 December 2026

Scoring scope: additional demonstration questions only. No training, updated weights or new official benchmark score. The 160 original pending rows were run using the signed registry and original input hashes. Reused CPU adapters, validated channel mapping and ordered inputs, original question strings and the isolated Fusion process. The private 10_Completion/ALL_CASES.csv joins the original 51 rows and 160 additional receipts. Exact trimmed case-insensitive string agreement without answer repair:

| Model | Right | Wrong | Unscored | Agreement among scored |
|---|---:|---:|---:|---:|
| Optical V4 |27|13|0|67.5%|
| CDVQA V1 |0|0|40|N/A|
| SAR-V1 |35|5|0|87.5%|
| Fusion V1 |26|14|0|65%|
| CD-V1 |—|—|—|No additional operation requested|

Repeated views and correlated questions, scene-class templates, supplied choices and validation imagery preclude extrapolation. These rates do not supersede the historical benchmarks. No independent masks were available for the ten Sentinel pairs. No measured gain on independently labeled agent responses has been established. A diagnostic check recomputed synthetic green 125.6254 and VV 126.7225. Using the historical thresholds 104 and 141 gives high and low. The original generated high VV label remains a failure. Encoded means are sample arithmetic, never physical backscatter.

Original SECOND annotations would not label these different windows. Request double-reviewed binary change labels on these dates with explicit ignore classes, consistent grid and per-pixel validity, or permission-reviewed independent SECOND triplets matched by scene to the held-out list. Freeze registration tolerance and label mapping and score intersection of valid pixels only. Preserve the kit as unscored until then.

The final CUDA replay rechecked all 50 original primary cases with the same aggregate agreements as the original kit, including 8/10 Optical, 5/10 SAR and 9/10 Fusion. Twenty temporal and change-mask outputs remain unscored. These are repeated cases, never additional independent observations. See the testing report for execution details.

## Independent follow-up on the frozen release

These are private research diagnostics using released checkpoints. The image selections were made before scoring. No weight change, re-ranking or score-dependent exclusion. Case-level predictions remain private. No result below represents ISRO evaluation.

### Optical V4

The CPU adapter verified registered identity and artifact hashes and used native RGB uint8 / 255, the pinned processor, a free-text VQA prompt, greedy generation and the normal 192-token output limit. This was offline benchmark inference. It did not admit arbitrary PNGs to the web application. Scoring trims and case-folds both sides without accepting paraphrases. Errors can reflect format as well as content.

* [VRSBench pinned evaluation](https://huggingface.co/datasets/xiang709/VRSBench/tree/6cee2968fd752a6d51c6cb2d18dded2bc0baa218). Retrieved both evaluation JSONs, inspected the validation ZIP central directory, bounded byte ranges, checked member CRCs, hashed the five lexically first shared RGB files. No claim of a whole-archive checksum. The card lists CC BY while the text specifies noncommercial terms. Retain private noncommercial use, review underlying imagery and attribution before reuse. Archive size about 3.98 GB, separate caption and VQA evaluation files about 14 MB. No full train/test geographical disjointness proof.
* Five 512-square images yielded 22 answers. Correct 4, incorrect 18, 18.18%. Binary 3/6. Object existence 2/5, color 1/2, shape 1/1, category 0/5, quantity 0/1, position 0/4, direction 0/2, image 0/1 and scene type 0/1. No numeric grounding evaluation.
* Five captions with the same land-cover and major-objects instruction. All five asserted Finland and summer, unsupported by the references. Lowercased word-token LCS ROUGE-L F1 15.00%, unsmoothed corpus BLEU-1 18.12%, BLEU-4 zero, exact-token METEOR variant 0.1622, one-reference CIDEr-D style approximately 0.0000055. These are local descriptive metrics with only five documents for IDF. Do not compare directly to challenge scores or infer that a fact missing from the reference is necessarily false.

### CDVQA V1

Checked the [four split inventories](https://github.com/YZHJessica/CDVQA/tree/cc5893123dd32326de38745b65d2ffe45055937b). Test and Test2 each contain 15,488 records referring to the same 968 unique filenames. Train 1,600 and validation 400 distinct names. Available ordered subset matches 256 validation names and zero test names. An offline scan of 620 ZIP candidates included 53 unreadable archives, so this is no proof of global absence. No separate redistribution rights for underlying imagery inferred from repository terms.

Rejoined 400 stored controlled predictions by ID, question and reference and identified 255 distinct image hash pairs. The original 220/400 Kaggle result remains separate. Replay exact normalization yielded 222/400, including decrease 37, increase 34, change-present 36, change-to 35, ratios 16, ratio types 35, largest 17 and smallest 12, each out of 50. Binary 107/150 with 22/89 false positives and 21/61 false negatives. For change presence alone TP 22, TN 14, FP 9, FN 5, FPR 39.13%, FNR 18.52%. Presence and directional yes/no accuracy do not validate open direction generation. Existing repeated-frame and unrelated-image failures stand. No new 400-case rerun or official test score.

### CD-V1 on independent building labels

Source [SpaceNet 7](https://spacenet.ai/sn7-challenge/), SpaceNet Partners and Planet, CC BY-SA 4.0. First ten lexical public train AOIs used as an external diagnostic, not an official test split. These were not used to fit or select this checkpoint. Global scene overlap with prior training cannot be certified. Took the earliest and latest available monthly RGB mosaics, checked EPSG:3857, matched shapes and affine transforms, rasterized corresponding projected building polygons by pixel center and compared building footprint occupancy by XOR. Native center 512-square crops without resampling. Excluded 27,216 pixels outside joint validity. No fabricated day-of-month metadata. Forty input objects with source ETags and local SHA-256 were recorded.

The reviewed 783,425-parameter CPU adapter loaded the signed safe export after validating source, artifact and registration. Ordered RGB / 255, fixed threshold 0.5. Reopened the generated masks, overlays and mask previews. Pooled 2,594,224 valid pixels. TP 7,169, TN 2,441,659, FP 133,659, FN 11,737. Precision 5.09%, recall 37.92%, F1 8.98%, change IoU 4.70%, mean IoU 49.54%, pixel accuracy 94.40%. Two crops yielded zero true positives. High accuracy mainly reflects background. Non-building changes count as false positives under this narrow target even if real. This is a cross-domain stress test, not a replacement for SECOND and not a semantic building detection capability.

### SAR-V1, Fusion V1 and uncertainty

The approved SAR path checks float32 VV followed by VH with identity scaling and reviewed dB product tags. Never transfer the Fusion encoded-intensity threshold to this input. The independent permanent-water control still shows zero true positives. Fresh Fusion green and VV means were 129.0390 and 129.1351 on the paired example. The separate raw statistics tool agreed on VV. The predicted class did not identify both requested regions. Neither this arithmetic nor the historical joint diagnostic establishes superiority. No newly supplied calibrated logits, independent matched calibration partition or completely untouched evaluation group is available. No ECE, reliability plot or Brier estimate is inferred from generated answers, binary mask labels or changed fraction.

### RSVQA LR v1.0

[Zenodo record 6344334](https://zenodo.org/records/6344334), CC BY 4.0. Retrieved Images_LR.zip (95,008,155 bytes) and three LR_split_test JSON files. A timeout and an HTTP 504 were followed by a successful download from the official endpoints. Verified all four publisher MD5s, archive member CRCs and 10,004 active image/question/answer joins on 100 distinct image hashes. There are 4,002 comparison, 2,955 presence, 2,947 count and 100 rural/urban questions. Selected one prompt per image by shuffling 25 labels of each category with Python seed 26167 and choosing a question from that category in sorted image-ID order. This isolates scenes within the sample but does not prove non-overlap with prior training geography.

CPU Optical V4 received the original 256-square Sentinel-2 RGB pixels. Exact trim/case-insensitive scores were comparison 13/25, presence 13/25, rural/urban 0/25 and count 1/25, total 27 correct and 73 incorrect. Binary TP 12, TN 14, FP 7, FN 17. All 50 binary outputs were parseable. Nine counting answers were not unsigned integers. A sensitivity check with bins 0, 1–10, 11–100, 101–1000 and above 1000 gives 2/25 on counting. Invalid forms were counted wrong. Do not substitute this diagnostic for the official scoring procedure. The full 10,004 generations were not executed. The other 9,904 questions reuse these same images and are not an independent calibration set.

### Dispatch versus prediction

The private task-family probe found 197/400 CDVQA routes, 26/27 Optical VRSBench requests (including caption prompts) and 100/100 LR requests passed before the final linguistic correction. Replaying the same probes now routes all to the intended family. This is a development measure with known modalities. Neither the raw model scores nor the geographical independence of images improved from routing alone.

## Additional frozen evaluation · 14 December 2026

The [new per-task results and reliability protocol](FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md#frozen-optical-v4-results) supersede the earlier LR coverage limitation. Keep 27/100 as a historical subset. The independent full LR pass yielded 3,733 correct, 6,271 incorrect and 888 invalid answers counted wrong, 37.32% micro and 26.72% macro. None of 100 rural/urban questions matched. The separate 318-question candidate experiment lowered Brier from 0.3726 to 0.2477 but retained no cases at 70% confidence.

The calibration and assessment reference joins were checked against the train pool and pixel archives. Recounted CDVQA 222/400 and SAR 531/800, pooled 968 scene confusion records and checked the Fusion adapter ID across archived primary, caption and intervention files. These are recounts. Fresh CPU and GPU workflows do not expand the independent test populations. HR 328,331 and CDVQA 70,722 official question links verified but no predictions on those splits.
