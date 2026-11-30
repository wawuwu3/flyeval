param(
    [string]$SiteRoot = "C:\wamp\www\rflysim.com",
    [string]$Php = "C:\wamp\bin\php\php5.5.12\php.exe"
)

$ErrorActionPreference = "Stop"
$config = Join-Path $SiteRoot "php\config\price-review.local.php"
if (!(Test-Path -LiteralPath $Php)) { throw "PHP not found: $Php" }
if (!(Test-Path -LiteralPath (Join-Path $SiteRoot "php\MotorPriceReview.php"))) { throw "Review page not found in $SiteRoot" }

$alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%"
$bytes = New-Object byte[] 24
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
$password = -join ($bytes | ForEach-Object { $alphabet[[int]($_ % $alphabet.Length)] })
$hasher = Join-Path $PSScriptRoot "hash_price_review_password.php"
$hash = $password | & $Php $hasher
if ($LASTEXITCODE -ne 0 -or !$hash -or $hash -notmatch '^\$2[axy]\$') { throw "Password hashing failed" }
$content = "<?php`r`nreturn array('password_hash' => '$hash');`r`n"
[IO.File]::WriteAllText($config, $content, (New-Object Text.UTF8Encoding($false)))
Write-Output "Admin URL: http://localhost/rflysim.com/php/MotorPriceReview.php"
Write-Output "Admin password: $password"
