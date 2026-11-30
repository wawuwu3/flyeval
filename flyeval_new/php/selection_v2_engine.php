<?php

require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'mysql.class.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'selection_v2_preferences.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'selection_v2_db_log.php';
require_once dirname(__FILE__) . DIRECTORY_SEPARATOR . 'battery_profiles.php';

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
        'speed' => count($input) >= 9 ? max(0.0, floatval($input[8])) : 0.0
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

function selection_v2_design_weights($design_purpose) {
    $profiles = array(
        array(1, 0, 0),
        array(0, 1, 0),
        array(0, 0, 1),
        array(0.3, 0.5, 0.2),
        array(0.2, 0.2, 0.6),
        array(0.4, 0.6, 0),
        array(0.4, 0.4, 0.2),
        array(0.4, 0.4, 0.2),
        array(0.7, 0.2, 0.1)
    );

    if (!isset($profiles[$design_purpose])) {
        return $profiles[0];
    }
    return $profiles[$design_purpose];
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

function selection_v2_corrected_max_thrust($row, $air_density, $calc_voltage) {
    $rho0 = 1.293;
    $kv = floatval($row['MotorKV']);
    $voltage_s = floatval($row['VoltageV']);
    $db_voltage = $voltage_s * 4.0;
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

function selection_v2_hover_current_total($row, $hover_thrust, $true_max_thrust, $air_density, $ke, $kn, $nmax1, $num_motors, $db_voltage, $calc_voltage) {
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

    $total = $single * $num_motors + 0.6;
    return array($total, $single);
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

function selection_v2_thrust_margin_score($ratio) {
    if ($ratio <= 0) {
        return 0.0;
    }
    if ($ratio < 1.2) {
        return selection_v2_clamp($ratio / 1.2, 0.0, 1.0);
    }
    if ($ratio <= 1.8) {
        return 1.0;
    }
    if ($ratio <= 2.5) {
        return selection_v2_clamp(1.0 - ($ratio - 1.8) / 1.4, 0.5, 1.0);
    }
    return selection_v2_clamp(exp(-0.5 * ($ratio - 2.5)), 0.0, 0.5);
}

function selection_v2_lightweight_score($power_mass, $total_weight) {
    if ($total_weight <= 0) {
        return 0.0;
    }
    return selection_v2_clamp(1.0 - ($power_mass / $total_weight) / 0.25, 0.0, 1.0);
}

function selection_v2_voltage_score($voltage_s) {
    return selection_v2_clamp(1.0 - max(0, $voltage_s - 6) / 20.0, 0.0, 1.0);
}

function selection_v2_estimate_forward_speed($mission, $prop_size, $thrust_ratio, $air_density) {
    if ($mission['total_weight'] <= 0 || $prop_size <= 0 || $air_density <= 0 || $thrust_ratio <= 1.0) {
        return 0.0;
    }

    $max_pitch_rad = acos(selection_v2_clamp(1.0 / $thrust_ratio, 0.0, 1.0));
    $limit_pitch_rad = 45.0 * 3.1415926 / 180.0;
    if ($max_pitch_rad > $limit_pitch_rad) {
        $max_pitch_rad = $limit_pitch_rad;
    }
    if ($max_pitch_rad <= 0) {
        return 0.0;
    }

    $theta = 2 * 3.1415926 / $mission['axes'];
    $rmax = $prop_size * 1.133 * 0.0254 * 1000 / 2;
    $dframe = (1 + 1 / sin($theta / 2)) * $rmax * 2 - $prop_size * 0.0254 * 1000;
    $frame_m = max(0.15, $dframe / 1000.0);
    $area = ($frame_m / 1.414) * ($frame_m / 1.414) * 0.75;
    $drag_shape = 2.1;
    $g = 9.8;
    $best = 0.0;

    for ($angle = 0.01; $angle <= $max_pitch_rad; $angle += 0.01) {
        $cd = $drag_shape * (1 - pow(cos($angle), 3)) + $drag_shape * (1 - pow(sin($angle), 3));
        if ($cd <= 0) {
            continue;
        }
        $v = sqrt(2 * $mission['total_weight'] * tan($angle) * $g / $cd / $air_density / $area);
        if ($v > $best) {
            $best = $v;
        }
    }

    return $best;
}

function selection_v2_speed_score($actual, $target) {
    if ($target <= 0) {
        return 1.0;
    }
    if ($actual >= $target) {
        return 1.0;
    }
    return selection_v2_clamp($actual / $target, 0.0, 1.0);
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

function selection_v2_build_result_string($candidate) {
    // 末尾附加一个“定位包”字段（品牌|型号|电压|桨|容量|电池类型），供前端精确调用评估页接口。
    // 用 | 分隔、放在第 10 个逗号字段，旧前端只取前 9 个可见字段填表格，因此向后兼容。
    $combo = $candidate['MotorBrand'] . '|' . $candidate['MotorModel'] . '|' . $candidate['VoltageRaw'] . '|' . $candidate['PropModel'] . '|' . $candidate['ChoseMah'] . '|' . $candidate['BatteryType'];
    return $candidate['MotorBrand'] . ' ' . $candidate['MotorModel'] . ',' .
        $candidate['RecESC'] . ',' .
        $candidate['PropModel'] . ',' .
        $candidate['ChoseBatt'] . ',' .
        $candidate['Dframe'] . 'mm,' .
        $candidate['hvTimeFin'] . 'min.,' .
        $candidate['freeLoadFin'] . 'kg,' .
        $candidate['forwardSpeed'] . 'm/s,' .
        $candidate['TotWei'] . 'kg,' .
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

    foreach ($candidates as $candidate) {
        if (count($selected) >= $top_k) {
            break;
        }
        $brand = $candidate['MotorBrand'];
        $family = $candidate['family'];
        $voltage = strval(intval($candidate['VoltageV']));

        if ($same_brand_max > 0 && isset($brand_count[$brand]) && $brand_count[$brand] >= $same_brand_max) {
            continue;
        }
        if ($same_family_max > 0 && isset($family_count[$family]) && $family_count[$family] >= $same_family_max) {
            continue;
        }
        if ($same_voltage_max > 0 && isset($voltage_count[$voltage]) && $voltage_count[$voltage] >= $same_voltage_max) {
            continue;
        }

        $selected[] = $candidate;
        $selected_ids[$candidate['uid']] = true;
        $brand_count[$brand] = isset($brand_count[$brand]) ? $brand_count[$brand] + 1 : 1;
        $family_count[$family] = isset($family_count[$family]) ? $family_count[$family] + 1 : 1;
        $voltage_count[$voltage] = isset($voltage_count[$voltage]) ? $voltage_count[$voltage] + 1 : 1;
    }

    if (count($selected) < $top_k) {
        foreach ($candidates as $candidate) {
            if (count($selected) >= $top_k) {
                break;
            }
            if (!isset($selected_ids[$candidate['uid']])) {
                $selected[] = $candidate;
            }
        }
    }

    return $selected;
}

function selection_v2_candidate_from_row($row, $mission, $preferences, $air_density, $hv_thr, $tru_hover_thrust, $req_max_thrust, $num_motors, $arm_weight_sign, $tot_weight_sign, $battery_profile) {
    $weights = $preferences['weights'];
    $rho0 = 1.293;
    $voltage_s = floatval($row['VoltageV']);
    $max_current = floatval($row['MaxCurrent']);
    $mass_single = floatval($row['MassMotPropESC']);
    $prop_size = floatval($row['PropDiaInch']);
    $tru_coef = floatval($row['truCoef']);
    $db_voltage = $voltage_s * 4.0;
    $calc_voltage = $voltage_s * floatval($battery_profile['calc_cell_v']);
    $nominal_voltage = $voltage_s * floatval($battery_profile['nominal_cell_v']);
    $full_voltage = $voltage_s * floatval($battery_profile['full_cell_v']);
    $cutoff_voltage = $voltage_s * floatval($battery_profile['cutoff_cell_v']);
    $pow_den = floatval($battery_profile['energy_density_whkg']);

    if ($voltage_s <= 0 || $max_current <= 0 || $mass_single <= 0 || $prop_size <= 0 || $tru_coef <= 0 || $calc_voltage <= 0 || $nominal_voltage <= 0 || $pow_den <= 0) {
        return null;
    }

    list($true_max_thrust, $ke, $kn, $nmax1) = selection_v2_corrected_max_thrust($row, $air_density, $calc_voltage);
    if ($true_max_thrust <= 0) {
        return null;
    }

    $weight_mode = intval($mission['weight_mode']);
    $input_weight = floatval($mission['total_weight']);
    $coaxial_eff = $mission['props_per_axis'] != 1 ? 0.8 : 1.0;
    $power_mass_total = $mass_single * $mission['axes'] * $mission['props_per_axis'] * $arm_weight_sign;
    $actual_total_weight = $input_weight;
    $candidate_hover_thrust = $tru_hover_thrust;
    $candidate_req_max_thrust = $req_max_thrust;

    if ($weight_mode == 1 || $weight_mode == 2) {
        $candidate_hover_thrust = $true_max_thrust * $hv_thr;
        $actual_total_weight = $candidate_hover_thrust * $num_motors * $tru_coef * $coaxial_eff;
        $candidate_req_max_thrust = $true_max_thrust;
    }

    if ($actual_total_weight <= 0 || $candidate_hover_thrust <= 0) {
        return null;
    }

    list($hover_current_total, $hover_current_single) = selection_v2_hover_current_total($row, $candidate_hover_thrust, $true_max_thrust, $air_density, $ke, $kn, $nmax1, $num_motors, $db_voltage, $calc_voltage);
    if ($hover_current_total <= 0 || $hover_current_single <= 0) {
        return null;
    }

    $min_mah = $mission['hover_time'] / 60.0 * $hover_current_total * 1000 / 0.9;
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

    $max_current_total = 0.5 + $max_current * $mission['axes'] * $mission['props_per_axis'];
    $required_c = $max_current_total / ($chose_mah / 1000.0);
    $profile_continuous_c = max(0.1, floatval($battery_profile['continuous_c']));
    $recommended_c = max(10.0, round($required_c * 3 / 5 + 0.499, 0) * 5);
    $chose_ic = min($recommended_c, $profile_continuous_c);
    $battery_c_ratio = $required_c / $profile_continuous_c;

    $hover_time_fin = $chose_mah * 0.9 / 1000 / $hover_current_total * 60;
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
    $hover_eff = ($candidate_hover_thrust * $num_motors * 1000) / ($hover_current_total * $calc_voltage);
    if ($weight_mode == 1) {
        $payload_target = max(0.1, $input_weight);
    } else if ($weight_mode == 2) {
        $payload_target = max(0.1, $input_weight - 0.16 * $actual_total_weight);
    } else {
        $payload_target = max(0.1, $actual_total_weight * 0.20);
    }
    $speed_mission = $mission;
    $speed_mission['total_weight'] = $actual_total_weight;
    $forward_speed = selection_v2_estimate_forward_speed($speed_mission, $prop_size, $thrust_ratio, $air_density);

    $scores = array(
        'endurance' => selection_v2_target_score($hover_time_fin, $mission['hover_time']),
        'payload' => selection_v2_target_score($free_load_fin, $payload_target),
        'efficiency' => selection_v2_efficiency_score($hover_eff),
        'current_margin' => selection_v2_current_margin_score($current_usage),
        'thrust_margin' => selection_v2_thrust_margin_score($thrust_ratio),
        'lightweight' => selection_v2_lightweight_score($power_mass_total, $actual_total_weight),
        'voltage_conservative' => selection_v2_voltage_score($voltage_s),
        'speed' => selection_v2_speed_score($forward_speed, $mission['speed'])
    );

    $score = 0.0;
    foreach ($scores as $key => $value) {
        if (isset($weights[$key])) {
            $score += $weights[$key] * $value;
        }
    }
    if ($battery_c_ratio > 1.0) {
        $score -= min(0.45, 0.20 + ($battery_c_ratio - 1.0) * 0.20);
    }

    $max_thrust_ok = $true_max_thrust >= $candidate_req_max_thrust;
    $current_ok = $current_usage <= floatval($preferences['hard_constraints']['current_usage_max']);
    $battery_fit_ok = $weight_mode == 0 ? $min_mah <= $max_mah * 1.05 : $battery_mass_available > 0;
    $hover_ok = $hover_time_fin >= $mission['hover_time'] * 0.98;
    $thrust_min_ok = $thrust_ratio >= floatval($preferences['hard_constraints']['thrust_ratio_min']);
    $speed_ok = $mission['speed'] <= 0 || $forward_speed >= $mission['speed'] * 0.98;
    $battery_c_ok = $battery_c_ratio <= 1.0;

    $full_match = $max_thrust_ok && $current_ok && $battery_fit_ok && $hover_ok && $thrust_min_ok && $speed_ok && $battery_c_ok;
    if (!$full_match) {
        $score -= 0.35;
        if (!$max_thrust_ok) {
            $score -= 0.30;
        }
        if (!$current_ok) {
            $score -= 0.20;
        }
        if (!$speed_ok) {
            $score -= 0.25;
        }
        if (!$battery_c_ok) {
            $score -= 0.20;
        }
    }

    $theta = 2 * 3.1415926 / $mission['axes'];
    $rmax = $prop_size * 1.133 * 0.0254 * 1000 / 2;
    $dframe = (1 + 1 / sin($theta / 2)) * $rmax * 2 - $prop_size * 0.0254 * 1000;
    if ($dframe > 1000) {
        $dframe = round($dframe / 100 + 0.499, 0) * 100;
    } else {
        $dframe = round($dframe / 10 + 0.4999, 0) * 10;
    }

    $pack_resistance = flyeval_battery_pack_resistance($battery_profile, $chose_mah, $voltage_s);
    $load_voltage = flyeval_voltage_under_load($calc_voltage, $cutoff_voltage, $hover_current_total, $pack_resistance);
    $chose_batt = $battery_profile['result_label'] . ' ' . intval($voltage_s) . 'S-' . selection_v2_format_number($nominal_voltage, 1) . 'V-' . selection_v2_format_number($chose_ic, 1) . 'C-' . intval($chose_mah) . 'mAh';

    return array(
        'uid' => md5($row['MotorBrand'] . '|' . $row['MotorModel'] . '|' . $row['PropModel'] . '|' . $row['VoltageV']),
        'MotorBrand' => $row['MotorBrand'],
        'MotorModel' => $row['MotorModel'],
        'PropModel' => $row['PropModel'],
        'RecESC' => $row['RecESC'],
        'VoltageV' => $voltage_s,
        'family' => selection_v2_motor_family($row['MotorBrand'], $row['MotorModel']),
        'score' => $score,
        'full_match' => $full_match,
        'hvTimeFin' => selection_v2_format_number($hover_time_fin, 1),
        'freeLoadFin' => selection_v2_format_number($free_load_fin, 1),
        'forwardSpeed' => selection_v2_format_number($forward_speed, 1),
        'TotWei' => selection_v2_format_number($actual_total_weight, 2),
        'ChoseBatt' => $chose_batt,
        'ChoseMah' => intval($chose_mah),
        'BatteryType' => $battery_profile['key'],
        'VoltageRaw' => $row['VoltageV'],
        'Dframe' => intval($dframe),
        'metrics' => array(
            'true_max_thrust' => $true_max_thrust,
            'hover_current_total' => $hover_current_total,
            'hover_current_single' => $hover_current_single,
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
            'forward_speed' => $forward_speed,
            'scores' => $scores
        )
    );
}

function selection_v2_run($key, $pref_json) {
    $started_at = microtime(true);
    $mission = selection_v2_parse_key($key);
    if ($mission === null || $mission['axes'] <= 0 || $mission['props_per_axis'] <= 0 || $mission['total_weight'] <= 0) {
        selection_v2_log_event('invalid_key', $key, $mission, null, array('error' => '12'), round((microtime(true) - $started_at) * 1000, 2));
        return ';12;';
    }

    $preferences = selection_v2_resolve_preferences($mission['design_purpose'], $pref_json);
    $design = selection_v2_design_weights($mission['design_purpose']);
    $hv_weight = $design[0];
    $payload_weight = $design[1];
    $move_weight = $design[2];

    $hv_thr = $hv_weight * 0.47 + $move_weight * 0.2 + $payload_weight * 0.75;
    if ($hv_thr <= 0) {
        $hv_thr = 0.47;
    }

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

    $sqltool = new sqltool();
    $sql = "select * from $database_name where ($brand_clause) and CAST(MaxCurrent AS DECIMAL(18,6)) > 0 and CAST(MaxSpeed AS DECIMAL(18,6)) > 0 and CAST(MaxThrustKg AS DECIMAL(18,6)) > 0 and CAST(MassMotPropESC AS DECIMAL(18,6)) > 0";
    $res = $sqltool->execute_dql($sql);

    $full = array();
    $partial = array();
    while ($row = mysql_fetch_array($res)) {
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

    $use = $full;
    $warning = '';
    if (count($use) == 0) {
        $use = $partial;
        $warning = '33';
    }
    if (count($use) == 0) {
        selection_v2_log_event('no_result', $key, $mission, $preferences, array(
            'full_count' => count($full),
            'partial_count' => count($partial),
            'selected_count' => 0,
            'error' => '12'
        ), round((microtime(true) - $started_at) * 1000, 2));
        return ';12;';
    }

    usort($use, function($a, $b) {
        if ($a['score'] == $b['score']) {
            return 0;
        }
        return ($a['score'] > $b['score']) ? -1 : 1;
    });

    $top_k = 8;
    if (isset($preferences['candidate_limits']['visible_top_k'])) {
        $top_k = intval($preferences['candidate_limits']['visible_top_k']);
    }
    $selected = selection_v2_diverse_top($use, $top_k, $preferences);

    $parts = array();
    foreach ($selected as $candidate) {
        $parts[] = selection_v2_build_result_string($candidate);
    }

    selection_v2_log_event($warning === '' ? 'ok' : 'partial_warning', $key, $mission, $preferences, array(
        'full_count' => count($full),
        'partial_count' => count($partial),
        'selected_count' => count($selected),
        'warning' => $warning
    ), round((microtime(true) - $started_at) * 1000, 2));

    return ';;' . $warning . ';' . implode(';', $parts);
}

?>
