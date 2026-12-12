# CD-V1 integration verification

12 December 2026 · SIH 26167 · private academic runtime

## What was verified

The read-only audit checked the ZIP checksum and CRC, all 13 extracted inventory entries by SHA-256 and byte count, metadata, architecture and evaluation records. The inference source has 3,149,533 bytes. The source checkpoint hashes below identify the export lineage recorded by the supplied report. They do not imply that full optimizer files were independently available.

| Item | SHA-256 |
|---|---|
| Release ZIP | 27a782239e40ce9061eb16c2d69c3a92083d471326288b9f578661d13b5c2c10 |
| Inference weights | b6ccae6dc5348cbdae7534ff42019e0a972ec3c8926fd7b4b3b5776e3e70d495 |
| Local safetensors derivative | 4e22b55db4782142868c15c3910fb77a1b8dd9fac7aa1005c4fbd117ef415523 |
| Selected epoch 28 | 81b0c1ddee64f16c4ac4db5a98f71857fcbe6fcac3334f05da04eab738420418 |
| Latest checkpoint | 1523d142a398316124a62f8bbde1fa052d2a1457812d4b6fe26b676dc062c637 |
| Dataset manifest | a59955d180dfde2e2c00e8fb8ae8451b7d933fae57b4582916d0186758d29459 |

The reviewed training/change_model.py defines 783,425 parameters, a shared 16/32/64/128 encoder, GroupNorm and ReLU blocks, absolute differences, bilinear upsampling with skip connections and one output logit. No vault Python is imported. The operator exporter uses restricted CPU weights-only loading after a pinned hash check, verifies shapes, dtypes, finiteness and tensor equality, and creates a pending approval file. The application checks the pinned safe derivative, loads strictly in eval mode and uses inference_mode. No optimizer updates or random fallback occur.

## Deployment boundary

The [SECOND authors](https://captain-whu.github.io/SCD/) describe their data and provide access and contact details. Formal permissions remain unresolved. The private local registration records the user's authorization for academic integration testing and the unresolved rights. It grants no public deployment, dataset distribution or weight distribution permission. The original vault and local credentials stay private. No application CUDA card is approved. The normal CPU worker loads once per job and releases the model on exit. Existing worker leases serialize admission on the current operator configuration. Memory and disk polling can overshoot. There is no hard OS isolation or persistent cross-user model cache.

## Geospatial contract and exports

The ordered BEFORE and AFTER references must be distinct, with compatible dated optical grids, CRS, affine transform, band identities and overlap. The reviewed path maps RGB channels, requires byte samples and identity radiometric scale and offset, divides FP32 values by 255 and applies sigmoid >= 0.5. Both inputs must be native 512 × 512. Larger inputs require explicit aligned crops. Arbitrary tiling, automatic warps, pixel area and calibrated confidence are unsupported. The decision to limit the initial path to native crops avoids presenting an unvalidated stitching strategy as equivalent to the training domain.

Invalid channel samples are zero-filled. Statistics use the intersection of all six valid channel masks. Empty overlap fails. Nearby predictions can be affected. The signed output includes a GeoTIFF (0 unchanged, 1 change, 255 NoData), an RGBA mask (black/orange/transparent) and 50% orange overlay on AFTER. The worker and parent read back mask geometry, class values, PNG consistency and counts. The API serves verified files by owner, analysis, step and index. JSON reports include input hashes, grid, processing recipe, model digest, timing, output hashes and limitations. Reopen Results for saved artifacts.

## Measurements

The genuine 02180 benchmark pair yielded 63,304 predicted changed pixels. Reversal was identical and the identical-image control produced zero. Offline CPU controls 05330 and 00533 yielded 6,493 and 57,682 predicted changes respectively. The earlier unchanged-scene designation for 05330 makes the nonzero predictions a concern. Question references alone cannot provide a pixel confusion matrix.

On the new Sentinel pair the two downloaded TIFFs matched the direct CPU mask pixel for pixel. Both overlays independently matched the blend computed from the original AFTER values. The transform and EPSG:32610 were preserved. Of 262,144 valid pixels, CPU predicted 21,379 changed and 240,765 unchanged (8.15544% changed), with zero invalid. GPU predicted 21,381 changed (8.15620%). Two logits crossed zero, maximum absolute logit difference 0.00159407. Both devices repeated their own masks exactly, with zero identical-image changes and reversal invariance.

| FP32 run | State application and device transfer | Cold forward | Warm forward | Process RSS at finish | CUDA peak allocated |
|---|---:|---:|---:|---:|---:|
| CPU | 0.0041 s | 0.3071 s | 0.3256 s | 550,756,352 B | n/a |
| RTX 2050 | 0.1527 s | 0.6452 s | 0.0362 s | 1,013,182,464 B | 230,727,168 B |

These standalone timings exclude initial file read and model construction. Initial CPU audit including construction and restricted load measured 0.0435 s. RSS is a snapshot. GUI timings include admission, hashes, worker startup, export and persistence.

The supplied 968-scene internal holdout (253,755,392 pixels) reports change IoU 0.45230, F1 0.62287, precision 0.62624, recall 0.61955 and pixel accuracy 0.85096. It contains 18,640,246 false positives and 19,178,403 misses. No external geographic validation, official test identity, new holdout score or calibrated uncertainty is claimed.

## Reproduction

Use the already registered operator installation. Run scripts/start-local.ps1, open Change Detection, upload the two files in .cache/phase-o/new-scenes in chronological order, select Analyze Changes, inspect the mask and overlay with zoom, then download the three images and JSON. Reuse the uploads via Choose Existing Image. Do not import a second copy over the immutable registration.

For a separate operator installation, run the project interpreter with -m backend.app.ai.change_export --source ABSOLUTE_WEIGHTS_PATH --destination NEW_PRIVATE_DIRECTORY. Review the generated pending file separately. Only after actual operator approval use -m backend.app.local import-model --source RESOURCES --manifest METADATA_JSON --approval PRIVATE_APPROVAL_JSON. Never grant execution merely because conversion succeeded. Use scripts/verify-cd-v1.py with --weights, --before, --after, --output and --device cpu or cuda on the reviewed pair. The offline timing script assumes source bands 1–3 are RGB. The online workflow performs full manifest validation.

See [three-model evidence](THREE_MODEL_END_TO_END_VERIFICATION.md) for test results and residual gaps.

### Phase P extension, December 12

The trained unit remains native RGB512. The supported launcher enables SATQUERY_CD_TILING=1, extending each axis to 512 through 896 inclusive. Outside the launcher the default remains exactly 512. At most four windows per pair start at 0 and dimension minus 512 on each axis. Maximum step 384, minimum overlap 128 when tiled. Native grid, no padding or resize. Accumulate finite float32 logits, average overlaps then sigmoid and threshold at 0.5. Skip wholly masked tiles, zero-fill invalid samples, exclude the union of both invalid masks from statistics and output 255 there. Retain the original grid and exports. Context near edges, seams and masks may alter predictions. Both arrays and output grids are bounded in memory. Larger scenes require a separately reviewed streaming implementation.

Private .cache/phase-p/tiles.py and tiles.log, exit 0. Contains modified Copernicus Sentinel data (2018), via Planetary Computer Sentinel-2 L2A TCI. October 22 and December 6, EPSG 32610, 10 m, 801 by 643. CPU produced 119786 changed and 395257 unchanged of 515043 valid, twice. Mask pixel SHA-256 c51122f14aa983f8d5c8d2f4a67b57de64646b72afbf5ff1a5652e77a20266e2 matched independent four-window overlap assembly. A deliberately masked upper-left tile excluded exactly 262144 pixels and left 252899 valid. This control is for software testing only. No legitimate independent reference mask for this scene or separate calibration set was found. The [SECOND project](https://captain-whu.github.io/SCD/) does not establish broad redistribution permission. Keep the private restriction and obtain written terms before wider use.

The final application CPU 512 output equals both historical CPU grids byte for byte at pixel level. CPU predicted 55,543 changed and CUDA 55,541, with exactly two pixel disagreements on the native window. For 801 by 643, CPU returned the same pixel hash as the independent check above. CUDA predicted 119,787 changed and the grids differed in exactly one pixel. These small device-dependent discrepancies do not establish which prediction is correct. No threshold adjustment. Private check.py verified shape, CRS, affine transform, NoData, class set, changed count, three artifact hashes and the RGBA overlay against the actual AFTER pixels for each run. Reopened tiled history showed the 801-pixel image. Anonymous retrieval returned HTTP 401.
