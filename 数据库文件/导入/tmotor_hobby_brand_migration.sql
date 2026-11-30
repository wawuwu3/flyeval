-- T-MOTOR Hobby 品牌拆分：仅迁移已确认的 7 个型号，可重复执行
USE bdm258386620_db;
UPDATE `remodel_uavprop10k_test` SET `MotorBrand`='T-MOTOR HOBBY' WHERE `MotorBrand`='T-MOTOR' AND `MotorModel` IN ('F1204 KV6500', 'F100 1100KV', 'F2004 KV1700', 'F50 2150KV', 'F30 3S', 'F30 4S', 'F30 6S');
SELECT `MotorBrand`, `MotorModel`, COUNT(*) AS `RowCount` FROM `remodel_uavprop10k_test` WHERE `MotorBrand` IN ('T-MOTOR', 'T-MOTOR HOBBY') AND `MotorModel` IN ('F1204 KV6500', 'F100 1100KV', 'F2004 KV1700', 'F50 2150KV', 'F30 3S', 'F30 4S', 'F30 6S') GROUP BY `MotorBrand`, `MotorModel` ORDER BY `MotorBrand`, `MotorModel`;
