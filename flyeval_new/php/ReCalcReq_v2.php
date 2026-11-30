<?php

require_once "selection_v2_engine.php";

$trans = isset($_GET["key"]) ? $_GET["key"] : "";
$pref = isset($_GET["pref"]) ? $_GET["pref"] : "";

if (!(isset($_SERVER["HTTP_X_REQUESTED_WITH"]) && strtolower($_SERVER["HTTP_X_REQUESTED_WITH"]) == "xmlhttprequest")) {
    exit("Access Denied!");
}

echo selection_v2_run($trans, $pref);

?>
