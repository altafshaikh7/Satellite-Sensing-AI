"""Encoded Fusion V1 patches only. Runs in the existing leased raster worker."""
import base64
import time
from pathlib import Path

import numpy as np
from affine import Affine
from backend.app.geospatial.validation import open_checked
from backend.app.pipeline.files import PipelineError, read_json, write_json
from backend.app.schemas.models import RawPrediction

LIMIT = 256 * 1024
WARNING = ('Experimental research prototype. Fusion superiority and caption correctness are unverified. '
           'Encoded inputs only. No physical registration, calibration or per-answer confidence is established.')


def prepare(manifests):
    if len(manifests)!=2 or manifests[0].sha256==manifests[1].sha256:
        raise PipelineError('INPUT_COUNT','Select distinct optical and SAR patches.')
    a,b = (m.file_metadata for m in manifests)
    plain = not a.crs and not b.crs and all(Affine(*m.transform).is_identity for m in (a,b))
    if not plain and (not a.georeferenced or not b.georeferenced or a.crs!=b.crs or a.transform!=b.transform):
        raise PipelineError('FUSION_GRID','Use identical referenced grids or two confirmed plain TIFFs.')
    result=[]
    for manifest,role,labels in zip(manifests,('optical','sar'),(
            [('B04','RED'),('B03','GREEN'),('B02','BLUE')],[('VV',),('VH',),('MEAN','DERIVED','VV_VH_MEAN')])):
        m=manifest.file_metadata
        if m.modality and m.modality!=role:
            raise PipelineError('MODALITY_MISMATCH','Conflicting modality.')
        if (m.driver,m.width,m.height)!=('GTiff',120,120) or m.count not in ((3,) if role=='optical' else (2,3)):
            raise PipelineError('FUSION_FORMAT','Expected 120 x 120 optical RGB and SAR VV/VH TIFFs.')
        for band,names in zip(m.bands,labels):
            if band.dtype!='uint8' or band.scale!=1 or band.offset!=0 or band.unit or band.nodata is not None:
                raise PipelineError('FUSION_FORMAT','Use encoded uint8 patches without NoData or calibration.')
            for name in (band.description,band.tags.get('BAND_NAME'),band.tags.get('POLARIZATION')):
                if name and name.strip().upper() not in names:
                    raise PipelineError('FUSION_BANDS','Conflicting band identities or order.')
            if role=='optical' and band.color not in ('undefined','gray',names[1].lower()):
                raise PipelineError('FUSION_BANDS','Conflicting optical color order.')
        result.append(dict(image_id=manifest.image_id,sha256=manifest.sha256,role=role,
            width=120,height=120,crs=m.crs,transform=list(m.transform),bands=[n[0] for n in labels],
            alignment='user-confirmed plain TIFF' if plain else 'matching grid',resize_applied=False,
            encoding='user-declared uint8',warnings=[WARNING] if role=='sar' else []))
    return result


def confirm(request,recipes):
    if not request.fusion_task or not request.encoded_order_confirmed:
        raise PipelineError('FUSION_BANDS','Confirm encoded B04/B03/B02 and VV/VH order and select a task.')
    if recipes[0]['crs'] is None and not request.prealigned:
        raise PipelineError('FUSION_GRID','Explicit alignment confirmation required for plain TIFFs.')
    if not request.question or len(request.question.encode())>1500 or '<' in request.question:
        raise PipelineError('FUSION_QUERY','Use a short question without template markup.')


def pixels(path,recipe,limits,registry):
    with open_checked(path,limits,registry) as (src,_,__):
        if (src.width,src.height)!=(120,120) or src.count>3 or limits.max_read_bytes<120*120*6:
            raise PipelineError('FUSION_FORMAT','Invalid patch size or read budget.')
        data=src.read(masked=True)
    if np.ma.getmaskarray(data).any():
        raise PipelineError('FUSION_FORMAT','All patch pixels must be valid.')
    bands=data.data
    if recipe['role']=='sar':
        mean=((bands[0].astype(np.uint16)+bands[1])//2).astype(np.uint8)
        if len(bands)==3 and not np.array_equal(mean,bands[2]):
            raise PipelineError('FUSION_MEAN','Incorrect third SAR channel.')
        bands=np.stack((bands[0],bands[1],mean))
    return np.moveaxis(bands,0,-1).tobytes()


def encoded_means(inputs):
    """Measure the exact interleaved model inputs, never infer physical units."""
    result = {}
    for (raw, recipe), role, channel, key in zip(
            inputs, ('optical', 'sar'), (1, 0), ('encoded_green_mean', 'encoded_vv_mean'), strict=True):
        if recipe['role'] != role or len(raw) != 120 * 120 * 3:
            raise PipelineError('FUSION_FORMAT', 'Expected ordered 120 x 120 RGB composites.')
        result[key] = str(float(np.frombuffer(raw, dtype=np.uint8)[channel::3].mean()))
    return result


class FusionAdapter:
    def __init__(self,folder):
        self.folder=Path(folder)
        self.environment={}

    def load(self,card,directory):
        pass  # Dedicated process initializes on the first validated pair.

    def infer(self,request,inputs):
        write_json(self.folder/'fusion-in.json',dict(task=request.fusion_task,question=request.question,
            images=[base64.b64encode(x).decode('ascii') for x,_ in inputs]),LIMIT)
        response=self.folder/'fusion-out.json'
        while not response.exists():
            time.sleep(.04)  # leased worker watchdog and parent enforce the job deadline
        result=read_json(response,LIMIT)
        if result.get('error'):
            raise PipelineError(result['error'],'Fusion worker failed. Check the private environment or retry on CPU.')
        for name in ('fusion-in.json','fusion-out.json'):
            (self.folder/name).unlink()
        answer=result.pop('prediction')
        self.environment={k:str(v) for k,v in result.items()}
        self.environment.update(alignment=inputs[0][1]['alignment'],checkpoint='3612',**encoded_means(inputs))
        return RawPrediction(task='optical_sar',answer=answer,evidence_image_ids=[r['image_id'] for _,r in inputs])

    def close(self):
        pass
