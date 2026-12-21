USE ahly_simple;

-- 1. Daily sales
SELECT DATE(ordered_at) AS day_sold, SUM(total) AS amount
FROM sales
GROUP BY DATE(ordered_at);

-- 2. Top customers
SELECT u.full_name, SUM(s.total) AS spent
FROM users u JOIN sales s ON u.id = s.user_id
GROUP BY u.id, u.full_name
ORDER BY spent DESC;

-- 3. Best sellers
SELECT p.name, SUM(i.qty) AS sold
FROM products p JOIN order_items i ON p.id = i.product_id
GROUP BY p.id, p.name
ORDER BY sold DESC;

-- 4. Pending supplier orders
SELECT r.id, p.name, s.name AS supplier, r.qty
FROM restocks r
JOIN products p ON p.id = r.product_id
JOIN suppliers s ON s.id = p.supplier_id
WHERE r.received = 0;

-- 5. Promo code usage
SELECT p.code, COUNT(o.id) AS uses_count
FROM promos p LEFT JOIN orders o ON o.code = p.code
GROUP BY p.code;
