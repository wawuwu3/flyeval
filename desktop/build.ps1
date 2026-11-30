param([string]$OutputDirectory = [Environment]::GetFolderPath('Desktop'))
$ErrorActionPreference = 'Stop'
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (!(Test-Path -LiteralPath $compiler)) { throw '.NET Framework C# compiler is unavailable.' }
$output = Join-Path $OutputDirectory 'FlyEval-无人机选型.exe'
if (Test-Path -LiteralPath $output) {
    throw "Output already exists; choose another output directory to preserve it: $output"
}
$icon = Join-Path $PSScriptRoot '..\images\RFLY.ico'
& $compiler /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 `
    /reference:System.Windows.Forms.dll /reference:System.Drawing.dll `
    "/win32icon:$icon" "/resource:$PSScriptRoot\database-health.php,database-health.php" `
    "/out:$output" (Join-Path $PSScriptRoot 'FlyEvalLauncher.cs')
if ($LASTEXITCODE -ne 0) { throw 'Desktop build failed.' }
Get-Item -LiteralPath $output | Select-Object FullName, Length, LastWriteTime
