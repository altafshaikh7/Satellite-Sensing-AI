# Pre-deployment readiness · 14 December 2026

**NOT READY FOR DEPLOYMENT.** Continue supervised local tests only. No deployment was attempted. The ₹0 option with demonstrated execution uses the owner's Windows host, existing storage and RTX 2050 or CPU. This excludes electricity, network and hardware costs. No verified always-on public architecture meets this budget and the private-data conditions.

## Hosting decision

- The Next export is static. An independently hosted copy would still need an authenticated API. The present origin, local ticket and loopback restrictions would block it. [Vercel Hobby](https://vercel.com/docs/plans/hobby) lists 100 GB fast transfer and 10 GB origin transfer in the included allowance. Check [fair use](https://vercel.com/docs/limits/fair-use-guidelines) and project eligibility with the owner before any public use.
- [Vercel Functions](https://vercel.com/docs/functions/limitations) lists Hobby at 2 GB, 1 vCPU and 300 seconds maximum, regular Python bundle 500 MB uncompressed. Standard 4.5 MB body limits and exceptions vary by runtime and plan. Do not depend on beta large functions, proxying raster payloads through these functions or keeping a GPU worker alive there.
- [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview) documents a free CPU Basic environment with 2 vCPU, 16 GB and default 50 GB nonpersistent disk. Free compute sleeps. No guaranteed dedicated CUDA, private durable storage or latency demonstrated. Check terms again at provisioning time.
- Local safetensors totals from Optical, temporal, CD, SAR and Fusion resources respectively were 516,075,808, 516,075,808, 3,138,212, 1,029,806,816 and 1,018,716,360 bytes. About 3.08 GB in those copies alone, including duplicate bases, excluding PyTorch, GDAL, tokenizers, cache, jobs and OS memory. A weight file size is not a RAM bound. Local CUDA observed around 1.18 GB peak allocation for the largest of the sampled jobs. Runtime, driver and concurrent memory add overhead. CPU, RAM headroom and cold loads need hosted measurement.

## Required design before exposure

~~~text
Browser over HTTPS
    ↓
Same-origin gateway with identity, CSRF validation, quotas and request bounds
    ↓
API with tenant checks and signed asset references
    ↓
Encrypted object storage plus transactional jobs database
    ↓
Fair queue with idempotency, deadlines and admission control
    ↓
Restricted CPU workers or one validated GPU lease
    ↓
Verified report and expiring owner-only artifact download
~~~

Keep model keys outside images and source. Replace launch tickets with audited user authentication and revocation. Define tenant isolation, retention, backups, key rotation, deletion and incident response. Limit origins explicitly, prefer one gateway. Use size-limited authenticated object transfer with integrity checks for large rasters. Validate before decoding. Budget compressed expansion, pixels, tile work, RAM, disk and wall time. Enforce hard process isolation and restricted network access in addition to current polling. Test worker recovery under load and cross-tenant denial.

Current SQLite state and HMAC identity bind the storage root. Do not copy a live database to another path and assume signatures will work. Rehearse restore with owner-approved migration and matching keys. Linux portability needs new environment locks, worker executable paths, path/link checks, permission and lock semantics, GDAL/PROJ parity and GPU-driver validation. Windows launch scripts, local browser bootstrap and the separate Fusion interpreter require explicit porting.

## Security review

Reviewed api.py, local_sessions.py, image_management.py, web_static.py, pipeline storage, state, locks, security, lifecycle and worker boundaries, model registry, frontend session and rendering. Local host and origin checks, one-use tickets, HttpOnly sessions, non-upload POST size cap 16 KiB, storage budgets, signed state, owner-scoped outputs and allowlisted model execution reduce risk. JSON is rendered as data. CSP still permits inline scripts/styles. Private single-operator mode is insufficient for public authentication, rate limiting or hostile tenant isolation. Signed hashes detect mutation relative to trusted keys. They do not prove source identity, prevent a privileged rewrite or replace encrypted storage. Synthetic tests exercise rejection paths, not a penetration-test certificate.

All three pip checks passed. npm audit reported zero findings for 62 dependencies in the snapshot. A read-only PyPI release metadata check of 59 distinct public package/version tuples returned advisory records for filelock 4.2.4, Pillow 12.0.0, pip 25.0.1, setuptools 78.1.0 and torch 2.9.1. See private .cache/handover/advisories.json. This queries [PyPI release data](https://docs.pypi.org/api/json/) for the public version part. It does not establish applicability to an installed build, count unique issues, cover every transitive or native library or validate the advisory feed. Resolve aliases, verify fixed versions upstream and stage compatible upgrades with full CPU/CUDA, image and checkpoint parity tests. No in-place upgrade of the validated inference stack. Recheck GDAL, PROJ, CUDA and OS separately.

git ls-files found no listed secret directory, .env, model, ZIP, NumPy, TIFF or SQLite paths in the tracked tree. git check-ignore confirmed secrets/local.json, .venv and private result paths. No private dataset, model, evaluation trace or screenshot belongs in public Git. This path check cannot guarantee absence of all secrets in history.

Block release until access control, load limits, vulnerability review, backup restore, storage costs, license permissions and model-specific monitoring are documented and tested. In particular SECOND permissions, ONERA terms and derivative weight distribution need review. Keep Fusion experimental and target-sensor claims blocked even after engineering hardening.
