"""Private Gradio SDK CPU candidate. No Space mutations or GPU leases."""
from importlib.metadata import version
import os

# Candidate may be imported by the isolated test harness only. Block startup
# until a reviewed replacement lock passes the explicit advisory gate.
if __name__ == '__main__' and version('orjson') == '3.13.0':
    raise SystemExit('Deployment blocked by dependency advisories. Run check_release.py.')

os.environ.update(GRADIO_ANALYTICS_ENABLED='False', HF_HUB_OFFLINE='1',
                  TRANSFORMERS_OFFLINE='1', PROJ_NETWORK='OFF')

import gradio as gr
import uvicorn

from backend.app.space import configured


def mount(gateway):
    with gr.Blocks(analytics_enabled=False) as monitor:
        gr.Markdown('SatQuery AI Â· private CPU service. Use the authenticated client.')
    # The outer application allows only the authenticated monitor document.
    # No Gradio file route, prediction queue or user-provided filesystem path.
    gr.mount_gradio_app(gateway.core.app, monitor, path='/monitor', show_error=False,
                        blocked_paths=[os.getcwd(), os.environ['SATQUERY_FUSION_ROOT']])
    return gateway


if __name__ == '__main__':
    service = mount(configured())
    uvicorn.run(service, host='0.0.0.0', port=7860, proxy_headers=False, ws='none',
                access_log=False, server_header=False, limit_concurrency=32,
                timeout_keep_alive=5, interface='asgi3', lifespan='on', log_level='warning')
