<?php
// Read-only price snapshot. No crawler, queue or database mutation.
putenv('RFLYSIM_DB_HOST=127.0.0.1');
putenv('RFLYSIM_DB_USER=root');
putenv('RFLYSIM_DB_PASSWORD=__EMPTY__');
require dirname(dirname(dirname(__FILE__))) . '/php/mysql.class.php';
$db = new sqltool();
$out = array();
$queries = array(
    'motor' => "SELECT num,brand,type,KV,price_amount,price_currency,price_cny,price_source_name,price_source_url,price_checked_at,price_match_status FROM motor WHERE brand IN ('T-MOTOR','SunnySky','HobbyWing','DJI','JFRC','Xoar')",
    'manual_observations' => "SELECT id,brand,model,amount,currency,price_cny,source_name,source_url,checked_at,match_method FROM motor_price_observation WHERE match_method='manual_review' AND price_cny>0 AND brand IN ('T-MOTOR','SunnySky','HobbyWing','DJI','JFRC','Xoar') ORDER BY id DESC"
);
foreach ($queries as $name=>$query) {
    $res=mysql_query($query);
    if (!$res) {fwrite(STDERR,"Price snapshot query failed\n");exit(2);}
    $rows=array();while ($row=mysql_fetch_assoc($res)) {$rows[]=$row;}
    $out[$name]=$rows;
}
echo json_encode($out);
