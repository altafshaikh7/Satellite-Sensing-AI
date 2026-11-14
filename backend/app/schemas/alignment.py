"""Contracts for explicit grids, sensor evidence and measured warp results."""
from typing import Any, Literal
from pydantic import Field
from .raster import Contract, RasterMetadata


class Evidence(Contract):
    value: Any = None
    source: Literal['file_metadata', 'trusted_product_metadata', 'user_declaration', 'unknown'] = 'unknown'
    reference: str | None = None


class ProductMetadata(Contract):
    """Application-verified normalized product fields; not arbitrary request input."""
    provenance: str = Field(min_length=1)
    sensor: str | None = None
    platform: str | None = None
    product_type: str | None = None
    acquisition_date: str | None = None
    bands: list[str] | None = None
    polarizations: list[str] | None = None
    radiometry: dict[str, str] = Field(default_factory=dict)


class SensorMetadata(Contract):
    adapter: str
    fields: dict[str, Evidence]
    alternatives: dict[str, list[Evidence]]
    warnings: list[str] = Field(default_factory=list)


class TargetGrid(Contract):
    crs: str
    transform: tuple[float, float, float, float, float, float]
    width: int = Field(gt=0, strict=True)
    height: int = Field(gt=0, strict=True)


class WarpLimits(Contract):
    max_dimension: int = Field(default=50000, gt=0)
    max_pixels: int = Field(default=100_000_000, gt=0)
    max_output_bytes: int = Field(default=1024**3, gt=0)
    min_free_disk_bytes: int = Field(default=256*1024**2, ge=0)
    tile_size: int = Field(default=256, ge=16, le=1024)
    max_tile_bytes: int = Field(default=64*1024**2, gt=0)
    warp_memory_mb: int = Field(default=32, ge=1, le=256)


class WarpReport(Contract):
    source: RasterMetadata
    output_path: str
    target: TargetGrid
    destination_bounds: tuple[float, float, float, float]
    target_resolution: tuple[float, float]
    output_dtype: str
    output_nodata: float | str | None
    resampling: str
    reprojection_occurred: bool
    resampling_occurred: bool
    grid_alignment_passed: bool
    invalid_pixels_per_band: list[int]
    nodata_fraction_per_band: list[float]
    invalid_pixels_common_mask: int
    content_registration_evaluated: bool = False
    warnings: list[str] = Field(default_factory=list)


class AlignmentReport(Contract):
    workflow: str
    reference_index: int
    target: TargetGrid
    intersection_polygon: list[tuple[float, float]]
    intersection_crs: str
    original_crs_compatible: bool
    original_overlap_fraction: float
    outputs: list[WarpReport]
    grid_alignment_passed: bool
    content_registration_evaluated: bool = False
    coregistration_verified: bool = False
    warnings: list[str] = Field(default_factory=list)
