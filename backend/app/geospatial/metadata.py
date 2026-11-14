"""Extract observations without inferring sensors from pixel values."""
from datetime import date, datetime, timezone
import math

from backend.app.schemas.raster import BandMetadata, Code, Issue, Modality, RasterMetadata


def parse_date(value):
    """Date-only values mean a calendar day; timestamps must carry a timezone."""
    if len(value) == 10:
        return datetime.combine(date.fromisoformat(value), datetime.min.time(), timezone.utc), 'day'
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Timestamp requires an explicit timezone; date-only ISO values are allowed.')
    return parsed.astimezone(timezone.utc), 'instant'


def extract_metadata(src, path, declaration=None, benchmark_id=None):
    tags = src.tags()
    upper = {k.upper(): v for k, v in tags.items()}
    issues = []
    raw_modality = upper.get('MODALITY')
    raster_modality = None
    if raw_modality:
        try:
            raster_modality = Modality(raw_modality.strip().lower())
        except ValueError:
            issues.append(Issue(code=Code.INVALID_METADATA, message='Unrecognized MODALITY tag.', severity='warning'))
    user_modality = declaration.modality if declaration else None
    if raster_modality and user_modality and raster_modality != user_modality:
        issues.append(Issue(code=Code.METADATA_CONFLICT, message='Declared modality conflicts with raster MODALITY tag.'))
    names = [src.descriptions[i-1] or src.tags(i).get('BAND_NAME') or src.tags(i).get('POLARIZATION') for i in src.indexes]
    source = 'raster'
    if declaration and declaration.bands:
        if len(declaration.bands) != src.count or any(not n.strip() for n in declaration.bands):
            issues.append(Issue(code=Code.INVALID_BANDS, message='Declared band names must match band count and be nonempty.'))
        elif any(a and a.casefold() != b.casefold() for a, b in zip(names, declaration.bands)):
            issues.append(Issue(code=Code.METADATA_CONFLICT, message='Declared bands conflict with embedded band names.'))
        else:
            names = declaration.bands
            source = 'user_declaration'
    date_tags = {k: v for k, v in upper.items() if k in ('ACQUISITION_DATE', 'ACQUISITION_DATETIME', 'SENSING_TIME', 'DATE_ACQUIRED')}
    selected_date = date_source = None
    parsed_dates = []
    for k, v in date_tags.items():
        try:
            parsed_dates.append((parse_date(v), k, v))
        except (ValueError, TypeError):
            issues.append(Issue(code=Code.INVALID_DATE, message=f'Cannot interpret acquisition tag {k}.', severity='warning'))
    if parsed_dates:
        selected_date, date_source = parsed_dates[0][2], 'raster_tag:' + parsed_dates[0][1]
        if any(p[0] != parsed_dates[0][0] for p in parsed_dates):
            issues.append(Issue(code=Code.METADATA_CONFLICT, message='Acquisition tags disagree.'))
    if declaration and declaration.acquisition_date:
        try:
            parsed_user = parse_date(declaration.acquisition_date)
            if selected_date and parsed_user != parse_date(selected_date):
                issues.append(Issue(code=Code.METADATA_CONFLICT, message='User acquisition date conflicts with raster date.'))
            elif not selected_date and declaration.date_verified:
                selected_date, date_source = declaration.acquisition_date, 'verified_user_declaration:' + declaration.provenance
        except (ValueError, TypeError):
            issues.append(Issue(code=Code.INVALID_DATE, message='Invalid user acquisition date.'))
    # Identity may be a legitimate transform, but cannot prove embedded georeferencing.
    georef = src.crs is not None and not src.transform.is_identity
    def safe_number(v):
        return str(v) if v is not None and not math.isfinite(v) else v
    bands = [BandMetadata(index=i, description=src.descriptions[i-1], dtype=src.dtypes[i-1],
                          nodata=safe_number(src.nodatavals[i-1]), tags=src.tags(i),
                          scale=src.scales[i-1], offset=src.offsets[i-1], unit=src.units[i-1],
                          color=src.colorinterp[i-1].name, mask_flags=[f.name for f in src.mask_flag_enums[i-1]]) for i in src.indexes]
    return RasterMetadata(filename=path.name, driver=src.driver, file_bytes=path.stat().st_size,
        width=src.width, height=src.height, count=src.count, crs=src.crs.to_wkt() if src.crs else None,
        epsg=src.crs.to_epsg() if src.crs else None, bounds=tuple(src.bounds),
        transform=tuple(src.transform)[:6], resolution=src.res, georeferenced=georef,
        bands=bands, tags=tags, sensor_tags={k:v for k,v in upper.items() if k in ('SENSOR', 'SENSOR_NAME', 'PLATFORM', 'SATELLITE')},
        acquisition_tags=date_tags, raster_modality=raster_modality, declaration=declaration,
        modality=raster_modality or user_modality,
        modality_source='raster_tag' if raster_modality else ('user_declaration' if user_modality else None),
        band_names=names, band_names_source=source, acquisition_date=selected_date, date_source=date_source,
        benchmark_id=benchmark_id), issues
