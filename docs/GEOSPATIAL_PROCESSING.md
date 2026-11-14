# Geospatial processing — Phase 1B baseline and Phase 1C extension

Implementation: `backend/app/`, Python 3.12.14, existing Phase 1A dependency lock. No HTTP endpoints or AI operations. Fixtures are programmatically generated synthetic TIFF/PNG/JPEG files, not satellite observations. No datasets or dependencies downloaded in this phase.

Phase 1C adds separate explicit sensor/reprojection/alignment operations documented in [GEOSPATIAL_ALIGNMENT.md](GEOSPATIAL_ALIGNMENT.md). The baseline inspection/window-read APIs below retain their original behavior.

## Public operations

- [inspect_raster](../backend/app/geospatial/validation.py): returns a Pydantic ValidationResult with JSON-visible `valid`, metadata and typed issues. Default inspection accepts incomplete metadata with warnings; `require_crs`/`require_modality` promote missing fields to errors.
- [read_window](../backend/app/geospatial/raster_reader.py): takes a mandatory Rasterio Window and optional unique one-based band indices. Returns original native-dtype samples, GDAL validity masks, window transform and band indices. `masked` is a NumPy view with invalid pixels masked; no scaling, filling, normalization or resampling. `validity` reports counts for the requested window only.
- [select_named_bands](../backend/app/geospatial/band_utils.py): resolves names/polarizations only from embedded or declared metadata. Missing/duplicate identities and incompatible modality requests fail explicitly.
- [validate_pair](../backend/app/geospatial/pair_validator.py): consumes two inspection results and `workflow='optical_sar'` or `'bitemporal'`; returns a structured compatibility result.

Example from repository root, using an existing local file:

```python
from rasterio.windows import Window
from backend.app.schemas.raster import Declaration
from backend.app.geospatial.validation import inspect_raster
from backend.app.geospatial.raster_reader import read_window

result = inspect_raster('scene.tif', declaration=Declaration(
    modality='multispectral', provenance='operator-reviewed product manifest'))
print(result.model_dump_json())
# After checking the dimensions and result.valid:
# chunk = read_window('scene.tif', window=Window(0, 0, 32, 32), bands=[1])
```

## Metadata schema and provenance

[schemas/raster.py](../backend/app/schemas/raster.py) defines Modality, Code, Issue, Limits, Declaration, BandMetadata, RasterMetadata, ValidationResult and PairResult. Outputs contain filename, decoded driver, file bytes, width/height/count, per-band dtype/description/nodata/tags/scale/offset/unit/color/mask flags, CRS WKT, optional EPSG, bounds, six affine coefficients and resolution. Nonfinite nodata is represented as a string such as `nan`, preserving meaning without invalid JSON numbers.

[metadata.py](../backend/app/geospatial/metadata.py) retains default dataset tags, selected sensor/acquisition tags, raw raster modality, a separate user declaration, and source fields for resolved modality, bands and date. `MODALITY` supports explicit optical/multispectral/sar values. Band descriptions, BAND_NAME and POLARIZATION are read; no bands or sensors are inferred from pixels. Unsupported tags remain raw and unresolved. Embedded metadata is observed, not independently authenticated sensor truth. Band declarations must have matching count, nonempty names and agree with embedded names where present.

Acquisition tags supported: ACQUISITION_DATE, ACQUISITION_DATETIME, SENSING_TIME, DATE_ACQUIRED. TIFF modification dates are not assumed to be acquisition times. ISO date-only values retain day precision; timestamp values require timezone offsets and compare in UTC. Conflicting embedded/user dates fail. For missing embedded dates, declarations require `date_verified=True` and a nonempty provenance string before temporal use. The calling application must verify that assertion; this library cannot authenticate documents or users. Raw declarations remain visible even when not eligible for temporal use.

Unreferenced TIFF is allowed for pixel operations, with missing georeference warnings. Identity transforms are conservatively treated as unproven georeferencing, even if a CRS exists. CRS is never invented or filled from a declaration. GCP/RPC-only localization is not implemented. Bounds without georeferencing must not be presented as geographic location. Only default tag domains are normalized; vendor-specific metadata adapters remain future work.

## Validation and safety policy

Local regular paths only, extension allowlist, TIFF/BigTIFF magic, decoded-driver consistency, file byte limit, positive dimensions/bands, pixel/dimension/band limits, homogeneous dtypes, finite nonsingular affine/bounds/resolution, finite scale/offset and decoded block budgets are checked before pixels. A one-pixel-per-band data/mask probe checks initial block decoding. Other corrupted tiles fail when read; inspection is not a whole-file integrity scan. IO/decode failures become typed RasterError/validation issues.

Default configurable Limits:

| Limit | Default |
|---|---|
| File size | 2 GiB |
| Width/height | 100,000 each |
| Pixels per raster | 1 billion |
| Bands | 256 |
| Returned read data plus masks | 64 MiB |
| Decoded storage block estimate | 64 MiB across bands |
| GDAL cache | 32 MiB, one decoding thread |

Windows must be integral, positive-sized and wholly within the raster. Selected band requests cannot be empty, repeated, fractional, boolean or out of range. Block budget accounts for the fact that a one-pixel request may decompress an entire tile/strip. Large unchunked rasters may require offline retiling before admission. Tests exercise small windows on a sparse 4096×4096 synthetic raster without allocating a whole-image output.

The input file handle is retained through signature/hash/decode. Inputs must be staged as immutable files by a future upload layer; simultaneous in-place modification is unsupported. GDAL sibling discovery is disabled; external sidecars/masks are not supported, while internal masks/nodata/alpha metadata are available. Limits bound intended allocations, not all native-library overhead or malformed-file CPU time. Production untrusted uploads need a separate worker with OS memory/time quotas and isolated staging. This library is not a security sandbox.

## Benchmark-only PNG/JPEG

Ordinary PNG/JPEG fails BENCHMARK_NOT_APPROVED. An application-controlled BenchmarkRegistry maps exact SHA-256 content digests to curated dataset IDs. Hashing is streamed and file-size-limited. Registry defaults empty; a claimed benchmark name/declaration cannot approve an image. Extensions must still match the decoder. Registry construction must never be exposed as a request field. Tests use a separate synthetic-only registry, including mismatched hashes and renamed PNG-as-TIFF rejection. Approved benchmark rasters remain pixel-space images unless actual georeferencing is present. No official benchmark has been registered or downloaded.

## Pair compatibility and coordinates

Both workflows require exactly two valid inspection results, known modality, unique band identities, CRS and a proven affine georeference. Optical–SAR needs one optical/multispectral input and one SAR input; it does not require identical spectral bands. Temporal inputs must have identical modalities and ordered band identities, two valid dates of consistent precision, and strictly increasing time. Equal or reversed dates fail.

Footprints use affine pixel-edge coordinates, not just bounding-box intersection. Each edge is sampled at 16 intervals. For different CRSs, pyproj transforms the second footprint to the first CRS with `always_xy=True`, `errcheck=True` and ballpark transforms disabled. Polygon clipping against the first affine footprint estimates overlap; fraction is intersection area divided by larger footprint area. The default 0.9 threshold is configurable policy, not a sensor accuracy claim. Areas are planar in the first CRS; geographic-degree ratios and curved reprojected edges are approximations, not geodesic area measurements. Dateline/wrapped reference extents and transformation failures return unsupported-footprint/missing results. Global, polar and complex projection discontinuities require a future geometry adapter; they are not validated by current local fixtures.

Same-CRS alignment compares the relative affine transform to identity in pixel coordinates (default 1e-6 pixel tolerance) and checks dimensions. Resolution, origin, rotation/shear or extent differences require explicit alignment/cropping. Integer pixel shifts also require preprocessing for this same-array-grid contract. Matching CRS alone never proves alignment.

Statuses: `compatible`, `alignment_or_reprojection_required`, `incompatible`, `missing_required_metadata`. Compatible means metadata grids meet policy. Every result has `coregistration_verified=False`: spatial metadata cannot certify real feature registration. Different-CRS overlap is always followed by reprojection-required, never automatic compatibility. The inspection validator does not modify pixels. Phase 1C's separate explicit align_pair operation can perform the required grid transformation. Calibration, terrain effects and cross-sensor scientific compatibility still need product-specific validation and image-based registration checks.

## Verification evidence

[tests/test_geospatial.py](../tests/test_geospatial.py) tests generated optical/pan/multispectral/SAR-like rasters, metadata and JSON, window samples/transforms, masks/nodata, named bands, malformed requests, missing metadata, signature/payload corruption, file/dimension/pixel/block/read budgets, approved/unapproved PNG/JPEG, aligned/shifted/resolution/different-CRS/non-overlapping/rotated pairs, dates/timezones/provenance/conflicts and sparse-window access.

Run `E:\SatQuery-AI\.venv\Scripts\python.exe -m pytest -q tests/test_geospatial.py tests/test_environment.py` from the repository. The full result and iteration failures are recorded in PROJECT_PROGRESS.md. Existing Phase 1A tests are unchanged. Tests verify processing on synthetic files; no claims of Cartosat/RISAT validation, model performance or actual satellite scientific interpretation are made.

Reference documentation consulted: [Rasterio windows](https://rasterio.readthedocs.io/en/stable/topics/windowed-rw.html), [Rasterio masks](https://rasterio.readthedocs.io/en/stable/topics/masks.html), [pyproj Transformer](https://pyproj4.github.io/pyproj/stable/api/transformer.html).
