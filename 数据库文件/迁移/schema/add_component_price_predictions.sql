ALTER TABLE esc
  ADD COLUMN predicted_price_cny DECIMAL(12,2) NULL,
  ADD COLUMN price_prediction_method VARCHAR(64) NULL,
  ADD COLUMN price_prediction_source_url VARCHAR(1024) NULL;

ALTER TABLE propeller
  ADD COLUMN predicted_price_cny DECIMAL(12,2) NULL,
  ADD COLUMN price_prediction_method VARCHAR(64) NULL,
  ADD COLUMN price_prediction_source_url VARCHAR(1024) NULL;

CREATE TABLE selection_component_price (
  component_kind VARCHAR(12) NOT NULL,
  model_hash CHAR(40) CHARACTER SET ascii NOT NULL,
  model_key VARCHAR(255) NOT NULL,
  unit_price_cny DECIMAL(12,2) NOT NULL,
  price_kind VARCHAR(16) NOT NULL,
  method VARCHAR(64) NOT NULL,
  source_url VARCHAR(1024) NULL,
  checked_at DATETIME NOT NULL,
  PRIMARY KEY (component_kind, model_hash)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;
