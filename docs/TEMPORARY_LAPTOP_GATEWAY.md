# Temporary Windows inference bridge

**BLOCKED for external use, 15 December 2026.** This is a private, single-operator experiment. The Windows dependency gate currently fails. Do not start ngrok, publish a Vercel deployment or hand out access until clearance and explicit approval. The two-hour session requires the laptop to stay awake and online. It has no effect on the pending independent host.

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
Existing CUDA FastAPI on 127.0.0.1:8000
```

Use this only for the existing operator. This grants access to that operator's entire tenant including history, downloads, cancellation and deletion. Never share it with a second user. The local access token stays on Windows. The temporary browser token is distinct. Vercel receives it. The relay sends only the owner digest and signed requests onward. Keep clocks synchronized within 30 seconds. Generate fresh keys each session because the replay cache and rate counters are in memory. No public bootstrap, generic proxy or direct browser-to-tunnel path is supported.

[ngrok terminates TLS](https://ngrok.com/docs/gateway/security-dev-productivity/what-data-ngrok-can-see) and can see requests, imagery and reports. Vercel also processes traffic. Request signing does not encrypt data from either provider. Disable full capture, replay tools, debug logging and third-party tracing. Never use sensitive imagery, filenames, queries, history or restricted data without clearance for both providers. A local workspace containing such records is unsuitable even when the new upload is public.

## Safe commands now

Use PowerShell 7 from the reviewed main checkout with Node 24, npm, Git and the existing qualified Python installations. The running application and its secrets remain in the original local checkout. Check that its application code matches the reviewed backend. No second process should open the same store.

```powershell
$local = 'E:\SatQuery-AI\SatQuery-AI'
$main = (git -C $local worktree list --porcelain | ForEach-Object {
    if ($_ -like 'worktree *') { $path = $_.Substring(9) }
    if ($_ -eq 'branch refs/heads/main') { $path }
})
if (-not $main) { throw 'Locate the reviewed main worktree' }
Set-Location -LiteralPath $main
git status --short --branch
git -C $local diff --exit-code main -- backend
if ($LASTEXITCODE) { throw 'Review local backend differences' }
Get-NetTCPConnection -State Listen -LocalPort 8000 | Select-Object LocalAddress,LocalPort
ngrok version
ngrok config check
node --test apps/web/relay.test.mjs deploy/laptop/gateway.test.mjs
& "$local\.venv\Scripts\python.exe" -B -m pytest -q -p no:cacheprovider deploy/laptop/test_gateway.py tests/test_local_sessions.py tests/test_space.py tests/test_deployment.py --tb=short
& .\deploy\laptop\start.ps1 -LocalRepo $local
```

The last command is check-only. It requires the default CUDA launcher, one IPv4 loopback listener, a 401 without authentication, valid private credentials, all five available model IDs, npm audit, pip consistency and live release metadata for the GPU and separate Fusion installations. It never opens the tunnel. If the existing backend is stopped, start it in a separate PowerShell window only after confirming port 8000 is unused.

```powershell
Set-Location -LiteralPath 'E:\SatQuery-AI\SatQuery-AI'
& .\scripts\start-local.ps1 -Device cuda
```

The reviewed Windows profiles reported active advisories for filelock 4.2.4, setuptools 78.1.0 and Torch 2.9.1 (CUDA) or 2.11.0 (Fusion). CUDA additionally reported Pillow 12.0.0 and pip 25.0.1. These are metadata findings, not confirmed exploitability. Public Torch metadata does not independently certify local CUDA binaries. Build separately reviewed Windows environments with patched dependencies, verify wheel hashes, native libraries and current Node and ngrok security releases, and requalify exact registry approvals and all five workflows before using them. Do not update a frozen environment in place or edit approval metadata to force acceptance. A clean Linux lock does not clear Windows. Keep the Gradio quarantine independent.

## Only after the checks pass and the owner approves

1. Verify an existing [ngrok Free](https://ngrok.com/docs/pricing-limits/free-plan-limits) account and its single assigned dev domain. Use the HTTPS address exactly, no path or trailing slash. The code accepts only a single-label subdomain under ngrok-free.app or ngrok-free.dev. Do not enable alternate endpoints, request capture or host rewriting. Use the installed agent with its private configuration. A syntax check cannot confirm entitlement. If login or a plan change is requested, stop and verify Free.
2. Verify an existing personal [Vercel Hobby](https://vercel.com/docs/plans/hobby) account for permitted noncommercial testing. Do not use paid plans, credits or paid add-ons. Keep the Git integration disconnected from the private development branch and avoid automatically deployed previews. Use only the approved clean source. Review [build settings](https://vercel.com/docs/builds/configure-a-build) and [sensitive environment variables](https://vercel.com/docs/environment-variables/sensitive-environment-variables).
3. In a trusted password manager generate two independent random 32-byte secrets as 64 lowercase hex characters each. Keep the operator token private. The second secret is the signing key. Compute the token digest locally with the following command, which emits only the digest.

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

4. Set the project root to `apps/web`, framework Other, Node 24, install `npm ci`, build `npm run build && node static-export.mjs`, output `out`. The existing `vercel.json` routes API requests to the relay. Use the exact approved project production domain. Configure **Production only** before an approved deployment via the Vercel dashboard.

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
& .\deploy\laptop\start.ps1 -LocalRepo $local -ApprovedSession
```

6. Wait for the explicit loopback-ready message. Only then, with separate approval for exposure, use another PowerShell window. Never forward port 8000.

```powershell
$tunnel = Read-Host 'Same exact assigned HTTPS ngrok origin'
if ($tunnel -cnotmatch '^https://[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.ngrok-free\.(app|dev)$') { throw 'Invalid tunnel origin' }
$listen = @(Get-NetTCPConnection -State Listen -LocalPort 8787)
if ($listen.Count -ne 1 -or $listen[0].LocalAddress -ne '127.0.0.1') { throw 'Gateway unavailable' }
ngrok http http://127.0.0.1:8787 --url $tunnel --inspect=false
```

7. Confirm unsigned direct requests cannot read data. A direct request to the configured tunnel must be denied. The relay requires a separate SatQuery token. Use only the approved production site via HTTPS. In Settings, open Advanced operator connection, enter the temporary token and connect. Verify rejection with an invalid token first. Test Optical V4, CDVQA V1, CD-V1, SAR-V1 and Fusion V1 with approved compatible inputs. Check planning, ordered imagery, asynchronous run status, report identity and downloadable output hashes. Test invalid origins, expiry, disconnect and process loss. Never relax a header check to address provider incompatibility.
8. Stop ngrok **first** with Ctrl+C, then stop the gateway. Disconnect the browser, revoke temporary deployment credentials and disable any old production and preview deployments. Stop the agent even if the gateway times out. It must not forward to the next process using 8787. The local launcher remains independent. Do not restart a gateway with the old secrets. Inspect local history before retrying an interrupted job.

## Limits and test scope

The [ngrok Free limits](https://ngrok.com/docs/pricing-limits/free-plan-limits) reviewed were 1 GB outbound and 20,000 HTTP requests per month. Polling, previews and repeated downloads consume quota. Verify remaining allowances before use. Check [Vercel function limits](https://vercel.com/docs/functions/limitations) and [the inbound payload beta](https://vercel.com/changelog/vercel-functions-now-support-request-bodies-up-to-20mib) for the actual project. The existing browser uses 3 MiB parts up to the smaller of the configured local upload limit and 32 MiB. Request size increases do not establish large response support. Small JSON reports were tested locally. Verify real hosted transfer limits before relying on larger outputs.

The gateway accepts one active run, six starts and up to 240 signed requests per minute. Pending transfers expire after three minutes. The browser polls for up to 15 minutes. In-memory job state is temporary. The underlying application owns durable results. Recovery after a timeout requires checking history. The relay timeout is 105 seconds per call. No automatic run retry or public website session bootstrap is enabled.

Local tests used Node HTTP on loopback to simulate the TLS termination headers, a temporary FastAPI server, synthetic TIFF bytes and a real metadata operation. They did not establish hosted authentication, cloud transfer, model accuracy, successful remote inference, free-tier entitlement or protection from distributed abuse. No hosted session was started.
