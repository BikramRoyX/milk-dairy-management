# Phase 1 relational changes for installations using the existing schema.sql.
# Run once against the dairy database before deploying this application revision.
USE dairy;

CREATE TABLE IF NOT EXISTS invoice_items (
  item_id INT AUTO_INCREMENT PRIMARY KEY,
  bill_id INT NOT NULL,
  delivery_id INT NOT NULL,
  delivery_date DATE NOT NULL,
  product_name VARCHAR(100) NOT NULL,
  quantity DECIMAL(8,2) NOT NULL,
  unit VARCHAR(20) NOT NULL,
  unit_price DECIMAL(10,2) NOT NULL,
  line_total DECIMAL(10,2) NOT NULL,
  CONSTRAINT fk_invoice_items_bill FOREIGN KEY (bill_id) REFERENCES bills(bill_id) ON DELETE CASCADE,
  CONSTRAINT fk_invoice_items_delivery FOREIGN KEY (delivery_id) REFERENCES deliveries(delivery_id),
  CONSTRAINT uq_invoice_item_delivery UNIQUE (delivery_id),
  INDEX ix_invoice_items_bill (bill_id)
);

CREATE TABLE IF NOT EXISTS payments (
  payment_id INT AUTO_INCREMENT PRIMARY KEY,
  bill_id INT NOT NULL,
  amount DECIMAL(10,2) NOT NULL,
  method VARCHAR(40) NOT NULL DEFAULT 'CASH',
  reference VARCHAR(100) NULL,
  recorded_by INT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_payments_bill FOREIGN KEY (bill_id) REFERENCES bills(bill_id),
  CONSTRAINT fk_payments_user FOREIGN KEY (recorded_by) REFERENCES users(user_id),
  INDEX ix_payments_bill (bill_id)
);

CREATE TABLE IF NOT EXISTS stock_movements (
  movement_id INT AUTO_INCREMENT PRIMARY KEY,
  product_id INT NOT NULL,
  quantity_change DECIMAL(8,2) NOT NULL,
  quantity_after DECIMAL(8,2) NOT NULL,
  reason VARCHAR(40) NOT NULL,
  reference_id INT NULL,
  created_by INT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_stock_movement_product FOREIGN KEY (product_id) REFERENCES products(product_id),
  CONSTRAINT fk_stock_movement_user FOREIGN KEY (created_by) REFERENCES users(user_id),
  INDEX ix_stock_movements_product (product_id)
);

CREATE TABLE IF NOT EXISTS login_attempts (
  attempt_id INT AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(150) NOT NULL,
  remote_addr VARCHAR(64) NOT NULL,
  attempted_at DATETIME NOT NULL,
  INDEX ix_login_attempts_email (email),
  INDEX ix_login_attempts_ip (remote_addr),
  INDEX ix_login_attempts_time (attempted_at)
);

CREATE TABLE IF NOT EXISTS password_resets (
  reset_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  token_hash CHAR(64) NOT NULL UNIQUE,
  expires_at DATETIME NOT NULL,
  used_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_password_resets_user FOREIGN KEY (user_id) REFERENCES users(user_id),
  INDEX ix_password_resets_user (user_id)
);
