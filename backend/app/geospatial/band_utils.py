from backend.app.schemas.raster import Code, Modality
from .validation import RasterError


def validate_indices(indices, count):
    indices = list(indices)
    if not indices or any(type(i) is not int or not 1 <= i <= count for i in indices) or len(set(indices)) != len(indices):
        raise RasterError(Code.INVALID_BANDS, 'Select unique one-based integer band indices within the raster count.')
    return indices


def select_named_bands(metadata, requested, *, modality=None):
    """No positional RGB assumptions or invented polarization mappings."""
    if modality is not None and metadata.modality != Modality(modality):
        raise RasterError(Code.MODALITY_MISMATCH, 'Band workflow does not match declared raster modality.')
    if not requested:
        raise RasterError(Code.INVALID_BANDS, 'At least one named band is required.')
    available = [(name or '').casefold() for name in metadata.band_names]
    indices = []
    for name in requested:
        if not name or available.count(name.casefold()) != 1:
            raise RasterError(Code.INVALID_BANDS, f'Band {name!r} is absent or ambiguous; supply verified band metadata.')
        indices.append(available.index(name.casefold()) + 1)
    return validate_indices(indices, metadata.count)
