<?php
// 实测型号清单：加载 config/shice_whitelist.json，供首页评估 / 逆向求解统一过滤「实测数据库」。
// 清单由 scratchpad/gen_whitelist.py 生成（DB 型号 × CSV 实测曲线，按改进后的 ee_norm_key 匹配）。

function shice_load() {
    static $wl = null;
    if ($wl !== null) return $wl;
    $wl = array('brands' => array(), 'by_brand' => array(), 'models' => array());
    $path = dirname(__FILE__) . '/config/shice_whitelist.json';
    if (is_readable($path)) {
        $data = json_decode(file_get_contents($path), true);
        if (is_array($data)) {
            foreach ($data as $brand => $models) {
                if (!is_array($models)) continue;
                $wl['brands'][] = $brand;
                $wl['by_brand'][$brand] = $models;
                foreach ($models as $m) { $wl['models'][] = $m; }
            }
        }
    }
    return $wl;
}

// 实测品牌列表（有实测曲线的品牌）
function shice_brands() { $w = shice_load(); return $w['brands']; }

// 某品牌下的实测型号列表
function shice_models_of($brand) {
    $w = shice_load();
    return isset($w['by_brand'][$brand]) ? $w['by_brand'][$brand] : array();
}

// 全部实测型号（扁平）
function shice_all_models() { $w = shice_load(); return $w['models']; }

// 生成 SQL 片段： MotorModel IN ('...','...')（型号名来自本地清单，可信，用 addslashes 转义）。
// 清单为空时返回 0（不放行任何行，避免误把全库当实测）。
function shice_model_in_sql() {
    $models = shice_all_models();
    if (empty($models)) return '0';
    $esc = array();
    foreach ($models as $m) { $esc[] = "'" . addslashes($m) . "'"; }
    return 'MotorModel IN (' . implode(',', $esc) . ')';
}

// ────────────────────────────────────────────────────────────────────────────
// 组合级实测白名单：config/shice_combo_whitelist.json = {品牌:{型号:[有实测曲线的桨,...]}}。
// 由 scratchpad/gen_combo.php 生成——遍历 DB 全部 (品牌,型号,桨) 组合，用与 ee_load_uavprop_points
// 完全一致的匹配规则（ee_norm_key 型号子串 + 桨双向子串 + 有效点 thrust/rpm>0）判定 CSV 是否真有实测点。
// 型号级白名单（上面几个函数）只保证「该型号有某些实测」，组合级则精确到「该型号+该桨真有实测曲线」，
// 用于把首页评估/逆向求解的「实测数据库」口径与评估页画实测曲线的口径对齐。
function shice_combo_load() {
    static $cw = null;
    if ($cw !== null) return $cw;
    $cw = array();
    $path = dirname(__FILE__) . '/config/shice_combo_whitelist.json';
    if (is_readable($path)) {
        $data = json_decode(file_get_contents($path), true);
        if (is_array($data)) { $cw = $data; }
    }
    return $cw;
}

// 有实测组合的品牌
function shice_combo_brands() { return array_keys(shice_combo_load()); }

// 某品牌下有实测组合的型号
function shice_combo_models_of($brand) {
    $cw = shice_combo_load();
    return isset($cw[$brand]) ? array_keys($cw[$brand]) : array();
}

// 某品牌+型号下有实测曲线的桨
function shice_combo_props_of($brand, $model) {
    $cw = shice_combo_load();
    return (isset($cw[$brand]) && isset($cw[$brand][$model])) ? $cw[$brand][$model] : array();
}

// SQL 片段：CONCAT(MotorBrand,'|',MotorModel,'|',PropModel) IN ('品牌|型号|桨',...)（清单本地可信，addslashes 转义）。
// 清单为空返回 '0'（不放行任何行，避免误把全库当实测）。
function shice_combo_in_sql() {
    $cw = shice_combo_load();
    $items = array();
    foreach ($cw as $brand => $models) {
        if (!is_array($models)) continue;
        foreach ($models as $model => $props) {
            if (!is_array($props)) continue;
            foreach ($props as $prop) {
                $items[] = "'" . addslashes($brand . '|' . $model . '|' . $prop) . "'";
            }
        }
    }
    if (empty($items)) return '0';
    return "CONCAT(MotorBrand,'|',MotorModel,'|',PropModel) IN (" . implode(',', $items) . ")";
}
