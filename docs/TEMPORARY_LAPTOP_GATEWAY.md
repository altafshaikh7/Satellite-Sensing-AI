# Temporary Windows inference bridge

For a free short test without a domain, use the [Cloudflare Quick Tunnel instructions](CLOUDFLARE_QUICK_TUNNEL.md). They have separate tool checks and an explicit provider selection. The instructions below remain the ngrok profile. Do not combine the two.

**BLOCKED for external use, 15 December 2026.** This is a private, single-operator experiment. The original Windows profiles fail the advisory gate. Use only the separately qualified profiles and review the [session report](TEMPORARY_LAPTOP_DEPLOYMENT_FINAL_REPORT.md) first. Do not start ngrok, publish a Vercel deployment or hand out access until clearance and explicit approval. The two-hour session requires the laptop to stay awake and online. It has no effect on the pending independent host.

## Network and trust

```text
Owner using the existing Settings screen
  | HTTPS, separate random temporary bearer
Vercel static export and same-origin /api/relay function
  | HTTPS, exact ngrok endpoint, HMAC-signed method, URL, owner, time, nonce, raster headers and body
ngrok agent with local request inspection off
  | 127.0.0.1:8787 only
Node gateway with owner digest, freshness and replay checks
  | local bearer and exact loopback Origin, no forwarded credentials or session cookies
Dedicated FastAPI operator store on 127.0.0.1:8000
```

Use this only for the owner with the isolated session store. This grants access to that operator's entire tenant including history, downloads, cancellation and deletion. Never share it with a second user. The local access token stays on Windows. The temporary browser token is distinct. Vercel receives it. The relay sends only the owner digest and signed requests onward. Keep clocks synchronized within 30 seconds. Generate fresh keys each session because the replay cache and rate counters are in memory. No public bootstrap, generic proxy or direct browser-to-tunnel path is supported.

[ngrok terminates TLS](https://ngrok.com/docs/gateway/security-dev-productivity/what-data-ngrok-can-see) and can see requests, imagery and reports. Vercel also processes traffic. Request signing does not encrypt data from either provider. Disable full capture, replay tools, debug logging and third-party tracing. Never use sensitive imagery, filenames, queries, history or restricted data without clearance for both providers. A local workspace containing such records is unsuitable even when the new upload is public.

## Safe commands now

The old Store agent 3.39.11 predates security fixes. Windows protection blocked an attempted ZIP update. Do not run the archive, change Defender settings or add exclusions. In Microsoft Store open Library, check for updates and update ngrok only through the approved Store channel. Review [the release notes](https://ngrok.com/docs/gateway/agent/changelog) and security status before authorizing an agent. If a reviewed Store package at least 3.39.14 is unavailable, stop. Keep the currently working loopback-only service.

Use PowerShell 7 from the reviewed main checkout with Node 24, npm, Git and the existing qualified Python installations. The running application and its secrets remain in the original local checkout. The separate API launcher uses the main worktree's reviewed code. It never serves the local browser, old history, or demonstration assets. No second process should open the same store.

```powershell
$ErrorActionPreference = 'Stop'
$local = 'E:\SatQuery-AI\SatQuery-AI'
$main = (git -C $local worktree list --porcelain | ForEach-Object {
    if ($_ -like 'worktree *') { $path = $_.Substring(9) }
    if ($_ -eq 'branch refs/heads/main') { $path }
})
if (-not $main) { throw 'Locate the reviewed main worktree' }
Set-Location -LiteralPath $main
git status --short --branch
$runtime = Join-Path $local '.cache\laptop-qualification-1215'
$python = Join-Path $runtime 'cuda\Scripts\python.exe'
$launcher = (Resolve-Path '.\deploy\laptop\serve.py').Path
Get-NetTCPConnection -State Listen -LocalPort 8000 | Select-Object LocalAddress,LocalPort
$env:Path = "$runtime\tools\node-v24.24.0-win-x64;" + $env:Path
& .\deploy\laptop\verify-tools.ps1 -LocalRepo $local
if (-not $?) { throw 'Resolve tool clearance before continuing' }
node --test apps/web/relay.test.mjs deploy/laptop/gateway.test.mjs deploy/laptop/boundary.test.mjs
if ($LASTEXITCODE) { throw 'Relay regression failed' }
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider deploy/laptop/test_gateway.py tests/test_local_sessions.py tests/test_space.py tests/test_deployment.py --tb=short
if ($LASTEXITCODE) { throw 'API regression failed' }
& $python -I -B deploy/laptop/check.py $local --isolated
if ($LASTEXITCODE) { throw 'Review failed checks. Do not expose.' }
```

This last command only checks packages. Both profiles must match the 59 locked versions with no current non-withdrawn PyPI findings. The Windows profile is specific to this prepared machine. Never substitute the original environment on failure. For local-only operation the existing launcher in the original project still works independently. Do not start two listeners on the same port.

### Terminal A — separate backend, no tunnel

After confirming model use permission, run the block above in PowerShell 7. Use Ctrl+C in the original server's own window only when ready to switch. Do not terminate an unknown process. Use the dedicated store created during qualification. The one-time prepare action requires the private signed qualification registry and both verified environments. It creates a new key and copies only registered model artifacts through the normal approval and hash checks. It refuses to overwrite an existing directory. Never copy a demonstration or historical user database into it.

```powershell
if (Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue) { throw '8000 is occupied' }
if (-not (Test-Path "$runtime\session")) {
    & $python -I -B $launcher prepare
    if ($LASTEXITCODE) { throw 'Review provisioning failure' }
}
& $python -I -B $launcher serve --device cuda
```

For explicit CPU operation replace just the last word with `cpu` after confirming CPU clearance. Leave this terminal open. This API-only process deliberately has no local auto-login. The laptop remains necessary throughout this session. The browser will use Vercel.

### Terminal B — local checks

Repeat the first setup block to define the variables in this terminal. Do not reuse credentials from Terminal A. Verify the unauthenticated response and the original five available model IDs with the private local credential. The latter is read directly by Node. The final command without `-ApprovedSession` starts no listener.

```powershell
$code = curl.exe --noproxy '*' -sS -o NUL -w '%{http_code}' http://127.0.0.1:8000/api/status
if ($code -ne '401') { throw 'Unexpected authentication result' }
& .\deploy\laptop\start.ps1 -LocalRepo $local -Isolated
```

The original Windows profiles reported active advisories for filelock 4.2.4, setuptools 78.1.0 and Torch 2.9.1 (CUDA) or 2.11.0 (Fusion). CUDA additionally reported Pillow 12.0.0 and pip 25.0.1. These are metadata findings, not confirmed exploitability. Public Torch metadata does not independently certify local CUDA binaries. The isolated profiles are separate from those original installs. Recheck native libraries, tool security, registry approvals and model rights before exposure. Do not update a frozen environment in place or edit approval metadata to force acceptance. A clean Linux lock does not clear Windows. Keep the Gradio quarantine independent.

## Only after the checks pass and the owner approves

1. Verify an existing [ngrok Free](https://ngrok.com/docs/pricing-limits/free-plan-limits) account and its single assigned dev domain. Use the HTTPS address exactly, no path or trailing slash. The code accepts only a single-label subdomain under ngrok-free.app or ngrok-free.dev. Do not enable alternate endpoints, request capture or host rewriting. Use the installed agent with its private configuration. A syntax check cannot confirm entitlement. If login or a plan change is requested, stop and verify Free.
2. Verify an existing personal [Vercel Hobby](https://vercel.com/docs/plans/hobby) account for permitted noncommercial testing. Do not use paid plans, credits or paid add-ons. Keep the Git integration disconnected from the private development branch and avoid automatically deployed previews. Use only the approved clean source. Review [build settings](https://vercel.com/docs/builds/configure-a-build) and [sensitive environment variables](https://vercel.com/docs/environment-variables/sensitive-environment-variables).
3. In Terminal B turn off clipboard history, cloud clipboard sync, screen recording and transcripts. Use a private password manager. The first block defines a function that sends a fresh random value directly to the clipboard without showing it. Call it once for the browser token and save that value privately. Call it again for the signing key and save that separately. Clear the clipboard after each transfer. Only the digest goes into SATQUERY_CLIENT_HASHES. Never enter the browser token on a command line.

```powershell
function Copy-NewSatQuerySecret {
    $bytes = [Security.Cryptography.RandomNumberGenerator]::GetBytes(32)
    try { Set-Clipboard -Value ([Convert]::ToHexString($bytes).ToLowerInvariant()) }
    finally { [Array]::Clear($bytes,0,$bytes.Length) }
}
Copy-NewSatQuerySecret
# Save the browser token privately, then continue.
Read-Host 'Press Enter after saving the token' | Out-Null
Set-Clipboard -Value ''
Copy-NewSatQuerySecret
# Save the new signing key separately.
Read-Host 'Press Enter after saving the bridge key' | Out-Null
Set-Clipboard -Value ''
```

Compute the token digest using the browser token, never the signing key.

```powershell
$inputSecret = Read-Host 'Temporary operator token' -AsSecureString
try {
    $plain = [Net.NetworkCredential]::new('', $inputSecret).Password
    if ($plain -cnotmatch '^[a-f0-9]{64}$') { throw 'Expected 64 lowercase hex digits' }
    $digest = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::ASCII.GetBytes($plain))).ToLowerInvariant()
    Write-Output $digest
} finally {
    $plain = $null
    $inputSecret.Dispose()
}
```

4. After approval, import the [source repository](https://github.com/altafshaikh7/Satellite-Sensing-AI) on Vercel using production branch `main`. Confirm the exact assigned production hostname and disable preview builds. Set the project root to `apps/web`, framework Other, Node 24, install `npm ci`, build `npm run build && node static-export.mjs`, output `out`. The existing `vercel.json` routes API requests to the relay. Use the exact approved project production domain. Configure **Production only** before an approved deployment via the Vercel dashboard.

| Name | Value |
|---|---|
| NEXT_PUBLIC_SATQUERY_RELAY | 1, build flag only |
| SATQUERY_SITE | Exact https origin of the assigned single-label vercel.app site |
| SATQUERY_LAPTOP | Exact https origin of the assigned ngrok dev domain |
| SATQUERY_CLIENT_HASHES | Single temporary operator digest, sensitive |
| SATQUERY_BRIDGE | Second random signing key, sensitive |

Leave SATQUERY_SPACE and SATQUERY_HF_TOKEN unset. Never configure the Windows access token, local paths, model files or a Hugging Face secret there. An empty SATQUERY_LAPTOP fails closed. Use the same two HTTPS origins, digest and signing key at the Windows prompts. Use a clean session without preloaded credentials.

5. Only on a cleared host, with the Windows API already running, run from the main checkout in the PowerShell session containing $local and $main.

```powershell
Set-Location -LiteralPath $main
& .\deploy\laptop\start.ps1 -LocalRepo $local -Isolated -ApprovedSession
```

6. **Terminal C — after explicit approval only.** Wait for the explicit loopback-ready message. Only then, with separate approval for exposure, use another PowerShell window. Never forward port 8000.

```powershell
$tunnel = Read-Host 'Same exact assigned HTTPS ngrok origin'
if ($tunnel -cnotmatch '^https://[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.ngrok-free\.(app|dev)$') { throw 'Invalid tunnel origin' }
$listen = @(Get-NetTCPConnection -State Listen -LocalPort 8787)
if ($listen.Count -ne 1 -or $listen[0].LocalAddress -ne '127.0.0.1') { throw 'Gateway unavailable' }
if ((curl.exe --noproxy '*' -sS -o NUL -w '%{http_code}' http://127.0.0.1:8787/api/status) -ne '403') { throw 'Unsigned request not rejected' }
$local = 'E:\SatQuery-AI\SatQuery-AI'
$main = git -C $local worktree list --porcelain | ForEach-Object {
    if ($_ -like 'worktree *') { $path = $_.Substring(9) }
    if ($_ -eq 'branch refs/heads/main') { $path }
}
Set-Location -LiteralPath $main
$env:Path = "$local\.cache\laptop-qualification-1215\tools\node-v24.24.0-win-x64;" + $env:Path
$ErrorActionPreference = 'Stop'
& .\deploy\laptop\verify-tools.ps1 -LocalRepo $local
$env:NGROK_OPTIONAL_TELEMETRY='false'
& "$env:LOCALAPPDATA\Microsoft\WindowsApps\ngrok.exe" http http://127.0.0.1:8787 --url $tunnel --inspect=false
```

7. Confirm unsigned direct requests cannot read data. A direct request to the configured tunnel must be denied. The relay requires a separate SatQuery token. Use only the approved production site via HTTPS. In Settings, open Advanced operator connection, enter the temporary token and connect. Verify rejection with an invalid token first. Test Optical V4, CDVQA V1, CD-V1, SAR-V1 and Fusion V1 with approved compatible inputs. Check planning, ordered imagery, asynchronous run status, report identity and downloadable output hashes. Test invalid origins, expiry, disconnect and process loss. Never relax a header check to address provider incompatibility.
8. Stop ngrok **first** with Ctrl+C, then stop the gateway. Disconnect the browser, revoke temporary deployment credentials and disable any old production and preview deployments. Stop the agent even if the gateway times out. It must not forward to the next process using 8787. The local launcher remains independent. Do not restart a gateway with the old secrets. Inspect local history before retrying an interrupted job.

## Limits and test scope

The [ngrok Free limits](https://ngrok.com/docs/pricing-limits/free-plan-limits) reviewed were 1 GB outbound and 20,000 HTTP requests per month. Polling, previews and repeated downloads consume quota. Verify remaining allowances before use. Check [Vercel function limits](https://vercel.com/docs/functions/limitations) and [the inbound payload beta](https://vercel.com/changelog/vercel-functions-now-support-request-bodies-up-to-20mib) for the actual project. The existing browser uses 3 MiB parts up to the smaller of the configured local upload limit and 32 MiB. Request size increases do not establish large response support. Small JSON reports were tested locally. Verify real hosted transfer limits before relying on larger outputs.

The gateway accepts one active run, six starts and up to 240 signed requests per minute. Pending transfers expire after three minutes. The browser polls for up to 15 minutes. In-memory job state is temporary. The underlying application owns durable results. Recovery after a timeout requires checking history. The relay timeout is 105 seconds per call. No automatic run retry or public website session bootstrap is enabled.

Local tests used Node HTTP on loopback to simulate the TLS termination headers, a temporary FastAPI server, synthetic TIFF bytes and a real metadata operation. They did not establish hosted authentication, cloud transfer, model accuracy, successful remote inference, free-tier entitlement or protection from distributed abuse. No hosted session was started.


### Mobile acceptance after approval

Compare the agent's HTTPS URL with the configured host before opening the production site over mobile data. Use Settings → Connect with the fresh browser token. An invalid token must fail first. No local session cookie should be needed. Use provider-cleared inputs only. Upload one supported optical scene and ask a presence question, then a second question on the same upload. Run ordered BEFORE and AFTER VQA and pixel change detection on compatible dated imagery. Inspect the mask, overlay, totals and report. Use an approved SAR encoding for SAR VQA and an aligned optical/SAR pair for experimental Fusion. Check model IDs and completed analysis IDs against history. Try an automatic Workspace request and a multispectral index with known bands. Verify the retrieved files and reports locally. Never infer accuracy from a completed job.

Stop C, then B, then A with Ctrl+C. Verify no listener remains on 8787. Revoke the browser token by removing its digest and rotate the signing key in Production. Disable old deployments as their environment snapshots may persist. For another session repeat A and B, generate both values again, update Production, manually redeploy the approved revision and only then repeat C. Keep local credentials out of Vercel.

### Troubleshooting

| Symptom | Action |
|---|---|
| Backend down or port in use | Inspect Get-NetTCPConnection and the owning terminal. Stop only the known process. Confirm A starts and returns 401 without login. |
| CUDA missing or out of memory | Close other GPU work, check nvidia-smi and the approved interpreter, restart A or select qualified CPU explicitly. Keep one job active. |
| 401 | Reconnect through Settings with this session's browser token. Confirm the Production digest and redeployment. Never paste a local bearer into the site. |
| 403 | Check both exact HTTPS origins, clock, owner, signature and forwarded protocol. Direct unsigned requests must fail. |
| 404 | Check main revision, root directory, rewrites, Flight copies and selected record ID. The API-only worker has no home page. |
| 413 or TIFF rejection | Use valid TIFF with correct bands and encoding, up to 32 MiB total in 3 MiB parts. Review actual metadata errors. |
| 429 | Pause new jobs and check provider quotas. End the session at free limits. |
| 502 | Check gateway-to-API connectivity and response type. Inspect private logs without recording tokens. |
| 503 or disconnected tunnel | Check the signed session deadline, agent URL, backend health and the five Production values. Do not resend a running analysis. |
| Timeout or 504 | Verify history first. Let the worker finish or cancel, then retry deliberately. |
| Vercel build or variable errors | Confirm Node 24, framework Other, npm ci, build plus export, out, Production only and exact host spelling. Disconnect any old HF variables. Rebuild after changes. |
