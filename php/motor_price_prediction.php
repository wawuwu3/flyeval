<?php
// Display-only estimates. Never promote them to verified prices or ranking inputs.
function motor_prediction_key($brand, $model) {
    return strtolower(trim($brand)) . '|' . strtolower(trim(str_replace('*', '', $model)));
}

function motor_prediction_display($candidate) {
    if (!empty($candidate['price_known'])
        || (isset($candidate['MotorPriceStatus']) && $candidate['MotorPriceStatus'] === 'delisted')) {
        return null;
    }
    return isset($candidate['MotorPricePrediction']) ? $candidate['MotorPricePrediction'] : null;
}

function motor_prediction_catalog_estimate($candidate, $num_motors) {
    static $index = null;
    if ($index === null) {
        $path = dirname(__FILE__) . '/../data/selection-catalog-price-predictions.json';
        $data = is_readable($path) ? json_decode(file_get_contents($path), true) : null;
        $index = array();
        if (is_array($data) && isset($data['source_table'])
            && $data['source_table'] === 'remodel_uavprop10k_test'
            && !empty($data['predictions'])) {
            foreach ($data['predictions'] as $record) {
                if (!isset($record['brand'], $record['model'], $record['motor_kv'],
                    $record['max_test_current_a'], $record['unit_price_cny'],
                    $record['reference_lower_cny'], $record['reference_upper_cny'])
                    || floatval($record['unit_price_cny']) <= 0
                    || floatval($record['reference_lower_cny']) <= 0
                    || floatval($record['reference_upper_cny']) < floatval($record['unit_price_cny'])) {
                    continue;
                }
                $record['generated_at'] = isset($data['generated_at']) ? $data['generated_at'] : null;
                $record['model_run'] = isset($data['model_run']) ? $data['model_run'] : null;
                $index[motor_prediction_key($record['brand'], $record['model'])] = $record;
            }
        }
    }
    $key = motor_prediction_key($candidate['MotorBrand'], $candidate['MotorModel']);
    if (!isset($index[$key])) { return null; }
    $record = $index[$key];
    if (!isset($candidate['MotorKV']) || abs(floatval($candidate['MotorKV']) - floatval($record['motor_kv'])) > 0.01
        || !isset($candidate['MaxCurrent']) || floatval($candidate['MaxCurrent']) <= 0
        || floatval($candidate['MaxCurrent']) > floatval($record['max_test_current_a']) + 0.01) {
        return null;
    }
    return array(
        'unit_price_cny' => round(floatval($record['unit_price_cny']), 2),
        'set_price_cny' => round(floatval($record['unit_price_cny']) * $num_motors, 2),
        'reference_lower_cny' => round(floatval($record['reference_lower_cny']), 2),
        'reference_upper_cny' => round(floatval($record['reference_upper_cny']), 2),
        'risk_level' => 'high', 'risk_flags' => $record['risk_flags'],
        'brand_training_rows' => intval($record['brand_training_rows']),
        'model_name' => $record['model_name'], 'model_run' => $record['model_run'],
        'generated_at' => $record['generated_at'],
        'price_kind' => 'predicted', 'is_verified' => false
    );
}

function selection_v2_attach_motor_predictions($candidates, $num_motors) {
    $conditions = array();
    foreach ($candidates as $candidate) {
        if (!empty($candidate['price_known']) || (isset($candidate['MotorPriceStatus']) && $candidate['MotorPriceStatus'] === 'delisted')) {
            continue;
        }
        $brand = mysql_real_escape_string(strtolower(trim($candidate['MotorBrand'])));
        $model = mysql_real_escape_string(strtolower(trim(str_replace('*', '', $candidate['MotorModel']))));
        $conditions[] = "(LOWER(TRIM(p.brand))='$brand' AND LOWER(TRIM(REPLACE(p.model,'*','')))='$model')";
    }
    if (empty($conditions)) { return $candidates; }
    $result = mysql_query("SELECT p.* FROM motor_price_prediction p INNER JOIN motor m ON m.num=p.motor_num "
        . "AND BINARY m.brand=BINARY p.brand AND BINARY m.type=BINARY p.model "
        . "WHERE (m.price_cny IS NULL OR m.price_cny<=0) AND p.predicted_price_cny>0 AND ("
        . implode(' OR ', array_unique($conditions)) . ") ORDER BY p.motor_num ASC");
    if (!$result) { error_log('Motor prediction lookup failed: ' . mysql_error()); return $candidates; }
    $index = array();
    while ($row = mysql_fetch_assoc($result)) {
        $key = motor_prediction_key($row['brand'], $row['model']);
        if (isset($index[$key])) { continue; } // Keep amount, interval and metadata from one record.
        $index[$key] = array(
            'motor_num' => intval($row['motor_num']), 'unit_price_cny' => round(floatval($row['predicted_price_cny']), 2),
            'set_price_cny' => round(floatval($row['predicted_price_cny']) * $num_motors, 2),
            'reference_lower_cny' => round(floatval($row['reference_lower_cny']), 2),
            'reference_upper_cny' => round(floatval($row['reference_upper_cny']), 2),
            'risk_level' => $row['risk_level'], 'risk_flags' => json_decode($row['risk_flags'], true),
            'brand_training_rows' => intval($row['brand_training_rows']), 'model_name' => $row['model_name'],
            'model_run' => $row['model_run'], 'generated_at' => $row['model_generated_at'],
            'price_kind' => 'predicted', 'is_verified' => false
        );
    }
    foreach ($candidates as &$candidate) {
        $key = motor_prediction_key($candidate['MotorBrand'], $candidate['MotorModel']);
        if (isset($index[$key]) && empty($candidate['price_known'])
            && (!isset($candidate['MotorPriceStatus']) || $candidate['MotorPriceStatus'] !== 'delisted')) {
            $candidate['MotorPricePrediction'] = $index[$key];
        } elseif (empty($candidate['price_known'])
            && (!isset($candidate['MotorPriceStatus']) || $candidate['MotorPriceStatus'] !== 'delisted')) {
            $estimate = motor_prediction_catalog_estimate($candidate, $num_motors);
            if ($estimate) { $candidate['MotorPricePrediction'] = $estimate; }
        }
    }
    unset($candidate);
    return $candidates;
}

function motor_prediction_legacy_token($candidate) {
    $prediction = motor_prediction_display($candidate);
    if (!$prediction) { return ''; }
    return 'predicted:' . number_format($prediction['unit_price_cny'], 2, '.', '') . ':' . $prediction['risk_level']
        . ':' . number_format($prediction['reference_lower_cny'], 2, '.', '')
        . ':' . number_format($prediction['reference_upper_cny'], 2, '.', '');
}

function motor_prediction_public_fields($candidate) {
    $prediction = motor_prediction_display($candidate);
    $known = !empty($candidate['price_known']);
    return array(
        'price_kind' => $known ? 'observed' : ($prediction ? 'predicted' : 'unavailable'),
        'display_unit_price_cny' => $known ? round(floatval($candidate['MotorUnitPriceCny']), 2) : ($prediction ? $prediction['unit_price_cny'] : null),
        'display_set_price_cny' => $known ? round(floatval($candidate['MotorTotalPriceCny']), 2) : ($prediction ? $prediction['set_price_cny'] : null),
        'prediction' => $prediction
    );
}
