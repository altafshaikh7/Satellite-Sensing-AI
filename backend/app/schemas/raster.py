from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field


class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Modality(StrEnum):
    OPTICAL = 'optical'
    MULTISPECTRAL = 'multispectral'
    SAR = 'sar'


class Code(StrEnum):
    INVALID_TARGET = 'INVALID_TARGET'
    OUTPUT_EXISTS = 'OUTPUT_EXISTS'
    REPROJECTION_FAILED = 'REPROJECTION_FAILED'
    FILE_NOT_FOUND = 'FILE_NOT_FOUND'
    UNSUPPORTED_FORMAT = 'UNSUPPORTED_FORMAT'
    CORRUPT_RASTER = 'CORRUPT_RASTER'
    RESOURCE_LIMIT = 'RESOURCE_LIMIT'
    INVALID_METADATA = 'INVALID_METADATA'
    MISSING_CRS = 'MISSING_CRS'
    MISSING_GEOREFERENCE = 'MISSING_GEOREFERENCE'
    MISSING_MODALITY = 'MISSING_MODALITY'
    METADATA_CONFLICT = 'METADATA_CONFLICT'
    INVALID_BANDS = 'INVALID_BANDS'
    MISSING_BANDS = 'MISSING_BANDS'
    INVALID_WINDOW = 'INVALID_WINDOW'
    BENCHMARK_NOT_APPROVED = 'BENCHMARK_NOT_APPROVED'
    PAIR_COUNT = 'PAIR_COUNT'
    MODALITY_MISMATCH = 'MODALITY_MISMATCH'
    NO_OVERLAP = 'NO_OVERLAP'
    INSUFFICIENT_OVERLAP = 'INSUFFICIENT_OVERLAP'
    REPROJECTION_REQUIRED = 'REPROJECTION_REQUIRED'
    ALIGNMENT_REQUIRED = 'ALIGNMENT_REQUIRED'
    MISSING_DATE = 'MISSING_DATE'
    INVALID_DATE = 'INVALID_DATE'
    DATE_ORDER = 'DATE_ORDER'
    UNSUPPORTED_FOOTPRINT = 'UNSUPPORTED_FOOTPRINT'


class Issue(Contract):
    code: Code
    message: str
    severity: Literal['error', 'warning'] = 'error'


class Declaration(Contract):
    """Caller-supplied assertions; never promoted to raster observations."""
    modality: Modality | None = None
    sensor: str | None = None
    bands: list[str] | None = None
    acquisition_date: str | None = None
    provenance: str = Field(min_length=1)
    date_verified: bool = False


class Limits(Contract):
    max_file_bytes: int = Field(default=2 * 1024**3, gt=0)
    max_dimension: int = Field(default=100000, gt=0)
    max_pixels: int = Field(default=1_000_000_000, gt=0)
    max_bands: int = Field(default=256, gt=0)
    max_read_bytes: int = Field(default=64 * 1024**2, gt=0)
    max_block_bytes: int = Field(default=64 * 1024**2, gt=0)


class BandMetadata(Contract):
    index: int
    description: str | None
    dtype: str
    nodata: float | str | None
    tags: dict[str, str]
    scale: float
    offset: float
    unit: str | None
    color: str
    mask_flags: list[str]


class RasterMetadata(Contract):
    filename: str
    driver: str
    file_bytes: int
    width: int
    height: int
    count: int
    crs: str | None
    epsg: int | None
    bounds: tuple[float, float, float, float]
    transform: tuple[float, float, float, float, float, float]
    resolution: tuple[float, float]
    georeferenced: bool
    bands: list[BandMetadata]
    tags: dict[str, str]
    sensor_tags: dict[str, str]
    acquisition_tags: dict[str, str]
    raster_modality: Modality | None
    declaration: Declaration | None = None
    modality: Modality | None
    modality_source: Literal['raster_tag', 'user_declaration'] | None
    band_names: list[str | None]
    band_names_source: Literal['raster', 'user_declaration']
    acquisition_date: str | None = None
    date_source: str | None = None
    benchmark_id: str | None = None
    validity_scope: str = 'mask metadata only; pixels checked only in requested windows'


class ValidationResult(Contract):
    metadata: RasterMetadata | None = None
    issues: list[Issue] = Field(default_factory=list)

    @computed_field
    @property
    def valid(self) -> bool:
        return self.metadata is not None and not any(i.severity == 'error' for i in self.issues)


class PairStatus(StrEnum):
    COMPATIBLE = 'compatible'
    PREPROCESSING = 'alignment_or_reprojection_required'
    INCOMPATIBLE = 'incompatible'
    MISSING = 'missing_required_metadata'


class PairResult(Contract):
    status: PairStatus
    issues: list[Issue] = Field(default_factory=list)
    overlap_fraction: float | None = None
    overlap_method: str | None = None
    same_crs: bool | None = None
    grid_aligned: bool | None = None
    coregistration_verified: bool = False
    note: str = 'Metadata compatibility only; image-content registration and radiometric compatibility are unverified.'
