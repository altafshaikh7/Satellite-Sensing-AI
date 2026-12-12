"""Reviewed CD-V1 inference and independently verifiable prediction artifacts.

Native 512x512 RGB tiles. No implicit resize, executable artifact code or fallback.
"""
import time
import uuid
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from PIL import Image

from backend.app.pipeline.files import PipelineError, digest
from backend.app.schemas.models import RawPrediction, ChangeOutput

MODEL_ID = 'satquery-cd-v1'
ADAPTER_ID = 'siamese_unet_cd_v1'
SOURCE_SHA256 = 'b6ccae6dc5348cbdae7534ff42019e0a972ec3c8926fd7b4b3b5776e3e70d495'
SAFE_SHA256 = '4e22b55db4782142868c15c3910fb77a1b8dd9fac7aa1005c4fbd117ef415523'
LIMITATIONS = [
    'Binary predicted change is not ground truth or a semantic change label.',
    'Changed percentage is not confidence or accuracy; uncertainty is uncalibrated.',
    'SECOND permissions and external geographic generalization remain unresolved.',
    'Overlapping native 512 tiles use averaged logits. Tile boundaries can affect predictions.',
    'Invalid pixels are zero-filled before inference and excluded from statistics; nearby predictions may be affected.',
]


def validate_card(card):
    if (card.model_id != MODEL_ID or card.adapter_id != ADAPTER_ID or
            card.tasks != ['change_detection'] or card.change_classes != [0, 1] or
            card.runtime.device != 'cpu' or card.preprocessing_version != '1.0.0'):
        raise PipelineError('MODEL_CONTRACT', 'CD-V1 identity, task, device or preprocessing contract differs.')
    if len(card.files) != 2 or {f.path for f in card.files} != {'model.safetensors', 'source_audit.json'}:
        raise PipelineError('MODEL_CONTRACT', 'CD-V1 requires its curated weight and source audit inventory.')
    for spec, role in zip(card.inputs, ['before', 'after'], strict=True):
        if (spec.role != role or spec.modality != 'optical' or spec.representation != 'rgb' or
                spec.max_width != 512 or spec.max_height != 512 or spec.nodata_policy != 'mask'):
            raise PipelineError('MODEL_CONTRACT', 'CD-V1 requires two optical RGB512 inputs with explicit masks.')


def prepare_change_inputs(card, manifests):
    from .optical import rgb_mapping
    from backend.app.geospatial.pair_validator import validate_pair
    from backend.app.schemas.raster import ValidationResult, PairStatus
    validate_card(card)
    import os
    recipes = []
    for manifest, role in zip(manifests, ['before', 'after'], strict=True):
        m = manifest.file_metadata
        if m.modality != 'optical':
            raise PipelineError('MODALITY_MISMATCH', 'CD-V1 accepts declared optical RGB imagery only.')
        if (m.width,m.height)!=(512,512) and os.environ.get('SATQUERY_CD_TILING')!='1':
            raise PipelineError('INPUT_DIMENSIONS','Use native 512 x 512 inputs or enable bounded tiling in the local launcher.')
        if not (512 <= m.width <= 896 and 512 <= m.height <= 896):
            raise PipelineError('INPUT_DIMENSIONS', 'CD-V1 supports aligned crops between 512 and 896 pixels per axis.')
        indices, source = rgb_mapping(m)
        if any(m.bands[i-1].dtype != 'uint8' or m.bands[i-1].scale != 1 or m.bands[i-1].offset != 0 for i in indices):
            raise PipelineError('OPTICAL_DTYPE', 'CD-V1 requires uint8 RGB with identity scale/offset; raw reflectance and percentile transforms are unsupported.')
        recipes.append({'image_id': manifest.image_id, 'sha256': manifest.sha256, 'role': role,
            'width': m.width, 'height': m.height, 'crs': m.crs if m.georeferenced else None,
            'transform': list(m.transform), 'resolution': list(m.resolution),
            'bands': ['red', 'green', 'blue'], 'band_indices': indices, 'band_source': source,
            'modality': m.modality, 'acquisition_date': m.acquisition_date,
            'nodata_policy': 'mask', 'resize_applied': False, 'resampling_applied': False,
            'scaling': {'operation': 'cdv1_float32_div255', 'scale': [1/255]*3, 'offset': [0]*3, 'mean': [0]*3, 'std': [1]*3},
            'tiling': {'tile':512,'stride_limit':384,'edge':'anchor last tile','blend':'mean logits'}, 'warnings': LIMITATIONS})
    checked = validate_pair([ValidationResult(metadata=m.file_metadata) for m in manifests], workflow='bitemporal')
    if checked.status != PairStatus.COMPATIBLE:
        raise PipelineError('PAIR_INCOMPATIBLE', 'CD-V1 requires ordered dates, georeferencing and matching optical grids.')
    return recipes


def mask_statistics(mask):
    if mask.dtype != np.uint8 or mask.ndim != 2 or not np.isin(mask, [0, 1, 255]).all():
        raise PipelineError('INVALID_CHANGE', 'Mask must contain uint8 unchanged=0, changed=1, invalid=255.')
    valid = int(np.count_nonzero(mask != 255))
    if not valid:
        raise PipelineError('INPUT_NODATA', 'No jointly valid RGB pixels are available for analysis.')
    changed = int(np.count_nonzero(mask == 1))
    return {'valid_pixels': valid, 'changed_pixels': changed, 'unchanged_pixels': valid-changed,
            'invalid_pixels': int(mask.size-valid), 'changed_percentage': 100*changed/valid,
            'unchanged_percentage': 100*(valid-changed)/valid, 'threshold': 0.5,
            'width': mask.shape[1], 'height': mask.shape[0], 'physical_area': None}


class CDV1Adapter:
    def load(self, card, directory):
        import json
        import torch
        from safetensors.torch import load_file
        from training.change_model import SatQuerySiameseUNet
        from .registry import inspect_artifacts
        validate_card(card)
        inspect_artifacts(card, directory)
        audit = json.loads((directory/'source_audit.json').read_text())
        weights = next(f for f in card.files if f.path == 'model.safetensors')
        if weights.sha256 != SAFE_SHA256 or audit.get('source_sha256') != SOURCE_SHA256 or audit.get('export_sha256') != weights.sha256 or audit.get('tensor_equality') is not True:
            raise PipelineError('MODEL_INTEGRITY', 'CD-V1 source-to-safe-export identity is not verified.')
        start = time.perf_counter()
        torch.set_num_threads(4)
        state = load_file(str(directory/'model.safetensors'), device='cpu')
        model = SatQuerySiameseUNet()
        expected = model.state_dict()
        if state.keys() != expected.keys() or any(v.shape != expected[k].shape or v.dtype != expected[k].dtype or not torch.isfinite(v).all() for k,v in state.items()):
            raise PipelineError('MODEL_FORMAT', 'CD-V1 tensor keys, shapes, dtypes or finiteness differ.')
        model.load_state_dict(state, strict=True)
        if sum(p.numel() for p in model.parameters()) != 783425:
            raise PipelineError('MODEL_FORMAT', 'CD-V1 architecture parameter count differs.')
        self.model = model.eval()
        self.environment = {'device': 'cpu', 'torch': torch.__version__, 'architecture': 'SatQuerySiameseUNet',
            'parameters': '783425', 'source_weights_sha256': SOURCE_SHA256,
            'load_seconds': str(time.perf_counter()-start), 'precision': 'float32', 'threshold': '0.5'}

    def infer(self, request, inputs):
        import torch
        if request.task != 'change_detection' or len(inputs) != 2:
            raise PipelineError('UNSUPPORTED_TASK', 'CD-V1 requires binary temporal segmentation.')
        if any(a.values.shape != inputs[0].values.shape or a.values.ndim!=3 or a.values.shape[0]!=3 or not all(512<=n<=896 for n in a.values.shape[1:]) or a.valid_mask.shape != a.values.shape for a in inputs):
            raise PipelineError('INPUT_DIMENSIONS', 'Expected two native RGB512 arrays and masks.')
        if any(not np.isfinite(a.values).all() or np.any((a.values < 0) | (a.values > 1)) for a in inputs):
            raise PipelineError('PREPROCESSING_VALUES', 'CD-V1 requires finite RGB values in [0,1].')
        valid = inputs[0].valid_mask.all(0) & inputs[1].valid_mask.all(0)
        if not valid.any():
            raise PipelineError('INPUT_NODATA', 'No jointly valid pixels in the temporal pair.')
        start = time.perf_counter()
        with torch.inference_mode():
            height,width=valid.shape
            total=np.zeros(valid.shape,dtype='float32')
            counts=np.zeros(valid.shape,dtype='uint8')
            for y in sorted({0,height-512}):
                for x in sorted({0,width-512}):
                    region=np.s_[y:y+512,x:x+512]
                    if not valid[region].any():
                        continue
                    tensors=[torch.from_numpy(np.ascontiguousarray(a.values[:,y:y+512,x:x+512])).unsqueeze(0).to(self.environment['device']) for a in inputs]
                    tile=self.model(*tensors)
                    if tile.shape!=(1,1,512,512) or not torch.isfinite(tile).all():
                        raise PipelineError('MODEL_OUTPUT_INVALID','Invalid tile logits.')
                    total[region]+=tile[0,0].cpu().numpy()
                    counts[region]+=1
            if not counts[valid].all():
                raise PipelineError('INVALID_CHANGE','Incomplete tile coverage.')
            logits=torch.from_numpy(total/np.maximum(counts,1))[None,None]
            if not torch.isfinite(logits).all():
                raise PipelineError('MODEL_OUTPUT_INVALID', 'Invalid CD-V1 logits.')
            self.mask = (logits.sigmoid()[0,0].numpy() >= .5).astype('uint8')
        self.mask[~valid] = 255
        self.environment['inference_seconds'] = str(time.perf_counter()-start)
        self.statistics = mask_statistics(self.mask)
        ids = [a.recipe['image_id'] for a in inputs]
        self.mask_id = uuid.uuid4().hex
        return RawPrediction(task='change_detection', evidence_image_ids=ids,
            change=ChangeOutput(before_id=ids[0], after_id=ids[1], mask_artifact_id=self.mask_id, classes=[0,1]))

    def write_artifacts(self, folder, inputs, max_bytes):
        from backend.app.geospatial.validation import inspect_raster
        recipe = inputs[0].recipe
        with rasterio.open(folder/'change-mask.tif', 'w', driver='GTiff', width=recipe['width'], height=recipe['height'],
                count=1, dtype='uint8', nodata=255, crs=recipe['crs'], transform=Affine(*recipe['transform']), compress='deflate') as dst:
            dst.write(self.mask, 1)
            dst.set_band_description(1, 'predicted_binary_change')
            dst.update_tags(CLASSES='0=predicted unchanged;1=predicted change;255=invalid', MODEL_ID=MODEL_ID, THRESHOLD='0.5')
        palette = np.zeros((*self.mask.shape,4), dtype='uint8')
        palette[self.mask==0] = [0,0,0,255]
        palette[self.mask==1] = [255,80,0,255]
        Image.fromarray(palette).save(folder/'change-mask.png')
        rgb = np.round(inputs[1].values.transpose(1,2,0)*255).astype('uint8')
        overlay = np.dstack([rgb, np.where(self.mask==255,0,255).astype('uint8')])
        overlay[self.mask==1,:3] = np.round(.5*rgb[self.mask==1]+.5*np.array([255,80,0])).astype('uint8')
        Image.fromarray(overlay).save(folder/'change-overlay.png')
        outputs=[]
        for name in ('change-mask.tif', 'change-mask.png', 'change-overlay.png'):
            path=folder/name
            sha,size=digest(path,max_bytes)
            metadata=inspect_raster(path).metadata.model_dump(mode='json') if name.endswith('.tif') else None
            outputs.append({'name':name,'sha256':sha,'file_bytes':size,'metadata':metadata})
        masks,stats=verify_change_artifacts(folder,self.mask_id,recipe,max_bytes)
        if stats != self.statistics:
            raise PipelineError('OUTPUT_INTEGRITY', 'Exported mask statistics differ from inference.')
        return outputs,masks,{'operation':'infer','statistics':stats,'inference_seconds':float(self.environment['inference_seconds']),
            'resolution':recipe['resolution'],'model_id':MODEL_ID,'limitations':LIMITATIONS,'semantic_accuracy_verified':False}

    def close(self):
        self.model = None


def verify_change_artifacts(folder, mask_id, recipe, max_bytes):
    """Reopen actual outputs in worker and parent before signing/publishing."""
    path=Path(folder)/'change-mask.tif'
    sha,_=digest(path,max_bytes)
    with rasterio.open(path) as src:
        if src.count!=1 or src.dtypes!=('uint8',) or src.nodata!=255 or src.width!=recipe['width'] or src.height!=recipe['height'] or src.crs!=rasterio.crs.CRS.from_user_input(recipe['crs']) or list(src.transform)[:6]!=recipe['transform'][:6]:
            raise PipelineError('INVALID_CHANGE','Prediction mask grid or class encoding differs.')
        mask=src.read(1)
    stats=mask_statistics(mask)
    for name in ('change-mask.png','change-overlay.png'):
        digest(Path(folder)/name,max_bytes)
        with Image.open(Path(folder)/name) as image:
            image.load()
            if image.size!=(recipe['width'],recipe['height']) or image.mode!='RGBA':
                raise PipelineError('OUTPUT_VALIDATION','Invalid prediction display image.')
            rgba=np.array(image)
            if not np.array_equal(rgba[...,3],np.where(mask==255,0,255)):
                raise PipelineError('OUTPUT_VALIDATION','Display invalid-region transparency differs.')
            if name=='change-mask.png':
                expected=np.zeros_like(rgba);expected[mask==0]=[0,0,0,255];expected[mask==1]=[255,80,0,255]
                if not np.array_equal(rgba,expected):raise PipelineError('OUTPUT_VALIDATION','PNG prediction differs from raster classes.')
    return {mask_id:{'width':recipe['width'],'height':recipe['height'],'crs':recipe['crs'],
        'transform':recipe['transform'],'sha256':sha,'observed_classes':np.unique(mask[mask!=255]).tolist()}},stats
