$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm BharatAtelier.spec
if (-not (Test-Path "dist\BharatAtelier.exe")) { throw "PyInstaller did not produce the application executable." }
$ISCC = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $ISCC)) { $ISCC = "$env:ProgramFiles\Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $ISCC)) { throw "Install Inno Setup 6 to build the Windows installer." }
& $ISCC "installer.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup build failed." }
Write-Host "Installer created in dist\BharatAtelier-Setup-1.0.0.exe"
