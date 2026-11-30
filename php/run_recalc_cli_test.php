<?php

if ($argc < 3) {
    fwrite(STDERR, "Usage: php run_recalc_cli_test.php <endpoint.php> <key> [pref_json_or_at_file]\n");
    exit(2);
}

$_GET["key"] = $argv[2];
if ($argc >= 4) {
    $_GET["pref"] = $argv[3];
    if (strlen($_GET["pref"]) > 1 && substr($_GET["pref"], 0, 1) === '@') {
        $pref_file = substr($_GET["pref"], 1);
        if (file_exists($pref_file)) {
            $_GET["pref"] = file_get_contents($pref_file);
        }
    }
}
$_SERVER["HTTP_X_REQUESTED_WITH"] = "xmlhttprequest";
$_SERVER["REQUEST_TIME"] = time();
$_SERVER["REMOTE_ADDR"] = "127.0.0.1";
$_SERVER["HTTP_USER_AGENT"] = "cli-test";

require $argv[1];

?>
