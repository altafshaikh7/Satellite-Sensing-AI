# No listener unless the active backend, public advisory checks and explicit approval pass.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$LocalRepo,
    [switch]$Isolated,
    [switch]$ApprovedSession
)
$ErrorActionPreference = 'Stop'
$LocalRepo = (Resolve-Path -LiteralPath $LocalRepo).Path
$listener = @(Get-NetTCPConnection -State Listen -LocalPort 8000)
if ($listener.Count -ne 1 -or $listener[0].LocalAddress -ne '127.0.0.1') {
    throw 'Require one IPv4 loopback backend on 8000.'
}
$processId = $listener[0].OwningProcess
$process = Get-CimInstance Win32_Process -Filter "ProcessId = $processId"
$store = $LocalRepo
$checkOptions = @()
if ($Isolated) {
    & (Join-Path $PSScriptRoot 'verify-tools.ps1') -LocalRepo $LocalRepo
    $runtime = Join-Path $LocalRepo '.cache\laptop-qualification-1215'
    $store = Join-Path $runtime 'session'
    $expected = Join-Path $runtime 'cuda\Scripts\python.exe'
    $script = Join-Path $PSScriptRoot 'serve.py'
    $command = $process.CommandLine.Replace('/', '\')
    $pattern = '\s-I\s+-B\s+"?' + [regex]::Escape($script) + '"?\s+serve\s+--device\s+(cuda|cpu)\s*$'
    if ($command -notmatch $pattern) { throw 'Require the qualified API launcher and dedicated operator store.' }
    $checkOptions = @('--isolated')
    $owner = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    foreach ($dir in @($runtime, (Join-Path $LocalRepo '.cache\sq126'), $store,
                       (Join-Path $store 'secrets'), (Join-Path $store 'secrets\access-token.txt'))) {
        $acl = Get-Acl -LiteralPath $dir
        foreach ($rule in $acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier])) {
            if ($rule.AccessControlType -eq 'Allow' -and
                $rule.IdentityReference.Value -notin @($owner,'S-1-5-18','S-1-5-32-544')) {
                throw 'Unexpected access to the private runtime. Review Windows permissions.'
            }
        }
    }
} else {
    $expected = Join-Path $LocalRepo '.cache\gpu-env\Scripts\python.exe'
    if ($ApprovedSession -or $process.CommandLine -notmatch 'backend\.app\.local\s+serve' -or
        $process.CommandLine -match '--config') {
        throw 'Original store is check-only. Use the isolated launcher for approved sessions.'
    }
}
if ($process.ExecutablePath -ne $expected -and (Get-Process -Id $process.ParentProcessId).Path -ne $expected) {
    throw 'Unexpected Python interpreter.'
}
if ($env:NODE_USE_ENV_PROXY -or $env:NODE_OPTIONS -or $env:NODE_TLS_REJECT_UNAUTHORIZED -eq '0') {
    throw 'Use a clean Node process with default TLS validation and no proxy injection.'
}
Push-Location -LiteralPath (Join-Path $PSScriptRoot '..\..')
try {
    # Private local credential is read by Node only. Never put it on the command line.
    $env:SQ_LOCAL_ROOT = $store
    $readiness = @'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { gateway, preflight } from './deploy/laptop/gateway.mjs'
const token = readFileSync(join(process.env.SQ_LOCAL_ROOT,'secrets','access-token.txt'),'utf8').trim()
const models = await preflight(token)
console.log('Authentication and approved inventory:',models.join(', '))
'@
    $readiness | node --input-type=module
    if ($LASTEXITCODE) { throw 'Backend preflight failed' }
    npm.cmd --prefix apps/web audit --registry=https://registry.npmjs.org
    if ($LASTEXITCODE) { throw 'Frontend dependency review failed' }
    & $expected -I -B deploy/laptop/check.py $LocalRepo @checkOptions
    if ($LASTEXITCODE) { throw 'BLOCKED. Do not open the tunnel.' }
    if (-not $ApprovedSession) { Write-Output 'Check only. No gateway started.'; return }
    if ($env:SATQUERY_BRIDGE -or $env:SATQUERY_HF_TOKEN -or $env:SATQUERY_SPACE) {
        throw 'Use a clean session without existing relay credentials.'
    }
    $env:SATQUERY_SITE = Read-Host 'Exact production https://...vercel.app origin'
    $env:SATQUERY_LAPTOP = Read-Host 'Exact assigned https://...ngrok-free.app or .dev origin'
    $env:SATQUERY_CLIENT_HASHES = Read-Host 'SHA-256 hex of the temporary owner token'
    $bridge = Read-Host 'Separate relay signing key (64 lowercase hex)' -AsSecureString
    try {
        $env:SATQUERY_BRIDGE = [System.Net.NetworkCredential]::new('', $bridge).Password
        $serve = @'
const server = gateway(process.env,token)
delete process.env.SATQUERY_BRIDGE
server.listen(8787,'127.0.0.1',()=>console.log('Loopback gateway ready on 8787 for up to two hours.'))
setTimeout(()=>{server.close();server.closeAllConnections()},7200000).unref()
'@
        ($readiness + [Environment]::NewLine + $serve) | node --input-type=module
        if ($LASTEXITCODE) { throw 'Gateway stopped with an error' }
    } finally {
        $env:SATQUERY_BRIDGE = $null
        $bridge.Dispose()
    }
} finally {
    $env:SQ_LOCAL_ROOT = $null
    Pop-Location
}
