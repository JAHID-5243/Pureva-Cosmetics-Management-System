"""Headless UI test (run under xvfb-run) for Pureva Cosmetics.

Run:  PUREVA_TEST_SQLITE=1 xvfb-run -a python3 tests/test_ui.py
Logs in with admin/admin123 and opens all pages + dialogs.
"""
import os
import sys
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["PUREVA_TEST_SQLITE"] = "1"

from database import DB
from main import App


def close_toplevels(root):
    for w in root.winfo_children():
        if isinstance(w, tk.Toplevel):
            w.destroy()
    root.update()


root = tk.Tk()
app = App(root)
root.update()

# Bypass the connection window: connect the test DB directly.
app.db = DB({}).connect()
app.show_admin_login()
root.update()

app.login_user.delete(0, "end")
app.login_user.insert(0, "admin")
app.login_pass.delete(0, "end")
app.login_pass.insert(0, "admin123")
app.do_admin_login()
root.update()
assert app.content is not None, "main window did not open"
print("PASS login + main window (header + sidebar)")

pages = [
    ("Dashboard", app.page_dashboard),
    ("Products", app.page_products),
    ("New Sale", app.page_new_sale),
    ("Customers", app.page_customers),
    ("Staff", app.page_staff),
    ("Purchases", app.page_purchases),
    ("Expenses", app.page_expenses),
    ("Reports", app.page_reports),
    ("Settings", app.page_settings),
]
assert set(app.nav_buttons) == {name for name, _fn in pages}, \
    "sidebar does not list all 9 pages"
print("PASS sidebar has all 9 pages")
for name, fn in pages:
    app.navigate(name, fn)
    root.update()
    print("PASS page:", name)

# Products page must have built photo cards for all 12 seed products.
app.navigate("Products", app.page_products)
root.update()
assert len(app._card_frames) == 12, f"expected 12 product cards, got {len(app._card_frames)}"
print("PASS product photo card grid (12 cards)")

# Selecting a card works.
app.selected_product_id = 1
prod = app.db.get_product(app.selected_product_id)
assert prod and prod["image_path"], "selected product has no photo"
print("PASS card select -> product with photo:", prod["product_name"])

# Regression: the Products page registers a global <MouseWheel> handler
# for its card-grid canvas, and navigating away destroys that canvas.
# A wheel event after that must be a silent no-op - on the old code it
# raised "_tkinter.TclError: invalid command name ...!canvas" in the
# console. Callback exceptions do not propagate out of event_generate,
# so record them through report_callback_exception.
callback_errors = []
root.report_callback_exception = \
    lambda exc, val, tb: callback_errors.append(val)
app.navigate("Dashboard", app.page_dashboard)  # Products canvas destroyed
root.update()
root.event_generate("<MouseWheel>", when="now", delta=-120)
root.update()
assert not callback_errors, \
    f"wheel event after leaving Products raised: {callback_errors}"
print("PASS mouse wheel after page destroy is a safe no-op")
app.navigate("Products", app.page_products)
root.update()
root.event_generate("<MouseWheel>", when="now", delta=-120)
root.update()
assert not callback_errors, \
    f"wheel event on the Products page raised: {callback_errors}"
assert len(app._card_frames) == 12, "product grid broken after wheel test"
print("PASS mouse wheel on Products page is safe, app still works")
del root.report_callback_exception

# Add Product dialog (with Choose Photo button).
app.product_form(lambda: None)
root.update()
close_toplevels(root)
print("PASS product dialog (photo chooser)")

# Edit Product dialog for a seeded product.
app.product_form(lambda: None, app.db.get_product(2))
root.update()
close_toplevels(root)
print("PASS product edit dialog")

# Customer + payment dialogs.
app.navigate("Customers", app.page_customers)
app.customer_form(lambda: None)
root.update()
close_toplevels(root)
print("PASS customer dialog")
app.payment_form((1, "Ayesha Khan", "0501234567", "Deira, Dubai", "2026-11-02", "0.00"),
                 lambda: None)
root.update()
close_toplevels(root)
print("PASS payment dialog")

# Invoice window - the same one that opens automatically after a sale
# is saved on the New Sale page, and from Reports -> View Invoice.
app.navigate("Reports", app.page_reports)
root.update()
app.show_invoice(8)
root.update()
inv_wins = [w for w in root.winfo_children()
            if isinstance(w, tk.Toplevel) and "Invoice" in w.title()]
assert inv_wins, "invoice window did not open"
print("PASS invoice window (Bill No: 8)")
close_toplevels(root)

# Printable invoice text + the file the Print button creates
# (messagebox is stubbed so the headless run cannot block).
import main as main_mod

main_mod.messagebox.showinfo = lambda *a, **k: None
main_mod.messagebox.showwarning = lambda *a, **k: None
inv = app.db.get_sale_invoice(8)
text = app.invoice_text(inv)
assert "PUREVA COSMETICS" in text and "Fatima Noor" in text and "145.00" in text
app.print_invoice(inv)
inv_file = os.path.join(os.path.dirname(os.path.abspath(main_mod.__file__)),
                        "invoices", "invoice_8.txt")
assert os.path.exists(inv_file), "invoice text file was not created"
with open(inv_file, encoding="utf-8") as f:
    assert "Bill No : 8" in f.read()
os.remove(inv_file)
try:
    os.rmdir(os.path.dirname(inv_file))
except OSError:
    pass
print("PASS invoice print file (invoice_8.txt)")


def find_widgets(widget, kind):
    found = []
    for child in widget.winfo_children():
        if isinstance(child, kind):
            found.append(child)
        found += find_widgets(child, kind)
    return found


# End-to-end POS sale through the real widgets, as a walk-in customer:
# add one bill line, save, the invoice must open by itself and the
# product stock must go down by 1.
main_mod.messagebox.showerror = lambda *a, **k: None
app.navigate("New Sale", app.page_new_sale)
root.update()
combos = find_widgets(app.content, ttk.Combobox)
cust_combo = next(c for c in combos if any("Walk-in" in v for v in c["values"]))
assert cust_combo.current() == 0, "walk-in customer is not the first POS option"
print("PASS POS walk-in option is offered")
prod_combo = next(c for c in combos if any("(AED" in v for v in c["values"]))
prod_combo.current(0)
pos_buttons = {b.cget("text"): b for b in find_widgets(app.content, tk.Button)}
stock_before = app.db.get_product(1)["stock_qty"]
pos_buttons["Add to Bill"].invoke()
root.update()
pos_buttons["Save Sale"].invoke()
root.update()
inv_wins = [w for w in root.winfo_children()
            if isinstance(w, tk.Toplevel) and "Invoice" in w.title()]
assert inv_wins, "invoice did not open automatically after the POS sale"
assert app.db.get_product(1)["stock_qty"] == stock_before - 1, \
    "POS sale did not reduce stock"
print("PASS POS walk-in sale -> invoice opens, stock reduced")
close_toplevels(root)

# Staff page: 3 seeded staff rows, and the Pay Salary dialog opens for
# the selected staff member.
app.navigate("Staff", app.page_staff)
root.update()
staff_tree = find_widgets(app.content, ttk.Treeview)[0]
assert len(staff_tree.get_children()) == 3, \
    f"staff page: {len(staff_tree.get_children())} rows, want 3"
print("PASS staff page (3 seeded staff)")
staff_tree.selection_set(staff_tree.get_children()[0])
staff_buttons = {b.cget("text"): b for b in find_widgets(app.content, tk.Button)}
staff_buttons["Pay Salary"].invoke()
root.update()
pay_wins = [w for w in root.winfo_children()
            if isinstance(w, tk.Toplevel) and "Pay Salary" in w.title()]
assert pay_wins, "Pay Salary dialog did not open"
print("PASS Pay Salary dialog opens")
close_toplevels(root)
staff_buttons["Salary History"].invoke()
root.update()
hist_wins = [w for w in root.winfo_children()
             if isinstance(w, tk.Toplevel) and "Salary History" in w.title()]
assert hist_wins, "Salary History window did not open"
print("PASS Salary History window opens")
close_toplevels(root)

# Purchases page: 3 seeded purchases, Add Purchase dialog opens.
app.navigate("Purchases", app.page_purchases)
root.update()
purch_tree = find_widgets(app.content, ttk.Treeview)[0]
assert len(purch_tree.get_children()) == 3, \
    f"purchases page: {len(purch_tree.get_children())} rows, want 3"
print("PASS purchases page (3 seeded purchases)")
purch_buttons = {b.cget("text"): b for b in find_widgets(app.content, tk.Button)}
purch_buttons["Add Purchase"].invoke()
root.update()
purch_wins = [w for w in root.winfo_children()
              if isinstance(w, tk.Toplevel) and "Add Purchase" in w.title()]
assert purch_wins, "Add Purchase dialog did not open"
print("PASS Add Purchase dialog opens")
close_toplevels(root)

# Expenses page: 5 seeded expenses render in the shared list page.
app.navigate("Expenses", app.page_expenses)
root.update()
exp_tree = find_widgets(app.content, ttk.Treeview)[0]
assert len(exp_tree.get_children()) == 5, \
    f"expenses page: {len(exp_tree.get_children())} rows, want 5"
print("PASS expenses page (5 seeded expenses)")

# Reports page: every report type renders its rows (the POS sale above
# is one more bill today, so Daily = 3 and All = 9 in this test DB).
app.navigate("Reports", app.page_reports)
root.update()
combos = find_widgets(app.content, ttk.Combobox)
report_combo = next(c for c in combos if any("Dues List" in v for v in c["values"]))
show_btn = next(b for b in find_widgets(app.content, tk.Button)
                if b.cget("text") == "Show")
report_tree = find_widgets(app.content, ttk.Treeview)[0]
for report_name, want_rows in [("Daily Sales (Today)", 3), ("All Sales", 9),
                               ("Dues List (Baki)", 3), ("Low Stock Products", 3),
                               ("Profit & Loss", 6)]:
    report_combo.set(report_name)
    show_btn.invoke()
    root.update()
    got_rows = len(report_tree.get_children())
    assert got_rows == want_rows, \
        f"report {report_name}: {got_rows} rows, want {want_rows}"
    print("PASS report renders:", report_name, f"({want_rows} rows)")

print("ALL UI TESTS PASSED")
