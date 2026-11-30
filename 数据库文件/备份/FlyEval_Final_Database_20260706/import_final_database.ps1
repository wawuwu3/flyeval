param(
    [string]$Mysql = "C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe",
    [string]$WebRoot = "C:\wamp\www\rflysim.com",
    [string]$Database = "bdm258386620_db"
)

$ErrorActionPreference = "Stop"

$packageRoot = $PSScriptRoot
$baseSql = Join-Path $packageRoot "sql\bdm258386620_db.sql"
$testSql = Join-Path $packageRoot "sql\remodel_uavprop10k_test.sql"
$uavpropCsv = Join-Path $packageRoot "data\UAVProp-10K.imputed_backup_clean.csv"
$profilesJson = Join-Path $packageRoot "config\selection_profiles.json"
$defaultsJson = Join-Path $packageRoot "config\selection_v2_defaults.json"

$siteRoot = Join-Path $WebRoot "flyeval_new"
$siteDataDir = Join-Path $siteRoot "data"
$siteConfigDir = Join-Path $siteRoot "php\config"

$required = @($Mysql, $baseSql, $testSql, $uavpropCsv, $profilesJson, $defaultsJson)
foreach ($path in $required) {
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Required path not found: $path"
    }
}

Write-Host "Creating database $Database ..."
& $Mysql -u root -e "CREATE DATABASE IF NOT EXISTS $Database DEFAULT CHARACTER SET utf8;"

Write-Host "Importing sql\bdm258386620_db.sql ..."
$importBase = '"' + $Mysql + '" -u root --default-character-set=utf8 ' + $Database + ' < "' + $baseSql + '"'
cmd.exe /c $importBase

Write-Host "Importing sql\remodel_uavprop10k_test.sql ..."
$importTest = '"' + $Mysql + '" -u root --default-character-set=utf8 ' + $Database + ' < "' + $testSql + '"'
cmd.exe /c $importTest

Write-Host "Copying CSV and selection config files to web root ..."
New-Item -ItemType Directory -Force $siteDataDir, $siteConfigDir | Out-Null
Copy-Item -LiteralPath $uavpropCsv -Destination (Join-Path $siteDataDir "UAVProp-10K.imputed_backup_clean.csv") -Force
Copy-Item -LiteralPath $profilesJson -Destination (Join-Path $siteConfigDir "selection_profiles.json") -Force
Copy-Item -LiteralPath $defaultsJson -Destination (Join-Path $siteConfigDir "selection_v2_defaults.json") -Force

Write-Host "Checking imported tables ..."
& $Mysql -u root -N -e "USE $Database; SELECT 'motor',COUNT(*) FROM motor; SELECT 'propeller',COUNT(*) FROM propeller; SELECT 'esc',COUNT(*) FROM esc; SELECT 'battery',COUNT(*) FROM battery; SELECT 'remodel_uavprop10k_test',COUNT(*) FROM remodel_uavprop10k_test;"

Write-Host "Done."
