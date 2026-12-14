---
title: SatQuery AI Backend
sdk: gradio
sdk_version: 6.33.0
python_version: 3.12.12
app_file: app.py
pinned: false
---

# SatQuery AI private compatibility candidate

**Do not upload this candidate.** The dependency gate currently fails. Preserve the existing Space healthcheck until a reviewed replacement is approved.

The Gradio SDK starts a FastAPI service. SatQuery requests go through the authenticated relay on the existing API paths. Gradio's prediction queue, arbitrary file routes and user upload cache are not used. CPU workers run offline and require a verified private registry. This candidate makes no ZeroGPU allocation.

The direct root returns a generic process response. Health and readiness require the relay. Run `python check_release.py` in a separate review environment before shipping any files. See the repository's `docs/FINAL_DEPLOYMENT_READINESS_REPORT.md` for the staging list, credentials, volume requirements and release gates. A running Space does not certify the models, persistence or scientific accuracy.
