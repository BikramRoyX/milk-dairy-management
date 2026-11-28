CREATE DATABASE IF NOT EXISTS dairy CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE dairy;

CREATE TABLE users (
  user_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('ADMIN','CUSTOMER','DELIVERY') NOT NULL,
  phone VARCHAR(15) NOT NULL,
  address TEXT NOT NULL,
  area VARCHAR(60) NOT NULL,
  business_name VARCHAR(120) NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  auth_version INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_users_role_active (role,is_active)
) ENGINE=InnoDB;

CREATE TABLE customer_addresses (
  address_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  label VARCHAR(40) NOT NULL DEFAULT 'Home',
  address TEXT NOT NULL,
  area VARCHAR(60) NOT NULL,
  phone VARCHAR(15) NOT NULL,
  is_default BOOLEAN NOT NULL DEFAULT FALSE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_customer_addresses_user (user_id,is_default),
  CONSTRAINT fk_customer_addresses_user FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE products (
  product_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  description VARCHAR(500) NULL,
  image_url VARCHAR(500) NULL,
  price_per_unit DECIMAL(10,2) NOT NULL CHECK(price_per_unit>0),
  unit VARCHAR(20) NOT NULL,
  category VARCHAR(50) NOT NULL,
  stock_qty DECIMAL(8,2) NOT NULL DEFAULT 0 CHECK(stock_qty>=0),
  reorder_level DECIMAL(8,2) NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  INDEX ix_products_category_active (category,is_active)
) ENGINE=InnoDB;

CREATE TABLE subscriptions (
  sub_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  product_id INT NOT NULL,
  quantity DECIMAL(8,2) NOT NULL CHECK(quantity>0),
  unit_price DECIMAL(10,2),
  plan_type ENUM('DAILY','WEEKLY','MONTHLY') NOT NULL,
  status ENUM('ACTIVE','PAUSED','CANCELLED') NOT NULL DEFAULT 'ACTIVE',
  start_date DATE NOT NULL,
  end_date DATE NULL,
  INDEX ix_subscriptions_status_start (status,start_date),
  FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE RESTRICT,
  FOREIGN KEY(product_id) REFERENCES products(product_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE subscription_skips (
  skip_id INT AUTO_INCREMENT PRIMARY KEY,
  sub_id INT NOT NULL,
  skip_date DATE NOT NULL,
  reason VARCHAR(240),
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_subscription_skip_date UNIQUE(sub_id,skip_date),
  FOREIGN KEY(sub_id) REFERENCES subscriptions(sub_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE delivery_execs (
  exec_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  assigned_area VARCHAR(60) NOT NULL,
  vehicle_number VARCHAR(20) NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  FOREIGN KEY(user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;

CREATE TABLE orders (
  order_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  address_id INT NULL,
  idempotency_key VARCHAR(80) NOT NULL,
  status ENUM('CONFIRMED','FULFILLED','CANCELLED') NOT NULL DEFAULT 'CONFIRMED',
  subtotal DECIMAL(10,2) NOT NULL,
  tax_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
  discount_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
  total_amount DECIMAL(10,2) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_order_idempotency UNIQUE(user_id,idempotency_key),
  INDEX ix_orders_user_created (user_id,created_at),
  INDEX ix_orders_status_created (status,created_at),
  FOREIGN KEY(user_id) REFERENCES users(user_id),
  FOREIGN KEY(address_id) REFERENCES customer_addresses(address_id)
) ENGINE=InnoDB;

CREATE TABLE order_items (
  item_id INT AUTO_INCREMENT PRIMARY KEY,
  order_id INT NOT NULL,
  product_id INT NOT NULL,
  product_name VARCHAR(100) NOT NULL,
  unit VARCHAR(20) NOT NULL,
  quantity DECIMAL(8,2) NOT NULL CHECK(quantity>0),
  unit_price DECIMAL(10,2) NOT NULL,
  line_total DECIMAL(10,2) NOT NULL,
  FOREIGN KEY(order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
  FOREIGN KEY(product_id) REFERENCES products(product_id)
) ENGINE=InnoDB;

CREATE TABLE deliveries (
  delivery_id INT AUTO_INCREMENT PRIMARY KEY,
  sub_id INT NULL,
  order_item_id INT NULL,
  exec_id INT NULL,
  scheduled_date DATE NOT NULL,
  status ENUM('PENDING','DELIVERED','FAILED','SKIPPED','EXPIRED') NOT NULL DEFAULT 'PENDING',
  qr_hash VARCHAR(64) NULL,
  qr_nonce VARCHAR(48) NULL,
  qr_expires_at DATETIME NULL,
  exception_reason VARCHAR(240) NULL,
  confirmed_at DATETIME NULL,
  CONSTRAINT uq_sub_date UNIQUE(sub_id,scheduled_date),
  CONSTRAINT uq_delivery_order_item UNIQUE(order_item_id),
  CONSTRAINT ck_delivery_exactly_one_source CHECK (
    (sub_id IS NOT NULL AND order_item_id IS NULL) OR
    (sub_id IS NULL AND order_item_id IS NOT NULL)
  ),
  INDEX ix_deliveries_exec_date_status (exec_id,scheduled_date,status),
  FOREIGN KEY(sub_id) REFERENCES subscriptions(sub_id),
  FOREIGN KEY(order_item_id) REFERENCES order_items(item_id),
  FOREIGN KEY(exec_id) REFERENCES delivery_execs(exec_id)
) ENGINE=InnoDB;

CREATE TABLE bills (
  bill_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  billing_month INT NOT NULL,
  billing_year INT NOT NULL,
  subtotal DECIMAL(10,2) NOT NULL DEFAULT 0,
  tax_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
  discount_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
  total_amount DECIMAL(10,2) NOT NULL,
  amount_paid DECIMAL(10,2) NOT NULL DEFAULT 0,
  payment_status ENUM('UNPAID','PARTIAL','PAID') NOT NULL DEFAULT 'UNPAID',
  generated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_bill UNIQUE(user_id,billing_month,billing_year),
  INDEX ix_bills_status_generated (payment_status,generated_at),
  FOREIGN KEY(user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;

CREATE TABLE bill_line_items (
  line_id INT AUTO_INCREMENT PRIMARY KEY,
  bill_id INT NOT NULL,
  description VARCHAR(160) NOT NULL,
  service_date DATE NULL,
  quantity DECIMAL(8,2) NOT NULL,
  unit VARCHAR(20) NOT NULL,
  unit_price DECIMAL(10,2) NOT NULL,
  line_total DECIMAL(10,2) NOT NULL,
  FOREIGN KEY(bill_id) REFERENCES bills(bill_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE payment_transactions (
  payment_id INT AUTO_INCREMENT PRIMARY KEY,
  bill_id INT NOT NULL,
  received_by_user_id INT NOT NULL,
  idempotency_key VARCHAR(80) NOT NULL,
  amount DECIMAL(10,2) NOT NULL CHECK(amount>0),
  method ENUM('CASH','UPI','BANK_TRANSFER','CARD','OTHER') NOT NULL DEFAULT 'CASH',
  reference VARCHAR(120),
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_payment_idempotency UNIQUE(bill_id,idempotency_key),
  INDEX ix_payment_bill_created (bill_id,created_at),
  FOREIGN KEY(bill_id) REFERENCES bills(bill_id),
  FOREIGN KEY(received_by_user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;

CREATE TABLE complaints (
  complaint_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  assigned_to_user_id INT NULL,
  subject VARCHAR(150) NOT NULL,
  description TEXT NOT NULL,
  status ENUM('OPEN','IN_PROGRESS','RESOLVED') NOT NULL DEFAULT 'OPEN',
  resolution_notes TEXT NULL,
  rating TINYINT NULL CHECK(rating BETWEEN 1 AND 5),
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  resolved_at DATETIME NULL,
  INDEX ix_complaints_status_created (status,created_at),
  FOREIGN KEY(user_id) REFERENCES users(user_id),
  FOREIGN KEY(assigned_to_user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;

CREATE TABLE notifications (
  notif_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  channel ENUM('EMAIL','SMS','IN_APP') NOT NULL,
  subject VARCHAR(160) NULL,
  message TEXT NOT NULL,
  is_read BOOLEAN NOT NULL DEFAULT FALSE,
  sent_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_notifications_user_read (user_id,is_read,sent_at),
  FOREIGN KEY(user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;

CREATE TABLE suppliers (
  supplier_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  phone VARCHAR(15) NOT NULL,
  address TEXT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE supplier_purchases (
  purchase_id INT AUTO_INCREMENT PRIMARY KEY,
  supplier_id INT NOT NULL,
  created_by_user_id INT NOT NULL,
  idempotency_key VARCHAR(80) NOT NULL,
  status ENUM('RECEIVED','CANCELLED') NOT NULL DEFAULT 'RECEIVED',
  total_cost DECIMAL(12,2) NOT NULL DEFAULT 0,
  received_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_supplier_purchase_idempotency UNIQUE(supplier_id,idempotency_key),
  FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id),
  FOREIGN KEY(created_by_user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;

CREATE TABLE supplier_purchase_items (
  item_id INT AUTO_INCREMENT PRIMARY KEY,
  purchase_id INT NOT NULL,
  product_id INT NOT NULL,
  quantity DECIMAL(8,2) NOT NULL CHECK(quantity>0),
  unit_cost DECIMAL(10,2) NOT NULL CHECK(unit_cost>=0),
  FOREIGN KEY(purchase_id) REFERENCES supplier_purchases(purchase_id) ON DELETE CASCADE,
  FOREIGN KEY(product_id) REFERENCES products(product_id)
) ENGINE=InnoDB;

CREATE TABLE stock_receipts (
  receipt_id INT AUTO_INCREMENT PRIMARY KEY,
  product_id INT NOT NULL,
  supplier_id INT NOT NULL,
  purchase_id INT NULL,
  quantity DECIMAL(8,2) NOT NULL CHECK(quantity>0),
  unit_cost DECIMAL(10,2) NOT NULL CHECK(unit_cost>=0),
  received_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY(product_id) REFERENCES products(product_id),
  FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id),
  FOREIGN KEY(purchase_id) REFERENCES supplier_purchases(purchase_id)
) ENGINE=InnoDB;

CREATE TABLE stock_movements (
  movement_id INT AUTO_INCREMENT PRIMARY KEY,
  product_id INT NOT NULL,
  actor_user_id INT NULL,
  movement_type ENUM('RECEIPT','RESTOCK','ORDER','DELIVERY','ADJUSTMENT','REVERSAL') NOT NULL,
  quantity_delta DECIMAL(8,2) NOT NULL,
  stock_after DECIMAL(8,2) NOT NULL,
  reference_type VARCHAR(32) NULL,
  reference_id INT NULL,
  note VARCHAR(240) NULL,
  idempotency_key VARCHAR(80) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_stock_movements_product_created (product_id,created_at),
  CONSTRAINT uq_stock_movement_idempotency UNIQUE(product_id,idempotency_key),
  FOREIGN KEY(product_id) REFERENCES products(product_id),
  FOREIGN KEY(actor_user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;

CREATE TABLE revoked_tokens (
  jti VARCHAR(36) PRIMARY KEY,
  user_id INT NOT NULL,
  expires_at DATETIME NOT NULL,
  revoked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_revoked_tokens_expires (expires_at),
  FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE password_reset_tokens (
  token_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  token_hash VARCHAR(64) NOT NULL UNIQUE,
  expires_at DATETIME NOT NULL,
  used_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_password_reset_tokens_user (user_id),
  INDEX ix_password_reset_tokens_expires (expires_at),
  FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE login_attempts (
  subject_hash VARCHAR(64) PRIMARY KEY,
  window_started_at DATETIME NOT NULL,
  attempt_count INT NOT NULL DEFAULT 0
) ENGINE=InnoDB;

CREATE TABLE audit_logs (
  audit_id INT AUTO_INCREMENT PRIMARY KEY,
  actor_user_id INT NULL,
  action VARCHAR(80) NOT NULL,
  entity_type VARCHAR(60) NOT NULL,
  entity_id VARCHAR(80) NULL,
  details TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_audit_logs_actor_created (actor_user_id,created_at),
  FOREIGN KEY(actor_user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;
