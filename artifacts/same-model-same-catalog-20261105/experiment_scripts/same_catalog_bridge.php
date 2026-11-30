<?php
// Isolated, read-only experiment adapter. Never print API keys or write database rows.
$site = dirname(dirname(dirname(__FILE__)));
$request = json_decode(stream_get_contents(STDIN), true);
if (!is_array($request)) $request = array();
$mode = isset($argv[1]) ? $argv[1] : '';

function sc_json($data) {
    echo json_encode($data, JSON_UNESCAPED_UNICODE);
    exit;
}

if ($mode === 'parser_messages') {
    $parser = $site . '/php/SelectionV2AiParse.php';
    $source = file_get_contents($parser);
    $boundary = strpos($source, "\nselection_v2_ai_enforce_request_security();");
    if ($boundary === false) sc_json(array('success' => false, 'error' => 'parser_boundary'));
    eval(str_replace('__FILE__', var_export($parser, true), substr($source, 5, $boundary - 5)));
    $start = strpos($source, '    $system = ', strpos($source, 'function selection_v2_ai_call_model('));
    $end = strpos($source, '    $payload = ', $start);
    eval(substr($source, $start, $end - $start));
    sc_json(array('success' => true, 'messages' => array(
        array('role' => 'system', 'content' => $system),
        array('role' => 'user', 'content' => json_encode(array('message' => $request['prompt'],
            'current_requirements' => selection_v2_ai_base(array())), JSON_UNESCAPED_UNICODE)))));
}

if ($mode === 'metadata' || $mode === 'model') {
    $config = include $site . '/php/config/ai.php';
    if (!is_array($config) || empty($config['DEEPSEEK_API_KEY'])) {
        sc_json(array('success' => false, 'error' => 'model_configuration_unavailable'));
    }
    $model = isset($config['DEEPSEEK_MODEL']) ? $config['DEEPSEEK_MODEL'] : 'deepseek-chat';
    $base = isset($config['DEEPSEEK_BASE_URL']) ? $config['DEEPSEEK_BASE_URL'] : 'https://api.deepseek.com';
    if ($mode === 'metadata') {
        sc_json(array('success' => true, 'model' => $model,
            'endpoint_host' => parse_url($base, PHP_URL_HOST)));
    }
    if (empty($request['messages']) || !is_array($request['messages'])) {
        sc_json(array('success' => false, 'error' => 'messages_required'));
    }
    $payload = array('model' => $model, 'temperature' => 0.1,
        'response_format' => array('type' => 'json_object'), 'messages' => $request['messages']);
    $ch = curl_init(rtrim($base, '/') . '/chat/completions');
    curl_setopt($ch, CURLOPT_POST, true);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    curl_setopt($ch, CURLOPT_CONNECTTIMEOUT, 20);
    curl_setopt($ch, CURLOPT_TIMEOUT, 180);
    curl_setopt($ch, CURLOPT_HTTPHEADER, array('Content-Type: application/json',
        'Authorization: Bearer ' . $config['DEEPSEEK_API_KEY']));
    curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($payload, JSON_UNESCAPED_UNICODE));
    if (!empty($config['AI_CA_BUNDLE'])) curl_setopt($ch, CURLOPT_CAINFO, $config['AI_CA_BUNDLE']);
    $started = microtime(true);
    $raw = curl_exec($ch);
    $status = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $transport_error = curl_errno($ch);
    curl_close($ch);
    $data = is_string($raw) ? json_decode($raw, true) : null;
    $content = isset($data['choices'][0]['message']['content']) ? $data['choices'][0]['message']['content'] : null;
    sc_json(array('success' => $status >= 200 && $status < 300 && is_string($content),
        'http_status' => $status, 'transport_error_code' => $transport_error,
        'error' => isset($data['error']['code']) ? $data['error']['code'] : null,
        'model_requested' => $model, 'model_returned' => isset($data['model']) ? $data['model'] : null,
        'response_id' => isset($data['id']) ? $data['id'] : null,
        'system_fingerprint' => isset($data['system_fingerprint']) ? $data['system_fingerprint'] : null,
        'usage' => isset($data['usage']) ? $data['usage'] : null,
        'finish_reason' => isset($data['choices'][0]['finish_reason']) ? $data['choices'][0]['finish_reason'] : null,
        'elapsed_sec' => round(microtime(true) - $started, 3), 'content' => $content));
}

putenv('RFLYSIM_DB_HOST=127.0.0.1');
putenv('RFLYSIM_DB_USER=root');
putenv('RFLYSIM_DB_PASSWORD=__EMPTY__');
putenv('RFLYSIM_SELECTION_V2_DISABLE_LOG=1');
require_once $site . '/php/selection_v2_engine.php';
if ($mode === 'catalog') {
    $db = new sqltool();
    $res = $db->execute_dql('SELECT * FROM remodel_uavprop10k_test ORDER BY MotorBrand,MotorModel,VoltageV,PropModel');
    $rows = array();
    while ($r = mysql_fetch_assoc($res)) $rows[] = $r;
    $identity = mysql_fetch_assoc($db->execute_dql('SELECT DATABASE() AS database_name'));
    selection_v2_prime_curve_current_cache($rows);
    $curves = isset($GLOBALS['selection_v2_curve_current_cache']) ? $GLOBALS['selection_v2_curve_current_cache'] : array();
    $curve_counts = array();
    foreach (array('uavprop_curve_lookup', 'uavprop_curve_point') as $table) {
        $count_res = @mysql_query('SELECT COUNT(*) AS n FROM ' . $table);
        $count_row = $count_res ? mysql_fetch_assoc($count_res) : null;
        $curve_counts[$table] = $count_row ? intval($count_row['n']) : null;
    }
    $prices = array();
    $res = $db->execute_dql("SELECT LOWER(TRIM(brand)) AS brand, LOWER(TRIM(REPLACE(`type`, '*', ''))) AS model, " .
        "MAX(CASE WHEN price_match_status IN ('verified_catalog','verified_manual','model_kv_ignored') AND price_cny > 0 THEN price_cny END) AS price_cny, " .
        "MAX(CASE WHEN price_match_status IN ('delisted','discontinued','withdrawn') THEN 1 ELSE 0 END) AS delisted " .
        "FROM motor GROUP BY LOWER(TRIM(brand)), LOWER(TRIM(REPLACE(`type`, '*', '')))");
    while ($r = mysql_fetch_assoc($res)) $prices[] = $r;
    $manual = array();
    $res = $db->execute_dql("SELECT LOWER(TRIM(o.brand)) AS brand, LOWER(TRIM(REPLACE(o.model, '*', ''))) AS model, o.price_cny " .
        "FROM motor_price_observation o INNER JOIN (SELECT LOWER(TRIM(brand)) AS brand, " .
        "LOWER(TRIM(REPLACE(model, '*', ''))) AS model, MAX(id) AS latest_id FROM motor_price_observation " .
        "WHERE match_method='manual_review' GROUP BY LOWER(TRIM(brand)),LOWER(TRIM(REPLACE(model,'*','')))) latest ON latest.latest_id=o.id");
    while ($r = mysql_fetch_assoc($res)) $manual[] = $r;
    sc_json(array('success' => true, 'database' => $identity['database_name'],
        'table' => 'remodel_uavprop10k_test', 'data_select' => 9,
        'rows' => $rows, 'curves' => $curves, 'curve_table_counts' => $curve_counts,
        'motor_prices' => $prices, 'manual_prices' => $manual,
        'battery_profiles' => flyeval_battery_profiles()));
}
if ($mode === 'select') {
    if (empty($request['key'])) sc_json(array('success' => false, 'error' => 'key_required'));
    sc_json(selection_v2_run($request['key'], null, true));
}
sc_json(array('success' => false, 'error' => 'unknown_mode'));
