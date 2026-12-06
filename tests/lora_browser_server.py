"""Explicit real-weight browser harness. Temporal fixtures are synthetic, not validation."""
import importlib.util
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
repo=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('lora_api_verification',repo/'scripts/verify-lora-api.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
root=Path(sys.argv[1]).absolute()
app,token=module.make_application(root,repo/'.cache/lora-optical-v4',repo/'.cache/lora-cdvqa-v1',repo/'apps/web/out')
module.fixtures(root,repo/'kaggle-debug/satquery_training/cdvqa_train_images/im1/00003.png')
app.state.local_sessions.enabled=True
(root/'launch.txt').write_text(app.state.local_sessions.issue('operator'),encoding='utf-8')
if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=int(sys.argv[2]),access_log=False,proxy_headers=False)
