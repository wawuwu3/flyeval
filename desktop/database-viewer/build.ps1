param(
    [string]$OutputDirectory = (Join-Path $PSScriptRoot '..\dist'),
    [string]$Python = 'python'
)

$ErrorActionPreference = 'Stop'
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (!(Test-Path -LiteralPath $compiler)) { throw '.NET Framework C# compiler is unavailable.' }
$temp = Join-Path ([System.IO.Path]::GetTempPath()) ('FlyEvalViewer-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $temp | Out-Null
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$output = Join-Path $OutputDirectory 'FlyEval-DatabaseViewer.exe'
$temporaryExe = Join-Path $temp 'FlyEval-DatabaseViewer.exe'
$data = Join-Path $temp 'snapshot.json.gz'
$icon = Join-Path $PSScriptRoot '..\..\images\RFLY.ico'
try {
    & $Python -X utf8 (Join-Path $PSScriptRoot 'prepare_data.py') $data
    if ($LASTEXITCODE -ne 0) { throw 'Could not generate the FlyEval database snapshot.' }
    & $compiler /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 `
        /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.Web.Extensions.dll `
        "/win32icon:$icon" "/resource:$data,FlyEvalSnapshot.gz" "/out:$temporaryExe" `
        (Join-Path $PSScriptRoot 'DatabaseViewer.cs') (Join-Path $PSScriptRoot 'Plots.cs')
    if ($LASTEXITCODE -ne 0) { throw 'FlyEval database viewer compilation failed.' }
    Copy-Item -LiteralPath $temporaryExe -Destination $output -Force
    Get-Item -LiteralPath $output | Select-Object FullName, Length, LastWriteTime
}
finally {
    foreach ($file in @($data, $temporaryExe)) {
        if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
    }
    Remove-Item -LiteralPath $temp
}
