"""
====================================================================
 Pureva Cosmetics - Database Layer  (database.py)
====================================================================
 ALL SQL for the whole application lives in this ONE class: DB.

 DATABASE (normal / exam mode):
     PostgreSQL database  : pureva_cosmetics_db
     Created by           : the student in pgAdmin 4
     Tables + sample data : pureva_cosmetics_db_COMPLETE.sql (run once)
     Connection library   : psycopg2   (pip package: psycopg2-binary)

 TEST MODE (only for automatic testing, no PostgreSQL needed):
     Set environment variable  PUREVA_TEST_SQLITE=1
     -> the same tables, columns and sample data are created in SQLite.

 Examiner note: the PostgreSQL connection is made in DB.connect()
 below - host / port / database / user / password come from
 config.py + config.json (the connection window in main.py).
====================================================================
"""

import os
from datetime import date, datetime, timedelta

LOW_STOCK_LIMIT = 5

# ------------------------------------------------------------------
# Sample data shared by the SQLite test database.
# (The PostgreSQL sample data is in pureva_cosmetics_db_COMPLETE.sql)
# product: id, name, category, price, cost, stock, brand, image file
# ------------------------------------------------------------------
SEED_PRODUCTS = [
    (1,  "Pureva Rose Face Cream", "Skin Care",   45.00,  30.00, 25, "Pureva",       "images/products/face_cream.jpg"),
    (2,  "Pureva Herbal Shampoo",  "Hair Care",   30.00,  18.00, 40, "Pureva",       "images/products/herbal_shampoo.jpg"),
    (3,  "Matte Lipstick Red",     "Makeup",      25.00,  12.00,  3, "Pureva Color", "images/products/lipstick_red.jpg"),
    (4,  "Argan Hair Oil",         "Hair Care",   55.00,  35.00, 18, "Pureva Gold",  "images/products/argan_oil.jpg"),
    (5,  "Gentle Face Wash",       "Skin Care",   28.00,  15.00, 30, "Pureva",       "images/products/face_wash.jpg"),
    (6,  "Rose Body Lotion",       "Bath & Body", 35.00,  20.00, 22, "Pureva",       "images/products/body_lotion.jpg"),
    (7,  "Vitamin C Serum",        "Skin Care",   65.00,  40.00, 12, "Pureva",       "images/products/vitamin_c_serum.jpg"),
    (8,  "Kajal Eyeliner",         "Makeup",      15.00,   7.00, 50, "Pureva Color", "images/products/kajal_eyeliner.jpg"),
    (9,  "Aloe Vera Gel",          "Skin Care",   20.00,  10.00,  4, "Pureva",       "images/products/aloe_gel.jpg"),
    (10, "Oud Perfume 50ml",       "Fragrance",  120.00,  80.00,  8, "Pureva Gold",  "images/products/oud_perfume.jpg"),
    (11, "Silk Foundation",        "Makeup",      48.00,  28.00,  4, "Pureva Color", "images/products/silk_foundation.jpg"),
    (12, "Honey Soap Bar",         "Bath & Body", 12.00,   6.00, 60, "Pureva",       "images/products/honey_soap.jpg"),
]

# staff: id, name, designation, phone, address, monthly_salary, joining_date, is_active
SEED_STAFF = [
    (1, "Karim Hassan", "Shop Manager",    "0501112233", "Deira, Dubai",    3500.00, "2024-03-01", 1),
    (2, "Sara Ahmed",   "Sales Assistant", "0552223344", "Bur Dubai, Dubai", 2200.00, "2025-01-15", 1),
    (3, "Ravi Kumar",   "Helper",          "0563334455", "Al Qusais, Dubai", 1500.00, "2025-06-01", 1),
]

SEED_CUSTOMERS = [
    (1, "Ayesha Khan",  "0501234567", "Deira, Dubai",       "2026-11-02"),
    (2, "Fatima Noor",  "0529876543", "Al Nahda, Sharjah",  "2026-11-10"),
    (3, "Priya Sharma", "0551122334", "Bur Dubai, Dubai",   "2026-11-18"),
    (4, "Maryam Ali",   "0509988776", "Al Rashidiya, Ajman", "2026-11-25"),
]

# sale: days_ago, customer_id, total, paid, [(product_id, qty, price), ...]
# Spread over the last 7 days so the dashboard chart has real data,
# and 2 sales are TODAY.
SEED_SALES = [
    (6, 1,  65.00,  65.00, [(7, 1, 65.00)]),
    (5, 2,  60.00,  60.00, [(2, 2, 30.00)]),
    (4, 3,  70.00,  70.00, [(8, 3, 15.00), (3, 1, 25.00)]),
    (3, 4,  70.00,  50.00, [(6, 2, 35.00)]),
    (2, 1,  83.00,  83.00, [(4, 1, 55.00), (5, 1, 28.00)]),
    (1, 3, 176.00,  76.00, [(10, 1, 120.00), (5, 2, 28.00)]),
    (0, 1, 115.00, 115.00, [(1, 2, 45.00), (3, 1, 25.00)]),
    (0, 2, 145.00, 100.00, [(2, 3, 30.00), (4, 1, 55.00)]),
]


class FriendlyError(Exception):
    """An error with a simple message that is safe to show to the user."""


def _friendly(exc):
    """Translate a raw database error into a simple friendly message."""
    msg = str(exc).lower()
    if "username" in msg and ("unique" in msg or "duplicate" in msg):
        return FriendlyError("This username is already used. Please use a different username.")
    if "foreign key" in msg or "violates foreign key" in msg or "still referenced" in msg:
        return FriendlyError(
            "This record cannot be deleted because other records are linked to it. "
            "Example: a customer or product that has sales. Delete the linked records first."
        )
    if "check" in msg and "stock_qty" in msg:
        return FriendlyError("Stock quantity cannot be less than 0.")
    if "check" in msg and "price" in msg:
        return FriendlyError("Price cannot be less than 0.")
    if "unique" in msg or "duplicate" in msg:
        return FriendlyError("This value is already used. Please check for duplicates.")
    if "invalid" in msg or "syntax" in msg:
        return FriendlyError("One of the values is not valid. Please check date and numbers.")
    return FriendlyError("Database error: " + str(exc))


class DB:
    """One class = the whole database layer (connection + all queries)."""

    def __init__(self, config=None):
        self.test_mode = os.environ.get("PUREVA_TEST_SQLITE") == "1"
        self.config = config or {}
        self.conn = None
        self.ph = "?" if self.test_mode else "%s"

    # ================================================================
    #  CONNECTION  -  PyCharm <-> PostgreSQL connection happens HERE
    # ================================================================
    def connect(self):
        if self.test_mode:
            # ---- SQLite test mode (automatic tests only) ----
            import sqlite3

            path = os.environ.get("PUREVA_TEST_SQLITE_PATH", ":memory:")
            self.conn = sqlite3.connect(path)
            self.conn.execute("PRAGMA foreign_keys = ON")
            self._create_sqlite_schema()
            self._seed_sqlite_if_empty()
            return self

        # ---- PostgreSQL (the real database used in the exam) ----
        try:
            import psycopg2
        except ImportError:
            raise FriendlyError(
                "psycopg2 is not installed. Please run run.bat - it installs it automatically."
            )
        try:
            self.conn = psycopg2.connect(
                host=self.config.get("host", "localhost"),          # PostgreSQL server
                port=int(self.config.get("port", 5432)),            # default PG port
                dbname=self.config.get("database", "pureva_cosmetics_db"),
                user=self.config.get("user", "postgres"),
                password=self.config.get("password", ""),
            )
            self.conn.autocommit = True
        except Exception as exc:
            raise FriendlyError(
                "Could not connect to PostgreSQL. Check: pgAdmin/PostgreSQL is running, "
                "database name is pureva_cosmetics_db, the SQL file was run once, "
                "and the password is correct.\n\nDetails: " + str(exc)
            )
        return self

    def close(self):
        if self.conn:
            try:
                self.conn.close()
            except Exception:
                pass
            self.conn = None

    # ------------------------------------------------- sqlite test schema
    def _create_sqlite_schema(self):
        """Same tables/columns as the PostgreSQL SQL file (test mode only)."""
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                full_name TEXT,
                role TEXT DEFAULT 'Admin'
            );
            CREATE TABLE IF NOT EXISTS products (
                product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                category TEXT,
                price NUMERIC NOT NULL CHECK (price >= 0),
                cost_price NUMERIC CHECK (cost_price >= 0),
                stock_qty INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
                brand TEXT,
                image_path TEXT
            );
            CREATE TABLE IF NOT EXISTS customers (
                customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT,
                address TEXT,
                joined_date DATE DEFAULT CURRENT_DATE
            );
            CREATE TABLE IF NOT EXISTS sales (
                sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER REFERENCES customers(customer_id),
                sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                total_amount NUMERIC NOT NULL CHECK (total_amount >= 0),
                paid_amount NUMERIC NOT NULL DEFAULT 0 CHECK (paid_amount >= 0)
            );
            CREATE TABLE IF NOT EXISTS sale_items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                sale_id INTEGER REFERENCES sales(sale_id) ON DELETE CASCADE,
                product_id INTEGER REFERENCES products(product_id),
                qty INTEGER NOT NULL CHECK (qty > 0),
                price NUMERIC NOT NULL CHECK (price >= 0)
            );
            CREATE TABLE IF NOT EXISTS payments (
                payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER REFERENCES customers(customer_id),
                payment_date DATE DEFAULT CURRENT_DATE,
                amount NUMERIC NOT NULL CHECK (amount > 0),
                note TEXT
            );
            CREATE TABLE IF NOT EXISTS staff (
                staff_id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_name TEXT NOT NULL,
                designation TEXT,
                phone TEXT,
                address TEXT,
                monthly_salary NUMERIC NOT NULL DEFAULT 0 CHECK (monthly_salary >= 0),
                joining_date DATE DEFAULT CURRENT_DATE,
                is_active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS salary_payments (
                payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER REFERENCES staff(staff_id),
                month TEXT NOT NULL,
                amount NUMERIC NOT NULL CHECK (amount > 0),
                paid_date DATE DEFAULT CURRENT_DATE,
                note TEXT
            );
            CREATE TABLE IF NOT EXISTS purchases (
                purchase_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER REFERENCES products(product_id),
                qty INTEGER NOT NULL CHECK (qty > 0),
                cost_price NUMERIC NOT NULL CHECK (cost_price >= 0),
                supplier TEXT,
                purchase_date DATE DEFAULT CURRENT_DATE
            );
            CREATE TABLE IF NOT EXISTS expenses (
                expense_id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT,
                amount NUMERIC NOT NULL CHECK (amount > 0),
                expense_date DATE DEFAULT CURRENT_DATE,
                note TEXT
            );
            """
        )
        self.conn.commit()

    def _seed_sqlite_if_empty(self):
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] > 0:
            return
        cur.execute(
            "INSERT INTO users (user_id, username, password, full_name, role) "
            "VALUES (1, 'admin', 'admin123', 'Shop Admin', 'Admin')"
        )
        cur.executemany(
            "INSERT INTO products (product_id, product_name, category, price, "
            "cost_price, stock_qty, brand, image_path) VALUES (?,?,?,?,?,?,?,?)",
            SEED_PRODUCTS,
        )
        cur.executemany(
            "INSERT INTO customers (customer_id, customer_name, phone, address, joined_date) "
            "VALUES (?,?,?,?,?)",
            SEED_CUSTOMERS,
        )
        item_id = 0
        for sale_id, (days_ago, cust, total, paid, items) in enumerate(SEED_SALES, start=1):
            day = date.today() - timedelta(days=days_ago)
            cur.execute(
                "INSERT INTO sales (sale_id, customer_id, sale_date, total_amount, paid_amount) "
                "VALUES (?,?,?,?,?)",
                (sale_id, cust, day.isoformat() + " 10:30:00", total, paid),
            )
            for product_id, qty, price in items:
                item_id += 1
                cur.execute(
                    "INSERT INTO sale_items (item_id, sale_id, product_id, qty, price) "
                    "VALUES (?,?,?,?,?)",
                    (item_id, sale_id, product_id, qty, price),
                )
        cur.execute(
            "INSERT INTO payments (payment_id, customer_id, payment_date, amount, note) "
            "VALUES (1, 3, date('now'), 40.00, 'Part payment for old dues')"
        )
        cur.executemany(
            "INSERT INTO staff (staff_id, staff_name, designation, phone, address, "
            "monthly_salary, joining_date, is_active) VALUES (?,?,?,?,?,?,?,?)",
            SEED_STAFF,
        )
        # Salary seeds: everyone was paid for LAST month (paid on the 1st
        # of this month); the manager also already got THIS month's salary,
        # so the Staff page shows a mix of Paid / Not paid this month.
        today = date.today()
        first_this = today.replace(day=1)
        first_prev = (first_this - timedelta(days=1)).replace(day=1)
        this_month, prev_month = today.strftime("%Y-%m"), first_prev.strftime("%Y-%m")
        cur.executemany(
            "INSERT INTO salary_payments (payment_id, staff_id, month, amount, "
            "paid_date, note) VALUES (?,?,?,?,?,?)",
            [
                (1, 1, prev_month, 3500.00, first_this.isoformat(), "Monthly salary"),
                (2, 2, prev_month, 2200.00, first_this.isoformat(), "Monthly salary"),
                (3, 3, prev_month, 1500.00, first_this.isoformat(), "Monthly salary"),
                (4, 1, this_month, 3500.00, today.isoformat(), "Monthly salary"),
            ],
        )
        # Purchase seeds: stock that came in recently (the stock_qty in
        # products is what is left AFTER the sample sales above).
        cur.executemany(
            "INSERT INTO purchases (purchase_id, product_id, qty, cost_price, "
            "supplier, purchase_date) VALUES (?,?,?,?,?,?)",
            [
                (1, 2, 50, 18.00, "Gulf Beauty Supplies",
                 (today - timedelta(days=10)).isoformat()),
                (2, 1, 30, 30.00, "Gulf Beauty Supplies",
                 (today - timedelta(days=10)).isoformat()),
                (3, 10, 10, 80.00, "Arabian Oud Trading",
                 (today - timedelta(days=5)).isoformat()),
            ],
        )
        cur.executemany(
            "INSERT INTO expenses (expense_id, category, amount, expense_date, note) "
            "VALUES (?,?,?,?,?)",
            [
                (1, "Rent", 2500.00, first_prev.isoformat(), "Shop rent"),
                (2, "Electricity", 290.00,
                 (first_prev + timedelta(days=4)).isoformat(), "DEWA bill"),
                (3, "Rent", 2500.00, first_this.isoformat(), "Shop rent"),
                (4, "Electricity", 320.00, today.isoformat(), "DEWA bill"),
                (5, "Transport", 150.00, today.isoformat(), "Delivery fuel"),
            ],
        )
        self.conn.commit()

    # ------------------------------------------------------------- helpers
    def _run(self, sql, params=(), fetch=None):
        """Run one statement. fetch: None (write), 'all', or 'one'."""
        if not self.conn:
            raise FriendlyError("Not connected to the database.")
        try:
            cur = self.conn.cursor()
            cur.execute(sql, params)
            result = None
            if fetch == "all":
                result = cur.fetchall()
            elif fetch == "one":
                result = cur.fetchone()
            if self.test_mode:
                self.conn.commit()
            cur.close()
            return result
        except FriendlyError:
            raise
        except Exception as exc:
            if self.test_mode:
                try:
                    self.conn.rollback()
                except Exception:
                    pass
            raise _friendly(exc)

    def _like(self, term):
        return "%" + term + "%"

    @staticmethod
    def _date_str(value):
        if value is None:
            return ""
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d")
        return str(value)[:10]

    @staticmethod
    def _dt_str(value):
        if value is None:
            return ""
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d %H:%M")
        return str(value)[:16]

    @staticmethod
    def _money(value):
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return 0.0

    # ================================================================
    #  LOGIN
    # ================================================================
    def verify_user(self, username, password):
        row = self._run(
            f"SELECT user_id FROM users WHERE username={self.ph} AND password={self.ph}",
            (username, password),
            fetch="one",
        )
        return row is not None

    # ================================================================
    #  DASHBOARD numbers
    # ================================================================
    def counts(self):
        out = {}
        out["products"] = self._run("SELECT COUNT(*) FROM products", fetch="one")[0]
        out["customers"] = self._run("SELECT COUNT(*) FROM customers", fetch="one")[0]
        today_sql = "DATE(sale_date) = DATE('now')" if self.test_mode else "DATE(sale_date) = CURRENT_DATE"
        row = self._run(
            f"SELECT COUNT(*), COALESCE(SUM(total_amount),0) FROM sales WHERE {today_sql}",
            fetch="one",
        )
        out["sales_today_count"] = row[0]
        out["sales_today_total"] = self._money(row[1])
        out["low_stock"] = self._run(
            f"SELECT COUNT(*) FROM products WHERE stock_qty <= {LOW_STOCK_LIMIT}",
            fetch="one",
        )[0]
        out["total_dues"] = sum(self._money(r[4]) for r in self.dues_list())
        out["net_profit_month"] = self.profit_loss(
            date.today().strftime("%Y-%m"))["net"]
        return out

    def sales_last_7_days(self):
        """[(date 'YYYY-MM-DD', total AED), ...] - always exactly 7 rows,
        oldest first, days with no sales return 0. Feeds the dashboard chart."""
        if self.test_mode:
            sql = ("SELECT DATE(sale_date), COALESCE(SUM(total_amount),0) FROM sales "
                   "WHERE DATE(sale_date) >= DATE('now','-6 days') GROUP BY DATE(sale_date)")
        else:
            sql = ("SELECT DATE(sale_date), COALESCE(SUM(total_amount),0) FROM sales "
                   "WHERE DATE(sale_date) >= CURRENT_DATE - INTERVAL '6 days' "
                   "GROUP BY DATE(sale_date)")
        rows = self._run(sql, fetch="all")
        by_day = {self._date_str(r[0]): self._money(r[1]) for r in rows}
        today = date.today()
        return [
            ((today - timedelta(days=6 - i)).isoformat(),
             by_day.get((today - timedelta(days=6 - i)).isoformat(), 0.0))
            for i in range(7)
        ]

    def recent_sales(self, limit=8):
        """(sale_id, customer_name, date_time, total, paid, due) - newest first."""
        rows = self._run(
            "SELECT s.sale_id, COALESCE(c.customer_name,''), s.sale_date, "
            "s.total_amount, s.paid_amount FROM sales s "
            "LEFT JOIN customers c ON s.customer_id = c.customer_id "
            f"ORDER BY s.sale_id DESC LIMIT {int(limit)}",
            fetch="all",
        )
        return [
            (r[0], r[1], self._dt_str(r[2]), self._money(r[3]), self._money(r[4]),
             round(self._money(r[3]) - self._money(r[4]), 2))
            for r in rows
        ]

    def top_products(self, limit=5):
        """(product_name, total_qty_sold, total_amount AED) - best sellers first."""
        rows = self._run(
            "SELECT COALESCE(p.product_name,''), COALESCE(SUM(si.qty),0), "
            "COALESCE(SUM(si.qty * si.price),0) FROM sale_items si "
            "LEFT JOIN products p ON si.product_id = p.product_id "
            f"GROUP BY p.product_name ORDER BY SUM(si.qty) DESC LIMIT {int(limit)}",
            fetch="all",
        )
        return [(r[0], int(r[1]), self._money(r[2])) for r in rows]

    # ================================================================
    #  PRODUCTS  (with brand + photo)
    #  list rows: (id, name, category, price, cost, stock, brand, image_path)
    # ================================================================
    _PRODUCT_COLS = ("product_id, product_name, category, price, cost_price, "
                     "stock_qty, brand, image_path")

    def _product_row(self, r):
        return (r[0], r[1], r[2] or "", self._money(r[3]),
                "" if r[4] is None else self._money(r[4]), r[5],
                r[6] or "", r[7] or "")

    def list_products(self, search="", category=""):
        where, params = [], []
        if search:
            p = self.ph
            where.append(f"(product_name LIKE {p} OR category LIKE {p} OR brand LIKE {p})")
            params += [self._like(search)] * 3
        if category and category != "All Categories":
            where.append(f"category = {self.ph}")
            params.append(category)
        sql = f"SELECT {self._PRODUCT_COLS} FROM products"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY product_id"
        return [self._product_row(r) for r in self._run(sql, tuple(params), fetch="all")]

    def list_categories(self):
        rows = self._run(
            "SELECT DISTINCT category FROM products WHERE category IS NOT NULL "
            "ORDER BY category",
            fetch="all",
        )
        return [r[0] for r in rows]

    def get_product(self, product_id):
        row = self._run(
            f"SELECT {self._PRODUCT_COLS} FROM products WHERE product_id={self.ph}",
            (product_id,),
            fetch="one",
        )
        if not row:
            return None
        return {
            "product_id": row[0], "product_name": row[1], "category": row[2] or "",
            "price": self._money(row[3]),
            "cost_price": None if row[4] is None else self._money(row[4]),
            "stock_qty": row[5], "brand": row[6] or "", "image_path": row[7] or "",
        }

    def add_product(self, product_name, category, price, cost_price, stock_qty,
                    brand="", image_path=""):
        p = self.ph
        self._run(
            f"INSERT INTO products (product_name, category, price, cost_price, "
            f"stock_qty, brand, image_path) VALUES ({p},{p},{p},{p},{p},{p},{p})",
            (product_name, category or None, price, cost_price, stock_qty,
             brand or None, image_path or None),
        )

    def update_product(self, product_id, product_name, category, price, cost_price,
                       stock_qty, brand="", image_path=""):
        p = self.ph
        self._run(
            f"UPDATE products SET product_name={p}, category={p}, price={p}, "
            f"cost_price={p}, stock_qty={p}, brand={p}, image_path={p} "
            f"WHERE product_id={p}",
            (product_name, category or None, price, cost_price, stock_qty,
             brand or None, image_path or None, product_id),
        )

    def delete_product(self, product_id):
        self._run(f"DELETE FROM products WHERE product_id={self.ph}", (product_id,))

    def low_stock_products(self):
        """(id, name, category, price, stock, brand, image_path), lowest stock first."""
        rows = self._run(
            "SELECT product_id, product_name, category, price, stock_qty, brand, image_path "
            f"FROM products WHERE stock_qty <= {LOW_STOCK_LIMIT} ORDER BY stock_qty",
            fetch="all",
        )
        return [(r[0], r[1], r[2] or "", self._money(r[3]), r[4], r[5] or "", r[6] or "")
                for r in rows]

    # ================================================================
    #  CUSTOMERS + payments (baki / dues)
    # ================================================================
    def customer_due(self, customer_id):
        p = self.ph
        row = self._run(
            f"SELECT COALESCE(SUM(total_amount - paid_amount),0) FROM sales WHERE customer_id={p}",
            (customer_id,),
            fetch="one",
        )
        due = self._money(row[0])
        row = self._run(
            f"SELECT COALESCE(SUM(amount),0) FROM payments WHERE customer_id={p}",
            (customer_id,),
            fetch="one",
        )
        return round(due - self._money(row[0]), 2)

    def list_customers(self, search=""):
        if search:
            p = self.ph
            rows = self._run(
                f"SELECT customer_id, customer_name, phone, address, joined_date FROM customers "
                f"WHERE customer_name LIKE {p} OR phone LIKE {p} OR address LIKE {p} "
                f"ORDER BY customer_id",
                (self._like(search),) * 3,
                fetch="all",
            )
        else:
            rows = self._run(
                "SELECT customer_id, customer_name, phone, address, joined_date "
                "FROM customers ORDER BY customer_id",
                fetch="all",
            )
        return [
            (r[0], r[1], r[2] or "", r[3] or "", self._date_str(r[4]),
             self.customer_due(r[0]))
            for r in rows
        ]

    def add_customer(self, customer_name, phone, address):
        p = self.ph
        self._run(
            f"INSERT INTO customers (customer_name, phone, address) VALUES ({p},{p},{p})",
            (customer_name, phone or None, address or None),
        )

    def update_customer(self, customer_id, customer_name, phone, address):
        p = self.ph
        self._run(
            f"UPDATE customers SET customer_name={p}, phone={p}, address={p} "
            f"WHERE customer_id={p}",
            (customer_name, phone or None, address or None, customer_id),
        )

    def delete_customer(self, customer_id):
        self._run(f"DELETE FROM customers WHERE customer_id={self.ph}", (customer_id,))

    def add_payment(self, customer_id, amount, note=""):
        p = self.ph
        self._run(
            f"INSERT INTO payments (customer_id, amount, note) VALUES ({p},{p},{p})",
            (customer_id, amount, note or None),
        )

    def dues_list(self):
        """(customer_id, name, phone, address, total_due) - only dues > 0, biggest first."""
        out = [r for r in self.list_customers() if r[5] > 0]
        result = [(r[0], r[1], r[2], r[3], r[5]) for r in out]
        result.sort(key=lambda x: -x[4])
        return result

    # ================================================================
    #  STAFF + SALARY
    #  list rows: (id, name, designation, phone, address, monthly_salary,
    #              joining_date, is_active, paid_this_month)
    # ================================================================
    def _staff_row(self, r):
        return (r[0], r[1], r[2] or "", r[3] or "", r[4] or "",
                self._money(r[5]), self._date_str(r[6]), bool(r[7]),
                self.salary_paid_in_month(r[0], date.today().strftime("%Y-%m")))

    def list_staff(self, search=""):
        cols = ("staff_id, staff_name, designation, phone, address, "
                "monthly_salary, joining_date, is_active")
        if search:
            p = self.ph
            rows = self._run(
                f"SELECT {cols} FROM staff WHERE staff_name LIKE {p} "
                f"OR designation LIKE {p} OR phone LIKE {p} ORDER BY staff_id",
                (self._like(search),) * 3,
                fetch="all",
            )
        else:
            rows = self._run(f"SELECT {cols} FROM staff ORDER BY staff_id",
                             fetch="all")
        return [self._staff_row(r) for r in rows]

    def get_staff(self, staff_id):
        row = self._run(
            "SELECT staff_id, staff_name, designation, phone, address, "
            "monthly_salary, joining_date, is_active FROM staff "
            f"WHERE staff_id={self.ph}",
            (staff_id,),
            fetch="one",
        )
        if not row:
            return None
        return {
            "staff_id": row[0], "staff_name": row[1],
            "designation": row[2] or "", "phone": row[3] or "",
            "address": row[4] or "", "monthly_salary": self._money(row[5]),
            "joining_date": self._date_str(row[6]), "is_active": bool(row[7]),
        }

    def add_staff(self, staff_name, designation, phone, address,
                  monthly_salary, joining_date=None):
        salary = self._money(monthly_salary)
        if salary < 0:
            raise FriendlyError("Monthly salary cannot be less than 0.")
        p = self.ph
        self._run(
            f"INSERT INTO staff (staff_name, designation, phone, address, "
            f"monthly_salary, joining_date) VALUES ({p},{p},{p},{p},{p},{p})",
            (staff_name, designation or None, phone or None, address or None,
             salary, joining_date or date.today().isoformat()),
        )

    def update_staff(self, staff_id, staff_name, designation, phone, address,
                     monthly_salary, joining_date=None):
        salary = self._money(monthly_salary)
        if salary < 0:
            raise FriendlyError("Monthly salary cannot be less than 0.")
        p = self.ph
        self._run(
            f"UPDATE staff SET staff_name={p}, designation={p}, phone={p}, "
            f"address={p}, monthly_salary={p}, joining_date={p} "
            f"WHERE staff_id={p}",
            (staff_name, designation or None, phone or None, address or None,
             salary, joining_date or date.today().isoformat(), staff_id),
        )

    def set_staff_active(self, staff_id, active):
        """Soft deactivate / reactivate - salary history is never deleted."""
        self._run(
            f"UPDATE staff SET is_active={self.ph} WHERE staff_id={self.ph}",
            (1 if active else 0, staff_id),
        )

    def salary_paid_in_month(self, staff_id, month):
        """Total salary already paid to one staff member for month 'YYYY-MM'."""
        p = self.ph
        row = self._run(
            f"SELECT COALESCE(SUM(amount),0) FROM salary_payments "
            f"WHERE staff_id={p} AND month={p}",
            (staff_id, month),
            fetch="one",
        )
        return self._money(row[0]) if row else 0.0

    def pay_salary(self, staff_id, month, amount, paid_date=None, note=""):
        """Record one salary payment. month is 'YYYY-MM' (the month the
        salary is FOR). Paying more than the monthly salary, or paying
        the same month twice, is allowed - the totals stay visible in
        the staff list and the salary history."""
        try:
            datetime.strptime((month or "").strip(), "%Y-%m")
        except (ValueError, AttributeError):
            raise FriendlyError("Salary month must be like 2026-12 (YYYY-MM).")
        amount = self._money(amount)
        if amount <= 0:
            raise FriendlyError("Salary amount must be more than 0.")
        p = self.ph
        self._run(
            f"INSERT INTO salary_payments (staff_id, month, amount, paid_date, note) "
            f"VALUES ({p},{p},{p},{p},{p})",
            (staff_id, month.strip(), amount,
             paid_date or date.today().isoformat(), note or None),
        )

    def salary_history(self, staff_id):
        """(payment_id, month, amount, paid_date, note) - newest first."""
        rows = self._run(
            "SELECT payment_id, month, amount, paid_date, note "
            f"FROM salary_payments WHERE staff_id={self.ph} "
            "ORDER BY payment_id DESC",
            (staff_id,),
            fetch="all",
        )
        return [(r[0], r[1], self._money(r[2]), self._date_str(r[3]), r[4] or "")
                for r in rows]

    # ================================================================
    #  PURCHASES (stock-in: buying products from a supplier)
    #  list rows: (id, product_name, qty, cost_price, total_cost,
    #              supplier, purchase_date)
    # ================================================================
    def list_purchases(self, search=""):
        base = (
            "SELECT pu.purchase_id, COALESCE(p.product_name,''), pu.qty, "
            "pu.cost_price, pu.supplier, pu.purchase_date FROM purchases pu "
            "LEFT JOIN products p ON pu.product_id = p.product_id "
        )
        if search:
            rows = self._run(
                base + f"WHERE p.product_name LIKE {self.ph} "
                       f"OR pu.supplier LIKE {self.ph} "
                       "ORDER BY pu.purchase_id DESC",
                (self._like(search),) * 2,
                fetch="all",
            )
        else:
            rows = self._run(base + "ORDER BY pu.purchase_id DESC", fetch="all")
        return [
            (r[0], r[1], r[2], self._money(r[3]),
             round(r[2] * self._money(r[3]), 2), r[4] or "", self._date_str(r[5]))
            for r in rows
        ]

    def add_purchase(self, product_id, qty, cost_price, supplier="",
                     purchase_date=None):
        """Record a purchase: the purchase row is saved, the product
        stock INCREASES by qty and the product cost price becomes the
        latest purchase cost."""
        prod = self.get_product(product_id)
        if not prod:
            raise FriendlyError("Product not found. Please refresh and try again.")
        qty = int(qty)
        if qty <= 0:
            raise FriendlyError("Purchase quantity must be at least 1.")
        cost = self._money(cost_price)
        if cost < 0:
            raise FriendlyError("Cost price cannot be less than 0.")
        day = purchase_date or date.today().isoformat()
        p = self.ph
        if self.test_mode:
            cur = self.conn.cursor()
            cur.execute(
                "INSERT INTO purchases (product_id, qty, cost_price, supplier, "
                "purchase_date) VALUES (?,?,?,?,?)",
                (product_id, qty, cost, supplier or None, day),
            )
            cur.execute(
                "UPDATE products SET stock_qty = stock_qty + ?, cost_price = ? "
                "WHERE product_id = ?",
                (qty, cost, product_id),
            )
            self.conn.commit()
            return
        cur = self.conn.cursor()
        try:
            cur.execute(
                f"INSERT INTO purchases (product_id, qty, cost_price, supplier, "
                f"purchase_date) VALUES ({p},{p},{p},{p},{p})",
                (product_id, qty, cost, supplier or None, day),
            )
            cur.execute(
                f"UPDATE products SET stock_qty = stock_qty + {p}, "
                f"cost_price = {p} WHERE product_id = {p}",
                (qty, cost, product_id),
            )
            cur.close()
        except Exception as exc:
            raise _friendly(exc)

    # ================================================================
    #  EXPENSES (shop running costs: rent, electricity, ...)
    #  list rows: (id, category, amount, expense_date, note)
    # ================================================================
    def list_expenses(self, search=""):
        if search:
            p = self.ph
            rows = self._run(
                f"SELECT expense_id, category, amount, expense_date, note "
                f"FROM expenses WHERE category LIKE {p} OR note LIKE {p} "
                "ORDER BY expense_id DESC",
                (self._like(search),) * 2,
                fetch="all",
            )
        else:
            rows = self._run(
                "SELECT expense_id, category, amount, expense_date, note "
                "FROM expenses ORDER BY expense_id DESC",
                fetch="all",
            )
        return [(r[0], r[1] or "", self._money(r[2]), self._date_str(r[3]),
                 r[4] or "") for r in rows]

    def add_expense(self, category, amount, expense_date=None, note=""):
        amount = self._money(amount)
        if amount <= 0:
            raise FriendlyError("Expense amount must be more than 0.")
        p = self.ph
        self._run(
            f"INSERT INTO expenses (category, amount, expense_date, note) "
            f"VALUES ({p},{p},{p},{p})",
            (category or None, amount,
             expense_date or date.today().isoformat(), note or None),
        )

    def update_expense(self, expense_id, category, amount, expense_date=None,
                       note=""):
        amount = self._money(amount)
        if amount <= 0:
            raise FriendlyError("Expense amount must be more than 0.")
        p = self.ph
        self._run(
            f"UPDATE expenses SET category={p}, amount={p}, expense_date={p}, "
            f"note={p} WHERE expense_id={p}",
            (category or None, amount,
             expense_date or date.today().isoformat(), note or None, expense_id),
        )

    def delete_expense(self, expense_id):
        self._run(f"DELETE FROM expenses WHERE expense_id={self.ph}",
                  (expense_id,))

    # ================================================================
    #  PROFIT & LOSS  (lav / los)
    #  Income  = sales total of the period
    #  COGS    = qty sold x product cost price
    #  Gross   = Income - COGS
    #  Net     = Gross - salary payments - other expenses
    # ================================================================
    def _month_cond(self, column, month):
        """(sql_condition, params) filtering a date column to 'YYYY-MM'.
        Empty condition when month is None (all time)."""
        if not month:
            return "", ()
        if self.test_mode:
            return f"strftime('%Y-%m', {column}) = {self.ph}", (month,)
        return f"TO_CHAR({column}, 'YYYY-MM') = {self.ph}", (month,)

    def profit_loss(self, month=None):
        """month: 'YYYY-MM', or None for all time. Every figure comes
        from a real database query. Returns a dict:
        {month, income, cogs, gross_profit, salary_total,
         expenses_total, net}  (net < 0 means a loss)."""
        def total(sql, params=()):
            row = self._run(sql, params, fetch="one")
            return self._money(row[0]) if row else 0.0

        cond, params = self._month_cond("sale_date", month)
        where = f" WHERE {cond}" if cond else ""
        income = total(
            f"SELECT COALESCE(SUM(total_amount),0) FROM sales{where}", params)

        cond, params = self._month_cond("s.sale_date", month)
        where = f" WHERE {cond}" if cond else ""
        cogs = total(
            "SELECT COALESCE(SUM(si.qty * COALESCE(p.cost_price,0)),0) "
            "FROM sale_items si JOIN sales s ON si.sale_id = s.sale_id "
            f"LEFT JOIN products p ON si.product_id = p.product_id{where}",
            params)

        if month:
            salary = total(
                f"SELECT COALESCE(SUM(amount),0) FROM salary_payments "
                f"WHERE month={self.ph}", (month,))
        else:
            salary = total("SELECT COALESCE(SUM(amount),0) FROM salary_payments")

        cond, params = self._month_cond("expense_date", month)
        where = f" WHERE {cond}" if cond else ""
        expenses = total(
            f"SELECT COALESCE(SUM(amount),0) FROM expenses{where}", params)

        income, cogs = round(income, 2), round(cogs, 2)
        salary, expenses = round(salary, 2), round(expenses, 2)
        gross = round(income - cogs, 2)
        return {
            "month": month or "all",
            "income": income,
            "cogs": cogs,
            "gross_profit": gross,
            "salary_total": salary,
            "expenses_total": expenses,
            "net": round(gross - salary - expenses, 2),
        }

    # ================================================================
    #  SALES / POS
    # ================================================================
    def create_sale(self, customer_id, items, paid_amount):
        """items: list of (product_id, qty). Price is taken from the product.
        Checks stock first, then saves the sale and reduces stock.
        Returns the new sale_id. Due (baki) = total - paid.
        customer_id=None means a walk-in (cash) customer: the full amount
        must be paid, because there is no account to hold the due."""
        if not items:
            raise FriendlyError("The bill is empty. Add at least one product.")
        lines, total = [], 0.0
        for product_id, qty in items:
            prod = self.get_product(product_id)
            if not prod:
                raise FriendlyError("One product was not found. Please refresh and try again.")
            if qty <= 0:
                raise FriendlyError("Quantity must be at least 1.")
            if qty > prod["stock_qty"]:
                raise FriendlyError(
                    f"Not enough stock for {prod['product_name']}. "
                    f"In stock: {prod['stock_qty']}, you asked: {qty}."
                )
            total += round(prod["price"] * qty, 2)
            lines.append((product_id, qty, prod["price"]))
        total = round(total, 2)
        paid = self._money(paid_amount)
        if paid < 0:
            raise FriendlyError("Paid amount cannot be less than 0.")
        if paid > total:
            raise FriendlyError("Paid amount cannot be more than the bill total.")
        if customer_id is None and paid < total:
            raise FriendlyError(
                "Walk-in sale: this customer has no dues account, "
                "so the full amount must be paid now."
            )
        p = self.ph
        if self.test_mode:
            cur = self.conn.cursor()
            cur.execute(
                "INSERT INTO sales (customer_id, total_amount, paid_amount) VALUES (?,?,?)",
                (customer_id, total, paid),
            )
            sale_id = cur.lastrowid
            for product_id, qty, price in lines:
                cur.execute(
                    "INSERT INTO sale_items (sale_id, product_id, qty, price) VALUES (?,?,?,?)",
                    (sale_id, product_id, qty, price),
                )
                cur.execute(
                    "UPDATE products SET stock_qty = stock_qty - ? WHERE product_id = ?",
                    (qty, product_id),
                )
            self.conn.commit()
            return sale_id
        cur = self.conn.cursor()
        try:
            cur.execute(
                f"INSERT INTO sales (customer_id, total_amount, paid_amount) "
                f"VALUES ({p},{p},{p}) RETURNING sale_id",
                (customer_id, total, paid),
            )
            sale_id = cur.fetchone()[0]
            for product_id, qty, price in lines:
                cur.execute(
                    f"INSERT INTO sale_items (sale_id, product_id, qty, price) "
                    f"VALUES ({p},{p},{p},{p})",
                    (sale_id, product_id, qty, price),
                )
                cur.execute(
                    f"UPDATE products SET stock_qty = stock_qty - {p} WHERE product_id={p}",
                    (qty, product_id),
                )
            cur.close()
            return sale_id
        except Exception as exc:
            raise _friendly(exc)

    def list_sales(self, search="", today_only=False):
        base = (
            "SELECT s.sale_id, s.customer_id, COALESCE(c.customer_name, ''), s.sale_date, "
            "s.total_amount, s.paid_amount "
            "FROM sales s LEFT JOIN customers c ON s.customer_id = c.customer_id "
        )
        where, params = [], []
        if today_only:
            where.append("DATE(s.sale_date) = DATE('now')" if self.test_mode
                         else "DATE(s.sale_date) = CURRENT_DATE")
        if search:
            where.append(f"c.customer_name LIKE {self.ph}")
            params.append(self._like(search))
        sql = base + ("WHERE " + " AND ".join(where) + " " if where else "") + "ORDER BY s.sale_id"
        rows = self._run(sql, tuple(params), fetch="all")
        return [
            (r[0], r[2], self._dt_str(r[3]), self._money(r[4]), self._money(r[5]),
             round(self._money(r[4]) - self._money(r[5]), 2))
            for r in rows
        ]

    def sale_items(self, sale_id):
        rows = self._run(
            "SELECT COALESCE(p.product_name, ''), si.qty, si.price, si.qty * si.price "
            f"FROM sale_items si LEFT JOIN products p ON si.product_id = p.product_id "
            f"WHERE si.sale_id={self.ph} ORDER BY si.item_id",
            (sale_id,),
            fetch="all",
        )
        return [(r[0], r[1], self._money(r[2]), self._money(r[3])) for r in rows]

    def get_sale_invoice(self, sale_id):
        """Everything needed to show / print one bill as an invoice:
        {sale_id, customer_name, phone, address, sale_date, total, paid,
         due, items: [(product_name, qty, price, amount), ...]}
        Returns None when the bill does not exist."""
        row = self._run(
            "SELECT s.sale_id, COALESCE(c.customer_name,''), COALESCE(c.phone,''), "
            "COALESCE(c.address,''), s.sale_date, s.total_amount, s.paid_amount "
            "FROM sales s LEFT JOIN customers c ON s.customer_id = c.customer_id "
            f"WHERE s.sale_id={self.ph}",
            (sale_id,),
            fetch="one",
        )
        if not row:
            return None
        total, paid = self._money(row[5]), self._money(row[6])
        return {
            "sale_id": row[0],
            "customer_name": row[1],
            "phone": row[2],
            "address": row[3],
            "sale_date": self._dt_str(row[4]),
            "total": total,
            "paid": paid,
            "due": round(total - paid, 2),
            "items": self.sale_items(sale_id),
        }

    # ================================================================
    #  CSV EXPORT data (Settings page)
    # ================================================================
    def export_rows(self, name):
        """Return (columns, rows) for CSV export."""
        queries = {
            "products": (
                ["product_id", "product_name", "category", "price", "cost_price",
                 "stock_qty", "brand", "image_path"],
                "SELECT product_id, product_name, category, price, cost_price, "
                "stock_qty, brand, image_path FROM products ORDER BY product_id",
            ),
            "customers": (
                ["customer_id", "customer_name", "phone", "address", "joined_date", "total_due"],
                None,  # built from list_customers
            ),
            "sales": (
                ["sale_id", "customer", "sale_date", "total_amount", "paid_amount", "due_amount"],
                None,  # built from list_sales
            ),
            "sale_items": (
                ["item_id", "sale_id", "product_id", "qty", "price"],
                "SELECT item_id, sale_id, product_id, qty, price FROM sale_items ORDER BY item_id",
            ),
            "payments": (
                ["payment_id", "customer_id", "payment_date", "amount", "note"],
                "SELECT payment_id, customer_id, payment_date, amount, note "
                "FROM payments ORDER BY payment_id",
            ),
            "staff": (
                ["staff_id", "staff_name", "designation", "phone", "address",
                 "monthly_salary", "joining_date", "is_active"],
                "SELECT staff_id, staff_name, designation, phone, address, "
                "monthly_salary, joining_date, is_active FROM staff "
                "ORDER BY staff_id",
            ),
            "salary_payments": (
                ["payment_id", "staff_id", "month", "amount", "paid_date", "note"],
                "SELECT payment_id, staff_id, month, amount, paid_date, note "
                "FROM salary_payments ORDER BY payment_id",
            ),
            "purchases": (
                ["purchase_id", "product_id", "qty", "cost_price", "supplier",
                 "purchase_date"],
                "SELECT purchase_id, product_id, qty, cost_price, supplier, "
                "purchase_date FROM purchases ORDER BY purchase_id",
            ),
            "expenses": (
                ["expense_id", "category", "amount", "expense_date", "note"],
                "SELECT expense_id, category, amount, expense_date, note "
                "FROM expenses ORDER BY expense_id",
            ),
        }
        cols, sql = queries[name]
        if name == "customers":
            return cols, [(r[0], r[1], r[2], r[3], r[4], r[5]) for r in self.list_customers()]
        if name == "sales":
            return cols, [(r[0], r[1], r[2], r[3], r[4], r[5]) for r in self.list_sales()]
        rows = self._run(sql, fetch="all")
        rows = [
            tuple(self._date_str(v) if hasattr(v, "strftime") else v for v in r)
            for r in rows
        ]
        return cols, rows
