CREATE TABLE IF NOT EXISTS motor_price_observation (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  motor_num VARCHAR(255) NOT NULL,
  brand VARCHAR(255) NOT NULL,
  model VARCHAR(255) NOT NULL,
  amount DECIMAL(12,2) NOT NULL,
  currency CHAR(3) NOT NULL,
  price_cny DECIMAL(12,2) NOT NULL,
  source_name VARCHAR(120) NOT NULL,
  source_url VARCHAR(1000) NOT NULL,
  match_method VARCHAR(80) NOT NULL,
  checked_at DATETIME NOT NULL,
  PRIMARY KEY (id),
  KEY idx_motor_price_model (brand, model),
  KEY idx_motor_price_checked (checked_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

ALTER TABLE motor
  ADD COLUMN price_amount DECIMAL(12,2) NULL AFTER price,
  ADD COLUMN price_currency CHAR(3) NULL AFTER price_amount,
  ADD COLUMN price_cny DECIMAL(12,2) NULL AFTER price_currency,
  ADD COLUMN price_source_name VARCHAR(120) NULL AFTER price_cny,
  ADD COLUMN price_source_url VARCHAR(1000) NULL AFTER price_source_name,
  ADD COLUMN price_checked_at DATETIME NULL AFTER price_source_url,
  ADD COLUMN price_match_status VARCHAR(32) NOT NULL DEFAULT 'unsearched' AFTER price_checked_at;
