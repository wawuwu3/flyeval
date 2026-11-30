<?php
// Read-only bridge to the unchanged production forward evaluator.
putenv('RFLYSIM_DB_HOST=127.0.0.1');
putenv('RFLYSIM_DB_USER=root');
putenv('RFLYSIM_DB_PASSWORD=__EMPTY__');
putenv('RFLYSIM_SELECTION_V2_DISABLE_LOG=1');
$payload = json_decode(stream_get_contents(STDIN), true);
if (!is_array($payload)) { fwrite(STDERR, "Expected request object\n"); exit(2); }
$_POST = $payload;
$_REQUEST = $payload;
require dirname(dirname(dirname(__FILE__))) . '/php/EnduranceEval.php';
