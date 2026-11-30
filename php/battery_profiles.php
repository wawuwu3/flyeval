<?php

function flyeval_battery_profiles() {
    static $profiles = null;
    if ($profiles !== null) {
        return $profiles;
    }

    $profiles = array(
        'lipo' => array(
            'id' => 0,
            'key' => 'lipo',
            'label' => '普通 LiPo',
            'result_label' => 'LiPo',
            'reference_cell_v' => 4.00,
            'calc_cell_v' => 3.60,
            'nominal_cell_v' => 3.70,
            'full_cell_v' => 4.20,
            'cutoff_cell_v' => 3.50,
            'usable_capacity_ratio' => 0.85,
            'energy_density_whkg' => 182.1,
            'continuous_c' => 25.0,
            'reference_capacity_ah' => 28.0,
            'cell_resistance_mohm' => 0.0
        ),
        'lihv' => array(
            'id' => 1,
            'key' => 'lihv',
            'label' => 'LiHV',
            'result_label' => 'LiHV',
            'reference_cell_v' => 4.00,
            'calc_cell_v' => 3.80,
            'nominal_cell_v' => 3.95,
            'full_cell_v' => 4.45,
            'cutoff_cell_v' => 3.00,
            'usable_capacity_ratio' => 0.85,
            'energy_density_whkg' => 280.0,
            'continuous_c' => 5.0,
            'reference_capacity_ah' => 22.0,
            'cell_resistance_mohm' => 0.0
        ),
        'liion' => array(
            'id' => 2,
            'key' => 'liion',
            'label' => 'Li-ion（三元锂）',
            'result_label' => 'Li-ion',
            'reference_cell_v' => 4.00,
            'calc_cell_v' => 3.60,
            'nominal_cell_v' => 3.60,
            'full_cell_v' => 4.20,
            'cutoff_cell_v' => 2.50,
            'usable_capacity_ratio' => 0.85,
            'energy_density_whkg' => 230.0,
            'continuous_c' => 10.7,
            'reference_capacity_ah' => 4.2,
            'cell_resistance_mohm' => 16.0
        ),
        'lfp' => array(
            'id' => 3,
            'key' => 'lfp',
            'label' => 'LFP',
            'result_label' => 'LFP',
            'reference_cell_v' => 4.00,
            'calc_cell_v' => 3.20,
            'nominal_cell_v' => 3.30,
            'full_cell_v' => 3.60,
            'cutoff_cell_v' => 2.00,
            'usable_capacity_ratio' => 0.85,
            'energy_density_whkg' => 112.9,
            'continuous_c' => 20.0,
            'reference_capacity_ah' => 2.6,
            'cell_resistance_mohm' => 10.0
        )
    );
    return $profiles;
}

function flyeval_normalize_battery_type($value) {
    $id_map = array(0 => 'lipo', 1 => 'lihv', 2 => 'liion', 3 => 'lfp');
    if (is_int($value) || (is_string($value) && preg_match('/^[0-9]+$/', trim($value)))) {
        $id = intval($value);
        return isset($id_map[$id]) ? $id_map[$id] : 'lipo';
    }

    $raw = strtolower(trim(strval($value)));
    if ($raw === '三元锂' || $raw === '锂离子' || $raw === '锂离子电池') {
        return 'liion';
    }
    $key = preg_replace('/[^a-z0-9]+/', '', $raw);
    $aliases = array(
        'lipo' => 'lipo',
        'standardlipo' => 'lipo',
        'lihv' => 'lihv',
        'highvoltagelipo' => 'lihv',
        'liion' => 'liion',
        'lithiumion' => 'liion',
        'nmc' => 'liion',
        'liionnmc' => 'liion',
        'lfp' => 'lfp',
        'lifepo4' => 'lfp'
    );
    return isset($aliases[$key]) ? $aliases[$key] : 'lipo';
}

function flyeval_battery_profile($value) {
    $profiles = flyeval_battery_profiles();
    $key = flyeval_normalize_battery_type($value);
    return $profiles[$key];
}

function flyeval_battery_type_id($value) {
    $profile = flyeval_battery_profile($value);
    return intval($profile['id']);
}

function flyeval_battery_usable_ratio($profile_or_type) {
    $profile = is_array($profile_or_type) ? $profile_or_type : flyeval_battery_profile($profile_or_type);
    $ratio = isset($profile['usable_capacity_ratio']) ? floatval($profile['usable_capacity_ratio']) : 0.85;
    return min(1.0, max(0.01, $ratio));
}

function flyeval_battery_reference_cell_v($profile_or_type) {
    $profile = is_array($profile_or_type) ? $profile_or_type : flyeval_battery_profile($profile_or_type);
    $voltage = isset($profile['reference_cell_v']) ? floatval($profile['reference_cell_v']) : 4.0;
    return $voltage > 0 ? $voltage : 4.0;
}

function flyeval_equivalent_reference_throttle($active_throttle, $active_voltage, $reference_voltage) {
    $active_throttle = max(0.0, floatval($active_throttle));
    $active_voltage = floatval($active_voltage);
    $reference_voltage = floatval($reference_voltage);
    if ($active_voltage <= 0 || $reference_voltage <= 0) {
        return $active_throttle;
    }
    return $active_throttle * $active_voltage / $reference_voltage;
}

function flyeval_reference_current_to_active($reference_current, $active_voltage, $reference_voltage) {
    $reference_current = max(0.0, floatval($reference_current));
    $active_voltage = floatval($active_voltage);
    $reference_voltage = floatval($reference_voltage);
    if ($active_voltage <= 0 || $reference_voltage <= 0) {
        return $reference_current;
    }
    return $reference_current * $reference_voltage / $active_voltage;
}

function flyeval_battery_pack_resistance($profile, $capacity_mah, $series_cells) {
    $capacity_ah = max(0.001, floatval($capacity_mah) / 1000.0);
    $series_cells = max(1.0, floatval($series_cells));
    $ir = floatval($profile['cell_resistance_mohm']);
    if ($ir > 0) {
        $reference = max(0.001, floatval($profile['reference_capacity_ah']));
        return $ir / 1000.0 * $series_cells * $reference / $capacity_ah;
    }
    $c_rate = max(1.0, floatval($profile['continuous_c']));
    return 1.0 / (6.424 + 21.09 * $capacity_ah + 1.226 * $capacity_ah * $c_rate) * $series_cells;
}

function flyeval_voltage_under_load($base_voltage, $cutoff_voltage, $current, $pack_resistance) {
    $voltage = floatval($base_voltage) - max(0.0, floatval($current)) * max(0.0, floatval($pack_resistance));
    return max(floatval($cutoff_voltage), $voltage);
}

?>
