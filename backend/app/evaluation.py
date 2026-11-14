"""Offline scoring of actual supplied predictions; no dataset download or inference."""
import math
import numpy as np
from backend.app.schemas.raster import Contract
from pydantic import Field


class EvaluationScope(Contract):
    dataset: str = Field(min_length=1)
    revision: str = Field(min_length=1)
    split: str = Field(min_length=1)
    split_sha256: str = Field(pattern='^[0-9a-f]{64}$')
    model_sha256: str = Field(pattern='^[0-9a-f]{64}$')
    scope: str = Field(pattern='^(internal_development|independent_evaluation|software_fixture)$')


def vqa_metrics(records,scope):
    scope=EvaluationScope.model_validate(scope)
    if not records:raise ValueError('No evaluation samples.')
    ids=set();counts={};correct=invalid=0
    for row in records:
        if row['id'] in ids:raise ValueError('Duplicate sample ID.')
        ids.add(row['id']);task=row['task'];prediction=row.get('prediction')
        if not isinstance(row['target'],str):raise ValueError('String reference answer required.')
        bad=not isinstance(prediction,str) or not prediction.strip()
        hit=not bad and prediction.strip().casefold()==row['target'].strip().casefold()
        correct+=int(hit);invalid+=int(bad)
        count=counts.setdefault(task,{'samples':0,'correct':0});count['samples']+=1;count['correct']+=int(hit)
    return {'scope':scope.model_dump(),'samples':len(records),'accuracy':correct/len(records),
            'invalid_response_rate':invalid/len(records),'per_task':{k:{**v,'accuracy':v['correct']/v['samples']} for k,v in counts.items()},
            'matching':'casefolded trimmed exact match; not official dataset-specific normalization'}


def segmentation_metrics(target,prediction,classes,scope,valid=None):
    scope=EvaluationScope.model_validate(scope)
    target=np.asarray(target);prediction=np.asarray(prediction)
    if target.shape!=prediction.shape or target.ndim!=2 or not target.size:raise ValueError('Matching nonempty 2D masks required.')
    if not classes or len(set(classes))!=len(classes):raise ValueError('Explicit unique classes required.')
    valid=np.ones(target.shape,dtype=bool) if valid is None else np.asarray(valid,dtype=bool)
    if valid.shape!=target.shape or not valid.any():raise ValueError('No valid pixels or invalid mask shape.')
    if not np.isin(target[valid],classes).all() or not np.isin(prediction[valid],classes).all():raise ValueError('Unexpected class IDs.')
    metrics={}
    for cls in classes:
        truth=(target==cls)&valid;pred=(prediction==cls)&valid
        tp=int((truth&pred).sum());fp=int((~truth&pred).sum());fn=int((truth&~pred).sum())
        ratio=lambda a,b:a/b if b else None
        metrics[str(cls)]={'tp':tp,'fp':fp,'fn':fn,'precision':ratio(tp,tp+fp),'recall':ratio(tp,tp+fn),
                           'f1':ratio(2*tp,2*tp+fp+fn),'iou':ratio(tp,tp+fp+fn)}
    return {'scope':scope.model_dump(),'pairs':1,'valid_pixels':int(valid.sum()),'classes':metrics,
            'limitation':'Pixel segmentation scores are not VQA answer accuracy.'}


def box_iou(first,second):
    for box in (first,second):
        if len(box)!=4 or any(not math.isfinite(x) for x in box) or box[2]<=box[0] or box[3]<=box[1]:raise ValueError('Invalid box.')
    intersection=max(0,min(first[2],second[2])-max(first[0],second[0]))*max(0,min(first[3],second[3])-max(first[1],second[1]))
    union=(first[2]-first[0])*(first[3]-first[1])+(second[2]-second[0])*(second[3]-second[1])-intersection
    return intersection/union


def assert_disjoint_groups(train,validation,test):
    groups=[set(values) for values in (train,validation,test)]
    if any(groups[i]&groups[j] for i,j in ((0,1),(0,2),(1,2))):raise ValueError('Scene/geography group leakage detected.')
    return True
