"""Offline manifest-based scoring. Reference answers never enter inference APIs."""
import argparse
import hashlib
import json
from pathlib import Path
from typing import Literal
from pydantic import Field,model_validator
from backend.app.schemas.raster import Contract
from backend.app.pipeline.files import canonical
from backend.app.evaluation import vqa_metrics


class Sample(Contract):
    id:str=Field(min_length=1)
    split:Literal['train','validation','test']
    group:str=Field(min_length=1)
    image_sha256:list[str]=Field(min_length=1,max_length=2)
    task:Literal['binary','mcq','vqa','change_vqa']
    reference:str=Field(min_length=1)
    options:list[str]=Field(default_factory=list)

    @model_validator(mode='after')
    def valid(self):
        import re
        if any(not re.fullmatch('[0-9a-f]{64}',h) for h in self.image_sha256):raise ValueError('Valid image hashes required.')
        if self.task=='change_vqa' and len(self.image_sha256)!=2:raise ValueError('Change VQA needs both date hashes.')
        if self.task=='binary' and self.reference not in ('yes','no'):raise ValueError('Invalid binary reference.')
        if self.task=='mcq' and (len(self.options)<2 or len(set(self.options))!=len(self.options) or self.reference not in self.options):raise ValueError('Invalid MCQ options/reference.')
        return self


class DatasetManifest(Contract):
    schema_version:Literal['1.0']='1.0'
    dataset:str=Field(min_length=1)
    revision:str=Field(min_length=1)
    license_reference:str=Field(min_length=1)
    group_definition:str=Field(min_length=1)
    samples:list[Sample]=Field(min_length=1,max_length=100000)

    @model_validator(mode='after')
    def separate(self):
        seen=set();groups={};images={}
        for sample in self.samples:
            if sample.id in seen:raise ValueError('Duplicate sample ID.')
            seen.add(sample.id)
            for table,keys in ((groups,[sample.group]),(images,sample.image_sha256)):
                for key in keys:
                    if key in table and table[key]!=sample.split:raise ValueError('Split leakage detected.')
                    table[key]=sample.split
        return self


class PredictionSet(Contract):
    model_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    processor_revision:str=Field(min_length=1)
    preprocessing_version:str=Field(min_length=1)
    scope:Literal['internal_development','independent_evaluation','software_fixture']
    predictions:dict[str,str|None]


def evaluate(manifest,predictions,split):
    manifest=DatasetManifest.model_validate(manifest);predictions=PredictionSet.model_validate(predictions)
    if split not in ('validation','test'):raise ValueError('This command scores held-out splits only.')
    samples=[s for s in manifest.samples if s.split==split]
    if not samples:raise ValueError('Selected split is empty.')
    if set(predictions.predictions)-{s.id for s in samples}:raise ValueError('Predictions contain unknown or other-split IDs.')
    records=[]
    for sample in samples:
        value=predictions.predictions.get(sample.id)
        if value is not None:
            value=value.strip()
            if sample.task=='binary' and value.casefold() not in ('yes','no'):value=None
            if sample.task=='mcq' and value not in sample.options:value=None
        records.append({'id':sample.id,'task':sample.task,'target':sample.reference,'prediction':value})
    report=vqa_metrics(records,{'dataset':manifest.dataset,'revision':manifest.revision,'split':split,
        'split_sha256':hashlib.sha256(canonical(manifest)).hexdigest(),'model_sha256':predictions.model_sha256,'scope':predictions.scope})
    return {**report,'processor_revision':predictions.processor_revision,'preprocessing_version':predictions.preprocessing_version,
        'prediction_sha256':hashlib.sha256(canonical(predictions)).hexdigest(),'group_definition':manifest.group_definition,
        'limitation':'Normalized manifest evaluator, not a claim of official dataset scoring or independent verification of group metadata.'}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--manifest',required=True);parser.add_argument('--predictions',required=True)
    parser.add_argument('--split',choices=['validation','test'],required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    def read(path):
        with Path(path).open('rb') as stream:data=stream.read(16*1024**2+1)
        if len(data)>16*1024**2:raise ValueError('JSON exceeds 16 MiB command budget.')
        return json.loads(data)
    report=evaluate(read(args.manifest),read(args.predictions),args.split)
    with Path(args.output).open('x',encoding='utf-8') as stream:json.dump(report,stream,indent=2,allow_nan=False)


if __name__=='__main__':main()
