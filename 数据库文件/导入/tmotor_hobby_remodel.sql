-- T-MOTOR Hobby(F系列多旋翼) remodel_uavprop10k_test 行 (供WAMP导入)
-- 由 tmotor_hobby_remodel_build.py 生成；品牌 T-MOTOR HOBBY，型号去前缀
USE bdm258386620_db;
DELETE FROM `remodel_uavprop10k_test` WHERE `MotorBrand` IN ('T-MOTOR', 'T-MOTOR HOBBY') AND `MotorModel` IN ('F1204 KV6500', 'F100 1100KV', 'F2004 KV1700', 'F50 2150KV', 'F30 3S', 'F30 4S', 'F30 6S');  -- 幂等：清理拆分前后Hobby行
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F1204 KV6500', 'GF3016', '2', '3', '6500', '153.53', '3.79', '0.02574', '45', '225.47', '3.8841', '0.88439', '7', '通用电调 10A', '0.96', '52000');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F100 1100KV', 'GF7040-3', '6', '7', '1100', '2033.89', '6.52', '0.126964', '89', '3.3231', '7.9929', '-1.397', '45.59', '通用电调 50A', '0.96', '26400');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F2004 KV1700', 'GF4023', '6', '4', '1700', '857.41', '3.93', '0.0480135', '65', '13.589', '10.612', '-0.6702', '21.2', '通用电调 25A', '0.96', '40800');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F2004 KV1700', 'GT5125', '6', '5.1', '1700', '929.72', '3.86', '0.05042', '67', '21.111', '2.4254', '0.55482', '21.2', '通用电调 25A', '0.96', '40800');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F50 2150KV', 'TMHOBBY F5146', '6', '5.1', '2150', '1407', '4.5', '0.0849449', '102', '7.3803', '7.0582', '0.16275', '54.8', '通用电调 60A', '0.96', '51600');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F30 6S', 'GF3020-3', '6', '3', '2362', '433', '2.55', '0.0344255', '93.3', '32.615', '11.721', '0.14872', '11', '通用电调 15A', '0.96', '56688');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F30 6S', 'HQ3018-3', '6', '3', '2489', '406', '2.38', '0.0344255', '82.6', '30.814', '12.928', '0.14667', '11', '通用电调 15A', '0.96', '59736');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F30 6S', 'GF3016-3', '6', '3', '2447', '408', '2.55', '0.0344255', '85.2', '34.72', '11.669', '0.14499', '11', '通用电调 15A', '0.96', '58728');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F30 4S', 'GF3020-3', '4', '3', '3293', '351', '2.45', '0.0330284', '67.3', '47.537', '19.783', '0.15642', '13', '通用电调 15A', '0.96', '52688');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F30 4S', 'HQ3018-3', '4', '3', '3457', '319', '2.27', '0.0330284', '61.5', '48.372', '21.085', '0.17257', '13', '通用电调 15A', '0.96', '55312');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F30 4S', 'GF3016-3', '4', '3', '3322', '322', '2.37', '0.0330284', '60.6', '51.981', '19.695', '0.18785', '13', '通用电调 15A', '0.96', '53152');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F30 3S', 'GF3020-3', '3', '3', '4194', '313', '2.47', '0.0323299', '58.4', '70.803', '25.483', '0.19456', '15', '通用电调 15A', '0.96', '50328');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F30 3S', 'HQ3018-3', '3', '3', '4395', '287', '2.36', '0.0323299', '55.3', '70.445', '27.281', '0.18292', '15', '通用电调 15A', '0.96', '52740');
INSERT INTO `remodel_uavprop10k_test` VALUES ('T-MOTOR HOBBY', 'F30 3S', 'GF3016-3', '3', '3', '4308', '306', '2.59', '0.0323299', '51.4', '74.688', '23.519', '0.2085', '15', '通用电调 15A', '0.96', '51696');
