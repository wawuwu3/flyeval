<?php

function selection_v2_config_path($file_name) {
    return dirname(__FILE__) . DIRECTORY_SEPARATOR . 'config' . DIRECTORY_SEPARATOR . $file_name;
}

function selection_v2_load_json_file($file_name) {
    $path = selection_v2_config_path($file_name);
    if (!file_exists($path)) {
        return array();
    }

    $text = file_get_contents($path);
    $data = json_decode($text, true);
    if (!is_array($data)) {
        return array();
    }

    return $data;
}

function selection_v2_load_profiles() {
    return selection_v2_load_json_file('selection_profiles.json');
}

function selection_v2_load_defaults() {
    return selection_v2_load_json_file('selection_v2_defaults.json');
}

function selection_v2_get_default_profile_key($defaults) {
    if (isset($defaults['default_profile']) && $defaults['default_profile'] !== '') {
        return $defaults['default_profile'];
    }
    return 'general';
}

function selection_v2_get_profile_key_for_design($design_purpose_index, $defaults) {
    $index_key = strval(intval($design_purpose_index));
    if (isset($defaults['design_purpose_map'][$index_key])) {
        return $defaults['design_purpose_map'][$index_key];
    }
    return selection_v2_get_default_profile_key($defaults);
}

function selection_v2_allowed_weight_keys($defaults) {
    if (isset($defaults['weight_keys']) && is_array($defaults['weight_keys'])) {
        return $defaults['weight_keys'];
    }
    return array('endurance', 'payload', 'efficiency', 'current_margin', 'thrust_margin', 'lightweight', 'agility', 'voltage_conservative', 'speed', 'cost_effectiveness');
}

function selection_v2_blank_weights($defaults) {
    $keys = selection_v2_allowed_weight_keys($defaults);
    $weights = array();
    foreach ($keys as $key) {
        $weights[$key] = 0.0;
    }
    return $weights;
}

function selection_v2_get_profile_weights($profile_key, $profiles, $defaults) {
    if (!isset($profiles[$profile_key]) || !isset($profiles[$profile_key]['weights']) || !is_array($profiles[$profile_key]['weights'])) {
        $profile_key = selection_v2_get_default_profile_key($defaults);
    }

    $weights = selection_v2_blank_weights($defaults);
    if (isset($profiles[$profile_key]['weights']) && is_array($profiles[$profile_key]['weights'])) {
        foreach ($profiles[$profile_key]['weights'] as $key => $value) {
            if (array_key_exists($key, $weights)) {
                $weights[$key] = floatval($value);
            }
        }
    }

    return selection_v2_normalize_weights($weights, $defaults);
}

function selection_v2_normalize_weights($weights, $defaults) {
    $base = selection_v2_blank_weights($defaults);
    $min_value = 0.0;
    $max_value = 1.0;

    if (isset($defaults['weight_limits']['min'])) {
        $min_value = floatval($defaults['weight_limits']['min']);
    }
    if (isset($defaults['weight_limits']['max'])) {
        $max_value = floatval($defaults['weight_limits']['max']);
    }

    foreach ($base as $key => $unused) {
        if (isset($weights[$key]) && is_numeric($weights[$key])) {
            $value = floatval($weights[$key]);
            if ($value < $min_value) {
                $value = $min_value;
            }
            if ($value > $max_value) {
                $value = $max_value;
            }
            $base[$key] = $value;
        }
    }

    $sum = 0.0;
    foreach ($base as $value) {
        $sum += $value;
    }

    if ($sum <= 0.000001) {
        return $base;
    }

    foreach ($base as $key => $value) {
        $base[$key] = $value / $sum;
    }

    return $base;
}

function selection_v2_decode_pref($pref_json) {
    if ($pref_json === null || $pref_json === '') {
        return array(null, 'empty_pref');
    }

    if (is_array($pref_json)) {
        return array($pref_json, '');
    }

    $data = json_decode($pref_json, true);
    if (!is_array($data)) {
        return array(null, 'invalid_json');
    }

    return array($data, '');
}

function selection_v2_source_is_allowed($source, $defaults) {
    if (!isset($defaults['preference_sources']) || !is_array($defaults['preference_sources'])) {
        return true;
    }
    return in_array($source, $defaults['preference_sources']);
}

function selection_v2_resolve_preferences($design_purpose_index, $pref_json) {
    $defaults = selection_v2_load_defaults();
    $profiles = selection_v2_load_profiles();
    $errors = array();

    $profile_key = selection_v2_get_profile_key_for_design($design_purpose_index, $defaults);
    $source = 'profile';
    $ranking = 'weighted';

    list($pref, $decode_error) = selection_v2_decode_pref($pref_json);
    if ($decode_error !== '' && $decode_error !== 'empty_pref') {
        $errors[] = $decode_error;
    }

    if (is_array($pref)) {
        if (isset($pref['ranking'])) {
            if (in_array($pref['ranking'], array('weighted', 'min_motor_price'), true)) {
                $ranking = $pref['ranking'];
            } else {
                $errors[] = 'unknown_ranking';
            }
        }
        if (isset($pref['profile']) && isset($profiles[$pref['profile']])) {
            $profile_key = $pref['profile'];
        } else if (isset($pref['profile'])) {
            $errors[] = 'unknown_profile';
        }

        if (isset($pref['source']) && selection_v2_source_is_allowed($pref['source'], $defaults)) {
            $source = $pref['source'];
        } else if (isset($pref['source'])) {
            $errors[] = 'unknown_source';
        }
    }

    $weights = selection_v2_get_profile_weights($profile_key, $profiles, $defaults);

    if (is_array($pref) && isset($pref['weights']) && is_array($pref['weights'])) {
        $merged = $weights;
        if (isset($pref['weights']['safety']) && is_numeric($pref['weights']['safety'])) {
            $safety_weight = floatval($pref['weights']['safety']);
            $profile_safety_weight = floatval($weights['current_margin']) + floatval($weights['thrust_margin']);
            if ($profile_safety_weight > 0.000001) {
                $current_ratio = floatval($weights['current_margin']) / $profile_safety_weight;
            } else {
                $current_ratio = 0.6;
            }
            $merged['current_margin'] = $safety_weight * $current_ratio;
            $merged['thrust_margin'] = $safety_weight * (1.0 - $current_ratio);
        }
        foreach ($pref['weights'] as $key => $value) {
            if ($key === 'safety') {
                continue;
            }
            if (array_key_exists($key, $merged) && is_numeric($value)) {
                $merged[$key] = floatval($value);
            } else {
                $errors[] = 'ignored_weight_' . strval($key);
            }
        }
        // Legacy clients treated efficiency as a separate preference.
        if (isset($pref['weights']['efficiency']) && is_numeric($pref['weights']['efficiency'])) {
            $merged['endurance'] = max(floatval($merged['endurance']), floatval($pref['weights']['efficiency']));
            $merged['efficiency'] = 0.0;
        }

        $normalized = selection_v2_normalize_weights($merged, $defaults);
        $sum = 0.0;
        foreach ($normalized as $value) {
            $sum += $value;
        }
        if ($sum <= 0.000001) {
            $errors[] = 'zero_weight_fallback';
            $normalized = selection_v2_get_profile_weights($profile_key, $profiles, $defaults);
        }
        $weights = $normalized;
    }

    return array(
        'profile' => $profile_key,
        'source' => $source,
        'ranking' => $ranking,
        'weights' => $weights,
        'errors' => $errors,
        'hard_constraints' => isset($defaults['hard_constraints']) ? $defaults['hard_constraints'] : array(),
        'mission_priority' => isset($defaults['mission_priority']) ? $defaults['mission_priority'] : array(),
        'candidate_limits' => isset($defaults['candidate_limits']) ? $defaults['candidate_limits'] : array(),
        'diversity_limits' => isset($defaults['diversity_limits']) ? $defaults['diversity_limits'] : array()
    );
}

?>
