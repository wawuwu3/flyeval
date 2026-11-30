<?php
// Offline bridge to the existing pure parser, following test_ai_mission_summary.php.
// Do not execute the authenticated endpoint or call a model/database.
$parser = dirname(dirname(__DIR__)) . DIRECTORY_SEPARATOR . 'php' . DIRECTORY_SEPARATOR . 'SelectionV2AiParse.php';
$source = file_get_contents($parser);
$boundary = strpos($source, "\nselection_v2_ai_enforce_request_security();");
if ($boundary === false || substr($source, 0, 5) !== '<?php') {
    fwrite(STDERR, "Parser boundary not found\n"); exit(1);
}
$prefix = substr($source, 5, $boundary - 5);
eval(str_replace('__FILE__', var_export($parser, true), $prefix));
$requests = json_decode(stream_get_contents(STDIN), true);
if (!is_array($requests)) { fwrite(STDERR, "Expected request array\n"); exit(1); }
$results = array();
foreach ($requests as $request) {
    $current = empty($request['current']) ? array() : $request['current'];
    $results[] = array('case_id' => $request['case_id'],
        'params' => selection_v2_ai_local_parse($request['text'], $current),
        'explicit' => selection_v2_ai_explicit_fields($request['text']));
}
echo json_encode($results, JSON_UNESCAPED_UNICODE);
