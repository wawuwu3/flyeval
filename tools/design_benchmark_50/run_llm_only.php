<?php
// Direct-generation baseline: no database lookup, retrieval, or selector call.
$config_path = dirname(dirname(dirname(__FILE__))) . '/php/config/ai.php';
if (!is_readable($config_path)) {
    fwrite(STDERR, "Model configuration is unavailable\n");
    exit(2);
}
$config = include $config_path;
if (!is_array($config) || empty($config['DEEPSEEK_API_KEY'])) {
    fwrite(STDERR, "Model API key is unavailable\n");
    exit(2);
}
$request = json_decode(stream_get_contents(STDIN), true);
if (!is_array($request) || empty($request['prompt'])) {
    fwrite(STDERR, "Expected a prompt object\n");
    exit(2);
}
$system = '你是一名多旋翼无人机动力系统设计工程师。仅根据用户任务和你的知识直接给出一套具体配置；'
    . '不能调用外部数据库、工具或推荐算法。只输出一个JSON对象，字段必须包含：'
    . 'motor_brand、motor_model、propeller_model、voltage_s、battery_type、battery_capacity_mah、'
    . 'esc_model、frame_mm、predicted_hover_min、reasoning_brief、uncertainties。'
    . '电机与桨请给可核对的具体型号；不知道时填null，不要把猜测写成已验证事实。'
    . 'battery_type只用lipo或liion，voltage_s是串联节数，battery_capacity_mah是毫安时。';
$payload = array(
    'model' => isset($config['DEEPSEEK_MODEL']) ? $config['DEEPSEEK_MODEL'] : 'deepseek-chat',
    'temperature' => 0,
    'response_format' => array('type' => 'json_object'),
    'messages' => array(
        array('role' => 'system', 'content' => $system),
        array('role' => 'user', 'content' => $request['prompt'])
    )
);
$base = isset($config['DEEPSEEK_BASE_URL']) ? $config['DEEPSEEK_BASE_URL'] : 'https://api.deepseek.com';
$url = rtrim($base, '/') . '/chat/completions';
$ch = curl_init($url);
curl_setopt($ch, CURLOPT_POST, true);
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_CONNECTTIMEOUT, 20);
curl_setopt($ch, CURLOPT_TIMEOUT, 90);
curl_setopt($ch, CURLOPT_HTTPHEADER, array(
    'Content-Type: application/json',
    'Authorization: Bearer ' . $config['DEEPSEEK_API_KEY']
));
curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($payload, JSON_UNESCAPED_UNICODE));
if (!empty($config['AI_CA_BUNDLE'])) {
    curl_setopt($ch, CURLOPT_CAINFO, $config['AI_CA_BUNDLE']);
}
$raw = curl_exec($ch);
$status = curl_getinfo($ch, CURLINFO_HTTP_CODE);
$error = curl_error($ch);
curl_close($ch);
if ($raw === false || $status < 200 || $status >= 300) {
    echo json_encode(array('success' => false, 'http_status' => $status,
        'error' => $error !== '' ? $error : 'model_http_error'));
    exit(0);
}
$response = json_decode($raw, true);
$content = isset($response['choices'][0]['message']['content'])
    ? $response['choices'][0]['message']['content'] : null;
echo json_encode(array('success' => is_string($content), 'http_status' => $status,
    'model' => $payload['model'], 'content' => $content), JSON_UNESCAPED_UNICODE);
