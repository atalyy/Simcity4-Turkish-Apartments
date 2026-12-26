$ErrorActionPreference = 'Stop'

function Find-ApartmentsGame {
    $steamRoots = @(
        (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue).SteamPath
        (Get-ItemProperty 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam' -ErrorAction SilentlyContinue).InstallPath
    ) | Where-Object { $_ } | Select-Object -Unique
    foreach ($steam in $steamRoots) {
        $libraries = @($steam)
        $libraryFile = Join-Path $steam 'steamapps/libraryfolders.vdf'
        if (Test-Path -LiteralPath $libraryFile -PathType Leaf) {
            $vdf = Get-Content -LiteralPath $libraryFile -Raw
            foreach ($match in [regex]::Matches($vdf, '(?im)^\s*"path"\s*"([^"]+)"')) {
                $libraries += $match.Groups[1].Value.Replace('\\', '\')
            }
        }
        foreach ($lib in ($libraries | Select-Object -Unique)) {
            $aps = Join-Path $lib 'steamapps'
            $acf = Join-Path $aps 'appmanifest_24780.acf'
            if (-not (Test-Path -LiteralPath $acf -PathType Leaf)) { continue }
            $raw = Get-Content -LiteralPath $acf -Raw
            $gameName = [regex]::Match($raw, '(?im)^\s*"installdir"\s*"([^"]+)"')
            if (-not $gameName.Success) { continue }
            $game = Join-Path (Join-Path $aps 'common') $gameName.Groups[1].Value
            $executable = Join-Path $game 'Apps/SimCity 4.exe'
            if (Test-Path -LiteralPath $executable -PathType Leaf) {
                $item = Get-Item -LiteralPath $executable
                if ($item.VersionInfo.FileVersion -ne '1.1.641.0') {
                    throw "Expected Steam 1.1.641.0; found $($item.VersionInfo.FileVersion)."
                }
                return (Get-Item -LiteralPath $game).FullName
            }
        }
    }
    throw 'Steam AppID 24780 was not located.'
}

function Get-ApartmentsPlugins([string] $UserDir) {
    if (-not $UserDir) {
        $docs = [Environment]::GetFolderPath('MyDocuments')
        if (-not $docs) { throw 'Windows did not return the Documents folder.' }
        $UserDir = Join-Path $docs 'SimCity 4'
    }
    return Join-Path ([IO.Path]::GetFullPath($UserDir)) 'Plugins'
}

function Assert-ApartmentsGameClosed {
    if (Get-Process -Name 'SimCity 4' -ErrorAction SilentlyContinue) {
        throw 'Close SimCity 4 before changing its Plugins.'
    }
}

function Run-ApartmentsLowPriority([scriptblock] $Action) {
    $shell = Get-Process -Id $PID
    $priority = $shell.PriorityClass
    $oldPythonPath = $env:PYTHONPATH
    $deps = Join-Path $env:LOCALAPPDATA 'SC4-Turkish-Apartments/python'
    if (Test-Path -LiteralPath $deps -PathType Container) {
        $env:PYTHONPATH = if ($oldPythonPath) { "$deps;$oldPythonPath" } else { $deps }
    }
    if ($priority -eq 'Normal') { $shell.PriorityClass = 'BelowNormal' }
    try { & $Action }
    finally {
        $env:PYTHONPATH = $oldPythonPath
        if ($priority -eq 'Normal') { $shell.PriorityClass = $priority }
    }
}

function Invoke-ApartmentsPython([string[]] $Arguments) {
    if (Get-Command py -ErrorAction SilentlyContinue) { & py -3.12 @Arguments }
    elseif (Get-Command python -ErrorAction SilentlyContinue) { & python @Arguments }
    else { throw 'Python 3.12 is required.' }
    if ($LASTEXITCODE -ne 0) { throw "Python failed with exit code $LASTEXITCODE." }
}
