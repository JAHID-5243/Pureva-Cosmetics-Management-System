-- =============================================
-- Exam Project: Pureva Cosmetics - Desktop Application with Database
-- Database: pureva_cosmetics_db
-- pgAdmin 4: first create database pureva_cosmetics_db,
-- then open Query Tool on pureva_cosmetics_db and run this file (Ctrl+A -> F5)
-- Run ONLY ONE TIME
-- =============================================


-- =============================================
-- 1) TABLES
-- =============================================

CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    full_name VARCHAR(100),
    role VARCHAR(30) DEFAULT 'Admin'
);

CREATE TABLE products (
    product_id SERIAL PRIMARY KEY,
    product_name VARCHAR(150) NOT NULL,
    category VARCHAR(80),
    price NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    cost_price NUMERIC(10,2) CHECK (cost_price >= 0),
    stock_qty INT NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    brand VARCHAR(80),              -- product brand
    image_path TEXT                -- product photo, e.g. images/products/face_cream.jpg
);

CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    address VARCHAR(200),
    joined_date DATE DEFAULT CURRENT_DATE
);

CREATE TABLE sales (
    sale_id SERIAL PRIMARY KEY,
    customer_id INT REFERENCES customers(customer_id),
    sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_amount NUMERIC(10,2) NOT NULL CHECK (total_amount >= 0),
    paid_amount NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (paid_amount >= 0)
);

CREATE TABLE sale_items (
    item_id SERIAL PRIMARY KEY,
    sale_id INT REFERENCES sales(sale_id) ON DELETE CASCADE,
    product_id INT REFERENCES products(product_id),
    qty INT NOT NULL CHECK (qty > 0),
    price NUMERIC(10,2) NOT NULL CHECK (price >= 0)
);

-- Customer payments (baki/dues porishod)
CREATE TABLE payments (
    payment_id SERIAL PRIMARY KEY,
    customer_id INT REFERENCES customers(customer_id),
    payment_date DATE DEFAULT CURRENT_DATE,
    amount NUMERIC(10,2) NOT NULL CHECK (amount > 0),
    note VARCHAR(200)
);

-- Staff of the company (team members)
CREATE TABLE staff (
    staff_id SERIAL PRIMARY KEY,
    staff_name VARCHAR(100) NOT NULL,
    designation VARCHAR(80),            -- job / role, e.g. Shop Manager
    phone VARCHAR(20),
    address VARCHAR(200),
    monthly_salary NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (monthly_salary >= 0),
    joining_date DATE DEFAULT CURRENT_DATE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE   -- FALSE = left the job (history stays)
);

-- Salary payments: one row = one payment for one salary month (YYYY-MM)
CREATE TABLE salary_payments (
    payment_id SERIAL PRIMARY KEY,
    staff_id INT REFERENCES staff(staff_id),
    month VARCHAR(7) NOT NULL,          -- the month this salary is FOR, e.g. 2026-12
    amount NUMERIC(10,2) NOT NULL CHECK (amount > 0),
    paid_date DATE DEFAULT CURRENT_DATE,
    note VARCHAR(200)
);

-- Purchases: stock bought from suppliers (stock-in)
CREATE TABLE purchases (
    purchase_id SERIAL PRIMARY KEY,
    product_id INT REFERENCES products(product_id),
    qty INT NOT NULL CHECK (qty > 0),
    cost_price NUMERIC(10,2) NOT NULL CHECK (cost_price >= 0),  -- per piece
    supplier VARCHAR(120),
    purchase_date DATE DEFAULT CURRENT_DATE
);

-- Shop running costs (rent, electricity, transport, ...)
CREATE TABLE expenses (
    expense_id SERIAL PRIMARY KEY,
    category VARCHAR(60),               -- Rent / Electricity / Transport / Supplies / Other
    amount NUMERIC(10,2) NOT NULL CHECK (amount > 0),
    expense_date DATE DEFAULT CURRENT_DATE,
    note VARCHAR(200)
);


-- =============================================
-- 2) EXAMPLE DATA
-- =============================================

-- App login user: admin / admin123
INSERT INTO users (user_id, username, password, full_name, role) VALUES
(1, 'admin', 'admin123', 'Shop Admin', 'Admin');

-- Products WITH brand and photo (photos are in the project folder images/products/)
INSERT INTO products (product_id, product_name, category, price, cost_price, stock_qty, brand, image_path) VALUES
(1,  'Pureva Rose Face Cream', 'Skin Care',   45.00,  30.00, 25, 'Pureva',       'images/products/face_cream.jpg'),
(2,  'Pureva Herbal Shampoo',  'Hair Care',   30.00,  18.00, 40, 'Pureva',       'images/products/herbal_shampoo.jpg'),
(3,  'Matte Lipstick Red',     'Makeup',      25.00,  12.00,  3, 'Pureva Color', 'images/products/lipstick_red.jpg'),
(4,  'Argan Hair Oil',         'Hair Care',   55.00,  35.00, 18, 'Pureva Gold',  'images/products/argan_oil.jpg'),
(5,  'Gentle Face Wash',        'Skin Care',   28.00,  15.00, 30, 'Pureva',       'images/products/face_wash.jpg'),
(6,  'Rose Body Lotion',       'Bath & Body', 35.00,  20.00, 22, 'Pureva',       'images/products/body_lotion.jpg'),
(7,  'Vitamin C Serum',        'Skin Care',   65.00,  40.00, 12, 'Pureva',       'images/products/vitamin_c_serum.jpg'),
(8,  'Kajal Eyeliner',         'Makeup',      15.00,   7.00, 50, 'Pureva Color', 'images/products/kajal_eyeliner.jpg'),
(9,  'Aloe Vera Gel',          'Skin Care',   20.00,  10.00,  4, 'Pureva',       'images/products/aloe_gel.jpg'),
(10, 'Oud Perfume 50ml',       'Fragrance',  120.00,  80.00,  8, 'Pureva Gold',  'images/products/oud_perfume.jpg'),
(11, 'Silk Foundation',        'Makeup',      48.00,  28.00,  4, 'Pureva Color', 'images/products/silk_foundation.jpg'),
(12, 'Honey Soap Bar',         'Bath & Body', 12.00,   6.00, 60, 'Pureva',       'images/products/honey_soap.jpg');

INSERT INTO customers (customer_id, customer_name, phone, address, joined_date) VALUES
(1, 'Ayesha Khan',  '0501234567', 'Deira, Dubai',        '2026-11-02'),
(2, 'Fatima Noor',  '0529876543', 'Al Nahda, Sharjah',   '2026-11-10'),
(3, 'Priya Sharma', '0551122334', 'Bur Dubai, Dubai',    '2026-11-18'),
(4, 'Maryam Ali',   '0509988776', 'Al Rashidiya, Ajman', '2026-11-25');

-- Sales spread over the LAST 7 DAYS (so the dashboard chart shows data)
-- Sale 1 (6 days ago): Ayesha - Vitamin C Serum, full payment
INSERT INTO sales (sale_id, customer_id, sale_date, total_amount, paid_amount) VALUES
(1, 1, CURRENT_TIMESTAMP - INTERVAL '6 days', 65.00, 65.00);
INSERT INTO sale_items (item_id, sale_id, product_id, qty, price) VALUES (1, 1, 7, 1, 65.00);

-- Sale 2 (5 days ago): Fatima - 2 x Shampoo, full payment
INSERT INTO sales (sale_id, customer_id, sale_date, total_amount, paid_amount) VALUES
(2, 2, CURRENT_TIMESTAMP - INTERVAL '5 days', 60.00, 60.00);
INSERT INTO sale_items (item_id, sale_id, product_id, qty, price) VALUES (2, 2, 2, 2, 30.00);

-- Sale 3 (4 days ago): Priya - 3 x Kajal + 1 Lipstick, full payment
INSERT INTO sales (sale_id, customer_id, sale_date, total_amount, paid_amount) VALUES
(3, 3, CURRENT_TIMESTAMP - INTERVAL '4 days', 70.00, 70.00);
INSERT INTO sale_items (item_id, sale_id, product_id, qty, price) VALUES
(3, 3, 8, 3, 15.00), (4, 3, 3, 1, 25.00);

-- Sale 4 (3 days ago): Maryam - 2 x Body Lotion, paid 50 of 70, dues 20
INSERT INTO sales (sale_id, customer_id, sale_date, total_amount, paid_amount) VALUES
(4, 4, CURRENT_TIMESTAMP - INTERVAL '3 days', 70.00, 50.00);
INSERT INTO sale_items (item_id, sale_id, product_id, qty, price) VALUES (5, 4, 6, 2, 35.00);

-- Sale 5 (2 days ago): Ayesha - Argan Oil + Face Wash, full payment
INSERT INTO sales (sale_id, customer_id, sale_date, total_amount, paid_amount) VALUES
(5, 1, CURRENT_TIMESTAMP - INTERVAL '2 days', 83.00, 83.00);
INSERT INTO sale_items (item_id, sale_id, product_id, qty, price) VALUES
(6, 5, 4, 1, 55.00), (7, 5, 5, 1, 28.00);

-- Sale 6 (yesterday): Priya - Oud Perfume + 2 x Face Wash, paid 76 of 176, dues 100, then paid 40 more (see payments)
INSERT INTO sales (sale_id, customer_id, sale_date, total_amount, paid_amount) VALUES
(6, 3, CURRENT_TIMESTAMP - INTERVAL '1 day', 176.00, 76.00);
INSERT INTO sale_items (item_id, sale_id, product_id, qty, price) VALUES
(8, 6, 10, 1, 120.00), (9, 6, 5, 2, 28.00);

-- Sale 7 (TODAY): Ayesha - 2 x Face Cream + 1 Lipstick, full payment
INSERT INTO sales (sale_id, customer_id, sale_date, total_amount, paid_amount) VALUES
(7, 1, CURRENT_TIMESTAMP, 115.00, 115.00);
INSERT INTO sale_items (item_id, sale_id, product_id, qty, price) VALUES
(10, 7, 1, 2, 45.00), (11, 7, 3, 1, 25.00);

-- Sale 8 (TODAY): Fatima - 3 x Shampoo + Argan Oil, paid 100 of 145, dues 45
INSERT INTO sales (sale_id, customer_id, sale_date, total_amount, paid_amount) VALUES
(8, 2, CURRENT_TIMESTAMP, 145.00, 100.00);
INSERT INTO sale_items (item_id, sale_id, product_id, qty, price) VALUES
(12, 8, 2, 3, 30.00), (13, 8, 4, 1, 55.00);

INSERT INTO payments (payment_id, customer_id, payment_date, amount, note) VALUES
(1, 3, CURRENT_DATE, 40.00, 'Part payment for old dues');

-- Staff: 3 team members with realistic AED monthly salaries
INSERT INTO staff (staff_id, staff_name, designation, phone, address, monthly_salary, joining_date, is_active) VALUES
(1, 'Karim Hassan', 'Shop Manager',    '0501112233', 'Deira, Dubai',    3500.00, '2024-03-01', TRUE),
(2, 'Sara Ahmed',   'Sales Assistant', '0552223344', 'Bur Dubai, Dubai', 2200.00, '2025-01-15', TRUE),
(3, 'Ravi Kumar',   'Helper',          '0563334455', 'Al Qusais, Dubai', 1500.00, '2025-06-01', TRUE);

-- Salary payments: everyone was paid for LAST month (paid on the 1st of
-- this month); the manager also already received THIS month's salary,
-- so the Staff page shows a mix of "Paid" and "Not paid yet".
INSERT INTO salary_payments (payment_id, staff_id, month, amount, paid_date, note) VALUES
(1, 1, TO_CHAR(CURRENT_DATE - INTERVAL '1 month', 'YYYY-MM'), 3500.00, DATE_TRUNC('month', CURRENT_DATE), 'Monthly salary'),
(2, 2, TO_CHAR(CURRENT_DATE - INTERVAL '1 month', 'YYYY-MM'), 2200.00, DATE_TRUNC('month', CURRENT_DATE), 'Monthly salary'),
(3, 3, TO_CHAR(CURRENT_DATE - INTERVAL '1 month', 'YYYY-MM'), 1500.00, DATE_TRUNC('month', CURRENT_DATE), 'Monthly salary'),
(4, 1, TO_CHAR(CURRENT_DATE, 'YYYY-MM'), 3500.00, CURRENT_DATE, 'Monthly salary');

-- Purchases: stock that came in recently (stock_qty in products is what
-- is left AFTER the sample sales above)
INSERT INTO purchases (purchase_id, product_id, qty, cost_price, supplier, purchase_date) VALUES
(1, 2,  50, 18.00, 'Gulf Beauty Supplies', CURRENT_DATE - INTERVAL '10 days'),
(2, 1,  30, 30.00, 'Gulf Beauty Supplies', CURRENT_DATE - INTERVAL '10 days'),
(3, 10, 10, 80.00, 'Arabian Oud Trading',  CURRENT_DATE - INTERVAL '5 days');

-- Expenses: shop rent + bills, this month and last month
INSERT INTO expenses (expense_id, category, amount, expense_date, note) VALUES
(1, 'Rent',        2500.00, DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month'), 'Shop rent'),
(2, 'Electricity',  290.00, DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month') + INTERVAL '4 days', 'DEWA bill'),
(3, 'Rent',        2500.00, DATE_TRUNC('month', CURRENT_DATE), 'Shop rent'),
(4, 'Electricity',  320.00, CURRENT_DATE, 'DEWA bill'),
(5, 'Transport',    150.00, CURRENT_DATE, 'Delivery fuel');

-- Fix auto ID counters after manual IDs
SELECT setval('users_user_id_seq', (SELECT MAX(user_id) FROM users));
SELECT setval('products_product_id_seq', (SELECT MAX(product_id) FROM products));
SELECT setval('customers_customer_id_seq', (SELECT MAX(customer_id) FROM customers));
SELECT setval('sales_sale_id_seq', (SELECT MAX(sale_id) FROM sales));
SELECT setval('sale_items_item_id_seq', (SELECT MAX(item_id) FROM sale_items));
SELECT setval('payments_payment_id_seq', (SELECT MAX(payment_id) FROM payments));
SELECT setval('staff_staff_id_seq', (SELECT MAX(staff_id) FROM staff));
SELECT setval('salary_payments_payment_id_seq', (SELECT MAX(payment_id) FROM salary_payments));
SELECT setval('purchases_purchase_id_seq', (SELECT MAX(purchase_id) FROM purchases));
SELECT setval('expenses_expense_id_seq', (SELECT MAX(expense_id) FROM expenses));


-- =============================================
-- 3) EXAMPLE CRUD (for understanding - the app also does all of this)
-- =============================================

-- Create: add a new product with photo
-- INSERT INTO products (product_name, category, price, cost_price, stock_qty, brand, image_path)
-- VALUES ('New Cream', 'Skin Care', 50.00, 32.00, 20, 'Pureva', 'images/products/face_cream.jpg');

-- Read: all products with photos
SELECT * FROM products ORDER BY product_id;

-- Update: change a product price
-- UPDATE products SET price = 50.00 WHERE product_id = 1;

-- Delete: a customer with no sales/payments
-- DELETE FROM customers WHERE customer_id = 4;


-- =============================================
-- 4) REPORTS
-- =============================================

-- Report 1: Today's sales - list + total
SELECT s.sale_id, c.customer_name, s.sale_date, s.total_amount, s.paid_amount,
       (s.total_amount - s.paid_amount) AS due_amount
FROM sales s
JOIN customers c ON s.customer_id = c.customer_id
WHERE DATE(s.sale_date) = CURRENT_DATE
ORDER BY s.sale_id;

SELECT COALESCE(SUM(total_amount), 0) AS todays_total_sales
FROM sales s
WHERE DATE(s.sale_date) = CURRENT_DATE;

-- Report 2: Sales of the last 7 days (dashboard chart data)
SELECT DATE(sale_date) AS day, COALESCE(SUM(total_amount), 0) AS total
FROM sales
WHERE DATE(sale_date) >= CURRENT_DATE - INTERVAL '6 days'
GROUP BY DATE(sale_date)
ORDER BY day;

-- Report 3: Who owes how much (dues / baki)
SELECT c.customer_id, c.customer_name, c.phone,
       COALESCE(SUM(s.total_amount - s.paid_amount), 0)
       - COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.customer_id = c.customer_id), 0)
       AS total_due
FROM customers c
LEFT JOIN sales s ON s.customer_id = c.customer_id
GROUP BY c.customer_id, c.customer_name, c.phone
HAVING COALESCE(SUM(s.total_amount - s.paid_amount), 0)
       - COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.customer_id = c.customer_id), 0) > 0
ORDER BY total_due DESC;

-- Report 4: Low stock products
SELECT product_id, product_name, category, brand, stock_qty
FROM products
WHERE stock_qty <= 5
ORDER BY stock_qty;

-- Report 5: Top selling products
SELECT p.product_name, SUM(si.qty) AS qty_sold, SUM(si.qty * si.price) AS total_amount
FROM sale_items si
JOIN products p ON si.product_id = p.product_id
GROUP BY p.product_name
ORDER BY qty_sold DESC
LIMIT 5;

-- Report 6: All sales
SELECT s.sale_id, c.customer_name, s.sale_date, s.total_amount, s.paid_amount
FROM sales s
JOIN customers c ON s.customer_id = c.customer_id
ORDER BY s.sale_id;

-- Report 7: Staff list with this month's salary status
SELECT st.staff_id, st.staff_name, st.designation, st.monthly_salary,
       COALESCE(SUM(sp.amount), 0) AS paid_this_month,
       CASE WHEN COALESCE(SUM(sp.amount), 0) > 0 THEN 'Paid' ELSE 'Not paid yet' END AS status
FROM staff st
LEFT JOIN salary_payments sp
       ON sp.staff_id = st.staff_id
      AND sp.month = TO_CHAR(CURRENT_DATE, 'YYYY-MM')
GROUP BY st.staff_id, st.staff_name, st.designation, st.monthly_salary
ORDER BY st.staff_id;

-- Report 8: Profit & Loss of the CURRENT month
-- Income = sales total, COGS = qty sold x product cost price,
-- Net = (Income - COGS) - salary paid - other expenses
SELECT
    (SELECT COALESCE(SUM(total_amount), 0) FROM sales
      WHERE TO_CHAR(sale_date, 'YYYY-MM') = TO_CHAR(CURRENT_DATE, 'YYYY-MM'))
        AS sales_income,
    (SELECT COALESCE(SUM(si.qty * COALESCE(p.cost_price, 0)), 0)
       FROM sale_items si
       JOIN sales s ON si.sale_id = s.sale_id
       LEFT JOIN products p ON si.product_id = p.product_id
      WHERE TO_CHAR(s.sale_date, 'YYYY-MM') = TO_CHAR(CURRENT_DATE, 'YYYY-MM'))
        AS cost_of_goods_sold,
    (SELECT COALESCE(SUM(amount), 0) FROM salary_payments
      WHERE month = TO_CHAR(CURRENT_DATE, 'YYYY-MM'))
        AS salary_paid,
    (SELECT COALESCE(SUM(amount), 0) FROM expenses
      WHERE TO_CHAR(expense_date, 'YYYY-MM') = TO_CHAR(CURRENT_DATE, 'YYYY-MM'))
        AS other_expenses,
    (SELECT COALESCE(SUM(total_amount), 0) FROM sales
      WHERE TO_CHAR(sale_date, 'YYYY-MM') = TO_CHAR(CURRENT_DATE, 'YYYY-MM'))
    - (SELECT COALESCE(SUM(si.qty * COALESCE(p.cost_price, 0)), 0)
         FROM sale_items si
         JOIN sales s ON si.sale_id = s.sale_id
         LEFT JOIN products p ON si.product_id = p.product_id
        WHERE TO_CHAR(s.sale_date, 'YYYY-MM') = TO_CHAR(CURRENT_DATE, 'YYYY-MM'))
    - (SELECT COALESCE(SUM(amount), 0) FROM salary_payments
        WHERE month = TO_CHAR(CURRENT_DATE, 'YYYY-MM'))
    - (SELECT COALESCE(SUM(amount), 0) FROM expenses
        WHERE TO_CHAR(expense_date, 'YYYY-MM') = TO_CHAR(CURRENT_DATE, 'YYYY-MM'))
        AS net_profit;
