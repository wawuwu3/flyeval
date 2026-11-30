<?php
/** Read-only source evidence. This endpoint does not certify compatibility. */
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
if (isset($_SERVER['REQUEST_METHOD']) && $_SERVER['REQUEST_METHOD'] !== 'GET') {
    http_response_code(405);
    header('Allow: GET');
    echo json_encode(array('ok' => false, 'error' => 'GET required'));
    exit;
}
require_once dirname(__FILE__) . '/mysql.class.php';
$db = new sqltool();
function motor_knowledge_query($sql) {
    $result = mysql_query($sql);
    if (!$result) {
        throw new Exception('Knowledge data unavailable');
    }
    $rows = array();
    while ($row = mysql_fetch_assoc($result)) {
        $rows[] = $row;
    }
    return $rows;
}
function motor_knowledge_json($text) {
    $value = json_decode($text, true);
    return is_array($value) ? $value : null;
}
try {
    $num = isset($_GET['motor_num']) ? trim($_GET['motor_num']) : '';
    if ($num !== '' && (!ctype_digit($num) || strlen($num) > 255)) {
        http_response_code(400);
        echo json_encode(array('ok' => false, 'error' => 'motor_num must be a numeric database record ID'));
        exit;
    }
    $policy = array(
        'source_statements_only' => true,
        'independently_validated' => false,
        'test_combinations_are_not_universal_limits' => true,
        'preserve_voltage_propeller_kv_version_and_test_conditions' => true
    );
    if ($num === '') {
        $limit = isset($_GET['limit']) ? max(1, min(50, intval($_GET['limit']))) : 20;
        $q = isset($_GET['q']) ? trim($_GET['q']) : '';
        if (strlen($q) > 240) {
            http_response_code(400);
            echo json_encode(array('ok' => false, 'error' => 'q is too long'));
            exit;
        }
        $where = '';
        if ($q !== '') {
            $escaped = mysql_real_escape_string($q);
            $where = " WHERE LOCATE('" . $escaped . "',CONCAT(brand,' ',model))>0";
        }
        $rows = motor_knowledge_query('SELECT motor_num,brand,model,status,exact_source_count,coverage_json FROM motor_knowledge_coverage' . $where . ' ORDER BY brand,model LIMIT ' . $limit);
        foreach ($rows as &$row) {
            $row['coverage'] = motor_knowledge_json($row['coverage_json']);
            unset($row['coverage_json']);
        }
        unset($row);
        echo json_encode(array('ok' => true, 'items' => $rows, 'limit' => $limit, 'policy' => $policy), JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
        exit;
    }
    $id = mysql_real_escape_string($num);
    $motors = motor_knowledge_query("SELECT num,brand,type,KV,price_cny FROM motor WHERE num='" . $id . "' LIMIT 1");
    if (!$motors) {
        http_response_code(404);
        echo json_encode(array('ok' => false, 'error' => 'Motor not found'));
        exit;
    }
    $coverage = motor_knowledge_query("SELECT coverage_json FROM motor_knowledge_coverage WHERE motor_num='" . $id . "'");
    $sources = motor_knowledge_query("SELECT l.source_id,l.match_scope,l.authority,s.source_url,s.title,s.document_kind,s.retrieved_at,s.sha256 FROM motor_knowledge_link l JOIN motor_knowledge_source s ON s.source_id=l.source_id WHERE l.motor_num='" . $id . "' ORDER BY l.match_scope,s.source_url");
    $evidence = motor_knowledge_query("SELECT e.evidence_id,e.source_id,e.category,e.evidence_kind,e.field_name,e.value_text,e.source_quote,e.verification_status,s.source_url FROM motor_compatibility_evidence e JOIN motor_knowledge_source s ON s.source_id=e.source_id WHERE e.motor_num='" . $id . "' ORDER BY e.category,e.evidence_kind,e.evidence_id");
    echo json_encode(array(
        'ok' => true,
        'motor' => $motors[0],
        'coverage' => $coverage ? motor_knowledge_json($coverage[0]['coverage_json']) : null,
        'sources' => $sources,
        'evidence' => $evidence,
        'policy' => $policy
    ), JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
} catch (Exception $error) {
    http_response_code(503);
    echo json_encode(array('ok' => false, 'error' => 'Knowledge tables are not available'));
}
