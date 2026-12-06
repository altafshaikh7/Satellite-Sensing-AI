# CDVQA genuine one-pair evaluation — 2026-11-20

Status: VERIFIED for execution and internal artifact integrity only. Overall scientific acceptance: IN_PROGRESS.

The user-supplied `satquery_cdvqa_validation_3pairs.zip` contains **one distinct temporal pair**,
`02180.png`, represented by annotation image IDs 0, 1 and 2. It contains two RGB PNGs,
512 x 512 pixels each, and 16 questions, all of type `change_or_not`. It does not contain
three independent pairs. No images or answers were substituted.

The ZIP was read in memory, never extracted by member paths. Bounded sizes, regular
unencrypted members, duplicate/path checks, exact inventory, PNG CRC/decode/dimensions,
file bytes/SHA-256, role order, image-question-answer ID joins and reference coverage passed.
The manifest is unsigned: these checks establish internal consistency, not an independently
authenticated Kaggle download or geographic split independence. Source notebooks match the
annotation join scheme; original full annotation files are not present in this ZIP.

## Integrity

ZIP SHA-256: `fd754f830347ac191d0b66ca93ff0f703da5e2dea82b6b2e5040d7c26ac2231d`

Manifest SHA-256: `e994f741d3ea3d9c42956b670651e1bdbb6cdead9313330df1a2fd1440f04135`

- before: `im1/02180.png`, 289658 bytes, SHA-256 `4cc261a0bbe323becb37a0353b2f21c7928f84e4cd2a6e56f5d7c84124276f38`
- after: `im2/02180.png`, 340345 bytes, SHA-256 `6b21f21da1ce850ba48c5a9949884a22aeb5ace6d31f985ebb5d82d5f9a7413c`

## Genuine predictions

CDVQA V1 `checkpoint_16492`, adapter SHA-256
`38f866240256638e90d9f55ff9b04c5756f2fd998640143a406e99110611d554`.
CPU float32; saved RGB processor, splitting false, longest edge/max image size 512,
64 tokens per image, BEFORE then AFTER, exact notebook prompt, greedy one-beam decoding,
max input 512 /max new tokens 48, no gradients, training, sampling or fallback.
All 48 requested generations completed: 16 temporal questions and 32 control questions.

Scoring matches the notebook for these answers: casefold, collapse whitespace and strip
exterior punctuation, then exact match to any reference. Raw answers are retained unchanged.
Temporal result: **15/16 (93.75%)**, TP=9, TN=6, FP=1, FN=0. This is a descriptive result
for one correlated scene and one question type, not overall CDVQA accuracy or a reproduction
of the historical 400-question /255-pair 55% report.

| Question ID | Image record ID | Question | Reference | Raw answer | Outcome |
|---|---|---|---|---|---|
| 0 | 0 | Did the areas of non-vegetated ground surface change? | yes | yes | Correct |
| 1 | 0 | Have the areas of trees changed? | yes | yes | Correct |
| 2 | 0 | Have the areas of low vegetation changed? | yes | yes | Correct |
| 3 | 0 | Have the regions of water changed? | no | no | Correct |
| 4 | 0 | Have the regions of buildings changed? | yes | yes | Correct |
| 5 | 0 | Have the areas of playgrounds changed? | no | no | Correct |
| 6 | 1 | Did the regions of non-vegetated ground surface change in the pre-event image? | yes | yes | Correct |
| 7 | 1 | Have the areas of trees changed in the first image? | no | yes | INCORRECT — false positive |
| 8 | 1 | Have the regions of water changed in the first image? | no | no | Correct |
| 9 | 1 | Did the regions of buildings change in the pre-event image? | yes | yes | Correct |
| 10 | 1 | Did the areas of playgrounds change in the pre-change image? | no | no | Correct |
| 11 | 2 | Did the areas of non-vegetated ground surface change in the post-change image? | yes | yes | Correct |
| 12 | 2 | Have the areas of trees changed in the second image? | yes | yes | Correct |
| 13 | 2 | Did the areas of water change in the post-change image? | no | no | Correct |
| 14 | 2 | Did the areas of buildings change in the post-change image? | yes | yes | Correct |
| 15 | 2 | Have the regions of playgrounds changed in the second image? | no | no | Correct |

## False-positive investigation

Q7 asks “Have the areas of trees changed in the first image?” Its supplied reference is
`no`; the model generates `yes`. Direction-specific questions must retain their original
references; the global or second-image tree question having reference `yes` does not
justify rewriting Q7's label.

BEFORE/BEFORE and AFTER/AFTER controls reuse real pixels identically. For each control,
all 16 binary change questions have the logical expected answer `no`, separate from the
original temporal annotations. Each control returned 10 incorrect `yes` and six `no`.
All 16 answer strings are identical across temporal, BEFORE/BEFORE and AFTER/AFTER runs.
Thus the high temporal sample match does not demonstrate sensitivity to actual change.
This is consistent with shortcut/prior-driven answers on this scene, not proof that the
model ignores images on every possible input. No hardcoded correction was added.

A separate Q7 parity run compared the notebook's reviewed message builder, original
AutoProcessor and standard `PeftModel.from_pretrained` with the serving implementation.
Message equality and bitwise equality for input_ids, attention_mask, pixel_values and
pixel_attention_mask passed; both generated `yes`. No observed serving prompt/processor/
loader discrepancy explains this false positive under the tested CPU configuration.
Historical CUDA FP16 numerical equivalence and training/validation geographic independence
remain unverified. Visual inspection confirms different supplied before/after content;
no masks, areas, confidence or geolocation were inferred from that inspection.

Evidence: `.cache/cdvqa-genuine-20261120-host/{audit.json,predictions.jsonl,report.json,parity-q7.json}`.
Full per-question runtime configuration and input hashes are retained in predictions.jsonl.
The first relative-path audit attempt failed before loading; a duplicate sandbox run was
interrupted after seven questions. Neither is counted in the completed 48-generation run.
Original ZIP and both checkpoint files remain unchanged.

## Reproduce

From the repository, choose a new output directory (existing evidence is never overwritten):

```powershell
& .\.venv\Scripts\python.exe scripts/evaluate-cdvqa-subset.py --zip E:/SatQuery-AI/TrainingSources/satquery_cdvqa_validation_3pairs.zip --export .cache/lora-cdvqa-v1 --output .cache/cdvqa-new-evaluation --controls
```

## Corrected three-pair export

The old exporter selected image-record IDs; multiple IDs can name the same physical pair.
The corrected script groups by filename, includes all associated image/question/answer
records, rejects conflicting duplicate IDs and missing answers, verifies PNG decoding and
matching dimensions, then selects three DISTINCT filenames and copies six PNG files.
The manifest adds `images` for all corresponding image records and `unique_pairs`.
Identical duplicate annotation IDs are deduplicated; conflicting IDs are rejected.
Existing output directories and ZIPs are refused, preserving the original archive.

In a **CPU** Kaggle notebook with **SatQuery-AI-Datasets** output attached, upload the
updated repository `scripts/export-cdvqa-validation-subset.py` to `/kaggle/working/`, then run:

```python
!python /kaggle/working/export-cdvqa-validation-subset.py --source /kaggle/input/notebooks/altafshaikh7781/satquery-ai-datasets/cdvqa --count 3 --output /kaggle/working/satquery_cdvqa_validation_3distinct_v2
```

Pillow must be available for PNG validation (already used by the source notebooks).
Download only `/kaggle/working/satquery_cdvqa_validation_3distinct_v2.zip` to TrainingSources.
Do not overwrite the existing 3pairs ZIP. This corrected remote export has NOT been run
locally and three genuine distinct pairs have NOT been evaluated. Synthetic exporter tests
verify six-image inventory, duplicate filenames/IDs, hashes/joins, corruption, dimension
mismatch, missing answers/counterparts and overwrite refusal.
