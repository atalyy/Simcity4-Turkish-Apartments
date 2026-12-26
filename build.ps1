[CmdletBinding()]
param(
    [string] $Blender,
    [string[]] $Building,
    [string] $OutputDirectory = (Join-Path $PSScriptRoot 'plugins')
)
. (Join-Path $PSScriptRoot 'scripts/environment.ps1')
$game = Find-ApartmentsGame
if (-not $Blender) {
    $portable = Join-Path $env:LOCALAPPDATA 'SC4-Turkish-Apartments/blender-4.3.2-windows-x64/blender.exe'
    $command = Get-Command blender -EA SilentlyContinue
    $Blender = if ($command) { $command.Source } elseif (Test-Path -LiteralPath $portable) { $portable }
    else { throw 'Provide Blender 4.3+ with -Blender or put blender on PATH.' }
}
$OutputDirectory = [IO.Path]::GetFullPath($OutputDirectory)
$pilot = '04-yildiz'
$legacy = @($Building | Where-Object { $_ -and $_ -ne $pilot })
$includePilot = (-not $Building) -or ($Building -contains $pilot)
$renderPath = Join-Path $PSScriptRoot 'local/yildiz-production'
$selection = @()
foreach ($name in $Building) { if ($name) { $selection += @('--building', $name) } }
if (-not $selection.Count) { $selection = @('--all') }
Run-ApartmentsLowPriority {
    if ($includePilot) {
        & $Blender --background --factory-startup --threads 1 --python-exit-code 3 --python (Join-Path $PSScriptRoot 'scripts/render_bat.py') -- --output $renderPath --source (Join-Path $PSScriptRoot 'assets/models/04-yildiz-bat.blend') --old (Join-Path $PSScriptRoot 'assets/models/04-yildiz.blend')
        if ($LASTEXITCODE -ne 0) { throw "BAT render failed: $LASTEXITCODE." }
        $selection += @('--bat-frames', $renderPath)
    }
    if (-not $Building -or $legacy.Count) {
        $legacySelection = @()
        if ($legacy.Count) {
            foreach ($name in $legacy) { $legacySelection += @('--building', $name) }
        } else {
            $legacySelection = @('--all', '--skip-bat')
        }
        & $Blender --background --factory-startup --threads 1 --python-exit-code 3 --python (Join-Path $PSScriptRoot 'scripts/model_blender.py') -- --root $PSScriptRoot @legacySelection
        if ($LASTEXITCODE -ne 0) { throw "Blender failed: $LASTEXITCODE." }
    }
    Invoke-ApartmentsPython (@((Join-Path $PSScriptRoot 'scripts/package_buildings.py'), '--root', $PSScriptRoot,
        '--output', $OutputDirectory) + $selection)
    Invoke-ApartmentsPython @((Join-Path $PSScriptRoot 'scripts/verify.py'), '--package', $OutputDirectory,
        '--game', $game, '--plugins', (Get-ApartmentsPlugins))
}
