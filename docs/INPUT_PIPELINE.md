# Trusted-local input pipeline — Phases 1D and 1E

This is a trusted-local Python library, not an HTTP upload service, security sandbox,
AI system or scientific sensor validator. All execution tests use explicitly
synthetic software fixtures. No datasets, models or dependencies were downloaded.

## Implemented interfaces

- [Contracts](../backend/app/schemas/pipeline.py): Budgets, InputManifest, Job,
  JobError, OutputArtifact and OutputManifest (schema version 1.0).
- [Storage](../backend/app/pipeline/storage.py): Storage.stage(), Storage.load().
- [Jobs](../backend/app/pipeline/jobs.py): JobExecutor.execute(), JobExecutor.verify().
- [Filesystem controls](../backend/app/pipeline/files.py): path checks, bounded
  SHA-256 hashing, authenticated JSON, atomic writes and scoped cleanup.
- [Runner](../backend/app/pipeline/runner.py) and
  [fixed worker](../backend/app/pipeline/worker.py): subprocess admission,
  monitoring, termination and actual existing geospatial operations.

Storage retains the Phase 1D interfaces. Phase 1E now adds durable coordination by default across independent processes sharing that root; see the operational extension below.
The root must be an absolute, local, application-owned directory. Use an ignored
location such as E:/SatQuery-AI/artifacts/satquery-store. Supply a stable secret of
at least 32 random bytes from application configuration, outside source control
and outside user input. A newly generated secret on every launch cannot verify
previous manifests. No production secret is included. Test keys are generated
with secrets.token_bytes(32) at runtime and are never deployable credentials.

Example internal calls (requires an existing authorized input and configured key):

```python
from backend.app.pipeline.storage import Storage
from backend.app.pipeline.jobs import JobExecutor
from backend.app.schemas.pipeline import Job

# store = Storage(absolute_private_root, manifest_key=application_secret)
# image = store.stage(absolute_input_path)
# result = JobExecutor(store).execute(Job(operation='inspect', image_ids=[image.image_id]))
# assert result.success  # check error/status rather than assuming success
```

## Signing-key configuration and rotation limits

Storage rejects absent, non-byte or shorter-than-32-byte keys before creating its
directories. There is no environment default, shared built-in key or unsigned
fallback. load_signing_key(absolute_path) reads an already-provisioned regular
file of exactly 32 raw random bytes, with bounded reads and the same path/redirection
checks. Missing/unreadable/malformed key files fail closed with KEY_CONFIGURATION.
Keys are never included in manifests, logs, processing parameters or worker JSON.

Provision the key using a cryptographic random generator in a private local file
outside input/artifact storage; for example an operator-managed secrets/manifest.key
is excluded by the existing .gitignore. Restrict the file and parent-directory ACLs
to the application identity/owner using the deployment's access policy. This phase
does not create a production key, change ACLs, verify Windows ACL exclusivity, or
implement DPAPI/vault storage. The loader cannot prove key entropy or confidentiality.
Do not store keys in command-line arguments, paste them into reports, or commit them.
Local configuration is explicit; its secure deployment still depends on ACLs and
secret custody. No public-service security claim follows from a .gitignore entry.

Signing is symmetric HMAC-SHA256 authentication, not a public-key digital signature.
A wrong key, invalid signature encoding, malformed signed JSON or payload tampering
fails verification. The same key can reopen a store across process restarts. There
is no key-ID registry, automatic migration or multi-key rotation facility. Replacing
the configured key makes old manifests unverifiable under the new key. Preserve the
old key securely until a separately reviewed verify-and-resign migration exists;
never silently accept unsigned or unverified legacy records. Key loss prevents
authenticating existing manifests, and key compromise permits forgery. HMAC does
not prevent replay of an older correctly signed manifest or encrypt private data.

## Staging architecture and integrity

1. Reject relative paths, traversal components, network/UNC paths, alternate data
   streams, symlinks and Windows reparse points (including ancestor junctions).
   Require a regular file and an approved suffix. Names never select storage paths.
2. Check input bytes and free-space reserve. Create a UUID directory under temporary/.
3. Stream in 1 MiB chunks with size/deadline checks and SHA-256 calculation. Flush
   and fsync the copy. Compare source identity, size and mtime before/after copying,
   then independently reread the source hash and copied hash. Windows stat/fstat
   ctime differs on this runtime, so it is deliberately not compared across APIs.
4. Inspect the copied file using the existing signature/driver/resource/decode
   validator inside a killable subprocess. PNG/JPEG require the application-owned
   hash registry; user benchmark claims grant no admission. TIFF metadata warnings
   (for example missing CRS) remain explicit and restrict subsequent operations.
5. Build and authenticate the manifest; recheck the snapshot hash, mark content
   read-only as an accidental-write safeguard, and rename the private directory
   into inputs/<image_id> on the same volume. Content and manifest commit together.
6. Clean temporary files on handled failures. Repeated ingestion creates separate
   UUID snapshots with identical content hashes; no silent overwrite or hard-link
   deduplication. Original bytes and modification time are preserved.

Storage.load verifies the signed manifest, ID/path binding, size and SHA-256.
Jobs repeat input verification before native work, inside the worker, after native
work and in the parent before accepting results. This detects ordinary corruption
and changes; it does not defeat a malicious same-account writer racing every read.

## Input manifest and trust boundary

Each input has manifest.json with an HMAC-SHA256 envelope over canonical JSON.
The payload records schema version, image ID, original filename explicitly marked
untrusted, root-relative path, content hash, actual byte count, UTC timestamp,
file-derived RasterMetadata, sensor evidence, validation issues and unknown fields.
RasterMetadata includes driver, dimensions, bands/descriptions, CRS/affine,
acquisition tags and sensor tags. Null values remain null; no CRS/date/polarization
is synthesized. Validation is bounded inspection and initial decode, not a claim
that every input tile was decoded or sensor origin authenticated.

Distinct fields retain:

- file_metadata: extracted without applying user declarations; observed file tags
  are verified as present, not verified as true sensor assertions.
- trusted_application_metadata: normalized ProductMetadata selected only by a
  SHA-256-keyed registry passed at application construction.
- user_declaration: separate assertions; date_verified=True is rejected here.
- unverified_information: informational string fields that cannot grant trust.

Sensor alternatives/conflicts retain Phase 1C provenance. A registry entry's
authenticity must be established by the operator before configuration; a supplied
provenance label does not authenticate a vendor. Trusted product fields are recorded
and used for sensor evidence; they do not silently replace embedded georeferencing
or grant temporal eligibility. Complete SAFE/product authentication remains future.

## Jobs and subprocess execution

Job accepts only inspect, reproject or align, internal image IDs, explicit target
grid for reprojection, workflow/reference for alignment and supported resampling
and categorical flags. Unknown fields/operations/counts are rejected. No caller
function, script, shell command or destination path is accepted. Actual processing
reuses Phase 1B/1C functions; pair jobs consume both images.

Every attempt receives a fresh UUID under jobs/. An IN_PROGRESS signed record is
written before work. The fixed Python module receives application-created JSON
from that job's work directory; it runs with the project interpreter, shell=False,
no console window on Windows, network projection downloads disabled, and capped
native thread settings. Native inputs are never inspected in the supervisor.

Successful output must pass actual raster inspection, existing warp/grid read-back
checks, worker hashing, parent hash/size verification and manifest commit. Only
then does the record say VERIFIED/success=true. Failures use BLOCKED/success=false
with structured code/message; timeout is distinguished from invalid raster,
integrity, resource and worker-exit errors. BLOCKED here means this attempt failed,
not that retry is forbidden. A retry creates another ID and does not replace prior
outputs. The API remains synchronous. Phase 1E adds a durable queue and explicit recovery methods; there is no automatic scheduler or recovery daemon.

## Resource budgets and Windows limitations

Defaults: one worker, 120 seconds, 512 MiB aggregate job input, 1 GiB workspace/output,
1 GiB monitored worker memory, 50 ms polling, 8 MiB JSON limits. Concurrency is
configurable 1–4. Phase 1D used a per-runner semaphore; Phase 1E additionally holds worker-slot locks across processes sharing a root. Different roots and old binaries are not coordinated. Queue wait counts
toward the deadline. Copy/hash loops check deadlines between chunks; process
startup/native work has a supervised deadline. Local synchronous filesystem calls
and final audit writes are not interruptible by these checks. Worker termination
adds up to two five-second waits when necessary.

On Windows, GetProcessMemoryInfo measures the greater of working set and process
commit. The monitor fails closed if it cannot measure a running process. Windows
tests execute real low-budget memory termination. The Linux /proc monitor branch
is not locally tested. These are **polled limits**, not Windows Job Objects,
restricted tokens, containers or hard OS memory/disk quotas. Rapid allocations can
overshoot before termination. No process-tree sandbox exists; the fixed worker
does not intentionally spawn descendants. Native-library compromise is outside
this foundation's security guarantee. Do not expose it to public input yet.

Phase 1B dimension/block/read limits and Phase 1C tile/warp/output estimates are
also enforced. Tile and VRT budgets are reduced relative to configured memory.
The monitor checks actual workspace bytes, including temporary masks and JSON;
staging workspace includes its input copy. Output limits may therefore reject a
stage whose copy already fills that budget. A 256 MiB free-disk reserve is checked
for staging and inherited warp operations. Phase 1E adds aggregate application admission quotas and explicit retention; neither hard filesystem quotas nor automatic deletion are enabled. Source/hash rereads are bounded in memory, not free
of I/O cost. Policy budgets are not proof this laptop always has 1 GiB free RAM.

## Output manifests and reproducibility

Each job's signed manifest records job ID, exact operation/parameters and policy
budgets, input hashes and CRSs, software versions (Python, NumPy, Pydantic, Rasterio,
GDAL, pyproj), UTC start/completion, actual status/error, validation report, warnings,
and output metadata, root-relative paths, bytes and SHA-256. Output metadata carries
the actual output CRS. The existing operation report also retains source/target
geometry, measured masks and explicit unevaluated content registration. Inspect
jobs produce a manifest with no raster artifacts. Verify() authenticates the job
manifest and rehashes its outputs. It does not rerun scientific validation.

Filesystem read-only is defense against accidental writes only. HMAC protects
manifest authenticity only while the application secret stays secret; it is not
encryption or access control. Paths and tags in internal manifests can contain
sensitive information and must not be exposed without access/redaction policy.
Software versions and recorded parameters support replay; cross-platform GDAL
byte-identical output is not guaranteed, and no code commit exists yet.

## Failure cleanup and remaining risks

The supervisor terminates/reaps its child before removing owned job artifacts.
Cleanup verifies absolute containment and refuses reparse points before recursive
deletion. Failed jobs retain their signed error record; successful files become
read-only. A manifest commit failure removes artifacts and attempts a smaller
failure record; if no record can be written, the attempt is removed and an error
is raised. No success is returned without persisted audit evidence.

Abrupt host shutdown/parent kill can leave incomplete attempts. The Phase 1E extension below provides durable detection, explicit recovery, coordinated admission and safe retention; a background recovery service is not implemented.
Root ACLs must be provisioned separately. Path checks are not atomic kernel handle
confinement: hostile concurrent mutation of the storage root remains a race risk.
Production also needs hard resource enforcement, restricted identity/network,
secret lifecycle, authenticated upload boundaries, malware/parser threat review
and real authorized product validation. No future HTTP security, AI capability,
image-content registration or SAR calibration is marked complete.

## Tests and verification

[test_pipeline.py](../tests/test_pipeline.py) covers staging, original preservation,
independent hashes, duplicate isolation, metadata trust, unsafe paths, actual
symlink/Windows junction rejection, corrupted/oversized input, copy interruption
and mutation, signed manifest tampering, pre/post integrity, real subprocess
timeout/memory/disk bounds, queue/concurrency, output hashes, retry isolation,
paired pixel assertions, partial-failure cleanup and benchmark admission.

The sandbox denied creating reparse-point fixtures. The same test passed in an
authorized host run, using workspace-local synthetic temporary files. Test runs
never require network or global configuration changes. The PNG fixture deliberately
has no georeference and emits the expected Rasterio NotGeoreferencedWarning.

Completion audit added missing/wrong-key, signature-format, abrupt child-process
death, initial-record failure and successful-output record-commit failure cases.
The crash case deliberately kills a real child to simulate abrupt termination;
it does not claim to reproduce a GDAL exploit or segmentation fault.

Commands from E:/SatQuery-AI:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q tests/test_pipeline.py --tb=short
& .\.venv\Scripts\python.exe -m pytest -q tests --tb=short
& .\.venv\Scripts\python.exe -m pip check
```

Use a fresh workspace-local --basetemp for authorized host verification when the
sandbox prevents the real junction fixture. Exact final counts and executed
commands are recorded in [PROJECT_PROGRESS.md](../PROJECT_PROGRESS.md).


Final completion verification (2026-11-13): authorized host command
`.venv/Scripts/python.exe -m pytest -q tests --tb=short --basetemp=.cache/phase1d-final-03`
completed with **169 passed, 0 failed, 0 skipped in 73.71 seconds** (50 Phase 1D +
119 previous tests), one expected synthetic PNG warning. `python -m pip check`
using the repository interpreter reported no broken requirements. No hard OS
isolation or production-key provisioning was claimed by these checks.


## Phase 1E operational extension

### Source and configuration

[OperationalPolicy and DurableJob](../backend/app/schemas/operations.py),
[authenticated SQLite state](../backend/app/pipeline/state.py),
[kernel locks](../backend/app/pipeline/locks.py),
[lifecycle/recovery/retention](../backend/app/pipeline/lifecycle.py), and
[read-only security observations](../backend/app/pipeline/security.py) extend the
existing Storage, JobExecutor, Runner and fixed worker. No external queue, database
service, new dependency, model, endpoint or dataset was added.

Defaults: 10 GiB aggregate logical-byte budget, 16 MiB control-plane allowance,
1,000 retained logical jobs, three attempts per logical job, seven-day retention,
and ten-second owner/database lock wait. Existing per-job budgets remain in force.
Pass OperationalPolicy through Storage(..., operations=...). All processes sharing
a root must agree on this policy and worker count; configuration disagreement fails
closed rather than silently applying incompatible limits. One root is one local
coordination domain. Stop older Phase 1D application processes before enabling this
version: old binaries do not participate in this protocol.

### Durable state and migrations

.control/state.sqlite3 uses standard-library SQLite transactions (BEGIN IMMEDIATE,
synchronous=FULL, normal rollback journal) and schema user_version=1. Signed records
retain logical job identity, exact allowlisted parameters, lifecycle, created/updated
time, revision, attempts, committed manifest reference/hash, failure and audit events.
Each row's HMAC binds its record name, canonical payload and canonical storage root.
Rows are authenticated before use; active-job ownership, attempt references and
recovery catalogs are checked for consistency. Configuration is authenticated on
subsequent transactions as well as initialization.

An independently authenticated state-format.json records schema version and store
identity. A missing/empty database with an existing marker cannot silently become a
new empty queue. Unsupported versions, corrupt JSON/signatures, missing linked rows,
and inconsistent attempt ownership are rejected. Fresh v0/empty state bootstraps to
v1 transactionally; an existing unversioned database is not guessed or overwritten.
A crash between marker and database initialization may require operator recovery;
it fails closed. There is no automatic repair of corrupt state or v2 migration.

Phase 1D signed input/output manifest schema 1.0 remains unchanged. Existing finalized
manifests can be read after offline upgrade; they are counted toward quota but are
not automatically enrolled in retention. Legacy incomplete attempts are not declared
successful. A deliberate migration/enrollment tool would need authenticated inventory,
operator approval and stopped old processes; none is silently run here.

SQLite and filesystem publication are not one atomic transaction. The database first
records the active attempt and reservation. The existing executor writes/validates
artifacts and atomically publishes its signed manifest. Only after verification does
a SQLite transaction commit completion and the manifest hash. Public verify() refuses
managed attempts lacking this durable completion, including the publication/crash gap.
Recovery authenticates the manifest and hashes before bridging that gap. Signed
configuration/state does not encrypt data or establish an external anti-rollback
anchor. Whole-store replay/deletion by a malicious storage owner is not prevented.
Back up the database, marker, manifests, artifacts and key consistently; moving a
root or rotating a key requires an explicit verified migration design, not editing
configuration or blindly resigning old bytes.

### Lifecycle and retry API

Project progress statuses remain unchanged. The separate operational lifecycle is:
queued → active → completed/failed/interrupted; failed/interrupted → queued by explicit
bounded retry; queued/interrupted → cancelled; terminal eligible states → retiring →
retired. Transitions not in this state machine fail. A cancelled attempt is not a
model result. Cancellation of actively owned work is not forcefully implemented;
callers receive BUSY/invalid-transition and must wait for safe recovery/completion.

```python
# executor = JobExecutor(store)
# job_id = executor.lifecycle.submit(Job(operation='inspect', image_ids=[image_id]))
# result = executor.lifecycle.run(job_id)
# record = executor.lifecycle.get(job_id)
# decisions = executor.lifecycle.recover()
# executor.lifecycle.retry(interrupted_job_id)  # explicit, capped
# preview = executor.lifecycle.retention(dry_run=True)
# removed = executor.lifecycle.retention(dry_run=False)  # explicit deletion request
```

Existing executor.execute(job) submits and runs one logical job. Repeated run(job_id)
on a finalized job verifies and returns the existing outcome, without another attempt
or output publication. A new execute(job) is intentionally a new logical request,
matching Phase 1D behavior; no content-based request deduplication is claimed. Retry
uses a new UUID directory while preserving prior attempt provenance. Attempts never
reuse a previously published output path.

### Cross-process ownership and recovery

Windows uses msvcrt byte-range locking on open handles; the POSIX fallback uses flock
and is not verified by this Windows run. Lock files are never deleted to guess that
an owner is stale. Owner locks serialize logical-job mutations; worker processes hold
their own attempt lock and one shared root slot during raster work and result writing.
The slot therefore does not become free merely because the supervising parent died.
A default of one admits one native raster worker across participating local processes,
including staging validation. Process creation/import setup can precede slot admission;
this is not a limit on all Python processes or the supervisor's memory.

Lock attempts have bounded waits and require actual OS acquisition. Kernel release
may lag observable process termination briefly; time expiry is not permission to
steal an active lock. No PID-reuse or stale-heartbeat takeover algorithm is used.
Workers have an independent deadline watchdog, but Python threads can be delayed by
native code holding the GIL. Native process-tree isolation is still absent. A hung
child can retain its lock; recovery refuses to delete/retry that work and reports BUSY,
rather than admitting overlapping work. Operator intervention may then be required.

recover() validates persisted catalogs, obtains owner and child-attempt locks, then:
- Keeps active ownership untouched.
- Authenticates a terminal signed manifest, hashes and parameters, and commits the
  actual completed/failed outcome if publication finished before the supervisor died.
- Marks missing/initial results interrupted and removes only the known incomplete
  attempt after ownership is released. Retry is explicit and bounded.
- Refuses corrupt/inconsistent records or signatures without manufacturing success.
- Reconciles abandoned staging reservations separately: keep authenticated finalized
  inputs, remove known incomplete temporary snapshots, and release their reservation.

Repeated recovery is safe and decisions are signed audit events. Unknown temporary
folders are not blindly deleted. No background service automatically retries work.

### Aggregate quotas

Capacity is reserved in the same serialized SQLite transaction that admits work.
Stage reservations cover the maximum input plus three manifest budgets; job attempts
reserve the output/workspace budget plus two manifest budgets. This is conservative
and can reject a small prospective operation when its maximum configured allowance
will not fit. A job-count limit separately bounds retained logical requests.

Accounting counts st_size of every file under the managed root, including unknown
files, inputs, workspaces, outputs and temporaries. It adds the unused portion of each
reservation, plus the unused control-plane allowance. Thus writing reserved data
consumes its reservation instead of charging it twice; ledger growth consumes its
allowance before adding further usage. Unknown data is charged conservatively, and
reparse points make accounting fail closed. Finalization/failure/recovery releases
reservations, with actual retained bytes still charged. Admission and reconciliation
are transactional, avoiding a simple concurrent check-then-reserve race.

The runner also monitors aggregate use and existing per-job limits. Logical-byte
accounting is not allocated-block accounting or a hard filesystem quota. Journal
writes, native allocations and uncoordinated external writes may transiently exceed
policy before detection. Directory-entry overhead and filesystem allocation differ
from logical size. OS disk-full errors can still occur; transactions roll back, prior
verified data is preserved, and failed publication cannot return success. Historical
state/events are retained and eventually consume capacity; control-plane compaction
is future work. No quota mechanism authorizes deleting external files to make room.

### Explicit retention

retention() defaults to dry_run=True. Only expired terminal jobs known to the signed
catalog are eligible. Queued/active or locked work is excluded. Authentication and
output hashes are checked; extra files absent from the signed artifact manifest make
deletion fail closed. A signed inventory is committed in retiring state before file
removal, so interrupted cleanup can resume without treating half-deleted output as
complete. Resumption verifies remaining files against that inventory. Changed/unknown
files, traversal, junctions/symlinks and hard-linked cleanup targets are rejected.

Cleanup removes only generated attempt directories beneath jobs/. It never deletes
original source paths, staged input datasets, unknown root files or legacy artifacts
without catalog enrollment. Dry-run does not delete artifacts; actual deletion is
explicit, leaves signed audit/tombstone records, and is safe to repeat. Retention uses
wall-clock timestamps; clock integrity remains an operational assumption. Automatic
input retirement, a retention daemon and audit-log pruning are not implemented.

### Deployment-readiness audit

Call deployment_audit(absolute_root, absolute_key_file). It is read-only and never
prints/persists key material or raw ACL identities. Windows uses Get-Acl via a fixed
PowerShell script with the path passed as an environment value. Broad-group access
is flagged; absence of those selected ACEs is UNVERIFIED, not proof of effective ACL
exclusivity. Unsupported/failed checks are UNVERIFIED. No ACL/account/policy changes
are made. The POSIX basic owner/mode branch exists but is not locally platform-tested.

The audit checks local path/reparse assumptions, key availability/length/location,
permission observations, current administrative-token observation, a bounded scan
for the configured key in JSON/log/text artifacts, and isolation capability gaps.
The scan cannot certify absence of all secrets or encodings. Workers inherit caller
privileges; no restricted token, mandatory sandbox, Windows Job Object hard memory
limit, filesystem quota or complete process-tree isolation is installed. public_ready
is always false. Operational hardening does not authorize public deployment.

### Phase 1E verification evidence

[Operational tests](../tests/test_operations.py) and the
[independent-process helper](../tests/operational_process.py) use small synthetic
rasters, real child processes, injected crash/disk-full boundaries and actual kernel
locks. They cover durable restart, publication gaps, parent death during native work,
competing claims/slots/reservations, corrupted state/signatures, bounded retries,
retention inventory/restart/redirection, legacy compatibility and read-only audits.
Fault injection is software verification, not an observed production disk failure or
proof of resistance to kernel/native-library compromise. Final counts and exact
commands are maintained in PROJECT_PROGRESS.md after execution.


### Proposed offline key/root migration (not implemented)

A future migration must first stop all writers and verify exclusive access to every
owner/worker slot, then take a consistent backup of SQLite, its marker, manifests,
artifacts and the old key. Authenticate every old record and artifact hash before
copying into a separate destination store. Produce a new versioned store identity,
rebind row authentication to the destination root, and sign preserved manifest
payloads with the new key. Compare logical IDs, lifecycle/attempt references, all
artifact hashes and record counts before switching application configuration.
Keep the old store/key isolated until replay and rollback rehearsals pass. Never
replace the only key first, migrate a live mixed-version store, or resign corrupt
records merely to make verification succeed. A compromised old key requires an
external trustworthy reference; HMAC alone cannot establish which old records are
legitimate. This is a proposed migration workflow, not a shipped rotation command.

### Actual local deployment observation

On 2026-11-13, deployment_audit was executed against the proposed
E:/SatQuery-AI/artifacts/satquery-store and E:/SatQuery-AI/secrets/manifest.key.
Neither production resource was provisioned in this phase: storage/key checks were
BLOCKED, their permission checks were UNVERIFIED, current-token observation was
non-administrative but inherited worker privileges remained UNVERIFIED, and hard
isolation/rotation were BLOCKED. public_ready=false. These observations do not mean
the test fixture stores failed; they distinguish implemented software from an
unconfigured production deployment. No production key, ACL or account was created.


Final Phase 1E execution evidence (2026-11-13): targeted operational suite **40
passed, 0 failed, 0 skipped in 117.79s**. Full regression command
`.venv/Scripts/python.exe -m pytest -q tests --tb=short --basetemp=.cache/phase1e-full-06`
completed **209 passed, 0 failed, 0 skipped in 192.59s** (all prior 169 + new 40),
with one expected synthetic PNG georeference warning. Authorized host execution was
used for the real Windows reparse/process checks. pip check reported no broken
requirements. Phase 1E is VERIFIED for trusted-local operation; public_ready remains
false. Accounting/catalog scans scale with retained file/history count; no large-store
performance, power-loss simulation or hard OS isolation claim is made.

## Phase 2A inference extension

`Job.operation` additionally accepts `infer` with a schema-versioned `InferenceRequest`.
The request requires an explicit model ID/version, task and preprocessing version;
submission pins registered metadata's canonical SHA-256 digest. Input references
remain staged image IDs. There are no user-supplied model paths, commands, loaders
or approval flags in inference jobs. The registry's approval is trusted operator state.

The same durable lifecycle executes inference in the fixed worker with self-held
cross-process admission, bounded execution, aggregate reservation and safe cleanup.
Inputs are hash checked and raster metadata re-observed. Model data is checked before
and after invocation; parent independently validates result provenance and structure.
The optional `OutputManifest.prediction` is allowed only for successful inference,
and inference success requires it. Failures clear predictions; signed manifests
record real model/preprocessing parameters and error codes. Durable publication still
requires a committed attempt outcome. Legacy raster manifests remain readable.

Currently there are zero production adapters and no verified export: real inference
returns `MODEL_UNAVAILABLE`. Hard-isolation requirements return `ISOLATION_REQUIRED`;
model declared minimum memory above budget returns `MODEL_RESOURCE_LIMIT`.
These checks are admission constraints, not hard OS quotas. No worker signing key,
new hardcoded secret, public endpoint, automatic dependency install or remote code
loading was added. Model paths use the same reparse/traversal checks and inherit the
same hostile-owner/path-race limitations. New files are counted under managed-root
accounting; offline model provisioning is not a transactional import operation.

See [MODEL_INTEGRATION.md](MODEL_INTEGRATION.md) for artifact formats, result/evidence
validation, metadata source trust, unsupported production change masks, and Kaggle
handoff. Scope and actual tests are recorded in PROJECT_PROGRESS.md; no AI accuracy
or completed scientific requirement is inferred from software test fixtures.
