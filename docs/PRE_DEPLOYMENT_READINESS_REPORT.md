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

## Completion review · 14 December 2026

**Release gate BLOCKED.** Rechecked the provider pages above. [Vercel Functions](https://vercel.com/docs/functions/limitations) lists Hobby memory 2 GB, duration 300 seconds with Fluid compute and a 4.5 MB default request limit. Even the listed 20 MiB beta is below the local 32 MiB upload ceiling. [Hugging Face](https://huggingface.co/docs/hub/spaces-overview) distinguishes the zero hourly CPU Basic rate from a paid plan prerequisite to create compute Spaces. Its default 2 cores, 16 GB RAM and 50 GB ephemeral disk do not establish a free durable backend. Static hosting alone cannot run model workers. Confirm [Hobby eligibility](https://vercel.com/docs/plans/hobby) before using it. No approved ₹0 public topology is demonstrated.

Candidate future topology, subject to permission and load tests:

~~~text
Static web client
    ↓
Same-origin HTTPS gateway and OIDC with tenant-scoped sessions
    ↓
Authenticated upload service with streaming limits and encrypted object storage
    ↓
Queue with per-tenant quotas and transactional ownership records
    ↓
Network-isolated workers with read-only models, cgroup limits and a single GPU lease
    ↓
Private reports with authorized, expiring downloads
~~~

Current changes retain loopback-only cookie and bearer operation. Launch exchanges share a 30/minute process limit. Authenticated writes have a 120/minute per-owner budget. Read polling stays separate. Non-upload POST length must be a single bounded decimal. Uploads reject oversize declared lengths early and retain streamed byte limits. These controls are not a distributed limiter. No remote identity provider, password database, HTTPS gateway, tenant containers, encrypted backup restoration, automatic retention schedule or independent security signoff exists. Do not proxy the local session launcher onto the Internet. Review GDPR or other applicable data obligations with the data owner before provision.

### Advisory triage

The local completion evidence contains advisories.json and candidates.json. Rechecked non-withdrawn PyPI version entries, including aliases, not unique vulnerabilities. Public version metadata does not prove reachability or safety. Candidate versions had zero entries in that snapshot. Only the isolated base pip update was installed. Preserve the working inference environments until migration is reviewed.

| Package | Records and example | Applicability and next check |
|---|---|---|
| [filelock 4.2.4](https://pypi.org/pypi/filelock/4.2.4/json) | 30, GHSA-v72p-9mx4-gh3c | ReadWriteLock issue. Application leases use msvcrt/fcntl, but inspect transitive caches and stage 4.3.0 with contention tests. |
| [Pillow 12.0.0](https://pypi.org/pypi/pillow/12.0.0/json) | 95, CVE-2026-25990 | Decoder risks. Model paths build images from arrays, but benchmark decoders and native libraries need a separate review. Test 13.0.0 with exact pixel parity. |
| [pip 25.0.1](https://pypi.org/pypi/pip/25.0.1/json) | 12, CVE-2025-8869 | Package extraction at install time. Base lock now pins 26.3.1. Bootstrap from trusted wheels. Original environments still require migration. |
| [setuptools 78.1.0](https://pypi.org/pypi/setuptools/78.1.0/json) | 5, CVE-2025-47273 | PackageIndex affects acquisition and build paths. Validate 84.1.0 against editable and binary installation needs. |
| [torch 2.9.1](https://pypi.org/pypi/torch/2.9.1/json) | 5, including GHSA-63cw-57p8-fm3p and PYSEC-2026-2286 | Treat weights_only deserialization as unsafe on untrusted files. CD export pins source before loading and runtime consumes safetensors. Also review JIT, LSTM and pt2 exposure. 2.13.0 is only a candidate. Validate availability of matching CUDA, torchvision, PEFT, separate Fusion, numerical parity, 4 GB memory and signed registry approval before changing pins. |

### Private Linux rehearsal

Keep Linux secrets separate from Windows. Use Python 3.12 and a private filesystem, set umask 077, install reviewed platform wheels in .venv, build apps/web/out and provision fresh operator credentials via .venv/bin/python -m backend.app.local init. Import only approved releases with the operator procedure in MODEL_INTEGRATION.md. Keep Fusion under the private sibling vault or set SATQUERY_FUSION_ROOT to its absolute path with its own .venv-fusion/bin/python. Run sh scripts/start-local.sh cpu 8000 or sh scripts/start-local.sh cuda 8000 with .cache/gpu-env/bin/python and the pinned CUDA build. This is a desktop launcher needing a local browser. Never log or transmit the ticket.

Ubuntu shell syntax passed after correcting CRLF and adding a Git LF rule. Ubuntu Python 3.14.4 was present, no project Linux interpreter. Launcher refused startup as intended. Docker engine pipe unavailable. Linux dependency locks, native GDAL/PROJ parity, signed model provisioning, worker recovery, /proc limits and real Linux inference remain unverified. Never copy a live signed Windows store to another root.

## Verification addendum | release 579f1f7 plus local changes

Public deployment remains BLOCKED. Current scope is private, single-host loopback. Production requires an accountable identity provider with MFA, revocation and audited administrative roles, TLS with Secure cookies, narrowly scoped origins, trusted proxy configuration, shared quotas and token controls, independent tenant isolation and a protected signing service. This project has no public registration/password flow. It cannot attest distributed authorization. Keep request and model logs private. Never put launch URLs in diagnostic output.

### Runtime review

The deployed-to-disk inventories had 84 CPU, 59 CUDA and 49 Fusion packages. Three pip checks succeeded. A fresh query of 103 distinct public package/version pairs using [PyPI JSON](https://docs.pypi.org/api/json/) produced non-withdrawn records for the following releases. Public versions omit local wheel tags. Counts are advisory records, including aliases, not counts of exploitable defects. The installed npm audit returned zero findings. This does not audit native dependencies, OS configuration or credentials.

| Dependency | Observed and affected range for example issue | Action and remaining risk |
|---|---|---|
| filelock | All three 4.2.4, 30 records. [GHSA-v72p-9mx4-gh3c](https://github.com/advisories/GHSA-v72p-9mx4-gh3c) lists below 4.3.0 | Keep locks and caches private. The application uses msvcrt/fcntl. Review indirect ReadWriteLock users. |
| Pillow | CPU/CUDA 12.0.0, 95 records including [CVE-2026-25990](https://nvd.nist.gov/vuln/detail/CVE-2026-25990), addressed in 12.1.1. Other fixes extend to 13.0.0. Fusion already 13.0.0. | Restrict decoder inputs, maintain byte/pixel bounds and isolate native decoders. Do not authorize arbitrary image parsing. Registry requires exact signed Pillow versions even if packages import. |
| pip | CPU/CUDA 25.0.1, 12 records. [CVE-2025-8869](https://nvd.nist.gov/vuln/detail/CVE-2025-8869) affects earlier than 25.3. Fusion 26.3.1. | Installation-time archive exposure. Base lock uses 26.3.1. Require a trusted wheel source, verified digests and no request-time installs. |
| setuptools | All 78.1.0, five records. [CVE-2025-47273](https://nvd.nist.gov/vuln/detail/CVE-2025-47273) before 78.1.1 | PackageIndex/build exposure. No application path intentionally builds user packages. Validate replacement in each detached environment. |
| torch | CPU 2.9.1+cpu and GPU 2.9.1+cu126, five records per public version. [GHSA-63cw-57p8-fm3p](https://github.com/advisories/GHSA-63cw-57p8-fm3p) below 2.10.0 aliases PYSEC-2026-2286. Fusion 2.11.0+cu128 returned one record, [GHSA-rrmf-rvhw-rf47](https://github.com/advisories/GHSA-rrmf-rvhw-rf47), also returned for 2.9.1, with 2.13.0 listed as a fix. | Runtime uses curated safetensors, no arbitrary submitted weights. The CD source import must remain offline, digest-checked and isolated. Review JIT and serialization paths including dependencies. A different torch/CUDA combination needs build availability, compatibility, numerical, memory and registry review. |

In a new Windows candidate venv, --only-binary=:all: installation of filelock 4.3.0, Pillow 13.0.0, pip 26.3.1 and setuptools 84.1.0 passed imports and pip check. The metadata scan returned no entries for these specific candidates. This is a staging check. It does not validate training libraries, CUDA or Fusion, and no active signed dependencies were silently changed. Keep the old environments isolated until a separately approved clone passes both precision and functional gates. Full advisory resolution and deployment sign-off are outstanding.

### Operational boundaries

The worker receives an allowlist of runtime variables. It is offline by configuration, with restricted thread counts. Environment filtering cannot prevent a same-account process from opening private files. The API rejects duplicate authority, origin and session-control fields, never falls back from an explicit invalid bearer, removes submitted values from validation errors and marks HTTPS session cookies Secure. CSRF checks still require the local same-origin request header and explicit write origin. The signed SQLite copy and isolated recovery tests do not provide disaster recovery of the entire asset store. See [operator notes](LOCAL_APPLICATION.md).

An isolated x86-64 Ubuntu base worked under WSL. For an experimental inference host, provision at least the measured model inventory plus space for separate caches, an encrypted backup and staging. A planning floor of 16 GB RAM, 4 CPU cores and 100 GB free local SSD is not a measured minimum. Verify CUDA with the appropriate driver, available memory and one exclusive inference worker before admitting a GPU job. Recreate the exact approved Python and model dependencies under Linux, including a separate Fusion interpreter. Never transplant Windows secrets or root-bound records. Use an unprivileged service UID, read-only model mounts, writable per-owner storage, deny-by-default network policy and cgroup CPU, memory, PID and disk limits. Test worker death, GPU fallback, concurrent users, restore and key rotation before exposure. No infrastructure was rented. Local hardware use adds no hosting subscription. A free continuous public inference service has not been demonstrated.

## Frozen-model follow-up · 14 December 2026

**Public deployment remains blocked.** npm audit returned zero reported issues and pip check passed in three Windows environments and the Ubuntu base. The repeated 78-version public metadata review still reported entries for filelock 4.2.4, Pillow 12.0.0, pip 25.0.1, setuptools 78.1.0 and torch 2.9.1/2.11.0. This is a selected inventory with aliases, not proof of application exploitability or a complete software bill of materials. The earlier candidate tests do not certify migration of the approved inference environments. Re-lock in parallel isolated environments and verify processor parity, signed registrations and device behavior before switching.

A concurrent operator-store test returned STATE_DATABASE. The exclusive serial CUDA rerun passed. Use only one launcher with that state. The cause was not isolated to a specific SQLite operation. Local authentication, owner checks, worker environment restrictions and snapshot restores remain insufficient for internet exposure. Retain the prior isolation, recovery and provisioning gates. Ubuntu passed the expanded 318-test base and 25 focused checks. No provisioned Linux model runtimes or authorized target data were available. See [new evidence](FINAL_ISRO_REQUIREMENT_COMPLETION_REPORT.md).
