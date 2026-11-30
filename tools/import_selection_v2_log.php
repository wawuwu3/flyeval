<?php

if (PHP_SAPI !== 'cli') {
    if (function_exists('http_response_code')) {
        http_response_code(403);
    }
    exit("CLI only.\n");
}

require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . '..' . DIRECTORY_SEPARATOR
    . 'php' . DIRECTORY_SEPARATOR . 'selection_v2_db_log.php';

$default_config = dirname(__FILE__) . DIRECTORY_SEPARATOR . '..' . DIRECTORY_SEPARATOR
    . 'php' . DIRECTORY_SEPARATOR . 'config' . DIRECTORY_SEPARATOR . 'database.local.php';
$default_log = dirname(__FILE__) . DIRECTORY_SEPARATOR . '..' . DIRECTORY_SEPARATOR
    . 'logreport' . DIRECTORY_SEPARATOR . 'selection_v2.log';
$config_path = isset($argv[1]) && $argv[1] !== '--dry-run' ? $argv[1] : $default_config;
$log_path = isset($argv[2]) && $argv[2] !== '--dry-run' ? $argv[2] : $default_log;
$dry_run = in_array('--dry-run', $argv, true);
$detail_limit = intval(SELECTION_V2_LOG_DETAIL_LIMIT);
$detail_days = intval(SELECTION_V2_LOG_DETAIL_DAYS);

function selection_v2_import_load_config($config_path) {
    if ($config_path === '--env') {
        return array(
            'host' => getenv('RFLYSIM_DB_HOST'),
            'user' => getenv('RFLYSIM_DB_USER'),
            'password' => getenv('RFLYSIM_DB_PASSWORD'),
            'database' => getenv('RFLYSIM_DB_NAME')
        );
    }
    if (!is_readable($config_path)) {
        return null;
    }
    $config = include $config_path;
    return is_array($config) ? $config : null;
}

function selection_v2_import_connect($config) {
    $required = array('host', 'user', 'password', 'database');
    foreach ($required as $key) {
        if (!is_array($config) || !array_key_exists($key, $config)) {
            return false;
        }
    }
    $conn = @mysqli_connect(
        $config['host'],
        $config['user'],
        $config['password'],
        $config['database']
    );
    if ($conn) {
        @mysqli_set_charset($conn, 'utf8');
    }
    return $conn;
}

function selection_v2_import_sql_string($conn, $value, $max_bytes) {
    $value = strval($value);
    if ($max_bytes > 0 && strlen($value) > $max_bytes) {
        $value = substr($value, 0, $max_bytes);
    }
    return "'" . mysqli_real_escape_string($conn, $value) . "'";
}

function selection_v2_import_sql_number($values, $key) {
    if (!is_array($values) || !isset($values[$key]) || !is_numeric($values[$key])) {
        return 'NULL';
    }
    return strval(floatval($values[$key]));
}

function selection_v2_import_nonnegative_int($values, $key) {
    if (!is_array($values) || !isset($values[$key]) || !is_numeric($values[$key])) {
        return 0;
    }
    return max(0, intval($values[$key]));
}

function selection_v2_import_json($value) {
    $json = json_encode($value);
    return $json === false ? '[]' : $json;
}

function selection_v2_import_recent_lines($log_path, $limit, &$total_lines) {
    $buffer = array();
    $total_lines = 0;
    $file = new SplFileObject($log_path, 'r');
    while (!$file->eof()) {
        $line = trim($file->fgets());
        if ($line === '') {
            continue;
        }
        $total_lines++;
        $buffer[] = $line;
        if (count($buffer) > $limit) {
            array_shift($buffer);
        }
    }
    return $buffer;
}

if (!is_readable($log_path)) {
    fwrite(STDERR, "Selection V2 log is not readable.\n");
    exit(1);
}

$total_lines = 0;
$lines = selection_v2_import_recent_lines($log_path, $detail_limit, $total_lines);
$report = array(
    'status' => 'ok',
    'mode' => $dry_run ? 'dry-run' : 'import',
    'total_lines' => $total_lines,
    'considered_lines' => count($lines),
    'discarded_by_limit' => max(0, $total_lines - count($lines)),
    'malformed_lines' => 0,
    'expired_lines' => 0,
    'duplicate_lines' => 0,
    'imported_lines' => 0
);

$conn = null;
if (!$dry_run) {
    if (!function_exists('mysqli_connect')) {
        fwrite(STDERR, "The mysqli extension is required.\n");
        exit(1);
    }
    $config = selection_v2_import_load_config($config_path);
    $conn = selection_v2_import_connect($config);
    if (!$conn) {
        fwrite(STDERR, "Database connection failed.\n");
        exit(1);
    }
    if (!mysqli_query($conn, 'START TRANSACTION')) {
        fwrite(STDERR, "Could not start import transaction.\n");
        mysqli_close($conn);
        exit(1);
    }
}

$expires_before = time() - ($detail_days * 86400);
$failed = false;
foreach ($lines as $line) {
    $entry = json_decode($line, true);
    if (!is_array($entry) || !isset($entry['time']) || !isset($entry['status'])) {
        $report['malformed_lines']++;
        continue;
    }
    $timestamp = strtotime($entry['time']);
    if ($timestamp === false) {
        $report['malformed_lines']++;
        continue;
    }
    if ($timestamp < $expires_before) {
        $report['expired_lines']++;
        continue;
    }
    if ($dry_run) {
        $report['imported_lines']++;
        continue;
    }

    $mission = isset($entry['mission']) && is_array($entry['mission']) ? $entry['mission'] : array();
    $stats = isset($entry['stats']) && is_array($entry['stats']) ? $entry['stats'] : array();
    $errors = isset($entry['preference_errors']) ? $entry['preference_errors'] : array();
    $weights = isset($entry['weights']) ? $entry['weights'] : array();
    $status = strval($entry['status']);
    $profile = isset($entry['profile']) ? $entry['profile'] : '';
    $source = isset($entry['source']) ? $entry['source'] : '';
    $key = isset($entry['key']) ? $entry['key'] : '';
    $duration_ms = isset($entry['duration_ms']) && is_numeric($entry['duration_ms'])
        ? max(0, floatval($entry['duration_ms'])) : 0;
    $full_count = selection_v2_import_nonnegative_int($stats, 'full_count');
    $partial_count = selection_v2_import_nonnegative_int($stats, 'partial_count');
    $selected_count = selection_v2_import_nonnegative_int($stats, 'selected_count');
    $error_code = isset($stats['error']) ? $stats['error'] : '';
    $warning_code = isset($stats['warning']) ? $stats['warning'] : '';
    $remote_addr = isset($entry['remote_addr']) ? $entry['remote_addr'] : '';
    $user_agent = isset($entry['user_agent']) ? $entry['user_agent'] : '';
    $event_hash = hash('sha256', $line);
    $created_at = date('Y-m-d H:i:s', $timestamp);
    $stat_date = date('Y-m-d', $timestamp);

    $values = array(
        selection_v2_import_sql_string($conn, $event_hash, 64),
        selection_v2_import_sql_string($conn, $created_at, 19),
        selection_v2_import_sql_string($conn, $status, 24),
        selection_v2_import_sql_string($conn, $profile, 40),
        selection_v2_import_sql_string($conn, $source, 40),
        selection_v2_import_sql_string($conn, $key, 255),
        selection_v2_import_sql_number($mission, 'axes'),
        selection_v2_import_sql_number($mission, 'props_per_axis'),
        selection_v2_import_sql_number($mission, 'weight_mode'),
        selection_v2_import_sql_number($mission, 'total_weight'),
        selection_v2_import_sql_number($mission, 'hover_time'),
        selection_v2_import_sql_number($mission, 'altitude'),
        selection_v2_import_sql_number($mission, 'design_purpose'),
        selection_v2_import_sql_number($mission, 'battery_type'),
        selection_v2_import_sql_number($mission, 'data_select'),
        selection_v2_import_sql_number($mission, 'speed'),
        selection_v2_import_sql_string($conn, selection_v2_import_json($errors), 65535),
        selection_v2_import_sql_string($conn, selection_v2_import_json($weights), 65535),
        strval($full_count), strval($partial_count), strval($selected_count),
        selection_v2_import_sql_string($conn, $error_code, 16),
        selection_v2_import_sql_string($conn, $warning_code, 16),
        strval($duration_ms),
        selection_v2_import_sql_string($conn, selection_v2_log_client_hash($remote_addr, 'ip'), 64),
        selection_v2_import_sql_string($conn, selection_v2_log_client_hash($user_agent, 'user-agent'), 64)
    );
    $insert_sql = 'INSERT IGNORE INTO selection_v2_run_log '
        . '(event_hash,created_at,status,profile,preference_source,mission_key,axes,props_per_axis,'
        . 'weight_mode,total_weight,hover_time,altitude,design_purpose,battery_type,data_select,speed,'
        . 'preference_errors,weights_json,full_count,partial_count,selected_count,error_code,warning_code,'
        . 'duration_ms,ip_hash,user_agent_hash) VALUES (' . implode(',', $values) . ')';
    if (!mysqli_query($conn, $insert_sql)) {
        $failed = true;
        break;
    }
    if (mysqli_affected_rows($conn) <= 0) {
        $report['duplicate_lines']++;
        continue;
    }

    $daily_sql = 'INSERT INTO selection_v2_daily_stats '
        . '(stat_date,status,profile,preference_source,request_count,duration_total_ms,duration_max_ms,'
        . 'full_count_total,partial_count_total,selected_count_total,created_at,updated_at) VALUES ('
        . selection_v2_import_sql_string($conn, $stat_date, 10) . ','
        . selection_v2_import_sql_string($conn, $status, 24) . ','
        . selection_v2_import_sql_string($conn, $profile, 40) . ','
        . selection_v2_import_sql_string($conn, $source, 40) . ',1,'
        . strval($duration_ms) . ',' . strval($duration_ms) . ','
        . strval($full_count) . ',' . strval($partial_count) . ',' . strval($selected_count) . ','
        . 'NOW(),NOW()) ON DUPLICATE KEY UPDATE '
        . 'request_count=request_count+1,'
        . 'duration_total_ms=duration_total_ms+VALUES(duration_total_ms),'
        . 'duration_max_ms=GREATEST(duration_max_ms,VALUES(duration_max_ms)),'
        . 'full_count_total=full_count_total+VALUES(full_count_total),'
        . 'partial_count_total=partial_count_total+VALUES(partial_count_total),'
        . 'selected_count_total=selected_count_total+VALUES(selected_count_total),updated_at=NOW()';
    if (!mysqli_query($conn, $daily_sql)) {
        $failed = true;
        break;
    }
    $report['imported_lines']++;
}

if (!$dry_run) {
    if ($failed) {
        mysqli_query($conn, 'ROLLBACK');
        fwrite(STDERR, "Import failed and was rolled back: " . mysqli_error($conn) . "\n");
        mysqli_close($conn);
        exit(1);
    }
    mysqli_query(
        $conn,
        'DELETE FROM selection_v2_run_log WHERE created_at < DATE_SUB(NOW(), INTERVAL '
        . $detail_days . ' DAY)'
    );
    $cutoff_result = mysqli_query(
        $conn,
        'SELECT id FROM selection_v2_run_log ORDER BY id DESC LIMIT ' . ($detail_limit - 1) . ',1'
    );
    if ($cutoff_result) {
        $cutoff_row = mysqli_fetch_assoc($cutoff_result);
        if ($cutoff_row && isset($cutoff_row['id'])) {
            mysqli_query($conn, 'DELETE FROM selection_v2_run_log WHERE id < ' . intval($cutoff_row['id']));
        }
        mysqli_free_result($cutoff_result);
    }
    mysqli_query(
        $conn,
        'DELETE FROM selection_v2_daily_stats WHERE stat_date < DATE_SUB(CURDATE(), INTERVAL '
        . intval(SELECTION_V2_LOG_DAILY_DAYS) . ' DAY)'
    );
    if (!mysqli_query($conn, 'COMMIT')) {
        fwrite(STDERR, "Could not commit import.\n");
        mysqli_close($conn);
        exit(1);
    }
    mysqli_close($conn);
}

echo json_encode($report) . "\n";

?>
