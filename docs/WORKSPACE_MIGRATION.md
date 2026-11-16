# Workspace migration audit and closure handoff — 2026-11-17

Status: BLOCKED at the explicit editor/agent closure boundary. No real project rename,
backup, vault relocation, secret/path repair or parent workspace creation has executed.
The approved application and all model files remain in their original locations.

## Actual locations and Git

Current repository: E:\SatQuery-AI. Branch main, commit
bb2b0f42d76ec9b25ce46eb87fcad10fe009105f. At initial inspection, PROJECT_PROGRESS.md and
backend/app/ai/kaggle_auth.py were modified; SatQuery-ModelVault/ and kaggle-debug/ were
untracked. These user changes were preserved. The new audit document and progress
entry are the only non-cache repository edits made for this migration task.

Planned parent: E:\SatQuery-AI. Planned Git root: E:\SatQuery-AI\SatQuery-AI.
Current vault: E:\SatQuery-AI\SatQuery-ModelVault (inside Git's current worktree).
Planned vault uses that same absolute path but will be outside the relocated inner Git
root. The inner target and SatQuery.code-workspace did not exist at audit time. An
unrelated/pre-existing E:\SatQuery-Backup exists and is never reused or overwritten.

## Inventory and storage

Non-following preliminary scan: 49,773 regular files, 21,661 real directories,
3,841,652,494 regular-file bytes. These are live preflight counts, not a stable backup
manifest; test/build cache and documentation have changed since the scan. The final
script inventories and hashes everything again while writers are stopped.
Vault: 934 files / 1,190,330,550 bytes. secrets/: 3 files / 369 bytes; values not printed.
Disk free at initial check: C 30,685,945,856; D 79,000,641,536; E 92,177,846,272 bytes.
C/D/E all belong to physical Disk 0. A timestamped private sibling backup on E is
therefore planned; it is not independent physical-drive failure protection.

One real project reparse point was found (not traversed):
.python\cpython-3.12-windows-x86_64-none is a junction to
E:\SatQuery-AI\.python\cpython-3.12.14-windows-x86_64-none.
It needs relocation repair. The script copies its link object, preserves the original
junction under a .pre-migration name after relocation, then creates a corrected alias.
Any unexpected reparse point stops migration for review. Tiny synthetic verifier
fixtures, including their links and failed-copy evidence, were retained outside the
repository under the private migration support directory; no fixture was deleted.

## Checkpoint discovery (no weight loading)

The outer vault labels are reversed relative to the actual experiment directories.

| Checkpoint | Actual relative vault location | Adapter bytes | SHA-256 |
|---|---|---:|---|
| Optical V4 | cdvqa_v1/satquery_optical_v4_stable/checkpoint_04437 | 3047000 | 757e10ceec44e5d2e0b725cf7a8fb2d59882182e318e1020e7d3d0254bb47e1f |
| CDVQA V1 | optical_v4/satquery_cdvqa_v1/checkpoint_16492 | 3047000 | 38f866240256638e90d9f55ff9b04c5756f2fd998640143a406e99110611d554 |

Both have adapter_config.json, tokenizer files, processor_config.json, chat template,
README, progress.json and trainer_state.pt. All ten files in each selected checkpoint
were byte-hashed only; no pickle/deserialization/model execution occurred. Optical's
adapter_sha256.txt matches the computed adapter hash. CDVQA has a checkpoint_manifest
with nine declared file hashes, independently checked in the closing evidence below.
File integrity is not model identity, training-quality, license, approval or inference
verification. Other checkpoints/history remain unchanged. The migration script moves
only these two selected checkpoint folders into the requested top-level modality paths;
it preserves every other experiment/history directory, including their original names.

## Necessary path repairs (not yet performed)

.venv/pyvenv.cfg contains the old absolute base-interpreter path. The script repairs
pyvenv.cfg and text activation files found by its inventory. Old pip/console launchers
may embed absolute paths; use the verified explicit Python -m interface. No environment
is deleted or automatically replaced. If relocation fails, stop with evidence and
preserve both old environment and full backup for recovery.

secrets/local.json contains absolute storage_root, key_file and web_directory under
the old repository. Only these three path values are changed by the prepared script;
signing-key/token bytes and authentication behavior are preserved. No .vscode folder
was found; no existing project workspace file was found. Source/script search found
no hardcoded old absolute path in backend/training/scripts/frontend source. Historical
paths in documentation are retained as evidence rather than globally replaced.
A new parent SatQuery.code-workspace will use relative application/vault folders and
the inner .venv interpreter. No parent Git repository is created.

## Baseline verified at current location

- `.venv\Scripts\python.exe -m pytest -q tests --tb=short --basetemp=.cache/migration-baseline-20261116`: 399 passed, 0 failed/skipped, 2 existing warnings, 301.86s.
- `.venv\Scripts\python.exe -m pip check`: no broken requirements.
- Python 3.12.14; FastAPI and Rasterio imports passed.
- `npm.cmd run build` in apps/web: exit 0, all 19 application routes exported.
- `npm.cmd run typecheck`: exit 0.
- `node browser-smoke.mjs`: PASS, 19 routes x 5 widths, zero browser page errors,
  actual synthetic upload/preview/jobs/reports/download/history/scoring/session checks.
  Evidence: .cache/browser-1794854372585/.

No post-migration verification exists because migration has not run.

## Prepared standalone operation

Authoritative script: E:\SatQuery-Migration-20261117\Migrate-SatQuery.ps1.
No-Execute mode is a non-mutating plan. Execute refuses active Code/Codex/Python/Node
and other PowerShell processes. It checks HEAD, collisions, disk reserve and reparse
points; creates a new private timestamped E:\SatQuery-Backup-<timestamp>-<id>; copies
without following links; compares full file/hash/time/link inventories; rechecks the
source; then performs sibling staging, nested relocation, vault/checkpoint moves and
explicit path repairs. It verifies original bytes at mapped destinations before
running imports/pip/Python regression/TypeScript/build/browser/actual CLI launch checks.
All original backups and failed-run evidence remain. No automatic rollback/deletion.

Static PowerShell syntax and plan mode passed. Isolated synthetic tests passed for
file/hash/timestamp/directory/junction copy equality, extra-file rejection, and the
active-editor closure guard. The first fixture revealed Robocopy /COPY:DATS ERROR 5
with misleading exit 0; full inventory comparison correctly stopped it. Final copy
uses /COPY:DAT with restrictive inherited owner/System/Administrators permissions,
not source ACL replication. File bytes/timestamps and link targets are verified.
The full real-source backup/migration script has NOT been executed or certified by
these small tests. If any guard fails, stop and review; do not bypass it.

## Closure boundary and rollback

The user's migration directive prohibits moves while writers are active and explicitly
permits stopping for editor/server closure. Multiple VS Code/Codex windows and integrated
terminals remain. This agent itself is attached to the source workspace. It must not
force-close unsaved work or assume it survives a root rename.

After saving work and closing VS Code, Codex and all Python/Node/other PowerShell
sessions, open one fresh standalone PowerShell at E:\ and review/run:

```powershell
Set-Location -LiteralPath E:\
& 'E:\SatQuery-Migration-20261117\Migrate-SatQuery.ps1'         # plan only
& 'E:\SatQuery-Migration-20261117\Migrate-SatQuery.ps1' -Execute
```

If script policy prevents execution, stop and use the operator's approved policy;
no global execution-policy change is prescribed. The script records actual generated
backup/staging/evidence paths before moving anything. Never use a path from an earlier
plan-only run as an assumed existing backup.

Rollback instructions are in E:\SatQuery-Migration-20261117\ROLLBACK.md. Before the
first rename, rollback is unnecessary: original stays in place. After any rename,
stop writers, preserve the current tree by a unique sibling rename, restore the
verified backup into a fresh E:\SatQuery-AI without overwriting or deleting anything,
and compare the complete backup hash/link inventory and original Git commit before
reopening. Restore the recorded staging directory directly only if no collision exists
and its inventory matches the original. Never automatically delete the backup/stage.

