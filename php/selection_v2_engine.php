<?php

require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'mysql.class.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'selection_v2_preferences.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'shice_filter.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'selection_v2_db_log.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'battery_profiles.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'selection_component_price.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'aero_profiles.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'motor_price_prediction.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'hover_throttle.php';

function selection_v2_clamp($value, $min_value, $max_value) {
    if ($value < $min_value) {
        return $min_value;
    }
    if ($value > $max_value) {
        return $max_value;
    }
    return $value;
}

function selection_v2_parse_key($key) {
    $input = explode(',', $key);
    if (count($input) < 8) {
        return null;
    }

    $copter = explode(':', $input[0]);
    if (count($copter) < 2) {
        return null;
    }

    $aero_shape = count($input) >= 10 ? $input[9] : '2';
    $aero_custom = count($input) >= 11 ? $input[10] : '';
    $aero_profile = flyeval_aero_profile($aero_shape, $aero_custom);

    return array(
        'axes' => floatval($copter[0]),
        'props_per_axis' => floatval($copter[1]),
        'weight_mode' => intval($input[1]),
        'total_weight' => floatval($input[2]),
        'hover_time' => floatval($input[3]),
        'altitude' => floatval($input[4]),
        'design_purpose' => intval($input[5]),
        'battery_type' => intval($input[6]),
        'data_select' => intval($input[7]),
        'aero_shape' => $aero_profile['shape'],
        'aero_coef' => $aero_profile['coef']
    );
}

// 逆向选型的数据源筛选：把 #selectDatabaType 取值映射为 MotorBrand 过滤条件。
// 0=完整实测数据库(五大实测品牌，默认)；1..5=单个品牌；9=全部数据库(旧版全库，含无完整实测数据的品牌)。
function selection_v2_brand_clause($data_select) {
    $brands = array(
        1 => 'T-MOTOR',
        2 => 'SunnySky',
        3 => 'Xoar',
        4 => 'HobbyWing',
        5 => 'KAIYUE'
    );
    $data_select = intval($data_select);
    if (isset($brands[$data_select])) {
        return "MotorBrand = '" . $brands[$data_select] . "'";
    }
    if ($data_select == 9) {
        return "1=1"; // 全部数据库
    }
    // 默认(0)：完整实测数据库 = 五大实测品牌
    return "MotorBrand IN ('T-MOTOR','SunnySky','Xoar','HobbyWing','KAIYUE')";
}

function selection_v2_target_thrust_ratio($design_purpose) {
    $targets = array(2.10, 1.60, 3.50, 1.90, 2.75, 1.70, 1.90, 2.00, 2.10);
    $design_purpose = intval($design_purpose);
    if (!isset($targets[$design_purpose])) {
        return $targets[0];
    }
    return $targets[$design_purpose];
}

function selection_v2_air_density($altitude) {
    $rho0 = 1.293;
    $temperature = 25 - 6 * $altitude / 1000;
    $base = 288.15 - 0.0065 * $altitude;
    if ($base <= 0) {
        return $rho0;
    }
    $pressure = exp(5.25885 * log($base) - 18.2573) / 1000000;
    return $rho0 * 273 / (273 + $temperature) * $pressure / 0.1013;
}

function selection_v2_corrected_max_thrust($row, $air_density, $calc_voltage, $reference_cell_v) {
    $rho0 = 1.293;
    $kv = floatval($row['MotorKV']);
    $voltage_s = floatval($row['VoltageV']);
    $db_voltage = $voltage_s * ($reference_cell_v > 0 ? $reference_cell_v : 4.0);
    $active_voltage = $calc_voltage > 0 ? $calc_voltage : $db_voltage;
    $max_speed = floatval($row['MaxSpeed']);
    $max_thrust_kg = floatval($row['MaxThrustKg']) / 1000.0;

    if ($kv <= 0 || $db_voltage <= 0 || $active_voltage <= 0 || $max_speed <= 0 || $max_thrust_kg <= 0) {
        return array(0.0, 0.0, 0.0, 0.0);
    }

    $ke = 0.97 / $kv;
    $kn = ($db_voltage - $ke * $max_speed) / $rho0 / $max_speed / $max_speed;
    if ($kn <= 0 || $air_density <= 0) {
        return array($max_thrust_kg, $ke, $kn, $max_speed);
    }

    $disc = $ke * $ke + 4 * $air_density * $kn * $active_voltage;
    if ($disc <= 0) {
        return array($max_thrust_kg, $ke, $kn, $max_speed);
    }

    $nmax1 = (-$ke + sqrt($disc)) / 2 / $air_density / $kn;
    if ($nmax1 <= 0) {
        $nmax1 = $max_speed;
    }

    $true_max = $max_thrust_kg * ($air_density / $rho0) * ($nmax1 / $max_speed) * ($nmax1 / $max_speed);
    return array($true_max, $ke, $kn, $nmax1);
}

function selection_v2_current_single_at_thrust($row, $thrust, $air_density, $active_voltage, $reference_voltage) {
    $rho0 = 1.293;
    $max_current = floatval($row['MaxCurrent']);
    $reference_max_thrust = floatval($row['MaxThrustKg']) / 1000.0;
    $p2 = floatval($row['tKgiAp2']);
    $p1 = floatval($row['tKgiAp1']);
    $p0 = floatval($row['tKgiAp0']);

    if ($thrust <= 0 || $air_density <= 0 || $active_voltage <= 0 || $reference_voltage <= 0 || $reference_max_thrust <= 0) {
        return 0.0;
    }

    // The database polynomial is defined at rho0 and 4.0 V/cell. A target
    // thrust at another density is first mapped to the equivalent reference
    // curve point; battery-side current then scales with Vref / Vactive.
    $reference_thrust = $thrust * $rho0 / $air_density;
    if ($p0 < 0.00001 && $p1 < 0.00001) {
        $ratio = $reference_thrust / $reference_max_thrust;
        $reference_current = $ratio * $ratio * ($max_current - 0.6) + 0.6;
    } else {
        $reference_current = $reference_thrust * $reference_thrust * $p2 + $reference_thrust * $p1 + $p0;
    }

    return flyeval_reference_current_to_active(max(0.0, $reference_current), $active_voltage, $reference_voltage);
}

function selection_v2_hover_current_total($row, $hover_thrust, $air_density, $num_motors, $db_voltage, $calc_voltage) {
    if ($hover_thrust <= 0 || $num_motors <= 0) {
        return array(0.0, 0.0);
    }

    $single = selection_v2_current_single_at_thrust($row, $hover_thrust, $air_density, $calc_voltage, $db_voltage);
    $total = $single * $num_motors + 0.6;
    return array($total, $single);
}

function selection_v2_curve_voltage_key($voltage_s) {
    $value = floatval($voltage_s);
    if (abs($value - round($value)) < 0.000001) {
        return strval(intval(round($value)));
    }
    return rtrim(rtrim(sprintf('%.2f', $value), '0'), '.');
}

function selection_v2_curve_key_from_row($row) {
    return trim($row['MotorBrand']) . '|' . trim($row['MotorModel']) . '|' .
        trim($row['PropModel']) . '|' . selection_v2_curve_voltage_key($row['VoltageV']) . 'S';
}

function selection_v2_curve_lookup_keys() {
    static $loaded = false;
    static $keys = array();
    if ($loaded) {
        return $keys;
    }
    $loaded = true;
    $res = @mysql_query("SELECT curve_key FROM uavprop_curve_lookup");
    if (!$res) {
        return $keys;
    }
    while ($row = mysql_fetch_assoc($res)) {
        $key = trim($row['curve_key']);
        if ($key !== '') {
            $keys[$key] = true;
        }
    }
    return $keys;
}

function selection_v2_curve_point_compare($a, $b) {
    if ($a['thrust_kg'] == $b['thrust_kg']) {
        return 0;
    }
    return $a['thrust_kg'] < $b['thrust_kg'] ? -1 : 1;
}

// 精算候选前一次性批量加载实测曲线，避免逐候选查询拖慢逆向搜索。
function selection_v2_prime_curve_current_cache($rows) {
    if (!isset($GLOBALS['selection_v2_curve_current_cache'])) {
        $GLOBALS['selection_v2_curve_current_cache'] = array();
    }
    $cache =& $GLOBALS['selection_v2_curve_current_cache'];
    $lookup_keys = selection_v2_curve_lookup_keys();
    if (!count($lookup_keys)) {
        return;
    }

    $wanted = array();
    foreach ($rows as $row) {
        $key = selection_v2_curve_key_from_row($row);
        if ($key === '' || !isset($lookup_keys[$key]) || array_key_exists($key, $cache)) {
            continue;
        }
        $wanted[$key] = max(0.0, floatval($row['VoltageV']));
        $cache[$key] = array();
    }
    if (!count($wanted)) {
        return;
    }

    $keys = array_keys($wanted);
    foreach (array_chunk($keys, 100) as $chunk) {
        $quoted = array();
        foreach ($chunk as $key) {
            $quoted[] = "'" . mysql_real_escape_string($key) . "'";
        }
        $sql = "SELECT l.curve_key,p.thrust_g,p.current_a,p.voltage_v,p.rpm_normalized,p.rpm_display,p.throttle_completed " .
            "FROM uavprop_curve_lookup l " .
            "INNER JOIN uavprop_curve_point p ON p.scan_id=l.scan_id " .
            "WHERE l.curve_key IN (" . implode(',', $quoted) . ") ORDER BY l.curve_key,p.point_no";
        $res = @mysql_query($sql);
        if (!$res) {
            continue;
        }
        while ($point = mysql_fetch_assoc($res)) {
            $key = trim($point['curve_key']);
            if (!isset($wanted[$key])) {
                continue;
            }
            $cells = $wanted[$key];
            $voltage = floatval($point['voltage_v']);
            if ($cells > 0 && $voltage > 0 && ($voltage < $cells * 3.3 || $voltage > $cells * 4.5)) {
                continue;
            }
            $thrust = floatval($point['thrust_g']) / 1000.0;
            $current = floatval($point['current_a']);
            $rpm = max(floatval($point['rpm_normalized']), floatval($point['rpm_display']));
            $throttle = floatval($point['throttle_completed']);
            if ($throttle > 1.5) {
                $throttle = $throttle / 100.0;
            }
            if ($thrust <= 0 || $rpm <= 0) {
                continue;
            }
            $cache[$key][] = array('thrust_kg' => $thrust, 'current_a' => $current, 'throttle' => $throttle);
        }
    }

    foreach ($keys as $key) {
        if (isset($cache[$key]) && count($cache[$key]) > 1) {
            usort($cache[$key], 'selection_v2_curve_point_compare');
        }
    }
}

function selection_v2_curve_current_at_thrust($row, $reference_thrust) {
    $key = selection_v2_curve_key_from_row($row);
    if (!isset($GLOBALS['selection_v2_curve_current_cache']) ||
        !array_key_exists($key, $GLOBALS['selection_v2_curve_current_cache'])) {
        selection_v2_prime_curve_current_cache(array($row));
    }
    if (!isset($GLOBALS['selection_v2_curve_current_cache'][$key])) {
        return null;
    }
    $points = array_values(array_filter($GLOBALS['selection_v2_curve_current_cache'][$key], function ($point) {
        return $point['current_a'] > 0;
    }));
    $count = count($points);
    if ($count <= 0) {
        return null;
    }
    if ($count === 1) {
        return $points[0]['current_a'];
    }
    if ($reference_thrust <= $points[0]['thrust_kg']) {
        $upper = 1;
        while ($upper < $count && abs($points[$upper]['thrust_kg'] - $points[0]['thrust_kg']) <= 0.000001) {
            $upper++;
        }
        if ($upper >= $count) {
            return $points[0]['current_a'];
        }
        $span = $points[$upper]['thrust_kg'] - $points[0]['thrust_kg'];
        $ratio = abs($span) > 0.000001 ? ($reference_thrust - $points[0]['thrust_kg']) / $span : 0.0;
        return max(0.0, $points[0]['current_a'] + ($points[$upper]['current_a'] - $points[0]['current_a']) * $ratio);
    }
    if ($reference_thrust >= $points[$count - 1]['thrust_kg']) {
        return $points[$count - 1]['current_a'];
    }
    for ($i = 1; $i < $count; $i++) {
        if ($points[$i]['thrust_kg'] >= $reference_thrust) {
            $lower = $points[$i - 1];
            $upper = $points[$i];
            $span = $upper['thrust_kg'] - $lower['thrust_kg'];
            $ratio = abs($span) > 0.000001 ? ($reference_thrust - $lower['thrust_kg']) / $span : 0.0;
            return max(0.0, $lower['current_a'] + ($upper['current_a'] - $lower['current_a']) * $ratio);
        }
    }
    return $points[$count - 1]['current_a'];
}

function selection_v2_curve_throttle_point_compare($a, $b) {
    if ($a['throttle'] == $b['throttle']) {
        return 0;
    }
    return $a['throttle'] < $b['throttle'] ? -1 : 1;
}

function selection_v2_curve_points_for_row($row) {
    $key = selection_v2_curve_key_from_row($row);
    if (!isset($GLOBALS['selection_v2_curve_current_cache']) ||
        !array_key_exists($key, $GLOBALS['selection_v2_curve_current_cache'])) {
        selection_v2_prime_curve_current_cache(array($row));
    }
    return isset($GLOBALS['selection_v2_curve_current_cache'][$key])
        ? $GLOBALS['selection_v2_curve_current_cache'][$key]
        : array();
}

function selection_v2_formula_thrust_at_throttle($row, $throttle, $air_density, $active_voltage, $reference_cell_v) {
    $throttle = selection_v2_clamp(floatval($throttle), 0.0, 1.0);
    list($true_max_thrust, $ke, $kn, $nmax1) = selection_v2_corrected_max_thrust($row, $air_density, $active_voltage, $reference_cell_v);
    if ($true_max_thrust <= 0 || $throttle <= 0) {
        return 0.0;
    }
    $target_voltage = $active_voltage * $throttle;
    if ($ke > 0 && $kn > 0 && $air_density > 0 && $nmax1 > 0 && $target_voltage > 0) {
        $disc = $ke * $ke + 4.0 * $air_density * $kn * $target_voltage;
        if ($disc > 0) {
            $n = (-$ke + sqrt($disc)) / 2.0 / $air_density / $kn;
            if ($n > 0) {
                return max(0.0, min($true_max_thrust, $true_max_thrust * ($n / $nmax1) * ($n / $nmax1)));
            }
        }
    }
    return max(0.0, $true_max_thrust * $throttle * $throttle);
}

function selection_v2_propulsion_point_at_throttle($row, $throttle, $air_density, $active_voltage, $reference_cell_v) {
    $reference_voltage = max(0.0, floatval($row['VoltageV']) * floatval($reference_cell_v));
    $formula_thrust = selection_v2_formula_thrust_at_throttle($row, $throttle, $air_density, $active_voltage, $reference_cell_v);
    $formula_current = selection_v2_current_single_at_thrust($row, $formula_thrust, $air_density, $active_voltage, $reference_voltage);
    $points = selection_v2_curve_points_for_row($row);
    $valid = array();
    foreach ($points as $point) {
        if (floatval($point['throttle']) > 0 && floatval($point['thrust_kg']) > 0 && floatval($point['current_a']) > 0) {
            $valid[] = $point;
        }
    }
    if (!count($valid) || $reference_voltage <= 0 || $active_voltage <= 0) {
        return array('thrust_kg' => $formula_thrust, 'current_a' => $formula_current, 'source' => 'formula');
    }

    usort($valid, 'selection_v2_curve_throttle_point_compare');
    $reference_throttle = flyeval_equivalent_reference_throttle($throttle, $active_voltage, $reference_voltage);
    $count = count($valid);
    if ($reference_throttle < $valid[0]['throttle'] - 0.000001 ||
        $reference_throttle > $valid[$count - 1]['throttle'] + 0.000001) {
        return array('thrust_kg' => $formula_thrust, 'current_a' => $formula_current, 'source' => 'formula');
    }

    $point = $valid[$count - 1];
    if ($reference_throttle <= $valid[0]['throttle']) {
        $point = $valid[0];
    } else {
        for ($i = 1; $i < $count; $i++) {
            if ($valid[$i]['throttle'] >= $reference_throttle) {
                $lower = $valid[$i - 1];
                $upper = $valid[$i];
                $span = $upper['throttle'] - $lower['throttle'];
                $ratio = abs($span) > 0.000001 ? ($reference_throttle - $lower['throttle']) / $span : 0.0;
                $point = array(
                    'thrust_kg' => $lower['thrust_kg'] + ($upper['thrust_kg'] - $lower['thrust_kg']) * $ratio,
                    'current_a' => $lower['current_a'] + ($upper['current_a'] - $lower['current_a']) * $ratio,
                    'throttle' => $reference_throttle
                );
                break;
            }
        }
    }

    $density_ratio = $air_density > 0 ? $air_density / 1.293 : 1.0;
    $thrust = max(0.0, floatval($point['thrust_kg']) * $density_ratio);
    list($true_max_thrust) = selection_v2_corrected_max_thrust($row, $air_density, $active_voltage, $reference_cell_v);
    if ($true_max_thrust > 0) {
        $thrust = min($thrust, $true_max_thrust);
    }
    $current = flyeval_reference_current_to_active($point['current_a'], $active_voltage, $reference_voltage);
    return array('thrust_kg' => $thrust, 'current_a' => max(0.0, $current), 'source' => 'curve');
}

function selection_v2_operating_point_at_throttle($row, $throttle, $air_density, $base_voltage, $cutoff_voltage, $pack_resistance, $reference_cell_v, $num_motors, $aux_current) {
    $active_voltage = max(floatval($cutoff_voltage), floatval($base_voltage));
    $point = array('thrust_kg' => 0.0, 'current_a' => 0.0, 'source' => 'formula');
    $total_current = max(0.0, floatval($aux_current));
    for ($i = 0; $i < 12; $i++) {
        $point = selection_v2_propulsion_point_at_throttle($row, $throttle, $air_density, $active_voltage, $reference_cell_v);
        $total_current = $point['current_a'] * max(1, intval($num_motors)) + max(0.0, floatval($aux_current));
        $next_voltage = flyeval_voltage_under_load($base_voltage, $cutoff_voltage, $total_current, $pack_resistance);
        if (abs($next_voltage - $active_voltage) < 0.001) {
            $active_voltage = $next_voltage;
            break;
        }
        $active_voltage = ($active_voltage + $next_voltage) / 2.0;
    }
    $point = selection_v2_propulsion_point_at_throttle($row, $throttle, $air_density, $active_voltage, $reference_cell_v);
    $total_current = $point['current_a'] * max(1, intval($num_motors)) + max(0.0, floatval($aux_current));
    return array(
        'thrust_kg' => $point['thrust_kg'],
        'current_a' => $point['current_a'],
        'total_current_a' => $total_current,
        'voltage_v' => $active_voltage,
        'source' => $point['source']
    );
}

function selection_v2_round_mah($mah) {
    if ($mah < 0) {
        return 0;
    }
    if ($mah < 10000) {
        return round($mah / 100, 0) * 100;
    }
    return round($mah / 1000, 0) * 1000;
}

function selection_v2_target_score($actual, $target) {
    if ($target <= 0) {
        return 1.0;
    }
    $ratio = $actual / $target;
    if ($ratio < 1.0) {
        return selection_v2_clamp($ratio * $ratio, 0.0, 1.0);
    }
    if ($ratio <= 1.3) {
        return 1.0;
    }
    return exp(-0.35 * ($ratio - 1.3));
}

function selection_v2_payload_score($actual, $target) {
    if ($target <= 0) {
        return 1.0;
    }
    return selection_v2_clamp($actual / $target, 0.0, 1.0);
}

function selection_v2_efficiency_score($efficiency) {
    return selection_v2_clamp($efficiency / 12.0, 0.0, 1.0);
}

function selection_v2_current_margin_score($usage) {
    if ($usage <= 0) {
        return 0.0;
    }
    if ($usage <= 0.5) {
        return 1.0;
    }
    if ($usage < 0.8) {
        return selection_v2_clamp(($usage - 0.8) / -0.3, 0.0, 1.0);
    }
    return 0.0;
}

function selection_v2_thrust_margin_score($ratio, $target_ratio) {
    if ($ratio <= 0) {
        return 0.0;
    }
    $target_ratio = max(1.2, floatval($target_ratio));
    if ($ratio < $target_ratio) {
        return selection_v2_clamp($ratio / $target_ratio, 0.0, 1.0);
    }
    if ($ratio <= $target_ratio * 1.25) {
        return 1.0;
    }
    return max(0.55, exp(-0.35 * ($ratio / $target_ratio - 1.25)));
}

function selection_v2_lightweight_score($total_weight, $frame_mm) {
    return 0.5 / (1.0 + $total_weight / 5.0) + 0.5 / (1.0 + $frame_mm / 600.0);
}

function selection_v2_voltage_score($voltage_s) {
    return selection_v2_clamp(1.0 - max(0, $voltage_s - 6) / 20.0, 0.0, 1.0);
}

function selection_v2_recommended_frame_mm($axes, $prop_size) {
    if ($axes <= 0 || $prop_size <= 0) {
        return 0;
    }
    $theta = 2 * 3.1415926 / $axes;
    $rmax = $prop_size * 1.133 * 0.0254 * 1000 / 2;
    $dframe = (1 + 1 / sin($theta / 2)) * $rmax * 2 - $prop_size * 0.0254 * 1000;
    if ($dframe > 1000) {
        $dframe = round($dframe / 100 + 0.499, 0) * 100;
    } else {
        $dframe = round($dframe / 10 + 0.4999, 0) * 10;
    }
    return intval($dframe);
}

function selection_v2_priority_config($preferences, $key, $default_value) {
    if (isset($preferences['mission_priority']) && isset($preferences['mission_priority'][$key])) {
        return $preferences['mission_priority'][$key];
    }
    return $default_value;
}

function selection_v2_endurance_tier($actual, $target, $preferences) {
    if ($target <= 0) {
        return array(0, 1.0);
    }
    $ratio = max(0.0, $actual / $target);
    $full_ratio = selection_v2_clamp(floatval(selection_v2_priority_config($preferences, 'endurance_full_ratio', 0.98)), 0.0, 1.0);
    $near_ratio = selection_v2_clamp(floatval(selection_v2_priority_config($preferences, 'endurance_near_ratio', 0.90)), 0.0, $full_ratio);
    if ($ratio >= $full_ratio) {
        return array(0, $ratio);
    }
    if ($ratio >= $near_ratio) {
        return array(1, $ratio);
    }
    return array(2, $ratio);
}

function selection_v2_max_speed_score($actual, $preferences) {
    $scale = floatval(selection_v2_priority_config($preferences, 'max_speed_score_scale_mps', 10.0));
    if ($scale <= 0) {
        $scale = 10.0;
    }
    $actual = max(0.0, floatval($actual));
    return selection_v2_clamp($actual / ($actual + $scale), 0.0, 1.0);
}

function selection_v2_compare_candidates($a, $b) {
    $a_priority = isset($a['priority_rank']) ? intval($a['priority_rank']) : 99;
    $b_priority = isset($b['priority_rank']) ? intval($b['priority_rank']) : 99;
    if ($a_priority != $b_priority) {
        return $a_priority < $b_priority ? -1 : 1;
    }

    if ($a_priority != 0) {
        $a_endurance = isset($a['endurance_ratio']) ? floatval($a['endurance_ratio']) : 0.0;
        $b_endurance = isset($b['endurance_ratio']) ? floatval($b['endurance_ratio']) : 0.0;
        if (abs($a_endurance - $b_endurance) > 0.000001) {
            return $a_endurance > $b_endurance ? -1 : 1;
        }
    }

    if (abs(floatval($a['score']) - floatval($b['score'])) > 0.000001) {
        return $a['score'] > $b['score'] ? -1 : 1;
    }

    $a_coarse_rank = isset($a['metrics']['coarse_rank']) ? intval($a['metrics']['coarse_rank']) : PHP_INT_MAX;
    $b_coarse_rank = isset($b['metrics']['coarse_rank']) ? intval($b['metrics']['coarse_rank']) : PHP_INT_MAX;
    if ($a_coarse_rank != $b_coarse_rank) {
        return $a_coarse_rank < $b_coarse_rank ? -1 : 1;
    }

    return strcmp(strval($a['uid']), strval($b['uid']));
}

// Price is the primary objective only after mission feasibility is established.
function selection_v2_min_price_candidates($candidates, $top_k) {
    $eligible = array();
    foreach ($candidates as $candidate) {
        if (!empty($candidate['full_match']) && !empty($candidate['AircraftPriceEstimateCny'])
            && (!isset($candidate['MotorPriceStatus']) || $candidate['MotorPriceStatus'] !== 'delisted')) {
            // full_match applies the same endurance tolerance and physical constraints
            // used by the balanced/endurance profiles; do not tighten them here.
            $eligible[] = $candidate;
        }
    }
    usort($eligible, 'selection_v2_compare_motor_price');
    return array_slice($eligible, 0, $top_k);
}

function selection_v2_compare_motor_price($a, $b) {
    $a_price = floatval($a['AircraftPriceEstimateCny']);
    $b_price = floatval($b['AircraftPriceEstimateCny']);
    if (abs($a_price - $b_price) > 0.000001) {
        return $a_price < $b_price ? -1 : 1;
    }
    return selection_v2_compare_candidates($a, $b);
}

function selection_v2_motor_family($brand, $model) {
    $family = preg_replace('/\s*KV\s*\d+.*$/i', '', $model);
    $family = trim($brand . ' ' . $family);
    if ($family === trim($brand)) {
        $parts = preg_split('/\s+/', trim($model));
        $family = trim($brand . ' ' . (isset($parts[0]) ? $parts[0] : $model));
    }
    return $family;
}

function selection_v2_format_number($value, $digits) {
    $rounded = round($value, $digits);
    if ($digits <= 0) {
        return strval(intval($rounded));
    }
    $text = sprintf('%.' . $digits . 'f', $rounded);
    $text = rtrim(rtrim($text, '0'), '.');
    return $text;
}

function selection_v2_sql_number($value) {
    return sprintf('%.10F', floatval($value));
}

function selection_v2_sql_clamp01($expression) {
    return "GREATEST(0.0, LEAST(1.0, ($expression)))";
}

function selection_v2_sql_target_score($actual_expression, $target) {
    $target_sql = selection_v2_sql_number(max(0.000001, $target));
    $ratio = "(($actual_expression) / $target_sql)";
    return "CASE WHEN ($ratio) < 1.0 THEN " . selection_v2_sql_clamp01("POW($ratio, 2)")
        . " WHEN ($ratio) <= 1.3 THEN 1.0 ELSE EXP(-0.35 * (($ratio) - 1.3)) END";
}

function selection_v2_sql_payload_score($actual_expression, $target) {
    $target_sql = selection_v2_sql_number(max(0.000001, $target));
    return selection_v2_sql_clamp01("($actual_expression) / $target_sql");
}

function selection_v2_motor_price_status($unit_price, $status = '') {
    if (in_array(strtolower(trim($status)), array('delisted', 'discontinued', 'withdrawn'), true)) {
        return 'delisted';
    }
    return is_numeric($unit_price) && is_finite(floatval($unit_price)) && floatval($unit_price) > 0
        ? 'available' : 'no_price';
}

function selection_v2_requires_motor_price($preferences) {
    return false; // Full aircraft cost is calculated after component and motor predictions are attached.
}

function selection_v2_cost_effectiveness_score($scores, $total_motor_price_cny, $actual_total_weight) {
    if ($total_motor_price_cny <= 0) {
        return 0.0;
    }

    $performance = 0.30 * $scores['thrust_margin']
        + 0.25 * $scores['efficiency']
        + 0.20 * $scores['current_margin']
        + 0.15 * $scores['endurance']
        + 0.10 * $scores['payload'];
    $reference_cost = max(150.0, 180.0 * max(0.1, $actual_total_weight));
    $affordability = selection_v2_clamp($reference_cost / $total_motor_price_cny, 0.0, 1.0);
    return selection_v2_clamp(0.65 * $performance + 0.35 * $affordability, 0.0, 1.0);
}

function selection_v2_reprice_candidates($candidates, $preferences) {
    $weights = isset($preferences['weights']) ? $preferences['weights'] : array();
    $total_weight = 0.0;
    foreach ($weights as $weight) { $total_weight += max(0.0, floatval($weight)); }
    $cost_weight = isset($weights['cost_effectiveness']) ? floatval($weights['cost_effectiveness']) : 0.0;
    if ($total_weight <= 0 || $cost_weight <= 0) { return $candidates; }
    foreach ($candidates as &$candidate) {
        $scores = $candidate['metrics']['scores'];
        $old_score = isset($scores['cost_effectiveness']) ? floatval($scores['cost_effectiveness']) : 0.0;
        $new_score = selection_v2_cost_effectiveness_score(
            $scores, floatval($candidate['AircraftPriceEstimateCny']), floatval($candidate['TotWei']));
        $delta = ($new_score - $old_score) * $cost_weight / $total_weight;
        $candidate['score'] += $delta;
        $candidate['metrics']['quality_score'] += $delta;
        $candidate['metrics']['scores']['cost_effectiveness'] = $new_score;
    }
    unset($candidate);
    return $candidates;
}

function selection_v2_candidate_sql($database_name, $brand_clause, $shice_clause, $air_density, $reference_cell_v, $calc_cell_v, $full_cell_v, $req_max_thrust, $tru_hover_thrust, $hv_thr, $num_motors, $weight_mode, $limit, $mission, $preferences, $battery_profile, $arm_weight_sign, $include_price) {
    $rho0 = 1.293;
    $density_sql = selection_v2_sql_number($air_density);
    $reference_cell_sql = selection_v2_sql_number($reference_cell_v);
    $calc_cell_sql = selection_v2_sql_number($calc_cell_v);
    $full_cell_sql = selection_v2_sql_number($full_cell_v);
    $hover_thrust_sql = selection_v2_sql_number($tru_hover_thrust);
    $hv_thr_sql = selection_v2_sql_number($hv_thr);
    $num_motors_sql = max(1, intval($num_motors));
    $coaxial_eff_sql = $mission['props_per_axis'] == 1 ? '1.0' : '0.8';
    $valid = "($brand_clause)"
        . " and MaxCurrent > 0"
        . " and MaxSpeed > 0"
        . " and MaxThrustKg > 0"
        . " and MassMotPropESC > 0"
        . " and MotorKV > 0"
        . " and VoltageV > 0"
        . $shice_clause;
    $voltage_scale = "$full_cell_sql / $reference_cell_sql";
    $coarse_thrust = "MaxThrustKg / 1000.0 * ($density_sql / $rho0) * POW($voltage_scale, 2)";
    if (intval($weight_mode) === 0 && intval($limit) > 0 && $req_max_thrust > 0) {
        $coarse_calc_thrust = "($coarse_thrust) * POW($calc_cell_sql / $full_cell_sql, 2)";
        $valid .= " and (($coarse_thrust) * truCoef) >= " . selection_v2_sql_number($req_max_thrust * 0.8)
            . " and (($coarse_thrust) * truCoef) <= " . selection_v2_sql_number($req_max_thrust * 3.2)
            . " and (($coarse_calc_thrust) * truCoef) >= " . selection_v2_sql_number($tru_hover_thrust * 0.9)
            . " and (0.84 * " . selection_v2_sql_number($mission['total_weight'])
            . " - MassMotPropESC * $num_motors_sql * " . selection_v2_sql_number($arm_weight_sign) . ") > 0";
    }

    $candidate_hover_thrust = intval($weight_mode) === 0
        ? "($hover_thrust_sql / GREATEST(truCoef, 0.000001))"
        : "_coarse_max_thrust * $hv_thr_sql";
    $reference_hover_thrust = "($candidate_hover_thrust) * $rho0 / $density_sql";
    $reference_hover_current = "CASE WHEN tKgiAp0 < 0.00001 AND tKgiAp1 < 0.00001 "
        . "THEN POW(($reference_hover_thrust) / (MaxThrustKg / 1000.0), 2) * (MaxCurrent - 0.6) + 0.6 "
        . "ELSE POW(($reference_hover_thrust), 2) * tKgiAp2 + ($reference_hover_thrust) * tKgiAp1 + tKgiAp0 END";
    $active_hover_current = "GREATEST(0, ($reference_hover_current)) * $reference_cell_sql / $calc_cell_sql";
    $reference_full_thrust = "_coarse_max_thrust * $rho0 / $density_sql";
    $reference_full_current = "CASE WHEN tKgiAp0 < 0.00001 AND tKgiAp1 < 0.00001 "
        . "THEN POW(($reference_full_thrust) / (MaxThrustKg / 1000.0), 2) * (MaxCurrent - 0.6) + 0.6 "
        . "ELSE POW(($reference_full_thrust), 2) * tKgiAp2 + ($reference_full_thrust) * tKgiAp1 + tKgiAp0 END";
    $active_full_current = "GREATEST(0, ($reference_full_current)) * $reference_cell_sql / $full_cell_sql";
    $hover_efficiency = "($candidate_hover_thrust) * $num_motors_sql * truCoef * $coaxial_eff_sql * 1000.0 "
        . "/ ((_coarse_hover_current * $num_motors_sql + 0.6) * (VoltageV * $calc_cell_sql))";
    $current_usage = "_coarse_hover_current / MaxCurrent";
    $current_margin = "CASE WHEN ($current_usage) <= 0 THEN 0 "
        . "WHEN ($current_usage) <= 0.5 THEN 1 "
        . "WHEN ($current_usage) < 0.8 THEN (0.8 - ($current_usage)) / 0.3 ELSE 0 END";

    if ($req_max_thrust > 0) {
        $target_factor = 1.0;
        if (intval($weight_mode) === 1) {
            $target_factor = 3.5;
        } else if (intval($weight_mode) === 2) {
            $target_factor = 2.1;
        }
        $target = selection_v2_sql_number($req_max_thrust * $target_factor);
        $effective_coarse_thrust = "(_coarse_max_thrust * truCoef)";
        $thrust_order = "CASE WHEN $effective_coarse_thrust < $target "
            . "THEN 4.0 * ($target - $effective_coarse_thrust) / $target "
            . "ELSE 0.15 * ($effective_coarse_thrust - $target) / $target END";
    } else {
        $thrust_order = "-0.35 * _coarse_max_thrust";
    }

    $order = "$thrust_order"
        . " + VoltageV / 12.0"
        . " - 0.055 * MaxThrustEff * truCoef"
        . " + 1.3 * MassMotPropESC"
        . " - PropDiaInch / 50.0"
        . " - 1.5 * LEAST(1.0, ($hover_efficiency) / 12.0)"
        . " - 0.6 * ($current_margin)";

    $weights = isset($preferences['weights']) ? $preferences['weights'] : array();
    $frame_factor = selection_v2_sql_number(25.4 * (1.133 * (1 + 1 / sin(pi() / $mission['axes'])) - 1));
    if (intval($weight_mode) === 0) {
        $weight_value = max(0.000001, floatval($mission['total_weight']));
        $weight_sql = selection_v2_sql_number($weight_value);
        $hover_time_sql = selection_v2_sql_number(max(0.0, floatval($mission['hover_time'])));
        $usable_sql = selection_v2_sql_number(flyeval_battery_usable_ratio($battery_profile));
        $nominal_cell_sql = selection_v2_sql_number(floatval($battery_profile['nominal_cell_v']));
        $power_density_sql = selection_v2_sql_number(floatval($battery_profile['energy_density_whkg']));
        $continuous_c_sql = selection_v2_sql_number(max(0.1, floatval($battery_profile['continuous_c'])));
        $power_mass = "MassMotPropESC * $num_motors_sql * " . selection_v2_sql_number($arm_weight_sign);
        $hover_current_total = "(_coarse_hover_current * $num_motors_sql + 0.6)";
        $min_mah = "$hover_time_sql / 60.0 * ($hover_current_total) * 1000.0 / $usable_sql";
        $free_load_before_battery = "0.84 * $weight_sql - ($power_mass)";
        $max_mah = "($free_load_before_battery) * $power_density_sql / (VoltageV * $nominal_cell_sql) * 1000.0";
        $free_load = "($free_load_before_battery) - ($min_mah) / 1000.0 * (VoltageV * $nominal_cell_sql) / $power_density_sql";
        $payload_score = selection_v2_sql_payload_score($free_load, $weight_value * 0.20);
        $efficiency_score = selection_v2_sql_clamp01("($hover_efficiency) / 12.0");
        $thrust_ratio = "_coarse_max_thrust * $num_motors_sql * truCoef * $coaxial_eff_sql / $weight_sql";
        $target_thrust_ratio = selection_v2_target_thrust_ratio($mission['design_purpose']);
        $target_thrust_ratio_sql = selection_v2_sql_number($target_thrust_ratio);
        $target_thrust_plateau_sql = selection_v2_sql_number($target_thrust_ratio * 1.25);
        $thrust_score = "CASE WHEN ($thrust_ratio) < $target_thrust_ratio_sql THEN " . selection_v2_sql_clamp01("($thrust_ratio) / $target_thrust_ratio_sql")
            . " WHEN ($thrust_ratio) <= $target_thrust_plateau_sql THEN 1.0"
            . " ELSE GREATEST(0.55, EXP(-0.35 * (($thrust_ratio) / $target_thrust_ratio_sql - 1.25))) END";
        $lightweight_score = "0.5 / (1.0 + $weight_sql / 5.0) + 0.5 / (1.0 + PropDiaInch * $frame_factor / 600.0)";
        $agility_proxy = "(1.0 - 1.0 / GREATEST(1.0, ($thrust_ratio))) / (1.0 + PropDiaInch * $frame_factor / 1200.0)";
        $voltage_score = selection_v2_sql_clamp01("1.0 - GREATEST(0, VoltageV - 6) / 20.0");
        $cost_performance_score = "0.30 * ($thrust_score) + 0.25 * ($efficiency_score) "
            . "+ 0.20 * ($current_margin) + 0.15 * 1.0 + 0.10 * ($payload_score)";
        $reference_motor_cost_sql = selection_v2_sql_number(max(150.0, 180.0 * $weight_value));
        $motor_total_cost_sql = "MotorUnitPriceCny * $num_motors_sql";
        $cost_effectiveness_score = "CASE WHEN MotorUnitPriceCny IS NOT NULL AND MotorUnitPriceCny > 0 "
            . "THEN LEAST(1.0, 0.65 * ($cost_performance_score) "
            . "+ 0.35 * LEAST(1.0, $reference_motor_cost_sql / ($motor_total_cost_sql))) ELSE 0.0 END";
        $full_current_total = "0.5 + GREATEST(_coarse_hover_current, _coarse_full_current) * $num_motors_sql";
        $battery_c_ratio = "($full_current_total) / (($min_mah) / 1000.0) / $continuous_c_sql";
        $battery_c_penalty = "CASE WHEN ($battery_c_ratio) > 1.0 "
            . "THEN LEAST(0.45, 0.20 + (($battery_c_ratio) - 1.0) * 0.20) ELSE 0.0 END";
        $coarse_calc_thrust = "_coarse_max_thrust * POW($calc_cell_sql / $full_cell_sql, 2)";
        $full_match = "(_coarse_max_thrust * truCoef) >= " . selection_v2_sql_number($req_max_thrust)
            . " AND (($coarse_calc_thrust) * truCoef) >= $hover_thrust_sql"
            . " AND ($current_usage) <= " . selection_v2_sql_number($preferences['hard_constraints']['current_usage_max'])
            . " AND ($min_mah) <= ($max_mah) * 1.05"
            . " AND ($thrust_ratio) >= " . selection_v2_sql_number($preferences['hard_constraints']['thrust_ratio_min'])
            . " AND ($battery_c_ratio) <= 1.0";
        $constraint_penalty = "CASE WHEN ($full_match) THEN 0.0 ELSE 0.35"
            . " + CASE WHEN (_coarse_max_thrust * truCoef) < " . selection_v2_sql_number($req_max_thrust) . " THEN 0.30 ELSE 0.0 END"
            . " + CASE WHEN ($current_usage) > " . selection_v2_sql_number($preferences['hard_constraints']['current_usage_max']) . " THEN 0.20 ELSE 0.0 END"
            . " + CASE WHEN ($battery_c_ratio) > 1.0 THEN 0.20 ELSE 0.0 END END";
        $score_terms = array(
            selection_v2_sql_number(isset($weights['endurance']) ? $weights['endurance'] : 0) . " * (0.4 + 0.2 * ($efficiency_score))",
            selection_v2_sql_number(isset($weights['payload']) ? $weights['payload'] : 0) . " * ($payload_score)",
            selection_v2_sql_number(isset($weights['efficiency']) ? $weights['efficiency'] : 0) . " * ($efficiency_score)",
            selection_v2_sql_number(isset($weights['current_margin']) ? $weights['current_margin'] : 0) . " * ($current_margin)",
            selection_v2_sql_number(isset($weights['thrust_margin']) ? $weights['thrust_margin'] : 0) . " * ($thrust_score)",
            selection_v2_sql_number(isset($weights['lightweight']) ? $weights['lightweight'] : 0) . " * ($lightweight_score)",
            selection_v2_sql_number(isset($weights['agility']) ? $weights['agility'] : 0) . " * ($agility_proxy)",
            selection_v2_sql_number(isset($weights['voltage_conservative']) ? $weights['voltage_conservative'] : 0) . " * ($voltage_score)",
            selection_v2_sql_number(isset($weights['cost_effectiveness']) ? $weights['cost_effectiveness'] : 0) . " * ($cost_effectiveness_score)"
        );
        $coarse_score = implode(' + ', $score_terms) . " - ($battery_c_penalty) - ($constraint_penalty)";
        $order = "-($coarse_score) + 0.0001 * ($order)";
    } else {
        // Rank a bounded set before the detailed battery, hover throttle, and speed calculation.
        $estimated_weight = "($candidate_hover_thrust) * $num_motors_sql * truCoef * $coaxial_eff_sql";
        $frame_mm = "(PropDiaInch * $frame_factor)";
        $mass_size_weight = selection_v2_sql_number(isset($weights['lightweight']) ? $weights['lightweight'] : 0);
        $agility_weight = selection_v2_sql_number(isset($weights['agility']) ? $weights['agility'] : 0);
        $order .= " - 4.0 * $mass_size_weight * (0.5 / (1.0 + ($estimated_weight) / 5.0) + 0.5 / (1.0 + $frame_mm / 600.0))"
            . " - 4.0 * $agility_weight / (1.0 + $frame_mm / 1200.0)";
    }

    $cost_effectiveness_weight = isset($preferences['weights']['cost_effectiveness'])
        ? floatval($preferences['weights']['cost_effectiveness']) : 0.0;
    $price_join = '';
    $price_select = ", NULL as MotorUnitPriceCny, NULL as MotorPriceSourceName, NULL as MotorPriceSourceUrl, 'no_price' as MotorPriceStatus ";
    $requires_price = selection_v2_requires_motor_price($preferences);
    if ($requires_price || $include_price) {
        $verified_quote = "price_match_status in ('verified_catalog', 'verified_manual', 'model_kv_ignored') and price_cny > 0";
        $price_join = "left join (select LOWER(TRIM(brand)) as price_brand, "
            . "LOWER(TRIM(REPLACE(`type`, '*', ''))) as price_model, MAX(CASE WHEN $verified_quote THEN price_cny END) as MotorUnitPriceCny, "
            . "MAX(CASE WHEN $verified_quote THEN price_source_name END) as MotorPriceSourceName, MAX(CASE WHEN $verified_quote THEN price_source_url END) as MotorPriceSourceUrl, "
            . "MAX(CASE WHEN price_match_status in ('delisted', 'discontinued', 'withdrawn') THEN 1 ELSE 0 END) as MotorDelisted "
            . "from motor "
            . "group by LOWER(TRIM(brand)), LOWER(TRIM(REPLACE(`type`, '*', '')))) motor_price "
            . "on motor_price.price_brand = LOWER(TRIM(base_rows.MotorBrand)) "
            . "and motor_price.price_model = LOWER(TRIM(REPLACE(base_rows.MotorModel, '*', ''))) "
            . "left join (select LOWER(TRIM(o.brand)) as price_brand, "
            . "LOWER(TRIM(REPLACE(o.model, '*', ''))) as price_model, o.price_cny, o.source_name, o.source_url "
            . "from motor_price_observation o inner join (select LOWER(TRIM(brand)) as price_brand, "
            . "LOWER(TRIM(REPLACE(model, '*', ''))) as price_model, MAX(id) as latest_id "
            . "from motor_price_observation where match_method = 'manual_review' "
            . "group by LOWER(TRIM(brand)), LOWER(TRIM(REPLACE(model, '*', '')))) latest "
            . "on latest.latest_id = o.id) manual_price "
            . "on manual_price.price_brand = LOWER(TRIM(base_rows.MotorBrand)) "
            . "and manual_price.price_model = LOWER(TRIM(REPLACE(base_rows.MotorModel, '*', '')))";
        $price_select = ", COALESCE(manual_price.price_cny, motor_price.MotorUnitPriceCny) as MotorUnitPriceCny, "
            . "COALESCE(manual_price.source_name, motor_price.MotorPriceSourceName) as MotorPriceSourceName, "
            . "COALESCE(manual_price.source_url, motor_price.MotorPriceSourceUrl) as MotorPriceSourceUrl, "
            . "CASE WHEN motor_price.MotorDelisted = 1 THEN 'delisted' ELSE 'available' END as MotorPriceStatus ";
    }
    $sql = "select scored_rows.* from (select coarse_rows.*, ($active_hover_current) as _coarse_hover_current, ($active_full_current) as _coarse_full_current "
        . "from (select base_rows.*, ($coarse_thrust) as _coarse_max_thrust "
        . $price_select
        . "from $database_name base_rows $price_join where $valid) coarse_rows) scored_rows"
        . ($requires_price ? " where MotorUnitPriceCny > 0 and MotorPriceStatus <> 'delisted'" : '')
        . " order by $order asc";
    if (intval($limit) > 0) {
        $sql .= " limit " . intval($limit);
    }
    return $sql;
}

function selection_v2_build_result_string($candidate) {
    // 末尾附加一个“定位包”字段（品牌|型号|电压|桨|容量|电池类型），供前端精确调用评估页接口。
    // 前9个可见字段保持不变，随后附加单电机人民币价格，最后仍为定位包。
    $combo = $candidate['MotorBrand'] . '|' . $candidate['MotorModel'] . '|' . $candidate['VoltageRaw'] . '|' . $candidate['PropModel'] . '|' . $candidate['ChoseMah'] . '|' . $candidate['BatteryType'];
    $motor_label = $candidate['MotorBrand'] . ' ' . $candidate['MotorModel'];
    if (!empty($candidate['show_motor_price'])) {
        if (!empty($candidate['AircraftPriceEstimateCny'])) {
            $motor_label .= ' [整机估算约¥' . selection_v2_format_number($candidate['AircraftPriceEstimateCny'], 2) . ']';
        } else {
            $motor_label .= isset($candidate['MotorPriceStatus']) && $candidate['MotorPriceStatus'] === 'delisted' ? ' [已下架]' : ' [暂无售价]';
        }
    }
    return $motor_label . ',' .
        $candidate['RecESC'] . ',' .
        $candidate['PropModel'] . ',' .
        $candidate['ChoseBatt'] . ',' .
        $candidate['Dframe'] . 'mm,' .
        $candidate['hvTimeFin'] . 'min.,' .
        $candidate['freeLoadFin'] . 'kg,' .
        $candidate['forwardSpeed'] . 'm/s,' .
        $candidate['TotWei'] . 'kg,' .
        (!empty($candidate['AircraftPriceEstimateCny'])
            ? 'aircraft:' . selection_v2_format_number($candidate['AircraftPriceEstimateCny'], 2) . ':'
                . selection_v2_format_number($candidate['AircraftPriceBreakdown']['size_factor'], 2) . ':'
                . selection_v2_format_number($candidate['AircraftPriceBreakdown']['motor_set_cny'], 2) . ':'
                . selection_v2_format_number($candidate['AircraftPriceBreakdown']['esc_set_cny'], 2) . ':'
                . selection_v2_format_number($candidate['AircraftPriceBreakdown']['propeller_set_cny'], 2) . ':'
                . $candidate['AircraftPriceBreakdown']['motor_price_kind'] . ':'
                . $candidate['AircraftPriceBreakdown']['esc_price_kind'] . ':'
                . $candidate['AircraftPriceBreakdown']['propeller_price_kind'] . ':battery:'
                . selection_v2_format_number($candidate['AircraftPriceBreakdown']['battery_cny'], 2)
            : 'unavailable') . ',' .
        $combo;
}

function selection_v2_diverse_top($candidates, $top_k, $preferences) {
    $selected = array();
    $selected_ids = array();
    $brand_count = array();
    $family_count = array();
    $voltage_count = array();
    $same_brand_max = 3;
    $same_family_max = 2;
    $same_voltage_max = 3;

    if (is_array($preferences) && isset($preferences['diversity_limits']) && is_array($preferences['diversity_limits'])) {
        $limits = $preferences['diversity_limits'];
        if (isset($limits['same_brand_max'])) {
            $same_brand_max = intval($limits['same_brand_max']);
        }
        if (isset($limits['same_motor_family_max'])) {
            $same_family_max = intval($limits['same_motor_family_max']);
        }
        if (isset($limits['same_voltage_band_max'])) {
            $same_voltage_max = intval($limits['same_voltage_band_max']);
        }
    }

    $priority_groups = array();
    foreach ($candidates as $candidate) {
        $priority_rank = isset($candidate['priority_rank']) ? intval($candidate['priority_rank']) : 99;
        if (!isset($priority_groups[$priority_rank])) {
            $priority_groups[$priority_rank] = array();
        }
        $priority_groups[$priority_rank][] = $candidate;
    }
    ksort($priority_groups, SORT_NUMERIC);

    foreach ($priority_groups as $group_candidates) {
        $group_skipped = array();
        foreach ($group_candidates as $candidate) {
            if (count($selected) >= $top_k) {
                break;
            }
            $brand = $candidate['MotorBrand'];
            $family = $candidate['family'];
            $voltage = strval(intval($candidate['VoltageV']));
            $brand_limited = $same_brand_max > 0 && isset($brand_count[$brand]) && $brand_count[$brand] >= $same_brand_max;
            $family_limited = $same_family_max > 0 && isset($family_count[$family]) && $family_count[$family] >= $same_family_max;
            $voltage_limited = $same_voltage_max > 0 && isset($voltage_count[$voltage]) && $voltage_count[$voltage] >= $same_voltage_max;
            if ($brand_limited || $family_limited || $voltage_limited) {
                $group_skipped[] = $candidate;
                continue;
            }

            $selected[] = $candidate;
            $selected_ids[$candidate['uid']] = true;
            $brand_count[$brand] = isset($brand_count[$brand]) ? $brand_count[$brand] + 1 : 1;
            $family_count[$family] = isset($family_count[$family]) ? $family_count[$family] + 1 : 1;
            $voltage_count[$voltage] = isset($voltage_count[$voltage]) ? $voltage_count[$voltage] + 1 : 1;
        }

        // A higher endurance tier must be exhausted before a lower tier is considered.
        foreach ($group_skipped as $candidate) {
            if (count($selected) >= $top_k) {
                break;
            }
            if (!isset($selected_ids[$candidate['uid']])) {
                $selected[] = $candidate;
                $selected_ids[$candidate['uid']] = true;
                $brand = $candidate['MotorBrand'];
                $family = $candidate['family'];
                $voltage = strval(intval($candidate['VoltageV']));
                $brand_count[$brand] = isset($brand_count[$brand]) ? $brand_count[$brand] + 1 : 1;
                $family_count[$family] = isset($family_count[$family]) ? $family_count[$family] + 1 : 1;
                $voltage_count[$voltage] = isset($voltage_count[$voltage]) ? $voltage_count[$voltage] + 1 : 1;
            }
        }
        if (count($selected) >= $top_k) {
            break;
        }
    }

    return $selected;
}

function selection_v2_candidate_from_row($row, $mission, $preferences, $air_density, $hv_thr, $tru_hover_thrust, $req_max_thrust, $num_motors, $arm_weight_sign, $tot_weight_sign, $battery_profile) {
    $motor_price_status = selection_v2_motor_price_status(isset($row['MotorUnitPriceCny']) ? $row['MotorUnitPriceCny'] : null,
        isset($row['MotorPriceStatus']) ? $row['MotorPriceStatus'] : '');
    if (selection_v2_requires_motor_price($preferences) && $motor_price_status !== 'available') {
        return null;
    }
    $weights = $preferences['weights'];
    $rho0 = 1.293;
    $voltage_s = floatval($row['VoltageV']);
    $max_current = floatval($row['MaxCurrent']);
    $mass_single = floatval($row['MassMotPropESC']);
    $prop_size = floatval($row['PropDiaInch']);
    $tru_coef = floatval($row['truCoef']);
    $reference_cell_v = flyeval_battery_reference_cell_v($battery_profile);
    $db_voltage = $voltage_s * $reference_cell_v;
    $calc_voltage = $voltage_s * floatval($battery_profile['calc_cell_v']);
    $nominal_voltage = $voltage_s * floatval($battery_profile['nominal_cell_v']);
    $full_voltage = $voltage_s * floatval($battery_profile['full_cell_v']);
    $cutoff_voltage = $voltage_s * floatval($battery_profile['cutoff_cell_v']);
    $pow_den = floatval($battery_profile['energy_density_whkg']);

    if ($voltage_s <= 0 || $max_current <= 0 || $mass_single <= 0 || $prop_size <= 0 || $tru_coef <= 0 || $calc_voltage <= 0 || $nominal_voltage <= 0 || $pow_den <= 0) {
        return null;
    }

    list($calc_max_thrust) = selection_v2_corrected_max_thrust($row, $air_density, $calc_voltage, $reference_cell_v);
    list($true_max_thrust) = selection_v2_corrected_max_thrust($row, $air_density, $full_voltage, $reference_cell_v);
    if ($true_max_thrust <= 0 || $calc_max_thrust <= 0) {
        return null;
    }

    $weight_mode = intval($mission['weight_mode']);
    $input_weight = floatval($mission['total_weight']);
    $coaxial_eff = $mission['props_per_axis'] != 1 ? 0.8 : 1.0;
    $power_mass_total = $mass_single * $mission['axes'] * $mission['props_per_axis'] * $arm_weight_sign;
    $hover_throttle_limit = isset($preferences['hard_constraints']['hover_throttle_max'])
        ? floatval($preferences['hard_constraints']['hover_throttle_max']) : 0.8;
    $thrust_at = flyeval_hover_thrust_curve(
        selection_v2_curve_points_for_row($row), $air_density, $calc_voltage, $db_voltage, $calc_max_thrust,
        function ($throttle) use ($row, $air_density, $calc_voltage, $reference_cell_v) {
            return selection_v2_formula_thrust_at_throttle($row, $throttle, $air_density, $calc_voltage, $reference_cell_v);
        }
    );
    $effective_rotor_count = $num_motors * $tru_coef * $coaxial_eff;
    $actual_total_weight = $input_weight;
    $candidate_hover_thrust = $tru_hover_thrust;
    $candidate_req_max_thrust = $req_max_thrust;

    if ($weight_mode == 0) {
        $candidate_hover_thrust = $candidate_hover_thrust / $tru_coef;
        $candidate_req_max_thrust = $candidate_req_max_thrust / $tru_coef;
    }

    if ($weight_mode == 1 || $weight_mode == 2) {
        $candidate_hover_thrust = $true_max_thrust * $hv_thr;
        $actual_total_weight = $candidate_hover_thrust * $effective_rotor_count;
        $candidate_req_max_thrust = $true_max_thrust;
        // The result passes its weight to evaluation at two decimal places.
        $max_total_weight = floor($thrust_at($hover_throttle_limit) * $effective_rotor_count * 100.0) / 100.0;
        if ($actual_total_weight > $max_total_weight) {
            $actual_total_weight = $max_total_weight;
            $candidate_hover_thrust = $actual_total_weight / $effective_rotor_count;
        }
    }

    if ($actual_total_weight <= 0 || $candidate_hover_thrust <= 0) {
        return null;
    }
    $dframe = selection_v2_recommended_frame_mm($mission['axes'], $prop_size);
    if ($dframe <= 0) {
        return null;
    }

    if ($candidate_hover_thrust > $calc_max_thrust) {
        return null;
    }
    $result_hover_thrust = max($candidate_hover_thrust, round($actual_total_weight, 2) / $effective_rotor_count);
    $hover_throttle = flyeval_hover_throttle_fraction($thrust_at, $result_hover_thrust, $hover_throttle_limit);
    if ($hover_throttle === null) {
        return null;
    }
    list($hover_current_total, $hover_current_single) = selection_v2_hover_current_total($row, $candidate_hover_thrust, $air_density, $num_motors, $db_voltage, $calc_voltage);
    $reference_hover_thrust = $air_density > 0 ? $candidate_hover_thrust * $rho0 / $air_density : $candidate_hover_thrust;
    $curve_reference_current = selection_v2_curve_current_at_thrust($row, $reference_hover_thrust);
    if ($curve_reference_current !== null && $curve_reference_current > 0) {
        $hover_current_single = flyeval_reference_current_to_active($curve_reference_current, $calc_voltage, $db_voltage);
        $hover_current_total = $hover_current_single * $num_motors + 0.6;
    }
    if ($hover_current_total <= 0 || $hover_current_single <= 0) {
        return null;
    }

    $usable_ratio = flyeval_battery_usable_ratio($battery_profile);
    $min_mah = $mission['hover_time'] / 60.0 * $hover_current_total * 1000 / $usable_ratio;
    if ($weight_mode == 1) {
        $battery_mass_available = 0.84 * $actual_total_weight - $power_mass_total - $input_weight;
        $free_load_before_batt = 0.84 * $actual_total_weight - $power_mass_total;
        $max_mah = $battery_mass_available * $pow_den / $nominal_voltage * 1000;
        $chose_mah = $max_mah;
        $free_load_fin = $input_weight;
    } else if ($weight_mode == 2) {
        $battery_mass_available = $actual_total_weight - $power_mass_total - $input_weight;
        $free_load_before_batt = $actual_total_weight - $power_mass_total;
        $max_mah = $battery_mass_available * $pow_den / $nominal_voltage * 1000;
        $chose_mah = $max_mah;
        $free_load_fin = 0.84 * $actual_total_weight - $power_mass_total - $battery_mass_available;
    } else {
        $battery_mass_available = 0.84 * $actual_total_weight - $power_mass_total;
        $free_load_before_batt = $battery_mass_available;
        $max_mah = $free_load_before_batt * $pow_den / $nominal_voltage * 1000;
        $chose_mah = $min_mah;
        $free_load_fin = $free_load_before_batt - $chose_mah / 1000.0 * $nominal_voltage / $pow_den;
        if ($free_load_fin < 0) {
            $free_load_fin = 0;
            $chose_mah = max(0, $free_load_before_batt * $pow_den / $nominal_voltage * 1000);
        }
    }

    if ($battery_mass_available <= 0 || $max_mah <= 0) {
        return null;
    }

    $chose_mah = selection_v2_round_mah($chose_mah);
    if ($chose_mah <= 0) {
        return null;
    }

    $pack_resistance = flyeval_battery_pack_resistance($battery_profile, $chose_mah, $voltage_s);
    $forward_throttle = flyeval_forward_throttle_limit();
    $forward_point = selection_v2_operating_point_at_throttle(
        $row,
        $forward_throttle,
        $air_density,
        $calc_voltage,
        $cutoff_voltage,
        $pack_resistance,
        $reference_cell_v,
        $num_motors,
        0.6
    );
    $forward_total_thrust = $forward_point['thrust_kg'] * $num_motors * $tru_coef * $coaxial_eff;
    $forward_tilt_deg = flyeval_aero_max_tilt_deg($actual_total_weight, $forward_total_thrust);
    $forward_speed = flyeval_aero_max_forward_speed(
        $actual_total_weight,
        $forward_total_thrust,
        $dframe,
        $air_density,
        $mission['aero_coef']
    );

    $full_current_single = selection_v2_current_single_at_thrust($row, $true_max_thrust, $air_density, $full_voltage, $db_voltage);
    $max_current_total = 0.5 + max($hover_current_single, $full_current_single) * $mission['axes'] * $mission['props_per_axis'];
    $required_c = $max_current_total / ($chose_mah / 1000.0);
    $profile_continuous_c = max(0.1, floatval($battery_profile['continuous_c']));
    $recommended_c = max(10.0, round($required_c * 3 / 5 + 0.499, 0) * 5);
    $chose_ic = min($recommended_c, $profile_continuous_c);
    $battery_c_ratio = $required_c / $profile_continuous_c;

    $hover_time_fin = $chose_mah * $usable_ratio / 1000 / $hover_current_total * 60;
    if ($weight_mode == 0) {
        $free_load_fin = $free_load_before_batt - $chose_mah / 1000.0 * $nominal_voltage / $pow_den;
        if ($free_load_fin < 0) {
            $free_load_fin = 0;
        }
    } else if ($weight_mode == 2) {
        $battery_mass_selected = $chose_mah / 1000.0 * $nominal_voltage / $pow_den;
        $free_load_fin = 0.84 * $actual_total_weight - $power_mass_total - $battery_mass_selected;
        if ($free_load_fin < 0) {
            $free_load_fin = 0;
        }
    }

    $thrust_ratio = $true_max_thrust * $num_motors * $tru_coef;
    if ($mission['props_per_axis'] != 1) {
        $thrust_ratio = $thrust_ratio * 0.8;
    }
    $thrust_ratio = $actual_total_weight > 0 ? $thrust_ratio / $actual_total_weight : 0;

    $current_usage = $hover_current_single / $max_current;
    $hover_eff = ($actual_total_weight * 1000) / ($hover_current_total * $calc_voltage);
    $efficiency_score = selection_v2_efficiency_score($hover_eff);
    $speed_score = selection_v2_max_speed_score($forward_speed, $preferences);
    $thrust_reserve_score = 1.0 - 1.0 / max(1.0, $thrust_ratio);
    $available_payload = $free_load_fin;
    if ($weight_mode == 1) {
        $payload_target = max(0.1, $input_weight);
        // Compare payload capacity at the requested endurance, since the listed load is fixed by input.
        $mission_battery_mass = $min_mah / 1000.0 * $nominal_voltage / $pow_den;
        $available_payload = max(0.0, $free_load_before_batt - $mission_battery_mass);
    } else if ($weight_mode == 2) {
        $payload_target = max(0.1, $input_weight - 0.16 * $actual_total_weight);
    } else {
        $payload_target = max(0.1, $actual_total_weight * 0.20);
    }
    $scores = array(
        'endurance' => 0.8 * ($hover_time_fin / ($hover_time_fin + max(1.0, $mission['hover_time'])))
            + 0.2 * $efficiency_score,
        'payload' => $available_payload / ($available_payload + $payload_target),
        'efficiency' => $efficiency_score,
        'current_margin' => selection_v2_current_margin_score($current_usage),
        'thrust_margin' => selection_v2_thrust_margin_score($thrust_ratio, selection_v2_target_thrust_ratio($mission['design_purpose'])),
        'lightweight' => selection_v2_lightweight_score($actual_total_weight, $dframe),
        'agility' => (0.6 * $thrust_reserve_score + 0.4 * $speed_score) / (1.0 + $dframe / 1200.0),
        'voltage_conservative' => selection_v2_voltage_score($voltage_s),
        'speed' => $speed_score
    );
    $motor_unit_price_cny = isset($row['MotorUnitPriceCny']) ? floatval($row['MotorUnitPriceCny']) : 0.0;
    $motor_total_price_cny = $motor_unit_price_cny > 0 ? $motor_unit_price_cny * $num_motors : 0.0;
    $price_known = $motor_price_status === 'available' && $motor_total_price_cny > 0;
    if (!$price_known) { $motor_unit_price_cny = 0.0; $motor_total_price_cny = 0.0; }
    $scores['cost_effectiveness'] = selection_v2_cost_effectiveness_score($scores, $motor_total_price_cny, $actual_total_weight);

    $quality_score = 0.0;
    $quality_weight_total = 0.0;
    foreach ($scores as $key => $value) {
        if (isset($weights[$key]) && floatval($weights[$key]) > 0) {
            $quality_score += floatval($weights[$key]) * $value;
            $quality_weight_total += floatval($weights[$key]);
        }
    }
    if ($quality_weight_total > 0.000001) {
        $quality_score = $quality_score / $quality_weight_total;
    }
    $score = $quality_score;
    if ($battery_c_ratio > 1.0) {
        $score -= min(0.45, 0.20 + ($battery_c_ratio - 1.0) * 0.20);
    }

    $max_thrust_ok = $true_max_thrust >= $candidate_req_max_thrust;
    $current_ok = $current_usage <= floatval($preferences['hard_constraints']['current_usage_max']);
    $battery_fit_ok = $weight_mode == 0 ? $min_mah <= $max_mah * 1.05 : $battery_mass_available > 0;
    $thrust_min_ok = $thrust_ratio >= floatval($preferences['hard_constraints']['thrust_ratio_min']);
    $battery_c_ok = $battery_c_ratio <= 1.0;
    list($endurance_tier, $endurance_ratio) = selection_v2_endurance_tier($hover_time_fin, $mission['hover_time'], $preferences);
    $hover_ok = $endurance_tier === 0;
    $physical_match = $max_thrust_ok && $current_ok && $battery_fit_ok && $thrust_min_ok && $battery_c_ok;
    $priority_rank = ($physical_match ? 0 : 3) + $endurance_tier;

    $full_match = $physical_match && $hover_ok;
    if (!$full_match) {
        $score -= 0.35;
        if (!$max_thrust_ok) {
            $score -= 0.30;
        }
        if (!$current_ok) {
            $score -= 0.20;
        }
        if (!$battery_c_ok) {
            $score -= 0.20;
        }
    }

    $load_voltage = flyeval_voltage_under_load($calc_voltage, $cutoff_voltage, $hover_current_total, $pack_resistance);
    $chose_batt = $battery_profile['result_label'] . ' ' . intval($voltage_s) . 'S-' . selection_v2_format_number($nominal_voltage, 1) . 'V-' . selection_v2_format_number($chose_ic, 1) . 'C-' . intval($chose_mah) . 'mAh';

    return array(
        'uid' => md5($row['MotorBrand'] . '|' . $row['MotorModel'] . '|' . $row['PropModel'] . '|' . $row['VoltageV']),
        'MotorBrand' => $row['MotorBrand'],
        'MotorModel' => $row['MotorModel'],
        'MotorKV' => floatval($row['MotorKV']),
        'MaxCurrent' => floatval($row['MaxCurrent']),
        'MassMotPropESC' => floatval($row['MassMotPropESC']),
        'MaxThrustEff' => floatval($row['MaxThrustEff']),
        'PropModel' => $row['PropModel'],
        'PropDiaInch' => floatval($row['PropDiaInch']),
        'RecESC' => $row['RecESC'],
        'VoltageV' => $voltage_s,
        'family' => selection_v2_motor_family($row['MotorBrand'], $row['MotorModel']),
        'score' => $score,
        'full_match' => $full_match,
        'physical_match' => $physical_match,
        'priority_rank' => $priority_rank,
        'endurance_tier' => $endurance_tier,
        'endurance_ratio' => $endurance_ratio,
        'hvTimeFin' => selection_v2_format_number($hover_time_fin, 1),
        'freeLoadFin' => selection_v2_format_number($free_load_fin, 1),
        'forwardSpeed' => selection_v2_format_number($forward_speed, 1),
        'TotWei' => selection_v2_format_number($actual_total_weight, 2),
        'ChoseBatt' => $chose_batt,
        'ChoseMah' => intval($chose_mah),
        'ChoseC' => floatval($chose_ic),
        'BatteryEnergyWh' => $chose_mah / 1000.0 * $nominal_voltage,
        'BatteryMassKg' => $chose_mah / 1000.0 * $nominal_voltage / $pow_den,
        'BatteryType' => $battery_profile['key'],
        'VoltageRaw' => $row['VoltageV'],
        'Dframe' => intval($dframe),
        'MotorUnitPriceCny' => $motor_unit_price_cny,
        'MotorTotalPriceCny' => $motor_total_price_cny,
        'MotorPriceSourceName' => isset($row['MotorPriceSourceName']) ? strval($row['MotorPriceSourceName']) : '',
        'MotorPriceSourceUrl' => isset($row['MotorPriceSourceUrl']) ? strval($row['MotorPriceSourceUrl']) : '',
        'price_known' => $price_known,
        'MotorPriceStatus' => $motor_price_status,
        'show_motor_price' => isset($weights['cost_effectiveness']) && floatval($weights['cost_effectiveness']) > 0,
        'metrics' => array(
            'true_max_thrust' => $true_max_thrust,
            'calc_max_thrust' => $calc_max_thrust,
            'hover_current_total' => $hover_current_total,
            'hover_current_single' => $hover_current_single,
            'hover_throttle_pct' => $hover_throttle * 100.0,
            'full_current_single' => $full_current_single,
            'full_reference_throttle' => flyeval_equivalent_reference_throttle(1.0, $full_voltage, $db_voltage),
            'coarse_rank' => isset($row['_selection_coarse_rank']) ? intval($row['_selection_coarse_rank']) : 0,
            'coarse_brand_rank' => isset($row['_selection_coarse_brand_rank']) ? intval($row['_selection_coarse_brand_rank']) : 0,
            'coarse_max_thrust' => isset($row['_coarse_max_thrust']) ? floatval($row['_coarse_max_thrust']) : 0.0,
            'current_usage' => $current_usage,
            'thrust_ratio' => $thrust_ratio,
            'hover_eff' => $hover_eff,
            'battery_calc_voltage' => $calc_voltage,
            'battery_nominal_voltage' => $nominal_voltage,
            'battery_full_voltage' => $full_voltage,
            'battery_load_voltage' => $load_voltage,
            'battery_required_c' => $required_c,
            'battery_continuous_c' => $profile_continuous_c,
            'battery_c_ratio' => $battery_c_ratio,
            'forward_throttle_pct' => $forward_throttle * 100.0,
            'forward_available_thrust_kg' => $forward_total_thrust,
            'forward_motor_current_a' => $forward_point['current_a'],
            'forward_total_current_a' => $forward_point['total_current_a'],
            'forward_battery_voltage_v' => $forward_point['voltage_v'],
            'forward_curve_source' => $forward_point['source'],
            'forward_tilt_deg' => $forward_tilt_deg,
            'forward_speed' => $forward_speed,
            'quality_score' => $quality_score,
            'motor_unit_price_cny' => $motor_unit_price_cny,
            'motor_total_price_cny' => $motor_total_price_cny,
            'price_known' => $price_known,
            'max_speed_score' => $scores['speed'],
            'endurance_ratio' => $endurance_ratio,
            'endurance_tier' => $endurance_tier,
            'physical_match' => $physical_match,
            'scores' => $scores
        )
    );
}

function selection_v2_public_candidate($candidate) {
    $metrics = isset($candidate['metrics']) && is_array($candidate['metrics']) ? $candidate['metrics'] : array();
    $unit_price = !empty($candidate['price_known']) ? round(floatval($candidate['MotorUnitPriceCny']), 2) : null;
    $set_price = !empty($candidate['price_known']) ? round(floatval($candidate['MotorTotalPriceCny']), 2) : null;
    return array(
        'uid' => $candidate['uid'],
        'full_match' => !empty($candidate['full_match']),
        'endurance_ratio' => $candidate['endurance_ratio'],
        'motor' => array_merge(array(
            'brand' => $candidate['MotorBrand'],
            'model' => $candidate['MotorModel'],
            'kv' => round(floatval($candidate['MotorKV']), 1),
            'voltage_s' => intval($candidate['VoltageV']),
            'max_current_a' => round(floatval($candidate['MaxCurrent']), 2),
            'single_max_thrust_kg' => round(isset($metrics['true_max_thrust']) ? floatval($metrics['true_max_thrust']) : 0, 2),
            'max_thrust_efficiency_g_w' => round(floatval($candidate['MaxThrustEff']), 2),
            'powertrain_unit_mass_kg' => round(floatval($candidate['MassMotPropESC']), 3),
            'unit_price_cny' => $unit_price,
            'set_price_cny' => $set_price,
            'price_known' => !empty($candidate['price_known']),
            'sale_status' => isset($candidate['MotorPriceStatus']) ? $candidate['MotorPriceStatus'] : (!empty($candidate['price_known']) ? 'available' : 'no_price'),
            'price_source_name' => !empty($candidate['price_known']) ? $candidate['MotorPriceSourceName'] : '',
            'price_source_url' => !empty($candidate['price_known']) ? $candidate['MotorPriceSourceUrl'] : ''
        ), motor_prediction_public_fields($candidate)),
        'esc' => array('model' => $candidate['RecESC']),
        'propeller' => array(
            'model' => $candidate['PropModel'],
            'diameter_inch' => round(floatval($candidate['PropDiaInch']), 1)
        ),
        'battery' => array(
            'type' => $candidate['BatteryType'],
            'label' => $candidate['ChoseBatt'],
            'cells' => intval($candidate['VoltageV']),
            'nominal_voltage_v' => round(isset($metrics['battery_nominal_voltage']) ? floatval($metrics['battery_nominal_voltage']) : 0, 1),
            'capacity_mah' => intval($candidate['ChoseMah']),
            'selected_c' => round(floatval($candidate['ChoseC']), 1),
            'required_c' => round(isset($metrics['battery_required_c']) ? floatval($metrics['battery_required_c']) : 0, 1),
            'energy_wh' => round(floatval($candidate['BatteryEnergyWh']), 1),
            'estimated_mass_kg' => round(floatval($candidate['BatteryMassKg']), 2)
        ),
        'aircraft' => array(
            'frame_mm' => intval($candidate['Dframe']),
            'estimated_price_cny' => isset($candidate['AircraftPriceEstimateCny']) ? $candidate['AircraftPriceEstimateCny'] : null,
            'price_breakdown' => isset($candidate['AircraftPriceBreakdown']) ? $candidate['AircraftPriceBreakdown'] : null,
            'total_weight_kg' => floatval($candidate['TotWei']),
            'hover_time_min' => floatval($candidate['hvTimeFin']),
            'hover_throttle_pct' => isset($metrics['hover_throttle_pct']) ? round($metrics['hover_throttle_pct'], 1) : null,
            'payload_margin_kg' => floatval($candidate['freeLoadFin']),
            'max_forward_speed_m_s' => floatval($candidate['forwardSpeed'])
        ),
        'performance' => array(
            'hover_total_current_a' => round(isset($metrics['hover_current_total']) ? floatval($metrics['hover_current_total']) : 0, 2),
            'hover_current_per_motor_a' => round(isset($metrics['hover_current_single']) ? floatval($metrics['hover_current_single']) : 0, 2),
            'thrust_weight_ratio' => round(isset($metrics['thrust_ratio']) ? floatval($metrics['thrust_ratio']) : 0, 2),
            'hover_efficiency_g_w' => round(isset($metrics['hover_eff']) ? floatval($metrics['hover_eff']) : 0, 2)
        ),
        'combo' => $candidate['MotorBrand'] . '|' . $candidate['MotorModel'] . '|' . $candidate['VoltageRaw'] . '|' . $candidate['PropModel'] . '|' . $candidate['ChoseMah'] . '|' . $candidate['BatteryType']
    );
}

function selection_v2_run($key, $pref_json, $structured = false) {
    $started_at = microtime(true);
    $mission = selection_v2_parse_key($key);
    if ($mission === null || $mission['axes'] <= 0 || $mission['props_per_axis'] <= 0 || $mission['total_weight'] <= 0) {
        selection_v2_log_event('invalid_key', $key, $mission, null, array('error' => '12'), round((microtime(true) - $started_at) * 1000, 2));
        return $structured ? array('success' => false, 'error' => '12', 'candidates' => array()) : ';12;';
    }

    $preferences = selection_v2_resolve_preferences($mission['design_purpose'], $pref_json);
    if (!isset($preferences['ranking'])) { $preferences['ranking'] = 'weighted'; }
    $min_motor_price = isset($preferences['ranking']) && $preferences['ranking'] === 'min_motor_price';
    $target_thrust_ratio = selection_v2_target_thrust_ratio($mission['design_purpose']);
    $hv_thr = 1.0 / $target_thrust_ratio;

    if ($mission['props_per_axis'] == 1) {
        $tot_weight_sign = 1;
        $arm_weight_sign = 1.05;
    } else {
        $tot_weight_sign = 0.8;
        $arm_weight_sign = 1.15;
    }

    $num_motors = $mission['axes'] * $mission['props_per_axis'];
    if ($mission['props_per_axis'] == 1) {
        $req_max_thrust = $mission['total_weight'] / $num_motors / $hv_thr;
        $tru_hover_thrust = $mission['total_weight'] / $num_motors;
    } else {
        $req_max_thrust = $mission['total_weight'] / $num_motors / $hv_thr / 0.8;
        $tru_hover_thrust = $mission['total_weight'] / $num_motors / 0.8;
    }

    $air_density = selection_v2_air_density($mission['altitude']);
    $battery_profile = flyeval_battery_profile($mission['battery_type']);
    $mission['battery_type'] = intval($battery_profile['id']);
    $mission['battery_type_key'] = $battery_profile['key'];
    $database_name = 'remodel_uavprop10k_test';
    $brand_clause = selection_v2_brand_clause($mission['data_select']);
    // 实测数据库（data_select != 9）：额外按【型号级】实测清单过滤，与首页 models 保持一致，
    // 避免逆向求解返回品牌内「无实测曲线的型号」后，双击到首页因型号级过滤找不到而填不进去。
    // 实测库(data_select!=9)：收紧到「组合级」——只放行 CSV 真有实测曲线的 品牌+型号+桨 组合，
    // 与评估页画实测曲线的口径一致，避免推荐「型号在实测库、但该桨无实测」的组合。
    $shice_clause = ($mission['data_select'] != 9) ? (' and ' . shice_combo_in_sql()) : '';

    $top_k = 8;
    if (isset($preferences['candidate_limits']['visible_top_k'])) {
        $top_k = max(1, intval($preferences['candidate_limits']['visible_top_k']));
    }
    $candidate_limit = 300;
    $candidate_expand_limit = 600;
    $candidate_scan_limit = 1000;
    if (isset($preferences['candidate_limits']['sql_candidate_target_max'])) {
        $candidate_limit = max($top_k, intval($preferences['candidate_limits']['sql_candidate_target_max']));
    }
    if (isset($preferences['candidate_limits']['sql_candidate_expand_max'])) {
        $candidate_expand_limit = max($candidate_limit, intval($preferences['candidate_limits']['sql_candidate_expand_max']));
    }
    if (isset($preferences['candidate_limits']['sql_candidate_scan_max'])) {
        $candidate_scan_limit = max($candidate_limit, intval($preferences['candidate_limits']['sql_candidate_scan_max']));
    }
    if ($mission['weight_mode'] == 1) {
        $candidate_limit = max($candidate_limit, 100);
        $candidate_expand_limit = max($candidate_expand_limit, 200);
        $candidate_scan_limit = max($candidate_scan_limit, 400);
    } else if ($mission['weight_mode'] == 2) {
        $candidate_limit = max($candidate_limit, 130);
        $candidate_expand_limit = max($candidate_expand_limit, 260);
        $candidate_scan_limit = max($candidate_scan_limit, 400);
    } else if ($mission['total_weight'] >= 20) {
        $candidate_limit = max($candidate_limit, 100);
        $candidate_expand_limit = max($candidate_expand_limit, 200);
        $candidate_scan_limit = max($candidate_scan_limit, 400);
    }
    $candidate_limit_override = getenv('RFLYSIM_SELECTION_V2_CANDIDATE_LIMIT');
    if ($candidate_limit_override !== false && intval($candidate_limit_override) > 0) {
        $candidate_limit = max($top_k, intval($candidate_limit_override));
        $candidate_expand_limit = max($candidate_limit, $candidate_expand_limit);
    }
    $exhaustive = getenv('RFLYSIM_SELECTION_V2_EXHAUSTIVE') === '1';
    $cost_effectiveness_enabled = isset($preferences['weights']['cost_effectiveness'])
        && floatval($preferences['weights']['cost_effectiveness']) > 0.000001;
    $candidate_stages = ($min_motor_price || $exhaustive || ($cost_effectiveness_enabled && intval($mission['weight_mode']) !== 0))
        ? array(0)
        : array_values(array_unique(array($candidate_limit, $candidate_expand_limit, $candidate_scan_limit, 0)));
    $full = array();
    $partial = array();
    $fetched_count = 0;
    $evaluated_count = 0;
    $used_candidate_limit = 0;
    $sql_duration_ms = 0.0;
    $calculation_duration_ms = 0.0;
    $sqltool = new sqltool();

    foreach ($candidate_stages as $stage_limit) {
        $full = array();
        $partial = array();
        $fetched_count = 0;
        $evaluated_count = 0;
        $used_candidate_limit = $stage_limit;
        $stage_scan_limit = $stage_limit;
        $sql = selection_v2_candidate_sql(
            $database_name,
            $brand_clause,
            $shice_clause,
            $air_density,
            flyeval_battery_reference_cell_v($battery_profile),
            floatval($battery_profile['calc_cell_v']),
            floatval($battery_profile['full_cell_v']),
            $req_max_thrust,
            $tru_hover_thrust,
            $hv_thr,
            $num_motors,
            $mission['weight_mode'],
            $stage_scan_limit,
            $mission,
            $preferences,
            $battery_profile,
            $arm_weight_sign,
            true // 推荐表保留电机原始价格，整机估价在部件预测价附加后计算。
        );
        $sql_started_at = microtime(true);
        $res = $sqltool->execute_dql($sql);
        $sql_duration_ms += (microtime(true) - $sql_started_at) * 1000.0;
        $stage_rows = array();
        while ($row = mysql_fetch_array($res)) {
            $fetched_count++;
            $row['_selection_coarse_rank'] = $fetched_count;
            $row['_selection_coarse_brand_rank'] = 0;
            $stage_rows[] = $row;
        }
        $calculation_started_at = microtime(true);
        selection_v2_prime_curve_current_cache($stage_rows);
        foreach ($stage_rows as $row) {
            $evaluated_count++;
            $candidate = selection_v2_candidate_from_row($row, $mission, $preferences, $air_density, $hv_thr, $tru_hover_thrust, $req_max_thrust, $num_motors, $arm_weight_sign, $tot_weight_sign, $battery_profile);
            if ($candidate === null) {
                continue;
            }
            if ($candidate['full_match']) {
                $full[] = $candidate;
            } else {
                $partial[] = $candidate;
            }
        }
        $calculation_duration_ms += (microtime(true) - $calculation_started_at) * 1000.0;
        if ($stage_limit === 0 || count($full) >= $top_k) {
            break;
        }
    }

    $use = $full;
    $warning = '';
    if (!$min_motor_price && count($full) < $top_k) {
        $use = array_merge($full, $partial);
        $warning = '33';
    }
    $use_has_aircraft_prices = false;
    if ($min_motor_price) {
        $full = selection_v2_attach_motor_predictions($full, $num_motors);
        $full = selection_v2_attach_aircraft_prices($full, $num_motors);
        $use = selection_v2_min_price_candidates($full, $top_k);
        $use_has_aircraft_prices = true;
        if (count($use) === 0) {
            return $structured ? array('success' => false, 'error' => 'no_priced_feasible_candidate',
                'ranking' => 'min_motor_price', 'candidates' => array()) : ';12;';
        }
    }
    if (!$min_motor_price && $cost_effectiveness_enabled && count($use) > 0) {
        $use = selection_v2_attach_motor_predictions($use, $num_motors);
        $use = selection_v2_attach_aircraft_prices($use, $num_motors);
        $use = selection_v2_reprice_candidates($use, $preferences);
        $use_has_aircraft_prices = true;
    }
    if (count($use) == 0) {
        selection_v2_log_event('no_result', $key, $mission, $preferences, array(
            'full_count' => count($full),
            'partial_count' => count($partial),
            'selected_count' => 0,
            'error' => '12'
        ), round((microtime(true) - $started_at) * 1000, 2));
        return $structured ? array('success' => false, 'error' => selection_v2_requires_motor_price($preferences)
            ? 'no_priced_feasible_candidate' : '12', 'candidates' => array()) : ';12;';
    }

    if ($min_motor_price) {
        $selected = $use;
    } else {
        usort($use, 'selection_v2_compare_candidates');
        $selected = selection_v2_diverse_top($use, $top_k, $preferences);
    }

    if (!$use_has_aircraft_prices) {
        $selected = selection_v2_attach_motor_predictions($selected, $num_motors);
        $selected = selection_v2_attach_aircraft_prices($selected, $num_motors);
    }
    $parts = array();
    foreach ($selected as $candidate) {
        $parts[] = selection_v2_build_result_string($candidate);
    }

    if (getenv('RFLYSIM_SELECTION_V2_TIMING') === '1' && defined('STDERR')) {
        $selected_debug = array();
        foreach ($selected as $debug_candidate) {
            $selected_debug[] = array(
                'uid' => $debug_candidate['uid'],
                'motor' => $debug_candidate['MotorBrand'] . ' ' . $debug_candidate['MotorModel'],
                'prop' => $debug_candidate['PropModel'],
                'coarse_rank' => isset($debug_candidate['metrics']['coarse_rank']) ? $debug_candidate['metrics']['coarse_rank'] : 0,
                'coarse_brand_rank' => isset($debug_candidate['metrics']['coarse_brand_rank']) ? $debug_candidate['metrics']['coarse_brand_rank'] : 0,
                'coarse_max_thrust' => isset($debug_candidate['metrics']['coarse_max_thrust']) ? round($debug_candidate['metrics']['coarse_max_thrust'], 4) : 0,
                'true_max_thrust' => isset($debug_candidate['metrics']['true_max_thrust']) ? round($debug_candidate['metrics']['true_max_thrust'], 4) : 0,
                'score' => round($debug_candidate['score'], 5),
                'motor_total_price_cny' => isset($debug_candidate['metrics']['motor_total_price_cny']) ? round($debug_candidate['metrics']['motor_total_price_cny'], 2) : 0,
                'price_known' => !empty($debug_candidate['metrics']['price_known']),
                'priority_rank' => $debug_candidate['priority_rank'],
                'endurance_ratio' => round($debug_candidate['endurance_ratio'], 4),
                'max_speed_score' => isset($debug_candidate['metrics']['max_speed_score']) ? round($debug_candidate['metrics']['max_speed_score'], 4) : 0,
                'scores' => isset($debug_candidate['metrics']['scores']) ? $debug_candidate['metrics']['scores'] : array()
            );
        }
        fwrite(STDERR, json_encode(array(
            'candidate_limit' => $used_candidate_limit,
            'fetched_count' => $fetched_count,
            'evaluated_count' => $evaluated_count,
            'full_count' => count($full),
            'partial_count' => count($partial),
            'sql_ms' => round($sql_duration_ms, 2),
            'calculation_ms' => round($calculation_duration_ms, 2),
            'before_log_ms' => round((microtime(true) - $started_at) * 1000, 2),
            'selected' => $selected_debug
        )) . "\n");
    }

    selection_v2_log_event($warning === '' ? 'ok' : 'partial_warning', $key, $mission, $preferences, array(
        'full_count' => count($full),
        'partial_count' => count($partial),
        'selected_count' => count($selected),
        'warning' => $warning,
        'candidate_limit' => $used_candidate_limit,
        'fetched_count' => $fetched_count,
        'sql_duration_ms' => round($sql_duration_ms, 2),
        'calculation_duration_ms' => round($calculation_duration_ms, 2)
    ), round((microtime(true) - $started_at) * 1000, 2));

    if ($structured) {
        $public_candidates = array();
        foreach ($selected as $candidate) {
            $public_candidates[] = selection_v2_public_candidate($candidate);
        }
        return array(
            'success' => true,
            'warning' => $warning,
            'mission' => $mission,
            'preference' => array(
                'profile' => $preferences['profile'],
                'source' => $preferences['source'],
                'ranking' => $preferences['ranking'],
                'weights' => $preferences['weights']
            ),
            'search' => array('exhaustive' => $used_candidate_limit === 0,
                'fetched_count' => $fetched_count, 'evaluated_count' => $evaluated_count),
            'candidates' => $public_candidates
        );
    }

    return ';;' . $warning . ';' . implode(';', $parts);
}

?>
