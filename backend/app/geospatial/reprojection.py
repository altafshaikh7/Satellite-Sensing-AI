"""Bounded GDAL warps with explicit destination grids and measured masks."""
import math
from pathlib import Path
import shutil
from contextlib import contextmanager
from tempfile import TemporaryDirectory

import numpy as np
from affine import Affine
from pyproj import CRS, Transformer
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window
import rasterio

from backend.app.schemas.alignment import TargetGrid, WarpLimits, WarpReport
from backend.app.schemas.raster import Code
from .validation import RasterError, inspect_raster, open_checked


def validate_grid(grid, limits=None):
    limits = limits or WarpLimits()
    try:
        crs = CRS.from_user_input(grid.crs)
        if not (crs.is_projected or crs.is_geographic) or len(crs.axis_info) != 2:
            raise ValueError('A two-dimensional projected or geographic CRS is required.')
        t = Affine(*grid.transform)
        if not all(math.isfinite(v) for v in grid.transform) or abs(t.determinant) < 1e-20:
            raise ValueError('Target transform is nonfinite or singular.')
        corners = [t @ p for p in [(0,0),(grid.width,0),(grid.width,grid.height),(0,grid.height)]]
        if not all(math.isfinite(v) for p in corners for v in p):raise ValueError('Nonfinite output extent.')
        if crs.is_geographic and any(not -180 <= x <= 180 or not -90 <= y <= 90 for x,y in corners):
            raise ValueError('Geographic output is outside unwrapped longitude/latitude range.')
        if max(grid.width,grid.height) > limits.max_dimension or grid.width*grid.height > limits.max_pixels:
            raise RasterError(Code.RESOURCE_LIMIT, 'Target dimensions or pixels exceed output policy.')
        return crs,t
    except RasterError:raise
    except Exception as exc:raise RasterError(Code.INVALID_TARGET, f'Invalid target grid: {exc}') from exc


def grid_from_bounds(crs, bounds, resolution, *, limits=None):
    """North-up grid, left/top anchored, expands right/bottom by <1 pixel."""
    try:
        left,bottom,right,top = bounds
        rx,ry = resolution
        if not all(math.isfinite(v) for v in (*bounds,rx,ry)) or left >= right or bottom >= top or min(rx,ry) <= 0:
            raise ValueError('Ordered finite bounds and positive resolutions are required.')
        grid = TargetGrid(crs=crs,transform=(rx,0,left,0,-ry,top),width=math.ceil((right-left)/rx),height=math.ceil((top-bottom)/ry))
    except Exception as exc:raise RasterError(Code.INVALID_TARGET,str(exc)) from exc
    validate_grid(grid,limits)
    return grid


def _windows(grid, tile):
    for row in range(0,grid.height,tile):
        for col in range(0,grid.width,tile):
            yield Window(col,row,min(tile,grid.width-col),min(tile,grid.height-row))


def _estimate_bytes(grid, count, itemsize, limits):
    # GeoTIFF edge tiles occupy whole blocks. Extra mask and TIFF overhead reserve.
    tile = math.ceil(limits.tile_size/16)*16
    pixels = math.ceil(grid.width/tile)*math.ceil(grid.height/tile)*tile*tile
    estimated = pixels*(count*itemsize+1)*2 + 1024**2
    if estimated > limits.max_output_bytes:
        raise RasterError(Code.RESOURCE_LIMIT,'Conservative output disk budget exceeded.')
    if tile*tile*(count*itemsize+count+2) > limits.max_tile_bytes:
        raise RasterError(Code.RESOURCE_LIMIT,'Output tile memory budget exceeded.')
    return estimated,tile


@contextmanager
def _validity_source(src, directory, tile):
    """Disk-backed joint source mask; categorical nearest-neighbour warp only."""
    with TemporaryDirectory(prefix='.satquery-mask-',dir=directory) as staging:
        path=Path(staging)/'validity.tif'
        source_grid=TargetGrid(crs=src.crs.to_wkt(),transform=tuple(src.transform)[:6],width=src.width,height=src.height)
        with rasterio.open(path,'w',driver='GTiff',width=src.width,height=src.height,count=1,
            dtype='uint8',nodata=0,crs=src.crs,transform=src.transform,tiled=True,blockxsize=tile,blockysize=tile) as writer:
            for window in _windows(source_grid,tile):
                valid=np.all(src.read_masks(window=window)!=0,axis=0)
                writer.write(valid.astype('uint8'),1,window=window)
        with rasterio.open(path) as mask:
            yield mask


def reproject_raster(source, destination, grid: TargetGrid, *, resampling='nearest',
                     categorical=False, limits=None, source_limits=None, declaration=None,
                     clip_polygon=None):
    """Write a new GeoTIFF; never overwrite. Output masks are conservative AND
    across bands. `clip_polygon`, if supplied, is in target CRS (internal use).
    """
    limits = limits or WarpLimits()
    target_crs,transform = validate_grid(grid,limits)
    if resampling not in ('nearest','bilinear','cubic') or categorical and resampling != 'nearest':
        raise RasterError(Code.INVALID_TARGET,'Categorical rasters require nearest; continuous supports nearest/bilinear/cubic.')
    inspection = inspect_raster(source,declaration=declaration,limits=source_limits,require_crs=True)
    if not inspection.valid:
        raise RasterError(inspection.issues[0].code, '; '.join(i.message for i in inspection.issues))
    m = inspection.metadata
    destination = Path(destination).resolve()
    if destination.exists():raise RasterError(Code.OUTPUT_EXISTS,'Output already exists; choose a new path.')
    if destination.suffix.lower() not in ('.tif','.tiff') or not destination.parent.is_dir():
        raise RasterError(Code.INVALID_TARGET,'Destination must be a TIFF in an existing directory.')
    # Preflight coordinate operation before output creation; force XY axis order.
    try:
        operation = Transformer.from_crs(target_crs,m.crs,always_xy=True,allow_ballpark=False)
        for x,y in [transform @ (0,0),transform @ (grid.width,grid.height),transform @ (grid.width/2,grid.height/2)]:
            operation.transform(x,y,errcheck=True)
    except Exception as exc:raise RasterError(Code.INVALID_TARGET,f'Coordinate operation unavailable: {exc}') from exc
    input_dtype = np.dtype(m.bands[0].dtype)
    if input_dtype.kind not in 'uif' or input_dtype.itemsize > 8 or input_dtype.kind in 'ui' and input_dtype.itemsize > 4:
        raise RasterError(Code.INVALID_METADATA,'Warp supports real floats and integers up to 32 bits; complex/64-bit integer products need a dedicated policy.')
    dtype = input_dtype.name if resampling == 'nearest' or input_dtype.kind == 'f' else 'float64'
    estimated,tile = _estimate_bytes(grid,m.count,np.dtype(dtype).itemsize,limits)
    mask_bytes=math.ceil(m.width/tile)*math.ceil(m.height/tile)*tile*tile + 1024**2
    if estimated+mask_bytes > limits.max_output_bytes:
        raise RasterError(Code.RESOURCE_LIMIT,'Output plus temporary validity raster exceeds disk budget.')
    if shutil.disk_usage(destination.parent).free < estimated + mask_bytes + limits.min_free_disk_bytes:
        raise RasterError(Code.RESOURCE_LIMIT,'Insufficient free disk including configured reserve.')
    nodata = m.bands[0].nodata
    if isinstance(nodata,str):nodata = float(nodata)
    if any(str(b.nodata) != str(m.bands[0].nodata) for b in m.bands):
        raise RasterError(Code.INVALID_METADATA,'Different per-band nodata values need an explicit output policy.')
    same_crs = CRS(m.crs) == target_crs
    relative = ~Affine(*m.transform) @ transform
    resampled = not same_crs or any(abs(x-y)>1e-9 for x,y in zip((relative.a,relative.b,relative.d,relative.e),(1,0,0,1))) or abs(relative.c-round(relative.c))>1e-9 or abs(relative.f-round(relative.f))>1e-9
    warnings = ['Content registration not evaluated; no radiometric calibration performed.',
                'Common output mask is the conservative intersection of band validity.']
    if resampling != 'nearest' and m.modality == 'sar':
        warnings.append('SAR interpolation is numeric only; suitability for linear/dB/product units is not established.')
    owned = False
    try:
        with open_checked(source,source_limits) as (src,_,__):
            # Alpha makes outside-coverage invalid even when source nodata is absent.
            # Existing source alpha is used as-is; do not add a second alpha band.
            has_alpha = any(c.name == 'alpha' for c in src.colorinterp)
            with _validity_source(src,destination.parent,tile) as mask_src, WarpedVRT(
                           mask_src,crs=target_crs.to_wkt(),transform=transform,width=grid.width,height=grid.height,
                           resampling=Resampling.nearest,nodata=0,warp_mem_limit=limits.warp_memory_mb,tolerance=0.001) as mask_vrt, WarpedVRT(src,crs=target_crs.to_wkt(),transform=transform,width=grid.width,height=grid.height,
                           dtype=dtype, resampling=Resampling[resampling], add_alpha=not has_alpha,
                           warp_mem_limit=limits.warp_memory_mb, tolerance=0.001,
                           INIT_DEST='0',UNIFIED_SRC_NODATA='NO') as vrt:
                destination.open('xb').close(); owned = True
                with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True,GDAL_CACHEMAX=32*1024**2), rasterio.open(
                    destination,'w',driver='GTiff',width=grid.width,height=grid.height,count=src.count,
                    dtype=dtype,crs=target_crs.to_wkt(),transform=transform,nodata=nodata,
                    tiled=True,blockxsize=tile,blockysize=tile,BIGTIFF='IF_SAFER') as dst:
                    # Preserve observations in a separate domain; whitelist active tags.
                    dst.update_tags(ns='SOURCE_METADATA',**src.tags())
                    active = {k:v for k,v in src.tags().items() if k.upper() in {'MODALITY','SENSOR','SENSOR_NAME','PLATFORM','SPACECRAFT_NAME','SATELLITE','PRODUCT_TYPE','PROCESSING_LEVEL','ACQUISITION_DATE','ACQUISITION_DATETIME','SENSING_TIME','DATE_ACQUIRED'}}
                    dst.update_tags(**active,PROCESSING_OPERATION='grid_reprojection',CONTENT_REGISTRATION='not_evaluated')
                    dst.scales, dst.offsets = src.scales,src.offsets
                    for i in src.indexes:
                        if src.descriptions[i-1]:dst.set_band_description(i,src.descriptions[i-1])
                        if src.units[i-1]:dst.set_band_unit(i,src.units[i-1])
                        dst.update_tags(i,**src.tags(i))
                    for window in _windows(grid,tile):
                        samples = vrt.read(src.indexes,window=window)
                        valid = mask_vrt.read(1,window=window) != 0
                        if clip_polygon:
                            valid &= geometry_mask([{'type':'Polygon','coordinates':[clip_polygon+[clip_polygon[0]]]}],
                                out_shape=valid.shape,transform=dst.window_transform(window),invert=True)
                        samples[:,~valid] = nodata if nodata is not None else 0
                        dst.write(samples,window=window)
                        dst.write_mask(valid.astype('uint8')*255,window=window)
                # Read back the actual output; quality numbers are measured.
                invalid = [0]*m.count
                common = 0
                with rasterio.open(destination) as out:
                    aligned = out.crs == rasterio.crs.CRS.from_wkt(target_crs.to_wkt()) and out.transform == transform and (out.width,out.height,out.count)==(grid.width,grid.height,m.count)
                    if not aligned:raise RasterError(Code.REPROJECTION_FAILED,'Output grid verification failed.')
                    for window in _windows(grid,tile):
                        mask = out.read_masks(window=window)
                        for i in range(m.count):invalid[i] += int(np.count_nonzero(mask[i] == 0))
                        common += int(np.count_nonzero(np.any(mask == 0,axis=0)))
                    bounds,resolution=tuple(out.bounds),out.res
                return WarpReport(source=m,output_path=str(destination),target=grid,destination_bounds=bounds,target_resolution=resolution,
                    output_dtype=dtype,output_nodata=m.bands[0].nodata,resampling=resampling,
                    reprojection_occurred=not same_crs,resampling_occurred=resampled,grid_alignment_passed=aligned,
                    invalid_pixels_per_band=invalid,nodata_fraction_per_band=[n/(grid.width*grid.height) for n in invalid],
                    invalid_pixels_common_mask=common,warnings=warnings)
    except Exception as exc:
        if owned:destination.unlink(missing_ok=True)
        if isinstance(exc,RasterError):raise
        raise RasterError(Code.REPROJECTION_FAILED,f'GDAL warp failed: {exc}') from exc
