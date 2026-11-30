<?php

define("SELECTION_V2_AI_RATE_LIMIT_MAX", 30);
define("SELECTION_V2_AI_RATE_LIMIT_WINDOW", 18000);
define("SELECTION_V2_AI_MAX_BODY_BYTES", 32768);

require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . "battery_profiles.php";

function selection_v2_ai_apply_origin_header() {
    if (isset($GLOBALS["selection_v2_ai_allowed_origin"])) {
        header("Access-Control-Allow-Origin: " . $GLOBALS["selection_v2_ai_allowed_origin"]);
        header("Vary: Origin");
    }
}

function selection_v2_ai_response($payload, $status) {
    header("Content-Type: application/json; charset=UTF-8");
    selection_v2_ai_apply_origin_header();
    if (function_exists("http_response_code")) {
        http_response_code($status);
    }
    echo json_encode($payload);
    exit;
}

function selection_v2_ai_reject($error, $status) {
    selection_v2_ai_response(array("success" => false, "error" => $error), $status);
}

function selection_v2_ai_normalize_host($host) {
    return strtolower(trim(strval($host), "[] \t\n\r\0\x0B"));
}

function selection_v2_ai_allowed_host($host) {
    return in_array(selection_v2_ai_normalize_host($host), array(
        "flyeval.com",
        "www.flyeval.com",
        "flyeval.cn",
        "www.flyeval.cn",
        "rflysim.com",
        "www.rflysim.com",
        "rflysim.cn",
        "www.rflysim.cn",
        "localhost",
        "127.0.0.1",
        "::1"
    ), true);
}

function selection_v2_ai_request_scheme() {
    if (isset($_SERVER["HTTPS"]) && strtolower(strval($_SERVER["HTTPS"])) !== "off"
        && strval($_SERVER["HTTPS"]) !== "") {
        return "https";
    }
    return "http";
}

function selection_v2_ai_origin_port($parts, $scheme) {
    if (isset($parts["port"])) {
        return intval($parts["port"]);
    }
    return $scheme === "https" ? 443 : 80;
}

function selection_v2_ai_enforce_request_security() {
    $method = isset($_SERVER["REQUEST_METHOD"]) ? strtoupper($_SERVER["REQUEST_METHOD"]) : "";
    $host_header = isset($_SERVER["HTTP_HOST"]) ? trim($_SERVER["HTTP_HOST"]) : "";
    $request_scheme = selection_v2_ai_request_scheme();
    $request_parts = parse_url($request_scheme . "://" . $host_header);
    if (!is_array($request_parts) || !isset($request_parts["host"])) {
        selection_v2_ai_reject("invalid_host", 403);
    }
    $request_host = selection_v2_ai_normalize_host($request_parts["host"]);
    if (!selection_v2_ai_allowed_host($request_host)) {
        selection_v2_ai_reject("host_not_allowed", 403);
    }

    $origin = isset($_SERVER["HTTP_ORIGIN"]) ? trim($_SERVER["HTTP_ORIGIN"]) : "";
    $origin_parts = $origin !== "" ? parse_url($origin) : false;
    if (!is_array($origin_parts) || !isset($origin_parts["scheme"]) || !isset($origin_parts["host"])
        || isset($origin_parts["user"]) || isset($origin_parts["pass"])
        || (isset($origin_parts["path"]) && $origin_parts["path"] !== "")) {
        selection_v2_ai_reject("origin_required", 403);
    }
    $origin_scheme = strtolower($origin_parts["scheme"]);
    $origin_host = selection_v2_ai_normalize_host($origin_parts["host"]);
    $request_port = selection_v2_ai_origin_port($request_parts, $request_scheme);
    $origin_port = selection_v2_ai_origin_port($origin_parts, $origin_scheme);
    if (($origin_scheme !== "http" && $origin_scheme !== "https")
        || !selection_v2_ai_allowed_host($origin_host)
        || $origin_scheme !== $request_scheme
        || $origin_host !== $request_host
        || $origin_port !== $request_port) {
        selection_v2_ai_reject("origin_not_allowed", 403);
    }
    $GLOBALS["selection_v2_ai_allowed_origin"] = $origin;

    $fetch_site = isset($_SERVER["HTTP_SEC_FETCH_SITE"])
        ? strtolower(trim($_SERVER["HTTP_SEC_FETCH_SITE"]))
        : "";
    if ($fetch_site !== "" && $fetch_site !== "same-origin") {
        selection_v2_ai_reject("cross_site_request", 403);
    }

    if ($method === "OPTIONS") {
        selection_v2_ai_apply_origin_header();
        header("Access-Control-Allow-Methods: POST, OPTIONS");
        header("Access-Control-Allow-Headers: Content-Type, X-Requested-With");
        header("Access-Control-Max-Age: 600");
        if (function_exists("http_response_code")) {
            http_response_code(204);
        }
        exit;
    }
    if ($method !== "POST") {
        header("Allow: POST, OPTIONS");
        selection_v2_ai_reject("method_not_allowed", 405);
    }
    $requested_with = isset($_SERVER["HTTP_X_REQUESTED_WITH"])
        ? strtolower(trim($_SERVER["HTTP_X_REQUESTED_WITH"]))
        : "";
    if ($requested_with !== "xmlhttprequest") {
        selection_v2_ai_reject("invalid_request_client", 403);
    }
    $content_type = isset($_SERVER["CONTENT_TYPE"]) ? strtolower(trim($_SERVER["CONTENT_TYPE"])) : "";
    if (strpos($content_type, "application/json") !== 0) {
        selection_v2_ai_reject("content_type_not_allowed", 415);
    }
    if (isset($_SERVER["CONTENT_LENGTH"]) && intval($_SERVER["CONTENT_LENGTH"]) > SELECTION_V2_AI_MAX_BODY_BYTES) {
        selection_v2_ai_reject("request_too_large", 413);
    }
}

function selection_v2_ai_load_env_file($path) {
    if (!file_exists($path) || !is_readable($path)) {
        return;
    }
    $lines = file($path, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    if (!$lines) {
        return;
    }
    foreach ($lines as $line) {
        $line = trim($line);
        if ($line === "" || substr($line, 0, 1) === "#" || strpos($line, "=") === false) {
            continue;
        }
        $parts = explode("=", $line, 2);
        $key = trim($parts[0]);
        $value = trim($parts[1]);
        $value = trim($value, "\"'");
        $current = getenv($key);
        if ($key !== "" && ($current === false || trim($current) === "")) {
            putenv($key . "=" . $value);
            $_ENV[$key] = $value;
        }
    }
}

function selection_v2_ai_load_php_config($paths) {
    if (!is_array($paths)) {
        $paths = array($paths);
    }
    if (!isset($GLOBALS["selection_v2_ai_php_config"]) || !is_array($GLOBALS["selection_v2_ai_php_config"])) {
        $GLOBALS["selection_v2_ai_php_config"] = array();
    }
    foreach ($paths as $path) {
        if (!is_readable($path)) {
            continue;
        }
        $config = include $path;
        if (!is_array($config)) {
            continue;
        }
        foreach ($config as $key => $value) {
            if (is_string($key) && (is_string($value) || is_numeric($value))) {
                $GLOBALS["selection_v2_ai_php_config"][$key] = trim(strval($value));
            }
        }
        break;
    }
}

function selection_v2_ai_env($keys, $fallback) {
    $config = isset($GLOBALS["selection_v2_ai_php_config"]) && is_array($GLOBALS["selection_v2_ai_php_config"])
        ? $GLOBALS["selection_v2_ai_php_config"]
        : array();
    foreach ($keys as $key) {
        if (isset($config[$key]) && trim($config[$key]) !== "") {
            return trim($config[$key]);
        }
    }
    foreach ($keys as $key) {
        $value = getenv($key);
        if ($value !== false && trim($value) !== "") {
            return trim($value);
        }
        if (isset($_ENV[$key]) && trim($_ENV[$key]) !== "") {
            return trim($_ENV[$key]);
        }
    }
    return $fallback;
}

function selection_v2_ai_db_connect() {
    static $connected = null;
    static $db_tool = null;
    if ($connected === true && function_exists("mysql_ping") && @mysql_ping()) {
        return true;
    }
    if ($connected === false || !function_exists("mysql_connect")) {
        return false;
    }

    $shared_path = dirname(dirname(dirname(__FILE__))) . DIRECTORY_SEPARATOR
        . "php" . DIRECTORY_SEPARATOR . "mysql.class.php";
    $local_path = dirname(__FILE__) . DIRECTORY_SEPARATOR . "mysql.class.php";
    $paths = array($shared_path, $local_path);
    foreach ($paths as $path) {
        if (!class_exists("sqltool", false) && is_readable($path)) {
            ob_start();
            @include_once $path;
            ob_end_clean();
        }
        if (class_exists("sqltool", false)) {
            break;
        }
    }
    if (!class_exists("sqltool", false)) {
        $connected = false;
        return false;
    }

    $db_tool = @new sqltool();
    if (!function_exists("mysql_ping") || !@mysql_ping()) {
        $connected = false;
        return false;
    }
    $connected = true;
    return true;
}

function selection_v2_ai_db_rollback_unavailable() {
    @mysql_query("ROLLBACK");
    return array("decision" => "unavailable");
}

function selection_v2_ai_begin_ai_request($ip_address, $prompt_bytes) {
    if (!filter_var($ip_address, FILTER_VALIDATE_IP) || strlen($ip_address) > 45) {
        return array("decision" => "invalid_ip");
    }
    if (!selection_v2_ai_db_connect()) {
        return array("decision" => "unavailable");
    }

    $ip = mysql_real_escape_string($ip_address);
    $prompt_bytes = max(0, intval($prompt_bytes));
    if (!@mysql_query("START TRANSACTION")) {
        return array("decision" => "unavailable");
    }

    $upsert = "INSERT INTO ai_ip_access ("
        . "ip_address,total_attempts,total_ai_requests,total_rejected,first_seen_at,last_request_at,"
        . "is_blocked,blocked_until,block_reason,updated_at) VALUES ("
        . "'" . $ip . "',1,0,0,NOW(),NOW(),0,NULL,NULL,NOW()) "
        . "ON DUPLICATE KEY UPDATE total_attempts=total_attempts+1,last_request_at=NOW(),updated_at=NOW()";
    if (!@mysql_query($upsert)) {
        return selection_v2_ai_db_rollback_unavailable();
    }

    $access_result = @mysql_query(
        "SELECT is_blocked,blocked_until FROM ai_ip_access WHERE ip_address='" . $ip . "' FOR UPDATE"
    );
    if (!$access_result) {
        return selection_v2_ai_db_rollback_unavailable();
    }
    $access = mysql_fetch_assoc($access_result);
    mysql_free_result($access_result);
    if (!is_array($access)) {
        return selection_v2_ai_db_rollback_unavailable();
    }

    $is_blocked = intval($access["is_blocked"]) === 1;
    $blocked_until = isset($access["blocked_until"]) ? trim($access["blocked_until"]) : "";
    if ($is_blocked && $blocked_until !== "" && strtotime($blocked_until) <= time()) {
        if (!@mysql_query(
            "UPDATE ai_ip_access SET is_blocked=0,blocked_until=NULL,block_reason=NULL,updated_at=NOW() "
            . "WHERE ip_address='" . $ip . "'"
        )) {
            return selection_v2_ai_db_rollback_unavailable();
        }
        $is_blocked = false;
        $blocked_until = "";
    }
    if ($is_blocked) {
        if (!@mysql_query(
            "UPDATE ai_ip_access SET total_rejected=total_rejected+1,updated_at=NOW() "
            . "WHERE ip_address='" . $ip . "'"
        ) || !@mysql_query("COMMIT")) {
            return selection_v2_ai_db_rollback_unavailable();
        }
        return array("decision" => "blocked", "blocked_until" => $blocked_until);
    }

    $recent_result = @mysql_query(
        "SELECT COUNT(*) AS recent_count,UNIX_TIMESTAMP(MIN(requested_at)) AS oldest_at "
        . "FROM ai_request_log WHERE ip_address='" . $ip . "' "
        . "AND requested_at>=DATE_SUB(NOW(),INTERVAL 5 HOUR)"
    );
    if (!$recent_result) {
        return selection_v2_ai_db_rollback_unavailable();
    }
    $recent = mysql_fetch_assoc($recent_result);
    mysql_free_result($recent_result);
    if (!is_array($recent)) {
        return selection_v2_ai_db_rollback_unavailable();
    }
    if (intval($recent["recent_count"]) >= SELECTION_V2_AI_RATE_LIMIT_MAX) {
        $oldest_at = isset($recent["oldest_at"]) ? intval($recent["oldest_at"]) : time();
        $retry_after = max(1, $oldest_at + SELECTION_V2_AI_RATE_LIMIT_WINDOW - time());
        if (!@mysql_query(
            "UPDATE ai_ip_access SET total_rejected=total_rejected+1,updated_at=NOW() "
            . "WHERE ip_address='" . $ip . "'"
        ) || !@mysql_query("COMMIT")) {
            return selection_v2_ai_db_rollback_unavailable();
        }
        return array("decision" => "rate_limited", "retry_after" => $retry_after);
    }

    $insert_log = "INSERT INTO ai_request_log "
        . "(ip_address,requested_at,result_status,prompt_bytes) VALUES ("
        . "'" . $ip . "',NOW(),'pending'," . $prompt_bytes . ")";
    if (!@mysql_query($insert_log)) {
        return selection_v2_ai_db_rollback_unavailable();
    }
    $log_id = intval(mysql_insert_id());

    $overflow_result = @mysql_query(
        "SELECT id,requested_at FROM ai_request_log WHERE ip_address='" . $ip . "' "
        . "ORDER BY requested_at DESC,id DESC LIMIT " . SELECTION_V2_AI_RATE_LIMIT_MAX . ",1"
    );
    if (!$overflow_result) {
        return selection_v2_ai_db_rollback_unavailable();
    }
    $overflow = mysql_fetch_assoc($overflow_result);
    mysql_free_result($overflow_result);
    if (is_array($overflow)) {
        $overflow_id = intval($overflow["id"]);
        $overflow_time = mysql_real_escape_string($overflow["requested_at"]);
        if (!@mysql_query(
            "DELETE FROM ai_request_log WHERE ip_address='" . $ip . "' AND ("
            . "requested_at<'" . $overflow_time . "' OR (requested_at='" . $overflow_time
            . "' AND id<=" . $overflow_id . "))"
        )) {
            return selection_v2_ai_db_rollback_unavailable();
        }
    }

    if (!@mysql_query(
        "UPDATE ai_ip_access SET total_ai_requests=total_ai_requests+1,updated_at=NOW() "
        . "WHERE ip_address='" . $ip . "'"
    ) || !@mysql_query("COMMIT")) {
        return selection_v2_ai_db_rollback_unavailable();
    }
    return array("decision" => "allowed", "log_id" => $log_id);
}

function selection_v2_ai_finish_ai_request($log_id, $status, $latency_ms, $http_status, $error_code) {
    $log_id = intval($log_id);
    if ($log_id <= 0 || !selection_v2_ai_db_connect()) {
        return false;
    }
    $status = $status === "success" ? "success" : "failed";
    $latency_ms = max(0, min(2147483647, intval($latency_ms)));
    $http_status = max(0, min(65535, intval($http_status)));
    $error_sql = "NULL";
    if ($error_code !== null && trim(strval($error_code)) !== "") {
        $error_sql = "'" . mysql_real_escape_string(substr(strval($error_code), 0, 64)) . "'";
    }
    $sql = "UPDATE ai_request_log SET completed_at=NOW(),result_status='" . $status . "',"
        . "latency_ms=" . $latency_ms . ",http_status=" . $http_status . ",error_code=" . $error_sql
        . " WHERE id=" . $log_id;
    return @mysql_query($sql) ? true : false;
}

function selection_v2_ai_num($value, $fallback) {
    if (is_numeric($value)) {
        return floatval($value);
    }
    return $fallback;
}

function selection_v2_ai_int($value, $fallback) {
    if (is_numeric($value)) {
        return intval($value);
    }
    return $fallback;
}

function selection_v2_ai_base($current) {
    if (!is_array($current)) {
        $current = array();
    }
    return array(
        "copter_type" => isset($current["copter_type"]) ? strval($current["copter_type"]) : "4:1",
        "weight_sign" => selection_v2_ai_int(isset($current["weight_sign"]) ? $current["weight_sign"] : null, 1),
        "total_weight" => selection_v2_ai_num(isset($current["total_weight"]) ? $current["total_weight"] : null, 0.5),
        "hover_time" => selection_v2_ai_num(isset($current["hover_time"]) ? $current["hover_time"] : null, 17),
        "altitude" => selection_v2_ai_num(isset($current["altitude"]) ? $current["altitude"] : null, 50),
        "speed" => selection_v2_ai_num(isset($current["speed"]) ? $current["speed"] : null, 0),
        "design_purpose" => selection_v2_ai_int(isset($current["design_purpose"]) ? $current["design_purpose"] : null, 0),
        "battery_type" => flyeval_normalize_battery_type(isset($current["battery_type"]) ? $current["battery_type"] : "lipo"),
        "data_source" => selection_v2_ai_int(isset($current["data_source"]) ? $current["data_source"] : null, 0)
    );
}

function selection_v2_ai_convert_weight($value, $unit) {
    $n = floatval($value);
    $unit = strtolower(strval($unit));
    if ($unit === "g" || $unit === "克") {
        return round($n / 1000.0, 3);
    }
    return $n;
}

function selection_v2_ai_match_weight($text, $patterns) {
    foreach ($patterns as $pattern) {
        if (preg_match($pattern, $text, $m)) {
            $unit = isset($m[2]) ? $m[2] : "";
            return selection_v2_ai_convert_weight($m[1], $unit);
        }
    }
    return null;
}

function selection_v2_ai_match_number($text, $patterns) {
    foreach ($patterns as $pattern) {
        if (preg_match($pattern, $text, $m)) {
            return floatval($m[1]);
        }
    }
    return null;
}

function selection_v2_ai_convert_speed($value, $unit) {
    $speed = floatval($value);
    $unit = strtolower(strval($unit));
    if (preg_match("/km\\s*\\/?\\s*h|kmh|公里|千米/u", $unit)) {
        return round($speed / 3.6, 3);
    }
    return $speed;
}

function selection_v2_ai_match_speed($text) {
    $patterns = array(
        "/(?:飞行速度|速度|前飞|巡航|speed|fast)[^\\d]{0,12}(\\d+(?:\\.\\d+)?)\\s*(m\\/s|mps|米每秒|米\\/秒|km\\/h|kmh|公里每小时|公里\\/小时|千米每小时|千米\\/小时)?/iu",
        "/(\\d+(?:\\.\\d+)?)\\s*(m\\/s|mps|米每秒|米\\/秒|km\\/h|kmh|公里每小时|公里\\/小时|千米每小时|千米\\/小时)\\s*(?:飞行速度|速度|前飞|巡航|speed)?/iu"
    );
    foreach ($patterns as $pattern) {
        if (preg_match($pattern, $text, $m)) {
            $unit = isset($m[2]) ? $m[2] : "m/s";
            return selection_v2_ai_convert_speed($m[1], $unit);
        }
    }
    return null;
}

function selection_v2_ai_explicit_fields($text) {
    return array(
        "keep_current" => preg_match("/保持当前|沿用当前|其他不变|其它不变|不变|keep current|same as current/iu", $text) ? true : false,
        "copter_type" => preg_match("/六旋翼|六轴|四旋翼|四轴|八旋翼|八轴|三旋翼|三轴|x8|y6|共轴|quad|hexa|octo|tri/iu", $text) ? true : false,
        "weight" => preg_match("/载重|载荷|负载|起飞重量|最大起飞|总重|整机|机架\\s*\\+\\s*负载|机架和负载|机架加负载|机架负载|\\d+(?:\\.\\d+)?\\s*(kg|公斤|千克|g|克)/iu", $text) ? true : false,
        "hover_time" => preg_match("/续航|悬停|航时|hover|endurance|\\d+(?:\\.\\d+)?\\s*(分钟|min|mins|minute|minutes)/iu", $text) ? true : false,
        "altitude" => preg_match("/海拔|高度|altitude|-?\\d+(?:\\.\\d+)?\\s*(m(?![a-zA-Z]|\\s*\\/\\s*s)|米(?!\\s*每秒))/iu", $text) ? true : false,
        "speed" => preg_match("/(?:飞行速度|速度|前飞|巡航|speed)[^\\d]{0,16}\\d+(?:\\.\\d+)?|\\d+(?:\\.\\d+)?\\s*(m\\/s|mps|米每秒|米\\/秒|km\\/h|kmh|公里每小时|公里\\/小时|千米每小时|千米\\/小时)/iu", $text) ? true : false,
        "purpose" => preg_match("/巡检|电力|输电|电网|巡线|线路|配送|航拍|测绘|植保|外卖|物流|行业|农业|运输|侦察|侦查|勘探|救援|搜救|高速|竞速|特技|重载|长航时|续航|悬停|inspection|mapping|delivery|cargo|logistics|plant|camera|photo|video|rescue|speed|race|acro|heavy|endurance|hover/iu", $text) ? true : false,
        "battery_type" => preg_match("/li[-\\s]?po|lihv|high[-\\s]?voltage\\s*lipo|li[-\\s]?ion|nmc|三元锂|锂离子|lfp|lifepo4|磷酸铁锂/iu", $text) ? true : false,
        "data_source" => preg_match("/t[-\\s]?motor|tmotor|t-motor|默认数据库|默认库|所有数据库|default database/iu", $text) ? true : false
    );
}

function selection_v2_ai_latest_segment($text) {
    $raw = strval($text);
    $markers = array("补充信息：", "Additional information: ");
    foreach ($markers as $marker) {
        $idx = strrpos($raw, $marker);
        if ($idx !== false) {
            return trim(substr($raw, $idx + strlen($marker)));
        }
    }
    return trim($raw);
}

function selection_v2_ai_is_new_task_replacement($text) {
    $raw = strval($text);
    $has_mission_word = preg_match("/无人机|多旋翼|四旋翼|六旋翼|八旋翼|巡检|电力|输电|电网|巡线|配送|外卖|快递|物流|货运|运输|城市间|城际|跨城|航拍|测绘|植保|农业|侦察|侦查|勘探|救援|搜救|高速|竞速|特技|重载/iu", $raw);
    $has_new_task_verb = preg_match("/我要|我想|需要|想做|要做|帮我|换成|换为|改成|改为|重新|临时换|临时改|做一架|做一个/iu", $raw);
    $has_concrete_scene = preg_match("/城市间|城际|跨城|城市外卖|外卖无人机|配送无人机|货运无人机|物流无人机|电力巡检|电力巡线|线路巡检|行业巡检|巡检无人机|测绘无人机|植保无人机|航拍无人机|救援无人机|搜救无人机|勘探无人机/iu", $raw);
    $explicit = selection_v2_ai_explicit_fields($raw);
    return $has_mission_word && ($has_new_task_verb || $has_concrete_scene || ($explicit["copter_type"] && $explicit["purpose"]));
}

function selection_v2_ai_effective_text($text) {
    $raw = strval($text);
    $latest = selection_v2_ai_latest_segment($raw);
    if ($latest !== "" && $latest !== trim($raw) && selection_v2_ai_is_new_task_replacement($latest)) {
        return $latest;
    }
    return $raw;
}

function selection_v2_ai_mission_profile($text, $purpose) {
    $text = selection_v2_ai_effective_text($text);
    $profiles = array(
        0 => array("copter_type" => "4:1", "weight_sign" => 0, "total_weight" => 2.0, "hover_time" => 35, "altitude" => 50, "speed" => 0),
        1 => array("copter_type" => "6:1", "weight_sign" => 1, "total_weight" => 3.0, "hover_time" => 15, "altitude" => 50, "speed" => 3),
        2 => array("copter_type" => "4:1", "weight_sign" => 0, "total_weight" => 1.2, "hover_time" => 8, "altitude" => 50, "speed" => 18),
        3 => array("copter_type" => "4:1", "weight_sign" => 0, "total_weight" => 2.0, "hover_time" => 25, "altitude" => 100, "speed" => 5),
        4 => array("copter_type" => "4:1", "weight_sign" => 0, "total_weight" => 1.8, "hover_time" => 12, "altitude" => 50, "speed" => 18),
        5 => array("copter_type" => "6:1", "weight_sign" => 1, "total_weight" => 10.0, "hover_time" => 15, "altitude" => 20, "speed" => 5),
        6 => array("copter_type" => "6:1", "weight_sign" => 1, "total_weight" => 2.0, "hover_time" => 25, "altitude" => 80, "speed" => 8),
        7 => array("copter_type" => "6:1", "weight_sign" => 0, "total_weight" => 4.0, "hover_time" => 30, "altitude" => 100, "speed" => 6),
        8 => array("copter_type" => "6:1", "weight_sign" => 0, "total_weight" => 3.5, "hover_time" => 35, "altitude" => 300, "speed" => 8)
    );
    $design = selection_v2_ai_int($purpose, 0);
    $profile = isset($profiles[$design]) ? $profiles[$design] : $profiles[0];
    if (preg_match("/城市间|城际|跨城|外卖|快递|配送|货运|运输|物流|delivery|cargo|logistics/iu", $text)) {
        $profile = array("copter_type" => "6:1", "weight_sign" => 1, "total_weight" => 2.0, "hover_time" => 30, "altitude" => 120, "speed" => 10, "design_purpose" => 6);
    } else if (preg_match("/电力|输电|电网|巡线|线路巡检|power\\s*line|powerline|grid/iu", $text)) {
        $profile = array("copter_type" => "6:1", "weight_sign" => 0, "total_weight" => 4.5, "hover_time" => 30, "altitude" => 120, "speed" => 8, "design_purpose" => 7);
    } else if (preg_match("/测绘|mapping|survey/iu", $text)) {
        $profile = array("copter_type" => "4:1", "weight_sign" => 0, "total_weight" => 3.0, "hover_time" => 35, "altitude" => 120, "speed" => 7, "design_purpose" => 7);
    } else if (preg_match("/航拍|摄影|拍摄|camera|photo|video/iu", $text)) {
        $profile = array("copter_type" => "4:1", "weight_sign" => 0, "total_weight" => 2.0, "hover_time" => 25, "altitude" => 100, "speed" => 5, "design_purpose" => 3);
    } else if (preg_match("/植保|农业|喷洒|农药|plant/iu", $text)) {
        $profile = array("copter_type" => "6:1", "weight_sign" => 1, "total_weight" => 10.0, "hover_time" => 15, "altitude" => 20, "speed" => 5, "design_purpose" => 5);
    } else if (preg_match("/侦查|侦察|勘探|救援|搜救|recon|search|rescue/iu", $text)) {
        $profile = array("copter_type" => "6:1", "weight_sign" => 0, "total_weight" => 3.5, "hover_time" => 35, "altitude" => 300, "speed" => 8, "design_purpose" => 8);
    }
    if (!isset($profile["design_purpose"])) {
        $profile["design_purpose"] = $design;
    }
    return $profile;
}

function selection_v2_ai_has_mission_profile_intent($text) {
    $text = selection_v2_ai_effective_text($text);
    $explicit = selection_v2_ai_explicit_fields($text);
    return !$explicit["keep_current"] && $explicit["purpose"];
}

function selection_v2_ai_same_number($a, $b) {
    return abs(floatval($a) - floatval($b)) < 0.001;
}

function selection_v2_ai_replace_inherited_with_profile($requirements, $text, $current) {
    $text = selection_v2_ai_effective_text($text);
    if (!is_array($requirements) || !selection_v2_ai_has_mission_profile_intent($text)) {
        return $requirements;
    }
    $explicit = selection_v2_ai_explicit_fields($text);
    $current_base = selection_v2_ai_base($current);
    $purpose = isset($requirements["design_purpose"]) ? $requirements["design_purpose"] : $current_base["design_purpose"];
    $profile = selection_v2_ai_mission_profile($text, $purpose);
    if (!$explicit["copter_type"] && (!isset($requirements["copter_type"]) || strval($requirements["copter_type"]) === strval($current_base["copter_type"]))) {
        $requirements["copter_type"] = $profile["copter_type"];
    }
    if (!$explicit["weight"]) {
        $same_weight = isset($requirements["total_weight"]) && selection_v2_ai_same_number($requirements["total_weight"], $current_base["total_weight"]);
        $same_sign = !isset($requirements["weight_sign"]) || intval($requirements["weight_sign"]) === intval($current_base["weight_sign"]);
        if (!isset($requirements["total_weight"]) || ($same_weight && $same_sign)) {
            $requirements["weight_sign"] = $profile["weight_sign"];
            $requirements["total_weight"] = $profile["total_weight"];
        }
    }
    if (!$explicit["hover_time"] && (!isset($requirements["hover_time"]) || selection_v2_ai_same_number($requirements["hover_time"], $current_base["hover_time"]))) {
        $requirements["hover_time"] = $profile["hover_time"];
    }
    if (!$explicit["altitude"] && (!isset($requirements["altitude"]) || selection_v2_ai_same_number($requirements["altitude"], $current_base["altitude"]))) {
        $requirements["altitude"] = $profile["altitude"];
    }
    if (!$explicit["speed"] && (!isset($requirements["speed"]) || selection_v2_ai_same_number($requirements["speed"], $current_base["speed"]))) {
        $requirements["speed"] = $profile["speed"];
    }
    if (isset($profile["design_purpose"])) {
        $requirements["design_purpose"] = $profile["design_purpose"];
    }
    return $requirements;
}

function selection_v2_ai_enforce_profile_for_implicit_fields($requirements, $text) {
    if (!is_array($requirements) || !selection_v2_ai_has_mission_profile_intent($text)) {
        return $requirements;
    }
    $text = selection_v2_ai_effective_text($text);
    $explicit = selection_v2_ai_explicit_fields($text);
    if ($explicit["keep_current"]) {
        return $requirements;
    }
    $purpose = isset($requirements["design_purpose"]) ? $requirements["design_purpose"] : 0;
    $profile = selection_v2_ai_mission_profile($text, $purpose);
    if (!$explicit["copter_type"]) {
        $requirements["copter_type"] = $profile["copter_type"];
    }
    if (!$explicit["weight"]) {
        $requirements["weight_sign"] = $profile["weight_sign"];
        $requirements["total_weight"] = $profile["total_weight"];
    }
    if (!$explicit["hover_time"]) {
        $requirements["hover_time"] = $profile["hover_time"];
    }
    if (!$explicit["altitude"]) {
        $requirements["altitude"] = $profile["altitude"];
    }
    if (!$explicit["speed"]) {
        $requirements["speed"] = $profile["speed"];
    }
    if (isset($profile["design_purpose"])) {
        $requirements["design_purpose"] = $profile["design_purpose"];
    }
    return $requirements;
}

function selection_v2_ai_apply_profile_defaults($params, $text) {
    $text = selection_v2_ai_effective_text($text);
    if (!selection_v2_ai_has_mission_profile_intent($text)) {
        return $params;
    }
    $explicit = selection_v2_ai_explicit_fields($text);
    $profile = selection_v2_ai_mission_profile($text, isset($params["design_purpose"]) ? $params["design_purpose"] : 0);
    if (!$explicit["copter_type"]) {
        $params["copter_type"] = $profile["copter_type"];
    }
    if (!$explicit["weight"]) {
        $params["weight_sign"] = $profile["weight_sign"];
        $params["total_weight"] = $profile["total_weight"];
    }
    if (!$explicit["hover_time"]) {
        $params["hover_time"] = $profile["hover_time"];
    }
    if (!$explicit["altitude"]) {
        $params["altitude"] = $profile["altitude"];
    }
    if (!$explicit["speed"]) {
        $params["speed"] = $profile["speed"];
    }
    if (isset($profile["design_purpose"])) {
        $params["design_purpose"] = $profile["design_purpose"];
    }
    return $params;
}

function selection_v2_ai_infer_preferences($params, $text) {
    $levels = array(
        "endurance" => "medium",
        "payload" => "medium",
        "efficiency" => "medium",
        "safety" => "medium",
        "lightweight" => "low"
    );
    $design = selection_v2_ai_int(isset($params["design_purpose"]) ? $params["design_purpose"] : 0, 0);
    if (in_array($design, array(0, 3, 7, 8))) {
        $levels["endurance"] = "high";
        $levels["efficiency"] = "medium";
    }
    if (in_array($design, array(1, 5, 6))) {
        $levels["payload"] = "high";
        $levels["safety"] = "medium";
    }
    if (in_array($design, array(2, 4))) {
        $levels["safety"] = "high";
        $levels["lightweight"] = "high";
    }

    $weight = selection_v2_ai_num(isset($params["total_weight"]) ? $params["total_weight"] : 0, 0);
    $hover = selection_v2_ai_num(isset($params["hover_time"]) ? $params["hover_time"] : 0, 0);
    $alt = selection_v2_ai_num(isset($params["altitude"]) ? $params["altitude"] : 0, 0);

    if ($weight >= 8) {
        $levels["payload"] = "high";
        $levels["safety"] = "high";
        $levels["lightweight"] = "low";
    }
    if ($weight >= 20) {
        $levels["payload"] = "priority";
        $levels["safety"] = "high";
    }
    if ($hover >= 30) {
        $levels["endurance"] = "priority";
        $levels["efficiency"] = "high";
    }
    if ($alt >= 2000) {
        $levels["safety"] = "priority";
    } else if ($alt >= 500) {
        $levels["safety"] = "high";
    }
    if (preg_match("/安全|保守|余量|可靠/u", $text)) {
        $levels["safety"] = "high";
    }
    if (preg_match("/更长续航|长航时|续航优先/u", $text)) {
        $levels["endurance"] = "priority";
    }
    if (preg_match("/更大载重|载重优先|大载荷/u", $text)) {
        $levels["payload"] = "priority";
    }
    if (preg_match("/轻量|轻一点|更轻/u", $text)) {
        $levels["lightweight"] = "high";
    }
    if (preg_match("/整机轻|轻一些|轻一点|更轻/u", $text)) {
        $levels["lightweight"] = "priority";
    }
    return $levels;
}

function selection_v2_ai_sanitize($data, $fallback) {
    $params = selection_v2_ai_base($fallback);
    $valid_copter = array("3:1", "4:1", "6:1", "8:1", "3:2", "4:2");
    if (isset($data["copter_type"]) && in_array(strval($data["copter_type"]), $valid_copter)) {
        $params["copter_type"] = strval($data["copter_type"]);
    }
    $params["weight_sign"] = max(0, min(2, selection_v2_ai_int(isset($data["weight_sign"]) ? $data["weight_sign"] : $params["weight_sign"], $params["weight_sign"])));
    $total_weight = selection_v2_ai_num(isset($data["total_weight"]) ? $data["total_weight"] : null, $params["total_weight"]);
    if ($total_weight > 0) {
        $params["total_weight"] = round($total_weight, 3);
    }
    $hover_time = selection_v2_ai_num(isset($data["hover_time"]) ? $data["hover_time"] : null, $params["hover_time"]);
    if ($hover_time > 0) {
        $params["hover_time"] = round($hover_time, 3);
    }
    $params["altitude"] = round(selection_v2_ai_num(isset($data["altitude"]) ? $data["altitude"] : null, $params["altitude"]), 3);
    $speed = selection_v2_ai_num(isset($data["speed"]) ? $data["speed"] : null, $params["speed"]);
    $params["speed"] = round(max(0, min(200, $speed)), 3);
    $params["design_purpose"] = max(0, min(8, selection_v2_ai_int(isset($data["design_purpose"]) ? $data["design_purpose"] : $params["design_purpose"], $params["design_purpose"])));
    $params["battery_type"] = flyeval_normalize_battery_type(isset($data["battery_type"]) ? $data["battery_type"] : $params["battery_type"]);
    $params["data_source"] = selection_v2_ai_int(isset($data["data_source"]) ? $data["data_source"] : $params["data_source"], $params["data_source"]) == 1 ? 1 : 0;

    $allowed = array("off", "low", "medium", "high", "priority");
    $keys = array("endurance", "payload", "efficiency", "safety", "lightweight");
    $base_levels = selection_v2_ai_infer_preferences($params, "");
    $levels = array();
    $input_levels = isset($data["preference_levels"]) && is_array($data["preference_levels"]) ? $data["preference_levels"] : array();
    foreach ($keys as $key) {
        $value = isset($input_levels[$key]) ? strtolower(strval($input_levels[$key])) : "";
        $levels[$key] = in_array($value, $allowed) ? $value : $base_levels[$key];
    }
    $params["preference_levels"] = $levels;

    $range_min_raw = isset($data["total_weight_min"]) ? $data["total_weight_min"] : (isset($data["weight_range_min"]) ? $data["weight_range_min"] : null);
    $range_max_raw = isset($data["total_weight_max"]) ? $data["total_weight_max"] : (isset($data["weight_range_max"]) ? $data["weight_range_max"] : null);
    $range_min = is_numeric($range_min_raw) ? floatval($range_min_raw) : null;
    $range_max = is_numeric($range_max_raw) ? floatval($range_max_raw) : null;
    if ($range_min !== null && $range_max !== null && $range_min > 0 && $range_max >= $range_min) {
        $params["total_weight_min"] = round($range_min, 3);
        $params["total_weight_max"] = round($range_max, 3);
    }
    if (isset($data["reasoning_brief"]) && trim(strval($data["reasoning_brief"])) !== "") {
        $brief = trim(strval($data["reasoning_brief"]));
        $params["reasoning_brief"] = function_exists("mb_substr") ? mb_substr($brief, 0, 160, "UTF-8") : substr($brief, 0, 300);
    }
    return $params;
}

function selection_v2_ai_local_parse($text, $current) {
    $text = selection_v2_ai_effective_text($text);
    $params = selection_v2_ai_base($current);

    if (preg_match("/lihv|high[-\\s]?voltage\\s*lipo/iu", $text)) {
        $params["battery_type"] = "lihv";
    } else if (preg_match("/li[-\\s]?ion|nmc|三元锂|锂离子/iu", $text)) {
        $params["battery_type"] = "liion";
    } else if (preg_match("/lfp|lifepo4|磷酸铁锂/iu", $text)) {
        $params["battery_type"] = "lfp";
    } else if (preg_match("/li[-\\s]?po/iu", $text)) {
        $params["battery_type"] = "lipo";
    }

    if (preg_match("/x8|四轴八桨|共轴八|octo[_\\s-]?quad/iu", $text)) {
        $params["copter_type"] = "4:2";
    } else if (preg_match("/y6|三轴六桨|共轴六/iu", $text)) {
        $params["copter_type"] = "3:2";
    } else if (preg_match("/八旋翼|八轴|octo/iu", $text)) {
        $params["copter_type"] = "8:1";
    } else if (preg_match("/六旋翼|六轴|hexa/iu", $text)) {
        $params["copter_type"] = "6:1";
    } else if (preg_match("/三旋翼|三轴|tri/iu", $text)) {
        $params["copter_type"] = "3:1";
    } else if (preg_match("/四旋翼|四轴|quad/iu", $text)) {
        $params["copter_type"] = "4:1";
    }

    if (preg_match("/机架\\s*\\+\\s*负载|机架和负载|机架加负载|机架负载|frame\\s*\\+\\s*payload|frame\\s+and\\s+payload/iu", $text)) {
        $params["weight_sign"] = 2;
    } else if (preg_match("/起飞重量|最大起飞|总重|整机|all[-\\s]?up/iu", $text)) {
        $params["weight_sign"] = 0;
    } else if (preg_match("/载重|载荷|负载|payload|外卖|快递|配送|货运|运输|物流|城市间|城际|跨城|携带/iu", $text)) {
        $params["weight_sign"] = 1;
    }

    $payload_weight = selection_v2_ai_match_weight($text, array(
        "/(?:载重|载荷|负载|payload|携带|配送|货运|运输|物流|外卖|快递|城市间|城际|跨城)[^\\d]{0,12}(\\d+(?:\\.\\d+)?)\\s*(kg|公斤|千克|g|克)?/iu",
        "/(\\d+(?:\\.\\d+)?)\\s*(kg|公斤|千克|g|克)\\s*(?:载重|载荷|负载|payload)/iu"
    ));
    $takeoff_weight = selection_v2_ai_match_weight($text, array(
        "/(?:起飞重量|最大起飞|总重|整机|all[-\\s]?up)[^\\d]{0,12}(\\d+(?:\\.\\d+)?)\\s*(kg|公斤|千克|g|克)?/iu",
        "/(\\d+(?:\\.\\d+)?)\\s*(kg|公斤|千克|g|克)\\s*(?:起飞重量|总重|整机)/iu"
    ));
    $body_weight = selection_v2_ai_match_weight($text, array(
        "/(?:机架\\s*\\+\\s*负载|机架和负载|机架加负载|机架负载|frame\\s*\\+\\s*payload|frame\\s+and\\s+payload)[^\\d]{0,12}(\\d+(?:\\.\\d+)?)\\s*(kg|公斤|千克|g|克)?/iu"
    ));
    $generic_weight = selection_v2_ai_match_weight($text, array(
        "/(\\d+(?:\\.\\d+)?)\\s*(kg|公斤|千克|g|克)/iu"
    ));

    if ($payload_weight !== null) {
        $params["total_weight"] = $payload_weight;
        $params["weight_sign"] = 1;
    } else if ($takeoff_weight !== null) {
        $params["total_weight"] = $takeoff_weight;
        $params["weight_sign"] = 0;
    } else if ($body_weight !== null) {
        $params["total_weight"] = $body_weight;
        $params["weight_sign"] = 2;
    } else if ($generic_weight !== null) {
        $params["total_weight"] = $generic_weight;
    }

    $hover = selection_v2_ai_match_number($text, array(
        "/(?:续航|悬停|航时|hover|endurance)[^\\d]{0,12}(\\d+(?:\\.\\d+)?)\\s*(?:分钟|min|mins|minute|minutes)?/iu",
        "/(\\d+(?:\\.\\d+)?)\\s*(?:分钟|min|mins|minute|minutes)/iu"
    ));
    if ($hover !== null) {
        $params["hover_time"] = $hover;
    }
    $alt = selection_v2_ai_match_number($text, array(
        "/(?:海拔|高度|altitude)[^\\d-]{0,12}(-?\\d+(?:\\.\\d+)?)\\s*(?:m|米)?/iu",
        "/(-?\\d+(?:\\.\\d+)?)\\s*(?:m|米)\\s*(?:海拔|高度)/iu"
    ));
    if ($alt !== null) {
        $params["altitude"] = $alt;
    }
    $speed = selection_v2_ai_match_speed($text);
    if ($speed !== null) {
        $params["speed"] = $speed;
    }

    if (preg_match("/植保|农业|喷洒|农药|plant/iu", $text)) {
        $params["design_purpose"] = 5;
    } else if (preg_match("/城市间|城际|跨城|外卖|快递|配送|货运|运输|物流|delivery|cargo|logistics/iu", $text)) {
        $params["design_purpose"] = 6;
    } else if (preg_match("/巡检|测绘|电力|inspection|mapping/iu", $text)) {
        $params["design_purpose"] = 7;
    } else if (preg_match("/侦查|勘探|救援|搜救|recon|search|rescue/iu", $text)) {
        $params["design_purpose"] = 8;
    } else if (preg_match("/航拍|摄影|拍摄|camera|photo|video/iu", $text)) {
        $params["design_purpose"] = 3;
    } else if (preg_match("/高速|速度|speed|fast/iu", $text)) {
        $params["design_purpose"] = 4;
    } else if (preg_match("/竞速|机动|特技|race|acro/iu", $text)) {
        $params["design_purpose"] = 2;
    } else if (preg_match("/重载|大载重|heavy/iu", $text)) {
        $params["design_purpose"] = 1;
    } else if (preg_match("/长航时|续航优先|悬停优先|endurance/iu", $text)) {
        $params["design_purpose"] = 0;
    }

    if (preg_match("/t[-\\s]?motor|tmotor|t-motor/iu", $text)) {
        $params["data_source"] = 1;
    } else if (preg_match("/默认数据库|默认库|default database/iu", $text)) {
        $params["data_source"] = 0;
    }
    $params = selection_v2_ai_apply_profile_defaults($params, $text);
    $params["preference_levels"] = selection_v2_ai_infer_preferences($params, $text);
    return selection_v2_ai_sanitize($params, selection_v2_ai_base($current));
}

function selection_v2_ai_extract_json($text) {
    $text = trim($text);
    $text = preg_replace("/^```(?:json)?/i", "", $text);
    $text = preg_replace("/```$/", "", trim($text));
    $data = json_decode($text, true);
    if (is_array($data)) {
        return $data;
    }
    $start = strpos($text, "{");
    $end = strrpos($text, "}");
    if ($start !== false && $end !== false && $end > $start) {
        $data = json_decode(substr($text, $start, $end - $start + 1), true);
        if (is_array($data)) {
            return $data;
        }
    }
    return null;
}

function selection_v2_ai_http_post_json($url, $body, $api_key) {
    $json = json_encode($body);
    if (function_exists("curl_init")) {
        $ch = curl_init($url);
        curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
        curl_setopt($ch, CURLOPT_POST, true);
        curl_setopt($ch, CURLOPT_POSTFIELDS, $json);
        curl_setopt($ch, CURLOPT_TIMEOUT, intval(selection_v2_ai_env(array("AI_PARSE_TIMEOUT"), "30")));
        curl_setopt($ch, CURLOPT_HTTPHEADER, array(
            "Content-Type: application/json",
            "Authorization: Bearer " . $api_key
        ));
        $proxy = selection_v2_ai_env(array("HTTPS_PROXY", "HTTP_PROXY"), "");
        if ($proxy !== "") {
            curl_setopt($ch, CURLOPT_PROXY, $proxy);
        }
        $ca_info = selection_v2_ai_env(array("AI_CA_BUNDLE", "CURL_CA_BUNDLE", "SSL_CERT_FILE"), "");
        if ($ca_info !== "" && file_exists($ca_info)) {
            curl_setopt($ch, CURLOPT_CAINFO, $ca_info);
        }
        $verify_ssl = strtolower(selection_v2_ai_env(array("AI_VERIFY_SSL"), "true"));
        if (in_array($verify_ssl, array("0", "false", "no", "off"), true)) {
            curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
            curl_setopt($ch, CURLOPT_SSL_VERIFYHOST, 0);
        }
        $response = curl_exec($ch);
        $errno = curl_errno($ch);
        $error = curl_error($ch);
        $status = curl_getinfo($ch, CURLINFO_HTTP_CODE);
        curl_close($ch);
        if ($errno) {
            throw new Exception("curl_error:" . $error);
        }
        if ($status < 200 || $status >= 300) {
            throw new Exception("api_http_status:" . $status . ":" . substr($response, 0, 300));
        }
        return $response;
    }

    $headers = "Content-Type: application/json\r\nAuthorization: Bearer " . $api_key . "\r\n";
    $context = stream_context_create(array(
        "http" => array(
            "method" => "POST",
            "header" => $headers,
            "content" => $json,
            "timeout" => intval(selection_v2_ai_env(array("AI_PARSE_TIMEOUT"), "30"))
        )
    ));
    $response = file_get_contents($url, false, $context);
    if ($response === false) {
        throw new Exception("file_get_contents_failed");
    }
    return $response;
}

function selection_v2_ai_call_model($message, $current) {
    $message = selection_v2_ai_effective_text($message);
    $api_key = selection_v2_ai_env(array("DEEPSEEK_API_KEY", "OPENAI_API_KEY", "LLM_API_KEY", "AI_API_KEY"), "");
    if ($api_key === "") {
        throw new Exception("missing_api_key");
    }

    $base_url = selection_v2_ai_env(array("DEEPSEEK_BASE_URL", "OPENAI_BASE_URL"), "https://api.deepseek.com");
    $model = selection_v2_ai_env(array("DEEPSEEK_MODEL", "OPENAI_MODEL"), "deepseek-chat");
    $url = rtrim($base_url, "/") . "/chat/completions";
    $system = "你是无人机动力系统选型需求解析器。只输出JSON。字段为requirements。"
        . "requirements必须完整包含copter_type,weight_sign,total_weight,hover_time,altitude,speed,design_purpose,battery_type,data_source,preference_levels，不要只返回变化字段。"
        . "copter_type只能是3:1,4:1,6:1,8:1,3:2,4:2。"
        . "weight_sign:0整机重量,1负载重量,2机架+负载重量。"
        . "total_weight必须是一个代表性单值，单位kg；如果用户没有明确说载重/负载数值，只说电力巡检、外卖、配送等任务机，应优先按整机重量weight_sign=0估计。"
        . "你可以额外输出total_weight_min和total_weight_max，表示该重量口径下你判断的合理任务范围kg；total_weight应位于这个范围内，取适合开始选型的中位或偏保守代表值，不要输出区间字符串。"
        . "你可以额外输出reasoning_brief，用一句话说明补齐依据。"
        . "speed为飞行速度下限，单位m/s；若用户使用km/h请换算为m/s。"
        . "design_purpose:0悬停续航,1最大载重,2机动特技,3航拍摄影,4高速前飞,5植保作业,6货运运输,7行业巡检,8勘探侦查。"
        . "battery_type只能是lipo,lihv,liion,lfp；liion表示Li-ion三元锂。如果用户未指定电池类型，沿用current_requirements中的battery_type。"
        . "data_source:0默认数据库,1=T-MOTOR。"
        . "preference_levels的endurance,payload,efficiency,safety,lightweight只能取off,low,medium,high,priority。"
        . "必须根据任务场景判断design_purpose，而不是沿用current_requirements。分类规则：悬停/长航时观察=>0；明确大载荷/重载但非运输=>1；竞速/机动/特技=>2；航拍/摄影/影视=>3；高速前飞=>4；植保/喷洒/农业作业=>5；外卖/快递/配送/物流/货运/运输/城市间/城际/跨城=>6；巡检/电力巡线/测绘/行业检查=>7；侦查/勘探/搜救/救援=>8。"
        . "如果用户只给用途或模糊任务，不要简单复制current_requirements；current_requirements只是当前页面状态，不是任务画像。应根据你对该无人机任务场景的理解，独立补齐一套合理、可执行、适合开始选型的任务参数。"
        . "只有用户明确说保持当前、沿用当前、其他不变时，才沿用current_requirements中的缺省字段。"
        . "用户明确给出的数值和结构必须优先保留；未给出的字段由你按任务场景、常见工程配置和安全余量合理推断。"
        . "对于电力巡检、外卖配送、货运等商业任务，不要低估为玩具级小飞机；要考虑任务载荷、电池、冗余和安全余量。";
    $payload = array(
        "model" => $model,
        "temperature" => 0.1,
        "messages" => array(
            array("role" => "system", "content" => $system),
            array("role" => "user", "content" => json_encode(array(
                "message" => $message,
                "current_requirements" => selection_v2_ai_base($current)
            )))
        ),
        "response_format" => array("type" => "json_object")
    );
    $last_error = null;
    $response = null;
    for ($attempt = 0; $attempt < 2; $attempt++) {
        try {
            $response = selection_v2_ai_http_post_json($url, $payload, $api_key);
            break;
        } catch (Exception $e) {
            $last_error = $e;
            if ($attempt == 0) {
                usleep(300000);
            }
        }
    }
    if ($response === null) {
        throw $last_error;
    }
    $data = json_decode($response, true);
    if (!is_array($data) || !isset($data["choices"][0]["message"]["content"])) {
        throw new Exception("invalid_model_response");
    }
    $parsed = selection_v2_ai_extract_json($data["choices"][0]["message"]["content"]);
    if (!is_array($parsed)) {
        throw new Exception("invalid_model_json");
    }
    $requirements = isset($parsed["requirements"]) && is_array($parsed["requirements"]) ? $parsed["requirements"] : $parsed;
    return selection_v2_ai_sanitize($requirements, selection_v2_ai_base($current));
}

selection_v2_ai_enforce_request_security();

$root = dirname(dirname(__FILE__));
$site_root = dirname($root);
selection_v2_ai_load_php_config(array(
    dirname(__FILE__) . DIRECTORY_SEPARATOR . "config" . DIRECTORY_SEPARATOR . "ai.php",
    $site_root . DIRECTORY_SEPARATOR . "php" . DIRECTORY_SEPARATOR . "config" . DIRECTORY_SEPARATOR . "ai.php"
));
selection_v2_ai_load_env_file($root . DIRECTORY_SEPARATOR . ".env");
selection_v2_ai_load_env_file($site_root . DIRECTORY_SEPARATOR . ".env");

$raw = file_get_contents("php://input");
if ($raw === false || strlen($raw) > SELECTION_V2_AI_MAX_BODY_BYTES) {
    selection_v2_ai_response(array("success" => false, "error" => "request_too_large"), 413);
}
$payload = json_decode($raw, true);
if (!is_array($payload)) {
    selection_v2_ai_response(array("success" => false, "error" => "invalid_json"), 400);
}

$message = isset($payload["message"]) ? strval($payload["message"]) : "";
$current = isset($payload["current_requirements"]) && is_array($payload["current_requirements"]) ? $payload["current_requirements"] : array();
$remote_addr = isset($_SERVER["REMOTE_ADDR"]) ? trim($_SERVER["REMOTE_ADDR"]) : "";
$access = selection_v2_ai_begin_ai_request($remote_addr, strlen($raw));
$decision = isset($access["decision"]) ? $access["decision"] : "unavailable";

if ($decision === "blocked") {
    $blocked_response = array("success" => false, "error" => "ip_blocked");
    if (isset($access["blocked_until"]) && trim($access["blocked_until"]) !== "") {
        $blocked_response["blocked_until"] = $access["blocked_until"];
    }
    selection_v2_ai_response($blocked_response, 403);
}
if ($decision === "rate_limited") {
    $retry_after = isset($access["retry_after"]) ? max(1, intval($access["retry_after"])) : SELECTION_V2_AI_RATE_LIMIT_WINDOW;
    header("Retry-After: " . $retry_after);
    selection_v2_ai_response(array(
        "success" => false,
        "error" => "rate_limit_exceeded",
        "retry_after_seconds" => $retry_after,
        "limit" => SELECTION_V2_AI_RATE_LIMIT_MAX,
        "window_seconds" => SELECTION_V2_AI_RATE_LIMIT_WINDOW
    ), 429);
}
if ($decision === "invalid_ip") {
    selection_v2_ai_response(array("success" => false, "error" => "invalid_client_ip"), 403);
}
if ($decision !== "allowed") {
    $requirements = selection_v2_ai_local_parse($message, $current);
    selection_v2_ai_response(array(
        "success" => true,
        "source" => "local_rule",
        "warning" => "ai_access_db_unavailable",
        "requirements" => $requirements
    ), 200);
}

$log_id = isset($access["log_id"]) ? intval($access["log_id"]) : 0;
$started_at = microtime(true);

try {
    $requirements = selection_v2_ai_call_model($message, $current);
    selection_v2_ai_finish_ai_request(
        $log_id,
        "success",
        round((microtime(true) - $started_at) * 1000),
        200,
        null
    );
    selection_v2_ai_response(array(
        "success" => true,
        "source" => selection_v2_ai_env(array("AI_PARSE_SOURCE"), "deepseek"),
        "requirements" => $requirements
    ), 200);
} catch (Exception $e) {
    $requirements = selection_v2_ai_local_parse($message, $current);
    selection_v2_ai_finish_ai_request(
        $log_id,
        "failed",
        round((microtime(true) - $started_at) * 1000),
        200,
        "deepseek_request_failed"
    );
    selection_v2_ai_response(array(
        "success" => true,
        "source" => "local_rule",
        "warning" => $e->getMessage(),
        "requirements" => $requirements
    ), 200);
}

?>
