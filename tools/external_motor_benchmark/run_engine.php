<?php
// Read-only benchmark adapter. Never log evaluation requests or change the database.
putenv('RFLYSIM_SELECTION_V2_DISABLE_LOG=1');
putenv('RFLYSIM_DB_HOST=127.0.0.1');
putenv('RFLYSIM_DB_USER=root');
putenv('RFLYSIM_DB_PASSWORD=');
require dirname(dirname(dirname(__FILE__))) . '/php/selection_v2_engine.php';
if ($argc < 2) { fwrite(STDERR,"Expected catalog or key\n"); exit(2); }
if ($argv[1] === 'catalog') {
    $db = new sqltool();
    $out = array();
    foreach (array(0,9) as $mode) {
        $where = selection_v2_brand_clause($mode);
        if ($mode !== 9) $where .= ' AND '.shice_combo_in_sql();
        $res=$db->execute_dql('SELECT MotorBrand,MotorModel,VoltageV,PropModel,COUNT(*) AS row_count FROM remodel_uavprop10k_test WHERE '.$where.' GROUP BY MotorBrand,MotorModel,VoltageV,PropModel');
        $rows=array();
        while ($r=mysql_fetch_assoc($res)) $rows[]=$r;
        $out[strval($mode)]=$rows;
    }
    echo json_encode($out);
} else {
    $r=selection_v2_run($argv[1],isset($argv[2]) ? $argv[2] : null,true);
    echo json_encode($r);
}
