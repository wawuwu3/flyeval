param(
    [string]$Mysql = "C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe",
    [string]$Database = "bdm258386620_db",
    [int]$MaxPages = 12,
    [switch]$SkipShopify,
    [switch]$SkipTMotor
)

$ErrorActionPreference = "Stop"
$usdCny = 6.7132
$chfCny = 8.9000
try {
    $usdFx = Invoke-RestMethod -Uri "https://api.frankfurter.app/latest?from=USD&to=CNY" -TimeoutSec 30
    if ($usdFx.rates.CNY) { $usdCny = [decimal]$usdFx.rates.CNY }
    $chfFx = Invoke-RestMethod -Uri "https://api.frankfurter.app/latest?from=CHF&to=CNY" -TimeoutSec 30
    if ($chfFx.rates.CNY) { $chfCny = [decimal]$chfFx.rates.CNY }
} catch {}

$sources = @(
    @{ Name="SunnySky USA"; Base="https://sunnyskyusa.com"; Priority=1 },
    @{ Name="KDE Direct"; Base="https://www.kdedirect.com"; Priority=1 },
    @{ Name="Buddy RC"; Base="https://www.buddyrc.com"; Priority=2 },
    @{ Name="RaceDayQuads"; Base="https://www.racedayquads.com"; Priority=3 },
    @{ Name="Pyrodrone"; Base="https://pyrodrone.com"; Priority=3 },
    @{ Name="RotorQuest"; Base="https://www.rotorquest.com"; Priority=3 },
    @{ Name="HOBBYWING North America"; Base="https://www.hobbywingdirect.com"; Priority=1 }
)

function Normalize([string]$value) {
    if ($null -eq $value) { return "" }
    return (($value.ToUpperInvariant()) -replace '[^A-Z0-9]', '')
}

function MotorParts([string]$model) {
    $clean = ($model -replace '^\*+', '' -replace '(?i)\bSPEC\b', '').Trim()
    $kv = $null
    $matches = [regex]::Matches($clean, '(?i)(?:\bKV\s*[-:]?\s*|[- ]+)(\d{2,5})\s*(?:KV)?\b')
    if ($matches.Count -gt 0) { $kv = $matches[$matches.Count - 1].Groups[1].Value }
    $core = $clean -replace '(?i)\bKV\s*[-:]?\s*\d{2,5}\b', ''
    $core = $core -replace '(?i)[- ]+(\d{2,5})KV\b', ''
    return @{ Core=(Normalize $core); Kv=$kv }
}

function Sql([string]$value) {
    if ($null -eq $value) { return "" }
    return $value.Replace("\", "\\").Replace("'", "''")
}

if (-not (Test-Path -LiteralPath $Mysql)) { throw "mysql.exe not found: $Mysql" }
$rows = & $Mysql -u root --batch --skip-column-names -e "USE $Database; SELECT num,brand,type FROM motor ORDER BY num;"
$motors = foreach ($line in $rows) {
    $p = $line -split "`t", 3
    if ($p.Count -eq 3) {
        $parts = MotorParts $p[2]
        [pscustomobject]@{ Num=$p[0]; Brand=$p[1]; Model=$p[2]; BrandN=(Normalize $p[1]); Core=$parts.Core; Kv=$parts.Kv }
    }
}

$catalog = New-Object System.Collections.Generic.List[object]
foreach ($source in $(if ($SkipShopify) { @() } else { $sources })) {
    for ($page=1; $page -le $MaxPages; $page++) {
        $uri = "$($source.Base)/products.json?limit=250&page=$page"
        try { $data = Invoke-RestMethod -Uri $uri -Headers @{"User-Agent"="Mozilla/5.0"} -TimeoutSec 60 }
        catch { break }
        if (-not $data.products -or $data.products.Count -eq 0) { break }
        foreach ($product in $data.products) {
            $productText = "$($product.vendor) $($product.title) $($product.product_type) $($product.tags)"
            if ($productText -notmatch '(?i)motor|brushless') { continue }
            foreach ($variant in $product.variants) {
                [decimal]$price = 0
                if (-not [decimal]::TryParse([string]$variant.price, [ref]$price) -or $price -le 0) { continue }
                $text = "$productText $($variant.title) $($variant.sku)"
                $catalog.Add([pscustomobject]@{
                    TextN=Normalize($text); Text=$text; Amount=$price; Currency="USD";
                    Source=$source.Name; Base=$source.Base; Priority=$source.Priority;
                    Url="$($source.Base)/products/$($product.handle)"
                })
            }
        }
        if ($data.products.Count -lt 250) { break }
    }
}

# Leomotion's official PepperShop pages expose each product name, canonical
# product URL and current CHF price in the public category HTML. The same shop
# is also an official Dualsky retailer, so both brands can be matched against
# the exact model and KV already stored in the motor table.
$pepperSources = @(
    @{
        Brand="Leomotion"; Name="Leomotion Official Store"; Base="https://www.leomotion.com"; Priority=0;
        Categories=@("l30", "l36", "l40", "l50", "l60", "l90", "leoutrunner")
    },
    @{
        Brand="Dualsky"; Name="Leomotion Dualsky Store"; Base="https://www.leomotion.com"; Priority=1;
        Categories=@("dualsky-motoren")
    }
)
$pepperHeaders = @{"User-Agent"="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"; "Accept-Language"="de-CH,de;q=0.9,en;q=0.8"}
foreach ($source in $pepperSources) {
    foreach ($category in $source.Categories) {
        $categoryUrl = "$($source.Base)/de/kategorie/$category"
        try { $response = Invoke-WebRequest -Uri $categoryUrl -Headers $pepperHeaders -UseBasicParsing -TimeoutSec 60 }
        catch { continue }

        $products = @{}
        foreach ($match in [regex]::Matches($response.Content, '(?is)<a[^>]+href=["'']([^"'']*/de/produkt/[^"''?#]+|/de/produkt/[^"''?#]+)["''][^>]*>(.*?)</a>')) {
            try { $productUrl = ([uri]::new([uri]$source.Base, $match.Groups[1].Value)).AbsoluteUri.TrimEnd('/') }
            catch { continue }
            $text = [Net.WebUtility]::HtmlDecode(($match.Groups[2].Value -replace '<[^>]+>', ' ' -replace '\s+', ' ')).Trim()
            if (-not $products.ContainsKey($productUrl)) {
                $products[$productUrl] = [pscustomobject]@{ TextParts=(New-Object System.Collections.Generic.List[string]); Amount=$null }
            }
            if ($text) { $products[$productUrl].TextParts.Add($text) }
            $priceMatch = [regex]::Match($text, '(?i)\bCHF\s*([0-9][0-9''.,]*)')
            if ($priceMatch.Success) {
                [decimal]$price = 0
                $priceText = $priceMatch.Groups[1].Value.Replace("'", "").Replace(",", ".")
                if ([decimal]::TryParse($priceText, [Globalization.NumberStyles]::Number, [Globalization.CultureInfo]::InvariantCulture, [ref]$price) -and $price -gt 0) {
                    $products[$productUrl].Amount = $price
                }
            }
        }

        foreach ($item in $products.GetEnumerator()) {
            if ($null -eq $item.Value.Amount -or $item.Value.Amount -le 0) { continue }
            $text = "$($source.Brand) $($item.Value.TextParts -join ' ')"
            $catalog.Add([pscustomobject]@{
                TextN=Normalize($text); MatchN=Normalize($item.Key); Text=$text; Amount=$item.Value.Amount; Currency="CHF";
                Source=$source.Name; Base=$source.Base; Priority=$source.Priority; Url=$item.Key
            })
        }
    }
}

# T-MOTOR's official store is not Shopify. Crawl its public category/product
# pages and use schema.org Product offers, which provide model, CNY price,
# inventory status and the canonical product URL in a machine-readable form.
$tmotorBase = "https://store.tmotor.com"
$tmotorHeaders = @{"User-Agent"="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"; "Accept-Language"="zh-CN,zh;q=0.9,en;q=0.8"}
$categoryQueue = New-Object System.Collections.Generic.List[string]
$categoryQueue.Add("$tmotorBase/cn/categorys/multi-rotor-drone-motor")
$seenCategories = @{}
$productQueue = New-Object System.Collections.Generic.List[string]
$seenProducts = @{}

for ($categoryIndex=0; -not $SkipTMotor -and $categoryIndex -lt $categoryQueue.Count -and $categoryIndex -lt 80; $categoryIndex++) {
    $categoryUrl = $categoryQueue[$categoryIndex]
    if ($seenCategories.ContainsKey($categoryUrl)) { continue }
    $seenCategories[$categoryUrl] = $true
    try { $response = Invoke-WebRequest -Uri $categoryUrl -Headers $tmotorHeaders -UseBasicParsing -TimeoutSec 60 }
    catch { continue }
    foreach ($match in [regex]::Matches($response.Content, '(?is)href=["'']([^"''#?]+)["'']')) {
        try { $absolute = ([uri]::new([uri]$tmotorBase, $match.Groups[1].Value)).AbsoluteUri }
        catch { continue }
        if ($absolute -match '^https://store\.tmotor\.com/cn/categorys/' -and -not $seenCategories.ContainsKey($absolute)) {
            $categoryQueue.Add($absolute)
        } elseif ($absolute -match '^https://store\.tmotor\.com/cn/product/[^/]+\.html$' -and -not $seenProducts.ContainsKey($absolute)) {
            $seenProducts[$absolute] = $true
            $productQueue.Add($absolute)
        }
    }
}

for ($productIndex=0; -not $SkipTMotor -and $productIndex -lt $productQueue.Count -and $productIndex -lt 600; $productIndex++) {
    $productUrl = $productQueue[$productIndex]
    try { $response = Invoke-WebRequest -Uri $productUrl -Headers $tmotorHeaders -UseBasicParsing -TimeoutSec 60 }
    catch { continue }

    # Product pages link every KV variant. Add those pages to the same queue.
    foreach ($match in [regex]::Matches($response.Content, '(?is)href=["'']([^"''#?]+)["'']')) {
        try { $absolute = ([uri]::new([uri]$tmotorBase, $match.Groups[1].Value)).AbsoluteUri }
        catch { continue }
        if ($absolute -match '^https://store\.tmotor\.com/cn/product/[^/]+\.html$' -and -not $seenProducts.ContainsKey($absolute)) {
            $seenProducts[$absolute] = $true
            $productQueue.Add($absolute)
        }
    }

    foreach ($jsonMatch in [regex]::Matches($response.Content, '(?is)<script[^>]+type=["'']application/ld\+json["''][^>]*>(.*?)</script>')) {
        try { $product = $jsonMatch.Groups[1].Value | ConvertFrom-Json }
        catch { continue }
        if (-not $product -or [string]$product.'@type' -ne 'Product' -or -not $product.offers) { continue }
        [decimal]$price = 0
        if (-not [decimal]::TryParse([string]$product.offers.price, [ref]$price) -or $price -le 0) { continue }
        $currency = ([string]$product.offers.priceCurrency).ToUpperInvariant()
        if ($currency -ne 'CNY' -and $currency -ne 'USD') { continue }
        $name = [string]$product.name
        $description = [string]$product.description
        $packQty = 1
        $packMatch = [regex]::Match("$name $description", '(?i)(\d+)\s*(?:个\s*/\s*套|pcs?|pieces?)')
        if ($packMatch.Success -and [int]$packMatch.Groups[1].Value -gt 1) {
            $packQty = [int]$packMatch.Groups[1].Value
        }
        $unitPrice = [math]::Round($price / $packQty, 2)
        $text = "T-MOTOR $name $description"
        $catalog.Add([pscustomobject]@{
            TextN=Normalize($text); Text=$text; Amount=$unitPrice; Currency=$currency;
            Source="T-MOTOR Official Store"; Base=$tmotorBase; Priority=0; Url=$productUrl
        })
        break
    }
}

$aliases = @{
    "SUNNYSKY"=@("SUNNYSKY"); "KDEDIRECT"=@("KDE"); "EMAX"=@("EMAX");
    "SCORPION"=@("SCORPION"); "XNOVA"=@("XNOVA"); "COBRA"=@("COBRA");
    "TMOTOR"=@("TMOTOR"); "HYPERION"=@("HYPERION"); "DUALSKY"=@("DUALSKY");
    "TURNIGY"=@("TURNIGY"); "HACKER"=@("HACKER"); "AXI"=@("AXI");
    "HOBBYWING"=@("HOBBYWING"); "LEOMOTION"=@("LEOMOTION")
}

$catalogByBrand = @{}
foreach ($brandN in ($motors.BrandN | Sort-Object -Unique)) {
    $brandTokens = if ($aliases.ContainsKey($brandN)) { $aliases[$brandN] } else { @($brandN) }
    $brandCatalog = New-Object System.Collections.Generic.List[object]
    foreach ($entry in $catalog) {
        foreach ($token in $brandTokens) {
            if ($token.Length -ge 3 -and $entry.TextN.Contains($token)) {
                $brandCatalog.Add($entry)
                break
            }
        }
    }
    $catalogByBrand[$brandN] = $brandCatalog
}

$now = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$sqlLines = New-Object System.Collections.Generic.List[string]
$matched = 0
foreach ($motor in $motors) {
    if ($motor.Core.Length -lt 4) { continue }
    $hits = $catalogByBrand[$motor.BrandN] | Where-Object {
        $entry = $_
        $matchText = if ($entry.PSObject.Properties.Name -contains 'MatchN') { $entry.MatchN } else { $entry.TextN }
        if (-not $matchText.Contains($motor.Core)) { return $false }
        if ($motor.Kv) {
            return $matchText.Contains("KV$($motor.Kv)") -or $matchText.Contains("$($motor.Kv)KV") -or $matchText.Contains("$($motor.Core)$($motor.Kv)")
        }
        return $true
    } | Sort-Object Priority,Amount
    if (-not $hits -or $hits.Count -eq 0) { continue }
    $best = @($hits)[0]
    $cny = if ($best.Currency -eq "CNY") {
        [math]::Round([decimal]$best.Amount, 2)
    } elseif ($best.Currency -eq "USD") {
        [math]::Round([decimal]$best.Amount * $usdCny, 2)
    } elseif ($best.Currency -eq "CHF") {
        [math]::Round([decimal]$best.Amount * $chfCny, 2)
    } else {
        continue
    }
    $method = if ($motor.Kv) { "brand_model_kv_exact" } else { "brand_model_exact" }
    $num=Sql $motor.Num; $brand=Sql $motor.Brand; $model=Sql $motor.Model
    $src=Sql $best.Source; $url=Sql $best.Url
    $currency=Sql $best.Currency
    $sqlLines.Add("INSERT INTO motor_price_observation (motor_num,brand,model,amount,currency,price_cny,source_name,source_url,match_method,checked_at) VALUES ('$num','$brand','$model',$($best.Amount),'$currency',$cny,'$src','$url','$method','$now');")
    $sqlLines.Add("UPDATE motor SET price='$cny',price_amount=$($best.Amount),price_currency='$currency',price_cny=$cny,price_source_name='$src',price_source_url='$url',price_checked_at='$now',price_match_status='verified_catalog' WHERE num='$num';")
    $matched++
}

$sqlLines.Add("UPDATE motor SET price_match_status='not_found',price_checked_at='$now' WHERE price_match_status='unsearched';")
$tempSql = Join-Path $env:TEMP "rflysim_motor_prices.sql"
[IO.File]::WriteAllLines($tempSql, $sqlLines, (New-Object Text.UTF8Encoding($false)))
try {
    $cmd = '"' + $Mysql + '" -u root --default-character-set=utf8 ' + $Database + ' < "' + $tempSql + '"'
    cmd.exe /c $cmd
    if ($LASTEXITCODE -ne 0) { throw "mysql import failed: $LASTEXITCODE" }
} finally {
    Remove-Item -LiteralPath $tempSql -Force -ErrorAction SilentlyContinue
}
Write-Host "Catalog variants: $($catalog.Count)"
Write-Host "Matched motor rows: $matched / $($motors.Count)"
Write-Host "USD/CNY: $usdCny"
Write-Host "CHF/CNY: $chfCny"
