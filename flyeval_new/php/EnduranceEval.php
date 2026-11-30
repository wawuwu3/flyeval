<?php
header('Content-Type: application/json; charset=utf-8');

require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'mysql.class.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'battery_profiles.php';

function ee_json($data) {
    echo json_encode($data);
    exit;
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
    $map = array(
        '0' => array(1.8, '非常好'),
        '1' => array(2.1, '好'),
        '2' => array(2.4, '一般'),
        '3' => array(2.7, '差'),
        '4' => array(3.0, '很差')
    );
    if ($shape === 'custom') {
        $coef = ee_float($custom_value, 2.4);
        $coef = min(10.0, max(0.1, $coef));
        return array(
            'coef' => $coef,
            'label' => '自定义',
            'source' => 'custom'
        );
    }
    $key = strval(intval(ee_float($shape, 2)));
    if (!isset($map[$key])) {
        $key = '2';
    }
    return array(
        'coef' => $map[$key][0],
        'label' => $map[$key][1],
        'source' => 'preset'
    );
}

function ee_battery_pack_resistance($profile, $capacity_mah, $series_cells) {
    return flyeval_battery_pack_resistance($profile, $capacity_mah, $series_cells);
}

function ee_voltage_under_load($base_voltage, $cutoff_voltage, $current, $pack_resistance) {
    return flyeval_voltage_under_load($base_voltage, $cutoff_voltage, $current, $pack_resistance);
}

function ee_csv_paths() {
    return array(
        dirname(__FILE__) . DIRECTORY_SEPARATOR . '..' . DIRECTORY_SEPARATOR . 'data' . DIRECTORY_SEPARATOR . 'UAVProp-10K.imputed_backup_clean.csv',
        'C:/Users/reborn/Desktop/毕业文件归档/部件选型推荐助手/UAVProp-10K.imputed_backup_clean.csv'
    );
}

// 读取油门-拉力曲线 CSV 中出现过的全部（去重）型号规格化键。
// 用于判断某电机品牌是否具备真实实测曲线数据，供首页评估品牌下拉过滤使用。
function ee_curve_model_keys() {
    static $cache = null;
    if ($cache !== null) {
        return $cache;
    }
    $cache = array();
    $path = '';
    foreach (ee_csv_paths() as $candidate) {
        if (is_readable($candidate)) {
            $path = $candidate;
            break;
        }
    }
    if ($path === '') {
        return $cache;
    }
    $fh = fopen($path, 'r');
    if (!$fh) {
        return $cache;
    }
    fgetcsv($fh); // 跳过表头
    while (($cols = fgetcsv($fh)) !== false) {
        if (!isset($cols[0])) {
            continue;
        }
        $key = ee_norm_key($cols[0]);
        if ($key !== '') {
            $cache[$key] = true; // 以键为下标去重
        }
    }
    fclose($fh);
    return $cache;
}

// 过滤出「至少有一个型号命中实测曲线 CSV」的电机品牌。
// 判定口径与 ee_load_uavprop_points() 的型号匹配一致：CSV 型号键包含 DB 型号键（或 品牌+型号 键）。
// 若曲线 CSV 不可读则原样返回全部品牌，避免误伤（退化为过滤前的行为）。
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
            foreach ($curve_key_list as $csv_key) {
                if (($model_key !== '' && strpos($csv_key, $model_key) !== false)
                    || strpos($csv_key, $brand_model_key) !== false) {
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
// 为避免每次都读 2.3MB 曲线 CSV（约 400ms），这里对「已知」品牌做预分类，命中即秒回、完全不扫 CSV：
//   EE_CURVE_BRANDS_YES：已确认有实测曲线，保留；
//   EE_CURVE_BRANDS_NO ：已确认无实测数据，剔除。
// 仅当出现两份名单都未覆盖的「新品牌」时，才对这些新品牌动态扫一次 CSV 判定（ee_brands_with_curve）。
// 维护提示：往曲线 CSV 合并新品牌实测数据后，把该品牌加进 EE_CURVE_BRANDS_YES 即可保持秒回；
//          即便忘记维护，新品牌也会被动态识别出来，只是那一次请求会多花约 400ms。
function ee_curve_brand_whitelist($table, $all_brands) {
    static $YES = array('T-MOTOR', 'SunnySky', 'Xoar', 'HobbyWing', 'KAIYUE');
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
    $model_key = ee_norm_key($model);
    $brand_model_key = ee_norm_key(trim($brand . ' ' . $model));
    $prop_key = ee_norm_key($prop);
    $points = array();
    $paths = ee_csv_paths();
    $path = '';
    foreach ($paths as $candidate) {
        if (is_readable($candidate)) {
            $path = $candidate;
            break;
        }
    }
    if ($path === '') {
        return array();
    }
    $fh = fopen($path, 'r');
    if (!$fh) {
        return array();
    }
    fgetcsv($fh);
    while (($cols = fgetcsv($fh)) !== false) {
        if (count($cols) < 28) {
            continue;
        }
        $csv_model_key = ee_norm_key($cols[0]);
        $csv_prop_key = ee_norm_key($cols[5]);
        if (strpos($csv_model_key, $model_key) === false && strpos($csv_model_key, $brand_model_key) === false) {
            continue;
        }
        if (strpos($csv_prop_key, $prop_key) === false && strpos($prop_key, $csv_prop_key) === false) {
            continue;
        }
        $csv_voltage = ee_float_from_text($cols[1], 0.0);
        $volt_per_cell = ($voltage_s > 0) ? ($csv_voltage / $voltage_s) : 0.0;
        if ($voltage_s > 0 && $csv_voltage > 0 && ($volt_per_cell < 3.3 || $volt_per_cell > 4.5)) {
            continue;
        }
        $thrust_kg = ee_float_from_text($cols[11], 0.0) / 1000.0;
        $rpm = ee_float_from_text($cols[20], 0.0);
        if ($rpm <= 0) {
            $rpm = ee_float_from_text($cols[9], 0.0);
        }
        $torque = ee_float_from_text($cols[22], 0.0);
        $throttle = ee_float_from_text($cols[17], 0.0);
        $current = ee_float_from_text($cols[7], 0.0);
        $power = ee_float_from_text($cols[8], 0.0);
        $throttle_source = strtolower(trim(isset($cols[18]) ? $cols[18] : ''));
        $torque_source = strtolower(trim(isset($cols[23]) ? $cols[23] : ''));
        if ($thrust_kg <= 0 || $rpm <= 0) {
            continue;
        }
        $points[] = array(
            'thrust_kg' => $thrust_kg,
            'rpm' => $rpm,
            'torque_nm' => $torque,
            'throttle' => $throttle,
            'current_a' => $current,
            'power_w' => $power,
            'resistance_mohm' => ee_float_from_text($cols[14], 0.0),
            'diameter_in' => ee_float_from_text($cols[24], 0.0),
            'pitch_in' => ee_float_from_text($cols[25], 0.0),
            'blades' => intval(ee_float_from_text($cols[26], 2.0)),
            'throttle_source' => $throttle_source,
            'torque_source' => $torque_source,
            'csv_voltage' => $csv_voltage,
            'scan_group' => trim(isset($cols[29]) ? $cols[29] : ''),
            'scan_reference_voltage' => ee_float_from_text(isset($cols[30]) ? $cols[30] : '', 0.0),
            'csv_model_key' => $csv_model_key,
            'csv_prop_key' => $csv_prop_key,
            'source' => 'uavprop_imputed'
        );
    }
    fclose($fh);
    if ($voltage_s > 0 && count($points) > 0) {
        $scan_groups = array();
        foreach ($points as $p) {
            if ($p['scan_group'] === '') { continue; }
            $scan_key = $p['csv_model_key'] . '|' . $p['csv_prop_key'] . '|' . $p['scan_group'];
            if (!isset($scan_groups[$scan_key])) {
                $scan_groups[$scan_key] = array(
                    'points' => array(),
                    'reference_voltage' => $p['scan_reference_voltage']
                );
            }
            $scan_groups[$scan_key]['points'][] = $p;
        }
        if (count($scan_groups) > 0) {
            $target_v = $voltage_s * 3.7;
            $best_scan = null;
            $best_diff = 1e9;
            $best_count = -1;
            $has_usable_scan = false;
            foreach ($scan_groups as $scan) {
                if (count($scan['points']) >= 3) { $has_usable_scan = true; break; }
            }
            foreach ($scan_groups as $scan) {
                if ($has_usable_scan && count($scan['points']) < 3) { continue; }
                $reference_v = floatval($scan['reference_voltage']);
                if ($reference_v <= 0) {
                    foreach ($scan['points'] as $p) {
                        $reference_v = max($reference_v, floatval($p['csv_voltage']));
                    }
                }
                $diff = abs($reference_v - $target_v);
                $point_count = count($scan['points']);
                if ($diff < $best_diff - 0.000001 || (abs($diff - $best_diff) <= 0.000001 && $point_count > $best_count)) {
                    $best_scan = $scan['points'];
                    $best_diff = $diff;
                    $best_count = $point_count;
                }
            }
            if ($best_scan !== null && count($best_scan) > 0) {
                $points = $best_scan;
            }
        }

        // 兼容尚未增加扫描组字段的旧版 29 列 CSV。
        if (count($scan_groups) === 0) {
            $vgroups = array();
            foreach ($points as $p) {
                if ($p['csv_voltage'] <= 0) { continue; }
                $vk = (string) round($p['csv_voltage'], 1);
                if (!isset($vgroups[$vk])) { $vgroups[$vk] = array(); }
                $vgroups[$vk][] = $p;
            }
            $distinct = count($vgroups);
            $total = count($points);
            if ($distinct > 1 && $distinct <= $total * 0.5) {
                $target_v = $voltage_s * 3.7;
                $best_vk = null;
                $best_diff = 1e9;
                foreach ($vgroups as $vk => $pts) {
                    $diff = abs(floatval($vk) - $target_v);
                    if ($diff < $best_diff) {
                        $best_diff = $diff;
                        $best_vk = $vk;
                    }
                }
                if ($best_vk !== null && count($vgroups[$best_vk]) > 0) {
                    $points = $vgroups[$best_vk];
                }
            }
        }
    }
    usort($points, 'ee_sort_points_by_thrust');
    return $points;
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

function ee_corrected_max_thrust($row, $air_density, $calc_voltage) {
    $rho0 = 1.293;
    $kv = floatval($row['MotorKV']);
    $voltage_s = floatval($row['VoltageV']);
    $db_voltage = $voltage_s * 4.0;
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

function ee_hover_current($row, $hover_thrust, $true_max_thrust, $air_density, $ke, $kn, $nmax1, $num_motors, $aux_current, $db_voltage, $calc_voltage) {
    $rho0 = 1.293;
    $max_speed = floatval($row['MaxSpeed']);
    $max_current = floatval($row['MaxCurrent']);
    $p2 = floatval($row['tKgiAp2']);
    $p1 = floatval($row['tKgiAp1']);
    $p0 = floatval($row['tKgiAp0']);

    if ($hover_thrust <= 0 || $true_max_thrust <= 0 || $num_motors <= 0) {
        return array(0.0, 0.0);
    }

    $hov_gama = $hover_thrust / $true_max_thrust;
    if ($p0 < 0.00001 && $p1 < 0.00001) {
        $single = $hov_gama * $hov_gama * ($max_current * ($air_density / $rho0) * ($nmax1 / $max_speed) * ($nmax1 / $max_speed) - 0.6) + 0.6;
    } else {
        $single = $hover_thrust * $hover_thrust * $p2 + $hover_thrust * $p1 + $p0;
        if ($kn > 0 && $nmax1 > 0 && $air_density > 0 && $hov_gama > 0) {
            $n_hover0 = $nmax1 * sqrt($hov_gama);
            $n_hover1 = sqrt($rho0 / $air_density * $hov_gama) * $nmax1;
            $den = $kn * $n_hover0 * $n_hover0 - $ke * $n_hover0;
            if (abs($den) > 0.000001) {
                $single = ($kn * $n_hover1 * $n_hover1 - $ke * $n_hover1) / $den * $single;
            }
        }
    }

    if ($single < 0) {
        $single = 0;
    }
    if ($db_voltage > 0 && $calc_voltage > 0) {
        $single = $single * $db_voltage / $calc_voltage;
    }
    return array($single * $num_motors + $aux_current, $single);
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
    $point = ee_interp_point_by_throttle($points, $throttle);
    if (!$point || $point['thrust_kg'] <= 0) {
        return $formula;
    }
    $db_voltage = floatval($row['VoltageV']) * 4.0;
    $voltage_ratio = $db_voltage > 0 && $calc_voltage > 0 ? $calc_voltage / $db_voltage : 1.0;
    $density_ratio = $air_density > 0 ? $air_density / 1.293 : 1.0;
    list($true_max_thrust) = ee_corrected_max_thrust($row, $air_density, $calc_voltage);
    $csv_estimate = $point['thrust_kg'] * $voltage_ratio * $voltage_ratio * $density_ratio;
    if ($true_max_thrust > 0) {
        $csv_estimate = min($csv_estimate, $true_max_thrust);
    }
    return max(0.0, $csv_estimate);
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
    $db_voltage = floatval($row['VoltageV']) * 4.0;
    $voltage_ratio = $db_voltage > 0 && $calc_voltage > 0 ? $calc_voltage / $db_voltage : 1.0;
    $density_ratio = $air_density > 0 ? $air_density / 1.293 : 1.0;
    $corrected = max(0.0, floatval($raw_thrust)) * $voltage_ratio * $voltage_ratio * $density_ratio;
    list($true_max_thrust) = ee_corrected_max_thrust($row, $air_density, $calc_voltage);
    return $true_max_thrust > 0 ? min($corrected, $true_max_thrust) : $corrected;
}

function ee_curve_measured_thrust($row, $throttle, $air_density, $calc_voltage, $points, $bounds) {
    if (!$points || !count($points) || $bounds[0] === null || $bounds[1] === null) { return null; }
    if ($throttle < $bounds[0] - 0.000001 || $throttle > $bounds[1] + 0.000001) { return null; }
    $point = ee_interp_point_by_throttle($points, $throttle);
    if (!$point || floatval($point['thrust_kg']) <= 0) { return null; }
    return ee_curve_correct_measured_thrust($row, $point['thrust_kg'], $air_density, $calc_voltage);
}

function ee_curve_fit_metrics($row, $air_density, $calc_voltage, $points) {
    if (!$points || !count($points)) { return array(1.0, null); }
    $sum_model_sq = 0.0;
    $sum_model_measured = 0.0;
    $samples = array();
    foreach ($points as $point) {
        $throttle = ee_curve_point_throttle($point);
        if ($throttle <= 0 || floatval($point['thrust_kg']) <= 0) { continue; }
        $model = ee_formula_thrust_at_throttle($row, $throttle, $air_density, $calc_voltage);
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

function ee_single_thrust_at_throttle($row, $throttle, $air_density, $calc_voltage, $use_csv) {
    if (!$use_csv) {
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
    if ($max_current <= 0 || $high <= $low) {
        return $high;
    }
    for ($i = 0; $i < 32; $i++) {
        $mid = ($low + $high) / 2.0;
        $hover_thrust = $mid / $num_motors / $coaxial_eff;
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
    if ($high <= $low) {
        return $high;
    }
    for ($i = 0; $i < 32; $i++) {
        $mid = ($low + $high) / 2.0;
        $hover_thrust = $mid / $num_motors / $coaxial_eff;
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
$table = ee_table_name();
$action = isset($_REQUEST['action']) ? $_REQUEST['action'] : 'meta';

if ($action === 'meta') {
    // 仅返回具备真实实测曲线数据的电机品牌：无实测数据的品牌（其曲线只能解析估算）不出现在下拉中。
    // 走白名单预分类，正常情况下无需读取曲线 CSV，接口秒回。
    ee_json(array(
        'success' => true,
        'brands' => ee_curve_brand_whitelist($table, ee_distinct($table, 'MotorBrand')),
        'voltages' => ee_distinct($table, 'VoltageV')
    ));
}

if ($action === 'models') {
    $brand = ee_escape(isset($_REQUEST['brand']) ? $_REQUEST['brand'] : '');
    ee_json(array(
        'success' => true,
        'models' => ee_distinct($table, 'MotorModel', "`MotorBrand`='$brand'"),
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
    $brand = ee_escape(isset($_REQUEST['brand']) ? $_REQUEST['brand'] : '');
    $model = ee_escape(isset($_REQUEST['model']) ? $_REQUEST['model'] : '');
    $where = "`MotorBrand`='$brand' AND `MotorModel`='$model'";
    ee_json(array(
        'success' => true,
        'props' => ee_distinct($table, 'PropModel', $where),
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
$battery_weight_raw = isset($_POST['battery_weight']) ? trim($_POST['battery_weight']) : '';
$battery_weight_input = ee_float($battery_weight_raw, 0);
$usable_ratio = ee_float(isset($_POST['usable_ratio']) ? $_POST['usable_ratio'] : 85, 85) / 100.0;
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
$power_combo_factor = $props_per_axis == 1 ? 1.05 : 1.1;
$power_combo_mass_total = $mass_single * $num_motors * $power_combo_factor;
$battery_voltage_nominal = $voltage_s * floatval($battery_profile['nominal_cell_v']);
$battery_voltage_calc = $voltage_s * floatval($battery_profile['calc_cell_v']);
$battery_voltage_db = $voltage_s * 4.0;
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
    $low_single = ee_single_thrust_at_throttle_from_points($row, 0.5, $air_density, $battery_voltage_calc, $uavprop_points_for_range);
    $high_single = ee_single_thrust_at_throttle_from_points($row, 0.8, $air_density, $battery_voltage_calc, $uavprop_points_for_range);
    $factor = $num_motors * floatval($row['truCoef']) * $coaxial_eff;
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
    $measured_min_pct = $measured_bounds[0] === null ? 0 : round($measured_bounds[0] * 100.0, 2);
    $measured_max_pct = $measured_bounds[1] === null ? 0 : round($measured_bounds[1] * 100.0, 2);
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
    $total_factor = $num_motors * floatval($row['truCoef']) * $coaxial_eff;
    ee_json(array(
        'success' => true,
        'curve' => array(
            'points' => $samples,
            'measured_points' => $measured_samples,
            'fitted_points' => $fitted_samples,
            'total_factor' => round($total_factor, 4),
            'num_motors' => $num_motors,
            'coaxial_eff' => $coaxial_eff,
            'source' => ($curve_points && count($curve_points)) ? 'uavprop_csv' : 'formula',
            'measured_min_pct' => $measured_min_pct,
            'measured_max_pct' => $measured_max_pct,
            'fit_scale' => round($fit_scale, 4),
            'fit_rmse_pct' => $fit_rmse_pct === null ? null : round($fit_rmse_pct, 2),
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
    list($true_max_thrust, $ke, $kn, $nmax1) = ee_corrected_max_thrust($row, $air_density, $battery_voltage_calc);
    $row['_true_max_thrust'] = $true_max_thrust;
    $max_total_thrust = $true_max_thrust * $num_motors * floatval($row['truCoef']) * $coaxial_eff;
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
list($true_max_thrust, $ke, $kn, $nmax1) = ee_corrected_max_thrust($row, $air_density, $battery_voltage_calc);
$row['_true_max_thrust'] = $true_max_thrust;
$hover_thrust = $total_weight / $num_motors / $coaxial_eff;
list($hover_current_total, $hover_current_single) = ee_hover_current($row, $hover_thrust, $true_max_thrust, $air_density, $ke, $kn, $nmax1, $num_motors, $aux_current, $battery_voltage_db, $battery_voltage_calc);
$hover_throttle_pct = ee_hover_throttle_pct($hover_thrust, $true_max_thrust, $air_density, $ke, $kn, $nmax1, $battery_voltage_calc);

if ($hover_current_total <= 0) {
    ee_json(array('success' => false, 'message' => '该组合无法计算有效悬停电流。'));
}

$hover_time = $battery_capacity * $usable_ratio / 1000.0 / $hover_current_total * 60.0;
$max_total_thrust = $true_max_thrust * $num_motors * floatval($row['truCoef']) * $coaxial_eff;
$thrust_ratio = $total_weight > 0 ? $max_total_thrust / $total_weight : 0;
$current_usage = floatval($row['MaxCurrent']) > 0 ? $hover_current_single / floatval($row['MaxCurrent']) : 0;
$hover_eff = ($hover_thrust * $num_motors * 1000.0) / max(0.0001, $hover_current_total * $battery_voltage_calc);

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
$hover_point = ee_interp_point($uavprop_points, $hover_thrust);
$max_point = ee_max_point($uavprop_points);
$has_complete_curve = ee_points_are_complete_original($uavprop_points);
$model_notes = array();
if (!$has_complete_curve) {
    $model_notes[] = '转速、扭矩和油门按已有测试曲线插值计算。';
} else {
    $model_notes[] = '部分动力曲线缺少对应测试点，转速、扭矩和油门结果为估算值。';
}

$model_notes = $has_complete_curve ? array() : array('partial_curve_estimated');

$hover_rpm = $nmax1 > 0 && $true_max_thrust > 0 ? $nmax1 * sqrt(max(0.0, $hover_thrust / $true_max_thrust)) : 0.0;
$max_rpm = $nmax1;
$hover_torque = 0.0;
$max_torque = 0.0;
$csv_resistance_mohm = 0.0;
if ($hover_point) {
    $hover_rpm = $hover_point['rpm'];
    if ($hover_point['torque_nm'] > 0) {
        $hover_torque = $hover_point['torque_nm'];
    }
    if ($hover_point['current_a'] > 0) {
        $hover_current_single = $hover_point['current_a'];
        $hover_current_total = $hover_current_single * $num_motors + $aux_current;
        $hover_time = $battery_capacity * $usable_ratio / 1000.0 / $hover_current_total * 60.0;
        $current_usage = floatval($row['MaxCurrent']) > 0 ? $hover_current_single / floatval($row['MaxCurrent']) : 0;
        $hover_eff = ($hover_thrust * $num_motors * 1000.0) / max(0.0001, $hover_current_total * $battery_voltage_calc);
        $hover_batt_voltage = ee_voltage_under_load($battery_voltage_calc, $cutoff_voltage, $hover_current_total, $pack_resistance);
    }
    if ($hover_point['throttle'] > 0 && $battery_voltage_calc > 0) {
        $hover_throttle_pct = min(100.0, $hover_point['throttle'] * $battery_voltage_db / $battery_voltage_calc * 100.0);
    }
    $csv_resistance_mohm = $hover_point['resistance_mohm'];
}
if ($max_point) {
    $max_rpm = $max_point['rpm'];
    if ($max_point['torque_nm'] > 0) {
        $max_torque = $max_point['torque_nm'];
    }
    if ($csv_resistance_mohm <= 0) {
        $csv_resistance_mohm = $max_point['resistance_mohm'];
    }
}
$hover_omega = $hover_rpm * 2.0 * $pie / 60.0;
$max_omega = $max_rpm * 2.0 * $pie / 60.0;
if ($hover_torque <= 0 && $hover_omega > 0) {
    $hover_torque = max(0.0, $battery_voltage_calc * $hover_current_single * 0.72) / $hover_omega;
}
$max_current_single = max(floatval($row['MaxCurrent']), $hover_current_single);
if ($max_point && $max_point['current_a'] > 0) {
    $max_current_single = max($max_point['current_a'], $hover_current_single);
}
$max_current_total = $max_current_single * $num_motors + $aux_current;
if ($max_torque <= 0 && $max_omega > 0) {
    $max_torque = max(0.0, $battery_voltage_calc * $max_current_single * 0.75) / $max_omega;
}
$hover_power_single = $hover_omega * $hover_torque;
$max_power_single = $max_omega * $max_torque;
$hover_electric_single = $hover_batt_voltage * max(0.0, $hover_current_single);
if ($hover_electric_single > 0 && $hover_power_single > $hover_electric_single * 0.98) {
    $hover_power_single = $hover_electric_single * 0.98;
}
$hover_eff_pct = $hover_batt_voltage * $hover_current_total > 0 ? $hover_power_single * $num_motors / ($hover_batt_voltage * $hover_current_total) * 100.0 : 0.0;
$hover_eff_pct = min(98.0, max(0.0, $hover_eff_pct));
$max_batt_voltage = ee_voltage_under_load($battery_voltage_calc, $cutoff_voltage, $max_current_total, $pack_resistance);
$max_electric_single = $max_batt_voltage * max(0.0, $max_current_single);
if ($max_electric_single > 0 && $max_power_single > $max_electric_single * 0.98) {
    $max_power_single = $max_electric_single * 0.98;
}
$max_time = $max_current_total > 0 ? $battery_capacity * $usable_ratio / 1000.0 / $max_current_total * 60.0 : 0.0;
$max_eff_pct = $max_batt_voltage * $max_current_total > 0 ? $max_power_single * $num_motors / ($max_batt_voltage * $max_current_total) * 100.0 : 0.0;
$max_eff_pct = min(98.0, max(0.0, $max_eff_pct));

$stable_lift_kg = $max_total_thrust * 0.81;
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
$tilt_ratio = ee_safe_div($total_weight, max(0.0001, $stable_lift_kg), 1.0);
$tilt_ratio = min(1.0, max(0.0, $tilt_ratio));
$max_tilt_deg = acos($tilt_ratio) * 180.0 / $pie;
$max_tilt_deg = min(45.0, max(0.0, $max_tilt_deg));

$max_alt_m = 0.0;
if ($stable_lift_kg > $total_weight) {
    $low_alt = 0.0;
    $high_alt = 9000.0;
    for ($i = 0; $i < 30; $i++) {
        $mid_alt = ($low_alt + $high_alt) / 2.0;
        $rho_mid = ee_air_density($mid_alt, $temperature);
        list($true_mid) = ee_corrected_max_thrust($row, $rho_mid, $battery_voltage_calc);
        $cap_mid = $true_mid * $num_motors * floatval($row['truCoef']) * $coaxial_eff * 0.81;
        if ($cap_mid >= $total_weight) {
            $low_alt = $mid_alt;
        } else {
            $high_alt = $mid_alt;
        }
    }
    $max_alt_m = $low_alt;
}

$aero_coef = floatval($aero_config['coef']);
$aero_shape = $aero_coef * 0.6;
$area = max(0.01, ($frame_mm / 1000.0 / 1.41421356) * ($frame_mm / 1000.0 / 1.41421356) * 0.75);
$pitch_rad = $max_tilt_deg * $pie / 180.0;
$best_distance_m = 0.0;
$best_speed_ms = 0.0;
$normal_time_sum_s = 0.0;
$normal_time_count = 0;
if ($pitch_rad > 0.01) {
    for ($theta = 0.01; $theta <= $pitch_rad; $theta += 0.01) {
        $cd_loop = $aero_shape * (1 - pow(cos($theta), 3)) + $aero_shape * (1 - pow(sin($theta), 3));
        if ($cd_loop <= 0 || $air_density <= 0) {
            continue;
        }
        $speed_ms = sqrt(2.0 * $total_weight * tan($theta) * $g / $cd_loop / $air_density / $area);
        $required_total_kg = $total_weight / max(0.1, cos($theta));
        if ($required_total_kg > $stable_lift_kg) {
            continue;
        }
        $single_thrust_kg = $required_total_kg / $num_motors / $coaxial_eff;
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
$Ct = $hover_omega > 0 ? ($hover_thrust * $g) / ($hover_omega * $hover_omega) : 0.0;
$Cm = $hover_omega > 0 ? $hover_torque / ($hover_omega * $hover_omega) : 0.0;
$CR = $max_omega / 1.2;
$hover_sigma = $hover_throttle_pct === null ? ee_safe_div($hover_omega, $max_omega, 0.5) : $hover_throttle_pct / 100.0;
$Wb = $hover_omega - $CR * $hover_sigma;
$motor_resistance = $csv_resistance_mohm > 0 ? $csv_resistance_mohm / 1000.0 : ee_safe_div($battery_voltage_db, max(0.1, $max_current_single), 0.2) * 0.06;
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
$Cdd = $aero_shape * (1 - pow(cos($sita10), 3)) + $aero_shape * (1 - pow(sin($sita10), 3));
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
