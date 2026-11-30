<?php
// Read the live catalog; never change motor or pricing records.
$engine = isset($argv[1]) ? $argv[1] : dirname(__FILE__) . '/../php/selection_v2_engine.php';
require $engine;
function availability_expect($condition, $message) {
    if (!$condition) { fwrite(STDERR, $message . "\n"); exit(1); }
}
availability_expect(abs(selection_battery_price_estimate_cny(array(
    'BatteryEnergyWh'=>50, 'BatteryMassKg'=>50 / 120, 'ChoseC'=>25, 'BatteryType'=>'lipo'
)) - 241.07) < 0.1, 'Battery estimate differs from the stored model curve');
$key = '4:1,0,3,20,0,3,0,0';
$normal = selection_v2_run($key, '{"weights":{"cost_effectiveness":0}}', true);
availability_expect(!empty($normal['success']), 'Regular recommendation failed');
$missing = 0;
foreach ($normal['candidates'] as $candidate) {
    $motor = $candidate['motor'];
    availability_expect(isset($motor['sale_status']), 'Missing public sale status');
    availability_expect($candidate['aircraft']['estimated_price_cny'] > 0, 'Missing aircraft estimate');
    $breakdown = $candidate['aircraft']['price_breakdown'];
    availability_expect($breakdown['battery_cny'] > 0 && $breakdown['battery_price_kind'] === 'predicted',
        'Missing predicted battery price');
    $expected = ($breakdown['motor_set_cny'] + $breakdown['esc_set_cny']
        + $breakdown['propeller_set_cny'] + $breakdown['battery_cny'])
        * $breakdown['size_factor'];
    availability_expect(abs($candidate['aircraft']['estimated_price_cny'] - $expected) < 0.03,
        'Aircraft estimate does not match component sum and size factor');
    if (!$motor['price_known']) {
        $missing++;
        availability_expect($motor['sale_status'] === 'no_price', 'Missing price was incorrectly marked delisted');
        availability_expect($motor['unit_price_cny'] === null, 'Missing price must not become a zero-yuan quote');
        availability_expect($motor['price_kind'] === 'predicted'
            && $motor['display_unit_price_cny'] > 0
            && $motor['prediction']['is_verified'] === false,
            'Unpriced selection motor must show a labeled prediction');
    }
}
availability_expect($missing > 0, 'Fixture no longer covers an unpriced motor');
$value = selection_v2_run($key, '{"ranking":"min_motor_price"}', true);
availability_expect(!empty($value['success']) && count($value['candidates']) > 0, 'Priced recommendation failed');
foreach ($value['candidates'] as $candidate) {
    $motor = $candidate['motor'];
    availability_expect($candidate['aircraft']['estimated_price_cny'] > 0
        && $motor['sale_status'] !== 'delisted', 'Value recommendation lacks an aircraft estimate');
}
$prices = array_map(function($candidate) { return $candidate['aircraft']['estimated_price_cny']; }, $value['candidates']);
$sorted_prices = $prices;
sort($sorted_prices, SORT_NUMERIC);
availability_expect($prices === $sorted_prices, 'Value results are not ordered by aircraft estimate');
echo json_encode(array('regular_count'=>count($normal['candidates']), 'unpriced_regular_count'=>$missing,
    'priced_value_count'=>count($value['candidates']))) . "\n";
