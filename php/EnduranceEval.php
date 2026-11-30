<?php
header('Content-Type: application/json; charset=utf-8');

require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'mysql.class.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'shice_filter.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'battery_profiles.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'aero_profiles.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'hover_throttle.php';

function ee_json($data) {
    echo json_encode($data);
    exit;
}

function ee_curve_database_error() {
    http_response_code(503);
    ee_json(array(
        'success' => false,
        'code' => 'curve_database_unavailable',
        'message' => '动力曲线数据库暂时不可用，请稍后重试或联系管理员。'
    ));
}

function ee_float($value, $default = 0.0) {
    if ($value === null || $value === '') {
        return $default;
    }
    return is_numeric($value) ? floatval($value) : $default;
}

function ee_table_name() {
    $primary = 'remodel_uavprop10k_test';
    $fallback = 'remodel_uavprop10k_test_db.remodel_uavprop10k_test';
    $res = @mysql_query("SHOW TABLES LIKE 'remodel_uavprop10k_test'");
    if ($res && mysql_num_rows($res) > 0) {
        return $primary;
    }
    return $fallback;
}

function ee_escape($value) {
    return mysql_real_escape_string($value);
}

function ee_distinct($table, $field, $where = '1=1') {
    $out = array();
    $sql = "SELECT DISTINCT `$field` AS value FROM $table WHERE $where AND `$field` IS NOT NULL AND TRIM(`$field`)<>'' ORDER BY `$field`";
    $res = mysql_query($sql);
    if (!$res) {
        ee_json(array('success' => false, 'message' => mysql_error()));
    }
    while ($row = mysql_fetch_assoc($res)) {
        $out[] = $row['value'];
    }
    return $out;
}

function ee_air_density($altitude, $temperature) {
    $rho0 = 1.293;
    $base = 288.15 - 0.0065 * $altitude;
    if ($base <= 0) {
        return $rho0;
    }
    $pressure = exp(5.25885 * log($base) - 18.2573) / 1000000;
    return $rho0 * 273 / (273 + $temperature) * $pressure / 0.1013;
}

function ee_battery_profile($type) {
    return flyeval_battery_profile($type);
}

function ee_safe_div($num, $den, $default = 0.0) {
    return abs($den) > 0.000000001 ? $num / $den : $default;
}

function ee_round_sig($value, $precision = 3) {
    if (!is_numeric($value)) {
        return '-';
    }
    return sprintf('%.' . intval($precision) . 'e', $value);
}

function ee_norm_key($value) {
    $value = strtolower($value);
    // 罗马数字归一：全角 Ⅰ/Ⅱ/Ⅲ 与半角 i/ii/iii 对齐（如 MN6007 Ⅱ ↔ MN6007 II）
    $value = str_replace(array('Ⅲ', 'Ⅱ', 'Ⅰ', 'ⅲ', 'ⅱ', 'ⅰ'), array('iii', 'ii', 'i', 'iii', 'ii', 'i'), $value);
    // T-MOTOR 系列名归一：Antigravity 系列的型号即 MN 型号（如 Antigravity 4004 ↔ MN4004）
    $value = str_replace('antigravity', '', $value);
    // KV 写法归一：删掉 "kv" 字样，让 "-380KV" 与 "KV380" 都只剩数字对齐
    $value = str_replace('kv', '', $value);
    $value = str_replace(array(' ', '-', '_', '/', '\\', '*', 'x', '×'), '', $value);
    return $value;
}

function ee_float_from_text($value, $default = 0.0) {
    if ($value === null || $value === '') {
        return $default;
    }
    if (is_numeric($value)) {
        return floatval($value);
    }
    if (preg_match('/-?[0-9]+(?:\.[0-9]+)?/', $value, $m)) {
        return floatval($m[0]);
    }
    return $default;
}

function ee_estimate_blades($prop_model) {
    if (preg_match('/(?:^|[^0-9])([23456])\s*(?:pcs|叶|blade|blades)/i', $prop_model, $m)) {
        return intval($m[1]);
    }
    if (preg_match('/(?:tri|three)/i', $prop_model)) {
        return 3;
    }
    return 2;
}

function ee_estimate_prop_weight($diameter_in, $blades) {
    if ($diameter_in <= 0) {
        return 0.0;
    }
    $blade_factor = 0.15 + max(2, $blades) * 0.425;
    if ($diameter_in >= 25) {
        return (0.433 * $diameter_in * $diameter_in + 9.4) * $blade_factor / 1000.0;
    }
    return 0.09 * pow($diameter_in, 2.5) * $blade_factor / 1000.0;
}

function ee_estimate_esc_weight($voltage_s, $max_current, $combo_mass) {
    if ($voltage_s <= 0 || $max_current <= 0) {
        return max(0.0, $combo_mass * 0.18);
    }
    $ve_max = $voltage_s * 4.2;
    $weight = ($ve_max * $max_current * 0.02376 + 16.04) / 1000.0;
    if ($combo_mass > 0) {
        $weight = min(max($weight, $combo_mass * 0.08), $combo_mass * 0.45);
    }
    return max(0.0, $weight);
}

function ee_estimate_motor_radius($motor_model, $motor_mass_kg, $prop_diameter_in) {
    $mass_radius = 0.010 + 0.045 * sqrt(max(0.0, $motor_mass_kg));
    if (preg_match('/(?:^|[^0-9])([1-9][0-9])([0-9]{2})(?:[^0-9]|$)/', $motor_model, $m)) {
        $stator_d = intval($m[1]);
        if ($stator_d >= 14 && $stator_d <= 80) {
            $parsed_radius = $stator_d * 1.25 / 2.0 / 1000.0;
            return max($parsed_radius, $mass_radius * 0.75);
        }
    }
    return $mass_radius;
}

function ee_estimate_rotor_parts($row) {
    $combo_mass = floatval($row['MassMotPropESC']);
    $diameter_in = floatval($row['PropDiaInch']);
    $blades = ee_estimate_blades($row['PropModel']);
    $prop_weight = ee_estimate_prop_weight($diameter_in, $blades);
    if ($combo_mass > 0) {
        $prop_weight = min($prop_weight, $combo_mass * 0.48);
    }
    $esc_weight = ee_estimate_esc_weight(floatval($row['VoltageV']), floatval($row['MaxCurrent']), $combo_mass);
    $motor_weight = $combo_mass - $prop_weight - $esc_weight;
    if ($combo_mass > 0 && $motor_weight < $combo_mass * 0.25) {
        $motor_weight = $combo_mass * 0.35;
        $remain = max(0.0, $combo_mass - $motor_weight);
        $prop_weight = min($prop_weight, $remain * 0.55);
        $esc_weight = max(0.0, $remain - $prop_weight);
    }
    $motor_radius = ee_estimate_motor_radius($row['MotorModel'], $motor_weight, $diameter_in);
    return array(
        'prop_weight_kg' => max(0.0, $prop_weight),
        'esc_weight_kg' => max(0.0, $esc_weight),
        'motor_weight_kg' => max(0.0, $motor_weight),
        'motor_radius_m' => max(0.004, $motor_radius),
        'blades' => $blades
    );
}

function ee_estimate_frame_mm($row, $axes) {
    $prop_diameter_mm = floatval($row['PropDiaInch']) * 25.4;
    if ($prop_diameter_mm <= 0) {
        return 0.0;
    }
    $axis_count = max(3, intval($axes));
    $tip_clearance_mm = max(20.0, $prop_diameter_mm * 0.10);
    // Regular N-axis layout: adjacent motor spacing = wheelbase * sin(pi / N).
    $spacing_factor = sin(pi() / $axis_count);
    if ($spacing_factor <= 0.000001) {
        return 0.0;
    }
    $frame_mm = ($prop_diameter_mm + $tip_clearance_mm) / $spacing_factor;
    return max(250.0, ceil($frame_mm / 10.0) * 10.0);
}

function ee_aero_shape_config($shape, $custom_value) {
    return flyeval_aero_profile($shape, $custom_value);
}

function ee_battery_pack_resistance($profile, $capacity_mah, $series_cells) {
    return flyeval_battery_pack_resistance($profile, $capacity_mah, $series_cells);
}

function ee_voltage_under_load($base_voltage, $cutoff_voltage, $current, $pack_resistance) {
    return flyeval_voltage_under_load($base_voltage, $cutoff_voltage, $current, $pack_resistance);
}

function ee_curve_voltage_key($voltage_s) {
    $value = floatval($voltage_s);
    if (abs($value - round($value)) < 0.000001) {
        return strval(intval(round($value)));
    }
    return rtrim(rtrim(sprintf('%.2f', $value), '0'), '.');
}

function ee_curve_key($brand, $model, $prop, $voltage_s) {
    return trim($brand) . '|' . trim($model) . '|' . trim($prop) . '|' . ee_curve_voltage_key($voltage_s) . 'S';
}

function ee_curve_tables_available() {
    static $available = null;
    if ($available !== null) {
        return $available;
    }
    $sql = "SELECT COUNT(*) AS total FROM information_schema.tables " .
        "WHERE table_schema=DATABASE() AND table_name IN " .
        "('uavprop_curve_lookup','uavprop_curve_scan','uavprop_curve_point')";
    $res = @mysql_query($sql);
    $row = $res ? mysql_fetch_assoc($res) : null;
    $available = $row && intval($row['total']) === 3;
    if ($available) {
        $probe = @mysql_query(
            "SELECT 1 FROM uavprop_curve_lookup l " .
            "INNER JOIN uavprop_curve_scan s ON s.scan_id=l.scan_id " .
            "INNER JOIN uavprop_curve_point p ON p.scan_id=l.scan_id LIMIT 1"
        );
        $available = $probe && mysql_num_rows($probe) === 1;
    }
    return $available;
}

// 曲线数据仅允许来自 MySQL，避免实测源文件进入公网目录。
function ee_load_uavprop_points_from_db($brand, $model, $prop, $voltage_s) {
    if (!ee_curve_tables_available()) {
        return array();
    }
    $curve_key = ee_escape(ee_curve_key($brand, $model, $prop, $voltage_s));
    $voltage_s = floatval($voltage_s);
    $voltage_filter = '';
    if ($voltage_s > 0) {
        $minimum_voltage = $voltage_s * 3.3;
        $maximum_voltage = $voltage_s * 4.5;
        $voltage_filter = " AND (p.voltage_v<=0 OR p.voltage_v BETWEEN " .
            sprintf('%.6F', $minimum_voltage) . " AND " . sprintf('%.6F', $maximum_voltage) . ")";
    }
    $sql = "SELECT p.*,s.source_motor,s.source_prop,s.scan_group,s.reference_voltage_v " .
        "FROM uavprop_curve_lookup l " .
        "INNER JOIN uavprop_curve_scan s ON s.scan_id=l.scan_id " .
        "INNER JOIN uavprop_curve_point p ON p.scan_id=l.scan_id " .
        "WHERE l.curve_key='$curve_key'" . $voltage_filter . " ORDER BY p.point_no";
    $res = @mysql_query($sql);
    if (!$res) {
        return array();
    }

    $points = array();
    while ($row = mysql_fetch_assoc($res)) {
        $thrust_kg = floatval($row['thrust_g']) / 1000.0;
        $rpm = floatval($row['rpm_normalized']);
        if ($rpm <= 0) {
            $rpm = floatval($row['rpm_display']);
        }
        if ($thrust_kg <= 0 || $rpm <= 0) {
            continue;
        }
        $points[] = array(
            'thrust_kg' => $thrust_kg,
            'rpm' => $rpm,
            'torque_nm' => floatval($row['torque_completed_nm']),
            'throttle' => floatval($row['throttle_completed']),
            'current_a' => floatval($row['current_a']),
            'power_w' => floatval($row['power_w']),
            'resistance_mohm' => floatval($row['resistance_mohm']),
            'diameter_in' => floatval($row['diameter_in']),
            'pitch_in' => floatval($row['pitch_in']),
            'blades' => intval($row['blades']),
            'throttle_source' => strtolower(trim($row['throttle_source'])),
            'torque_source' => strtolower(trim($row['torque_source'])),
            'scan_group' => trim($row['scan_group']),
            'scan_reference_voltage' => floatval($row['reference_voltage_v']),
            'source' => 'uavprop_db'
        );
    }
    usort($points, 'ee_sort_points_by_thrust');
    return $points;
}

// 读取曲线索引表中出现过的全部型号规格化键。
function ee_curve_model_keys() {
    static $cache = null;
    if ($cache !== null) {
        return $cache;
    }
    $cache = array();
    if (!ee_curve_tables_available()) {
        return $cache;
    }
    $res = @mysql_query("SELECT DISTINCT motor_brand,motor_model FROM uavprop_curve_lookup");
    if (!$res) {
        return $cache;
    }
    while ($row = mysql_fetch_assoc($res)) {
        $model_key = ee_norm_key($row['motor_model']);
        $brand_model_key = ee_norm_key($row['motor_brand'] . ' ' . $row['motor_model']);
        if ($model_key !== '') { $cache[$model_key] = true; }
        if ($brand_model_key !== '') { $cache[$brand_model_key] = true; }
    }
    return $cache;
}

// 过滤出至少有一个型号命中数据库实测曲线的电机品牌。
function ee_brands_with_curve($table, $brands) {
    $curve_keys = ee_curve_model_keys();
    if (empty($curve_keys) || empty($brands)) {
        return $brands;
    }
    $curve_key_list = array_keys($curve_keys);

    // 一次取出全部 品牌→型号 映射，避免逐品牌多次查询
    $brand_models = array();
    $res = mysql_query("SELECT DISTINCT `MotorBrand`, `MotorModel` FROM $table WHERE `MotorModel` IS NOT NULL AND TRIM(`MotorModel`)<>''");
    if ($res) {
        while ($r = mysql_fetch_assoc($res)) {
            $brand_models[$r['MotorBrand']][] = $r['MotorModel'];
        }
    }

    $keep = array();
    foreach ($brands as $brand) {
        $models = isset($brand_models[$brand]) ? $brand_models[$brand] : array();
        $has_curve = false;
        foreach ($models as $model) {
            $model_key = ee_norm_key($model);
            $brand_model_key = ee_norm_key($brand . ' ' . $model);
            foreach ($curve_key_list as $curve_key) {
                if (($model_key !== '' && strpos($curve_key, $model_key) !== false)
                    || strpos($curve_key, $brand_model_key) !== false) {
                    $has_curve = true;
                    break 2;
                }
            }
        }
        if ($has_curve) {
            $keep[] = $brand;
        }
    }
    return $keep;
}

// 首页评估电机品牌下拉的最终白名单。
// 对已知品牌做预分类，未知品牌再查询曲线索引表：
//   EE_CURVE_BRANDS_YES：已确认有实测曲线，保留；
//   EE_CURVE_BRANDS_NO ：已确认无实测数据，剔除。
// 新品牌会通过 ee_brands_with_curve() 动态查询数据库判定。
function ee_curve_brand_whitelist($table, $all_brands) {
    static $YES = array('T-MOTOR', 'T-MOTOR HOBBY', 'SunnySky', 'Xoar', 'HobbyWing', 'KAIYUE');
    static $NO  = array('JFRC', 'HLY', 'EMAX', 'Daulsky', 'DJI');

    $show = array();
    $unknown = array();
    foreach ($all_brands as $brand) {
        if (in_array($brand, $YES, true)) {
            $show[$brand] = true;
        } elseif (in_array($brand, $NO, true)) {
            // 明确剔除
        } else {
            $unknown[] = $brand; // 名单未覆盖的新品牌，留待动态判定
        }
    }
    if (!empty($unknown)) {
        foreach (ee_brands_with_curve($table, $unknown) as $brand) {
            $show[$brand] = true;
        }
    }

    // 按数据库原始顺序输出，去重
    $out = array();
    foreach ($all_brands as $brand) {
        if (isset($show[$brand])) {
            $out[] = $brand;
        }
    }
    return $out;
}

function ee_load_uavprop_points($brand, $model, $prop, $voltage_s) {
    return ee_load_uavprop_points_from_db($brand, $model, $prop, $voltage_s);
}

function ee_points_are_complete_original($points) {
    $n = count($points);
    if ($n < 40) {
        return false;
    }
    foreach ($points as $point) {
        if ($point['thrust_kg'] <= 0 || $point['rpm'] <= 0 || $point['current_a'] <= 0 || $point['power_w'] <= 0 || $point['torque_nm'] <= 0 || $point['throttle'] <= 0) {
            return false;
        }
        if ($point['torque_source'] !== 'original') {
            return false;
        }
        if (strpos($point['throttle_source'], 'original') !== 0) {
            return false;
        }
    }
    return true;
}

function ee_sort_points_by_thrust($a, $b) {
    if ($a['thrust_kg'] == $b['thrust_kg']) {
        return 0;
    }
    return $a['thrust_kg'] < $b['thrust_kg'] ? -1 : 1;
}

function ee_interp_point($points, $target_thrust_kg) {
    $n = count($points);
    if ($n <= 0) {
        return null;
    }
    if ($target_thrust_kg <= $points[0]['thrust_kg']) {
        $upper = 1;
        while ($upper < $n && abs($points[$upper]['thrust_kg'] - $points[0]['thrust_kg']) <= 0.000001) {
            $upper++;
        }
        if ($upper >= $n) {
            return $points[0];
        }
        return ee_interp_between_points($points[0], $points[$upper], $target_thrust_kg);
    }
    if ($target_thrust_kg >= $points[$n - 1]['thrust_kg']) {
        return $points[$n - 1];
    }
    for ($i = 1; $i < $n; $i++) {
        if ($points[$i]['thrust_kg'] >= $target_thrust_kg) {
            $a = $points[$i - 1];
            $b = $points[$i];
            $span = $b['thrust_kg'] - $a['thrust_kg'];
            $f = abs($span) > 0.000001 ? ($target_thrust_kg - $a['thrust_kg']) / $span : 0.0;
            $out = $a;
            foreach (array('rpm', 'torque_nm', 'throttle', 'current_a', 'power_w', 'resistance_mohm') as $key) {
                $out[$key] = $a[$key] + ($b[$key] - $a[$key]) * $f;
            }
            $out['thrust_kg'] = $target_thrust_kg;
            return $out;
        }
    }
    return $points[$n - 1];
}

function ee_interp_between_points($a, $b, $target_thrust_kg) {
    $span = $b['thrust_kg'] - $a['thrust_kg'];
    $f = abs($span) > 0.000001 ? ($target_thrust_kg - $a['thrust_kg']) / $span : 0.0;
    $out = $a;
    foreach (array('rpm', 'torque_nm', 'throttle', 'current_a', 'power_w', 'resistance_mohm') as $key) {
        $value = $a[$key] + ($b[$key] - $a[$key]) * $f;
        $out[$key] = max(0.0, $value);
    }
    $out['thrust_kg'] = max(0.0, $target_thrust_kg);
    return $out;
}

function ee_max_point($points) {
    if (!count($points)) {
        return null;
    }
    return $points[count($points) - 1];
}

function ee_wind_level($speed) {
    $v = 0.8 * $speed;
    if ($v < 0.2) return 'no ability';
    if ($v <= 1.5) return 0;
    if ($v <= 3.3) return 1;
    if ($v <= 5.4) return 2;
    if ($v <= 7.9) return 3;
    if ($v <= 10.7) return 4;
    if ($v <= 13.8) return 5;
    if ($v <= 17.1) return 6;
    if ($v <= 20.7) return 7;
    if ($v <= 24.4) return 8;
    if ($v <= 28.4) return 9;
    if ($v <= 32.6) return 10;
    if ($v <= 36.9) return 11;
    return 12;
}

function ee_row_reference_voltage($row) {
    $reference_cell_v = isset($row['_reference_cell_v']) ? floatval($row['_reference_cell_v']) : 4.0;
    if ($reference_cell_v <= 0) {
        $reference_cell_v = 4.0;
    }
    return floatval($row['VoltageV']) * $reference_cell_v;
}

function ee_corrected_max_thrust($row, $air_density, $calc_voltage) {
    $rho0 = 1.293;
    $kv = floatval($row['MotorKV']);
    $voltage_s = floatval($row['VoltageV']);
    $db_voltage = ee_row_reference_voltage($row);
    $active_voltage = $calc_voltage > 0 ? $calc_voltage : $db_voltage;
    $max_speed = floatval($row['MaxSpeed']);
    $max_thrust_kg = floatval($row['MaxThrustKg']) / 1000.0;

    if ($kv <= 0 || $db_voltage <= 0 || $active_voltage <= 0 || $max_speed <= 0 || $max_thrust_kg <= 0 || $air_density <= 0) {
        return array($max_thrust_kg, 0.0, 0.0, $max_speed);
    }

    $ke = 0.97 / $kv;
    $kn = ($db_voltage - $ke * $max_speed) / $rho0 / $max_speed / $max_speed;
    if ($kn <= 0) {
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

function ee_current_single_at_thrust($row, $thrust, $air_density, $active_voltage, $reference_voltage) {
    $rho0 = 1.293;
    $max_current = floatval($row['MaxCurrent']);
    $reference_max_thrust = floatval($row['MaxThrustKg']) / 1000.0;
    $p2 = floatval($row['tKgiAp2']);
    $p1 = floatval($row['tKgiAp1']);
    $p0 = floatval($row['tKgiAp0']);

    if ($thrust <= 0 || $air_density <= 0 || $active_voltage <= 0 || $reference_voltage <= 0 || $reference_max_thrust <= 0) {
        return 0.0;
    }

    $reference_thrust = $thrust * $rho0 / $air_density;
    if ($p0 < 0.00001 && $p1 < 0.00001) {
        $ratio = $reference_thrust / $reference_max_thrust;
        $reference_current = $ratio * $ratio * ($max_current - 0.6) + 0.6;
    } else {
        $reference_current = $reference_thrust * $reference_thrust * $p2 + $reference_thrust * $p1 + $p0;
    }

    return flyeval_reference_current_to_active(max(0.0, $reference_current), $active_voltage, $reference_voltage);
}

function ee_hover_current($row, $hover_thrust, $true_max_thrust, $air_density, $ke, $kn, $nmax1, $num_motors, $aux_current, $db_voltage, $calc_voltage) {
    if ($hover_thrust <= 0 || $num_motors <= 0) {
        return array(0.0, 0.0);
    }
    $single = ee_current_single_at_thrust($row, $hover_thrust, $air_density, $calc_voltage, $db_voltage);
    return array($single * $num_motors + $aux_current, $single);
}

function ee_thrust_coefficient($row) {
    $coefficient = isset($row['truCoef']) ? floatval($row['truCoef']) : 1.0;
    return $coefficient > 0 ? $coefficient : 1.0;
}

function ee_hover_throttle_pct($hover_thrust, $true_max_thrust, $air_density, $ke, $kn, $nmax1, $calc_voltage) {
    if ($hover_thrust <= 0 || $true_max_thrust <= 0 || $calc_voltage <= 0 || $nmax1 <= 0) {
        return null;
    }
    $gama = $hover_thrust / $true_max_thrust;
    if ($gama <= 0) {
        return null;
    }
    $n_hover = $nmax1 * sqrt($gama);
    $required_voltage = $ke * $n_hover + $air_density * $kn * $n_hover * $n_hover;
    if ($required_voltage <= 0) {
        return null;
    }
    $throttle = $required_voltage / $calc_voltage;
    if ($throttle < 0) {
        $throttle = 0;
    }
    return $throttle * 100.0;
}

function ee_formula_thrust_at_throttle($row, $throttle, $air_density, $calc_voltage) {
    $throttle = min(1.0, max(0.0, floatval($throttle)));
    list($true_max_thrust, $ke, $kn, $nmax1) = ee_corrected_max_thrust($row, $air_density, $calc_voltage);
    if ($true_max_thrust <= 0 || $throttle <= 0) {
        return 0.0;
    }
    $target_voltage = $calc_voltage * $throttle;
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

function ee_interp_point_by_throttle($points, $target_throttle) {
    $valid = array();
    foreach ($points as $point) {
        $throttle = floatval($point['throttle']);
        if ($throttle > 1.5) {
            $throttle = $throttle / 100.0;
        }
        if ($throttle <= 0 || $point['thrust_kg'] <= 0) {
            continue;
        }
        $point['_throttle_norm'] = $throttle;
        $valid[] = $point;
    }
    $n = count($valid);
    if ($n <= 0) {
        return null;
    }
    usort($valid, function($a, $b) {
        if ($a['_throttle_norm'] == $b['_throttle_norm']) {
            return 0;
        }
        return $a['_throttle_norm'] < $b['_throttle_norm'] ? -1 : 1;
    });
    if ($target_throttle <= $valid[0]['_throttle_norm']) {
        return $valid[0];
    }
    if ($target_throttle >= $valid[$n - 1]['_throttle_norm']) {
        return $valid[$n - 1];
    }
    for ($i = 1; $i < $n; $i++) {
        if ($valid[$i]['_throttle_norm'] >= $target_throttle) {
            $a = $valid[$i - 1];
            $b = $valid[$i];
            $span = $b['_throttle_norm'] - $a['_throttle_norm'];
            $f = abs($span) > 0.000001 ? ($target_throttle - $a['_throttle_norm']) / $span : 0.0;
            $out = $a;
            foreach (array('thrust_kg', 'rpm', 'torque_nm', 'current_a', 'power_w') as $key) {
                $out[$key] = max(0.0, $a[$key] + ($b[$key] - $a[$key]) * $f);
            }
            $out['throttle'] = $target_throttle;
            return $out;
        }
    }
    return $valid[$n - 1];
}

function ee_single_thrust_at_throttle_from_points($row, $throttle, $air_density, $calc_voltage, $points) {
    $formula = ee_formula_thrust_at_throttle($row, $throttle, $air_density, $calc_voltage);
    if (!$points || !count($points)) {
        return $formula;
    }
    $db_voltage = ee_row_reference_voltage($row);
    $reference_throttle = flyeval_equivalent_reference_throttle($throttle, $calc_voltage, $db_voltage);
    $density_ratio = $air_density > 0 ? $air_density / 1.293 : 1.0;
    list($true_max_thrust) = ee_corrected_max_thrust($row, $air_density, $calc_voltage);

    $min_meas = 1.0;
    $max_meas = 0.0;
    foreach ($points as $p) {
        $t = floatval($p['throttle']);
        if ($t > 1.5) { $t = $t / 100.0; }
        if ($t > 0 && $p['thrust_kg'] > 0 && $t < $min_meas) { $min_meas = $t; }
        if ($t > 0 && $p['thrust_kg'] > 0 && $t > $max_meas) { $max_meas = $t; }
    }

    // Voltage stretches the throttle axis: u_ref = u_active * Vactive / Vref.
    // Outside measured coverage, scale the physical fit at the nearest edge.
    if (($reference_throttle < $min_meas || $reference_throttle > $max_meas) && $max_meas > 0) {
        $edge_throttle = $reference_throttle < $min_meas ? $min_meas : $max_meas;
        $edge = ee_interp_point_by_throttle($points, $edge_throttle);
        $edge_meas = ($edge && $edge['thrust_kg'] > 0) ? ($edge['thrust_kg'] * $density_ratio) : 0.0;
        if ($true_max_thrust > 0) { $edge_meas = min($edge_meas, $true_max_thrust); }
        $edge_active_throttle = $calc_voltage > 0 ? $edge_throttle * $db_voltage / $calc_voltage : $edge_throttle;
        $edge_formula = ee_formula_thrust_at_throttle($row, $edge_active_throttle, $air_density, $calc_voltage);
        $scale = ($edge_formula > 0.000001) ? ($edge_meas / $edge_formula) : 1.0;
        $estimated = max(0.0, $formula * $scale);
        return $true_max_thrust > 0 ? min($estimated, $true_max_thrust) : $estimated;
    }

    $point = ee_interp_point_by_throttle($points, $reference_throttle);
    if (!$point || $point['thrust_kg'] <= 0) {
        return $formula;
    }
    $measured_estimate = $point['thrust_kg'] * $density_ratio;
    if ($true_max_thrust > 0) {
        $measured_estimate = min($measured_estimate, $true_max_thrust);
    }
    return max(0.0, $measured_estimate);
}

function ee_single_propulsion_point_at_throttle($row, $throttle, $air_density, $active_voltage, $points) {
    $thrust = ee_single_thrust_at_throttle_from_points($row, $throttle, $air_density, $active_voltage, $points);
    $reference_voltage = ee_row_reference_voltage($row);
    $current = ee_current_single_at_thrust($row, $thrust, $air_density, $active_voltage, $reference_voltage);
    $source = 'formula';

    if ($points && count($points)) {
        $bounds = ee_curve_measured_bounds($points);
        $reference_throttle = flyeval_equivalent_reference_throttle($throttle, $active_voltage, $reference_voltage);
        if ($bounds[0] !== null && $bounds[1] !== null &&
            $reference_throttle >= $bounds[0] - 0.000001 && $reference_throttle <= $bounds[1] + 0.000001) {
            $point = ee_interp_point_by_throttle($points, $reference_throttle);
            if ($point && floatval($point['current_a']) > 0) {
                $current = flyeval_reference_current_to_active($point['current_a'], $active_voltage, $reference_voltage);
                $source = 'curve';
            }
        }
    }

    return array(
        'thrust_kg' => max(0.0, $thrust),
        'current_a' => max(0.0, $current),
        'source' => $source
    );
}

function ee_operating_point_at_throttle($row, $throttle, $air_density, $base_voltage, $cutoff_voltage, $pack_resistance, $points, $num_motors, $aux_current) {
    $active_voltage = max(floatval($cutoff_voltage), floatval($base_voltage));
    $point = array('thrust_kg' => 0.0, 'current_a' => 0.0, 'source' => 'formula');
    $total_current = max(0.0, floatval($aux_current));

    for ($i = 0; $i < 12; $i++) {
        $point = ee_single_propulsion_point_at_throttle($row, $throttle, $air_density, $active_voltage, $points);
        $total_current = $point['current_a'] * max(1, intval($num_motors)) + max(0.0, floatval($aux_current));
        $next_voltage = ee_voltage_under_load($base_voltage, $cutoff_voltage, $total_current, $pack_resistance);
        if (abs($next_voltage - $active_voltage) < 0.001) {
            $active_voltage = $next_voltage;
            break;
        }
        $active_voltage = ($active_voltage + $next_voltage) / 2.0;
    }

    $point = ee_single_propulsion_point_at_throttle($row, $throttle, $air_density, $active_voltage, $points);
    $total_current = $point['current_a'] * max(1, intval($num_motors)) + max(0.0, floatval($aux_current));
    return array(
        'thrust_kg' => $point['thrust_kg'],
        'current_a' => $point['current_a'],
        'total_current_a' => $total_current,
        'voltage_v' => $active_voltage,
        'source' => $point['source']
    );
}

// 直接对页面绘制使用的同一条曲线反解油门，确保悬停点同时落在曲线与 mg 水平线上。
function ee_hover_throttle_from_curve($row, $target_thrust, $air_density, $calc_voltage, $points) {
    if ($target_thrust <= 0 || $calc_voltage <= 0) {
        return null;
    }
    list($max_thrust) = ee_corrected_max_thrust($row, $air_density, $calc_voltage);
    $thrust_at = flyeval_hover_thrust_curve(
        $points, $air_density, $calc_voltage, ee_row_reference_voltage($row), $max_thrust,
        function ($throttle) use ($row, $air_density, $calc_voltage) {
            return ee_formula_thrust_at_throttle($row, $throttle, $air_density, $calc_voltage);
        }
    );
    if ($thrust_at(1.0) <= 0) {
        return null;
    }
    $throttle = flyeval_hover_throttle_fraction($thrust_at, $target_thrust);
    return $throttle === null ? 100.0 : $throttle * 100.0;
}

function ee_curve_point_throttle($point) {
    $throttle = floatval(isset($point['throttle']) ? $point['throttle'] : 0.0);
    return $throttle > 1.5 ? $throttle / 100.0 : $throttle;
}

function ee_curve_measured_bounds($points) {
    $minimum = 1.0;
    $maximum = 0.0;
    foreach ($points as $point) {
        $throttle = ee_curve_point_throttle($point);
        if ($throttle <= 0 || floatval($point['thrust_kg']) <= 0) { continue; }
        $minimum = min($minimum, $throttle);
        $maximum = max($maximum, $throttle);
    }
    return $maximum > 0 ? array($minimum, $maximum) : array(null, null);
}

function ee_curve_correct_measured_thrust($row, $raw_thrust, $air_density, $calc_voltage) {
    $density_ratio = $air_density > 0 ? $air_density / 1.293 : 1.0;
    $corrected = max(0.0, floatval($raw_thrust)) * $density_ratio;
    list($true_max_thrust) = ee_corrected_max_thrust($row, $air_density, $calc_voltage);
    return $true_max_thrust > 0 ? min($corrected, $true_max_thrust) : $corrected;
}

function ee_curve_measured_thrust($row, $throttle, $air_density, $calc_voltage, $points, $bounds) {
    if (!$points || !count($points) || $bounds[0] === null || $bounds[1] === null) { return null; }
    $db_voltage = ee_row_reference_voltage($row);
    $reference_throttle = flyeval_equivalent_reference_throttle($throttle, $calc_voltage, $db_voltage);
    if ($reference_throttle < $bounds[0] - 0.000001 || $reference_throttle > $bounds[1] + 0.000001) { return null; }
    $point = ee_interp_point_by_throttle($points, $reference_throttle);
    if (!$point || floatval($point['thrust_kg']) <= 0) { return null; }
    return ee_curve_correct_measured_thrust($row, $point['thrust_kg'], $air_density, $calc_voltage);
}

function ee_curve_fit_metrics($row, $air_density, $calc_voltage, $points) {
    if (!$points || !count($points)) { return array(1.0, null); }
    $sum_model_sq = 0.0;
    $sum_model_measured = 0.0;
    $samples = array();
    $db_voltage = ee_row_reference_voltage($row);
    foreach ($points as $point) {
        $reference_throttle = ee_curve_point_throttle($point);
        $active_throttle = $calc_voltage > 0 ? $reference_throttle * $db_voltage / $calc_voltage : $reference_throttle;
        if ($active_throttle <= 0 || $active_throttle > 1.0 || floatval($point['thrust_kg']) <= 0) { continue; }
        $model = ee_formula_thrust_at_throttle($row, $active_throttle, $air_density, $calc_voltage);
        $measured = ee_curve_correct_measured_thrust($row, $point['thrust_kg'], $air_density, $calc_voltage);
        if ($model <= 0 || $measured <= 0) { continue; }
        $sum_model_sq += $model * $model;
        $sum_model_measured += $model * $measured;
        $samples[] = array($model, $measured);
    }
    $scale = $sum_model_sq > 0.000001 ? $sum_model_measured / $sum_model_sq : 1.0;
    $scale = min(10.0, max(0.1, $scale));
    if (!count($samples)) { return array($scale, null); }

    list($true_max_thrust) = ee_corrected_max_thrust($row, $air_density, $calc_voltage);
    $sum_error_sq = 0.0;
    $sum_measured = 0.0;
    foreach ($samples as $sample) {
        $fitted = $sample[0] * $scale;
        if ($true_max_thrust > 0) { $fitted = min($fitted, $true_max_thrust); }
        $error = $fitted - $sample[1];
        $sum_error_sq += $error * $error;
        $sum_measured += $sample[1];
    }
    $mean_measured = $sum_measured / count($samples);
    $rmse = sqrt($sum_error_sq / count($samples));
    $rmse_pct = $mean_measured > 0.000001 ? $rmse / $mean_measured * 100.0 : null;
    return array($scale, $rmse_pct);
}

function ee_curve_fitted_thrust($row, $throttle, $air_density, $calc_voltage, $scale) {
    $fitted = ee_formula_thrust_at_throttle($row, $throttle, $air_density, $calc_voltage) * $scale;
    list($true_max_thrust) = ee_corrected_max_thrust($row, $air_density, $calc_voltage);
    if ($true_max_thrust > 0) { $fitted = min($fitted, $true_max_thrust); }
    return max(0.0, $fitted);
}

function ee_single_thrust_at_throttle($row, $throttle, $air_density, $calc_voltage, $use_curve) {
    if (!$use_curve) {
        return ee_formula_thrust_at_throttle($row, $throttle, $air_density, $calc_voltage);
    }
    $points = ee_load_uavprop_points($row['MotorBrand'], $row['MotorModel'], $row['PropModel'], floatval($row['VoltageV']));
    return ee_single_thrust_at_throttle_from_points($row, $throttle, $air_density, $calc_voltage, $points);
}

function ee_fetch_rows($table, $where) {
    $rows = array();
    $sql = "SELECT * FROM $table WHERE $where";
    $res = mysql_query($sql);
    if (!$res) {
        ee_json(array('success' => false, 'message' => mysql_error()));
    }
    while ($row = mysql_fetch_assoc($res)) {
        $rows[] = $row;
    }
    return $rows;
}

function ee_grouped_throttle_ranges($table, $group_field, $where) {
    $rows = ee_fetch_rows($table, $where);
    $air_density = ee_air_density(0, 25);
    $ranges = array();
    foreach ($rows as $row) {
        $key = isset($row[$group_field]) ? $row[$group_field] : '';
        if ($key === '') {
            continue;
        }
        $calc_voltage = floatval($row['VoltageV']) * 4.0;
        $thrust = ee_single_thrust_at_throttle($row, 0.5, $air_density, $calc_voltage, false);
        if ($thrust <= 0) {
            continue;
        }
        if (!isset($ranges[$key])) {
            $ranges[$key] = array('min_kg' => $thrust, 'max_kg' => $thrust);
        } else {
            $ranges[$key]['min_kg'] = min($ranges[$key]['min_kg'], $thrust);
            $ranges[$key]['max_kg'] = max($ranges[$key]['max_kg'], $thrust);
        }
    }
    foreach ($ranges as $key => $range) {
        $ranges[$key] = array(
            'min_kg' => round($range['min_kg'], 2),
            'max_kg' => round($range['max_kg'], 2)
        );
    }
    return $ranges;
}

function ee_weight_limit_by_current($row, $low, $high, $air_density, $ke, $kn, $nmax1, $num_motors, $aux_current, $db_voltage, $calc_voltage, $coaxial_eff) {
    $max_current = floatval($row['MaxCurrent']);
    $tru_coef = ee_thrust_coefficient($row);
    if ($max_current <= 0 || $high <= $low) {
        return $high;
    }
    for ($i = 0; $i < 32; $i++) {
        $mid = ($low + $high) / 2.0;
        $hover_thrust = $mid / $num_motors / $tru_coef / $coaxial_eff;
        list($_total, $single) = ee_hover_current($row, $hover_thrust, floatval($row['_true_max_thrust']), $air_density, $ke, $kn, $nmax1, $num_motors, $aux_current, $db_voltage, $calc_voltage);
        if ($single > $max_current * 0.8) {
            $high = $mid;
        } else {
            $low = $mid;
        }
    }
    return $low;
}

function ee_weight_limit_by_throttle($row, $low, $high, $air_density, $ke, $kn, $nmax1, $num_motors, $calc_voltage, $coaxial_eff) {
    $tru_coef = ee_thrust_coefficient($row);
    if ($high <= $low) {
        return $high;
    }
    for ($i = 0; $i < 32; $i++) {
        $mid = ($low + $high) / 2.0;
        $hover_thrust = $mid / $num_motors / $tru_coef / $coaxial_eff;
        $throttle = ee_hover_throttle_pct($hover_thrust, floatval($row['_true_max_thrust']), $air_density, $ke, $kn, $nmax1, $calc_voltage);
        if ($throttle !== null && $throttle > 80) {
            $high = $mid;
        } else {
            $low = $mid;
        }
    }
    return $low;
}

$sqltool = new sqltool();
$action = isset($_REQUEST['action']) ? $_REQUEST['action'] : 'meta';
if ($action === 'health') {
    ee_json(array(
        'success' => true,
        'curve_database_available' => ee_curve_tables_available()
    ));
}
$table = ee_table_name();

if ($action === 'meta') {
    // db=9「全部数据库」：返回表内全部品牌（含无实测曲线者，其结果将由前端标注为「估算」）。
    // 其余（实测库）：仅返回具备真实实测曲线数据的品牌白名单——无实测数据的品牌不出现在下拉中。
    // 品牌和组合白名单来自配置与 MySQL 曲线索引。
    $db = isset($_REQUEST['db']) ? $_REQUEST['db'] : '0';
    // db=9「全部数据库」→ 表内全部品牌；否则（实测库，默认）→ 只返回有实测组合的品牌（组合级白名单）。
    $brands = ($db === '9') ? ee_distinct($table, 'MotorBrand') : shice_combo_brands();
    ee_json(array(
        'success' => true,
        'brands' => $brands,
        'voltages' => ee_distinct($table, 'VoltageV')
    ));
}

if ($action === 'models') {
    $rawbrand = isset($_REQUEST['brand']) ? $_REQUEST['brand'] : '';
    $brand = ee_escape($rawbrand);
    $db = isset($_REQUEST['db']) ? $_REQUEST['db'] : '0';
    $models = ee_distinct($table, 'MotorModel', "`MotorBrand`='$brand'");
    if ($db !== '9') {
        // 实测模式（默认）：只保留有实测曲线的型号（组合级实测清单）
        $models = array_values(array_intersect($models, shice_combo_models_of($rawbrand)));
    }
    ee_json(array(
        'success' => true,
        'models' => $models,
        'ranges' => ee_grouped_throttle_ranges($table, 'MotorModel', "`MotorBrand`='$brand'")
    ));
}

if ($action === 'voltages') {
    $brand = ee_escape(isset($_REQUEST['brand']) ? $_REQUEST['brand'] : '');
    $model = ee_escape(isset($_REQUEST['model']) ? $_REQUEST['model'] : '');
    $prop = ee_escape(isset($_REQUEST['prop']) ? $_REQUEST['prop'] : '');
    $where = "`MotorBrand`='$brand' AND `MotorModel`='$model' AND `PropModel`='$prop'";
    ee_json(array(
        'success' => true,
        'voltages' => ee_distinct($table, 'VoltageV', $where),
        'ranges' => ee_grouped_throttle_ranges($table, 'VoltageV', $where)
    ));
}

if ($action === 'props') {
    $rawbrand = isset($_REQUEST['brand']) ? $_REQUEST['brand'] : '';
    $rawmodel = isset($_REQUEST['model']) ? $_REQUEST['model'] : '';
    $brand = ee_escape($rawbrand);
    $model = ee_escape($rawmodel);
    $db = isset($_REQUEST['db']) ? $_REQUEST['db'] : '0';
    $where = "`MotorBrand`='$brand' AND `MotorModel`='$model'";
    $props = ee_distinct($table, 'PropModel', $where);
    if ($db !== '9') {
        // 实测模式（默认）：只保留该型号下有实测曲线的桨（组合级实测清单）
        $props = array_values(array_intersect($props, shice_combo_props_of($rawbrand, $rawmodel)));
    }
    ee_json(array(
        'success' => true,
        'props' => $props,
        'ranges' => ee_grouped_throttle_ranges($table, 'PropModel', $where)
    ));
}

if ($action === 'esc') {
    $brand = ee_escape(isset($_REQUEST['brand']) ? $_REQUEST['brand'] : '');
    $model = ee_escape(isset($_REQUEST['model']) ? $_REQUEST['model'] : '');
    $voltage = ee_escape(isset($_REQUEST['voltage']) ? $_REQUEST['voltage'] : '');
    $prop = ee_escape(isset($_REQUEST['prop']) ? $_REQUEST['prop'] : '');
    $sql = "SELECT RecESC FROM $table WHERE `MotorBrand`='$brand' AND `MotorModel`='$model' AND `VoltageV`='$voltage' AND `PropModel`='$prop' LIMIT 1";
    $res = mysql_query($sql);
    $row = $res ? mysql_fetch_assoc($res) : null;
    ee_json(array('success' => true, 'esc' => $row ? $row['RecESC'] : ''));
}

if ($action !== 'calculate' && $action !== 'estimate_range' && $action !== 'thrust_range' && $action !== 'thrust_curve') {
    ee_json(array('success' => false, 'message' => 'Unknown action'));
}

$brand = ee_escape(isset($_POST['brand']) ? $_POST['brand'] : '');
$model = ee_escape(isset($_POST['model']) ? $_POST['model'] : '');
$voltage = ee_escape(isset($_POST['voltage']) ? $_POST['voltage'] : '');
$prop = ee_escape(isset($_POST['prop']) ? $_POST['prop'] : '');

$sql = "SELECT * FROM $table WHERE `MotorBrand`='$brand' AND `MotorModel`='$model' AND `VoltageV`='$voltage' AND `PropModel`='$prop' LIMIT 1";
$res = mysql_query($sql);
$row = $res ? mysql_fetch_assoc($res) : null;
if (!$row) {
    ee_json(array('success' => false, 'message' => '没有找到对应的动力组合。'));
}

$frame = isset($_POST['frame']) ? $_POST['frame'] : 'QUAD';
$weight_mode = intval(ee_float(isset($_POST['weight_mode']) ? $_POST['weight_mode'] : 0, 0));
$weight_value = ee_float(isset($_POST['weight']) ? $_POST['weight'] : 1.5, 1.5);
$battery_capacity = ee_float(isset($_POST['battery_capacity']) ? $_POST['battery_capacity'] : 5000, 5000);
$battery_type = flyeval_normalize_battery_type(isset($_POST['battery_type']) ? $_POST['battery_type'] : 'lipo');
$battery_profile = ee_battery_profile($battery_type);
$row['_reference_cell_v'] = flyeval_battery_reference_cell_v($battery_profile);
$battery_weight_raw = isset($_POST['battery_weight']) ? trim($_POST['battery_weight']) : '';
$battery_weight_input = ee_float($battery_weight_raw, 0);
$usable_ratio = flyeval_battery_usable_ratio($battery_profile);
$altitude = ee_float(isset($_POST['altitude']) ? $_POST['altitude'] : 0, 0);
$temperature = ee_float(isset($_POST['temperature']) ? $_POST['temperature'] : 25, 25);
$aux_current = ee_float(isset($_POST['aux_current']) ? $_POST['aux_current'] : 0.6, 0.6);
$frame_size_input = ee_float(isset($_POST['frame_size_mm']) ? $_POST['frame_size_mm'] : 0, 0);
$aero_shape_input = isset($_POST['aero_shape']) ? $_POST['aero_shape'] : '2';
$aero_custom_input = isset($_POST['aero_custom']) ? $_POST['aero_custom'] : '';
$aero_config = ee_aero_shape_config($aero_shape_input, $aero_custom_input);

$frame_map = array(
    'TRI' => array(3, 1, 1.0),
    'Y6A' => array(3, 2, 0.8),
    'QUAD' => array(4, 1, 1.0),
    'HEXA' => array(6, 1, 1.0),
    'OCTO_QUAD' => array(4, 2, 0.8),
    'OCTO' => array(8, 1, 1.0)
);
if (!isset($frame_map[$frame])) {
    $frame = 'QUAD';
}
$axes = $frame_map[$frame][0];
$props_per_axis = $frame_map[$frame][1];
$coaxial_eff = $frame_map[$frame][2];
$num_motors = $axes * $props_per_axis;

$mass_single = floatval($row['MassMotPropESC']);
$voltage_s = floatval($row['VoltageV']);
$tru_coef = ee_thrust_coefficient($row);
$power_combo_factor = $props_per_axis == 1 ? 1.05 : 1.1;
$power_combo_mass_total = $mass_single * $num_motors * $power_combo_factor;
$battery_voltage_nominal = $voltage_s * floatval($battery_profile['nominal_cell_v']);
$battery_voltage_calc = $voltage_s * floatval($battery_profile['calc_cell_v']);
$battery_voltage_full = $voltage_s * floatval($battery_profile['full_cell_v']);
$battery_voltage_db = ee_row_reference_voltage($row);
$voltage_ratio = $battery_voltage_db > 0 ? $battery_voltage_calc / $battery_voltage_db : 1.0;
$pow_den = floatval($battery_profile['energy_density_whkg']);
$battery_mass_est = $pow_den > 0 ? ($battery_capacity / 1000.0) * $battery_voltage_nominal / $pow_den : 0.0;
$battery_mass = $battery_weight_input > 0 ? $battery_weight_input : $battery_mass_est;
$battery_mass_source = $battery_weight_input > 0 ? '手动输入' : '按能量密度估算';
$power_mass_total = $power_combo_mass_total + $battery_mass;
$implicit_frame_mass = null;
$weight_mode_label = '整机重量（含全部部件）';

if ($weight_mode === 1) {
    $total_weight = ($weight_value + $power_combo_mass_total + $battery_mass) / 0.84;
    $implicit_frame_mass = $total_weight * 0.16;
    $weight_mode_label = '负载重量（不含动力系统和机架）';
} elseif ($weight_mode === 2) {
    $total_weight = $weight_value + $power_combo_mass_total + $battery_mass;
    $implicit_frame_mass = null;
    $weight_mode_label = '机架+负载重量（不含动力系统）';
} else {
    $total_weight = $weight_value;
}

if ($action === 'thrust_range') {
    $air_density = ee_air_density($altitude, $temperature);
    $uavprop_points_for_range = ee_load_uavprop_points($row['MotorBrand'], $row['MotorModel'], $row['PropModel'], floatval($row['VoltageV']));
    $low_single = ee_single_thrust_at_throttle_from_points($row, 0.5, $air_density, $battery_voltage_full, $uavprop_points_for_range);
    $high_single = ee_single_thrust_at_throttle_from_points($row, 0.8, $air_density, $battery_voltage_full, $uavprop_points_for_range);
    $factor = $num_motors * $tru_coef * $coaxial_eff;
    $low_total = $low_single * $factor;
    $high_total = $high_single * $factor;
    if ($high_total < $low_total) {
        $tmp = $low_total;
        $low_total = $high_total;
        $high_total = $tmp;
    }
    ee_json(array(
        'success' => true,
        'range' => array(
            'min_kg' => round(max(0.0, $low_total), 2),
            'max_kg' => round(max(0.0, $high_total), 2),
            'min_throttle_pct' => 50,
            'max_throttle_pct' => 80,
            'scope' => 'total'
        )
    ));
}

if ($action === 'thrust_curve') {
    // 油门-拉力曲线采样（0~100% 共 21 点，单桨）：UAVProp-10K 实测点插值优先，缺测点回退解析公式。
    // 同时返回整机换算系数，前端可据此绘制整机总拉力曲线（单桨值 × factor）。
    $air_density = ee_air_density($altitude, $temperature);
    $curve_points = ee_load_uavprop_points($row['MotorBrand'], $row['MotorModel'], $row['PropModel'], floatval($row['VoltageV']));
    $measured_bounds = ee_curve_measured_bounds($curve_points);
    $active_bound_scale = $battery_voltage_calc > 0 ? $battery_voltage_db / $battery_voltage_calc : 1.0;
    $measured_min_pct = $measured_bounds[0] === null ? 0 : round(min(1.0, max(0.0, $measured_bounds[0] * $active_bound_scale)) * 100.0, 2);
    $measured_max_pct = $measured_bounds[1] === null ? 0 : round(min(1.0, max(0.0, $measured_bounds[1] * $active_bound_scale)) * 100.0, 2);
    list($fit_scale, $fit_rmse_pct) = ee_curve_fit_metrics($row, $air_density, $battery_voltage_calc, $curve_points);
    $samples = array();
    $measured_samples = array();
    $fitted_samples = array();
    for ($i = 0; $i <= 20; $i++) {
        $sigma = $i / 20.0;
        $thrust_kg = ee_single_thrust_at_throttle_from_points($row, $sigma, $air_density, $battery_voltage_calc, $curve_points);
        $measured_thrust = ee_curve_measured_thrust($row, $sigma, $air_density, $battery_voltage_calc, $curve_points, $measured_bounds);
        $fitted_thrust = ee_curve_fitted_thrust($row, $sigma, $air_density, $battery_voltage_calc, $fit_scale);
        $samples[] = array(
            'throttle_pct' => $i * 5,
            'thrust_kg' => round(max(0.0, $thrust_kg), 3)
        );
        if ($measured_thrust !== null) {
            $measured_samples[] = array(
                'throttle_pct' => $i * 5,
                'thrust_kg' => round(max(0.0, $measured_thrust), 3)
            );
        }
        $fitted_samples[] = array(
            'throttle_pct' => $i * 5,
            'thrust_kg' => round(max(0.0, $fitted_thrust), 3)
        );
    }
    $total_factor = $num_motors * $tru_coef * $coaxial_eff;
    ee_json(array(
        'success' => true,
        'curve' => array(
            'points' => $samples,
            'measured_points' => $measured_samples,
            'fitted_points' => $fitted_samples,
            'total_factor' => round($total_factor, 4),
            'num_motors' => $num_motors,
            'coaxial_eff' => $coaxial_eff,
            'source' => ($curve_points && count($curve_points)) ? 'uavprop_db' : 'formula',
            'measured_min_pct' => $measured_min_pct,
            'measured_max_pct' => $measured_max_pct,
            'fit_scale' => round($fit_scale, 4),
            'fit_rmse_pct' => $fit_rmse_pct === null ? null : round($fit_rmse_pct, 2),
            'reference_voltage_v' => round($battery_voltage_db, 3),
            'active_voltage_v' => round($battery_voltage_calc, 3),
            'full_reference_throttle_pct' => round(flyeval_equivalent_reference_throttle(1.0, $battery_voltage_calc, $battery_voltage_db) * 100.0, 2),
            'total_weight_kg' => round($total_weight, 2)
        )
    ));
}

if ($action === 'estimate_range') {
    if ($battery_capacity <= 0) {
        ee_json(array('success' => false, 'message' => '请输入有效的电池容量。'));
    }
    if ($battery_weight_raw !== '' && $battery_weight_input <= 0) {
        ee_json(array('success' => false, 'message' => '电池重量可以不填；如果填写，请输入有效重量。'));
    }

    $air_density = ee_air_density($altitude, $temperature);
    list($calc_max_thrust, $ke, $kn, $nmax1) = ee_corrected_max_thrust($row, $air_density, $battery_voltage_calc);
    list($true_max_thrust) = ee_corrected_max_thrust($row, $air_density, $battery_voltage_full);
    $row['_true_max_thrust'] = $calc_max_thrust;
    $max_total_thrust = $true_max_thrust * $num_motors * $tru_coef * $coaxial_eff;
    $limit_by_thrust = $max_total_thrust > 0 ? $max_total_thrust / 1.2 : 0;
    $limit_by_current = ee_weight_limit_by_current($row, 0, max($limit_by_thrust, 0), $air_density, $ke, $kn, $nmax1, $num_motors, $aux_current, $battery_voltage_db, $battery_voltage_calc, $coaxial_eff);
    $limit_by_throttle = ee_weight_limit_by_throttle($row, 0, max($limit_by_thrust, 0), $air_density, $ke, $kn, $nmax1, $num_motors, $battery_voltage_calc, $coaxial_eff);
    $max_total_recommended = min($limit_by_thrust, $limit_by_current, $limit_by_throttle);
    if ($max_total_recommended <= 0) {
        ee_json(array('success' => false, 'message' => '该组合无法估算有效重量范围。'));
    }

    if ($weight_mode === 1) {
        $min_input = 0.0;
        $max_input = max(0.0, $max_total_recommended * 0.84 - $power_combo_mass_total - $battery_mass);
        $range_label = '预计负载重量';
    } elseif ($weight_mode === 2) {
        $min_input = $power_mass_total > 0 ? $power_mass_total * 0.16 / 0.84 : 0.0;
        $max_input = max(0.0, $max_total_recommended - $power_combo_mass_total - $battery_mass);
        $range_label = '预计机架+负载重量';
    } else {
        $min_input = max(0.0, $power_mass_total);
        $max_input = $max_total_recommended;
        $range_label = '预计整机重量';
    }

    // 推荐一个「范围内合理」的默认整机重量：按目标满油门推重比(约 2:1)反推总重，
    // 使悬停有充足余量又不至于过轻；再夹到 [动力系统自重, 最大可举升重量] 内。
    $tw_target = 2.0;
    $recommend_total = $tw_target > 0 ? $max_total_thrust / $tw_target : $max_total_recommended;
    $recommend_total = min($recommend_total, $max_total_recommended);
    $recommend_total = max($recommend_total, $power_mass_total);
    // 按当前重量口径换算为输入框应显示的值
    if ($weight_mode === 1) {
        $recommend_input = $recommend_total * 0.84 - $power_combo_mass_total - $battery_mass;
    } elseif ($weight_mode === 2) {
        $recommend_input = $recommend_total - $power_combo_mass_total - $battery_mass;
    } else {
        $recommend_input = $recommend_total;
    }
    // 夹进该口径的有效区间，避免落到范围外触发告警
    $recommend_input = max($min_input, min($recommend_input, $max_input));
    $recommended_frame_mm = ee_estimate_frame_mm($row, $axes);

    ee_json(array(
        'success' => true,
        'range' => array(
            'label' => $range_label,
            'min_kg' => round($min_input, 2),
            'max_kg' => round(max($min_input, $max_input), 2),
            'recommend_kg' => round($recommend_input, 1),
            'recommended_frame_mm' => round($recommended_frame_mm),
            'max_total_weight_kg' => round($max_total_recommended, 2),
            'power_mass_kg' => round($power_mass_total, 2),
            'battery_mass_kg' => round($battery_mass, 2)
        )
    ));
}

if ($total_weight <= 0 || $battery_capacity <= 0 || $usable_ratio <= 0) {
    ee_json(array('success' => false, 'message' => '请输入有效的重量和电池容量。'));
}
if ($battery_weight_raw !== '' && $battery_weight_input <= 0) {
    ee_json(array('success' => false, 'message' => '电池重量可以不填；如果填写，请输入有效重量。'));
}

$air_density = ee_air_density($altitude, $temperature);
list($calc_max_thrust, $ke, $kn, $nmax1) = ee_corrected_max_thrust($row, $air_density, $battery_voltage_calc);
list($true_max_thrust, $full_ke, $full_kn, $full_nmax1) = ee_corrected_max_thrust($row, $air_density, $battery_voltage_full);
$row['_true_max_thrust'] = $calc_max_thrust;
$hover_thrust = $total_weight / $num_motors / $tru_coef / $coaxial_eff;
list($hover_current_total, $hover_current_single) = ee_hover_current($row, $hover_thrust, $calc_max_thrust, $air_density, $ke, $kn, $nmax1, $num_motors, $aux_current, $battery_voltage_db, $battery_voltage_calc);
$hover_throttle_pct = ee_hover_throttle_pct($hover_thrust, $calc_max_thrust, $air_density, $ke, $kn, $nmax1, $battery_voltage_calc);

if ($hover_current_total <= 0) {
    ee_json(array('success' => false, 'message' => '该组合无法计算有效悬停电流。'));
}

$hover_time = $battery_capacity * $usable_ratio / 1000.0 / $hover_current_total * 60.0;
$max_total_thrust = $true_max_thrust * $num_motors * $tru_coef * $coaxial_eff;
$thrust_ratio = $total_weight > 0 ? $max_total_thrust / $total_weight : 0;
$current_usage = floatval($row['MaxCurrent']) > 0 ? $hover_current_single / floatval($row['MaxCurrent']) : 0;
$hover_eff = ($total_weight * 1000.0) / max(0.0001, $hover_current_total * $battery_voltage_calc);

$g = 9.80665;
$pie = 3.141592653589793;
$parts = ee_estimate_rotor_parts($row);
$frame_mm_est = ee_estimate_frame_mm($row, $axes);
$frame_mm = $frame_size_input > 0 ? $frame_size_input : $frame_mm_est;
$frame_mm = max(50.0, $frame_mm);
$frame_mm_source = $frame_size_input > 0 ? 'input' : 'estimated';
$frame_radius_m = $frame_mm / 1000.0 / 2.0;
$prop_diameter_m = floatval($row['PropDiaInch']) * 0.0254;
$prop_radius_m = $prop_diameter_m / 2.0;
$pack_resistance = ee_battery_pack_resistance($battery_profile, $battery_capacity, $voltage_s);
$cutoff_voltage = $voltage_s * floatval($battery_profile['cutoff_cell_v']);
$hover_batt_voltage = ee_voltage_under_load($battery_voltage_calc, $cutoff_voltage, $hover_current_total, $pack_resistance);

$uavprop_points = ee_load_uavprop_points($row['MotorBrand'], $row['MotorModel'], $row['PropModel'], $voltage_s);
$forward_throttle = flyeval_forward_throttle_limit();
$forward_point = ee_operating_point_at_throttle(
    $row,
    $forward_throttle,
    $air_density,
    $battery_voltage_calc,
    $cutoff_voltage,
    $pack_resistance,
    $uavprop_points,
    $num_motors,
    $aux_current
);
$forward_total_thrust = $forward_point['thrust_kg'] * $num_motors * $tru_coef * $coaxial_eff;
$reference_hover_thrust = $air_density > 0 ? $hover_thrust * 1.293 / $air_density : $hover_thrust;
$hover_point = ee_interp_point($uavprop_points, $reference_hover_thrust);
$full_reference_throttle = flyeval_equivalent_reference_throttle(1.0, $battery_voltage_full, $battery_voltage_db);
$curve_bounds = ee_curve_measured_bounds($uavprop_points);
$max_point = ($curve_bounds[0] !== null && $full_reference_throttle >= $curve_bounds[0] && $full_reference_throttle <= $curve_bounds[1])
    ? ee_interp_point_by_throttle($uavprop_points, $full_reference_throttle)
    : null;
$has_complete_curve = ee_points_are_complete_original($uavprop_points);
$model_notes = array();
if (!$has_complete_curve) {
    $model_notes[] = '转速、扭矩和油门按已有测试曲线插值计算。';
} else {
    $model_notes[] = '部分动力曲线缺少对应测试点，转速、扭矩和油门结果为估算值。';
}

$model_notes = $has_complete_curve ? array() : array('partial_curve_estimated');

$hover_rpm = $nmax1 > 0 && $calc_max_thrust > 0 ? $nmax1 * sqrt(max(0.0, $hover_thrust / $calc_max_thrust)) : 0.0;
$max_rpm = $full_nmax1;
$hover_torque = 0.0;
$max_torque = 0.0;
$curve_resistance_mohm = 0.0;
if ($hover_point) {
    $hover_rpm = $hover_point['rpm'];
    if ($hover_point['torque_nm'] > 0) {
        $hover_torque = $hover_point['torque_nm'];
    }
    if ($hover_point['current_a'] > 0) {
        $hover_current_single = flyeval_reference_current_to_active($hover_point['current_a'], $battery_voltage_calc, $battery_voltage_db);
        $hover_current_total = $hover_current_single * $num_motors + $aux_current;
        $hover_time = $battery_capacity * $usable_ratio / 1000.0 / $hover_current_total * 60.0;
        $current_usage = floatval($row['MaxCurrent']) > 0 ? $hover_current_single / floatval($row['MaxCurrent']) : 0;
        $hover_eff = ($total_weight * 1000.0) / max(0.0001, $hover_current_total * $battery_voltage_calc);
        $hover_batt_voltage = ee_voltage_under_load($battery_voltage_calc, $cutoff_voltage, $hover_current_total, $pack_resistance);
    }
    $curve_resistance_mohm = $hover_point['resistance_mohm'];
}
$curve_hover_throttle = ee_hover_throttle_from_curve($row, $hover_thrust, $air_density, $battery_voltage_calc, $uavprop_points);
if ($curve_hover_throttle !== null) {
    $hover_throttle_pct = min(100.0, max(0.0, $curve_hover_throttle));
}
if ($max_point) {
    $max_rpm = $max_point['rpm'];
    if ($max_point['torque_nm'] > 0) {
        $max_torque = $max_point['torque_nm'];
    }
    if ($curve_resistance_mohm <= 0) {
        $curve_resistance_mohm = $max_point['resistance_mohm'];
    }
}
$hover_omega = $hover_rpm * 2.0 * $pie / 60.0;
$max_omega = $max_rpm * 2.0 * $pie / 60.0;
if ($hover_torque <= 0 && $hover_omega > 0) {
    $hover_torque = max(0.0, $battery_voltage_calc * $hover_current_single * 0.72) / $hover_omega;
}
$max_current_single = max($hover_current_single, ee_current_single_at_thrust($row, $true_max_thrust, $air_density, $battery_voltage_full, $battery_voltage_db));
if ($max_point && $max_point['current_a'] > 0) {
    $max_current_single = max(flyeval_reference_current_to_active($max_point['current_a'], $battery_voltage_full, $battery_voltage_db), $hover_current_single);
}
$max_current_total = $max_current_single * $num_motors + $aux_current;
if ($max_torque <= 0 && $max_omega > 0) {
    $max_torque = max(0.0, $battery_voltage_full * $max_current_single * 0.75) / $max_omega;
}
$hover_power_single = $hover_omega * $hover_torque;
$max_power_single = $max_omega * $max_torque;
$hover_electric_single = $hover_batt_voltage * max(0.0, $hover_current_single);
if ($hover_electric_single > 0 && $hover_power_single > $hover_electric_single * 0.98) {
    $hover_power_single = $hover_electric_single * 0.98;
}
$hover_eff_pct = $hover_batt_voltage * $hover_current_total > 0 ? $hover_power_single * $num_motors / ($hover_batt_voltage * $hover_current_total) * 100.0 : 0.0;
$hover_eff_pct = min(98.0, max(0.0, $hover_eff_pct));
$max_batt_voltage = ee_voltage_under_load($battery_voltage_full, $cutoff_voltage, $max_current_total, $pack_resistance);
$max_electric_single = $max_batt_voltage * max(0.0, $max_current_single);
if ($max_electric_single > 0 && $max_power_single > $max_electric_single * 0.98) {
    $max_power_single = $max_electric_single * 0.98;
}
$max_time = $max_current_total > 0 ? $battery_capacity * $usable_ratio / 1000.0 / $max_current_total * 60.0 : 0.0;
$max_eff_pct = $max_batt_voltage * $max_current_total > 0 ? $max_power_single * $num_motors / ($max_batt_voltage * $max_current_total) * 100.0 : 0.0;
$max_eff_pct = min(98.0, max(0.0, $max_eff_pct));

$stable_lift_kg = $forward_total_thrust;
$limit_by_thrust_calc = $max_total_thrust > 0 ? $max_total_thrust / 1.2 : 0.0;
$limit_by_current_calc = ee_weight_limit_by_current($row, 0, max($limit_by_thrust_calc, 0), $air_density, $ke, $kn, $nmax1, $num_motors, $aux_current, $battery_voltage_db, $battery_voltage_calc, $coaxial_eff);
$limit_by_throttle_calc = ee_weight_limit_by_throttle($row, 0, max($limit_by_thrust_calc, 0), $air_density, $ke, $kn, $nmax1, $num_motors, $battery_voltage_calc, $coaxial_eff);
$max_total_recommended_calc = min($limit_by_thrust_calc, $limit_by_current_calc, $limit_by_throttle_calc);
if ($weight_mode === 1) {
    $max_input_recommended = max(0.0, $max_total_recommended_calc * 0.84 - $power_combo_mass_total - $battery_mass);
} elseif ($weight_mode === 2) {
    $max_input_recommended = max(0.0, $max_total_recommended_calc - $power_combo_mass_total - $battery_mass);
} else {
    $max_input_recommended = $max_total_recommended_calc;
}
$remaining_load_kg = $max_total_recommended_calc > 0 ? max(0.0, $max_input_recommended - $weight_value) : max(0.0, $stable_lift_kg - $total_weight);
$max_tilt_deg = flyeval_aero_max_tilt_deg($total_weight, $stable_lift_kg);

$max_alt_m = 0.0;
if ($stable_lift_kg > $total_weight) {
    $low_alt = 0.0;
    $high_alt = 9000.0;
    for ($i = 0; $i < 30; $i++) {
        $mid_alt = ($low_alt + $high_alt) / 2.0;
        $rho_mid = ee_air_density($mid_alt, $temperature);
        list($true_mid) = ee_corrected_max_thrust($row, $rho_mid, $battery_voltage_calc);
        $cap_mid = $true_mid * $num_motors * $tru_coef * $coaxial_eff * 0.81;
        if ($cap_mid >= $total_weight) {
            $low_alt = $mid_alt;
        } else {
            $high_alt = $mid_alt;
        }
    }
    $max_alt_m = $low_alt;
}

$aero_coef = floatval($aero_config['coef']);
$area = flyeval_aero_projected_area($frame_mm);
$pitch_rad = $max_tilt_deg * $pie / 180.0;
$best_distance_m = 0.0;
$best_speed_ms = 0.0;
$normal_time_sum_s = 0.0;
$normal_time_count = 0;
if ($pitch_rad >= 0.01) {
    for ($theta = 0.01; $theta <= $pitch_rad + 0.0000001; $theta += 0.01) {
        $speed_ms = flyeval_aero_speed_at_pitch($total_weight, $theta, $frame_mm, $air_density, $aero_coef);
        if ($speed_ms <= 0) {
            continue;
        }
        $required_total_kg = $total_weight / max(0.1, cos($theta));
        if ($required_total_kg > $stable_lift_kg) {
            continue;
        }
        $single_thrust_kg = $required_total_kg / $num_motors / $tru_coef / $coaxial_eff;
        list($theta_current_total) = ee_hover_current($row, $single_thrust_kg, $true_max_thrust, $air_density, $ke, $kn, $nmax1, $num_motors, $aux_current, $battery_voltage_db, $battery_voltage_calc);
        if ($theta_current_total <= 0) {
            continue;
        }
        $time_s = $battery_capacity * $usable_ratio / 1000.0 * 3600.0 / $theta_current_total;
        $distance_m = $speed_ms * $time_s;
        if ($distance_m > $best_distance_m) {
            $best_distance_m = $distance_m;
        }
        if ($speed_ms > $best_speed_ms) {
            $best_speed_ms = $speed_ms;
        }
        $normal_time_sum_s += $time_s;
        $normal_time_count++;
    }
    $best_speed_ms = max($best_speed_ms, flyeval_aero_speed_at_pitch($total_weight, $pitch_rad, $frame_mm, $air_density, $aero_coef));
}
$normal_time_min = $normal_time_count > 0 ? $normal_time_sum_s / $normal_time_count / 60.0 : $hover_time * 0.92;
$wind_level = ee_wind_level($best_speed_ms);
$hover_time_pct = $hover_time / ($hover_time + 21.0) * 100.0;
$load_pct = $remaining_load_kg / ($remaining_load_kg + 1.0) * 100.0;
$alt_pct = $max_alt_m / ($max_alt_m + 3000.0) * 100.0;
$range_pct = $best_distance_m / ($best_distance_m + 5000.0) * 100.0;
$speed_pct = $best_speed_ms / ($best_speed_ms + 10.0) * 100.0;

$remaining_mass = max(0.0, $total_weight - $power_combo_mass_total - $battery_mass);
if ($weight_mode === 1) {
    $mFrame = $implicit_frame_mass === null ? $total_weight * 0.16 : $implicit_frame_mass;
    $mLoad = $weight_value;
} elseif ($weight_mode === 2) {
    $mFrame = max($total_weight * 0.12, $weight_value * 0.45);
    $mFrame = min($mFrame, max(0.0, $weight_value));
    $mLoad = max(0.0, $weight_value - $mFrame);
} else {
    $mFrame = $remaining_mass > 0 ? max($total_weight * 0.12, $remaining_mass * 0.45) : $total_weight * 0.12;
    $mLoad = max(0.0, $remaining_mass - $mFrame);
}
$mBodyOther = 0.4 * $mFrame;
$numArm = $axes;
$mPowArm = $parts['prop_weight_kg'] + $parts['motor_weight_kg'] + $parts['esc_weight_kg'];
if ($props_per_axis > 1) {
    $mPowArm = $mPowArm * $props_per_axis;
}
$mPowArm = $mPowArm * 1.2;
$mBody = 6.0 / (6.0 + ($props_per_axis > 1 ? 1.3 * $numArm : $numArm)) * 0.6 * $mFrame;
$mArm = ($props_per_axis > 1 ? 1.3 : 1.0) / (6.0 + ($props_per_axis > 1 ? 1.3 * $numArm : $numArm)) * 0.6 * $mFrame;
$mLoadTotal = $mLoad + $mBodyOther;
$lBody = ($frame_radius_m - $prop_radius_m) * 0.7;
$lBody = max(0.3 * $frame_radius_m, min(0.45 * $frame_radius_m, $lBody));
$lABody = $lBody * 1.41421356 / 2.0;
$lABattery = $lABody / 2.0;
$lALoad = $lABody / 2.0;
$lHBattery = 0.1 * $frame_radius_m;
$lHLoad = 0.2 * $frame_radius_m;
$lArm = max(0.0, $frame_radius_m - $lBody);
$Jxx = $numArm / 2.0 * $mPowArm * $frame_radius_m * $frame_radius_m + $numArm / 6.0 * $mArm * (3.0 * $frame_radius_m * $frame_radius_m + $lArm * $lArm - 3.0 * $lArm * $frame_radius_m) + 1.0 / 12.0 * $mBody * $lABody * $lABody;
$Jxx = $Jxx + 1.0 / 12.0 * $battery_mass * $lABattery * $lABattery + $battery_mass * $lHBattery * $lHBattery + 1.0 / 12.0 * $mLoadTotal * $lALoad * $lALoad + $mLoadTotal * $lHLoad * $lHLoad;
$Jyy = $Jxx;
$Jzz = $numArm * $mPowArm * $frame_radius_m * $frame_radius_m + $numArm / 3.0 * $mArm * $lArm * $lArm + $mArm * $frame_radius_m * $frame_radius_m + 1.0 / 6.0 * $mBody * $lABody * $lABody + 1.0 / 6.0 * $battery_mass * $lABattery * $lABattery + 1.0 / 6.0 * $mLoadTotal * $lALoad * $lALoad;

$JmotorProp = 0.25 * $parts['prop_weight_kg'] * pow($prop_diameter_m * 0.53, 2) + $parts['motor_weight_kg'] * 0.35 * pow($parts['motor_radius_m'] * 0.6, 2);
$effective_hover_thrust = $hover_thrust * $tru_coef * $coaxial_eff;
$Ct = $hover_omega > 0 ? ($effective_hover_thrust * $g) / ($hover_omega * $hover_omega) : 0.0;
$Cm = $hover_omega > 0 ? $hover_torque / ($hover_omega * $hover_omega) : 0.0;
$CR = $max_omega / 1.2;
$hover_sigma = $hover_throttle_pct === null ? ee_safe_div($hover_omega, $max_omega, 0.5) : $hover_throttle_pct / 100.0;
$Wb = $hover_omega - $CR * $hover_sigma;
$motor_resistance = $curve_resistance_mohm > 0 ? $curve_resistance_mohm / 1000.0 : ee_safe_div($battery_voltage_db, max(0.1, $max_current_single), 0.2) * 0.06;
$motor_resistance = max(0.001, $motor_resistance);
$motor_kv = max(1.0, floatval($row['MotorKV']));
$no_load_current = max(0.2, min($max_current_single * 0.12, $max_current_single * 0.04 + $parts['motor_weight_kg'] * 2.0));
$no_load_voltage = max(1.0, $battery_voltage_db);
$ke_motor = ($no_load_voltage - $no_load_current * $motor_resistance) / ($motor_kv * $no_load_voltage);
if ($ke_motor <= 0) {
    $ke_motor = 0.97 / $motor_kv;
}
$kt_motor = 9.55 * $ke_motor;
$KeRps = $ke_motor * 60.0 / 2.0 / $pie;
$tm_denom = $KeRps * $kt_motor / $motor_resistance + $Cm * $hover_omega;
$Tm = $tm_denom > 0 ? 0.05 * $JmotorProp / $tm_denom : 0.0;
$sita10 = 10.0 / 180.0 * $pie;
$Cdd = flyeval_aero_drag_at_pitch($aero_coef, $sita10);
$CdOut = 0.5 * $air_density * $area * $Cdd;
$CMdOut = 0.01 / 0.073 * $CdOut;

$safety_warnings = array();
$notices = array();
if ($thrust_ratio < 1.2) {
    $safety_warnings[] = '推力余量低于 1.2，建议减重或更换更大推力组合。';
}
if ($current_usage > 0.8) {
    $safety_warnings[] = '单电机悬停电流超过最大电流的 80%，电流余量偏低。';
}
if ($hover_throttle_pct !== null && $hover_throttle_pct > 80) {
    $safety_warnings[] = '估算悬停油门超过 80%，油门余量偏低，建议减重或更换更大推力组合。';
}
if ($weight_mode === 1) {
    $notices[] = '负载重量模式会自动估算机架和结构重量，并合并动力系统和电池重量得到整机重量。';
}
if ($weight_mode === 0 && $total_weight <= $power_mass_total) {
    $safety_warnings[] = '整机重量小于或接近估算动力系统总重，输入重量可能不完整。';
}
if ($battery_weight_input <= 0) {
    $notices[] = '未填写电池重量，系统按' . $battery_profile['label'] . ' 约 ' . round($pow_den, 0) . 'Wh/kg 估算电池重量。';
}
if ($battery_type !== 'lipo') {
    $notices[] = '当前电池类型会按单芯电压折算动力测试结果，最大推力、悬停电流和续航为等效估算。';
}
$notices = array_merge($notices, $model_notes);
$warnings = array_merge($safety_warnings, $notices);

ee_json(array(
    'success' => true,
    'result' => array(
        'hover_time_min' => round($hover_time, 1),
        'motor_brand' => $row['MotorBrand'],
        'motor_model' => $row['MotorModel'],
        'prop_model' => $row['PropModel'],
        'esc' => $row['RecESC'],
        'weight_mode_label' => $weight_mode_label,
        'implicit_frame_mass_kg' => $implicit_frame_mass === null ? null : round($implicit_frame_mass, 2),
        'total_weight_kg' => round($total_weight, 2),
        'hover_current_total_a' => round($hover_current_total, 2),
        'hover_current_single_a' => round($hover_current_single, 2),
        'battery_voltage_v' => round($battery_voltage_nominal, 1),
        'battery_calc_voltage_v' => round($battery_voltage_calc, 1),
        'voltage_ratio' => round($voltage_ratio, 3),
        'battery_type' => $battery_type,
        'battery_type_label' => $battery_profile['label'],
        'battery_capacity_mah' => round($battery_capacity, 0),
        'battery_cells' => round($voltage_s, 0),
        'usable_ratio_pct' => round($usable_ratio * 100, 0),
        'thrust_ratio' => round($thrust_ratio, 2),
        'current_usage_pct' => round($current_usage * 100, 1),
        'hover_throttle_pct' => $hover_throttle_pct === null ? null : round($hover_throttle_pct, 1),
        'hover_eff_gw' => round($hover_eff, 2),
        'estimated_battery_mass_kg' => round($battery_mass_est, 2),
        'battery_mass_kg' => round($battery_mass, 2),
        'battery_mass_source' => $battery_mass_source,
        'battery_energy_density_whkg' => round($pow_den, 0),
        'power_combo_mass_kg' => round($power_combo_mass_total, 2),
        'power_combo_factor' => $power_combo_factor,
        'power_mass_kg' => round($power_mass_total, 2),
        'basic_info' => array(
            'hover_time_min' => round($hover_time, 2),
            'hover_time_bar_pct' => round($hover_time_pct, 1),
            'remaining_load_kg' => round($remaining_load_kg, 2),
            'remaining_load_bar_pct' => round($load_pct, 1),
            'max_altitude_km' => round($max_alt_m / 1000.0, 2),
            'max_altitude_bar_pct' => round($alt_pct, 1),
            'range_km' => round($best_distance_m / 1000.0, 2),
            'range_bar_pct' => round($range_pct, 1),
            'max_speed_ms' => round($best_speed_ms, 1),
            'max_speed_bar_pct' => round($speed_pct, 1)
        ),
        'hover_perf' => array(
            'time_min' => round($hover_time, 2),
            'throttle_pct' => $hover_throttle_pct === null ? null : round($hover_throttle_pct, 1),
            'motor_current_a' => round($hover_current_single, 2),
            'motor_rpm' => round($hover_rpm, 1),
            'motor_power_w' => round($hover_power_single, 1),
            'battery_voltage_v' => round($hover_batt_voltage, 1),
            'battery_current_a' => round($hover_current_total, 1),
            'efficiency_pct' => round($hover_eff_pct, 1)
        ),
        'max_perf' => array(
            'time_min' => round($max_time, 1),
            'lift_n' => round($max_total_thrust * $g, 1),
            'motor_current_a' => round($max_current_single, 1),
            'motor_rpm' => round($max_rpm, 1),
            'motor_power_w' => round($max_power_single, 1),
            'battery_voltage_v' => round($max_batt_voltage, 1),
            'battery_current_a' => round($max_current_total, 1),
            'efficiency_pct' => round($max_eff_pct, 1)
        ),
        'overall_perf' => array(
            'normal_time_min' => round($normal_time_min, 1),
            'total_weight_kg' => round($total_weight, 2),
            'remaining_load_kg' => round($remaining_load_kg, 2),
            'max_altitude_km' => round($max_alt_m / 1000.0, 2),
            'max_tilt_deg' => round($max_tilt_deg, 1),
            'max_speed_ms' => round($best_speed_ms, 1),
            'forward_throttle_pct' => round($forward_throttle * 100.0, 0),
            'forward_available_thrust_kg' => round($forward_total_thrust, 2),
            'forward_motor_current_a' => round($forward_point['current_a'], 2),
            'forward_battery_voltage_v' => round($forward_point['voltage_v'], 2),
            'forward_curve_source' => $forward_point['source'],
            'range_km' => round($best_distance_m / 1000.0, 2),
            'wind_level' => $wind_level
        ),
        'math_model' => array(
            'mass_kg' => round($total_weight, 2),
            'g' => round($g, 2),
            'jxx' => ee_round_sig($Jxx, 3),
            'jyy' => ee_round_sig($Jyy, 3),
            'jzz' => ee_round_sig($Jzz, 3),
            'd_m' => round($frame_radius_m, 3),
            'ct' => ee_round_sig($Ct, 3),
            'cm' => ee_round_sig($Cm, 3),
            'cr' => round($CR, 2),
            'wb' => round($Wb, 2),
            'jm' => ee_round_sig($JmotorProp, 2),
            'tm' => round($Tm, 4),
            'cd' => ee_round_sig($CdOut, 3),
            'cmd' => ee_round_sig($CMdOut, 3)
        ),
        'model_detail' => array(
            'frame_mm' => round($frame_mm, 0),
            'frame_mm_est' => round($frame_mm_est, 0),
            'frame_mm_source' => $frame_mm_source,
            'aero_coef' => round($aero_coef, 2),
            'aero_shape_label' => $aero_config['label'],
            'aero_shape_source' => $aero_config['source'],
            'prop_weight_kg_est' => round($parts['prop_weight_kg'], 4),
            'motor_weight_kg_est' => round($parts['motor_weight_kg'], 4),
            'esc_weight_kg_est' => round($parts['esc_weight_kg'], 4),
            'motor_radius_m_est' => round($parts['motor_radius_m'], 4),
            'motor_resistance_ohm_est' => round($motor_resistance, 5),
            'battery_pack_resistance_ohm_est' => round($pack_resistance, 5),
            'uavprop_points_matched' => count($uavprop_points)
        ),
        'safety_warnings' => $safety_warnings,
        'notices' => $notices,
        'warnings' => $warnings
    )
));
?>
