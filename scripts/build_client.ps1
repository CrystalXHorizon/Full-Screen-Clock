param(
  [string]$Version = "2.2.2",
  [string]$Python = "",
  [string]$OutputDirectory = ""
)
$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
if (!$Python) {
  $Python = Join-Path $projectRoot ".venv\Scripts\python.exe"
  if (!(Test-Path -LiteralPath $Python)) { $Python = "python" }
}
if (!$OutputDirectory) { $OutputDirectory = Join-Path $projectRoot "dist" }
$name = "Moment-$Version"
$previousPath = $env:PATH
$previousCache = $env:PYINSTALLER_CONFIG_DIR
Push-Location $projectRoot
try {
  $Python = (Get-Command $Python).Source
  # Do not collect unrelated DLLs from image/PDF tools on the developer's PATH.
  $env:PATH = "$(Split-Path -Parent $Python);$env:SystemRoot\System32;$env:SystemRoot"
  $env:PYINSTALLER_CONFIG_DIR = Join-Path $projectRoot 'build\cache'
  & $Python scripts/package_app.py --noconfirm --clean --onefile --windowed --name $name --icon "$projectRoot/assets/moment.ico" --add-data "$projectRoot/assets;assets" --add-data "$projectRoot/licenses;licenses" --add-data "$projectRoot/LICENSE;licenses" --add-data "$projectRoot/THIRD_PARTY_NOTICES.md;licenses" --distpath $OutputDirectory --workpath build --specpath build --exclude-module tkinter clock_app.py
  if ($LASTEXITCODE -ne 0) { throw "Packaging failed: $LASTEXITCODE" }
  Write-Output "Build completed: $(Join-Path $OutputDirectory ($name + '.exe'))"
} finally {
  $env:PATH = $previousPath
  $env:PYINSTALLER_CONFIG_DIR = $previousCache
  Pop-Location
}
