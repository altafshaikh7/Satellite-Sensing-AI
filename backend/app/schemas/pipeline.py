"""Versioned internal contracts; no executable input or client-selected paths."""
from datetime import datetime
from typing import Literal
from pydantic import Field, model_validator
from .raster import Contract, RasterMetadata, Declaration, Limits
from .alignment import ProductMetadata, SensorMetadata, TargetGrid, WarpLimits
from .models import InferenceRequest,ValidatedPrediction

ImageId = str


class Budgets(Contract):
    timeout_seconds: float = Field(default=120, gt=0, le=3600, allow_inf_nan=False)
    max_input_bytes: int = Field(default=512*1024**2, gt=0)
    max_output_bytes: int = Field(default=1024**3, gt=0)
    memory_bytes: int = Field(default=1024**3, ge=1024**2)
    concurrency: int = Field(default=1, ge=1, le=4, strict=True)
    poll_seconds: float = Field(default=0.05, gt=0, le=1, allow_inf_nan=False)
    max_manifest_bytes: int = Field(default=8*1024**2, gt=0)
    raster: Limits = Field(default_factory=Limits)
    warp: WarpLimits = Field(default_factory=WarpLimits)


class InputManifest(Contract):
    schema_version: Literal['1.0'] = '1.0'
    image_id: str = Field(pattern=r'^[0-9a-f]{32}$')
    original_filename_untrusted: str
    relative_path: str
    sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    file_bytes: int
    staged_at: datetime
    file_metadata: RasterMetadata
    trusted_application_metadata: ProductMetadata | None = None
    user_declaration: Declaration | None = None
    unverified_information: dict[str, str] = Field(default_factory=dict)
    sensor: SensorMetadata
    unknown_fields: list[str]
    validation: dict


class Job(Contract):
    operation: Literal['inspect', 'reproject', 'align', 'infer', 'preview', 'ndvi','ndwi','mndwi','ndbi','savi','evi','nbr','ndre','true_color','false_color','delta_ndvi', 'statistics']
    threshold: float | None = Field(default=None,strict=True,allow_inf_nan=False,ge=-2,le=2,exclude_if=lambda v: v is None)
    image_ids: list[str] = Field(min_length=1, max_length=2)
    grid: TargetGrid | None = None
    workflow: Literal['optical_sar', 'bitemporal'] | None = None
    reference_index: Literal[0, 1] = 0
    resampling: Literal['nearest', 'bilinear', 'cubic'] = 'nearest'
    categorical: bool = False
    inference: InferenceRequest | None = None

    @model_validator(mode='after')
    def operation_contract(self):
        import re
        if any(not re.fullmatch('[0-9a-f]{32}', i) for i in self.image_ids):
            raise ValueError('Only internal image IDs are accepted.')
        if (self.inference is not None)!=(self.operation=='infer'):
            raise ValueError('Only inference jobs require an inference request.')
        if self.threshold is not None and self.operation not in ('ndvi','ndwi','mndwi','ndbi','savi','evi','nbr','ndre','delta_ndvi'):
            raise ValueError('Only spectral indices support a threshold.')
        paired=self.operation in ('align','delta_ndvi') or self.operation=='infer' and self.inference.task in ('optical_sar','change_detection','change_vqa')
        if len(self.image_ids) != (2 if paired else 1):
            raise ValueError('Wrong input count.')
        if (self.grid is not None) != (self.operation == 'reproject'):
            raise ValueError('Only reproject requires an explicit grid.')
        if (self.workflow is not None) != (self.operation == 'align'):
            raise ValueError('Only align requires a workflow.')
        if self.operation != 'align' and self.reference_index != 0:
            raise ValueError('Reference index applies to alignment only.')
        if self.categorical and self.resampling != 'nearest':
            raise ValueError('Categorical data require nearest resampling.')
        if self.operation=='infer' and (self.categorical or self.resampling!='nearest'):
            raise ValueError('Inference preprocessing comes from the pinned model, not raster-operation flags.')
        return self


class JobError(Contract):
    code: str
    message: str


class OutputArtifact(Contract):
    relative_path: str
    sha256: str
    file_bytes: int
    metadata: RasterMetadata | None = None


class OutputManifest(Contract):
    schema_version: Literal['1.0'] = '1.0'
    job_id: str
    status: Literal['NOT_STARTED', 'IN_PROGRESS', 'BLOCKED', 'IMPLEMENTED_UNVERIFIED', 'VERIFIED']
    success: bool
    parameters: Job
    budgets: Budgets
    input_hashes: list[str]
    input_crs: list[str | None]
    outputs: list[OutputArtifact] = Field(default_factory=list)
    software: dict[str, str]
    started_at: datetime
    completed_at: datetime | None = None
    validation: dict = Field(default_factory=dict)
    error: JobError | None = None
    warnings: list[str] = Field(default_factory=list)
    prediction: ValidatedPrediction | None = None

    @model_validator(mode='after')
    def inference_success(self):
        if self.parameters.operation=='infer' and self.success and self.prediction is None:
            raise ValueError('Inference cannot succeed without a validated prediction.')
        if self.prediction is not None and (not self.success or self.parameters.operation!='infer'):
            raise ValueError('Predictions belong only to successful inference attempts.')
        return self
