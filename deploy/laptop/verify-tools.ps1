# Read-only. Never download, install, update, or start a tunnel here.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$LocalRepo)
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
