param(
    [string]$OutputDirectory = (Join-Path $PSScriptRoot 'dist'),
    [string]$Python = 'python',
    [string]$WebView2Package
)

$ErrorActionPreference = 'Stop'
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (!(Test-Path -LiteralPath $compiler)) { throw '.NET Framework C# compiler is unavailable.' }
$version = '1.0.2903.40'
$packageHash = 'EF128016DD1E51C59178C827ED5B8AA3322C57AFA8675D930F8109505542AD74'
$cache = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'FlyEvalDesktop\BuildCache'
New-Item -ItemType Directory -Force -Path $cache, $OutputDirectory | Out-Null
$archive = Join-Path $cache "webview2-$version.zip"
if ($WebView2Package) {
    $archive = (Resolve-Path -LiteralPath $WebView2Package).Path
} elseif (!(Test-Path -LiteralPath $archive)) {
    $uri = "https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/$version/microsoft.web.webview2.$version.nupkg"
    $download = Join-Path $cache (([Guid]::NewGuid()).ToString('N') + '.tmp')
    try {
        Invoke-WebRequest -Uri $uri -OutFile $download -TimeoutSec 45 -UseBasicParsing
        if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne $packageHash) { throw 'WebView2 package hash mismatch.' }
        Move-Item -LiteralPath $download -Destination $archive -Force
    } finally {
        if (Test-Path -LiteralPath $download) { Remove-Item -LiteralPath $download }
    }
}
if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $packageHash) { throw 'WebView2 package hash mismatch.' }

$scratch = Join-Path ([IO.Path]::GetTempPath()) ('FlyEvalWorkbench-' + [Guid]::NewGuid().ToString('N'))
$sdk = Join-Path $scratch 'sdk'
$data = Join-Path $scratch 'snapshot.json.gz'
$exe = 'FlyEval-Workbench.exe'
$output = Join-Path $OutputDirectory $exe
$viewer = Join-Path $PSScriptRoot 'database-viewer'
$icon = Join-Path $PSScriptRoot '..\images\RFLY.ico'
New-Item -ItemType Directory -Path $scratch | Out-Null
try {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($archive, $sdk)
    & $Python -X utf8 (Join-Path $viewer 'prepare_data.py') $data
    if ($LASTEXITCODE -ne 0) { throw 'Could not generate the database snapshot.' }
    $core = Join-Path $sdk 'lib\net462\Microsoft.Web.WebView2.Core.dll'
    $winforms = Join-Path $sdk 'lib\net462\Microsoft.Web.WebView2.WinForms.dll'
    $loader = Join-Path $sdk 'runtimes\win-x64\native\WebView2Loader.dll'
    & $compiler /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 /define:WORKBENCH /main:WorkbenchProgram `
        /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.Web.Extensions.dll `
        "/reference:$core" "/reference:$winforms" "/win32icon:$icon" `
        "/resource:$PSScriptRoot\database-health.php,database-health.php" "/resource:$data,FlyEvalSnapshot.gz" `
        "/resource:$core,Microsoft.Web.WebView2.Core.dll" "/resource:$winforms,Microsoft.Web.WebView2.WinForms.dll" `
        "/resource:$loader,WebView2Loader.dll" "/resource:$sdk\LICENSE.txt,WebView2.LICENSE.txt" "/resource:$sdk\NOTICE.txt,WebView2.NOTICE.txt" `
        "/out:$scratch\$exe" (Join-Path $PSScriptRoot 'FlyEvalWorkbench.cs') (Join-Path $PSScriptRoot 'FlyEvalLauncher.cs') `
        (Join-Path $viewer 'DatabaseViewer.cs') (Join-Path $viewer 'Plots.cs')
    if ($LASTEXITCODE -ne 0) { throw 'FlyEval Workbench compilation failed.' }
    Copy-Item -LiteralPath (Join-Path $scratch $exe) -Destination $output -Force
    Get-Item -LiteralPath $output | Select-Object FullName, Length, LastWriteTime
} finally {
    $resolved = (Resolve-Path -LiteralPath $scratch).Path
    $tempRoot = (Resolve-Path -LiteralPath ([IO.Path]::GetTempPath())).Path.TrimEnd('\') + '\'
    if ($resolved.StartsWith($tempRoot, [StringComparison]::OrdinalIgnoreCase) -and $resolved -eq $scratch) {
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
