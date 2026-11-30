<?php

function selection_component_price_catalog() {
    static $catalog = null;
    if ($catalog !== null) { return $catalog; }
    $catalog = array('esc' => array(), 'propeller' => array());
    $result = mysql_query("SELECT component_kind,model_key,unit_price_cny,price_kind,method,source_url FROM selection_component_price");
    if (!$result) {
        error_log('Component price lookup failed: ' . mysql_error());
        return $catalog;
    }
    while ($row = mysql_fetch_assoc($result)) {
        if (isset($catalog[$row['component_kind']])) {
            $catalog[$row['component_kind']][$row['model_key']] = $row;
        }
    }
    return $catalog;
}

function selection_aircraft_size_factor($frame_mm) {
    if ($frame_mm <= 450) { return 1.35; }
    if ($frame_mm <= 700) { return 1.50; }
    if ($frame_mm <= 1000) { return 1.65; }
    return 1.80;
}

function selection_battery_price_estimate_cny($candidate) {
    $energy_wh = isset($candidate['BatteryEnergyWh']) ? floatval($candidate['BatteryEnergyWh']) : 0.0;
    $mass_kg = isset($candidate['BatteryMassKg']) ? floatval($candidate['BatteryMassKg']) : 0.0;
    if ($energy_wh <= 0 || $mass_kg <= 0) { return null; }
    $density = $energy_wh / $mass_kg;
    $c_rate = isset($candidate['ChoseC']) ? floatval($candidate['ChoseC']) : 25.0;
    $c_rate = max(2.0, min(150.0, $c_rate));
    $lihv = isset($candidate['BatteryType']) && $candidate['BatteryType'] === 'lihv' ? 1 : 0;
    // Coefficients from output/battery-price-estimates-20261106/report.json.
    $log_price = 2.60425 + 0.73976 * log($energy_wh)
        + 0.40045 * log($c_rate / 25.0)
        + 0.47894 * log($density / 123.3) + 0.04266 * $lihv;
    return round(max(5.0, min(10000.0, exp($log_price))), 2);
}

function selection_v2_attach_aircraft_prices($candidates, $num_motors) {
    $catalog = selection_component_price_catalog();
    foreach ($candidates as &$candidate) {
        $motor_prediction = isset($candidate['MotorPricePrediction']) ? $candidate['MotorPricePrediction'] : null;
        $motor_unit = !empty($candidate['price_known']) ? floatval($candidate['MotorUnitPriceCny'])
            : ($motor_prediction ? floatval($motor_prediction['unit_price_cny']) : 0.0);
        $esc = isset($catalog['esc'][$candidate['RecESC']]) ? $catalog['esc'][$candidate['RecESC']] : null;
        $propeller = isset($catalog['propeller'][$candidate['PropModel']]) ? $catalog['propeller'][$candidate['PropModel']] : null;
        $esc_unit = $esc ? floatval($esc['unit_price_cny']) : 0.0;
        $propeller_unit = $propeller ? floatval($propeller['unit_price_cny']) : 0.0;
        $battery_price = selection_battery_price_estimate_cny($candidate);
        $factor = selection_aircraft_size_factor(intval($candidate['Dframe']));
        $complete = $motor_unit > 0 && $esc_unit > 0 && $propeller_unit > 0 && $battery_price > 0;
        $candidate['AircraftPriceEstimateCny'] = $complete
            ? round((($motor_unit + $esc_unit + $propeller_unit) * $num_motors + $battery_price) * $factor, 2) : null;
        $candidate['AircraftPriceBreakdown'] = array(
            'motor_set_cny' => round($motor_unit * $num_motors, 2),
            'esc_set_cny' => round($esc_unit * $num_motors, 2),
            'propeller_set_cny' => round($propeller_unit * $num_motors, 2),
            'battery_cny' => $battery_price,
            'size_factor' => $factor,
            'motor_price_kind' => !empty($candidate['price_known']) ? 'observed' : 'predicted',
            'esc_price_kind' => $esc ? $esc['price_kind'] : 'unavailable',
            'propeller_price_kind' => $propeller ? $propeller['price_kind'] : 'unavailable',
            'battery_price_kind' => $battery_price > 0 ? 'predicted' : 'unavailable',
            'battery_price_method' => $battery_price > 0
                ? 'battery-log-ridge-v1-20261106:synthetic-profile'
                    . (isset($candidate['BatteryType']) && in_array($candidate['BatteryType'], array('liion', 'lfp'), true) ? ':LiPo-proxy' : '')
                : 'unavailable'
        );
    }
    unset($candidate);
    return $candidates;
}

?>
