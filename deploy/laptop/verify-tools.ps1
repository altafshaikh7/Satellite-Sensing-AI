# Read-only. Never download, install, update, or start a tunnel here.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$LocalRepo,
    [ValidateSet('ngrok','cloudflare','devtunnel')][string]$Tunnel = 'ngrok'
)
$ErrorActionPreference = 'Stop'
function Resolve-Application([string]$Name) {
    $active = Get-Command -Name $Name
    if ($active.CommandType -ne 'Application') { throw "Expected an executable for $Name." }
    return [IO.Path]::GetFullPath($active.Source)
}
$runtime = Join-Path (Resolve-Path -LiteralPath $LocalRepo).Path '.cache\laptop-qualification-1215'
$node = Join-Path $runtime 'tools\node-v24.24.0-win-x64\node.exe'
if ((Resolve-Application node) -ne $node -or
    (Resolve-Application npm.cmd) -ne (Join-Path (Split-Path $node) 'npm.cmd') -or
    (Get-FileHash -LiteralPath $node).Hash -ne '48D1892809AC34D21AED7B21B3FBF6D6A4273B34A6637215E02F2D8FCEFCB38E' -or
    (Get-AuthenticodeSignature -LiteralPath $node).Status -ne 'Valid') {
    throw 'Require the reviewed Windows Node 24.24.0 release first on PATH.'
}
Write-Output 'Verified isolated Node runtime.'
if ($Tunnel -eq 'devtunnel') {
    $exe = Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\Microsoft.devtunnel_Microsoft.Winget.Source_8wekyb3d8bbwe\devtunnel.exe'
    $sig = Get-AuthenticodeSignature -LiteralPath $exe
    if ($sig.Status -ne 'Valid' -or
        $sig.SignerCertificate.GetNameInfo('SimpleName',$false) -ne 'Microsoft Corporation' -or
        (Get-FileHash -LiteralPath $exe).Hash -ne 'BBE17882BED44487A9404D04FA12AE46DDAEBE5F51B634D6B57B8BE98CC2842A') {
        throw 'BLOCKED. Review Microsoft Dev Tunnels signer and WinGet release hash.'
    }
    if (Get-ChildItem Env: | Where-Object Name -Match '^(DEVTUNNEL|TUNNEL_|TUNNELS_|SATQUERY_DEVTUNNEL_)') {
        throw 'Require a clean operator process. Connect credentials belong only in the relay.'
    }
    $version = & $exe --version
    if ($LASTEXITCODE -or $version -cnotcontains 'Tunnel CLI version: 1.0.2214+1f0bfebb14' -or
        -not ($version -cmatch '^Tunnel service URI\s*:\s*https://global\.rel\.tunnels\.api\.visualstudio\.com/$')) {
        throw 'BLOCKED. Check the reviewed CLI version and Microsoft service.'
    }
    $identity = & $exe user show 2>&1
    if ($LASTEXITCODE -or -not ($identity -match 'using GitHub')) { throw 'Require GitHub login via devtunnel user login -g.' }
    Write-Output 'Verified Microsoft Dev Tunnels 1.0.2214 and GitHub login. No tunnel started.'
    return
}
if ($Tunnel -eq 'cloudflare') {
    $cf = 'C:\Program Files (x86)\cloudflared\cloudflared.exe'
    $sig = Get-AuthenticodeSignature -LiteralPath $cf
    if ($sig.Status -ne 'Valid' -or
        $sig.SignerCertificate.GetNameInfo('SimpleName',$false) -ne 'Cloudflare, Inc.' -or
        (Get-FileHash -LiteralPath $cf).Hash -ne 'D0E5EA55D46D0D28E5B55029F5A960B08751594634EB75E43652AEEB0082BCBA') {
        throw 'BLOCKED. Review Cloudflare publisher, version and release checksum.'
    }
    if (Get-ChildItem Env: | Where-Object Name -Match '^(TUNNEL_|CLOUDFLARED_|QUICK_TUNNEL_)') {
        throw 'BLOCKED. Use a clean shell without tunnel overrides.'
    }
    foreach ($dir in '.cloudflared','.cloudflare-warp','cloudflare-warp') {
        foreach ($file in 'config.yml','config.yaml') {
            if (Test-Path -LiteralPath (Join-Path $HOME "$dir\$file")) {
                throw 'BLOCKED. Quick Tunnel requires a clean profile. Preserve existing configurations.'
            }
        }
    }
    $version = & $cf --version
    if ($LASTEXITCODE -or $version -notmatch '^cloudflared version 2026\.12\.0 \(built .+\)$') {
        throw 'BLOCKED. Cloudflared version mismatch.'
    }
    Write-Output 'Verified Cloudflared 2026.12.0 for temporary tests only. No tunnel started.'
    return
}
$agent = @(Get-AppxPackage -Name 'ngrok.ngrok')
$aliasPath = Join-Path $env:LOCALAPPDATA 'Microsoft\WindowsApps\ngrok.exe'
if ($agent.Count -ne 1 -or $agent[0].SignatureKind -ne 'Store' -or $agent[0].Status -ne 'Ok' -or
    [version]$agent[0].Version -lt [version]'3.39.14.0' -or
    (Resolve-Application ngrok.exe) -ne $aliasPath) {
    throw 'BLOCKED. Require a security-reviewed Microsoft Store ngrok release 3.39.14 or newer and its Windows app alias.'
}
$version = & $aliasPath version
if ($LASTEXITCODE -or $version -notmatch ('^ngrok version ' + [regex]::Escape(([version]$agent[0].Version).ToString(3)) + '(-msix-stable)?$')) {
    throw 'Store agent identity mismatch. Review the installed agent before use.'
}
& $aliasPath config check *> $null
if ($LASTEXITCODE) { throw 'Private ngrok configuration failed verification.' }
Write-Output 'Local tool checks passed. Account entitlement and tunnel approval are separate.'
