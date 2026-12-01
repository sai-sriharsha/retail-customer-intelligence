-- Run these queries against data/processed/retail_analytics.db.
-- SQLite syntax is used; MySQL users can adapt date functions as needed.

-- 1. Total revenue, orders and customers
SELECT ROUND(SUM(Revenue), 2) AS total_revenue,
       COUNT(DISTINCT InvoiceNo) AS total_orders,
       COUNT(DISTINCT CustomerID) AS unique_customers
FROM transactions;

-- 2. Monthly revenue
SELECT InvoiceMonth, ROUND(SUM(Revenue), 2) AS revenue,
       COUNT(DISTINCT InvoiceNo) AS orders
FROM transactions
GROUP BY InvoiceMonth
ORDER BY InvoiceMonth;

-- 3. Top 10 products by revenue
SELECT Description, SUM(Quantity) AS units_sold,
       ROUND(SUM(Revenue), 2) AS revenue
FROM transactions
GROUP BY StockCode, Description
ORDER BY revenue DESC
LIMIT 10;

-- 4. Country performance
SELECT Country, ROUND(SUM(Revenue), 2) AS revenue,
       COUNT(DISTINCT InvoiceNo) AS orders,
       COUNT(DISTINCT CustomerID) AS customers
FROM transactions
GROUP BY Country
ORDER BY revenue DESC;

-- 5. Repeat customers (more than one distinct invoice)
SELECT CustomerID, COUNT(DISTINCT InvoiceNo) AS order_count,
       ROUND(SUM(Revenue), 2) AS lifetime_revenue
FROM transactions
GROUP BY CustomerID
HAVING COUNT(DISTINCT InvoiceNo) > 1
ORDER BY lifetime_revenue DESC;

-- 6. Average order value by month
SELECT InvoiceMonth,
       ROUND(SUM(Revenue) / COUNT(DISTINCT InvoiceNo), 2) AS avg_order_value
FROM transactions
GROUP BY InvoiceMonth
ORDER BY InvoiceMonth;

-- 7. Revenue contribution by country
SELECT Country,
       ROUND(100.0 * SUM(Revenue) / (SELECT SUM(Revenue) FROM transactions), 2) AS revenue_pct
FROM transactions
GROUP BY Country
ORDER BY revenue_pct DESC;
