"""Local-file admission, decoding and resource budgets."""
from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
import math
from pathlib import Path
from types import MappingProxyType
import warnings

import numpy as np
import rasterio
from rasterio.errors import NotGeoreferencedWarning, RasterioError
from rasterio.windows import Window

from backend.app.schemas.raster import Code, Issue, Limits, ValidationResult
from .metadata import extract_metadata


class RasterError(ValueError):
    def __init__(self, code, message):
        self.issue = Issue(code=code, message=message)
        super().__init__(message)


@dataclass(frozen=True)
class BenchmarkRegistry:
    """Construct from application-owned configuration, NEVER request JSON.

    Keys are file SHA-256 digests; values are curated benchmark identifiers.
    Empty by default. A user-supplied benchmark name has no admission power.
    """
    entries: dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if any(len(k) != 64 or any(c not in '0123456789abcdef' for c in k) or not v for k,v in self.entries.items()):
            raise ValueError('Registry needs lowercase SHA-256 keys and nonempty IDs.')
        object.__setattr__(self, 'entries', MappingProxyType(dict(self.entries)))


def check_dimensions(width, height, count, limits):
    if min(width, height, count) <= 0:
        raise RasterError(Code.INVALID_METADATA, 'Raster dimensions and band count must be positive.')
    if max(width, height) > limits.max_dimension or width * height > limits.max_pixels or count > limits.max_bands:
        raise RasterError(Code.RESOURCE_LIMIT, 'Raster dimensions, pixel count or bands exceed configured limits.')


@contextmanager
def open_checked(path, limits=None, registry=None):
    limits = limits or Limits()
    path = Path(path)
    if not path.is_file():
        raise RasterError(Code.FILE_NOT_FOUND, 'A local regular raster file is required.')
    if path.stat().st_size > limits.max_file_bytes:
        raise RasterError(Code.RESOURCE_LIMIT, 'File exceeds configured byte limit.')
    suffix = path.suffix.lower()
    expected = {'.tif':'GTiff', '.tiff':'GTiff', '.png':'PNG', '.jpg':'JPEG', '.jpeg':'JPEG'}.get(suffix)
    if expected is None:
        raise RasterError(Code.UNSUPPORTED_FORMAT, 'Only TIFF or application-approved benchmark PNG/JPEG is supported.')
    benchmark_id = None
    try:
        # One handle for signature, provenance hash and GDAL access avoids path replacement races.
        with path.open('rb') as handle:
            magic = handle.read(4)
            if expected == 'GTiff' and magic not in (b'II*\x00', b'MM\x00*', b'II+\x00', b'MM\x00+'):
                raise RasterError(Code.CORRUPT_RASTER, 'Invalid TIFF/BigTIFF signature.')
            if expected != 'GTiff':
                handle.seek(0)
                digest = hashlib.file_digest(handle, 'sha256').hexdigest()
                benchmark_id = registry.entries.get(digest) if registry else None
                if not benchmark_id:
                    raise RasterError(Code.BENCHMARK_NOT_APPROVED, 'Image content is absent from the trusted benchmark registry.')
            handle.seek(0)
            with warnings.catch_warnings(), rasterio.Env(GDAL_CACHEMAX=32*1024**2, GDAL_NUM_THREADS='1', GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
                warnings.simplefilter('ignore', NotGeoreferencedWarning)
                with rasterio.open(handle, driver=expected) as src:
                    if src.driver != expected:
                        raise RasterError(Code.UNSUPPORTED_FORMAT, 'Decoded driver disagrees with file extension.')
                    check_dimensions(src.width, src.height, src.count, limits)
                    if len(set(src.dtypes)) != 1:
                        raise RasterError(Code.INVALID_METADATA, 'Mixed band dtypes are not supported without conversion.')
                    values = tuple(src.transform)[:6] + tuple(src.bounds) + tuple(src.res)
                    if not all(math.isfinite(v) for v in values) or src.transform.determinant == 0:
                        raise RasterError(Code.INVALID_METADATA, 'Nonfinite or singular spatial transform.')
                    block_bytes = max(h*w for h,w in src.block_shapes) * sum(np.dtype(d).itemsize + 1 for d in src.dtypes)
                    if block_bytes > limits.max_block_bytes:
                        raise RasterError(Code.RESOURCE_LIMIT, 'Decoded storage block exceeds budget; retile offline before use.')
                    if not all(math.isfinite(v) for v in (*src.scales, *src.offsets)):
                        raise RasterError(Code.INVALID_METADATA, 'Band scales and offsets must be finite.')
                    # Bounded decode probe catches damaged initial pixel blocks.
                    # This is not a certification of every tile in the file.
                    probe_bytes = sum(np.dtype(d).itemsize + 1 for d in src.dtypes)
                    if probe_bytes > limits.max_read_bytes:
                        raise RasterError(Code.RESOURCE_LIMIT, 'Initial pixel probe exceeds read budget.')
                    src.read(window=Window(0, 0, 1, 1))
                    src.read_masks(window=Window(0, 0, 1, 1))
                    yield src, path, benchmark_id
    except RasterError:
        raise
    except (RasterioError, OSError, ValueError) as exc:
        raise RasterError(Code.CORRUPT_RASTER, f'Raster access failed: {exc}') from exc


def inspect_raster(path, *, declaration=None, limits=None, registry=None, require_crs=False, require_modality=False):
    try:
        with open_checked(path, limits, registry) as (src, local_path, benchmark_id):
            metadata, issues = extract_metadata(src, local_path, declaration, benchmark_id)
            if not metadata.crs:
                issues.append(Issue(code=Code.MISSING_CRS, message='No CRS; coordinates are pixel-space only.', severity='error' if require_crs else 'warning'))
            elif not metadata.georeferenced:
                issues.append(Issue(code=Code.MISSING_GEOREFERENCE, message='No proven nonidentity affine georeference.', severity='error' if require_crs else 'warning'))
            if not metadata.modality:
                issues.append(Issue(code=Code.MISSING_MODALITY, message='Declare modality with provenance; pixels are not used to infer it.', severity='error' if require_modality else 'warning'))
            return ValidationResult(metadata=metadata, issues=issues)
    except RasterError as exc:
        return ValidationResult(issues=[exc.issue])
