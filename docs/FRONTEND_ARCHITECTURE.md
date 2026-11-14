# Multi-page frontend architecture

Implemented 2026-11-14. Software verification is recorded in PROJECT_PROGRESS.md.
The scientific ISRO objective remains IN_PROGRESS; pages do not certify AI readiness.

## Routes and actual behavior

| Route | Connected purpose | Scientific/feature boundary |
|---|---|---|
| `/` | Overview and navigation; old `#workspace`/`#evidence` links forward to workspace | No invented metrics |
| `/dashboard/` | Owned counts, job states, quota and recent analysis history | Quota is per user, not global |
| `/workspace/` | TIFF upload, selection, previews, query plan/run, cancellation/retry, results | Learned tasks require available registry entry |
| `/images/` | Actual library, search/filter/sort and 12-item client pagination | Filename is current backend staging filename, not original browser filename |
| `/images/detail/?id=…` | Authorized metadata, preview, original TIFF download, associated analyses | Associated-history filtering applies to current server page |
| `/analysis/optical/` | Optical-filtered assets, query and binary/MCQ modes | No runtime-approved optical model; explicit RGB contracts enforced by backend, no interactive remapping |
| `/analysis/sar/` | SAR-filtered assets, polarization/radiometry metadata and queries | First-band real-sample preview only; complex input rejected; no calibrated radar interpretation |
| `/analysis/multispectral/` | Band table, statistics, gated NDVI/NDWI and result summaries | Surface-reflectance/calibration reference/band gates; no learned classification |
| `/analysis/change-detection/` | Ordered pair, dates, compatibility validation, synchronized zoom and alignment | No predicted masks, swipe, opacity overlay or native-resolution claim |
| `/analysis/fusion/` | Optical-first/SAR-second pair validation and joint routing | No optical-only fallback; actual fusion unavailable |
| `/analysis/change-vqa/` | Ordered temporal query workflow | Binary masks never synthesized into semantic answers |
| `/jobs/` | Signed durable analysis history, states, cancellation and bounded retry | Lists analysis-associated jobs; preview-only/orphan jobs not listed individually |
| `/results/` | Search/filter paginated owned analysis history | Search/filter explicitly apply to current page |
| `/results/detail/?id=…` | Persisted trace, statistics/histograms/indices, JSON/TIFF downloads | Generic validated prediction record view; no invented overlays |
| `/models/` | Registry identity/version/tasks, availability, input/runtime contracts and reasons | No UI approval/provisioning; operator remains trust boundary |
| `/evaluation/` | Authenticated scoring of supplied manifest/predictions; report download | Explicitly NOT reproduced inference; 7,500-byte/file UI budget; no persisted benchmark archive |
| `/reports/` | Real JSON reports and links to result artifacts | No pretend PDF/CSV controls |
| `/help/` | Practical workflow and scientific explanations | Educational text, not generated scientific answers |
| `/settings/` | Session appearance and disconnect/credential clearing | No credential/key/admin configuration or persistent preferences |

Detail URLs use query parameters deliberately. The existing Next static export cannot
pre-render unknown future asset IDs. Actual Next App Router detail pages are exported;
FastAPI StaticFiles with html=True serves them on refresh. No second Next server,
public proxy or fallback that exposes API data was introduced. trailingSlash=true
exports route/index.html for the existing server. Root remains a working overview;
legacy root workspace/evidence anchors forward to the working `/workspace/` route.

## Shared implementation

- components/session.tsx: memory-only token, request abort controllers, shared assets/
  capabilities, guarded busy/error state and credential-change view reset.
- components/shell.tsx: sidebar groups, active links, compact mobile navigation,
  breadcrumbs, visible session status, skip link and consistent content frame.
- components/ui.tsx: page header, technical record, empty/loading/error states and
  abortable API resource hook.
- components/upload.tsx: drag/drop and file picker, actual XHR byte progress, timeout,
  cancellation and refresh. 100% transferred means validation may still be running.
- components/viewer.tsx: actual bounded preview, zoom, drag pan, fit/fullscreen,
  object URL cleanup and obsolete-request abort. Paired views synchronize zoom.
- components/results.tsx and scientific-summary.tsx: downloads, actual deterministic
  summaries, band histograms with accessible count tables, full provenance records.
- features/workspace.tsx: shared analysis workflow and native metadata panel;
  features/catalog.tsx: dashboard, library/details, durable history/results/models;
  features/evaluation.tsx: supplied-answer scoring; support.tsx: help/settings.
- lib/types.ts: typed asset/capability/plan/history/result contracts and formatting.
  Route files compose these features; no giant route-condition tree.

## Design and responsive behavior

CSS custom properties define deep navy surfaces, teal accents, text hierarchy,
borders, radius and shadows. System fonts avoid remote requests. Dark is primary;
light appearance uses CSS variables. Reusable grids, panels, forms, tables, empty
states and badges share the same styling. No Tailwind or new frontend dependency.
Sidebar becomes a compact navigation menu at <=800px. Secondary metadata stacks;
tables scroll inside their containers. Reduced-motion preference is respected.

## APIs and trust

Existing authenticated endpoints remain. New `/api/overview`, paginated
`/api/analyses`, `/api/pairs/validate`, `/api/images/{id}/download`, and
`/api/evaluations/score` reuse per-user signed state, validation and integrity checks.
Capabilities now include declared input/runtime contracts; service availability is
derived from actual registry readiness. New scoring recomputes metrics and labels
provenance=user_supplied_predictions and inference_reproduced=false. It does not
accept user claims of model execution or grant model approval. 16 KiB JSON request
limit, bearer authorization, same-origin/local host checks and no-store remain.

No token is saved to local/session storage. Client navigation preserves the session;
full browser reload requires reconnecting, after which durable history is retrieved.
Invalid or other-user IDs are rejected by the API. Pages never request arbitrary local
paths. Download hashing precedes streaming; hostile same-account mutation remains
outside the trusted-local boundary. No public deployment claim.

## Verification and remaining work

Expanded browser script retains upload/preview/plan/run/report/model-refusal checks,
adds all 19 routes at 1440/1024/768/390/320 widths, history reopening, exact source
TIFF download, mobile navigation/disconnect and supplied-scoring report verification.
Exact final commands/results and screenshot paths: PROJECT_PROGRESS.md.

Not complete: real model loading/inference; overlays/swipe; interactive RGB remapping;
original browser filename preservation; full target-grid UI; persisted evaluation
archive; all-library server search; exhaustive keyboard/accessibility audit; fresh
machine reproduction; external security review and hard OS isolation.

Final master-increment verification (2026-11-14): 332 Python tests passed, 0 failed/skipped; Next production build and TypeScript passed; real browser suite passed with zero page errors and 19 routes at five widths. Scientific AI execution and remote Kaggle acquisition remain unverified. Exact evidence: PROJECT_PROGRESS.md.

## Reference UI continuation — 2026-11-15

New home: `features/reference-home.tsx`; shell: `components/shell.tsx`; original SVG
icons: `components/icon.tsx`; reference overrides: `app/reference.css`. Existing
workspace, jobs, results and evaluation components continue to call the same API.
`components/session.tsx` supports ephemeral local cookies and advanced memory-only
bearer tokens. `components/upload.tsx` sends the display filename and reads the server
limit. Library search/display uses the signed catalog display name.

The five illustrated cards are navigation, not evidence. NASA/JPL/USGS image sources,
actual byte counts and SHA-256 hashes are in public/illustrations/sources.json. Images
are credited on Home/Help; no official ISRO logo or endorsement is claimed. Card
illustrations do not imply optical-SAR fusion or temporal pairs. Model availability
comes from /api/capabilities. Home recent results come from /api/analyses and owned
assets. Empty workspaces show empty history, never sample jobs or success badges.

Functional routes: Home, dashboard, workspace (raster subset), images/detail, jobs,
results/detail, models, reports (JSON/TIFF), Help, Settings. The six analysis pages
expose validation and applicable raster workflows but learned optical/SAR/temporal/
fusion/CDVQA inference remains unavailable. Multispectral has validated NDVI/NDWI.
Evaluation scores explicitly supplied predictions; it does not reproduce model inference.

Unfinished product work remains: RGB band-mapping preview, target-grid form, temporal
swipe, spatial prediction overlay, persisted evaluation archives and PDF reports.
These are not blocked solely by model credentials and are not claimed implemented.
No UI layout or software smoke test establishes R01–R18 scientific acceptance.
