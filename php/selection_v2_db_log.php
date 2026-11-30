<?php

define('SELECTION_V2_LOG_DETAIL_LIMIT', 10000);
define('SELECTION_V2_LOG_DETAIL_DAYS', 30);
define('SELECTION_V2_LOG_DAILY_DAYS', 730);
define('SELECTION_V2_LOG_OK_SAMPLE_RATE', 20);

function selection_v2_log_ignore_error($errno, $errstr) {
    return true;
}

function selection_v2_log_db_ready() {
    if (!function_exists('mysql_query')) {
        return false;
    }

    set_error_handler('selection_v2_log_ignore_error');
    $ready = @mysql_get_server_info();
    if ($ready === false) {
        $sqltool = new sqltool();
        $ready = @mysql_get_server_info();
    }
    restore_error_handler();
    return $ready !== false;
}

function selection_v2_log_sql_string($value, $max_bytes) {
    $value = strval($value);
    if ($max_bytes > 0 && strlen($value) > $max_bytes) {
        $value = substr($value, 0, $max_bytes);
    }
    $escaped = @mysql_real_escape_string($value);
    if ($escaped === false) {
        $escaped = '';
    }
    return "'" . $escaped . "'";
}

function selection_v2_log_sql_number($values, $key) {
    if (!is_array($values) || !isset($values[$key]) || !is_numeric($values[$key])) {
        return 'NULL';
    }
    return strval(floatval($values[$key]));
}

function selection_v2_log_nonnegative_int($values, $key) {
    if (!is_array($values) || !isset($values[$key]) || !is_numeric($values[$key])) {
        return 0;
    }
    return max(0, intval($values[$key]));
}

function selection_v2_log_json($value) {
    $json = json_encode($value);
    return $json === false ? '[]' : $json;
}

function selection_v2_log_hash_salt() {
    $salt = getenv('RFLYSIM_LOG_HASH_SALT');
    if ($salt !== false && trim($salt) !== '') {
        return trim($salt);
    }

    // This deployment-specific fallback keeps raw addresses out of the database.
    return 'd5beea5bfe40f7ab0818b5567df239a46a0229f33246595f3dc6cf982c827df0';
}

function selection_v2_log_client_hash($value, $scope) {
    $value = trim(strval($value));
    if ($value === '') {
        return '';
    }
    return hash_hmac('sha256', $scope . "\n" . $value, selection_v2_log_hash_salt());
}

function selection_v2_log_event_hash($status, $key) {
    $entropy = $status . "\n" . $key . "\n" . microtime(true) . "\n" . uniqid('', true);
    return hash('sha256', $entropy);
}

function selection_v2_log_prune() {
    @mysql_query(
        'DELETE FROM selection_v2_run_log WHERE created_at < DATE_SUB(NOW(), INTERVAL '
        . intval(SELECTION_V2_LOG_DETAIL_DAYS) . ' DAY)'
    );

    $offset = intval(SELECTION_V2_LOG_DETAIL_LIMIT) - 1;
    $cutoff_result = @mysql_query(
        'SELECT id FROM selection_v2_run_log ORDER BY id DESC LIMIT ' . $offset . ',1'
    );
    if ($cutoff_result) {
        $cutoff_row = mysql_fetch_assoc($cutoff_result);
        if ($cutoff_row && isset($cutoff_row['id'])) {
            @mysql_query('DELETE FROM selection_v2_run_log WHERE id < ' . intval($cutoff_row['id']));
        }
        mysql_free_result($cutoff_result);
    }

    @mysql_query(
        'DELETE FROM selection_v2_daily_stats WHERE stat_date < DATE_SUB(CURDATE(), INTERVAL '
        . intval(SELECTION_V2_LOG_DAILY_DAYS) . ' DAY)'
    );
}

function selection_v2_log_event($status, $key, $mission, $preferences, $stats, $duration_ms) {
    if (getenv('RFLYSIM_SELECTION_V2_DISABLE_LOG') === '1') {
        return;
    }
    $sample_weight = 1;
    if ($status === 'ok' && getenv('RFLYSIM_SELECTION_V2_LOG_ALL') !== '1') {
        if (mt_rand(1, SELECTION_V2_LOG_OK_SAMPLE_RATE) !== 1) {
            return;
        }
        $sample_weight = SELECTION_V2_LOG_OK_SAMPLE_RATE;
    }
    if (!selection_v2_log_db_ready()) {
        return;
    }

    $profile = is_array($preferences) && isset($preferences['profile']) ? $preferences['profile'] : '';
    $source = is_array($preferences) && isset($preferences['source']) ? $preferences['source'] : '';
    $errors = is_array($preferences) && isset($preferences['errors']) ? $preferences['errors'] : array();
    $weights = is_array($preferences) && isset($preferences['weights']) ? $preferences['weights'] : array();
    $full_count = selection_v2_log_nonnegative_int($stats, 'full_count');
    $partial_count = selection_v2_log_nonnegative_int($stats, 'partial_count');
    $selected_count = selection_v2_log_nonnegative_int($stats, 'selected_count');
    $error_code = is_array($stats) && isset($stats['error']) ? $stats['error'] : '';
    $warning_code = is_array($stats) && isset($stats['warning']) ? $stats['warning'] : '';
    $duration_ms = is_numeric($duration_ms) ? max(0, floatval($duration_ms)) : 0;
    $remote_addr = isset($_SERVER['REMOTE_ADDR']) ? $_SERVER['REMOTE_ADDR'] : '';
    $user_agent = isset($_SERVER['HTTP_USER_AGENT']) ? $_SERVER['HTTP_USER_AGENT'] : '';
    $event_hash = selection_v2_log_event_hash($status, $key);

    $columns = array(
        'event_hash', 'created_at', 'status', 'profile', 'preference_source', 'mission_key',
        'axes', 'props_per_axis', 'weight_mode', 'total_weight', 'hover_time', 'altitude',
        'design_purpose', 'battery_type', 'data_select', 'speed', 'preference_errors',
        'weights_json', 'full_count', 'partial_count', 'selected_count', 'error_code',
        'warning_code', 'duration_ms', 'ip_hash', 'user_agent_hash'
    );
    $values = array(
        selection_v2_log_sql_string($event_hash, 64),
        'NOW()',
        selection_v2_log_sql_string($status, 24),
        selection_v2_log_sql_string($profile, 40),
        selection_v2_log_sql_string($source, 40),
        selection_v2_log_sql_string($key, 255),
        selection_v2_log_sql_number($mission, 'axes'),
        selection_v2_log_sql_number($mission, 'props_per_axis'),
        selection_v2_log_sql_number($mission, 'weight_mode'),
        selection_v2_log_sql_number($mission, 'total_weight'),
        selection_v2_log_sql_number($mission, 'hover_time'),
        selection_v2_log_sql_number($mission, 'altitude'),
        selection_v2_log_sql_number($mission, 'design_purpose'),
        selection_v2_log_sql_number($mission, 'battery_type'),
        selection_v2_log_sql_number($mission, 'data_select'),
        selection_v2_log_sql_number($mission, 'speed'),
        selection_v2_log_sql_string(selection_v2_log_json($errors), 65535),
        selection_v2_log_sql_string(selection_v2_log_json($weights), 65535),
        strval($full_count),
        strval($partial_count),
        strval($selected_count),
        selection_v2_log_sql_string($error_code, 16),
        selection_v2_log_sql_string($warning_code, 16),
        strval($duration_ms),
        selection_v2_log_sql_string(selection_v2_log_client_hash($remote_addr, 'ip'), 64),
        selection_v2_log_sql_string(selection_v2_log_client_hash($user_agent, 'user-agent'), 64)
    );

    $inserted = @mysql_query(
        'INSERT IGNORE INTO selection_v2_run_log (`' . implode('`,`', $columns) . '`) VALUES ('
        . implode(',', $values) . ')'
    );
    if (!$inserted || mysql_affected_rows() <= 0) {
        return;
    }

    $daily_sql = 'INSERT INTO selection_v2_daily_stats '
        . '(stat_date,status,profile,preference_source,request_count,duration_total_ms,duration_max_ms,'
        . 'full_count_total,partial_count_total,selected_count_total,created_at,updated_at) VALUES ('
        . 'CURDATE(),'
        . selection_v2_log_sql_string($status, 24) . ','
        . selection_v2_log_sql_string($profile, 40) . ','
        . selection_v2_log_sql_string($source, 40) . ',' . strval($sample_weight) . ','
        . strval($duration_ms * $sample_weight) . ',' . strval($duration_ms) . ','
        . strval($full_count * $sample_weight) . ',' . strval($partial_count * $sample_weight) . ',' . strval($selected_count * $sample_weight) . ',NOW(),NOW()) '
        . 'ON DUPLICATE KEY UPDATE '
        . 'request_count=request_count+1,'
        . 'duration_total_ms=duration_total_ms+VALUES(duration_total_ms),'
        . 'duration_max_ms=GREATEST(duration_max_ms,VALUES(duration_max_ms)),'
        . 'full_count_total=full_count_total+VALUES(full_count_total),'
        . 'partial_count_total=partial_count_total+VALUES(partial_count_total),'
        . 'selected_count_total=selected_count_total+VALUES(selected_count_total),'
        . 'updated_at=NOW()';
    @mysql_query($daily_sql);
    // Retention work is independent of a request result. Sampling keeps the
    // table bounded without adding three cleanup queries to every solve.
    if (mt_rand(1, 100) === 1) {
        selection_v2_log_prune();
    }
}

?>
