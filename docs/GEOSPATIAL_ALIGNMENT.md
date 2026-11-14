# Phase 1C: sensor evidence, reprojection and alignment

Implemented Python library only; no endpoints, frontend, inference, training or dataset downloads. All test observations are small synthetic GeoTIFFs. Existing dependencies suffice.

## Source and interfaces

- [schemas/alignment.py](../backend/app/schemas/alignment.py): Evidence, ProductMetadata, SensorMetadata, TargetGrid, WarpLimits, WarpReport and AlignmentReport. Pydantic outputs support model_dump_json().
- [sensor_adapters.py](../backend/app/geospatial/sensor_adapters.py): adapt_sensor(metadata, product=None), Sentinel1Adapter, Sentinel2Adapter, generic optical/SAR adapters and injectable SensorAdapter protocol.
- [reprojection.py](../backend/app/geospatial/reprojection.py): grid_from_bounds(), validate_grid(), reproject_raster().
- [alignment.py](../backend/app/geospatial/alignment.py): align_pair().
- [test_alignment.py](../tests/test_alignment.py): actual GDAL/pyproj execution, synthetic fixtures and numerical assertions.

Example (paths must refer to approved local files; output directory must already exist):

```python
from backend.app.geospatial.validation import inspect_raster
from backend.app.geospatial.sensor_adapters import adapt_sensor
from backend.app.geospatial.reprojection import grid_from_bounds, reproject_raster
from backend.app.geospatial.alignment import align_pair

inspection = inspect_raster('optical.tif')
if inspection.valid:
    sensor = adapt_sensor(inspection.metadata)
    print(sensor.model_dump_json())

# Explicit target extent/resolution in target CRS units, never arbitrary resize:
# grid = grid_from_bounds('EPSG:32643', (500000, 1999960, 500040, 2000000), (10,10))
# warp = reproject_raster('optical.tif', 'outputs/optical_warp.tif', grid)
# report = align_pair(['optical.tif','sar.tif'],
#     ['outputs/a.tif','outputs/b.tif'], workflow='optical_sar')
```

## Sensor metadata and provenance

Adapters support **exported georeferenced rasters and application-verified normalized product records**, not complete SAFE archive ingestion. The file source must first pass Phase 1B inspection. No filename or band-count identity inference is performed. Exact explicit Sentinel platform/sensor identities select Sentinel adapters; otherwise declared modality selects generic optical or SAR. An unknown modality/identity yields the unknown adapter. Missing values remain null/unknown.

Evidence stores value, source and reference for sensor, platform, product type, acquisition date, ordered bands, polarization, radiometric fields, pixel spacing, CRS and modality. Sources are file_metadata, trusted_product_metadata, user_declaration and unknown. File metadata means observed on disk, not independently authenticated sensor origin. Spacing is reported only with proven affine georeferencing and remains in CRS units (degrees are not metres).

Recognized tags include SENSOR/SENSOR_NAME, PLATFORM/SPACECRAFT_NAME/SATELLITE, PRODUCT_TYPE/PROCESSING_LEVEL, Phase 1B acquisition tags, band descriptions/BAND_NAME/POLARIZATION, RADIOMETRIC_UNIT/CALIBRATION/QUANTIFICATION_VALUE/SCALE_FACTOR/ADD_OFFSET, units and nondefault GDAL scale/offset. Sentinel-1 polarization labels VV/VH/HH/HV and Sentinel-2 canonical band IDs are checked without synthesizing missing bands or wavelengths. No quantification constant, sensor name, calibration or date is supplied by a default.

ProductMetadata is normalized application-owned evidence with a required provenance reference and optional fields; bands/polarizations must match actual raster count. The application must authenticate/verify it before invocation. Users cannot elevate a declaration into trusted metadata through this library. Precedence is file observation, product metadata, then declaration. All alternatives and conflicts are retained and warnings identify disagreements. Conflicting evidence is not proof of sensor compatibility. Invalid dates are retained as raw evidence with warnings; Phase 1B temporal validation still enforces eligible parsed dates separately. Adapters do not silently change the original RasterMetadata.

The SensorAdapter protocol permits later Cartosat/RISAT-specific implementations after verified product specifications arrive. None are invented or claimed here. Sentinel SAFE XML/JP2 parsing, SLC geometry/complex processing, calibration LUTs and metadata authentication remain future work. Reference context: [Copernicus S1 products](https://sentiwiki.copernicus.eu/web/s1-products), [Copernicus S2 products](https://sentiwiki.copernicus.eu/web/s2-products). These products have structured metadata and differing processing levels; a normalized tag adapter is not a complete product reader.

## Target grids and real reprojection

TargetGrid explicitly defines CRS, six affine coefficients, width and height. validate_grid rejects invalid/non-2D CRS, nonfinite/singular transforms, unsafe sizes and out-of-range unwrapped geographic corners. grid_from_bounds constructs a north-up grid anchored at left/top; ceil sizing can expand right/bottom by less than one requested pixel. Actual bounds/resolution are read back and reported. Explicit rotated affine target grids are supported and tested.

GDAL WarpedVRT performs actual pixel reprojection into the requested grid, read and written by bounded windows. pyproj preflights target-to-source transforms with always_xy and no ballpark transforms. Warp approximation tolerance is 0.001 source pixels; this is an algorithm parameter, **not measured registration accuracy**. Zero tolerance failed in the installed GDAL build and is not used. Native datum-grid availability and complex projection validity remain deployment constraints.

Resampling: nearest (default), bilinear or cubic for continuous numeric data. categorical=True requires nearest; interpolation requests are rejected. Integer nearest outputs retain dtype; interpolated integer outputs become float64 to avoid truncating fractional samples. Float inputs retain dtype. Complex values and integers wider than 32 bits are rejected pending dedicated policies. All bands and ordered descriptions/tags/units/scale/offset are retained; samples are not radiometrically normalized/calibrated. SAR interpolation emits a warning because numeric interpolation alone does not establish correctness for linear/dB/complex products.

Output keeps source default tags in SOURCE_METADATA and whitelists sensor/time/product tags as active fields so stale spatial tags are not blindly propagated. Declarations remain in the report's source record, never promoted into embedded sensor observations. Source inputs are immutable; outputs must use distinct new TIFF paths. Existing files are never overwritten. On failure, only outputs created by the current operation are removed; pair failure removes its completed first output. Private temporary mask staging is cleaned automatically.

## Nodata and masks

Original common nodata values (including NaN) are retained. Differing per-band nodata values are rejected until an output policy is supplied. Missing nodata remains missing: outside-coverage zeros are invalid by the internal mask, while valid source zeros remain valid.

Source GDAL masks are scanned in bounded tiles into a temporary disk-backed joint validity raster. The common mask is the AND of band validity and is reprojected with **nearest only**. This avoids treating a continuous alpha/mask interpolation as categorical validity. Data resampling uses GDAL's source nodata/mask semantics. Tests check bilinear interpolation excludes both nodata and masked high-valued pixels. Pair intersection is additionally masked by pixel-center polygon inclusion.

The resulting output mask is deliberately conservative and shared across bands: a pixel invalid in one band becomes invalid in every output band. Individual band validity is not independently retained as separate mask layers. Continuous-data validity follows nearest source-mask sampling, not a guarantee that every interpolation neighbour is valid. Quality reports measure the actual persisted masks after writing.

## Pair grid selection

align_pair requires exactly two valid inputs and two new outputs; workflows are optical_sar and bitemporal. It reuses Phase 1B modality, band and temporal checks. Input temporal order is preserved even when reference_index=1. Unlike the inspection validator's default 90% overlap policy, alignment permits partial positive overlap (minimum fraction 1e-12) and crops it.

The densified second footprint is transformed into the selected reference CRS and clipped against the reference affine footprint. The intersection envelope is converted into reference-pixel coordinates, snapped to pixel edges and clamped to the reference dimensions. Outputs use exactly that common grid and are masked outside the intersection polygon. No content matching or arbitrary image resizing occurs. Affine rotation, shifted origins, differing resolutions and differing CRS are exercised by tests. Intersection geometry is sampled/planar, not a geodesic or globally robust polygon engine; dateline, polar and projection discontinuity limitations from Phase 1B remain.

## Quality report

Each WarpReport retains full source metadata: original CRS, dimensions, transform, resolution, sensor declarations and tags. It includes target CRS/grid, actual output bounds/resolution, dtype/nodata, resampling method, whether CRS reprojection or grid interpolation occurred, output-grid verification and actual invalid-pixel counts/fractions. Pure integer-grid crops need no interpolation and report resampling_occurred=False. Counts cover every output pixel, not a sample; they quantify stored validity, not semantic image quality.

AlignmentReport includes reference index, original CRS equality, overlap fraction, intersection polygon and its CRS, both output reports and grid verification. original_crs_compatible means equal input CRSs; different valid CRSs can still be transformed. Every report states content_registration_evaluated=False; pair reports also state coregistration_verified=False. No matching score, subpixel accuracy, uncertainty score or calibration accuracy is manufactured.

## Resource policy

Phase 1B input size/block limits remain enforced. Default WarpLimits: 50,000 maximum dimension, 100 million output pixels, 1 GiB conservative disk budget including output and temporary validity raster, 256 MiB free-disk reserve, 256-pixel tiles, 64 MiB tile-array budget and 32 MiB per-VRT warp memory. Tile dimensions are rounded up to a multiple of 16. Output estimates account for padded tiles, masks and metadata overhead. Pair operations validate each output against then-current free space.

Source masks are scanned once per warp, so time and temporary disk scale with source extent even for a small target. No full data raster is loaded into RAM. Two VRTs, native GDAL caches and NumPy arrays have additional overhead; limits are policies, not an OS-enforced total process cap. Production untrusted inputs still require worker memory/time quotas and immutable staging. Empty/all-nodata outputs are represented by measured coverage, not asserted to be useful imagery.

## Verification

New tests: [test_alignment.py](../tests/test_alignment.py), **51 passed**. Existing Phase 1A/1B tests: **68 passed**. Combined command: `.venv/Scripts/python.exe -m pytest -q tests --tb=short` → **119 passed, 0 failed** (6.73 s at first combined run). Further final verification is recorded in PROJECT_PROGRESS.md.

Independent numerical checks include analytic Web Mercator coordinates, expected bilinear plane averages, exact nearest categorical replication, known half-overlap dimensions/pixels and rotated affine translations. Tests also check masks/NaN/valid zero, per-band conservative masks, unsafe grids/disk/tile budgets, existing-file preservation, cleanup, provenance/conflicts, missing identity and extension fallback. Synthetic tests establish library behavior, not real Sentinel or ISRO product accuracy.

Implementation references: [Rasterio reprojection](https://rasterio.readthedocs.io/en/stable/topics/reproject.html), [Rasterio warp API](https://rasterio.readthedocs.io/en/stable/api/rasterio.warp.html). No frontend, HTTP API, AI or dataset acquisition was added.
