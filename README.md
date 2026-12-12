SatQuery-Ai


### Private CD-V1 change detection

The Change Detection page accepts a dated, aligned pair of native 512 × 512 optical RGB GeoTIFFs with uint8 samples. A separately provisioned and approved CD-V1 release produces a predicted mask, an AFTER overlay, valid-pixel counts and authenticated downloads. The model weights are private. [Setup and limitations](docs/CD_V1_INTEGRATION_VERIFICATION.md) · [Three-model test evidence](docs/THREE_MODEL_END_TO_END_VERIFICATION.md).

### Private research workflow update

The [local guide](docs/LOCAL_APPLICATION.md) covers Optical V4, CDVQA V1, CD-V1 and SAR-V1. The application supports private operator-reviewed CPU and optional CUDA execution. [Verification evidence](docs/FOUR_MODEL_END_TO_END_VERIFICATION.md) separates runtime behavior from scientific validation. Weights, credentials, approvals and private imagery are excluded. Optical–SAR Fusion remains unavailable.
