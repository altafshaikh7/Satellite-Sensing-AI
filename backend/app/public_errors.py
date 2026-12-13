"""Fixed public explanations; never forward decoder messages or local paths."""
MESSAGES={
    'FUSION_GRID':'Use identical georeferenced grids or explicitly confirm two pre-aligned plain TIFFs.',
    'FUSION_FORMAT':'Use 120 x 120 encoded uint8 optical RGB and SAR VV/VH TIFFs without NoData or invalid pixels.',
    'FUSION_BANDS':'Confirm optical B04/B03/B02 and SAR VV/VH order. Remove conflicting band metadata at the source.',
    'FUSION_MEAN':'The third SAR channel must equal floor((VV + VH) / 2).',
    'FUSION_QUERY':'Select a Fusion task and enter a short question without template markup.',
    'FUSION_WORKER':'Fusion inference failed. Check the isolated runtime, then retry.',
    'MODEL_MEMORY':'Device memory exhausted. Retry on CPU.',
    'IMAGE_REFERENCED':'This image is referenced by a saved plan or job, including previews. Deletion is blocked to preserve historical evidence.',
    'IMAGE_DELETED':'This image was deleted or is awaiting deletion cleanup. Choose another upload.',
    'IMAGE_DELETE_PENDING':'Deletion cleanup is incomplete. Retry Delete Image. This image cannot be used meanwhile.',
    'INPUT_NODATA':'The selected RGB view contains NoData or nonfinite pixels. Use a documented valid-data crop; the original remains available for inspection.',
    'BAND_MISMATCH':'Optical inference needs unambiguous red, green and blue band identities. Three bands alone do not establish RGB.',
    'CORRUPT_RASTER':'The file is not a readable TIFF or its raster data is damaged.',
    'INVALID_RASTER':'Raster validation failed. Inspect the file format, dimensions, bands and geospatial metadata.',
    'INVALID_METADATA':'Raster metadata is invalid or inconsistent. Check band types, finite scale/offset values and the spatial transform.',
    'UNSUPPORTED_FORMAT':'The decoded file format is unsupported. Use a genuine TIFF/GeoTIFF; benchmark PNG/JPEG requires operator enrollment.',
    'RESOURCE_LIMIT':'The raster exceeds a dimension, pixel, band or decoded-block budget. Prepare a smaller tiled raster offline.',
    'SIZE_LIMIT':'The file exceeds the configured upload byte limit.',
    'MODALITY_MISMATCH':'This model does not support the supplied image modality; radar data cannot be treated as optical RGB.',
    'PAIR_INCOMPATIBLE':'The ordered pair is incompatible. Check acquisition dates, CRS, grid alignment, bands and modality.',
    'MODEL_UNAVAILABLE':'No approved compatible model is available for this task.',
    'STATE_INTEGRITY':'Local storage integrity verification failed. Stop and ask the operator to inspect the existing store; do not reinitialize it.',
    'TIMEOUT':'Processing exceeded the configured time limit. No successful result was produced.',
    'AGGREGATE_QUOTA':'The local managed-storage budget is exhausted. Ask the operator to review storage usage.',
}


def public_message(code):
    return MESSAGES.get(code,'Request could not be completed. Check input compatibility and the local operator log.')
