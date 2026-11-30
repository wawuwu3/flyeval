<?php
// Load pure parser functions without running the authenticated HTTP endpoint.
$parser = dirname(dirname(__FILE__)) . DIRECTORY_SEPARATOR . 'SelectionV2AiParse.php';
$source = file_get_contents($parser);
$prefix = substr($source, 5, strpos($source, "\nselection_v2_ai_enforce_request_security();") - 5);
eval(str_replace('__FILE__', var_export($parser, true), $prefix));
$checks = 0;
function mission_check($condition, $message) {
    global $checks;
    if (!$condition) { fwrite(STDERR, $message . "\n"); exit(1); }
    $checks++;
}
$task = '六旋翼配送，载重2kg，单程10公里，续航30分钟，飞行高度80米，海拔500米';
$parsed = selection_v2_ai_local_parse($task, array());
mission_check($parsed['total_weight'] == 2 && $parsed['weight_sign'] == 1, 'Payload mass and weight mode');
mission_check($parsed['hover_time'] == 30, 'Endurance in minutes');
mission_check($parsed['altitude'] == 500 && $parsed['flight_height_m'] == 80, 'Altitude differs from AGL height');
mission_check($parsed['flight_distance_km'] == 10 && $parsed['flight_distance_kind'] == 'one_way', 'One-way distance');
$round = selection_v2_ai_mission_details('往返距离500米');
mission_check($round['flight_distance_km'] == 0.5 && $round['flight_distance_kind'] == 'round_trip', 'Metres to km');
$short = selection_v2_ai_mission_details('飞行距离50m');
mission_check($short['flight_distance_km'] == 0.05, 'Short distance precision');
foreach (array('航拍无人机', '巡检高度80米', '海拔高度500米', '配送载重2kg，海拔100米', '配送速度10米每秒', '速度20km/h') as $text) {
    $details = selection_v2_ai_mission_details($text);
    mission_check(!isset($details['flight_distance_km']), 'No fabricated distance: ' . $text);
}
mission_check(!isset(selection_v2_ai_mission_details('海拔高度500米')['flight_height_m']), 'Altitude is not AGL height');
$delivery = selection_v2_ai_local_parse('配送10公里', array());
mission_check($delivery['total_weight'] != 10 && $delivery['flight_distance_km'] == 10, 'Distance is not mass');
$long = selection_v2_ai_local_parse('续航尽量长，飞行距离10公里', array());
mission_check($long['hover_time'] != 10, 'Distance is not endurance');
$takeoff = selection_v2_ai_local_parse('整机重量3kg，往返20km', array());
mission_check($takeoff['total_weight'] == 3 && $takeoff['weight_sign'] == 0, 'Whole aircraft mass');
$current = array('flight_distance_km' => 12, 'flight_distance_kind' => 'total', 'flight_height_m' => 80);
$kept = selection_v2_ai_local_parse('保持当前，续航40分钟', $current);
mission_check($kept['flight_distance_km'] == 12 && $kept['flight_height_m'] == 80, 'Keep current mission fields');
$fresh = selection_v2_ai_local_parse('航拍无人机', $current);
mission_check(!isset($fresh['flight_distance_km']), 'New task does not inherit old distance');
$safe = selection_v2_ai_sanitize(array('flight_distance_km' => '12km', 'flight_height_m' => -10), $current);
mission_check(!isset($safe['flight_distance_km']) && !isset($safe['flight_height_m']), 'Invalid numbers rejected');
echo 'Mission parser: ' . $checks . " checks passed\n";
