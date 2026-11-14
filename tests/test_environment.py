"""Environment-only checks; no application or AI functionality."""
import importlib
import importlib.metadata
from pathlib import Path
import sys

import pytest


def test_isolation():
    assert sys.version_info[:2] == (3, 12)
    assert Path(sys.prefix).resolve() == Path(__file__).resolve().parents[1] / '.venv'
    assert sys.prefix != sys.base_prefix
    import pip
    assert Path(pip.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    print(sys.version, sys.executable, 'pip', pip.__version__)


@pytest.mark.parametrize('name', ['numpy', 'rasterio', 'pyproj', 'fastapi', 'uvicorn', 'pydantic', 'pytest', 'httpx'])
def test_dependency(name):
    module = importlib.import_module(name)
    assert Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    print(name, importlib.metadata.version(name))


def test_raster_roundtrip():
    import numpy as np
    import rasterio
    from rasterio.io import MemoryFile
    from rasterio.transform import from_origin
    data = np.arange(12, dtype='uint16').reshape(3, 4)
    transform = from_origin(500000, 2000000, 10, 10)
    with MemoryFile() as memory:
        with memory.open(driver='GTiff', height=3, width=4, count=1,
                         dtype='uint16', crs='EPSG:32643', transform=transform,
                         nodata=65535) as writer:
            writer.write(data, 1)
        with memory.open() as reader:
            np.testing.assert_array_equal(reader.read(1), data)
            assert reader.crs.to_epsg() == 32643
            assert reader.transform == transform
            assert reader.nodata == 65535
            assert (reader.width, reader.height, reader.count) == (4, 3, 1)
            assert reader.bounds.right == 500040
    assert rasterio.__gdal_version__
    print('GDAL', rasterio.__gdal_version__)


def test_projection():
    from pyproj import Transformer
    x, y = Transformer.from_crs(4326, 3857, always_xy=True).transform(0, 0)
    assert x == pytest.approx(0) and y == pytest.approx(0)
