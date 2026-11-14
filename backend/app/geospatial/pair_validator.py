"""Conservative metadata compatibility, not image registration."""
import math

from affine import Affine
from pyproj import CRS, Transformer
from pyproj.exceptions import ProjError

from backend.app.schemas.raster import Code, Issue, Modality, PairResult, PairStatus
from .metadata import parse_date


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def _area(poly):
    if len(poly) < 3:
        return 0.0
    return abs(sum(_cross(poly[0], poly[i], poly[i+1]) for i in range(1, len(poly)-1))) / 2


def _footprint(m, target_crs):
    t = Affine(*m.transform)
    corners = [(0,0), (m.width,0), (m.width,m.height), (0,m.height)]
    points = []
    for a, b in zip(corners, corners[1:] + corners[:1]):
        for i in range(16):
            f = i / 16
            points.append(t @ (a[0]+f*(b[0]-a[0]), a[1]+f*(b[1]-a[1])))
    if CRS(m.crs) != target_crs:
        transform = Transformer.from_crs(m.crs, target_crs, always_xy=True, allow_ballpark=False)
        points = [transform.transform(*p, errcheck=True) for p in points]
    if not all(math.isfinite(v) for p in points for v in p):
        raise ValueError('Nonfinite footprint.')
    # Rectangular footprint orientation in raster space is often clockwise.
    signed = sum(_cross(points[0], points[i], points[i+1]) for i in range(1, len(points)-1))
    if signed < 0:
        points.reverse()
    return points


def _clip(subject, boundary):
    """Convex boundary clipping; the reference raster footprint is affine/convex."""
    for a,b in zip(boundary, boundary[1:]+boundary[:1]):
        previous = subject[-1] if subject else None
        output = []
        for current in subject:
            d0, d1 = _cross(a,b,previous), _cross(a,b,current)
            if (d0 >= 0) != (d1 >= 0):
                f = d0/(d0-d1)
                output.append((previous[0]+f*(current[0]-previous[0]), previous[1]+f*(current[1]-previous[1])))
            if d1 >= 0:
                output.append(current)
            previous = current
        subject = output
    return subject


def validate_pair(images, *, workflow, min_overlap=0.9, grid_tolerance=1e-6):
    """images: two inspect_raster results; temporal ordering is input ordering.

    min_overlap is intersection / larger footprint area. Default is a policy,
    not an empirically established sensor tolerance. grid_tolerance is pixels.
    """
    if workflow not in ('optical_sar', 'bitemporal'):
        raise ValueError('workflow must be optical_sar or bitemporal')
    if not 0 < min_overlap <= 1 or not math.isfinite(grid_tolerance) or not 0 <= grid_tolerance < 0.5:
        raise ValueError('Invalid pair policy.')
    if len(images) != 2:
        return PairResult(status=PairStatus.INCOMPATIBLE, issues=[Issue(code=Code.PAIR_COUNT, message='Exactly two images are required.')])
    if any(not image.valid for image in images):
        return PairResult(status=PairStatus.INCOMPATIBLE, issues=[i for image in images for i in image.issues if i.severity == 'error'])
    a,b = [image.metadata for image in images]
    missing = []
    for m in (a,b):
        if not m.crs:
            missing.append(Issue(code=Code.MISSING_CRS, message=f'{m.filename}: CRS is required.'))
        elif not m.georeferenced:
            missing.append(Issue(code=Code.MISSING_GEOREFERENCE, message=f'{m.filename}: affine georeference is required.'))
        if not m.modality:
            missing.append(Issue(code=Code.MISSING_MODALITY, message=f'{m.filename}: modality is required.'))
        if not all(m.band_names):
            missing.append(Issue(code=Code.MISSING_BANDS, message=f'{m.filename}: band identities/polarizations are required.'))
    if workflow == 'bitemporal' and any(not m.acquisition_date for m in (a,b)):
        missing.append(Issue(code=Code.MISSING_DATE, message='Both dates must be embedded or explicitly verified declarations with provenance.'))
    if missing:
        return PairResult(status=PairStatus.MISSING, issues=missing)
    if any(len({n.casefold() for n in m.band_names}) != m.count for m in (a,b)):
        return PairResult(status=PairStatus.INCOMPATIBLE, issues=[Issue(code=Code.INVALID_BANDS, message='Ambiguous duplicate band identities; explicit unique mapping is required.')])
    modalities = {a.modality, b.modality}
    optical = {Modality.OPTICAL, Modality.MULTISPECTRAL}
    if workflow == 'optical_sar':
        if Modality.SAR not in modalities or not modalities & optical:
            return PairResult(status=PairStatus.INCOMPATIBLE, issues=[Issue(code=Code.MODALITY_MISMATCH, message='Need one optical/multispectral and one SAR raster.')])
    else:
        if a.modality != b.modality or [n.casefold() for n in a.band_names] != [n.casefold() for n in b.band_names]:
            return PairResult(status=PairStatus.INCOMPATIBLE, issues=[Issue(code=Code.INVALID_BANDS, message='Temporal modality and ordered band identities must match.')])
        try:
            da, pa = parse_date(a.acquisition_date)
            db, pb = parse_date(b.acquisition_date)
            if pa != pb:
                return PairResult(status=PairStatus.MISSING, issues=[Issue(code=Code.INVALID_DATE, message='Date precision differs; provide consistent date or timezone-aware timestamp precision.')])
            if da >= db:
                return PairResult(status=PairStatus.INCOMPATIBLE, issues=[Issue(code=Code.DATE_ORDER, message='First acquisition must strictly precede second acquisition.')])
        except ValueError:
            return PairResult(status=PairStatus.MISSING, issues=[Issue(code=Code.INVALID_DATE, message='Unparseable acquisition date.')])
    try:
        crs = CRS(a.crs)
        same = crs == CRS(b.crs)
        # Geographic antimeridian handling needs a dedicated geometry policy.
        if crs.is_geographic and (a.bounds[2]-a.bounds[0] > 180 or a.bounds[0] < -180 or a.bounds[2] > 180):
            raise ValueError('Antimeridian/wrapped footprints are not supported.')
        poly_a, poly_b = _footprint(a, crs), _footprint(b, crs)
        if crs.is_geographic and max(p[0] for p in poly_b)-min(p[0] for p in poly_b) > 180:
            raise ValueError('Wrapped footprint.')
        # The clipping boundary is the convex affine footprint of A. The
        # transformed subject B may have curved/locally concave edges.
        denominator = max(_area(poly_a), _area(poly_b))
        if denominator <= 0:
            raise ValueError('Degenerate footprint.')
        overlap = min(1.0, _area(_clip(poly_b, poly_a)) / denominator)
        # Compare grids in first-raster pixel units; matching CRS is insufficient.
        relation = ~Affine(*a.transform) @ Affine(*b.transform)
        grid = same and all(abs(x-y) <= grid_tolerance for x,y in zip(tuple(relation)[:6], (1,0,0,0,1,0)))
        exact_extent = a.width == b.width and a.height == b.height
        details = dict(overlap_fraction=overlap, overlap_method='densified_planar_footprint_intersection_in_first_crs', same_crs=same, grid_aligned=grid)
        if overlap <= 0:
            return PairResult(status=PairStatus.INCOMPATIBLE, issues=[Issue(code=Code.NO_OVERLAP, message='Spatial footprints do not overlap.')], **details)
        if overlap < min_overlap:
            return PairResult(status=PairStatus.INCOMPATIBLE, issues=[Issue(code=Code.INSUFFICIENT_OVERLAP, message='Coverage is below the configured minimum.')], **details)
        if not same:
            return PairResult(status=PairStatus.PREPROCESSING, issues=[Issue(code=Code.REPROJECTION_REQUIRED, message='Reproject, align and revalidate before joint/change analysis.')], **details)
        if not grid or not exact_extent:
            return PairResult(status=PairStatus.PREPROCESSING, issues=[Issue(code=Code.ALIGNMENT_REQUIRED, message='Resolution, affine grid or extent differs; explicit alignment/cropping is required.')], **details)
        return PairResult(status=PairStatus.COMPATIBLE, **details)
    except (ValueError, ProjError, ZeroDivisionError) as exc:
        return PairResult(status=PairStatus.MISSING, issues=[Issue(code=Code.UNSUPPORTED_FOOTPRINT, message=str(exc))])
