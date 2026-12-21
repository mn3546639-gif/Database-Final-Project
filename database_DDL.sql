-- Al Ahly Fan Store
CREATE DATABASE ahly_simple CHARACTER SET utf8mb4;
USE ahly_simple;

CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    address VARCHAR(255),
    role VARCHAR(10) NOT NULL DEFAULT 'customer' CHECK (role IN ('admin','customer'))
);

CREATE TABLE suppliers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE products (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL UNIQUE,
    price DECIMAL(10,2) NOT NULL CHECK (price > 0),
    stock INT NOT NULL CHECK (stock >= 0),
    supplier_id INT NOT NULL,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
);

CREATE TABLE cart (
    user_id INT NOT NULL,
    product_id INT NOT NULL,
    qty INT NOT NULL CHECK (qty > 0),
    PRIMARY KEY (user_id, product_id),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE promos (
    code VARCHAR(20) PRIMARY KEY,
    percent_off INT NOT NULL CHECK (percent_off BETWEEN 1 AND 100),
    active INT NOT NULL DEFAULT 1 CHECK (active IN (0,1))
);

CREATE TABLE orders (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    ordered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    address VARCHAR(255) NOT NULL,
    code VARCHAR(20),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (code) REFERENCES promos(code)
);

CREATE TABLE order_items (
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    qty INT NOT NULL CHECK (qty > 0),
    unit_price DECIMAL(10,2) NOT NULL CHECK (unit_price > 0),
    PRIMARY KEY (order_id, product_id),
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE restocks (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product_id INT NOT NULL,
    qty INT NOT NULL CHECK (qty > 0),
    received INT NOT NULL DEFAULT 0 CHECK (received IN (0,1)),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Only a change from pending to received increases stock.
CREATE TRIGGER receive_stock AFTER UPDATE ON restocks
FOR EACH ROW
UPDATE products SET stock = stock + NEW.qty
WHERE id = NEW.product_id AND OLD.received = 0 AND NEW.received = 1;

-- Prices come from the purchase. Promo percentages are fixed once created.
CREATE VIEW sales AS
SELECT o.id, o.user_id, o.ordered_at, o.code,
       ROUND(SUM(i.qty * i.unit_price) * (100 - COALESCE(p.percent_off,0)) / 100.0, 2) AS total
FROM orders o
JOIN order_items i ON i.order_id = o.id
LEFT JOIN promos p ON p.code = o.code
GROUP BY o.id, o.user_id, o.ordered_at, o.code, p.percent_off;
