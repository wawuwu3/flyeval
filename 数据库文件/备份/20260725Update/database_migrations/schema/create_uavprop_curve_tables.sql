-- MySQL 5.1 compatible storage for UAVProp measured curves.
-- The lookup table uses the user-selectable combination as its primary key,
-- while scan and point tables preserve all source scans without duplication.

CREATE TABLE IF NOT EXISTS `uavprop_curve_scan` (
  `scan_id` INT UNSIGNED NOT NULL,
  `source_motor` VARCHAR(96) NOT NULL,
  `source_prop` VARCHAR(96) NOT NULL,
  `scan_group` VARCHAR(32) NOT NULL,
  `reference_voltage_v` DECIMAL(10,3) NOT NULL DEFAULT 0,
  `source_row_start` INT UNSIGNED NOT NULL DEFAULT 0,
  `point_count` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `source_name` VARCHAR(96) NOT NULL DEFAULT 'UAVProp-10K.imputed_backup_clean.csv',
  PRIMARY KEY (`scan_id`),
  UNIQUE KEY `uq_uavprop_curve_scan` (`source_motor`, `source_prop`, `scan_group`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

CREATE TABLE IF NOT EXISTS `uavprop_curve_point` (
  `scan_id` INT UNSIGNED NOT NULL,
  `point_no` SMALLINT UNSIGNED NOT NULL,
  `source_row_no` INT UNSIGNED NOT NULL DEFAULT 0,
  `voltage_v` DECIMAL(10,4) NOT NULL DEFAULT 0,
  `weight_text` VARCHAR(32) NOT NULL DEFAULT '',
  `max_current_text` VARCHAR(32) NOT NULL DEFAULT '',
  `max_power_text` VARCHAR(32) NOT NULL DEFAULT '',
  `throttle_point` DECIMAL(10,6) NOT NULL DEFAULT 0,
  `current_a` DECIMAL(12,6) NOT NULL DEFAULT 0,
  `power_w` DECIMAL(12,3) NOT NULL DEFAULT 0,
  `rpm_display` DECIMAL(12,3) NOT NULL DEFAULT 0,
  `torque_display_nm` DECIMAL(12,6) NOT NULL DEFAULT 0,
  `thrust_g` DECIMAL(12,3) NOT NULL DEFAULT 0,
  `efficiency_g_w` DECIMAL(12,6) NOT NULL DEFAULT 0,
  `motor_temperature` DECIMAL(10,3) NOT NULL DEFAULT 0,
  `resistance_mohm` DECIMAL(12,6) NOT NULL DEFAULT 0,
  `throttle_original` DECIMAL(10,6) NOT NULL DEFAULT 0,
  `throttle_normalized` DECIMAL(10,6) NOT NULL DEFAULT 0,
  `throttle_completed` DECIMAL(10,6) NOT NULL DEFAULT 0,
  `throttle_source` VARCHAR(40) NOT NULL DEFAULT '',
  `rpm_original` DECIMAL(12,3) NOT NULL DEFAULT 0,
  `rpm_normalized` DECIMAL(12,3) NOT NULL DEFAULT 0,
  `torque_original_nm` DECIMAL(12,6) NOT NULL DEFAULT 0,
  `torque_completed_nm` DECIMAL(12,6) NOT NULL DEFAULT 0,
  `torque_source` VARCHAR(40) NOT NULL DEFAULT '',
  `diameter_in` DECIMAL(10,4) NOT NULL DEFAULT 0,
  `pitch_in` DECIMAL(10,4) NOT NULL DEFAULT 0,
  `blades` TINYINT UNSIGNED NOT NULL DEFAULT 2,
  `motor_kv` DECIMAL(10,3) NOT NULL DEFAULT 0,
  `missing_feature_hint` VARCHAR(255) NOT NULL DEFAULT '',
  PRIMARY KEY (`scan_id`, `point_no`),
  KEY `idx_uavprop_curve_point_throttle` (`scan_id`, `throttle_completed`),
  CONSTRAINT `fk_uavprop_curve_point_scan`
    FOREIGN KEY (`scan_id`) REFERENCES `uavprop_curve_scan` (`scan_id`)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

CREATE TABLE IF NOT EXISTS `uavprop_curve_lookup` (
  `curve_key` VARCHAR(191) CHARACTER SET utf8 COLLATE utf8_bin NOT NULL,
  `motor_brand` VARCHAR(64) NOT NULL,
  `motor_model` VARCHAR(96) NOT NULL,
  `prop_model` VARCHAR(96) NOT NULL,
  `voltage_s` DECIMAL(8,2) NOT NULL,
  `scan_id` INT UNSIGNED NOT NULL,
  `matched_point_count` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `selection_voltage_diff_v` DECIMAL(10,3) NOT NULL DEFAULT 0,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`curve_key`),
  KEY `idx_uavprop_curve_lookup_brand` (`motor_brand`),
  KEY `idx_uavprop_curve_lookup_model` (`motor_brand`, `motor_model`),
  KEY `idx_uavprop_curve_lookup_scan` (`scan_id`),
  CONSTRAINT `fk_uavprop_curve_lookup_scan`
    FOREIGN KEY (`scan_id`) REFERENCES `uavprop_curve_scan` (`scan_id`)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8;
