<?php

function flyeval_aero_profiles() {
    return array(
        '0' => array('coef' => 1.8, 'label' => '非常好', 'label_en' => 'excellent'),
        '1' => array('coef' => 2.1, 'label' => '好', 'label_en' => 'good'),
        '2' => array('coef' => 2.4, 'label' => '一般', 'label_en' => 'medium'),
        '3' => array('coef' => 2.7, 'label' => '差', 'label_en' => 'poor'),
        '4' => array('coef' => 3.0, 'label' => '很差', 'label_en' => 'very poor')
    );
}

function flyeval_normalize_aero_shape($shape) {
    if (strtolower(trim(strval($shape))) === 'custom') {
        return 'custom';
    }
    $key = is_numeric($shape) ? strval(intval($shape)) : '2';
    $profiles = flyeval_aero_profiles();
    return isset($profiles[$key]) ? $key : '2';
}

function flyeval_aero_profile($shape, $custom_coef) {
    $key = flyeval_normalize_aero_shape($shape);
    if ($key === 'custom') {
        $coef = is_numeric($custom_coef) ? floatval($custom_coef) : 2.4;
        $coef = min(10.0, max(0.1, $coef));
        return array(
            'shape' => 'custom',
            'coef' => $coef,
            'label' => '自定义',
            'label_en' => 'custom',
            'source' => 'custom'
        );
    }

    $profiles = flyeval_aero_profiles();
    return array(
        'shape' => $key,
        'coef' => $profiles[$key]['coef'],
        'label' => $profiles[$key]['label'],
        'label_en' => $profiles[$key]['label_en'],
        'source' => 'preset'
    );
}

function flyeval_forward_throttle_limit() {
    return 0.90;
}

function flyeval_aero_stable_thrust($max_total_thrust) {
    $throttle = flyeval_forward_throttle_limit();
    return max(0.0, floatval($max_total_thrust)) * $throttle * $throttle;
}

function flyeval_aero_projected_area($frame_mm) {
    $frame_m = floatval($frame_mm) / 1000.0;
    if ($frame_m <= 0) {
        return 0.0;
    }
    return max(0.01, ($frame_m / sqrt(2.0)) * ($frame_m / sqrt(2.0)) * 0.75);
}

function flyeval_aero_max_tilt_deg($total_weight, $available_total_thrust) {
    $total_weight = floatval($total_weight);
    $available_total_thrust = max(0.0, floatval($available_total_thrust));
    if ($total_weight <= 0 || $available_total_thrust <= $total_weight) {
        return 0.0;
    }
    $ratio = min(1.0, max(0.0, $total_weight / $available_total_thrust));
    return max(0.0, acos($ratio) * 180.0 / pi());
}

function flyeval_aero_drag_at_pitch($aero_coef, $pitch_rad) {
    $coef = min(10.0, max(0.1, floatval($aero_coef))) * 0.6;
    $pitch_rad = max(0.0, floatval($pitch_rad));
    return $coef * (1.0 - pow(cos($pitch_rad), 3))
        + $coef * (1.0 - pow(sin($pitch_rad), 3));
}

function flyeval_aero_speed_at_pitch($total_weight, $pitch_rad, $frame_mm, $air_density, $aero_coef) {
    $total_weight = floatval($total_weight);
    $pitch_rad = floatval($pitch_rad);
    $air_density = floatval($air_density);
    $area = flyeval_aero_projected_area($frame_mm);
    $drag = flyeval_aero_drag_at_pitch($aero_coef, $pitch_rad);
    if ($total_weight <= 0 || $pitch_rad <= 0 || $air_density <= 0 || $area <= 0 || $drag <= 0) {
        return 0.0;
    }
    return sqrt(2.0 * $total_weight * tan($pitch_rad) * 9.80665 / ($drag * $air_density * $area));
}

function flyeval_aero_max_forward_speed($total_weight, $available_total_thrust, $frame_mm, $air_density, $aero_coef) {
    $max_tilt_deg = flyeval_aero_max_tilt_deg($total_weight, $available_total_thrust);
    $max_pitch_rad = $max_tilt_deg * pi() / 180.0;
    if ($max_pitch_rad < 0.01) {
        return 0.0;
    }

    return flyeval_aero_speed_at_pitch($total_weight, $max_pitch_rad, $frame_mm, $air_density, $aero_coef);
}
