"""Isolated synthetic browser-test service; never production data or credentials."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import hashlib
import secrets
import numpy as np
import rasterio
from rasterio.transform import from_origin
import uvicorn
from backend.app.api import create_app

root=Path(sys.argv[1]).resolve();root.mkdir(parents=True,exist_ok=False)
token=secrets.token_urlsafe(32);(root/'token.txt').write_text(token)
with rasterio.open(root/'synthetic.tif','w',driver='GTiff',width=32,height=32,count=3,dtype='uint16',
                   crs='EPSG:32643',transform=from_origin(500000,2000000,10,10)) as out:
    out.write(np.arange(3072,dtype='uint16').reshape(3,32,32));out.update_tags(MODALITY='optical')
    for i,name in enumerate(['red','green','blue'],1):out.set_band_description(i,name)
for filename,modality,date in [('before.tif','optical','2025-01-01'),('after.tif','optical','2026-01-01'),('sar.tif','sar','2025-01-01')]:
    count=1 if modality=='sar' else 3
    with rasterio.open(root/filename,'w',driver='GTiff',width=32,height=32,count=count,dtype='uint16',
                       crs='EPSG:32643',transform=from_origin(500000,2000000,10,10)) as out:
        out.write(np.ones((count,32,32),dtype='uint16')*100)
        out.update_tags(MODALITY=modality,ACQUISITION_DATE=date)
        for i,name in enumerate(['VV'] if modality=='sar' else ['red','green','blue'],1):out.set_band_description(i,name)
app=create_app(root/'users',secrets.token_bytes(32),{hashlib.sha256(token.encode()).hexdigest():'browser_test'},
               web_directory=Path(__file__).resolve().parents[1]/'apps/web/out')
app.state.local_sessions.enabled=True
(root/'launch.txt').write_text(app.state.local_sessions.issue('browser_test'))
(root/'relaunch.txt').write_text(app.state.local_sessions.issue('browser_test'))
uvicorn.run(app,proxy_headers=False,host='127.0.0.1',port=int(sys.argv[2]),access_log=False)
