from dataclasses import dataclass
import math

import numpy as np
from rasterio.windows import Window

from backend.app.schemas.raster import Code, Limits
from .band_utils import validate_indices
from .validation import RasterError, open_checked


@dataclass
class RasterChunk:
    """Native samples plus GDAL masks. Arrays stay internal; metadata is JSON-ready."""
    data: np.ndarray
    masks: np.ndarray
    transform: tuple
    bands: list[int]

    @property
    def masked(self):
        return np.ma.array(self.data, mask=self.masks == 0, copy=False)

    @property
    def validity(self):
        return {'scope': 'requested_window', 'valid_pixels_per_band': np.count_nonzero(self.masks, axis=(1, 2)).tolist(),
                'pixels_per_band': int(self.data.shape[1] * self.data.shape[2])}


def read_window(path, *, window, bands=None, limits=None, registry=None):
    """No resampling, scaling or normalization; an explicit integer window is mandatory."""
    limits = limits or Limits()
    with open_checked(path, limits, registry) as (src, _, __):
        indices = validate_indices(src.indexes if bands is None else bands, src.count)
        if not isinstance(window, Window):
            raise RasterError(Code.INVALID_WINDOW, 'Use rasterio.windows.Window with integral pixel coordinates.')
        vals = (window.col_off, window.row_off, window.width, window.height)
        if any(not math.isfinite(v) or int(v) != v for v in vals) or min(window.col_off, window.row_off) < 0 or min(window.width, window.height) <= 0:
            raise RasterError(Code.INVALID_WINDOW, 'Window must have nonnegative integral offsets and positive integral dimensions.')
        if window.col_off + window.width > src.width or window.row_off + window.height > src.height:
            raise RasterError(Code.INVALID_WINDOW, 'Window extends beyond raster bounds.')
        needed = int(window.width * window.height) * sum(np.dtype(src.dtypes[i-1]).itemsize + 1 for i in indices)
        if needed > limits.max_read_bytes:
            raise RasterError(Code.RESOURCE_LIMIT, 'Requested samples and masks exceed read budget.')
        return RasterChunk(src.read(indices, window=window), src.read_masks(indices, window=window),
                           tuple(src.window_transform(window))[:6], indices)
