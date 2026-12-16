# Figure sources and reproduction

Only the application views and derived illustrations are included. No raw sensor TIFFs, private evaluation journals, geolocation files, release archives or credentials are distributed.

## Local interface

Microsoft Edge rendered the Next.js export built from the published source at f1709e3. A local browser harness served the exported files and attached the operator credential only to real same-origin loopback API calls. No inference response was stubbed. The five capture checks required successful execution, the intended specialist, CUDA provenance and the original question where applicable. CD-V1 is a button action. The gallery crops the dashboard before the recent history and the Workspace before the asset list. The short GIF sequences actual screen states with wait time removed. The [application artwork inventory](../../apps/web/public/illustrations/sources.json) records the decorative imagery. The satellite cutout was supplied for this project. Marks belong to their owners and imply no endorsement.

## Image and question credits

- Optical V4, CDVQA V1, CD-V1 and the demonstration GIF contain modified Copernicus Sentinel data (2018). Sentinel-2 L2A true-color display windows from the [Microsoft Planetary Computer collection](https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a) were cropped, displayed and compared. The CD example uses a different window. Its mask and overlay are network predictions. [Copernicus notice](https://cds.climate.copernicus.eu/licences/ec-sentinel).
- SAR-V1 displays a first-band rendering of the public Highway class of [EuroSAT-SAR](https://huggingface.co/datasets/wangyi111/EuroSAT-SAR), Wang, Hernández, Albrecht and Zhu, FG-MAE. The dataset card identifies MIT terms. Source revision 0c8997d72b71af1ff162e33ab0bce265d9430083. Contains modified Copernicus Sentinel-1 data, acquisition year unavailable in the supplied patch. Display processing and metadata added by SatQuery. No restricted regression arrays are reproduced.
- Fusion V1 contains modified Copernicus Sentinel data (2017). Paired [BigEarthNet v2](https://zenodo.org/records/10891137) imagery by Clasen et al. via [kiah14/benvqa-shards](https://huggingface.co/datasets/kiah14/benvqa-shards), under [CDLA-Permissive-1.0](https://cdla.dev/permissive-1-0/). The optical bands were ordered B04/B03/B02 and the radar bands encoded for display. Renderings are scaled previews. The pasture prompt and reference derive from [BigEarthNet.txt](https://huggingface.co/datasets/BIFOLD-BigEarthNetv2-0/BigEarthNet.txt) by Herzog et al., BIFOLD / TU Berlin, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Selection and formatting by SatQuery. Source pairing establishes a shared patch grid, without an independent registration survey.

The [MIT terms](https://opensource.org/license/mit) apply to the indicated EuroSAT-SAR source. Retain the upstream authors' notices and terms when obtaining original data. No warranty is offered. Technology glyphs are from [Simple Icons](https://simpleicons.org/), version 16.41.0, rendered in a common color. Brand rights remain with their owners. Tools without a selected glyph use text.

## Rebuilding workflow figures

Use a scratch directory with Node 24. Copy the two generator scripts there, install the figure dependencies locally and run the scripts. Review output in the scratch directory before copying changed figures. The GIFs may be further palette-optimized for GitHub. The scripts write diagrams only and never synthesize an application screen or model answer.

~~~sh
npm install --no-save sharp gifenc simple-icons@16.41.0
node draw.cjs
node brand.mjs
~~~

For new captures, use an authorized local installation, check the source rights and the original reference, and verify the recorded model and device. Exclude timestamps of private activity, owner identifiers, URLs with tickets, paths, raw job records and private evaluation content. Preserve incorrect predictions.
