<?php

require_once "selection_v2_engine.php";

$trans = isset($_GET["key"]) ? $_GET["key"] : "";
$pref = isset($_GET["pref"]) ? $_GET["pref"] : "";
$structured = isset($_GET["format"]) && strtolower($_GET["format"]) === "json";

if (!(isset($_SERVER["HTTP_X_REQUESTED_WITH"]) && strtolower($_SERVER["HTTP_X_REQUESTED_WITH"]) == "xmlhttprequest")) {
    exit("Access Denied!");
}

$result = selection_v2_run($trans, $pref, $structured);
if ($structured) {
    header("Content-Type: application/json; charset=UTF-8");
    echo json_encode($result, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
} else {
    echo $result;
}

?>
