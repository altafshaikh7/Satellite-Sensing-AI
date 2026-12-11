"""Bounded, data-only experiment contracts; no implicit dataset/model downloads."""
import json
import hashlib
import re
from pathlib import Path, PurePosixPath
from typing import Literal
from datetime import datetime
from pydantic import Field, model_validator
from backend.app.schemas.raster import Contract
from backend.app.schemas.models import ModelInput
from backend.app.pipeline.files import safe_path, inside, digest, canonical

HASH='^[0-9a-f]{64}$'
class Image(Contract):
    path:str
    sha256:str=Field(pattern=HASH)
    bytes:int=Field(gt=0,le=256*1024**2)
    acquired:str|None=None
    @model_validator(mode='after')
    def path_ok(self):
        p=PurePosixPath(self.path)
        if p.is_absolute() or '..' in p.parts or '\\' in self.path or ':' in self.path or not p.parts:raise ValueError('Relative data path required')
        if self.acquired is not None:
            stamp=datetime.fromisoformat(self.acquired)
            if stamp.tzinfo is None:raise ValueError('Timezone required')
        return self
class Record(Contract):
    id:str=Field(min_length=1,max_length=120)
    group:str=Field(min_length=1)
    split:Literal['train','validation','test']
    task:Literal['binary','mcq','vqa','caption','change_vqa']
    question:str=Field(min_length=1,max_length=4096)
    answer:str=Field(min_length=1,max_length=4096)
    options:list[str]=Field(default_factory=list,max_length=32)
    visually_answerable:Literal[True]
    images:list[Image]=Field(min_length=1,max_length=2)
    @model_validator(mode='after')
    def answers(self):
        if self.task=='binary' and self.answer not in ('yes','no'):raise ValueError('Binary label must be yes/no')
        if self.task=='mcq' and (len(self.options)<2 or len(set(self.options))!=len(self.options) or self.answer not in self.options):raise ValueError('Invalid MCQ')
        if len(self.images)!=(2 if self.task=='change_vqa' else 1):raise ValueError('Wrong image count')
        if self.task=='change_vqa':
            a,b=self.images
            if not a.acquired or not b.acquired or datetime.fromisoformat(a.acquired)>=datetime.fromisoformat(b.acquired):raise ValueError('Ordered acquisition times required')
            if a.sha256==b.sha256:raise ValueError('Identical temporal inputs')
        return self
class Manifest(Contract):
    schema_version:Literal['1.0']='1.0'
    dataset:str=Field(min_length=1)
    revision:str=Field(min_length=1)
    license_reference:str=Field(min_length=1)
    license_reviewed:Literal[True]
    group_definition:str=Field(min_length=1)
    preprocessing:ModelInput
    records:list[Record]=Field(min_length=2,max_length=10000)
    @model_validator(mode='after')
    def splits(self):
        ids=set();groups={};images={}
        for r in self.records:
            if r.id in ids:raise ValueError('Duplicate record ID')
            ids.add(r.id)
            for table,keys in [(groups,[r.group]),(images,[i.sha256 for i in r.images])]:
                for key in keys:
                    if key in table and table[key]!=r.split:raise ValueError('Cross-split leakage')
                    table[key]=r.split
        if not {'train','validation'}<={r.split for r in self.records}:raise ValueError('Train and validation required')
        return self
class Experiment(Contract):
    run_id:str=Field(pattern='^[a-z][a-z0-9_-]{2,63}$')
    base_revision:str=Field(pattern='^[0-9a-f]{40}$')
    base_license_reference:str=Field(min_length=1)
    manifest_sha256:str=Field(pattern=HASH)
    seed:int=Field(default=26167,ge=0,le=2**31-1)
    steps:int=Field(default=400,gt=0,le=100000)
    accumulation:int=Field(default=4,gt=0,le=64)
    learning_rate:float=Field(default=0.001,gt=0,le=0.1,allow_inf_nan=False)
    eval_every:int=Field(default=50,gt=0)
    patience:int=Field(default=3,gt=0)
    max_tokens:int=Field(default=2048,gt=0,le=8192)
    max_new_tokens:int=Field(default=128,gt=0,le=256)
    lora_rank:int=Field(default=8,gt=0,le=64)
    precision:Literal['float32','float16']='float32'
    loss_scale:float=Field(default=128.0,ge=1.0,le=65536.0,allow_inf_nan=False)
    balance_answers:bool=False
    target_modules:list[str]=Field(default_factory=lambda:['q_proj','v_proj'],min_length=1)
    dependencies:dict[str,str]
    @model_validator(mode='after')
    def versions(self):
        if not {'torch','transformers','peft','safetensors','Pillow'}<=self.dependencies.keys():raise ValueError('Explicit training dependency versions required')
        if any(not re.fullmatch(r'\d+\.\d+\.\d+(?:[.+][a-zA-Z0-9.]+)?',v) for v in self.dependencies.values()):raise ValueError('Exact versions required')
        return self

def compatible_config_hashes(config):
    """Accept old float32/no-answer-balancing resumes without changing their math."""
    current=config.model_dump(mode='json')
    hashes={hashlib.sha256(canonical(current)).hexdigest()}
    if config.precision=='float32' and config.loss_scale==128 and not config.balance_answers:
        legacy={k:v for k,v in current.items() if k not in ('precision','loss_scale','balance_answers')}
        hashes.add(hashlib.sha256(canonical(legacy)).hexdigest())
    return hashes


def read_json(path):
    p=safe_path(Path(path).absolute())
    if p.stat().st_size>16*1024**2:raise ValueError('JSON size limit')
    from backend.app.ai.registry import unique_object
    return json.loads(p.read_text(encoding='utf-8-sig'),object_pairs_hook=unique_object)

def image_path(root,image):
    p=inside(safe_path(Path(root).absolute()),Path(root).absolute()/image.path)
    if digest(p,image.bytes)!=(image.sha256,image.bytes):raise ValueError('Image hash/size mismatch')
    return p
