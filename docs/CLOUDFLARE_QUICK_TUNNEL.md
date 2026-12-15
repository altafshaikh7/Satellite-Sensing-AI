# Cloudflare Quick Tunnel for an owner-only laptop rehearsal

**15 December 2026. Local checks VERIFIED. External use BLOCKED pending explicit approval.** Use this guide instead of the ngrok steps for a temporary development demonstration. No tunnel or Vercel deployment was created during qualification. The old ngrok check is still enforced in its own mode.

[Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) provide a free, random HTTPS hostname without buying a domain, signing in or providing billing details. This is a development service without an uptime guarantee. It supports 200 simultaneous in-flight requests, returns 429 above that limit and does not support SSE. SatQuery uses polling. Do not infer unlimited traffic, permanent URLs, production eligibility or lifetime availability. The URL expires when the process ends. Each new URL requires a new pin, new credentials and a new Vercel deployment.

Use the existing laptop, internet connection and a personal, noncommercial [Hobby project](https://vercel.com/docs/plans/hobby) only. Confirm account limits and stop at any payment, trial, card or plan upgrade prompt. Hosting spend for this rehearsal was zero. The laptop must remain awake. Both providers terminate HTTPS. Only use content and models cleared for this processing. No private datasets, private history, sensitive filenames, credentials or model packages may be uploaded. The temporary operator can see and change the entire dedicated operator store.

## Before opening any public route

Use PowerShell 7. Open each terminal in the original local project directory containing the qualified environments. Run this first block in each. It locates the separate published main checkout. Do not operate from the historical branch.

```powershell
$ErrorActionPreference = 'Stop'
$local = (git rev-parse --show-toplevel)
$main = git worktree list --porcelain | ForEach-Object {
    if ($_ -like 'worktree *') { $path = $_.Substring(9) }
    if ($_ -eq 'branch refs/heads/main') { $path }
}
if (-not $main) { throw 'Published checkout missing' }
Set-Location -LiteralPath $main
$runtime = Join-Path $local '.cache\laptop-qualification-1215'
$env:Path = "$runtime\tools\node-v24.24.0-win-x64;" + $env:Path
$python = Join-Path $runtime 'cuda\Scripts\python.exe'
$launcher = (Resolve-Path '.\deploy\laptop\serve.py').Path
& .\deploy\laptop\verify-tools.ps1 -LocalRepo $local -Tunnel cloudflare
```

Verify the [official Windows AMD64 release](https://github.com/cloudflare/cloudflared/releases/tag/2026.12.0) before use. Installed version 2026.12.0 matched the release size 55,584,112 bytes, SHA-256 d0e5ea55d46d0d28e5b55029f5a960b08751594634eb75e43652aeeb0082bcba and valid Cloudflare, Inc. Authenticode signature. Recheck current [security notices](https://github.com/cloudflare/cloudflared/security/advisories) and release status before an approved session. Stop and requalify any changed binary. Do not disable Defender, recover blocked files or override agent settings. The check refuses existing tunnel overrides and conflicting configuration files. Use a clean Windows profile if needed. Preserve existing configs.

### Terminal A — qualified backend

When ready to switch, stop the original API with Ctrl+C in its own terminal. Do not kill an unknown listener. Keep the separate prepared operator store. The original launcher remains available for later local use.

```powershell
if (Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue) { throw '8000 in use' }
& $python -I -B $launcher serve --device cuda
```

Use `--device cpu` explicitly for CPU instead. This API is loopback only. Never tunnel port 8000.

### Terminal B — check only

```powershell
$code = curl.exe --noproxy '*' -sS -o NUL -w '%{http_code}' http://127.0.0.1:8000/api/status
if ($code -ne '401') { throw 'Unexpected authentication boundary' }
& .\deploy\laptop\start.ps1 -LocalRepo $local -Isolated -Tunnel cloudflare
```

Checks include the approved process, ACLs, local authentication, five available models, npm audit and both locked Python installations. Stop on failure. The old running launcher must be refused. Prepare two independent 32-byte random secrets using the [credential generation and digest blocks](TEMPORARY_LAPTOP_GATEWAY.md#only-after-the-checks-pass-and-the-owner-approves). Use only those two credential blocks from that section. Store the token and signing key separately. Never type a secret as a command argument.

## Only after owner approval for the tunnel and Vercel

First obtain the exact single-label production HTTPS origin of a dedicated Hobby project. Confirm `apps/web` as Root Directory, Other framework, patched Node 24.x, install `npm ci`, build `npm run build && node static-export.mjs`, output `out`. Use the existing vercel.json rewrites and 120-second function setting. No automatic deployments or previews. Use only reviewed main source. If the project has no confirmed production hostname, provision the project first and confirm it before granting access.

### Terminal B — reserve the gateway

```powershell
& .\deploy\laptop\start.ps1 -LocalRepo $local -Isolated -Tunnel cloudflare -ApprovedSession
```

Enter the exact Vercel origin, owner token SHA-256 hex and separate bridge key when prompted. Wait for **Locked on loopback 8787**. The gateway denies all traffic until you paste the newly assigned origin. You have five minutes to complete the next step. The gateway never starts a tunnel by itself.

### Terminal C — approved public tunnel only

```powershell
$listener = @(Get-NetTCPConnection -State Listen -LocalPort 8787)
if ($listener.Count -ne 1 -or $listener[0].LocalAddress -ne '127.0.0.1') { throw 'Require the loopback gateway' }
$node = Join-Path $runtime 'tools\node-v24.24.0-win-x64\node.exe'
if ((Get-Process -Id $listener[0].OwningProcess).Path -ne $node) { throw 'Unexpected listener' }
$code = curl.exe --noproxy '*' -sS -o NUL -w '%{http_code}' http://127.0.0.1:8787/api/status
if ($code -ne '403') { throw 'Unsigned request must fail' }
& .\deploy\laptop\verify-tools.ps1 -LocalRepo $local -Tunnel cloudflare
& 'C:\Program Files (x86)\cloudflared\cloudflared.exe' tunnel --no-autoupdate --metrics 127.0.0.1:0 --no-chunked-encoding --url http://127.0.0.1:8787
```

Copy only the exact HTTPS origin printed by this process into Terminal B. No trailing slash, port or path. Do not obtain the hostname from another person or a browser request. Wait for the ready message. If pinning fails, stop C immediately. A running session cannot switch host. Do not set a Host override, use debug logging, forward credentials or use a wildcard. The [HTTP origin setting](https://developers.cloudflare.com/tunnel/advanced/origin-parameters/#disablechunkedencoding) requests fixed-length transport. The gateway still rejects unsupported framing. The application sends 3 MiB upload pieces up to 32 MiB per TIFF. These are distinct from HTTP transfer encoding.

### Terminal D — Vercel and smoke checks

After approval check that an unsigned HTTPS request is denied. No real data should be transferred until this and signed synthetic checks succeed.

```powershell
$tunnel = Read-Host 'Same exact HTTPS origin from Terminal C'
if ($tunnel -cnotmatch '^https://[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.trycloudflare\.com$') { throw 'Invalid hostname' }
if ((curl.exe -sS -o NUL -w '%{http_code}' "$tunnel/api/status") -ne '403') { throw 'Review tunnel response' }
```

Use the project's Production environment only. The table is the complete laptop profile. Leave SATQUERY_SPACE and SATQUERY_HF_TOKEN unset. Never configure the local bearer in the cloud.

| Variable | Value |
|---|---|
| NEXT_PUBLIC_SATQUERY_RELAY | 1, the only public flag |
| SATQUERY_TUNNEL | cloudflare |
| SATQUERY_LAPTOP | Exact origin from Terminal C pinned in B |
| SATQUERY_SITE | Same exact HTTPS Vercel production origin as B |
| SATQUERY_CLIENT_HASHES | One SHA-256 digest of the temporary browser token, secret |
| SATQUERY_BRIDGE | Independent signing key, secret |

Set the two secrets in Vercel's dashboard as sensitive Production variables. For a manual CLI deployment, use a fresh folder containing only the committed web subtree. Confirm the selected project already uses the root directory above. The CLI commands are for the owner and were not run during testing. They require an authenticated account, network and a reviewed CLI. Do not accept a paid plan, automatic project creation or environment download.

```powershell
if ((git branch --show-current) -ne 'main' -or (git status --porcelain)) { throw 'Require reviewed clean main' }
$stage = Join-Path $env:TEMP ('satquery-web-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stage | Out-Null
git archive --format=zip --output="$stage\web.zip" HEAD apps/web
if ($LASTEXITCODE) { throw 'Export failed' }
Expand-Archive -LiteralPath "$stage\web.zip" -DestinationPath "$stage\source"
Set-Location -LiteralPath "$stage\source"
$project = Read-Host 'Exact existing personal Hobby project name'
$site = Read-Host 'Exact HTTPS Vercel origin used in Terminal B'
if ($site -cnotmatch '^https://[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.vercel\.app$') { throw 'Invalid Vercel host' }
function Invoke-SatQueryVercel {
    & npx.cmd --yes vercel@69.2.0 @args
    if ($LASTEXITCODE) { throw 'Vercel command failed. Stop and review.' }
}
Invoke-SatQueryVercel login
Invoke-SatQueryVercel link --project $project
Invoke-SatQueryVercel env ls production
```

Confirm the selected account and project. For first configuration use these commands only for missing non-secret entries. For an existing variable use `env update` in place of `env add`. Confirm the two dashboard secrets are present and all six entries match the current session before running the last command.

```powershell
Invoke-SatQueryVercel env add NEXT_PUBLIC_SATQUERY_RELAY --environment production --type config --value 1
Invoke-SatQueryVercel env add SATQUERY_TUNNEL --environment production --type config --value cloudflare
Invoke-SatQueryVercel env add SATQUERY_LAPTOP --environment production --type config --value $tunnel
Invoke-SatQueryVercel env add SATQUERY_SITE --environment production --type config --value $site
Invoke-SatQueryVercel --prod
```

[Environment commands](https://vercel.com/docs/cli/env) · [Project linking](https://vercel.com/docs/cli/link) · [Production deployment](https://vercel.com/docs/cli/deploy)

The relay verifies a fresh HMAC proof before each request. A wrong key, stale challenge, redirect, incorrect host or unavailable tunnel fails closed. HTTPS, exact Origin, request MAC, timestamp, nonce, owner digest, endpoint allowlist and body checks remain mandatory. Proof and application requests both consume the 240/minute gateway allowance. Expect at most 120 complete exchanges per minute and six job starts per minute. The relay shares a 105-second deadline across both hops. Handle 429 by pausing. Do not weaken security if Cloudflare returns an interstitial, changes headers or rejects traffic.

Open Settings on mobile data. Reject an invalid token first. Connect with the temporary browser token. Use a synthetic TIFF to check preview, metadata, polling and report retrieval. Test disconnect and refusal before sending approved data. Confirm all five specialist identities and authorized downloads remotely before claiming external success. Large response limits and provider headers still require live verification.

Stop Terminal C first, then B and A with Ctrl+C. Stop C immediately if B exits or its two-hour session expires. Disable the hosted deployment, remove stale URLs and rotate both secrets. Each restart needs a new hostname, pin, Production configuration and deployment. Never reconnect an old deployment to a new session.
