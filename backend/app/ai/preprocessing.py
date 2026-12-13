"""Explicit band/physics contracts and recorded bounded RGB preparation for reviewed LoRAs."""
import math
from dataclasses import dataclass
import numpy as np
from affine import Affine
from pyproj import CRS
from rasterio.windows import Window

from backend.app.schemas.pipeline import InputManifest
from backend.app.schemas.raster import ValidationResult,PairStatus,Limits
from backend.app.geospatial.pair_validator import validate_pair
from backend.app.geospatial.raster_reader import read_window
from backend.app.pipeline.files import PipelineError


def prepare_inputs(card, manifests):
    manifests=[InputManifest.model_validate(m) for m in manifests]
    if len(manifests)!=len(card.inputs):raise PipelineError('INPUT_COUNT','Model requires its declared single/pair layout.')
    if len({m.image_id for m in manifests})!=len(manifests):raise PipelineError('INPUT_COUNT','Pairs require distinct input references.')
    if card.adapter_id=='fusion_v1':
        from .fusion import prepare
        return prepare(manifests)
    if card.adapter_id=='sar_lora_v1':
        from .sar import prepare_sar
        return [prepare_sar(manifests[0])]
    if card.adapter_id=='siamese_unet_cd_v1':
        from .change import prepare_change_inputs
        return prepare_change_inputs(card,manifests)
    if card.adapter_id=='smolvlm_lora_cpu_v1':
        from .optical import recipe_for
        prepared=[recipe_for(m,s.role) for m,s in zip(manifests,card.inputs,strict=True)]
        if len(manifests)==2:
            result=validate_pair([ValidationResult(metadata=m.file_metadata) for m in manifests],workflow='bitemporal')
            if result.status!=PairStatus.COMPATIBLE:
                raise PipelineError('PAIR_INCOMPATIBLE','CDVQA requires verified dates and compatible geospatial grids; unregistered pairs are not silently compared.')
        return prepared
    prepared=[]
    for manifest,spec in zip(manifests,card.inputs,strict=True):
        m=manifest.file_metadata
        if m.modality!=spec.modality:raise PipelineError('MODALITY_MISMATCH','Observed modality does not match the model contract.')
        if (not spec.allow_extra_bands and m.count!=len(spec.bands)) or max(spec.band_indices)>m.count:
            raise PipelineError('CHANNEL_MISMATCH','Raster channel count differs from the explicit model mapping.')
        names=[b.description or b.tags.get('BAND_NAME') or b.tags.get('POLARIZATION') for b in m.bands]
        source='file_metadata'
        if not all(names) and manifest.trusted_application_metadata and manifest.trusted_application_metadata.bands:
            names=manifest.trusted_application_metadata.bands;source='trusted_application_metadata'
        if not all(names) and m.benchmark_id and spec.representation=='rgb':
            names=[b.color for b in m.bands]
        if max(spec.band_indices)>len(names) or [names[i-1] for i in spec.band_indices]!=spec.bands:
            raise PipelineError('BAND_MISMATCH','Observed bands/order do not match the declared channel mapping.')
        if not spec.min_width<=m.width<=spec.max_width or not spec.min_height<=m.height<=spec.max_height or spec.exact_width not in (None,m.width) or spec.exact_height not in (None,m.height):
            raise PipelineError('INPUT_DIMENSIONS','Input dimensions are unsupported; no implicit resize is performed.')
        transform=Affine(*m.transform)
        if not all(math.isfinite(v) for v in (*m.transform,*m.bounds,*m.resolution)) or transform.determinant==0:
            raise PipelineError('INVALID_GEOREFERENCE','Invalid input affine geometry.')
        if m.crs:
            try:CRS(m.crs)
            except Exception as exc:raise PipelineError('INVALID_GEOREFERENCE','Invalid input CRS.') from exc
        if spec.require_crs and not m.georeferenced:raise PipelineError('MISSING_CRS','This model requires actual georeferencing.')
        if spec.source_resolution and any(abs(a-b)>1e-9 for a,b in zip(spec.source_resolution,m.resolution)):
            raise PipelineError('RESOLUTION_MISMATCH','Perform an explicit audited raster operation before inference.')
        tags={k.upper():v for k,v in m.tags.items()}
        product=manifest.trusted_application_metadata
        sensor=tags.get('PLATFORM') or tags.get('SENSOR') or (product.platform or product.sensor if product else None)
        sensor_source='file_metadata' if tags.get('PLATFORM') or tags.get('SENSOR') else ('trusted_application_metadata' if sensor else None)
        if spec.sensor and sensor!=spec.sensor:raise PipelineError('SENSOR_UNVERIFIED','Required sensor identity is missing or different.')
        representation=None
        if spec.representation=='sar':
            representation=tags.get('RADIOMETRIC_UNIT')
            if representation is None and product:representation=product.radiometry.get('RADIOMETRIC_UNIT')
            if representation!=spec.sar_representation:raise PipelineError('SAR_REPRESENTATION','SAR amplitude/power/dB units are missing or incompatible; no calibration is invented.')
            polarizations=[m.bands[i-1].tags.get('POLARIZATION') or names[i-1] for i in spec.band_indices]
            if polarizations!=spec.bands:raise PipelineError('SAR_POLARIZATION','Missing or conflicting SAR polarization metadata.')
        prepared.append({'image_id':manifest.image_id,'sha256':manifest.sha256,'role':spec.role,
            'width':m.width,'height':m.height,'crs':m.crs if m.georeferenced else None,
            'transform':list(m.transform),'resolution':list(m.resolution),'bands':spec.bands,
            'band_indices':spec.band_indices,'band_source':source,'modality':m.modality,
            'acquisition_date':m.acquisition_date,'sensor':sensor,'sensor_source':sensor_source,
            'acquisition_date_source':'file_metadata' if m.acquisition_date else None,'sar_representation':representation,
            'color_space_assumption':spec.color_space,'scaling':spec.scaling.model_dump(mode='json'),
            'nodata_policy':spec.nodata_policy,'resampling_applied':False,'resize_applied':False,
            'observed_processing_tag':tags.get('PROCESSING_OPERATION'),
            'processing_tag_trust':'file observation only; not independently authenticated operation lineage',
            'resolution_notes':spec.resolution_notes,'content_registration_verified':False})
    if len(manifests)==2:
        workflow='bitemporal' if card.inputs[0].role=='before' else 'optical_sar'
        result=validate_pair([ValidationResult(metadata=m.file_metadata) for m in manifests],workflow=workflow)
        if result.status!=PairStatus.COMPATIBLE:raise PipelineError('PAIR_INCOMPATIBLE','Pair requires compatible dates, bands, CRS, overlap and an explicitly aligned grid.')
    return prepared


@dataclass
class PreparedArray:
    values: np.ndarray
    valid_mask: np.ndarray
    recipe: dict


def read_prepared(path, recipe, *, limits=None, registry=None):
    limits=limits or Limits()
    if recipe.get('scaling',{}).get('method') in ('uint8_div255','per_channel_percentile_2_98'):
        from .optical import read_optical
        return read_optical(path,recipe,limits=limits,registry=registry)
    count=len(recipe['band_indices'])
    if recipe['width']*recipe['height']*count*24>limits.max_read_bytes:
        raise PipelineError('PREPROCESSING_BUDGET','Prepared arrays exceed conservative memory budget.')
    chunk=read_window(path,window=Window(0,0,recipe['width'],recipe['height']),bands=recipe['band_indices'],limits=limits,registry=registry)
    if np.iscomplexobj(chunk.data):
        raise PipelineError('COMPLEX_SAMPLES','Complex samples require a reviewed conversion before model preprocessing.')
    valid=chunk.masks!=0
    if not valid.all() and recipe['nodata_policy']=='reject':raise PipelineError('INPUT_NODATA','Model contract rejects masked/nodata pixels.')
    params=recipe['scaling']
    values=chunk.data.astype('float32')
    if params.get('operation')=='cdv1_float32_div255':
        # Match training division exactly, rather than reciprocal multiplication.
        values /= 255
    else:
        for index in range(count):
            values[index]=(values[index]*params['scale'][index]+params['offset'][index]-params['mean'][index])/params['std'][index]
    if not np.isfinite(values[valid]).all():raise PipelineError('PREPROCESSING_VALUES','Nonfinite normalized valid samples.')
    values[~valid]=0
    return PreparedArray(values,valid,recipe)
