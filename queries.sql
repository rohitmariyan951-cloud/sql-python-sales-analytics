-- Business Analysis SQL Queries (SQLite / ANSI-compatible)

-- 1. Executive KPIs
SELECT
    COUNT(*) AS total_orders,
    SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,
    ROUND(SUM(CASE WHEN status = 'Completed' THEN total_amount ELSE 0 END), 2) AS net_revenue,
    ROUND(AVG(CASE WHEN status = 'Completed' THEN total_amount END), 2) AS avg_order_value,
    ROUND(100.0 * SUM(CASE WHEN status = 'Returned' THEN 1 ELSE 0 END) / COUNT(*), 2) AS return_rate_pct
FROM orders;

-- 2. Revenue by Category (Completed Orders)
SELECT
    category,
    COUNT(*) AS orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(total_amount), 2) AS revenue
FROM orders
WHERE status = 'Completed'
GROUP BY category
ORDER BY revenue DESC;

-- 3. Monthly Revenue Trend
SELECT
    SUBSTR(order_date, 1, 7) AS month,
    COUNT(*) AS orders,
    ROUND(SUM(total_amount), 2) AS revenue
FROM orders
WHERE status = 'Completed'
GROUP BY month
ORDER BY month;

-- 4. Revenue by City
SELECT
    city,
    COUNT(*) AS orders,
    ROUND(SUM(total_amount), 2) AS revenue
FROM orders
WHERE status = 'Completed'
GROUP BY city
ORDER BY revenue DESC;

-- 5. Payment Method Share
SELECT
    payment_method,
    COUNT(*) AS orders,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM orders WHERE status = 'Completed'), 1) AS share_pct
FROM orders
WHERE status = 'Completed'
GROUP BY payment_method
ORDER BY orders DESC;

-- 6. Top 5 Customers by Spend
SELECT
    customer_id,
    COUNT(*) AS orders,
    ROUND(SUM(total_amount), 2) AS total_spent
FROM orders
WHERE status = 'Completed'
GROUP BY customer_id
ORDER BY total_spent DESC
LIMIT 5;
