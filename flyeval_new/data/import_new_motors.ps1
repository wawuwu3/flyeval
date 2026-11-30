# 一键把新增 T-MOTOR 电机的 remodel 行导入 WAMP 的 MySQL(bdm258386620_db)
# 用法(PowerShell)：  ./import_new_motors.ps1
# 若 mysql.exe 路径不对，改下面 $MysqlCandidates 或用 -Mysql 参数指定
param(
    [string]$Mysql = "",
    [string]$Database = "bdm258386620_db"
)
$ErrorActionPreference = "Stop"
$sqlFile = Join-Path $PSScriptRoot "..\..\数据库文件\导入\tmotor_store_new_remodel.sql"
if (-not (Test-Path -LiteralPath $sqlFile)) { throw "找不到 SQL: $sqlFile" }

# 自动定位 mysql.exe
if (-not $Mysql -or -not (Test-Path -LiteralPath $Mysql)) {
    $MysqlCandidates = @("C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe")
    $MysqlCandidates += (Get-ChildItem "C:\wamp*\bin\mysql\*\bin\mysql.exe" -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
    $Mysql = $MysqlCandidates | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
}
if (-not $Mysql) { throw "没找到 mysql.exe，请用 -Mysql 参数指定完整路径" }
Write-Host "使用 mysql: $Mysql"

Write-Host "导入 $sqlFile 到库 $Database ..."
$cmd = '"' + $Mysql + '" -u root --default-character-set=utf8 ' + $Database + ' < "' + $sqlFile + '"'
cmd.exe /c $cmd

Write-Host "`n验证：库中 MN11xx/MN13xx 新电机行数与清单 ->"
& $Mysql -u root -N -e "USE $Database; SELECT MotorModel, PropModel, VoltageV, MaxThrustKg FROM remodel_uavprop10k_test WHERE MotorModel LIKE 'MN11%' OR MotorModel LIKE 'MN13%';"
Write-Host "`n完成。刷新 eval.html / design.html，选 T-MOTOR 品牌即可看到 MN11xx/MN13xx。"
