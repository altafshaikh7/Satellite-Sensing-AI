# Microsoft Dev Tunnels · private SatQuery rehearsal

**16 December 2026 · private transport verified, Vercel deployment pending.** Temporary, personal, noncommercial testing only. The laptop must stay awake. No anonymous access, production workload or direct forwarding of 8000. The owner has access to the entire isolated operator tenant. Never share this session. Use only data and models cleared for processing through both providers. Do not use the model vault, evaluation data or Demo Kit as public test content.

## What was tested

Microsoft CLI 1.0.2214+1f0bfebb14 on Windows, GitHub authentication, Microsoft Corporation Authenticode and [official WinGet x64 manifest](https://github.com/microsoft/winget-pkgs/tree/master/manifests/m/Microsoft/devtunnel/1.0.2214%2B1f0bfebb14) matched SHA-256 `BBE17882BED44487A9404D04FA12AE46DDAEBE5F51B634D6B57B8BE98CC2842A`. Recheck the release and advisories before a new session. A signature check is not a vulnerability guarantee. Stop on a mismatch.

The actual relay ran on Windows. It contacted the Microsoft HTTPS edge in inc1, then the pinned 8787 gateway and a disposable FastAPI tenant on a private ephemeral loopback port. No operator backend was exposed. A request without a token returned a 302 sign-in redirect. The connect token without a SatQuery signature reached a 403 refusal. Microsoft's proxy preserved Host, Origin, X-Forwarded-Host, HTTPS scheme and Content-Length with both rewrite flags set to unchanged. The edge consumed its authorization header.

With both authentication layers, each fresh proof yielded 204. Status 200. Synthetic GeoTIFF in parts of 3,145,728 and 1,484 bytes returned 202 then 201. Preview 200. Metadata planning 200, submission 201, run 202, polling 202 then 200, one execution. JSON attachment and byte-identical 3,147,212-byte TIFF download both returned 200. The private test resource was removed. No real remote AI job, Vercel function, external phone or large output was verified. No paid feature was activated.

## Limits and trust

- [Microsoft limits](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits#dev-tunnels-limits) list 5 GB per user monthly, 10 tunnels per user, 10 ports per tunnel, 1,000 active connections and 1,500 HTTP requests per minute per port, up to 20 MB/s per tunnel and 16 MB per forwarded web request body. The account showed 5.0 GB. Check actual metering before and after. Do not assume immediate metering or unlimited transfers.
- [Microsoft security](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/security) explains token scopes and TLS termination. A connect token is a bearer credential for this tunnel. The test token lifetime was 24 hours. The relay checks issuer, time window, exact endpoint and connect-only scope as configuration guards. Microsoft verifies token authenticity. The HMAC challenge independently authenticates the gateway before any payload. A request needs the correct site, owner, signature, exact hostname, HTTPS and a fresh nonce. Wrong or expired credentials must fail closed.
- [CLI expiration](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/faq) is inactivity-based. The gateway independently ends after two hours. Its 240 signed requests per minute include proof requests, allowing at most 120 complete exchanges per minute. Six job starts per minute and one active execution. The relay shares a 105 s deadline across proof and request. Poll the running job instead of starting it again.
- [Vercel function limits](https://vercel.com/docs/functions/limitations) include 4.5 MB request/response constraints. The gateway supports 3 MiB upload parts and 32 MiB total per TIFF. Large downloads can fail at Vercel even when Microsoft transfers them correctly. Start small. [Hobby](https://vercel.com/docs/plans/hobby) only. Stop at any payment, upgrade, trial, card, exhausted quota or failed check. Neither provider promises permanent availability.

## Manual commands

Run PowerShell 7 in the original checkout in each terminal. No PowerShell transcript, CLI debug output, shared clipboard, screenshots of credentials or shell-history secrets. Do not use provider inspection on live data. Store two independent fresh 64-character lowercase hex strings in a password manager for this session only. One is the **browser token**, the other the **bridge key**. Use a cryptographic generator. Never reuse the local API credential.

### Common setup in A, B, C and D

~~~powershell
$ErrorActionPreference = 'Stop'
$local = (git rev-parse --show-toplevel)
$main = git worktree list --porcelain | ForEach-Object {
    if ($_ -like 'worktree *') { $path = $_.Substring(9) }
    if ($_ -eq 'branch refs/heads/main') { $path }
}
if (!$main) { throw 'Published main worktree required' }
Set-Location -LiteralPath $main
if ((git branch --show-current) -ne 'main' -or (git status --porcelain)) { throw 'Require clean reviewed main' }
$rt = Join-Path $local '.cache\laptop-qualification-1215'
$env:Path = "$rt\tools\node-v24.24.0-win-x64;" + $env:Path
$dt = Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\Microsoft.devtunnel_Microsoft.Winget.Source_8wekyb3d8bbwe\devtunnel.exe'
$site = 'https://satellite-sensing-ai.vercel.app'
& .\deploy\laptop\verify-tools.ps1 -LocalRepo $local -Tunnel devtunnel
~~~

If signed out, recheck the binary signature and hash before using `& $dt user login -g` and repeating setup. Never substitute an unverified executable.

### A · isolated API only

Skip launching a second API if the qualified process is already running. The next preflight must recognize its exact process. Use an already provisioned isolated store. Never copy a production database into it.

~~~powershell
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { throw 'Existing listener. Check it first.' }
& "$rt\cuda\Scripts\python.exe" -I -B (Resolve-Path .\deploy\laptop\serve.py).Path serve --device cuda
~~~

### C · allocate a fresh private ID before hosting

Use this shell again for hosting. No public port starts during configuration. Keep the displayed ID and bare HTTPS origin for B and D.

~~~powershell
& $dt limits
& .\deploy\laptop\start.ps1 -LocalRepo $local -Isolated -Tunnel devtunnel
& $dt create --expiration 2h
if ($LASTEXITCODE) { throw 'Creation failed' }
$id = Read-Host 'Exact new tunnel ID including cluster suffix'
if ($id -cnotmatch '^[a-z0-9][a-z0-9-]{0,56}[a-z0-9]\.[a-z][a-z0-9]{1,9}$') { throw 'Invalid ID' }
$tunnel = 'https://' + $id.Replace('.', '-8787.') + '.devtunnels.ms'
& $dt port create $id -p 8787 --protocol http --host-header unchanged --origin-header unchanged
if ($LASTEXITCODE) { throw 'Port configuration failed' }
$tunnel
~~~

### D · prepare private relay settings

Use the ID from C. Keep this shell open. The digest printed here goes into B. Only the owner holds the original temporary browser token. Do not print either raw secret.

~~~powershell
$id = Read-Host 'New tunnel ID including cluster suffix'
if ($id -cnotmatch '^[a-z0-9][a-z0-9-]{0,56}[a-z0-9]\.[a-z][a-z0-9]{1,9}$') { throw 'Invalid ID' }
$tunnel = 'https://' + $id.Replace('.', '-8787.') + '.devtunnels.ms'
$browser = Read-Host 'Temporary browser token' -AsSecureString
$bridge = Read-Host 'Independent bridge key' -AsSecureString
function Read-SatQuerySecret([securestring]$Secret) {
    [System.Net.NetworkCredential]::new('', $Secret).Password
}
if ((Read-SatQuerySecret $browser) -cnotmatch '^[0-9a-f]{64}$' -or
    (Read-SatQuerySecret $bridge) -cnotmatch '^[0-9a-f]{64}$' -or
    (Read-SatQuerySecret $browser) -ceq (Read-SatQuerySecret $bridge)) { throw 'Use separate random hex credentials' }
$digest = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData(
    [Text.Encoding]::ASCII.GetBytes((Read-SatQuerySecret $browser)))).ToLowerInvariant()
$digest
~~~

### B · start the gateway

~~~powershell
& .\deploy\laptop\start.ps1 -LocalRepo $local -Isolated -Tunnel devtunnel -ApprovedSession
~~~

Enter the exact site from common setup, the exact HTTPS origin from C without a trailing slash, the SHA-256 digest from D and the separate bridge key. Wait for the gateway ready message. Never use the inspect URL, a wildcard, a different port or a hostname supplied by a browser client.

### C · check the listener and host only 8787

~~~powershell
& .\deploy\laptop\verify-tools.ps1 -LocalRepo $local -Tunnel devtunnel
$state = (& $dt show $id --json | ConvertFrom-Json).tunnel
if ($LASTEXITCODE -or $state.tunnelId -cne $id -or $state.hostConnections -ne 0 -or
    $state.accessControl.Count -ne 0 -or $state.ports.Count -ne 1 -or
    $state.ports[0].portNumber -ne 8787 -or $state.ports[0].protocol -ne 'http' -or
    $state.ports[0].headerOptionDescription -notlike '*Host:unchanged, Origin:unchanged*') { throw 'Require one fresh private unchanged HTTP port' }
$listener = @(Get-NetTCPConnection -State Listen -LocalPort 8787)
if ($listener.Count -ne 1 -or $listener[0].LocalAddress -ne '127.0.0.1' -or
    (Get-Process -Id $listener[0].OwningProcess).Path -ne "$rt\tools\node-v24.24.0-win-x64\node.exe") { throw 'Wrong gateway listener' }
if ((curl.exe --noproxy '*' -sS -o NUL -w '%{http_code}' http://127.0.0.1:8787/api/status) -ne '403') { throw 'Unsigned traffic must fail' }
& $dt host $id
~~~

Check the displayed HTTPS endpoint matches the origin exactly, ignoring only its final slash. Never add anonymous access or forward 8000. Watch B and stop C immediately if B exits.

### D · verify the private boundary before Vercel

~~~powershell
$connect = (& $dt token $id --scopes connect --json | ConvertFrom-Json).token
if ($LASTEXITCODE -or !$connect) { throw 'Connect-only token unavailable' }
$check = @'
import {relay} from './apps/web/api/relay.mjs'
import {devTunnelHeaders,laptopConfig} from './apps/web/lib/laptop.mjs'
let data=''
for await (const part of process.stdin) data+=part
const {owner,...env}=JSON.parse(data)
const cfg=laptopConfig(env)
const headers=devTunnelHeaders(cfg,env.SATQUERY_DEVTUNNEL_TOKEN)
if (!cfg || !headers) throw Error('Check tunnel identity, connect scope and expiry')
for (const h of [{},headers]) {
  const response=await fetch(cfg.tunnel+'/api/status',{headers:h,redirect:'manual',signal:AbortSignal.timeout(15000)})
  if (h===headers ? response.status!==403 : ![302,401,403].includes(response.status)) throw Error('Unexpected private access result')
  await response.body?.cancel()
}
const request=new Request(cfg.site+'/api/status',{headers:{origin:cfg.site,'x-satquery-request':'1',authorization:'Bearer '+owner}})
const result=await relay(request,env)
if(result.status!==200 || !(await result.json()).model_execution_available) throw Error('Signed status unavailable')
console.log('Private edge, gateway proof and signed status passed')
'@
@{SATQUERY_SITE=$site; SATQUERY_LAPTOP=$tunnel; SATQUERY_TUNNEL='devtunnel'
  SATQUERY_CLIENT_HASHES=$digest; SATQUERY_BRIDGE=(Read-SatQuerySecret $bridge)
  SATQUERY_DEVTUNNEL_TOKEN=$connect; owner=(Read-SatQuerySecret $browser)} |
  ConvertTo-Json -Compress | node --input-type=module --eval $check
if ($LASTEXITCODE) { throw 'Stop C and B. Do not deploy.' }
~~~

### D · configure the existing Vercel project

Only proceed with the reviewed source, after the private smoke check, account review and approval for the owner demo. The CLI flag `--prod` means the Vercel Production environment for this temporary personal test. It does not grant scientific or operational production approval. This publishes the web UI. The API remains owner-only. Do not deploy if the UI itself must be private and appropriate platform access controls are unavailable.

Verify scope `altaf-shaikh2`, project `satellite-sensing-ai`, Hobby, no Git connection, exact site, Other framework, Node 24.x, root `apps/web`, install `npm ci`, build `npm run build && node static-export.mjs`, output `out`. Decline environment downloads, Git connections and project creation. Never deploy from the full checkout.

~~~powershell
function Invoke-SatQueryVercel {
    & npx.cmd --yes vercel@69.2.0 @args --scope altaf-shaikh2
    if ($LASTEXITCODE) { throw 'Vercel command failed' }
}
Invoke-SatQueryVercel project inspect satellite-sensing-ai
$stage = Join-Path $env:TEMP ('satquery-web-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $stage | Out-Null
git archive --format=zip --output="$stage/web.zip" HEAD apps/web
if ($LASTEXITCODE) { throw 'Web export failed' }
Expand-Archive "$stage/web.zip" "$stage/source"
Set-Location "$stage/source"
Invoke-SatQueryVercel link --project satellite-sensing-ai
$link = Get-Content .vercel/project.json -Raw | ConvertFrom-Json
if ($link.projectName -ne 'satellite-sensing-ai') { throw 'Check project link' }
Invoke-SatQueryVercel env ls production
~~~

Check only the intended laptop variables exist. Neither SATQUERY_SPACE nor SATQUERY_HF_TOKEN may be set. Use the Vercel dashboard to remove stale conflicting settings after review. Do not put the connect token or HMAC key into NEXT_PUBLIC variables. The helper uses the pinned cached CLI and writes exact values to stdin without a trailing newline. It never places credentials in process arguments. This is for a dedicated demo project. It replaces existing values for those seven Production keys.

~~~powershell
$cache = npm.cmd config get cache
$cli = @(Get-ChildItem -Path "$cache/_npx/*/node_modules/vercel/package.json" |
    Where-Object { (Get-Content -Raw $_.FullName | ConvertFrom-Json).version -eq '69.2.0' })
if ($cli.Count -ne 1) { throw 'Require one reviewed Vercel 69.2.0 installation' }
$entry = Join-Path $cli[0].DirectoryName 'dist/vc.js'
function Set-SatQueryProductionValue([string]$Name,[string]$Type,[string]$Value) {
    if (!$Value -or $Value -match '[\r\n]') { throw 'Invalid setting' }
    $psi = [Diagnostics.ProcessStartInfo]::new((Get-Command node.exe).Source)
    $psi.WorkingDirectory = $PWD.Path
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true
    $psi.StandardInputEncoding = [Text.UTF8Encoding]::new($false)
    foreach ($arg in @($entry,'env','add',$Name,'--scope','altaf-shaikh2','--environment','production','--type',$Type,'--force','--yes')) {
        $psi.ArgumentList.Add($arg)
    }
    $proc = [Diagnostics.Process]::Start($psi)
    try {
        $proc.StandardInput.Write($Value)
        $proc.StandardInput.Close()
        $proc.WaitForExit()
        if ($proc.ExitCode) { throw "Failed to set $Name" }
    } finally { $proc.Dispose() }
}
Set-SatQueryProductionValue NEXT_PUBLIC_SATQUERY_RELAY config '1'
Set-SatQueryProductionValue SATQUERY_SITE config $site
Set-SatQueryProductionValue SATQUERY_TUNNEL config 'devtunnel'
Set-SatQueryProductionValue SATQUERY_LAPTOP config $tunnel
Set-SatQueryProductionValue SATQUERY_CLIENT_HASHES secret $digest
Set-SatQueryProductionValue SATQUERY_BRIDGE secret (Read-SatQuerySecret $bridge)
Set-SatQueryProductionValue SATQUERY_DEVTUNNEL_TOKEN secret $connect
Invoke-SatQueryVercel env ls production
~~~

Verify all seven names and three hidden secrets. Only after that review run the manual deployment.

~~~powershell
Invoke-SatQueryVercel --prod
~~~

### External acceptance and shutdown

On a separate device using mobile data, check the exact site URL. Before logging in, test refusal with an invalid browser token. In Settings → Advanced operator connection enter only the temporary browser token. Reloading needs reconnection. Use a disposable TIFF first. Check preview, metadata, polling, report JSON, original download and disconnect. Then, only with processing clearance, verify five real model IDs, image order, answers, mask and overlay against the corresponding traces. Check automatic Workspace and multispectral outputs. Stop on provider HTML, redirects of token-bearing traffic, 413, 429 or timeout. Inspect history before retry. A successful status, metadata job or static page cannot verify neural inference.

1. Stop C with Ctrl+C first. Delete **only this newly created** tunnel by its ID, checking it before confirming. Never use delete-all.
2. Stop B, then A if started for this demo. Close the browser session. Remove the temporary deployment and stale secrets from the dedicated Vercel project, including old deployments that retain configuration. Do not delete the project. Destroy the session credentials and close D.
3. Generate a new private tunnel and independent secrets for every session. A changed URL or secret requires another manual deployment. The relay and launcher refuse incompatible providers. Switching back requires removal of SATQUERY_DEVTUNNEL_TOKEN.

~~~powershell
# In C, after Ctrl+C
& $dt show $id
& $dt delete $id
& $dt limits
~~~

## Recheck source changes

~~~powershell
# From reviewed main with common setup
node --test apps/web/relay.test.mjs deploy/laptop/gateway.test.mjs deploy/laptop/boundary.test.mjs
& "$local\.venv\Scripts\python.exe" -B -m pytest -p no:cacheprovider -q deploy/laptop --tb=short
~~~

The normal test suite emulates provider termination. The private HTTPS operator checks above are separate. See [Microsoft CLI](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/cli-commands), [development-only scope](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/overview), [Vercel environment commands](https://vercel.com/docs/cli/env) and [the prior Cloudflare profile](CLOUDFLARE_QUICK_TUNNEL.md).
