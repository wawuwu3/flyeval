param(
    [string]$Mysql = "C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe",
    [string]$Database = "bdm258386620_db",
    [int]$ThrottleLimit = 12
)

$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSVersion.Major -lt 7) {
    throw "This script requires PowerShell 7 or later for parallel requests."
}
if (-not (Test-Path -LiteralPath $Mysql)) { throw "mysql.exe not found: $Mysql" }

function Sql([string]$value) {
    if ($null -eq $value) { return "" }
    return $value.Replace("\", "\\").Replace("'", "''")
}

$chfCny = 8.9000
try {
    $fx = Invoke-RestMethod -Uri "https://api.frankfurter.app/latest?from=CHF&to=CNY" -TimeoutSec 30
    if ($fx.rates.CNY) { $chfCny = [decimal]$fx.rates.CNY }
} catch {}

$rows = & $Mysql -u root --batch --skip-column-names -e "USE $Database; SELECT num,brand,type FROM motor WHERE brand='Leomotion' ORDER BY num;"
$requests = foreach ($line in $rows) {
    $parts = $line -split "`t", 3
    if ($parts.Count -ne 3) { continue }
    $model = ($parts[2] -replace '^\*+', '').Trim()
    $kvMatch = [regex]::Match($model, '(?i)\bKV\s*[-:]?\s*(\d{2,5})\b')
    $kv = if ($kvMatch.Success) { $kvMatch.Groups[1].Value } else { "" }
    $productName = ($model -replace '(?i)\s+KV\s*[-:]?\s*\d{2,5}\b.*$', '').Trim()
    $productName = ($productName -replace '(?i)\s+PG\s+.*$', '').Trim()
    $slug = ($productName.ToLowerInvariant() -replace '[^a-z0-9]+', '-').Trim('-')
    $candidates = New-Object System.Collections.Generic.List[string]
    if ($slug) { $candidates.Add($slug) }
    if ($kv -and $productName -match '^[A-Za-z]+\d+$') {
        $candidates.Insert(0, "$slug-$kv")
        $candidates.Add("$slug-$kv-v2")
    }
    [pscustomobject]@{
        Num=$parts[0]; Brand=$parts[1]; Model=$parts[2];
        Candidates=@($candidates | Select-Object -Unique)
    }
}

$baseUrl = "https://www.leomotion.com"
$results = $requests | ForEach-Object -Parallel {
    $request = $_
    $headers = @{
        "User-Agent"="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
        "Accept-Language"="de-CH,de;q=0.9,en;q=0.8"
    }
    foreach ($candidate in $request.Candidates) {
        $found = $false
        $url = "$using:baseUrl/de/produkt/$candidate"
        try {
            $response = Invoke-WebRequest -Uri $url -Headers $headers -TimeoutSec 25
        } catch {
            continue
        }
        foreach ($match in [regex]::Matches($response.Content, '(?is)<script[^>]+type=["'']application/ld\+json["''][^>]*>(.*?)</script>')) {
            try { $product = $match.Groups[1].Value | ConvertFrom-Json }
            catch { continue }
            $products = if ($product -is [array]) { $product } elseif ($product.'@graph') { $product.'@graph' } else { @($product) }
            foreach ($item in $products) {
                if ([string]$item.'@type' -ne 'Product' -or -not $item.offers) { continue }
                $offer = if ($item.offers -is [array]) { $item.offers[0] } else { $item.offers }
                [decimal]$price = 0
                if (-not [decimal]::TryParse([string]$offer.price, [Globalization.NumberStyles]::Number, [Globalization.CultureInfo]::InvariantCulture, [ref]$price) -or $price -le 0) { continue }
                if (([string]$offer.priceCurrency).ToUpperInvariant() -ne 'CHF') { continue }
                [pscustomobject]@{
                    Num=$request.Num; Brand=$request.Brand; Model=$request.Model;
                    Amount=$price; Currency="CHF"; Source="Leomotion Official Store";
                    Url=$url; ProductName=[string]$item.name
                }
                $found = $true
                break
            }
        }
        if ($found) { break }
    }
} -ThrottleLimit $ThrottleLimit

$results = @($results | Group-Object Num | ForEach-Object { $_.Group[0] })
$now = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$sqlLines = New-Object System.Collections.Generic.List[string]
foreach ($result in $results) {
    $cny = [math]::Round([decimal]$result.Amount * $chfCny, 2)
    $num=Sql $result.Num; $brand=Sql $result.Brand; $model=Sql $result.Model
    $src=Sql $result.Source; $url=Sql $result.Url; $currency=Sql $result.Currency
    $sqlLines.Add("INSERT INTO motor_price_observation (motor_num,brand,model,amount,currency,price_cny,source_name,source_url,match_method,checked_at) VALUES ('$num','$brand','$model',$($result.Amount),'$currency',$cny,'$src','$url','official_product_page_relaxed','$now');")
    $sqlLines.Add("UPDATE motor SET price='$cny',price_amount=$($result.Amount),price_currency='$currency',price_cny=$cny,price_source_name='$src',price_source_url='$url',price_checked_at='$now',price_match_status='verified_catalog' WHERE num='$num';")
}

if ($sqlLines.Count -gt 0) {
    $tempSql = Join-Path $env:TEMP "rflysim_leomotion_direct_prices.sql"
    [IO.File]::WriteAllLines($tempSql, $sqlLines, (New-Object Text.UTF8Encoding($false)))
    try {
        $cmd = '"' + $Mysql + '" -u root --default-character-set=utf8 ' + $Database + ' < "' + $tempSql + '"'
        cmd.exe /c $cmd
        if ($LASTEXITCODE -ne 0) { throw "mysql import failed: $LASTEXITCODE" }
    } finally {
        Remove-Item -LiteralPath $tempSql -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "Official product pages checked: $($requests.Count)"
Write-Host "Matched motor rows: $($results.Count)"
Write-Host "CHF/CNY: $chfCny"
