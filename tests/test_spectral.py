"""Synthetic controls for calibrated raster math, routing and signed downloads."""
import base64

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from backend.app.geospatial.indices import compute, spectral
from backend.app.pipeline.files import PipelineError
from backend.app.service import classify, spectral_threshold
from test_application import application, upload


def image(tmp_path, date='2024-01-01', platform='Sentinel-2B', scale=.0001, x=500000):
    path = tmp_path / f'{date}.tif'
    bands = dict(B08=6000, B02=1000, B03=3000, B04=2000, B05=4000, B11=1000, B12=2000, SCL=4)
    if platform.startswith('Landsat'):
        bands = dict(SR_B5=6000, SR_B4=2000, SR_B6=1000, SR_B7=2000, QA_PIXEL=64)
    with rasterio.open(path, 'w', driver='GTiff', count=len(bands), dtype='uint16',
                       crs='EPSG:32643', transform=from_origin(x, 2000000, 20, 20),
                       height=2, width=3, nodata=65535) as ds:
        ds.update_tags(MODALITY='multispectral', PLATFORM=platform, ACQUISITION_DATE=date,
                       RADIOMETRIC_UNIT='surface_reflectance', CALIBRATION_REFERENCE='fixture',
                       RESAMPLING='aligned test grid')
        ds.scales = [scale]*(len(bands)-1)+[1]
        for i, (label, value) in enumerate(bands.items(), 1):
            data = np.full((2, 3), value, 'uint16')
            data[0, 0] = 65535
            if label in ('QA_PIXEL', 'SCL'):
                data[0, 1] = 8
            ds.write(data, i)
            ds.set_band_description(i, label)
    return path


def run(paths, kind):
    from backend.app.schemas.raster import Limits
    return spectral(paths, Limits(), {}, kind)


@pytest.mark.parametrize('op,value', [
    ('ndvi', .5), ('ndwi', -1/3), ('mndwi', .5), ('ndbi', -5/7),
    ('savi', .6/1.3), ('evi', 1/2.05), ('nbr', .5), ('ndre', .2),
    ('true_color', [.2, .3, .1]), ('false_color', [.6, .2, .3]),
])
def test_surface_controls(tmp_path, op, value):
    r = run([image(tmp_path)], op)
    assert r['mean'] == pytest.approx(value)
    assert r['valid_pixels'] == 4 and r['excluded_pixels'] == 2
    assert sum(r['histogram_counts'][0]) == 4
    assert base64.b64decode(r['png_base64']).startswith(b'\x89PNG')


def test_landsat_oli_mapping_and_cloud_bit(tmp_path):
    p = image(tmp_path, platform='Landsat-9')
    assert run([p], 'ndbi')['mean'] == pytest.approx(-5/7)
    assert run([p], 'ndvi')['valid_pixels'] == 4
    with pytest.raises(PipelineError):
        run([p], 'ndre')


def test_spectral_gates(tmp_path):
    assert np.isnan(compute('ndvi', np.zeros((2, 1)))[0])
    for kw in [dict(scale=1), dict(platform='unknown')]:
        with pytest.raises(PipelineError):
            run([image(tmp_path, **kw)], 'evi')
    a, b = image(tmp_path), image(tmp_path, '2024-01-02')
    assert run([a,b], 'delta_ndvi')['mean'] == pytest.approx(0)
    for pair in [[b,a], [a,a], [a,image(tmp_path, '2024-01-03', x=500020)]]:
        with pytest.raises(PipelineError):
            run(pair, 'delta_ndvi')


@pytest.mark.parametrize('query,op', [
    ('Where is dense vegetation visible?', 'ndvi'), ('What is the NDVI distribution?', 'ndvi'),
    ('Which regions have higher vegetation-index values?', 'ndvi'),
    ('Identify likely water-covered regions using available spectral evidence.', 'ndwi'),
    ('Generate a false-color composite.', 'false_color'),
    ('Compare vegetation conditions between two compatible dates.', 'delta_ndvi'),
    ('Calculate percentage of valid pixels exceeding 0.2 for NBR.', 'nbr'),
    ('Generate an NDBI map.', 'ndbi'),
])
def test_spectral_query(query, op):
    assert classify(query) == ([op], None)


def test_threshold_and_ambiguity():
    assert spectral_threshold('NDVI above 0.25.') == .25
    for q in ['NDVI above 0.5%', 'NDVI below 0.5', 'NDVI above 0.4 or 0.6']:
        with pytest.raises(PipelineError):
            spectral_threshold(q)
    assert classify('ndvi and nbr')[1] == 'AMBIGUOUS_QUERY'
    assert classify('calculate hectares using NDVI')[1] == 'UNSUPPORTED_QUERY'


def test_signed_download(application, tmp_path):
    app, client, headers = application
    identity = upload(client, headers[0], image(tmp_path).read_bytes())
    service = app.state.service_for('alice')
    plan = service.plan(dict(question='Percentage of NDVI above 0.4?', image_ids=[identity]))
    aid = service.submit(plan['plan_id'])['analysis_id']
    result = service.run(aid)['steps'][0]['result']
    assert result['validation']['above_percent'] == 100
    assert result['validation']['background_png']
    url = f'/api/analyses/{aid}/artifacts/0/0'
    assert client.get(url, headers=headers[1]).status_code == 404
    with rasterio.MemoryFile(client.get(url, headers=headers[0]).content) as f, f.open() as ds:
        assert ds.crs.to_epsg() == 32643 and ds.read(1, masked=True).count() == 4
        assert ds.read(1, masked=True).mean() == pytest.approx(.5)


@pytest.mark.parametrize('red,nir', [('SR_B4','SR_B8'), ('B4','B8')])
def test_unqualified_oli_pan_or_ambiguous_alias_rejected(tmp_path,red,nir):
    path=image(tmp_path)
    with rasterio.open(path,'r+') as ds:
        ds.update_tags(PLATFORM='')
        ds.set_band_description(1,nir)
        ds.set_band_description(4,red)
    with pytest.raises(PipelineError,match='OLI|explicit'):
        run([path],'ndvi')
