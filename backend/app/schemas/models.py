"""Architecture-neutral handoff, preparation, prediction and provenance contracts."""
from datetime import datetime
from typing import Annotated, Literal
from pathlib import PurePosixPath
from pydantic import Field, model_validator, field_validator
from .raster import Contract

Identifier = Annotated[str, Field(pattern=r'^[a-z][a-z0-9_-]{0,63}$')]
Version = Annotated[str, Field(pattern=r'^\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?$')]
Hash = Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
Task = Literal['vqa','caption','grounding','sar_interpretation','multispectral_interpretation',
               'optical_sar','change_detection','change_vqa']
Finite = Annotated[float, Field(allow_inf_nan=False)]


def relative_name(value):
    path=PurePosixPath(value)
    if not value or path.is_absolute() or '\\' in value or ':' in value or any(p in ('','..','.') for p in value.split('/')):
        raise ValueError('Artifact names must be normalized relative POSIX paths.')
    return value


class ModelFile(Contract):
    path: str
    role: Literal['weights','config','processor','tokenizer','preprocessing','calibration']
    format: Literal['safetensors','json','text']
    sha256: Hash
    bytes: int = Field(gt=0, strict=True)

    _path=field_validator('path')(relative_name)

    @model_validator(mode='after')
    def safe_format(self):
        suffix=PurePosixPath(self.path).suffix.lower()
        expected={'safetensors':'.safetensors','json':'.json','text':'.txt'}[self.format]
        if suffix!=expected or (self.role=='weights' and self.format!='safetensors'):
            raise ValueError('Only data-only safetensors weights and declared JSON/text resources are accepted.')
        return self


class Scaling(Contract):
    version: Version
    source: Literal['raw_samples'] = 'raw_samples'
    scale: list[Finite]
    offset: list[Finite]
    mean: list[Finite]
    std: list[Finite]
    provenance: str = Field(min_length=1)


class ModelInput(Contract):
    role: Literal['image','optical','sar','before','after']
    representation: Literal['rgb','multispectral','sar']
    modality: Literal['optical','multispectral','sar']
    bands: list[str] = Field(min_length=1, max_length=32)
    band_indices: list[int] = Field(min_length=1, max_length=32)
    allow_extra_bands: bool = False
    sensor: str | None = None
    min_width: int = Field(default=1,gt=0)
    min_height: int = Field(default=1,gt=0)
    max_width: int = Field(gt=0)
    max_height: int = Field(gt=0)
    exact_width: int | None = Field(default=None,gt=0)
    exact_height: int | None = Field(default=None,gt=0)
    require_crs: bool = False
    source_resolution: tuple[Finite,Finite] | None = None
    resolution_notes: str = Field(min_length=1)
    color_space: Literal['sRGB','sensor_rgb'] | None = None
    sar_representation: Literal['linear_amplitude','linear_power','db','encoded_uint8'] | None = None
    scaling: Scaling
    nodata_policy: Literal['reject','mask'] = 'reject'

    @model_validator(mode='after')
    def channels(self):
        n=len(self.bands)
        if len(set(self.bands))!=n or any(not b.strip() for b in self.bands):raise ValueError('Unique explicit bands required.')
        if len(self.band_indices)!=n or len(set(self.band_indices))!=n or any(type(i)!=int or i<1 for i in self.band_indices):
            raise ValueError('Explicit unique 1-based band mapping is required.')
        if any(len(getattr(self.scaling,k))!=n for k in ('scale','offset','mean','std')) or any(v<=0 for v in self.scaling.std):
            raise ValueError('Per-channel finite scaling and positive normalization std are required.')
        if self.representation=='rgb' and (n!=3 or self.color_space is None or self.modality=='sar'):
            raise ValueError('RGB requires three explicit channels and color assumptions; SAR is not RGB.')
        if self.representation=='multispectral':
            known={f'B{i:02}' for i in range(1,13)}|{'B8A'}
            if self.modality!='multispectral' or any(b not in known for b in self.bands):
                raise ValueError('Multispectral contract requires explicit Sentinel-2 band identities.')
        if self.representation=='sar' and (self.modality!='sar' or self.sar_representation is None or any(b not in ('VV','VH','HH','HV') for b in self.bands)):
            raise ValueError('SAR requires polarizations and amplitude/power/dB representation.')
        if self.representation!='sar' and self.sar_representation is not None:raise ValueError('SAR units on non-SAR input.')
        if self.representation!='rgb' and self.color_space is not None:raise ValueError('Color space applies only to RGB.')
        if self.min_width>self.max_width or self.min_height>self.max_height:raise ValueError('Invalid size interval.')
        if self.exact_width is not None and not self.min_width<=self.exact_width<=self.max_width:raise ValueError('Exact width outside bounds.')
        if self.exact_height is not None and not self.min_height<=self.exact_height<=self.max_height:raise ValueError('Exact height outside bounds.')
        if self.source_resolution is not None and min(self.source_resolution)<=0:raise ValueError('Resolution must be positive.')
        return self


class RuntimeRequirements(Contract):
    device: Literal['cpu','cuda']
    memory_bytes: int = Field(gt=0)
    dependencies: dict[str,str]
    requires_hard_isolation: bool = False
    notes: str = Field(min_length=1)


class ModelProvenance(Contract):
    source: str = Field(min_length=1)
    license: str = Field(min_length=1)
    license_reference: str = Field(min_length=1)
    training_run: str | None = None
    base_model_revision: str | None = None
    dataset_split_reference: str = Field(min_length=1)
    split_manifest_sha256: Hash
    validation_reference: str | None = None
    metrics: dict[str,Finite] = Field(default_factory=dict)
    metrics_scope: Literal['reported_not_locally_reproduced','software_fixture']


class ConfidenceMethod(Contract):
    method_id: str = Field(min_length=1)
    kind: Literal['raw','normalized','calibrated']
    validation_reference: str = Field(min_length=1)
    calibration_sha256: Hash | None = None

    @model_validator(mode='after')
    def calibration(self):
        if self.kind=='calibrated' and self.calibration_sha256 is None:raise ValueError('Calibrated confidence requires a hashed calibration artifact.')
        return self


class ModelMetadata(Contract):
    schema_version: Literal['1.0'] = '1.0'
    model_id: Identifier
    version: Version
    adapter_id: Identifier
    artifact_kind: Literal['trained_export','software_test_fixture']
    tasks: list[Task] = Field(min_length=1)
    inputs: list[ModelInput] = Field(min_length=1,max_length=2)
    preprocessing_version: Version
    output_schema: Literal['satquery.prediction.v1']
    files: list[ModelFile] = Field(min_length=1,max_length=128)
    provenance: ModelProvenance
    runtime: RuntimeRequirements
    confidence_method: ConfidenceMethod | None = None
    change_classes: list[int] = Field(default_factory=list)

    @model_validator(mode='after')
    def coherent(self):
        if len(set(self.tasks))!=len(self.tasks):raise ValueError('Duplicate tasks.')
        if len({f.path.casefold() for f in self.files})!=len(self.files):raise ValueError('Duplicate artifact paths.')
        if not any(f.role=='weights' for f in self.files):raise ValueError('Expected weight-file hashes are required even when files are unavailable.')
        roles=[i.role for i in self.inputs]
        paired={'change_detection','change_vqa','optical_sar'}
        if any(t not in paired for t in self.tasks) and len(self.inputs)!=1:
            raise ValueError('Single-image tasks require one image input.')
        for task,modality in (('sar_interpretation','sar'),('multispectral_interpretation','multispectral')):
            if task in self.tasks and self.inputs[0].modality!=modality:
                raise ValueError('Specialist task requires its declared modality.')
        if any(t in self.tasks for t in ('change_detection','change_vqa')) and roles!=['before','after']:
            raise ValueError('Temporal tasks require ordered before/after inputs.')
        if 'optical_sar' in self.tasks and (roles!=['optical','sar'] or self.inputs[0].modality not in ('optical','multispectral') or self.inputs[1].modality!='sar'):
            raise ValueError('Joint analysis requires optical then SAR inputs.')
        if len(self.inputs)==2 and roles not in (['before','after'],['optical','sar']):raise ValueError('Unsupported pair role layout.')
        if len(self.inputs)==1 and roles!=['image']:raise ValueError('Single input role must be image.')
        if 'change_detection' in self.tasks and (not self.change_classes or len(set(self.change_classes))!=len(self.change_classes)):
            raise ValueError('Change detection requires explicit unique class IDs.')
        method=self.confidence_method
        if method and method.kind=='calibrated' and not any(f.role=='calibration' and f.sha256==method.calibration_sha256 for f in self.files):
            raise ValueError('Calibration artifact must be in the hash inventory.')
        return self


class RegistrationApproval(Contract):
    """Trusted operator configuration; never accepted as a user request assertion."""
    reviewed_by: str = Field(min_length=1)
    reference: str = Field(min_length=1)
    license_reviewed: bool = False
    trained_export_verified: bool = False
    execution_approved: bool = False
    calibration_verified: bool = False
    adapter_runtime_verified: bool = False


class InferenceRequest(Contract):
    schema_version: Literal['1.0'] = '1.0'
    model_id: Identifier
    model_version: Version
    task: Task
    preprocessing_version: Version
    expected_model_digest: Hash | None = None
    question: str | None = Field(default=None,min_length=1,max_length=4096)
    answer_kind: Literal['free_text','binary','mcq'] = 'free_text'
    options: list[str] = Field(default_factory=list,max_length=32)

    fusion_task: Literal['binary','mcq','diagnostic','caption','official_caption'] | None = None
    prealigned: bool = Field(default=False,strict=True)
    encoded_order_confirmed: bool = Field(default=False,strict=True)

    @model_validator(mode='after')
    def question_contract(self):
        if self.question is not None and not self.question.strip():raise ValueError('Question cannot be blank.')
        if self.task not in ('caption','change_detection') and not self.question:raise ValueError('Task requires a question/query.')
        if self.answer_kind=='mcq':
            if len(self.options)<2 or len(set(self.options))!=len(self.options) or any(not v.strip() for v in self.options):raise ValueError('MCQ requires unique nonempty options.')
        elif self.options:raise ValueError('Options apply only to MCQ.')
        if self.task in ('caption','grounding','change_detection') and self.answer_kind!='free_text':raise ValueError('Answer selection applies only to question-answering tasks.')
        return self


class Confidence(Contract):
    kind: Literal['unavailable','raw','normalized','calibrated'] = 'unavailable'
    value: Finite | None = None
    method_id: str | None = None
    reason: str | None = 'No validated confidence method supplied.'

    @model_validator(mode='after')
    def valid_score(self):
        if self.kind=='unavailable':
            if self.value is not None or self.method_id is not None or not self.reason:raise ValueError('Unavailable confidence must have no score and an explicit reason.')
        else:
            if self.value is None or not self.method_id or self.reason is not None:raise ValueError('Scored confidence requires a method and no unavailable reason.')
            if self.kind in ('normalized','calibrated') and not 0<=self.value<=1:raise ValueError('Normalized scores/probabilities must be within [0,1].')
        return self


class Box(Contract):
    image_id: str = Field(pattern=r'^[0-9a-f]{32}$')
    convention: Literal['xyxy_pixel_edges'] = 'xyxy_pixel_edges'
    xyxy: tuple[Finite,Finite,Finite,Finite]
    label: str = Field(min_length=1)

    @model_validator(mode='after')
    def geometry(self):
        x0,y0,x1,y1=self.xyxy
        if min(x0,y0)<0 or x1<=x0 or y1<=y0:raise ValueError('Box must have positive area and nonnegative origin.')
        return self


class CaptionContext(Contract):
    image_id: str
    field: Literal['sensor','acquisition_date']
    value: str
    source: Literal['file_metadata','trusted_application_metadata']


class ChangeOutput(Contract):
    before_id: str
    after_id: str
    mask_artifact_id: str = Field(pattern=r'^[0-9a-f]{32}$')
    classes: list[int] = Field(min_length=1)


class RawPrediction(Contract):
    task: Task
    answer: str | None = Field(default=None,min_length=1)
    selected_option: int | None = Field(default=None,ge=0,strict=True)
    visual_description: str | None = Field(default=None,min_length=1)
    external_context: list[CaptionContext] = Field(default_factory=list)
    boxes: list[Box] = Field(default_factory=list,max_length=10000)
    change: ChangeOutput | None = None
    evidence_image_ids: list[str] = Field(min_length=1,max_length=2)
    confidence: Confidence = Field(default_factory=Confidence)
    raw_scores: dict[str,Finite] = Field(default_factory=dict)

    @field_validator('answer','visual_description')
    @classmethod
    def nonblank(cls,value):
        if value is not None and not value.strip():raise ValueError('Prediction text cannot be blank.')
        return value


class InferenceProvenance(Contract):
    model_id: Identifier
    model_version: Version
    model_digest: Hash
    model_artifact_hashes: dict[str,Hash]
    preprocessing_version: Version
    preprocessing: list[dict]
    input_hashes: dict[str,Hash]
    started_at: datetime
    completed_at: datetime
    adapter_id: Identifier
    execution_environment: dict[str,str]


class ValidatedPrediction(Contract):
    schema_version: Literal['satquery.prediction.v1'] = 'satquery.prediction.v1'
    question: str | None
    prediction: RawPrediction
    spatial_evidence: list[dict]
    provenance: InferenceProvenance
    limitations: list[str]
