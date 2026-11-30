<?php
$engine = isset($argv[1]) ? $argv[1] : dirname(__FILE__) . '/../php/selection_v2_engine.php';
require dirname($engine) . '/mysql.class.php';
require dirname(__FILE__) . '/../php/motor_price_prediction.php';
function prediction_expect($ok, $message) { if (!$ok) { fwrite(STDERR, $message . "\n"); exit(1); } }
$db = new sqltool();
$fixture = array('MotorBrand'=>'Actro', 'MotorModel'=>'C-4 KV1900', 'price_known'=>false, 'MotorPriceStatus'=>'no_price');
$attached = selection_v2_attach_motor_predictions(array($fixture), 4);
$prediction = motor_prediction_display($attached[0]);
prediction_expect($prediction && $prediction['unit_price_cny'] === 421.32 && $prediction['set_price_cny'] === 1685.28, 'Database prediction and motor count mismatch');
prediction_expect(!$attached[0]['price_known'] && $attached[0]['MotorPriceStatus'] === 'no_price', 'Estimate promoted to a real sale price');
prediction_expect(strpos(motor_prediction_legacy_token($attached[0]), 'predicted:421.32:high:') === 0, 'Classic UI token lost estimate identity');
$fields = motor_prediction_public_fields($attached[0]);
prediction_expect($fields['price_kind'] === 'predicted' && $fields['prediction']['is_verified'] === false, 'Public estimate metadata missing');
$real = $attached[0]; $real['price_known']=true; $real['MotorUnitPriceCny']=99; $real['MotorTotalPriceCny']=396;
prediction_expect(motor_prediction_display($real) === null && motor_prediction_public_fields($real)['price_kind'] === 'observed', 'Real prices must take precedence');
$delisted = $attached[0]; $delisted['MotorPriceStatus']='delisted';
prediction_expect(motor_prediction_display($delisted) === null, 'Delisting must take precedence over estimate');
$catalog_fixture = array('MotorBrand'=>'SunnySky', 'MotorModel'=>'M8 KV100', 'MotorKV'=>100,
    'MaxCurrent'=>25, 'price_known'=>false, 'MotorPriceStatus'=>'no_price');
$catalog_attached = selection_v2_attach_motor_predictions(array($catalog_fixture), 4);
$catalog_prediction = motor_prediction_display($catalog_attached[0]);
prediction_expect($catalog_prediction && $catalog_prediction['unit_price_cny'] === 268.4
    && $catalog_prediction['set_price_cny'] === 1073.6, 'Catalog estimate missing or motor count mismatch');
prediction_expect($catalog_prediction['risk_level'] === 'high' && $catalog_prediction['is_verified'] === false
    && motor_prediction_public_fields($catalog_attached[0])['price_kind'] === 'predicted',
    'Catalog estimate must be labeled as an unverified prediction');
$catalog_real = $catalog_fixture; $catalog_real['price_known'] = true;
$catalog_real['MotorUnitPriceCny'] = 99; $catalog_real['MotorTotalPriceCny'] = 396;
$catalog_delisted = $catalog_fixture; $catalog_delisted['MotorPriceStatus'] = 'delisted';
$protected = selection_v2_attach_motor_predictions(array($catalog_real, $catalog_delisted), 4);
prediction_expect(motor_prediction_public_fields($protected[0])['price_kind'] === 'observed'
    && motor_prediction_display($protected[1]) === null, 'Catalog estimate overrode a quote or delisting');
$changed = $catalog_fixture; $changed['MaxCurrent'] = 26;
$changed_attached = selection_v2_attach_motor_predictions(array($changed), 4);
prediction_expect(motor_prediction_display($changed_attached[0]) === null, 'Stale catalog parameters were accepted');
echo json_encode(array('prediction_from_database'=>$prediction, 'prediction_from_catalog'=>$catalog_prediction,
    'real_price_precedence'=>true, 'delisting_precedence'=>true, 'estimates_excluded_from_real_price'=>true)) . "\n";
