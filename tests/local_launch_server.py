"""Exercise the actual local CLI with isolated secrets; capture launch URL privately."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.app import local
import webbrowser
root=Path(sys.argv[1]).resolve();root.mkdir(parents=True,exist_ok=False)
port=sys.argv[2];config=root/'private'/'local.json'
sys.argv=['local','init','--config',str(config)]
local.main()
settings=json.loads(config.read_text());settings['storage_root']=str(root/'users');config.write_text(json.dumps(settings))
def capture(url):
    (root/'launch-url.txt').write_text(url)
    return True
webbrowser.open=capture
sys.argv=['local','serve','--config',str(config),'--port',port,'--open-browser']
local.main()
