<?php

if (PHP_SAPI !== "cli") {
    if (function_exists("http_response_code")) {
        http_response_code(403);
    }
    exit("CLI only.\n");
}

$default_config = dirname(__FILE__) . DIRECTORY_SEPARATOR . ".." . DIRECTORY_SEPARATOR
    . "php" . DIRECTORY_SEPARATOR . "config" . DIRECTORY_SEPARATOR . "database.local.php";
$default_sql = dirname(__FILE__) . DIRECTORY_SEPARATOR . ".." . DIRECTORY_SEPARATOR
    . "数据库文件" . DIRECTORY_SEPARATOR . "建表" . DIRECTORY_SEPARATOR
    . "create_ai_access_control_tables.sql";
$config_path = isset($argv[1]) ? $argv[1] : $default_config;
$sql_path = isset($argv[2]) ? $argv[2] : $default_sql;
$check_only = isset($argv[3]) && $argv[3] === "--check-only";

if (!is_readable($sql_path)) {
    fwrite(STDERR, "Schema SQL is not readable.\n");
    exit(1);
}
if (!function_exists("mysqli_connect")) {
    fwrite(STDERR, "The mysqli extension is required.\n");
    exit(1);
}

if ($config_path === "--env") {
    $config = array(
        "host" => getenv("RFLYSIM_DB_HOST"),
        "user" => getenv("RFLYSIM_DB_USER"),
        "password" => getenv("RFLYSIM_DB_PASSWORD"),
        "database" => getenv("RFLYSIM_DB_NAME")
    );
} else {
    if (!is_readable($config_path)) {
        fwrite(STDERR, "Database config is not readable.\n");
        exit(1);
    }
    $config = include $config_path;
}
$required = array("host", "user", "password", "database");
foreach ($required as $key) {
    if (!is_array($config) || !array_key_exists($key, $config)) {
        fwrite(STDERR, "Database config is incomplete.\n");
        exit(1);
    }
}
if (trim(strval($config["host"])) === "" || trim(strval($config["user"])) === ""
    || trim(strval($config["database"])) === "") {
    fwrite(STDERR, "Database config is incomplete.\n");
    exit(1);
}

$conn = @mysqli_connect(
    $config["host"],
    $config["user"],
    $config["password"],
    $config["database"]
);
if (!$conn) {
    fwrite(STDERR, "Database connection failed.\n");
    exit(1);
}
@mysqli_set_charset($conn, "utf8");

if ($check_only) {
    $version_result = mysqli_query($conn, "SELECT VERSION() AS version,DATABASE() AS database_name");
    if (!$version_result) {
        fwrite(STDERR, "Database check failed.\n");
        mysqli_close($conn);
        exit(1);
    }
    $server = mysqli_fetch_assoc($version_result);
    mysqli_free_result($version_result);
    $tables = array();
    $row_counts = array();
    foreach (array("ai_ip_access", "ai_request_log") as $table_name) {
        $table_result = mysqli_query($conn, "SHOW TABLES LIKE '" . $table_name . "'");
        $tables[$table_name] = $table_result && mysqli_num_rows($table_result) > 0;
        if ($table_result) {
            mysqli_free_result($table_result);
        }
        $row_counts[$table_name] = 0;
        if ($tables[$table_name]) {
            $count_result = mysqli_query($conn, "SELECT COUNT(*) AS row_count FROM `" . $table_name . "`");
            if ($count_result) {
                $count_row = mysqli_fetch_assoc($count_result);
                $row_counts[$table_name] = intval($count_row["row_count"]);
                mysqli_free_result($count_result);
            }
        }
    }
    mysqli_close($conn);
    echo json_encode(array(
        "status" => "ok",
        "version" => $server["version"],
        "database" => $server["database_name"],
        "tables" => $tables,
        "row_counts" => $row_counts
    )) . "\n";
    exit(0);
}

$sql = file_get_contents($sql_path);
if ($sql === false || trim($sql) === "") {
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

mysqli_close($conn);
echo "AI access-control tables are ready.\n";

?>
