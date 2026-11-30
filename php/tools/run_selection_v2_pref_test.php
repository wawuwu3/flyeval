<?php

if ($argc < 2) {
    fwrite(STDERR, "Usage: php run_selection_v2_pref_test.php <design_purpose_index> [pref_json]\n");
    exit(2);
}

$helper_path = 'rflysim.com/php/selection_v2_preferences.php';
if (!file_exists($helper_path)) {
    $helper_path = dirname(__FILE__) . DIRECTORY_SEPARATOR . '..' . DIRECTORY_SEPARATOR . 'selection_v2_preferences.php';
}
require $helper_path;

$design_purpose_index = intval($argv[1]);
$pref_json = '';
if ($argc >= 3) {
    $pref_json = $argv[2];
    if (strlen($pref_json) > 1 && substr($pref_json, 0, 1) === '@') {
        $pref_file = substr($pref_json, 1);
        if (file_exists($pref_file)) {
            $pref_json = file_get_contents($pref_file);
        }
    }
}

$resolved = selection_v2_resolve_preferences($design_purpose_index, $pref_json);
echo json_encode($resolved, JSON_PRETTY_PRINT) . "\n";

?>
