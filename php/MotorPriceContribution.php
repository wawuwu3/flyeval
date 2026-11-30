<?php

error_reporting(E_ALL ^ E_DEPRECATED);
header("Content-Type: application/json; charset=UTF-8");

function price_contribution_response($success, $error, $extra) {
    $body = array("success" => $success ? true : false, "error" => $error);
    if (is_array($extra)) {
        foreach ($extra as $key => $value) {
            $body[$key] = $value;
        }
    }
    echo json_encode($body);
    exit;
}

function price_contribution_text($value, $max_len) {
    if (!is_string($value) && !is_numeric($value)) {
        return "";
    }
    $value = trim(strval($value));
    if (strlen($value) > $max_len) {
        $value = substr($value, 0, $max_len);
    }
    return $value;
}

if ($_SERVER["REQUEST_METHOD"] !== "POST") {
    price_contribution_response(false, "method_not_allowed", array());
}
if (!(isset($_SERVER["HTTP_X_REQUESTED_WITH"]) && strtolower($_SERVER["HTTP_X_REQUESTED_WITH"]) === "xmlhttprequest")) {
    price_contribution_response(false, "access_denied", array());
}

$raw = file_get_contents("php://input");
if ($raw === false || $raw === "" || strlen($raw) > 12000) {
    price_contribution_response(false, "invalid_body", array());
}
$data = json_decode($raw, true);
if (!is_array($data)) {
    price_contribution_response(false, "invalid_json", array());
}

$brand = price_contribution_text(isset($data["brand"]) ? $data["brand"] : "", 255);
$model = price_contribution_text(isset($data["model"]) ? $data["model"] : "", 255);
$currency = strtoupper(price_contribution_text(isset($data["currency"]) ? $data["currency"] : "", 3));
$source_url = price_contribution_text(isset($data["source_url"]) ? $data["source_url"] : "", 1000);
$note = price_contribution_text(isset($data["note"]) ? $data["note"] : "", 500);
$session_id = price_contribution_text(isset($data["session_id"]) ? $data["session_id"] : "", 96);
$amount = isset($data["amount"]) && is_numeric($data["amount"]) ? floatval($data["amount"]) : 0;
$allowed_currencies = array("CNY", "USD", "EUR", "CHF", "JPY");

if ($brand === "" || $model === "") {
    price_contribution_response(false, "motor_required", array());
}
if (!is_finite($amount) || round($amount, 2) <= 0 || $amount > 1000000) {
    price_contribution_response(false, "invalid_amount", array());
}
if (!in_array($currency, $allowed_currencies)) {
    price_contribution_response(false, "invalid_currency", array());
}
if ($source_url === "" || !filter_var($source_url, FILTER_VALIDATE_URL) || !preg_match('/^https?:\/\//i', $source_url)) {
    price_contribution_response(false, "invalid_source_url", array());
}

require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . "mysql.class.php";
$db = new sqltool();
$brand_sql = mysql_real_escape_string($brand);
$model_sql = mysql_real_escape_string($model);
$lookup = @mysql_query(
    "SELECT num,brand,type FROM motor WHERE LOWER(TRIM(brand))=LOWER('$brand_sql') " .
    "AND LOWER(TRIM(REPLACE(type,'*','')))=LOWER(TRIM(REPLACE('$model_sql','*',''))) LIMIT 1"
);
if (!$lookup) {
    price_contribution_response(false, "lookup_failed", array());
}
if (mysql_num_rows($lookup) > 0) {
    $motor = mysql_fetch_assoc($lookup);
} else {
    $selection_lookup = @mysql_query(
        "SELECT MotorBrand AS brand,MotorModel AS type FROM remodel_uavprop10k_test " .
        "WHERE LOWER(TRIM(MotorBrand))=LOWER('$brand_sql') " .
        "AND LOWER(TRIM(REPLACE(MotorModel,'*','')))=LOWER(TRIM(REPLACE('$model_sql','*',''))) LIMIT 1"
    );
    if (!$selection_lookup || mysql_num_rows($selection_lookup) < 1) {
        price_contribution_response(false, "motor_not_found", array());
    }
    $motor = mysql_fetch_assoc($selection_lookup);
    $motor["num"] = "";
}

$num_sql = mysql_real_escape_string($motor["num"]);
$stored_brand_sql = mysql_real_escape_string($motor["brand"]);
$stored_model_sql = mysql_real_escape_string($motor["type"]);
$currency_sql = mysql_real_escape_string($currency);
$source_sql = mysql_real_escape_string($source_url);
$note_sql = mysql_real_escape_string($note);
$session_sql = mysql_real_escape_string($session_id);
$amount_sql = number_format($amount, 2, '.', '');

$insert = @mysql_query(
    "INSERT INTO motor_price_user_submission " .
    "(motor_num,brand,model,amount,currency,source_url,note,session_id,created_at) VALUES (" .
    "'$num_sql','$stored_brand_sql','$stored_model_sql',$amount_sql,'$currency_sql','$source_sql','$note_sql','$session_sql',NOW())"
);
if (!$insert) {
    price_contribution_response(false, "write_failed", array());
}

price_contribution_response(true, "", array(
    "contribution_id" => mysql_insert_id(),
    "status" => "saved",
    "brand" => $motor["brand"],
    "model" => $motor["type"],
    "amount" => round($amount, 2),
    "currency" => $currency
));

?>
