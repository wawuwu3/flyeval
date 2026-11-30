<?php

if (PHP_SAPI !== 'cli') {
    if (function_exists('http_response_code')) {
        http_response_code(403);
    }
    exit("CLI only.\n");
}

$default_config = dirname(__FILE__) . DIRECTORY_SEPARATOR . '..' . DIRECTORY_SEPARATOR
    . 'php' . DIRECTORY_SEPARATOR . 'config' . DIRECTORY_SEPARATOR . 'database.local.php';
$default_sql = dirname(__FILE__) . DIRECTORY_SEPARATOR . '..' . DIRECTORY_SEPARATOR
    . '数据库文件' . DIRECTORY_SEPARATOR . '建表' . DIRECTORY_SEPARATOR
    . 'create_selection_v2_log_tables.sql';
$config_path = isset($argv[1]) && $argv[1] !== '--check-only' ? $argv[1] : $default_config;
$sql_path = isset($argv[2]) && $argv[2] !== '--check-only' ? $argv[2] : $default_sql;
$check_only = in_array('--check-only', $argv, true);

function selection_v2_schema_load_config($config_path) {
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

function selection_v2_schema_connect($config) {
    $required = array('host', 'user', 'password', 'database');
    foreach ($required as $key) {
        if (!is_array($config) || !array_key_exists($key, $config)) {
            return false;
        }
    }
    if (trim(strval($config['host'])) === '' || trim(strval($config['user'])) === ''
        || trim(strval($config['database'])) === '') {
        return false;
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

function selection_v2_schema_table_info($conn, $table_name) {
    $escaped = mysqli_real_escape_string($conn, $table_name);
    $exists_result = mysqli_query($conn, "SHOW TABLES LIKE '" . $escaped . "'");
    $exists = $exists_result && mysqli_num_rows($exists_result) > 0;
    if ($exists_result) {
        mysqli_free_result($exists_result);
    }
    $info = array('exists' => $exists, 'row_count' => 0);
    if (!$exists) {
        return $info;
    }

    $count_result = mysqli_query($conn, 'SELECT COUNT(*) AS row_count FROM `' . $table_name . '`');
    if ($count_result) {
        $row = mysqli_fetch_assoc($count_result);
        $info['row_count'] = intval($row['row_count']);
        mysqli_free_result($count_result);
    }
    return $info;
}

if (!function_exists('mysqli_connect')) {
    fwrite(STDERR, "The mysqli extension is required.\n");
    exit(1);
}

$config = selection_v2_schema_load_config($config_path);
if ($config === null) {
    fwrite(STDERR, "Database config is not readable or is invalid.\n");
    exit(1);
}
$conn = selection_v2_schema_connect($config);
if (!$conn) {
    fwrite(STDERR, "Database connection failed.\n");
    exit(1);
}

if (!$check_only) {
    if (!is_readable($sql_path)) {
        fwrite(STDERR, "Schema SQL is not readable.\n");
        mysqli_close($conn);
        exit(1);
    }
    $sql = file_get_contents($sql_path);
    if ($sql === false || trim($sql) === '') {
        fwrite(STDERR, "Schema SQL is empty.\n");
        mysqli_close($conn);
        exit(1);
    }
    if (!mysqli_multi_query($conn, $sql)) {
        fwrite(STDERR, "Schema migration failed: " . mysqli_error($conn) . "\n");
        mysqli_close($conn);
        exit(1);
    }
    do {
        $result = mysqli_store_result($conn);
        if ($result) {
            mysqli_free_result($result);
        }
    } while (mysqli_more_results($conn) && mysqli_next_result($conn));
}

$version_result = mysqli_query($conn, 'SELECT VERSION() AS version,DATABASE() AS database_name');
$server = $version_result ? mysqli_fetch_assoc($version_result) : array('version' => '', 'database_name' => '');
if ($version_result) {
    mysqli_free_result($version_result);
}
$tables = array(
    'selection_v2_run_log' => selection_v2_schema_table_info($conn, 'selection_v2_run_log'),
    'selection_v2_daily_stats' => selection_v2_schema_table_info($conn, 'selection_v2_daily_stats')
);
mysqli_close($conn);

echo json_encode(array(
    'status' => 'ok',
    'mode' => $check_only ? 'check' : 'apply',
    'version' => isset($server['version']) ? $server['version'] : '',
    'database' => isset($server['database_name']) ? $server['database_name'] : '',
    'tables' => $tables
)) . "\n";

?>
