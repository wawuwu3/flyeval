<?php
require dirname(__FILE__) . '/../php/selection_v2_engine.php';
function expect_price_test($condition, $message) {
    if (!$condition) { fwrite(STDERR, $message . "\n"); exit(1); }
}
function price_fixture($id, $price, $score, $full, $known, $endurance) {
    return array('uid'=>$id, 'AircraftPriceEstimateCny'=>$price, 'score'=>$score,
        'full_match'=>$full, 'price_known'=>$known, 'endurance_ratio'=>$endurance,
        'priority_rank'=>0);
}
$rows = array(
    price_fixture('expensive-high-score', 8000, 1, true, true, 2),
    price_fixture('cheap-invalid', 10, 1, false, true, 1),
    price_fixture('unknown-zero', 0, 1, true, false, 1),
    price_fixture('short-endurance', 20, 1, true, true, .99),
    price_fixture('cheapest', 100, .3, true, true, 1),
    price_fixture('price-tie-better-quality', 100, .8, true, true, 1.1),
    price_fixture('next-price', 200, .9, true, true, 1)
);
$result = selection_v2_min_price_candidates($rows, 8);
$delisted = price_fixture('delisted-old-price', 1, 1, true, true, 1);
$delisted['MotorPriceStatus'] = 'delisted';
expect_price_test(count(selection_v2_min_price_candidates(array($delisted), 8)) === 0, 'Delisted motors with old prices must be excluded');
expect_price_test(selection_v2_motor_price_status(null) === 'no_price', 'Missing price is not a delisting');
expect_price_test(selection_v2_motor_price_status(0) === 'no_price', 'Zero is not a selling price');
expect_price_test(selection_v2_motor_price_status(INF) === 'no_price', 'Infinite price must be rejected');
expect_price_test(selection_v2_motor_price_status(100, 'discontinued') === 'delisted', 'Explicit delisting overrides historical price');
$price_pref = selection_v2_resolve_preferences(0, '{"weights":{"cost_effectiveness":1}}');
expect_price_test(!selection_v2_requires_motor_price($price_pref), 'Estimated aircraft prices must not require verified motor quotes');
expect_price_test(array_map(function($r){return $r['uid'];}, $result) === array(
    'price-tie-better-quality','cheapest','next-price','expensive-high-score'),
    'Aircraft price must dominate score and exclude infeasible, unknown and short-endurance designs');
expect_price_test(count(selection_v2_min_price_candidates(array($rows[1],$rows[2],$rows[3]),8)) === 0,
    'Do not substitute unpriced or infeasible designs when none qualify');
$pref=selection_v2_resolve_preferences(0,'{"ranking":"min_motor_price"}');
expect_price_test($pref['ranking']==='min_motor_price','Explicit policy was discarded');
$pref=selection_v2_resolve_preferences(0,'{"ranking":"arbitrary"}');
expect_price_test($pref['ranking']==='weighted' && in_array('unknown_ranking',$pref['errors']), 'Unknown policy must be rejected');
echo "PASS minimum aircraft price, feasibility, exact endurance, ties, empty pool and preference validation\n";
