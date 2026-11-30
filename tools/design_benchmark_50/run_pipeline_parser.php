<?php
// CLI bridge to the production model parser; does not execute the HTTP endpoint.
$parser = dirname(dirname(dirname(__FILE__))) . '/php/SelectionV2AiParse.php';
$source = file_get_contents($parser);
$boundary = strpos($source, "\nselection_v2_ai_enforce_request_security();");
if ($boundary === false || substr($source, 0, 5) !== '<?php') {
    fwrite(STDERR, "Parser boundary not found\n");
    exit(2);
}
$prefix = substr($source, 5, $boundary - 5);
eval(str_replace('__FILE__', var_export($parser, true), $prefix));
selection_v2_ai_load_php_config(array(dirname($parser) . '/config/ai.php'));
$request = json_decode(stream_get_contents(STDIN), true);
if (!is_array($request) || empty($request['prompt'])) {
    fwrite(STDERR, "Expected a prompt object\n");
    exit(2);
}
try {
    $requirements = selection_v2_ai_call_model($request['prompt'], array());
    $producer = 'model';
    $warning = null;
} catch (Exception $e) {
    $requirements = selection_v2_ai_local_parse($request['prompt'], array());
    $producer = 'local_rule';
    $warning = $e->getMessage();
}
echo json_encode(array('producer' => $producer, 'warning' => $warning,
    'requirements' => $requirements), JSON_UNESCAPED_UNICODE);
