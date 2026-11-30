CREATE TABLE IF NOT EXISTS `ai_ip_access` (
  `ip_address` VARCHAR(45) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `total_attempts` BIGINT UNSIGNED NOT NULL DEFAULT 0,
  `total_ai_requests` BIGINT UNSIGNED NOT NULL DEFAULT 0,
  `total_rejected` BIGINT UNSIGNED NOT NULL DEFAULT 0,
  `first_seen_at` DATETIME NOT NULL,
  `last_request_at` DATETIME NOT NULL,
  `is_blocked` TINYINT(1) UNSIGNED NOT NULL DEFAULT 0,
  `blocked_until` DATETIME DEFAULT NULL,
  `block_reason` VARCHAR(255) DEFAULT NULL,
  `updated_at` DATETIME NOT NULL,
  PRIMARY KEY (`ip_address`),
  KEY `idx_ai_ip_blocked` (`is_blocked`, `blocked_until`),
  KEY `idx_ai_ip_last_request` (`last_request_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

CREATE TABLE IF NOT EXISTS `ai_request_log` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `ip_address` VARCHAR(45) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `requested_at` DATETIME NOT NULL,
  `completed_at` DATETIME DEFAULT NULL,
  `result_status` VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin NOT NULL DEFAULT 'pending',
  `prompt_bytes` INT UNSIGNED NOT NULL DEFAULT 0,
  `latency_ms` INT UNSIGNED DEFAULT NULL,
  `http_status` SMALLINT UNSIGNED DEFAULT NULL,
  `error_code` VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_ai_request_ip_time` (`ip_address`, `requested_at`),
  KEY `idx_ai_request_time` (`requested_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;
