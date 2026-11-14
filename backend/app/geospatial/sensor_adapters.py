"""Metadata-only adapters for exported rasters and normalized product records.

No SAFE XML parser, name-based sensor guessing, calibration or ISRO assumptions.
"""
from typing import Protocol

from backend.app.schemas.alignment import Evidence, ProductMetadata, SensorMetadata
from backend.app.schemas.raster import Code
from .metadata import parse_date
from .validation import RasterError


class SensorAdapter(Protocol):
    name: str
    def matches(self, identity: str, modality: str | None) -> bool: ...
    def check(self, fields: dict[str, Evidence]) -> list[str]: ...


class Sentinel1Adapter:
    name = 'sentinel_1'
    def matches(self, identity, modality):
        return identity in {'SENTINEL-1','SENTINEL-1A','SENTINEL-1B','SENTINEL-1C','SENTINEL-1D','S1A','S1B','S1C','S1D'}
    def check(self, fields):
        values = fields['polarizations'].value or []
        return ['Unrecognized Sentinel-1 polarization metadata.'] if any(p.upper() not in {'VV','VH','HH','HV'} for p in values) else []


class Sentinel2Adapter:
    name = 'sentinel_2'
    def matches(self, identity, modality):
        return identity in {'SENTINEL-2','SENTINEL-2A','SENTINEL-2B','SENTINEL-2C','S2A','S2B','S2C'}
    def check(self, fields):
        names = fields['bands'].value or []
        known = {f'B{i:02}' for i in range(1,13)} | {'B8A'}
        return ['Band labels are not canonical Sentinel-2 band IDs; explicit mapping is required.'] if any(n and n.upper() not in known for n in names) else []


class GenericAdapter:
    def __init__(self, modality):
        self.modality = modality
        self.name = 'generic_' + modality if modality else 'unknown'
    def matches(self, identity, modality):
        return modality == self.modality or self.modality == 'optical' and modality == 'multispectral'
    def check(self, fields):
        return []


ADAPTERS = (Sentinel1Adapter(), Sentinel2Adapter(), GenericAdapter('sar'), GenericAdapter('optical'))


def adapt_sensor(metadata, product: ProductMetadata | None = None, *, adapters=ADAPTERS):
    """File evidence first; conflicts remain visible, never silently overwrite.

    `product` must come from application-controlled verification, not users
    claiming that their record is trusted. All candidates are retained.
    """
    tags = {k.upper():v for k,v in metadata.tags.items()}
    alternatives = {k:[] for k in ('sensor','platform','product_type','acquisition_date','bands','polarizations','radiometry','pixel_spacing','crs','modality')}
    def add(key, value, source, reference):
        if value is not None and value != [] and value != {}:
            alternatives[key].append(Evidence(value=value, source=source, reference=reference))
    for field, keys in {'sensor':('SENSOR','SENSOR_NAME'), 'platform':('PLATFORM','SPACECRAFT_NAME','SATELLITE'), 'product_type':('PRODUCT_TYPE','PROCESSING_LEVEL')}.items():
        for key in keys:
            if key in tags: add(field,tags[key],'file_metadata',f'tag:{key}')
    for key,value in metadata.acquisition_tags.items():
        add('acquisition_date',value,'file_metadata',f'tag:{key}')
    names = [b.description or b.tags.get('BAND_NAME') or b.tags.get('POLARIZATION') for b in metadata.bands]
    if any(names): add('bands',names,'file_metadata','band descriptions/tags')
    polarizations = [b.tags.get('POLARIZATION') or (n if n and n.upper() in {'VV','VH','HH','HV'} else None) for b,n in zip(metadata.bands,names)]
    if all(polarizations):add('polarizations',polarizations,'file_metadata','band polarization labels')
    radiometry = {k:v for k,v in tags.items() if k in {'RADIOMETRIC_UNIT','CALIBRATION','QUANTIFICATION_VALUE','SCALE_FACTOR','ADD_OFFSET'}}
    for band in metadata.bands:
        if band.unit: radiometry[f'band_{band.index}_unit'] = band.unit
        if band.scale != 1 or band.offset != 0:
            radiometry[f'band_{band.index}_scale'] = str(band.scale)
            radiometry[f'band_{band.index}_offset'] = str(band.offset)
    add('radiometry',radiometry,'file_metadata','radiometric tags/nondefault scales/units')
    if metadata.georeferenced:
        add('pixel_spacing',list(metadata.resolution),'file_metadata','affine vector lengths in CRS units')
    add('crs',metadata.crs,'file_metadata','GDAL CRS WKT')
    add('modality',metadata.raster_modality,'file_metadata','MODALITY tag')
    if product:
        for key in ('sensor','platform','product_type','acquisition_date','bands','polarizations','radiometry'):
            add(key,getattr(product,key),'trusted_product_metadata',product.provenance)
        for key in ('bands','polarizations'):
            values = getattr(product,key)
            if values is not None and (len(values) != metadata.count or any(not v.strip() for v in values)):
                raise RasterError(Code.INVALID_BANDS, f'Product {key} must correspond to the actual raster bands.')
    if metadata.declaration:
        d = metadata.declaration
        for key in ('sensor','acquisition_date','bands','modality'):
            add(key,getattr(d,key),'user_declaration',d.provenance)
    fields = {key: values[0] if values else Evidence() for key,values in alternatives.items()}
    warnings = []
    for key,values in alternatives.items():
        if any(v.value != values[0].value for v in values[1:]):
            warnings.append(f'Conflicting {key} evidence; first observed value retained, review alternatives.')
    date_value = fields['acquisition_date'].value
    if date_value:
        try: parse_date(date_value)
        except ValueError: warnings.append('Acquisition date is not an accepted ISO date/time; raw value preserved.')
    # Prefer platform for exact Sentinel family selection; never filenames/counts.
    identity = str(fields['platform'].value or fields['sensor'].value or '').strip().upper()
    adapter = next((a for a in adapters if a.matches(identity,metadata.modality)), GenericAdapter(None))
    warnings.extend(adapter.check(fields))
    if adapter.name == 'sentinel_1' and metadata.modality not in (None,'sar'):
        warnings.append('Sentinel-1 identity conflicts with raster modality.')
    if adapter.name == 'sentinel_2' and metadata.modality not in (None,'optical','multispectral'):
        warnings.append('Sentinel-2 identity conflicts with raster modality.')
    if fields['sensor'].source == 'unknown':warnings.append('Sensor name is unknown; no sensor name was synthesized.')
    return SensorMetadata(adapter=adapter.name,fields=fields,alternatives=alternatives,warnings=warnings)
