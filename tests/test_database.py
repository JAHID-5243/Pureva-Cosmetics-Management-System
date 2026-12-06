"""Database-layer test for Pureva Cosmetics (SQLite test mode).

Run:  PUREVA_TEST_SQLITE=1 python3 tests/test_database.py
"""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["PUREVA_TEST_SQLITE"] = "1"

from database import DB, FriendlyError

fails = []


def check(name, got, want):
    ok = got == want
    print(("PASS" if ok else "FAIL"), name, "-> got", repr(got), "want", repr(want))
    if not ok:
        fails.append(name)


db = DB({}).connect()

# login
check("verify admin ok", db.verify_user("admin", "admin123"), True)
check("verify wrong pw", db.verify_user("admin", "nope"), False)

# seed counts: products 12, customers 4, today 2 bills / AED 260,
# dues = Fatima 45 + Priya (100-40) 60 + Maryam 20 = 125
# low stock = lipstick(3) + aloe(4) + foundation(4) = 3
c = db.counts()
check("products", c["products"], 12)
check("customers", c["customers"], 4)
check("sales_today_count", c["sales_today_count"], 2)
check("sales_today_total", c["sales_today_total"], 260.0)
check("total_dues", c["total_dues"], 125.0)
check("low_stock", c["low_stock"], 3)

# dashboard data
week = db.sales_last_7_days()
check("sales_last_7_days rows", len(week), 7)
check("sales_last_7_days totals", [v for _d, v in week],
      [65.0, 60.0, 70.0, 70.0, 83.0, 176.0, 260.0])
recent = db.recent_sales(8)
check("recent_sales rows", len(recent), 8)
check("recent_sales newest", (recent[0][0], recent[0][1], recent[0][3], recent[0][5]),
      (8, "Fatima Noor", 145.0, 45.0))
top = db.top_products(5)
check("top_products first", (top[0][0], top[0][1], top[0][2]),
      ("Pureva Herbal Shampoo", 5, 150.0))
low = db.low_stock_products()
check("low_stock names", [r[1] for r in low],
      ["Matte Lipstick Red", "Aloe Vera Gel", "Silk Foundation"])

# product with photo + brand
p1 = db.get_product(1)
check("product 1 brand", p1["brand"], "Pureva")
check("product 1 image", p1["image_path"], "images/products/face_cream.jpg")
check("all products have image", all(r[7] for r in db.list_products()), True)
check("category filter", len(db.list_products(category="Makeup")), 3)
check("brand search", len(db.list_products("Pureva Gold")), 2)

db.add_product("Test Cream", "Skin Care", 33.0, 20.0, 9,
               brand="Pureva", image_path="images/products/face_cream.jpg")
found = db.list_products("Test Cream")
check("add product with image", (len(found), found[0][6], found[0][7]),
      (1, "Pureva", "images/products/face_cream.jpg"))
pid = found[0][0]
db.update_product(pid, "Test Cream", "Skin Care", 36.0, 20.0, 7,
                  brand="Pureva Gold", image_path="images/products/aloe_gel.jpg")
check("update product", (db.get_product(pid)["price"], db.get_product(pid)["brand"]),
      (36.0, "Pureva Gold"))

# customer + sale: 2 x Face Cream (45) = 90, paid 50 -> due 40; stock 25 -> 23
db.add_customer("Test Buyer", "0500000000", "Dubai")
new_cust = db.list_customers("Test Buyer")[0][0]
before = db.get_product(1)["stock_qty"]
sale_id = db.create_sale(new_cust, [(1, 2)], 50.0)
check("stock reduced", db.get_product(1)["stock_qty"], before - 2)
check("new customer due", db.customer_due(new_cust), 40.0)
check("sale items", db.sale_items(sale_id), [("Pureva Rose Face Cream", 2, 45.0, 90.0)])

# invoice data for the sale just saved (2 x Face Cream = 90, paid 50)
inv = db.get_sale_invoice(sale_id)
check("invoice customer", inv["customer_name"], "Test Buyer")
check("invoice phone", inv["phone"], "0500000000")
check("invoice total/paid/due", (inv["total"], inv["paid"], inv["due"]), (90.0, 50.0, 40.0))
check("invoice items", inv["items"], [("Pureva Rose Face Cream", 2, 45.0, 90.0)])
check("invoice missing bill", db.get_sale_invoice(99999), None)

# payment reduces due
db.add_payment(new_cust, 40.0, "full pay")
check("due after payment", db.customer_due(new_cust), 0.0)

# reports data: dues list (biggest first) + sales lists
dues = db.dues_list()
check("dues list", [(r[1], r[4]) for r in dues],
      [("Priya Sharma", 60.0), ("Fatima Noor", 45.0), ("Maryam Ali", 20.0)])
check("list_sales all", len(db.list_sales()), 9)
check("list_sales today", len(db.list_sales(today_only=True)), 3)

# friendly errors
for name, fn in [
    ("over-stock blocked", lambda: db.create_sale(new_cust, [(1, 9999)], 0.0)),
    ("over-pay blocked", lambda: db.create_sale(new_cust, [(1, 1)], 99999.0)),
    ("walk-in part-pay blocked", lambda: db.create_sale(None, [(2, 1)], 10.0)),
    ("zero qty blocked", lambda: db.create_sale(new_cust, [(1, 0)], 0.0)),
    ("negative paid blocked", lambda: db.create_sale(new_cust, [(1, 1)], -5.0)),
]:
    try:
        fn()
        check(name, "no error", "FriendlyError")
    except FriendlyError:
        print("PASS", name)

# delete unused product works; sold product blocked by FK
db.delete_product(pid)
check("delete unused product", db.get_product(pid), None)
try:
    db.delete_product(1)
    check("delete sold product blocked", "no error", "FriendlyError")
except FriendlyError:
    print("PASS delete sold product blocked")

# walk-in (no customer) cash sale: full payment works, no due is recorded
walk_id = db.create_sale(None, [(2, 1)], 30.0)
check("walk-in stock reduced", db.get_product(2)["stock_qty"], 39)
winv = db.get_sale_invoice(walk_id)
check("walk-in invoice", (winv["customer_name"], winv["total"], winv["due"]),
      ("", 30.0, 0.0))

cols, rows = db.export_rows("products")
check("export products cols has image_path", "image_path" in cols, True)
check("export products rows", len(rows), 12)
for exp_name, exp_want in [("customers", 5), ("sales", 10),
                           ("sale_items", 15), ("payments", 2)]:
    _ecols, _erows = db.export_rows(exp_name)
    check(f"export {exp_name} rows", len(_erows), exp_want)

# ---------------- STAFF + SALARY ----------------
THIS_MONTH = date.today().strftime("%Y-%m")
check("seed staff count", len(db.list_staff()), 3)
check("seed staff 1 paid this month", db.salary_paid_in_month(1, THIS_MONTH), 3500.0)
check("seed staff 2 not paid this month", db.salary_paid_in_month(2, THIS_MONTH), 0.0)
db.add_staff("Test Staff", "Cashier", "0509999999", "Dubai", 1800.0, "2026-01-05")
staff_rows = db.list_staff("Test Staff")
check("add staff", (len(staff_rows), staff_rows[0][5], staff_rows[0][7]),
      (1, 1800.0, True))
tid = staff_rows[0][0]
check("new staff paid this month", db.salary_paid_in_month(tid, THIS_MONTH), 0.0)
db.update_staff(tid, "Test Staff", "Cashier", "0509999999", "Dubai", 2000.0, "2026-01-05")
check("update staff salary", db.get_staff(tid)["monthly_salary"], 2000.0)
db.pay_salary(tid, THIS_MONTH, 2000.0, note="Monthly salary")
check("pay salary recorded", db.salary_paid_in_month(tid, THIS_MONTH), 2000.0)
check("staff list shows paid", db.list_staff("Test Staff")[0][8], 2000.0)
hist = db.salary_history(tid)
check("salary history", (len(hist), hist[0][1], hist[0][2]), (1, THIS_MONTH, 2000.0))
for name, fn in [
    ("salary zero blocked", lambda: db.pay_salary(tid, THIS_MONTH, 0.0)),
    ("salary negative blocked", lambda: db.pay_salary(tid, THIS_MONTH, -50.0)),
    ("salary bad month blocked", lambda: db.pay_salary(tid, "Dec 2026", 100.0)),
]:
    try:
        fn()
        check(name, "no error", "FriendlyError")
    except FriendlyError:
        print("PASS", name)
db.set_staff_active(tid, False)
check("staff deactivated", db.get_staff(tid)["is_active"], False)
db.set_staff_active(tid, True)
check("staff reactivated", db.get_staff(tid)["is_active"], True)

# ---------------- PURCHASES (stock-in) ----------------
check("seed purchases", len(db.list_purchases()), 3)
lip_before = db.get_product(3)
db.add_purchase(3, 20, 13.50, "Test Supplier")
lip_after = db.get_product(3)
check("purchase stock increase", lip_after["stock_qty"], lip_before["stock_qty"] + 20)
check("purchase cost updated", lip_after["cost_price"], 13.50)
first_purchase = db.list_purchases()[0]
check("purchase list row", (first_purchase[1], first_purchase[2], first_purchase[4],
                            first_purchase[5]),
      ("Matte Lipstick Red", 20, 270.0, "Test Supplier"))

# ---------------- EXPENSES ----------------
exp_before = len(db.list_expenses())
db.add_expense("Other", 75.50, note="Test expense")
check("add expense", len(db.list_expenses()), exp_before + 1)
exp_row = db.list_expenses("Test expense")[0]
db.update_expense(exp_row[0], "Other", 80.0, exp_row[3], "Test expense")
check("update expense", db.list_expenses("Test expense")[0][2], 80.0)
db.delete_expense(exp_row[0])
check("delete expense", len(db.list_expenses()), exp_before)
try:
    db.add_expense("Rent", 0.0)
    check("expense zero blocked", "no error", "FriendlyError")
except FriendlyError:
    print("PASS expense zero blocked")

# ---------------- PROFIT & LOSS (exact delta math) ----------------
# Baseline for the current month, then: sell 2 x Face Wash (price 28,
# cost 15) fully paid, pay 100 salary, add a 40 transport expense.
# Expected deltas: income +56, cogs +30, gross +26, salary +100,
# expenses +40, net = 26 - 100 - 40 = -114.
pl0 = db.profit_loss(THIS_MONTH)
db.create_sale(new_cust, [(5, 2)], 56.0)
db.pay_salary(tid, THIS_MONTH, 100.0, note="Extra")
db.add_expense("Transport", 40.0, note="P&L test")
pl1 = db.profit_loss(THIS_MONTH)
check("pl income delta", round(pl1["income"] - pl0["income"], 2), 56.0)
check("pl cogs delta", round(pl1["cogs"] - pl0["cogs"], 2), 30.0)
check("pl gross delta", round(pl1["gross_profit"] - pl0["gross_profit"], 2), 26.0)
check("pl salary delta", round(pl1["salary_total"] - pl0["salary_total"], 2), 100.0)
check("pl expenses delta", round(pl1["expenses_total"] - pl0["expenses_total"], 2), 40.0)
check("pl net delta", round(pl1["net"] - pl0["net"], 2), -114.0)
check("pl gross formula", pl1["gross_profit"], round(pl1["income"] - pl1["cogs"], 2))
check("pl net formula", pl1["net"],
      round(pl1["gross_profit"] - pl1["salary_total"] - pl1["expenses_total"], 2))
pl_all = db.profit_loss()
check("pl all-time formula", pl_all["net"],
      round(pl_all["gross_profit"] - pl_all["salary_total"]
            - pl_all["expenses_total"], 2))
check("pl all-time income >= month income", pl_all["income"] >= pl1["income"], True)
check("counts net profit matches pl", db.counts()["net_profit_month"], pl1["net"])

# exports of the new tables
for exp_name, exp_want in [("staff", 4), ("salary_payments", 6),
                           ("purchases", 4), ("expenses", 6)]:
    _ecols, _erows = db.export_rows(exp_name)
    check(f"export {exp_name} rows", len(_erows), exp_want)

db.close()
print()
print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
