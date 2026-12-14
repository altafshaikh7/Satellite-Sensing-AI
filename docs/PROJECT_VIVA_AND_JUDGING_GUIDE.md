# Viva and judging guide · PS 26167

These scripts include time for showing screens. Preload genuine local receipts for slow jobs and identify them as recorded evidence. Never present a saved prediction as a new live answer. Use the [benchmark table](FINAL_MODEL_ACCURACY_AND_BENCHMARK_REPORT.md) for denominators.

## 30 seconds

“SatQuery AI lets an analyst ask questions about satellite imagery. Our local system validates the files, chooses a specialist, runs approved trained weights and returns an inspectable result. Five models cover optical descriptions, temporal questions, change masks, radar and experimental fusion. We demonstrate each and show counterexamples because a model can produce a convincing sentence that conflicts with the image.”

## One minute

“An analyst comparing two dates needs to know whether the images line up before asking what changed. SatQuery checks the raster contracts and proposes steps for the user to review. A temporal question can trigger both a language model and a separate segmentation network. The first provides a short answer. The second marks candidate changes on the map. I can open the report and trace both to the files and checkpoints. We also handle single optical images, radar patches and encoded optical–radar pairs. On 968 internal scenes the detector achieved about 62 percent change F1. Fusion did not demonstrate a reliable advantage over both single inputs. Our next gate is a blind evaluation with authorized Cartosat and RISAT data.”

## Three minutes · technical walkthrough

**0–1 min.** Show the two dated D01 layers and grid metadata. “The input is more than an array. Here we have an acquisition time, a grid, visible bands and validity information. A second image must match the intended role. A blank area is not necessarily water, and two equal-sized files can show different places.” Point out date order and EPSG:32610.

**1–2 min.** Show the automatic plan for “What changed between these two dates, and where did the change occur?” Explain “The language adapter saw two frames. A separate Siamese network predicts a mask. Both jobs have their own versioned preprocessing. They execute in sequence. We cannot assume every orange pixel is a building based on the language response.” Open the mask and compare against the later image.

**2–3 min.** Show ground truth versus prediction on F02 and contrast it with F01. “Our fusion specialist receives real encoded VV and VH alongside RGB. We tested swapping and removing each input. On the same 512 native questions the pair answered 247 correctly and radar alone answered 249. We therefore report experimental integration and uncertainty about the advantage.” Close with pending calibrated confidence and blind sensor evaluation.

## Five minutes · practical demonstration

**0–1.** Show the local launcher and registered models. “Notice the difference between an approved capability and general TIFF decoding.” Select O01, ask the forest question and compare the output with the reference when complete. Use the recorded trace if the device is still loading.

**1–2.** Show the C01 before and after previews. Read the recorded question aloud. “Show the recorded output. We lack a reference here, so I can demonstrate execution but cannot score the claim.” Explain repeated-image false positives.

**2–3.** Open D01 mask, PNG and overlay. “Show the valid-pixel denominator. The segmentation does not name a cause.” Show the downloadable JSON.

**3–4.** Show S01 and S02. “Discuss correct and incorrect scene classifications. This is why a successful API request cannot certify a scientific result.” Explain dB versus Fusion's encoded bytes.

**4–5.** Show F01, then the blocked highlight request and the two-step temporal plan. “An honest refusal is preferable to drawing an unsupported boundary.” Close with the next target-sensor protocol and engineering security work.

## Ten minutes · ISRO review

Use the five-minute demonstration above for minutes 2 through 7. The following speaking notes and live interactions complete the remaining five minutes.

**0–1.** “The problem is to turn multimodal observations into answers that an analyst can inspect. The same question has different meanings for one optical scene, two dates and two sensors. Our first decision is whether the supplied data can answer the question.” Invite the reviewer to choose one modality. Show where date, bands and resolution are presented.

**1–2.** “A generated answer is only one component. A private operator session stages the input, checks the hash, binds ownership and creates a reviewed plan. Model approval is separate from file validation. Jobs have deadlines and persistent status.” Show one report's input hashes and one rejected file from the kit. Explain why the original image is kept separate from artifacts.

**2–7.** Perform the five timed demonstrations, showing at least one incorrect prediction and one unanswered question. If a live job exceeds its slot, display its running status and clearly switch to the matching saved example.

**7–8.** “We use different evaluation units. Optical's binary development accuracy is 77.89 percent. CDVQA's controlled validation score is 55.5 percent. A mask is scored by overlap and its change F1 is 62.29 percent. SAR drops from 66.375 to 61.57 percent when refusal controls are removed. Fusion's overall native score is 51.69 percent.” Show how the denominators differ. Explain why averaging is invalid.

**8–9.** “I would challenge the models with image swaps, question-only controls, reversed order and unchanged dates. Our evidence includes unchanged-scene mistakes and unsupported locations. An answer that repeats across unrelated images may rely on the text. We keep the failures rather than replacing them with hand-written labels.” Show the ablation intervals and discuss target-patch clustering.

**9–10.** “Our contribution is a reproducible, evidence-linked workflow across five trained specialists. For operational use we still need authorized target imagery, disjoint calibration and evaluation areas, checked access controls and a funded persistent inference service. We are handing over a private working demonstration with its limitations visible.” Invite the reviewer to inspect the hash verifier and propose a new question.

## 115 practice questions

## Mission and application

**1. What question does PS 26167 pose?** How to let users ask natural-language questions of optical, radar and temporal satellite imagery.

**2. Who benefits?** Analysts exploring a scene, instructors and reviewers who need reproducible examples.

**3. Why combine language and raster processing?** Text expresses intent while deterministic tools preserve measurable pixel and grid properties.

**4. What makes this work distinctive?** A local plan links input contracts, five specialist releases, model outputs and downloadable evidence.

**5. Is this a new foundation model?** No. Four specialists use trained adapters and one is a separately trained segmentation network.

**6. What counts as a successful demonstration?** Authentic inputs reach the approved model and the interface displays and exports the trace.

**7. What counts as a correct answer?** Agreement with an applicable reference under a stated scoring rule.

**8. What is the current maturity?** A private experimental system with scientific and public-hosting gaps.

**9. Does this certify ISRO acceptance?** No. Official hidden references and judging decisions are unavailable.

**10. Why retain incorrect examples?** They expose limitations and provide regression cases without selection bias from successes alone.

## Optical and spatial inputs

**11. What is passive optical sensing?** Measuring reflected or emitted radiation without illuminating the scene with an active radar pulse.

**12. Which visible bands form the encoded optical patch?** Sentinel-2 B04, B03, B02 in red, green, blue order.

**13. What is multispectral data?** Several wavelength bands, often including nonvisible channels.

**14. Why is RGB insufficient for NDVI?** NDVI uses near-infrared and red reflectance.

**15. How is NDVI calculated?** Divide NIR minus red by NIR plus red on valid calibrated pixels with nonzero denominator.

**16. Which NDWI is implemented?** The green and near-infrared normalized difference for water exploration.

**17. Is high NDWI proof of water?** No. Shadows and surface types require validation and a justified threshold.

**18. What is a GeoTIFF?** A TIFF with geospatial metadata describing placement or referencing.

**19. What is a CRS?** A coordinate reference system defining the meaning and units of coordinates.

**20. What is the affine transform?** A mapping from pixel column and row to coordinates allowing translation, scaling, rotation and shear.

**21. What is NoData?** An invalid or missing measurement, excluded according to the operation's mask policy.

**22. Does equal array shape imply alignment?** No. CRS, origin, resolution and residual displacement matter.

**23. When is nearest-neighbor useful?** When preserving discrete labels during grid resampling.

**24. What does a display stretch do?** It maps intensities to visible contrast, losing the original measurement scale.

**25. Why not rename a PNG to TIFF?** Renaming does not change the driver, validate provenance or provide a grid.

**26. What is temporal correspondence?** A pair depicts the same footprint in a documented order at different times.

**27. Why retain source timestamps?** The answer to an increase question depends on which image came first.

**28. Can a plain TIFF support VQA?** Yes for accepted display profiles, with no invented map coordinates.

**29. How would you estimate changed area?** Multiply valid changed pixels by pixel area in a suitable projected grid and state the projection assumptions.

**30. Why worry about cloud shadows?** They can resemble physical change without a land-cover transition.

## SAR and multimodal sensing

**31. What is SAR?** Synthetic aperture radar combines radar echoes collected along the sensor trajectory.

**32. What does backscatter describe?** Returned signal strength affected by material, roughness, moisture and geometry.

**33. What do VV and VH mean?** Vertical transmit with vertical or horizontal receive respectively.

**34. Why specify dB?** The specialist expects a logarithmic representation rather than arbitrary linear intensity.

**35. What is speckle?** Coherent interference that gives radar imagery granular intensity variation.

**36. Why can water look dark?** Smooth surfaces can reflect energy away from the radar, though wind and geometry alter this.

**37. What is layover?** Elevated terrain can return echoes in an order that distorts apparent position.

**38. What is SAR-V1's input?** Known 64 by 64 float32 VV then VH in dB with product and platform tags.

**39. What is its third derived channel?** VV minus VH with a special handling rule for floor samples.

**40. What is Fusion's third radar channel?** The floor of the two encoded byte channels' arithmetic mean.

**41. Can I exchange the two radar inputs?** No. The spatial size, units, values and preprocessing differ.

**42. What is co-registration?** Corresponding pixels from two observations align over the same terrain.

**43. Why use both sensors?** Optical appearance and radar scattering may provide complementary evidence.

**44. Has that advantage been demonstrated?** No. On the matched diagnostic VQA subset paired performance trails SAR-only by two correct answers.

**45. Can this prove RISAT readiness?** No. RISAT product and calibration validation requires genuine target data.

## Learning and models

**46. What is VQA?** Generating or selecting an answer conditioned on an image and a question.

**47. What is captioning?** Generating a scene description rather than selecting one short label.

**48. What is grounding?** Linking a phrase to a spatial reference such as a region or box.

**49. Does the current system ground arbitrary words?** No. The change mask is a specific binary segmentation output.

**50. What is SmolVLM?** A compact vision-language model connecting visual representations with a text generator.

**51. What is a transformer?** A neural architecture that uses attention and learned transformations to model token context.

**52. What is attention?** Weighted aggregation of values based on compatibility between queries and keys.

**53. What does the processor do?** It prepares images and tokenized prompts in the format expected by the model.

**54. Why pin the tokenizer?** A changed token mapping can change the meaning of the same text.

**55. What is LoRA?** Low-rank adaptation learns a small update to selected weight projections.

**56. Why use LoRA?** It reduces trainable parameters and storage compared with updating every base weight.

**57. What is LoRA rank?** The inner dimension of the update factorization.

**58. What ranks are used?** Eight for Optical, CDVQA and Fusion, sixteen for SAR.

**59. What are Optical and CDVQA based on?** SmolVLM-256M-Instruct with different trained adapters.

**60. What are SAR and Fusion based on?** SmolVLM-500M-Instruct under separate input and prompt contracts.

**61. What evidence supports fine-tuning?** Training progress, adapter tensors, selected checkpoint hashes and adapter-specific inference receipts.

**62. Why not load a random checkpoint?** It would invalidate training lineage and evaluation comparability.

**63. What makes CD-V1 Siamese?** The two images are processed with shared encoder weights.

**64. Why a U-Net decoder?** It reconstructs spatial detail using features at multiple scales.

**65. What is binary cross-entropy?** A loss penalizing probabilities assigned against the binary label.

**66. Why add Dice loss?** It emphasizes overlap with the positive region, useful for sparse changes.

**67. What is the operating threshold?** CD-V1 uses 0.5 for its binary decision.

**68. Why do CPU and GPU masks sometimes differ?** Small numerical differences can cross the decision boundary.

**69. What is tiling?** Processing bounded spatial windows to cover a larger supported raster.

**70. What is an epoch?** One pass through a scheduled training set, which can include repeated records.

## Scientific evaluation

**71. What is accuracy?** Correct predictions divided by scored examples under the chosen rule.

**72. What is precision?** TP divided by TP plus FP, measuring purity of positive predictions.

**73. What is recall?** TP divided by TP plus FN, measuring recovery of actual positives.

**74. What is F1?** The harmonic mean of precision and recall where defined.

**75. What is IoU?** Intersection area divided by union area.

**76. Why is CD pixel accuracy higher than IoU?** Many unchanged pixels count toward overall accuracy.

**77. What did CD achieve?** On 968 internal scenes, change F1 62.29% and change IoU 45.23%.

**78. What did Optical achieve?** 1,768 of 2,270 development binary answers and 54.60% caption ROUGE-L F1.

**79. What does BLEU measure?** Clipped n-gram precision with a brevity penalty.

**80. What does ROUGE-L measure?** Overlap based on a longest common subsequence.

**81. Why can fluent captions be wrong?** Text overlap and plausibility do not verify geographic or temporal facts.

**82. What is CIDEr intended to measure?** Agreement with references using frequency-weighted n-gram similarity. No official score is claimed.

**83. How did CDVQA perform?** The saved controlled run matched 222 of 400 references across 255 pairs.

**84. Why did the earlier result say 55%?** The historical Kaggle output matched 220, a separate run.

**85. What is a false positive?** A positive prediction where the reference is negative.

**86. What is a temporal control?** An intentionally repeated or reordered input used to probe dependence on time.

**87. How did SAR perform?** 531/800 overall, 431/700 excluding unsupported controls.

**88. Why worry about water recall?** A previously reported eight positive cases had no hits. Overall performance conceals this failure.

**89. How did Fusion perform?** 4,565/8,831 native questions and only 7.33% official-caption ROUGE-L F1.

**90. What is an ablation?** A controlled intervention that removes, replaces or reorders an input.

**91. Why bootstrap by patch?** Several questions share a scene and their errors can be correlated.

**92. What is leakage?** Information from the evaluation set influences training, selection or prompts.

**93. How should geography be separated?** Reserve whole spatial groups with buffers before training and selection.

**94. What is calibrated confidence?** Predictions assigned a probability should be correct about that often under validation.

**95. What is a Brier score?** Mean squared difference between forecast probabilities and binary outcomes.

**96. Why omit a confidence percentage?** No validated mapping from generated text to correctness probability is installed.

**97. Which prescribed evaluations remain?** Full VRSBench, RSVQA and CDVQA split scoring under reviewed protocols.

**98. Why not give an overall accuracy?** Text overlap, answer accuracy and pixel overlap have different units and populations.

## Engineering and defense

**99. Where does the interface run?** Next.js static pages are served by the local FastAPI process.

**100. What is a model card here?** A versioned contract for input roles, tasks, preprocessing and artifact identity.

**101. What is automatic orchestration?** Routing a query to checked operations, then executing the approved steps in order.

**102. Is the agent autonomous reasoning?** No. Rules and contracts bound it to approved tools.

**103. How well does routing work?** 35 of 36 hand-labeled development cases after changes, with one unresolved ambiguity.

**104. How does the system handle missing capabilities?** It blocks the plan and returns an explicit reason.

**105. What does a SHA-256 digest establish?** Byte identity relative to a trusted digest.

**106. What does HMAC add?** Authentication of signed content with a secret key.

**107. How are sessions protected locally?** A loopback ticket is exchanged for an HttpOnly session with origin checks.

**108. Why SQLite?** A local transactional store persists job status and ownership without another server.

**109. Why separate inference workers?** A worker can have its own deadline and cleanup without loading every model in the web process.

**110. How do you prevent duplicate execution?** The stored plan references its analysis and job ownership is serialized.

**111. What is saved in reports?** Query, ordered steps, hashes, preprocessing, model identity, timings, results and limitations.

**112. What is the GPU constraint?** The local RTX 2050 has 4 GB, so execution must stay bounded.

**113. What does a passing regression prove?** Observed behavior under the tested cases, without automatic scientific validity.

**114. Why no public hosting today?** Private rights, authentication, resource governance and dependency review remain open.

**115. What is the strongest next experiment?** A blind geographically isolated sensor test with reference annotations, unchanged controls and paired ablations.

## Current viva corrections

Use the published audit numbers as historical. The additional CPU run covered 160 questions. Forty lack reference answers. Avoid pooling tasks or reporting 211 answered rows as 211 correct answers. Report 36/36 development routing and 20/20 fresh authored routing, including expected refusals. These are dispatch checks, not unseen benchmark accuracy. Show one raw answer beside its independent evidence review. For direction, explain why yes is inadequate. For Fusion, compare measured stored intensities to the generated claim. Consult the [current acceptance report](FINAL_PROJECT_COMPLETION_REPORT.md) before quoting regression totals or release status.

## Additional judging questions after independent checks

**Why did dispatch improve while the CDVQA answer score stayed the same?** The router had mistaken ground surface for an instruction and missed singular change. Reclassification fixes which specialist is called. No new weights or corrected model answers were introduced.

**Why is 94.40% pixel agreement misleading here?** The external Planet comparison contains mostly unchanged pixels. The building-change F1 was only 8.98%. A generic change model can flag legitimate non-building differences which still count as false positives for this narrower target.

**What can you claim about a new location?** The five VRSBench captions repeated unsupported claims about country and season. Show the image, the separate uncertainty assessment and any authenticated acquisition metadata. Require independent validation for claims about unseen geography.

**What ran on Linux?** A clean native web build and authenticated local API with upload, preview, two deterministic steps, restart and report retrieval. No claim about Linux execution of the five trained artifacts. See the [handover](FINAL_OUTSTANDING_BLOCKER_REPORT.md).

## Evidence update for judging · 14 December 2026

**What can you show live?** Upload the two dated Sentinel-2B stacks from the private frozen supplement. Show NDVI on date one, adjust the opacity, inspect valid samples, compare both dates and open the signed analysis report. The second date raised the joint mean NDVI by about 0.031. This does not establish why it changed.

**What changed scientifically?** All 10,004 RSVQA LR questions ran. Optical V4 had 37.32% exact accuracy and no correct rural/urban labels. A separate yes/no calibration reduced Brier loss without increasing accuracy. No case reached 0.70 after scaling.

**What remains unproven?** No endorsed Cartosat-2S and RISAT comparison, learned whole-spectrum reasoning, calibrated general VQA or fusion advantage. Explain the [full assessment](FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md) before citing any benchmark.
