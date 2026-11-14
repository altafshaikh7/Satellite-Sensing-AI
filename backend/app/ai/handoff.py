"""Data-only recovery checks; never deserialize Kaggle Python checkpoints."""
import json
import struct
from typing import Literal
import numpy as np
from pydantic import Field
from backend.app.schemas.raster import Contract
from backend.app.pipeline.files import PipelineError,inside
from .registry import inspect_artifacts,unique_object


class ArchitectureHandoff(Contract):
    family:Literal['smolvlm_merged','siamese_change']
    implementation_revision:str=Field(min_length=1)
    source_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    tensor_shapes:dict[str,list[int]]
    forward_contract:str=Field(min_length=1)
    preprocessing_reference:str=Field(min_length=1)
    output_semantics:str=Field(min_length=1)


def verify_tensor_inventory(card,directory,handoff):
    handoff=ArchitectureHandoff.model_validate(handoff)
    if not handoff.tensor_shapes:raise PipelineError('ARCHITECTURE_REQUIRED','Expected parameter names/shapes are required.')
    inspect_artifacts(card,directory)
    observed={}
    for artifact in card.files:
        if artifact.role!='weights':continue
        with inside(directory,directory/artifact.path).open('rb') as stream:
            size=struct.unpack('<Q',stream.read(8))[0]
            header=json.loads(stream.read(size),object_pairs_hook=unique_object)
        for name,value in header.items():
            if name=='__metadata__':continue
            if name in observed:raise PipelineError('TENSOR_INVENTORY','Duplicate tensor across shards.')
            observed[name]=value['shape']
    if observed!=handoff.tensor_shapes:raise PipelineError('TENSOR_INVENTORY','Exact recovered parameter names/shapes differ from reviewed architecture.')
    return {'tensor_count':len(observed),'architecture_source_sha256':handoff.source_sha256,
            'architecture_execution_verified':False,'limitation':'Matching shapes do not prove forward graph compatibility or trained quality.'}


def verify_preprocessing_parity(actual,reference,*,absolute_tolerance=1e-6):
    if not 0<=absolute_tolerance<=1e-4:raise ValueError('Explicit bounded absolute tolerance required.')
    a=np.asarray(actual);b=np.asarray(reference)
    if a.size>4_000_000 or a.shape!=b.shape or not a.size or np.iscomplexobj(a) or np.iscomplexobj(b) or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise PipelineError('PREPROCESSING_PARITY','Bounded matching finite reference arrays required.')
    maximum=float(np.max(np.abs(a.astype('float64')-b.astype('float64'))))
    if maximum>absolute_tolerance:raise PipelineError('PREPROCESSING_PARITY','Preprocessing differs from export reference.')
    return {'shape':list(a.shape),'maximum_absolute_error':maximum,'absolute_tolerance':absolute_tolerance}
