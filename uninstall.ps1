[CmdletBinding(SupportsShouldProcess)]
param([string] $UserDir)
. (Join-Path $PSScriptRoot 'scripts/environment.ps1')
$plugins = Get-ApartmentsPlugins $UserDir
$destination = Join-Path $plugins 'KaraProduction/TurkishApartments'
if (-not (Test-Path -LiteralPath $destination -PathType Container)) { return }
Write-Warning 'Bulldoze apartments belonging to this pack in affected cities before uninstalling. The script removes the plugin files, not city objects.'
if ($PSCmdlet.ShouldProcess($destination, 'Remove manifest-owned Turkish Apartments files')) {
    Assert-ApartmentsGameClosed
    Run-ApartmentsLowPriority {
        Invoke-ApartmentsPython @((Join-Path $PSScriptRoot 'scripts/manage.py'), 'uninstall',
            '--package', (Join-Path $PSScriptRoot 'plugins'), '--game', (Find-ApartmentsGame), '--plugins', $plugins)
    }
}
