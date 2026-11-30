<?php
require_once dirname(dirname(__FILE__)) . '/selection_v2_engine.php';
function price_check($ok, $message) {
    if (!$ok) { fwrite(STDERR, $message . "\n"); exit(1); }
}
list($tier, $ratio) = selection_v2_endurance_tier(29.7, 30, array());
price_check($tier === 0, 'Existing shared endurance tolerance');
$cheap = array('full_match' => true, 'AircraftPriceEstimateCny' => 11348.64,
    'MotorPriceStatus' => 'available', 'endurance_ratio' => $ratio);
$expensive = $cheap;
$expensive['AircraftPriceEstimateCny'] = 15961.32;
$expensive['endurance_ratio'] = 1.02;
$partial = $cheap; $partial['full_match'] = false; $partial['AircraftPriceEstimateCny'] = 1;
$delisted = $cheap; $delisted['MotorPriceStatus'] = 'delisted'; $delisted['AircraftPriceEstimateCny'] = 2;
$unknown = $cheap; $unknown['AircraftPriceEstimateCny'] = null;
$selected = selection_v2_min_price_candidates(array($expensive, $cheap, $partial, $delisted, $unknown), 8);
price_check(count($selected) === 2, 'Only feasible, priced and available candidates');
price_check($selected[0]['AircraftPriceEstimateCny'] == 11348.64, 'Same feasibility tolerance for minimum-price ranking');
echo "PASS: shared feasibility and minimum aircraft price ranking.\n";
