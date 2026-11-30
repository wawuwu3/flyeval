CREATE TABLE IF NOT EXISTS motor_price_contribution (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  motor_num VARCHAR(255) NOT NULL,
  brand VARCHAR(255) NOT NULL,
  model VARCHAR(255) NOT NULL,
  amount DECIMAL(12,2) NOT NULL,
  currency CHAR(3) NOT NULL,
  source_url VARCHAR(1000) NOT NULL,
  note VARCHAR(500) NOT NULL DEFAULT '',
  session_id VARCHAR(96) NOT NULL DEFAULT '',
  status VARCHAR(32) NOT NULL DEFAULT 'pending_review',
  created_at DATETIME NOT NULL,
  reviewed_at DATETIME NULL,
  PRIMARY KEY (id),
  KEY idx_motor_price_contribution_model (brand, model),
  KEY idx_motor_price_contribution_status (status, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;
