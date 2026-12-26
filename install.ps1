[CmdletBinding()]
param([string] $UserDir, [string] $PackageDirectory = (Join-Path $PSScriptRoot 'plugins'), [switch] $ScanOnly)
. (Join-Path $PSScriptRoot 'scripts/environment.ps1')
$game = Find-ApartmentsGame
$plugins = Get-ApartmentsPlugins $UserDir
$operation = if ($ScanOnly) { 'scan' } else { 'install' }
if (-not $ScanOnly) { Assert-ApartmentsGameClosed }
Run-ApartmentsLowPriority {
    Invoke-ApartmentsPython @((Join-Path $PSScriptRoot 'scripts/manage.py'), $operation,
        '--package', $PackageDirectory, '--game', $game, '--plugins', $plugins)
}
