<?php

// Prepare the thrust curve once so the limit check and the inverse lookup agree.
function flyeval_hover_thrust_curve($points, $density, $active_voltage, $reference_voltage, $max_thrust, $formula) {
    $measured = array();
    foreach ($points as $point) {
        $throttle = floatval($point['throttle']);
        if ($throttle > 1.5) {
            $throttle /= 100.0;
        }
        if ($throttle > 0 && $point['thrust_kg'] > 0) {
            $measured[] = array($throttle, $point['thrust_kg'] * $density / 1.293);
        }
    }
    if (!$measured || $active_voltage <= 0 || $reference_voltage <= 0) {
        return $formula;
    }
    usort($measured, function ($a, $b) {
        return $a[0] == $b[0] ? 0 : ($a[0] < $b[0] ? -1 : 1);
    });
    $last = count($measured) - 1;
    $voltage_ratio = $active_voltage / $reference_voltage;
    return function ($throttle) use ($measured, $last, $voltage_ratio, $max_thrust, $formula) {
        $reference_throttle = $throttle * $voltage_ratio;
        if ($reference_throttle < $measured[0][0] || $reference_throttle > $measured[$last][0]) {
            $edge = $reference_throttle < $measured[0][0] ? $measured[0] : $measured[$last];
            $edge_formula = $formula($edge[0] / $voltage_ratio);
            $scale = $edge_formula > 0.000001 ? min($edge[1], $max_thrust) / $edge_formula : 1.0;
            return min($max_thrust, $formula($throttle) * $scale);
        }
        if ($reference_throttle <= $measured[0][0]) {
            return min($max_thrust, $measured[0][1]);
        }
        for ($i = 1; $i <= $last; $i++) {
            $upper = $measured[$i];
            if ($reference_throttle <= $upper[0]) {
                $lower = $measured[$i - 1];
                $span = $upper[0] - $lower[0];
                $fraction = $span > 0.000001 ? ($reference_throttle - $lower[0]) / $span : 0.0;
                return min($max_thrust, $lower[1] + ($upper[1] - $lower[1]) * $fraction);
            }
        }
        return min($max_thrust, $measured[$last][1]);
    };
}

function flyeval_hover_throttle_fraction($thrust_at, $target_thrust, $limit = 1.0) {
    if ($target_thrust <= 0 || $target_thrust > $thrust_at($limit)) {
        return null;
    }
    $low = 0.0;
    $high = $limit;
    for ($i = 0; $i < 26; $i++) {
        $mid = ($low + $high) / 2.0;
        if ($thrust_at($mid) < $target_thrust) {
            $low = $mid;
        } else {
            $high = $mid;
        }
    }
    return $high;
}
