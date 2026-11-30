<?php
// CLI-only read-only health check; credentials remain in the existing local configuration.
error_reporting(0);
ini_set('display_errors', '0');
if (PHP_SAPI !== 'cli' || !isset($argv[1])) {
    exit(1);
}
require_once $argv[1] . '/php/mysql.class.php';
$db = new sqltool();
$result = mysql_query('SELECT COUNT(*) AS motor_count FROM motor');
if (!$result) {
    exit(2);
}
$row = mysql_fetch_assoc($result);
if (intval($row['motor_count']) < 1) {
    exit(3);
}
echo 'DATABASE_OK motors=' . intval($row['motor_count']) . PHP_EOL;
exit(0);
