-- SmartPrice AI — MySQL production schema
-- =====================================================================
-- 8 relational tables per spec §16. Run in MySQL 8:
--   mysql -u root -p < backend/database/schema.sql
-- For local development WITHOUT a MySQL server, backend/database/db.py
-- derives an equivalent SQLite schema automatically (same DDL translated).

CREATE DATABASE IF NOT EXISTS smartprice_ai
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE smartprice_ai;

-- 1. brands ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS brands (
  brand_id    INT AUTO_INCREMENT PRIMARY KEY,
  brand_name  VARCHAR(80) NOT NULL,
  UNIQUE KEY uq_brand_name (brand_name)
) ENGINE=InnoDB;

-- 2. smartphones -------------------------------------------------------
CREATE TABLE IF NOT EXISTS smartphones (
  phone_id           INT AUTO_INCREMENT PRIMARY KEY,
  brand_id           INT NOT NULL,
  model_name         VARCHAR(120) NOT NULL,
  processor_name     VARCHAR(120),
  processor_tier     TINYINT,
  primary_camera_mp  DECIMAL(5,1),
  selfie_camera_mp   DECIMAL(5,1),
  battery_mah        INT,
  display_type       VARCHAR(40),
  network_type       VARCHAR(10),
  dual_sim           TINYINT NOT NULL DEFAULT 1,
  brightness_nits    INT,
  charging_watts     INT,
  refresh_rate_hz    INT,
  image_url          VARCHAR(400),
  release_date       DATE,
  source_name        VARCHAR(80) NOT NULL,
  external_device_id VARCHAR(120),
  last_specs_update  DATETIME,
  UNIQUE KEY uq_phone (brand_id, model_name),
  KEY idx_phone_brand (brand_id),
  KEY idx_phone_tier (processor_tier),
  CONSTRAINT fk_phone_brand FOREIGN KEY (brand_id) REFERENCES brands(brand_id)
) ENGINE=InnoDB;

-- 3. phone_variants ----------------------------------------------------
CREATE TABLE IF NOT EXISTS phone_variants (
  variant_id  INT AUTO_INCREMENT PRIMARY KEY,
  phone_id    INT NOT NULL,
  ram_gb      INT NOT NULL,
  storage_gb  INT NOT NULL,
  variant_name VARCHAR(160) NOT NULL,
  UNIQUE KEY uq_variant (phone_id, ram_gb, storage_gb),
  KEY idx_variant_phone (phone_id),
  CONSTRAINT fk_variant_phone FOREIGN KEY (phone_id) REFERENCES smartphones(phone_id)
    ON DELETE CASCADE
) ENGINE=InnoDB;

-- 4. retailers ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS retailers (
  retailer_id   INT AUTO_INCREMENT PRIMARY KEY,
  retailer_name VARCHAR(120) NOT NULL,
  website       VARCHAR(200),
  UNIQUE KEY uq_retailer_name (retailer_name)
) ENGINE=InnoDB;

-- 5. retailer_listings -------------------------------------------------
CREATE TABLE IF NOT EXISTS retailer_listings (
  listing_id         INT AUTO_INCREMENT PRIMARY KEY,
  variant_id         INT NOT NULL,
  retailer_id        INT NOT NULL,
  external_listing_id VARCHAR(120),
  product_url        VARCHAR(400),
  availability       VARCHAR(40) NOT NULL DEFAULT 'unknown',
  last_checked       DATETIME,
  UNIQUE KEY uq_listing (variant_id, retailer_id),
  KEY idx_listing_variant (variant_id),
  KEY idx_listing_retailer (retailer_id),
  CONSTRAINT fk_listing_variant FOREIGN KEY (variant_id) REFERENCES phone_variants(variant_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_listing_retailer FOREIGN KEY (retailer_id) REFERENCES retailers(retailer_id)
) ENGINE=InnoDB;

-- 6. price_history -----------------------------------------------------
CREATE TABLE IF NOT EXISTS price_history (
  price_id          INT AUTO_INCREMENT PRIMARY KEY,
  listing_id        INT NOT NULL,
  selling_price     DECIMAL(12,2) NOT NULL,
  mrp               DECIMAL(12,2),
  offer_description VARCHAR(300),
  recorded_at       DATETIME NOT NULL,
  KEY idx_history_listing (listing_id, recorded_at),
  CONSTRAINT fk_history_listing FOREIGN KEY (listing_id) REFERENCES retailer_listings(listing_id)
    ON DELETE CASCADE
) ENGINE=InnoDB;

-- 7. prediction_history ------------------------------------------------
CREATE TABLE IF NOT EXISTS prediction_history (
  prediction_id         INT AUTO_INCREMENT PRIMARY KEY,
  input_features        JSON NOT NULL,
  predicted_class       INT NOT NULL,
  model_name            VARCHAR(80) NOT NULL,
  prediction_probability JSON,
  created_at            DATETIME NOT NULL,
  KEY idx_prediction_time (created_at)
) ENGINE=InnoDB;

-- 8. sync_logs ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS sync_logs (
  sync_id         INT AUTO_INCREMENT PRIMARY KEY,
  provider        VARCHAR(80) NOT NULL,
  sync_type       VARCHAR(40) NOT NULL,
  status          VARCHAR(40) NOT NULL,
  records_updated INT NOT NULL DEFAULT 0,
  error_message   TEXT,
  synced_at       DATETIME NOT NULL,
  KEY idx_sync_time (synced_at)
) ENGINE=InnoDB;
