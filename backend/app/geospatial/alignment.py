"""Deterministic footprint intersection on a selected reference pixel grid."""
import math
from pathlib import Path
from affine import Affine
from pyproj import CRS

from backend.app.schemas.alignment import AlignmentReport, TargetGrid
from backend.app.schemas.raster import Code, PairStatus
from .pair_validator import validate_pair, _footprint, _clip, _area
from .reprojection import reproject_raster, validate_grid
from .validation import inspect_raster, RasterError


def align_pair(sources, destinations, *, workflow, reference_index=0,
               declarations=None, resampling=('nearest','nearest'), categorical=(False,False),
               limits=None, source_limits=None):
    """Intersection envelope snapped to reference pixels, masked to footprint.

    Inputs retain order for temporal validation, regardless of reference choice.
    Every destination must be new. No source modifications or content matching.
    """
    if len(sources)!=2 or len(destinations)!=2 or len(resampling)!=2 or len(categorical)!=2:
        raise RasterError(Code.PAIR_COUNT,'Exactly two sources, destinations and policies are required.')
    if type(reference_index) is not int or reference_index not in (0,1):
        raise RasterError(Code.INVALID_TARGET,'Reference index must be 0 or 1.')
    if declarations is None:declarations=(None,None)
    if len(declarations)!=2:raise RasterError(Code.PAIR_COUNT,'Exactly two declarations are required.')
    dests=[Path(p).resolve() for p in destinations]
    if dests[0]==dests[1] or any(p.exists() for p in dests):
        raise RasterError(Code.OUTPUT_EXISTS,'Distinct new output paths are required.')
    inspected=[inspect_raster(p,declaration=d,limits=source_limits) for p,d in zip(sources,declarations)]
    compatibility=validate_pair(inspected,workflow=workflow,min_overlap=1e-12)
    if compatibility.status in (PairStatus.INCOMPATIBLE,PairStatus.MISSING):
        issue=compatibility.issues[0]
        raise RasterError(issue.code,issue.message)
    reference=inspected[reference_index].metadata
    other=inspected[1-reference_index].metadata
    try:
        crs=CRS(reference.crs)
        polygon=_clip(_footprint(other,crs),_footprint(reference,crs))
        if _area(polygon)<=0:raise ValueError('No geographic intersection.')
        transform=Affine(*reference.transform)
        pixels=[~transform @ p for p in polygon]
        # Tiny floating errors at exact grid lines must not add extra rows.
        c0=max(0,math.floor(min(p[0] for p in pixels)+1e-8))
        r0=max(0,math.floor(min(p[1] for p in pixels)+1e-8))
        c1=min(reference.width,math.ceil(max(p[0] for p in pixels)-1e-8))
        r1=min(reference.height,math.ceil(max(p[1] for p in pixels)-1e-8))
        if c1<=c0 or r1<=r0:raise ValueError('Intersection has no reference-grid extent.')
        target=TargetGrid(crs=reference.crs,transform=tuple(transform @ Affine.translation(c0,r0))[:6],width=c1-c0,height=r1-r0)
        validate_grid(target,limits)
    except RasterError:raise
    except Exception as exc:raise RasterError(Code.INVALID_TARGET,f'Cannot construct overlap grid: {exc}') from exc
    completed=[]
    try:
        for index in range(2):
            completed.append(reproject_raster(sources[index],dests[index],target,resampling=resampling[index],
                categorical=categorical[index],limits=limits,source_limits=source_limits,
                declaration=declarations[index],clip_polygon=polygon))
        return AlignmentReport(workflow=workflow,reference_index=reference_index,target=target,
            intersection_polygon=polygon,intersection_crs=reference.crs,original_crs_compatible=compatibility.same_crs,
            original_overlap_fraction=compatibility.overlap_fraction,outputs=completed,
            grid_alignment_passed=all(r.grid_alignment_passed for r in completed),
            warnings=['Intersection is a densified planar approximation; boundary pixels use center inclusion.',
                      'Grid matching does not measure image-content co-registration or SAR calibration.'])
    except Exception:
        for report in completed:Path(report.output_path).unlink(missing_ok=True)
        raise
