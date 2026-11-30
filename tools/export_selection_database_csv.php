<?php
// Export the live selection and price tables as one Excel-readable CSV.
if (PHP_SAPI !== 'cli') {
    fwrite(STDERR, "Run this script from the command line.\n");
    exit(1);
}

$tables = array(
    'battery', 'battery_price_prediction', 'esc', 'motor',
    'motor_compatibility_evidence', 'motor_knowledge_coverage',
    'motor_knowledge_link', 'motor_knowledge_source',
    'motor_price_contribution', 'motor_price_observation',
    'motor_price_prediction', 'propeller', 'remodel',
    'remodel_uavprop10k_test', 'selection_component_price', 'tmotorremodel'
);
$output = isset($argv[1]) ? $argv[1] : dirname(__FILE__) . '/../../output/数据库文件/Selection_Database_All_20261110.csv';
$directory = dirname($output);
if (!is_dir($directory)) {
    fwrite(STDERR, "Output directory does not exist: $directory\n");
    exit(1);
}

$db = new mysqli('127.0.0.1', 'root', '', 'bdm258386620_db');
if ($db->connect_error || !$db->set_charset('utf8')) {
    fwrite(STDERR, "Database connection or UTF-8 setup failed.\n");
    exit(1);
}

function write_csv_record($stream, $values) {
    $fields = array();
    foreach ($values as $value) {
        $fields[] = '"' . str_replace('"', '""', strval($value)) . '"';
    }
    return fwrite($stream, implode(',', $fields) . "\r\n") !== false;
}

$columns = array();
$header = array('source_table', 'source_row');
foreach ($tables as $table) {
    $result = $db->query('SHOW COLUMNS FROM `' . $table . '`');
    if (!$result) {
        fwrite(STDERR, "Could not read columns for $table: " . $db->error . "\n");
        exit(1);
    }
    $columns[$table] = array();
    while ($column = $result->fetch_assoc()) {
        $columns[$table][] = $column['Field'];
        $header[] = $table . '.' . $column['Field'];
    }
    $result->free();
}

$temporary = $output . '.partial';
$stream = fopen($temporary, 'wb');
if (!$stream) {
    fwrite(STDERR, "Could not create $temporary\n");
    exit(1);
}
fwrite($stream, "\xEF\xBB\xBF");
write_csv_record($stream, $header);

$total = 0;
foreach ($tables as $table) {
    $result = $db->query('SELECT * FROM `' . $table . '`', MYSQLI_USE_RESULT);
    if (!$result) {
        fclose($stream);
        fwrite(STDERR, "Could not export $table: " . $db->error . "\n");
        exit(1);
    }
    $row_number = 0;
    while ($source = $result->fetch_assoc()) {
        ++$row_number;
        $record = array_fill_keys($header, '');
        $record['source_table'] = $table;
        $record['source_row'] = $row_number;
        foreach ($columns[$table] as $column) {
            $record[$table . '.' . $column] = $source[$column];
        }
        if (!write_csv_record($stream, array_values($record))) {
            $result->free();
            fclose($stream);
            fwrite(STDERR, "CSV write failed at $table row $row_number.\n");
            exit(1);
        }
    }
    $result->free();
    $total += $row_number;
    echo $table . ": " . $row_number . " rows\n";
}

fclose($stream);
$db->close();
if (!rename($temporary, $output)) {
    fwrite(STDERR, "Could not finalize $output\n");
    exit(1);
}
echo "Total: $total rows, " . count($header) . " columns\nOutput: $output\n";
