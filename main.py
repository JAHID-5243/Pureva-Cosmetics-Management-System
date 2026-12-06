"""
====================================================================
 Pureva Cosmetics - Professional Desktop Application (main.py)
====================================================================
 A complete company management system a real cosmetics shop can
 buy and use every day: Dashboard with sales chart, Products with
 PHOTOS and cost prices, Point of Sale (New Sale), Customers with
 dues (baki), Staff with monthly Salaries, Purchases (stock-in),
 Expenses, Profit & Loss report and CSV backup.

 Start:  python main.py        (or double-click run.bat)

 Flow:
   1. PostgreSQL connection window (settings saved in config.json)
   2. Admin Login   (username: admin,  password: admin123)
   3. Main window   Dashboard | Products | New Sale | Customers |
                    Staff | Purchases | Expenses | Reports | Settings

 Database code is ALL in database.py (class DB) - open that file
 to see the PyCharm <-> PostgreSQL connection.
====================================================================
"""

import csv
import os
import shutil
from datetime import date
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from config import load_config, save_config, BASE_DIR
from database import DB, FriendlyError, LOW_STOCK_LIMIT

APP_TITLE = "Pureva Cosmetics"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

CATEGORIES = ["Skin Care", "Hair Care", "Makeup", "Bath & Body", "Fragrance", "Other"]
STAFF_ROLES = ["Shop Manager", "Sales Assistant", "Cashier", "Helper", "Cleaner", "Other"]
EXPENSE_CATEGORIES = ["Rent", "Electricity", "Transport", "Supplies", "Other"]

# ---------------- Professional colour scheme ----------------
PLUM = "#6d214f"          # deep plum - sidebar / header
ROSE = "#b03060"          # rose - primary buttons / accents
ROSE_DARK = "#96295f"
GOLD = "#c9a86a"          # gold accent
BG = "#fdf3f6"            # rose-pink background
CARD = "#ffffff"          # white cards
TEXT = "#2b1a22"
MUTED = "#8a6577"
GREEN = "#2e7d32"
RED = "#c62828"
AMBER = "#e65100"
FONT = "Segoe UI"


def money_str(value):
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return "0.00"


def resolve_image_path(image_path):
    """Product image_path is stored relative to the project folder."""
    if not image_path:
        return None
    path = image_path if os.path.isabs(image_path) else os.path.join(BASE_DIR, image_path)
    return path if os.path.exists(path) else None


class App:
    def __init__(self, root):
        self.root = root
        self.db = None
        self.cfg = load_config()
        self.admin_name = "Shop Admin"
        self._thumb_cache = {}
        self.root.title(APP_TITLE)
        self.root.configure(bg=BG)
        self.content = None
        self.show_connection()

    # ------------------------------------------------------------ helpers
    def clear_root(self):
        for w in self.root.winfo_children():
            w.destroy()

    def err(self, exc):
        if isinstance(exc, FriendlyError):
            messagebox.showerror("Problem", str(exc))
        else:
            messagebox.showerror("Problem", "Something went wrong.\n\n" + str(exc))

    def label(self, parent, text, size=11, bold=False, color=None, bg=None, **kw):
        return tk.Label(parent, text=text,
                        font=(FONT, size, "bold" if bold else "normal"),
                        fg=color or TEXT, bg=bg if bg is not None else parent.cget("bg"), **kw)

    def entry(self, parent, value="", show=None, width=34):
        e = tk.Entry(parent, font=(FONT, 11), width=width, show=show)
        if value is not None and str(value) != "":
            e.insert(0, str(value))
        return e

    def button(self, parent, text, command, primary=True):
        return tk.Button(parent, text=text, command=command, font=(FONT, 10, "bold"),
                         bg=ROSE if primary else CARD,
                         fg="#ffffff" if primary else TEXT,
                         activebackground=ROSE_DARK, relief="flat",
                         padx=14, pady=6, cursor="hand2")

    def combo(self, parent, options, current=0, width=34, readonly=True):
        c = ttk.Combobox(parent, values=options,
                         state="readonly" if readonly else "normal", width=width)
        if options:
            c.current(max(0, min(current, len(options) - 1)))
        return c

    def thumb(self, image_path, size=110):
        """Load a product photo as a Tk thumbnail (cached).
        If a product has no photo file, draw a simple Pureva bottle."""
        key = (image_path, size)
        if key in self._thumb_cache:
            return self._thumb_cache[key]
        try:
            from PIL import Image, ImageDraw, ImageTk
            path = resolve_image_path(image_path)
            if path:
                img = Image.open(path).convert("RGB")
                img.thumbnail((size, size))
                canvas = Image.new("RGB", (size, size), (253, 231, 240))
                canvas.paste(img, ((size - img.width) // 2, (size - img.height) // 2))
                img = canvas
            else:
                img = Image.new("RGB", (size, size), (253, 231, 240))
                d = ImageDraw.Draw(img)
                d.rounded_rectangle([size * 0.32, size * 0.22, size * 0.68, size * 0.85],
                                    8, fill=(255, 248, 242), outline=(109, 33, 79), width=3)
                d.rectangle([size * 0.40, size * 0.10, size * 0.60, size * 0.22], fill=(201, 168, 106))
                d.text((size // 2, size * 0.45), "PUREVA", fill=(109, 33, 79), anchor="mm")
            photo = ImageTk.PhotoImage(img)
        except Exception:
            photo = None
        self._thumb_cache[key] = photo
        return photo

    def style_tree(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Treeview", rowheight=26, font=(FONT, 10))
        style.configure("Treeview.Heading", font=(FONT, 10, "bold"))

    # ================================================================
    #  1) CONNECTION WINDOW  (PostgreSQL settings)
    # ================================================================
    def show_connection(self):
        self.clear_root()
        self.root.geometry("540x500")
        frame = tk.Frame(self.root, bg=CARD, padx=30, pady=24)
        frame.pack(expand=True, fill="both", padx=24, pady=24)
        self.label(frame, "Pureva Cosmetics", 18, True, PLUM, CARD).pack(pady=(0, 2))
        tk.Frame(frame, bg=GOLD, height=3, width=180).pack(pady=(0, 8))
        self.label(frame, "PostgreSQL Connection", 11, False, MUTED, CARD).pack(pady=(0, 14))

        self.conn_entries = {}
        fields = [
            ("host", "Host", self.cfg["host"], None),
            ("port", "Port", self.cfg["port"], None),
            ("database", "Database", self.cfg["database"], None),
            ("user", "User", self.cfg["user"], None),
            ("password", "PostgreSQL Password", self.cfg["password"], "*"),
        ]
        for key, text, val, show in fields:
            row = tk.Frame(frame, bg=CARD)
            row.pack(fill="x", pady=4)
            self.label(row, text, 10, False, bg=CARD).pack(side="left")
            e = self.entry(row, val, show=show, width=26)
            e.pack(side="right")
            self.conn_entries[key] = e

        show_var = tk.BooleanVar(value=False)

        def toggle_pw():
            self.conn_entries["password"].config(show="" if show_var.get() else "*")

        tk.Checkbutton(frame, text="Show password", variable=show_var, command=toggle_pw,
                       bg=CARD, fg=TEXT, selectcolor=CARD, font=(FONT, 9)).pack(anchor="e", pady=(2, 10))
        self.button(frame, "Connect & Login", self.do_connect).pack(fill="x", pady=4)
        self.label(frame, "Your password is saved in config.json on this PC only.",
                   8, False, MUTED, CARD).pack(pady=(6, 0))

    def do_connect(self):
        cfg = {key: e.get().strip() for key, e in self.conn_entries.items()}
        try:
            cfg["port"] = int(cfg["port"])
        except ValueError:
            messagebox.showerror("Problem", "Port must be a number, example: 5432")
            return
        db = DB(cfg)
        try:
            db.connect()
        except FriendlyError as exc:
            self.err(exc)
            return
        self.db = db
        self.cfg = cfg
        try:
            save_config(cfg)
        except Exception:
            pass
        self.show_admin_login()

    # ================================================================
    #  2) ADMIN LOGIN  (users table, admin / admin123)
    # ================================================================
    def show_admin_login(self):
        self.clear_root()
        self.root.geometry("540x440")
        frame = tk.Frame(self.root, bg=CARD, padx=30, pady=24)
        frame.pack(expand=True, fill="both", padx=24, pady=24)
        self.label(frame, "Admin Login", 17, True, PLUM, CARD).pack(pady=(0, 14))
        self.label(frame, "Username", 10, False, bg=CARD).pack(anchor="w")
        self.login_user = self.entry(frame, ADMIN_USERNAME, width=30)
        self.login_user.pack(fill="x", pady=(0, 10))
        self.label(frame, "Password", 10, False, bg=CARD).pack(anchor="w")
        self.login_pass = self.entry(frame, "", show="*", width=30)
        self.login_pass.pack(fill="x", pady=(0, 6))

        show_var = tk.BooleanVar(value=False)

        def toggle_pw():
            self.login_pass.config(show="" if show_var.get() else "*")

        tk.Checkbutton(frame, text="Show password", variable=show_var, command=toggle_pw,
                       bg=CARD, fg=TEXT, selectcolor=CARD, font=(FONT, 9)).pack(anchor="w", pady=(0, 12))
        self.button(frame, "Login", self.do_admin_login).pack(fill="x")
        self.login_pass.bind("<Return>", lambda _e: self.do_admin_login())

    def do_admin_login(self):
        user = self.login_user.get().strip()
        pw = self.login_pass.get()
        ok = False
        try:
            ok = self.db.verify_user(user, pw)
        except FriendlyError:
            ok = False
        if not ok and user == ADMIN_USERNAME and pw == ADMIN_PASSWORD:
            ok = True  # fallback if the users table is empty
        if ok:
            self.admin_name = "Shop Admin (" + user + ")"
            self.show_main()
        else:
            messagebox.showerror("Login Failed", "Wrong username or password.\nHint: admin / admin123")

    # ================================================================
    #  3) MAIN WINDOW  - header bar + polished sidebar + content
    # ================================================================
    def show_main(self):
        self.clear_root()
        self.root.geometry("1280x800")
        self.root.configure(bg=BG)

        # ---- Top header bar ----
        header = tk.Frame(self.root, bg=PLUM, height=56)
        header.pack(side="top", fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="  Pureva Cosmetics", font=(FONT, 16, "bold"),
                 fg="#ffffff", bg=PLUM).pack(side="left", pady=10)
        tk.Label(header, text="Professional Shop Management",
                 font=(FONT, 9), fg=GOLD, bg=PLUM).pack(side="left", padx=10, pady=(18, 0))
        tk.Label(header, text=self.admin_name + "   |   " + date.today().strftime("%A, %d %B %Y") + "  ",
                 font=(FONT, 10), fg="#ffffff", bg=PLUM).pack(side="right", pady=14)

        body = tk.Frame(self.root, bg=BG)
        body.pack(side="top", fill="both", expand=True)

        # ---- Sidebar navigation ----
        sidebar = tk.Frame(body, bg=PLUM, width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="MENU", font=(FONT, 9, "bold"), fg=GOLD, bg=PLUM).pack(
            anchor="w", padx=18, pady=(16, 6))
        self.nav_buttons = {}
        pages = [
            ("Dashboard", self.page_dashboard),
            ("Products", self.page_products),
            ("New Sale", self.page_new_sale),
            ("Customers", self.page_customers),
            ("Staff", self.page_staff),
            ("Purchases", self.page_purchases),
            ("Expenses", self.page_expenses),
            ("Reports", self.page_reports),
            ("Settings", self.page_settings),
        ]
        for name, fn in pages:
            b = tk.Button(sidebar, text="   " + name, anchor="w", font=(FONT, 11),
                          fg="#ffffff", bg=PLUM, activebackground=ROSE_DARK,
                          activeforeground="#ffffff", relief="flat", pady=9, cursor="hand2",
                          command=lambda f=fn, n=name: self.navigate(n, f))
            b.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[name] = b
        tk.Label(sidebar, text="Login: admin / admin123", font=(FONT, 8),
                 fg="#d9a7bd", bg=PLUM).pack(side="bottom", pady=12)

        self.content = tk.Frame(body, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)
        self.navigate("Dashboard", self.page_dashboard)

    def navigate(self, name, fn):
        for n, b in self.nav_buttons.items():
            b.config(bg=ROSE if n == name else PLUM,
                     font=(FONT, 11, "bold" if n == name else "normal"))
        # Drop any global mouse-wheel handler left by the outgoing page
        # BEFORE its widgets are destroyed, so no stale handler can fire
        # against a dead widget (the incoming page re-registers its own).
        try:
            self.root.unbind_all("<MouseWheel>")
        except tk.TclError:
            pass
        for w in self.content.winfo_children():
            w.destroy()
        try:
            fn(self.content)
        except FriendlyError as exc:
            self.err(exc)
        except Exception as exc:  # never crash on a page
            self.err(exc)

    def page_title(self, parent, text):
        self.label(parent, text, 16, True, PLUM).pack(anchor="w", padx=18, pady=(14, 8))

    # ================================================================
    #  DASHBOARD - KPI cards, 7-day sales chart, alerts, recent sales
    # ================================================================
    def page_dashboard(self, parent):
        self.page_title(parent, "Dashboard")
        c = self.db.counts()

        # ---- 5 KPI cards ----
        net = c["net_profit_month"]
        kpis = [
            ("Today's Sales", "AED " + money_str(c["sales_today_total"]),
             f"{c['sales_today_count']} bills today", ROSE),
            ("Total Products", str(c["products"]), "in the shop catalogue", PLUM),
            ("Total Customers", str(c["customers"]), "registered customers", GREEN),
            ("Total Dues (Baki)", "AED " + money_str(c["total_dues"]),
             "still to collect", AMBER),
            ("Net Profit (This Month)", "AED " + money_str(net),
             "after salary + expenses", GREEN if net >= 0 else RED),
        ]
        grid = tk.Frame(parent, bg=BG)
        grid.pack(fill="x", padx=18)
        for i, (title, value, sub, color) in enumerate(kpis):
            card = tk.Frame(grid, bg=CARD, highlightbackground=color, highlightthickness=2,
                            padx=16, pady=12)
            card.grid(row=0, column=i, padx=6, pady=4, sticky="nsew")
            grid.columnconfigure(i, weight=1)
            tk.Label(card, text=title, font=(FONT, 10, "bold"), fg=MUTED, bg=CARD).pack(anchor="w")
            tk.Label(card, text=value, font=(FONT, 22, "bold"), fg=color, bg=CARD).pack(anchor="w")
            tk.Label(card, text=sub, font=(FONT, 9), fg=MUTED, bg=CARD).pack(anchor="w")

        # ---- Middle row: chart (left) + low stock alerts (right) ----
        mid = tk.Frame(parent, bg=BG)
        mid.pack(fill="x", padx=18, pady=6)

        chart_box = tk.Frame(mid, bg=CARD, highlightbackground=GOLD, highlightthickness=1,
                             padx=12, pady=10)
        chart_box.pack(side="left", fill="both", expand=True, padx=(0, 6))
        self.label(chart_box, "Sales - Last 7 Days (AED)", 12, True, PLUM, CARD).pack(anchor="w")
        self._draw_sales_chart(chart_box, self.db.sales_last_7_days())

        alert_box = tk.Frame(mid, bg="#fff4e5", highlightbackground=AMBER, highlightthickness=2,
                             padx=12, pady=10, width=330)
        alert_box.pack(side="left", fill="y", padx=(6, 0))
        alert_box.pack_propagate(False)
        self.label(alert_box, "⚠  Low Stock Alert", 12, True, RED, "#fff4e5").pack(anchor="w")
        low = self.db.low_stock_products()
        if not low:
            self.label(alert_box, "All products have enough stock.", 10, False, MUTED,
                       "#fff4e5").pack(anchor="w", pady=6)
        for r in low[:6]:
            row = tk.Frame(alert_box, bg="#fff4e5")
            row.pack(fill="x", pady=3)
            photo = self.thumb(r[6], 34)
            if photo:
                tk.Label(row, image=photo, bg="#fff4e5").pack(side="left", padx=(0, 6))
            self.label(row, f"{r[1]}", 10, True, bg="#fff4e5").pack(side="left")
            tk.Label(row, text=f"  only {r[4]} left", font=(FONT, 10, "bold"),
                     fg=RED, bg="#fff4e5").pack(side="left")

        # ---- Bottom row: recent sales (left) + top products (right) ----
        bottom = tk.Frame(parent, bg=BG)
        bottom.pack(fill="both", expand=True, padx=18, pady=(0, 12))

        sales_box = tk.Frame(bottom, bg=CARD, padx=12, pady=10)
        sales_box.pack(side="left", fill="both", expand=True, padx=(0, 6))
        self.label(sales_box, "Recent Sales", 12, True, PLUM, CARD).pack(anchor="w")
        self.style_tree()
        tree = ttk.Treeview(sales_box, columns=["Bill", "Customer", "Time", "Total", "Paid", "Due"],
                            show="headings", height=7)
        for col, w in zip(["Bill", "Customer", "Time", "Total", "Paid", "Due"],
                          [55, 130, 115, 80, 80, 80]):
            tree.heading(col, text=col, anchor="center")
            tree.column(col, width=w, anchor="center")
        tree.pack(fill="both", expand=True, pady=6)
        for r in self.db.recent_sales(8):
            tree.insert("", "end", values=(r[0], r[1], r[2], money_str(r[3]),
                                           money_str(r[4]), money_str(r[5])))

        top_box = tk.Frame(bottom, bg=CARD, highlightbackground=GOLD, highlightthickness=1,
                           padx=12, pady=10, width=300)
        top_box.pack(side="left", fill="y", padx=(6, 0))
        top_box.pack_propagate(False)
        self.label(top_box, "★ Top Selling Products", 12, True, PLUM, CARD).pack(anchor="w")
        for i, (name, qty, amount) in enumerate(self.db.top_products(5), start=1):
            self.label(top_box, f"{i}.  {name}", 10, True, bg=CARD).pack(anchor="w", pady=(5, 0))
            self.label(top_box, f"     sold {qty} pcs  •  AED {money_str(amount)}",
                       9, False, MUTED, CARD).pack(anchor="w")

    def _draw_sales_chart(self, parent, data):
        """Bar chart of the last 7 days of sales, drawn on a Tk Canvas."""
        canvas = tk.Canvas(parent, width=560, height=185, bg=CARD, highlightthickness=0)
        canvas.pack(fill="x", pady=4)
        max_val = max([v for _d, v in data] + [1.0])
        left, base_y, top_y, chart_w = 46, 152, 16, 490
        bar_w = chart_w // 7 - 18
        # axis
        canvas.create_line(left, top_y, left, base_y, fill=MUTED)
        canvas.create_line(left, base_y, left + chart_w, base_y, fill=MUTED)
        canvas.create_text(left - 6, top_y + 4, text=money_str(max_val), anchor="e",
                           font=(FONT, 8), fill=MUTED)
        for i, (day, value) in enumerate(data):
            x = left + 14 + i * (chart_w // 7)
            h = (base_y - top_y) * (value / max_val)
            canvas.create_rectangle(x, base_y - h, x + bar_w, base_y,
                                    fill=ROSE if i == 6 else PLUM, outline="")
            canvas.create_text(x + bar_w // 2, base_y - h - 9, text=money_str(value),
                               font=(FONT, 8, "bold"), fill=TEXT)
            canvas.create_text(x + bar_w // 2, base_y + 12, text=day[5:],  # MM-DD
                               font=(FONT, 8), fill=MUTED)
        canvas.create_text(left + chart_w // 2, base_y + 25,
                           text="Today is the rose-coloured bar on the right",
                           font=(FONT, 8), fill=MUTED)

    # ================================================================
    #  PRODUCTS - PHOTO CARD GRID (photo, name, brand, price, stock)
    # ================================================================
    def page_products(self, parent):
        self.page_title(parent, "Products  -  Photo Catalogue")
        self.selected_product_id = None
        self._card_frames = {}

        top = tk.Frame(parent, bg=BG)
        top.pack(fill="x", padx=18)
        self.label(top, "Search:", 10).pack(side="left")
        search_e = tk.Entry(top, font=(FONT, 11), width=26)
        search_e.pack(side="left", padx=6)
        self.label(top, "Category:", 10).pack(side="left", padx=(8, 0))
        try:
            cats = ["All Categories"] + self.db.list_categories()
        except FriendlyError:
            cats = ["All Categories"] + CATEGORIES
        cat_c = self.combo(top, cats, 0, width=18)
        cat_c.pack(side="left", padx=6)

        # scrollable grid area
        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(fill="both", expand=True, padx=18, pady=10)
        canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(wrap, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        grid = tk.Frame(canvas, bg=BG)
        canvas.create_window((0, 0), window=grid, anchor="nw")
        grid.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))

        def _on_mousewheel(event):
            # bind_all outlives this page: navigate() destroys the canvas
            # when the user opens another page, so a wheel event can still
            # arrive for a canvas that no longer exists. Guarded like this
            # it is a silent no-op instead of a TclError traceback.
            try:
                if canvas.winfo_exists():
                    canvas.yview_scroll(int(-event.delta / 120), "units")
            except tk.TclError:
                pass

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        count_label = self.label(parent, "", 10, True, PLUM)
        count_label.pack(anchor="w", padx=18)

        def refresh():
            for w in grid.winfo_children():
                w.destroy()
            self._card_frames = {}
            self.selected_product_id = None
            try:
                rows = self.db.list_products(search_e.get().strip(), cat_c.get())
            except FriendlyError as exc:
                self.err(exc)
                return
            for idx, r in enumerate(rows):
                self._product_card(grid, r, idx, refresh)
            count_label.config(text=f"Total Products Found: {len(rows)}   "
                                    "(click a card to select it, double-click to edit)")

        def selected_product():
            if self.selected_product_id is None:
                messagebox.showwarning("Select", "Please click a product card first.")
                return None
            return self.db.get_product(self.selected_product_id)

        def do_edit():
            prod = selected_product()
            if prod:
                self.product_form(refresh, prod)

        def do_delete():
            prod = selected_product()
            if not prod:
                return
            if not messagebox.askyesno("Confirm Delete",
                                       f"Delete '{prod['product_name']}'?"):
                return
            try:
                self.db.delete_product(prod["product_id"])
                refresh()
            except FriendlyError as exc:
                self.err(exc)

        btns = tk.Frame(parent, bg=BG)
        btns.pack(fill="x", padx=18, pady=(0, 12))
        self.button(top, "Search", refresh).pack(side="left", padx=2)
        self.button(top, "Refresh", lambda: (search_e.delete(0, "end"), refresh()),
                    primary=False).pack(side="left", padx=2)
        self.button(btns, "＋ Add Product", lambda: self.product_form(refresh)).pack(side="left", padx=2)
        self.button(btns, "Edit Selected", do_edit).pack(side="left", padx=2)
        self.button(btns, "Delete Selected", do_delete, primary=False).pack(side="left", padx=2)
        cat_c.bind("<<ComboboxSelected>>", lambda _e: refresh())
        refresh()

    def _product_card(self, grid, r, idx, refresh):
        """One photo card. r = (id, name, category, price, cost, stock, brand, image_path)"""
        pid, name, category, price, _cost, stock, brand, image_path = r
        card = tk.Frame(grid, bg=CARD, highlightbackground="#e3c3d2", highlightthickness=2,
                        padx=10, pady=8, width=200)
        card.grid(row=idx // 4, column=idx % 4, padx=7, pady=7, sticky="n")
        self._card_frames[pid] = card

        photo = self.thumb(image_path, 110)
        img_label = tk.Label(card, bg=CARD, image=photo) if photo else tk.Label(card, bg=CARD)
        img_label.pack()
        tk.Label(card, text=name, font=(FONT, 10, "bold"), fg=TEXT, bg=CARD,
                 wraplength=175, justify="center").pack(pady=(6, 0))
        tk.Label(card, text=brand or "-", font=(FONT, 9), fg=GOLD, bg=CARD).pack()
        tk.Label(card, text=category, font=(FONT, 9), fg=MUTED, bg=CARD).pack()
        tk.Label(card, text="AED " + money_str(price), font=(FONT, 13, "bold"),
                 fg=ROSE, bg=CARD).pack(pady=2)
        badge_color = GREEN if stock > LOW_STOCK_LIMIT else RED
        tk.Label(card, text=f"Stock: {stock}" + ("  • LOW!" if stock <= LOW_STOCK_LIMIT else ""),
                 font=(FONT, 9, "bold"), fg="#ffffff", bg=badge_color, padx=8, pady=2).pack()

        def select(_e=None, pid=pid):
            self.selected_product_id = pid
            for p, f in self._card_frames.items():
                f.config(highlightbackground=ROSE if p == pid else "#e3c3d2",
                         highlightthickness=3 if p == pid else 2)

        def edit(_e=None, pid=pid):
            select()
            prod = self.db.get_product(pid)
            if prod:
                self.product_form(refresh, prod)

        for w in [card] + list(card.winfo_children()):
            w.bind("<Button-1>", select)
            w.bind("<Double-Button-1>", edit)

    # ------------------------------------------------ product add/edit form
    def form_window(self, title, height):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry(f"430x{height}")
        win.configure(bg=CARD)
        return win

    def form_label(self, win, text, first=False):
        self.label(win, text, 10, False, bg=CARD).pack(anchor="w", padx=16, pady=((10 if first else 6), 0))

    def _float_or_error(self, text, field_name, allow_empty=None):
        text = (text or "").strip()
        if not text:
            if allow_empty is not None:
                return allow_empty
            messagebox.showerror("Problem", f"{field_name} cannot be empty.")
            raise ValueError(field_name)
        try:
            return float(text)
        except ValueError:
            messagebox.showerror("Problem", f"{field_name} must be a number.")
            raise ValueError(field_name)

    def _int_or_error(self, text, field_name, default=None):
        text = (text or "").strip()
        if not text:
            if default is not None:
                return default
            messagebox.showerror("Problem", f"{field_name} cannot be empty.")
            raise ValueError(field_name)
        try:
            return int(text)
        except ValueError:
            messagebox.showerror("Problem", f"{field_name} must be a whole number.")
            raise ValueError(field_name)

    def _date_or_error(self, text, field_name):
        """Validate a date typed as YYYY-MM-DD. Empty -> None (the DB
        then uses today's date). Shows a message and raises ValueError."""
        text = (text or "").strip()
        if not text:
            return None
        try:
            from datetime import datetime
            datetime.strptime(text, "%Y-%m-%d")
            return text
        except ValueError:
            messagebox.showerror("Problem",
                                 f"{field_name} must be a date like 2026-12-05.")
            raise ValueError(field_name)

    def product_form(self, parent_refresh, product=None):
        """Add / Edit product - WITH photo chooser.
        product: dict from DB.get_product() when editing, else None."""
        editing = product is not None
        win = self.form_window(("Edit" if editing else "Add") + " Product", 640)
        state = {"image_path": product["image_path"] if editing else ""}

        self.form_label(win, "Product Name", first=True)
        name_e = self.entry(win, product["product_name"] if editing else "", width=36)
        name_e.pack(padx=16, fill="x")
        self.form_label(win, "Brand")
        brand_e = self.entry(win, product["brand"] if editing else "Pureva", width=36)
        brand_e.pack(padx=16, fill="x")
        self.form_label(win, "Category")
        cat_cur = CATEGORIES.index(product["category"]) if editing and product["category"] in CATEGORIES else 0
        cat_c = self.combo(win, CATEGORIES, cat_cur, width=35, readonly=False)
        cat_c.pack(padx=16, fill="x")
        if editing and product["category"] and product["category"] not in CATEGORIES:
            cat_c.set(product["category"])
        self.form_label(win, "Selling Price (AED)")
        price_e = self.entry(win, money_str(product["price"]) if editing else "", width=36)
        price_e.pack(padx=16, fill="x")
        self.form_label(win, "Cost Price (AED) - can be empty")
        cost_e = self.entry(win, "" if not editing or product["cost_price"] is None
                             else money_str(product["cost_price"]), width=36)
        cost_e.pack(padx=16, fill="x")
        self.form_label(win, "Stock Quantity")
        stock_e = self.entry(win, product["stock_qty"] if editing else "0", width=36)
        stock_e.pack(padx=16, fill="x")

        # ---- Photo chooser ----
        self.form_label(win, "Product Photo")
        photo_row = tk.Frame(win, bg=CARD)
        photo_row.pack(fill="x", padx=16)
        preview = tk.Label(photo_row, bg=CARD)
        preview.pack(side="left", padx=(0, 10))
        path_label = self.label(photo_row, state["image_path"] or "No photo chosen yet",
                                9, False, MUTED, CARD, wraplength=200, justify="left")
        path_label.pack(side="left")

        def show_preview():
            photo = self.thumb(state["image_path"], 70)
            if photo:
                preview.config(image=photo)
            path_label.config(text=state["image_path"] or "No photo chosen yet")

        def choose_photo():
            chosen = filedialog.askopenfilename(
                title="Choose product photo",
                filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp"), ("All files", "*.*")],
            )
            if not chosen:
                return
            try:
                dest_dir = os.path.join(BASE_DIR, "images", "products")
                os.makedirs(dest_dir, exist_ok=True)
                dest = os.path.join(dest_dir, os.path.basename(chosen))
                if os.path.abspath(chosen) != os.path.abspath(dest):
                    shutil.copyfile(chosen, dest)
                state["image_path"] = "images/products/" + os.path.basename(chosen)
                self._thumb_cache.pop((state["image_path"], 70), None)
                self._thumb_cache.pop((state["image_path"], 110), None)
                show_preview()
            except Exception as exc:
                self.err(exc)

        self.button(photo_row, "Choose Photo", choose_photo, primary=False).pack(side="right")
        show_preview()

        def save():
            name = name_e.get().strip()
            if not name:
                messagebox.showerror("Problem", "Product Name cannot be empty.")
                return
            try:
                price = self._float_or_error(price_e.get(), "Selling Price")
                cost = self._float_or_error(cost_e.get(), "Cost Price") if cost_e.get().strip() else None
                stock = self._int_or_error(stock_e.get(), "Stock Quantity", default=0)
                if price < 0:
                    messagebox.showerror("Problem", "Selling Price cannot be less than 0.")
                    return
                if stock < 0:
                    messagebox.showerror("Problem", "Stock Quantity cannot be less than 0.")
                    return
            except ValueError:
                return
            try:
                args = (name, cat_c.get().strip(), price, cost, stock,
                        brand_e.get().strip(), state["image_path"])
                if editing:
                    self.db.update_product(product["product_id"], *args)
                else:
                    self.db.add_product(*args)
            except FriendlyError as exc:
                self.err(exc)
                return
            win.destroy()
            parent_refresh()

        self.button(win, "Save Product", save).pack(pady=16)

    # ================================================================
    #  CUSTOMERS (table page) + payments
    # ================================================================
    def list_page(self, parent, title, columns, widths, loader, add_fn, edit_fn,
                  delete_fn, noun, extra_buttons=None):
        """Search + Treeview + Add/Edit/Delete page (Customers page uses this)."""
        self.page_title(parent, title)
        top = tk.Frame(parent, bg=BG)
        top.pack(fill="x", padx=18)
        self.label(top, "Search:", 10).pack(side="left")
        search_entry = tk.Entry(top, font=(FONT, 11), width=30)
        search_entry.pack(side="left", padx=6)
        self.style_tree()
        tree = ttk.Treeview(parent, columns=columns, show="headings")
        for col, w in zip(columns, widths):
            tree.heading(col, text=col, anchor="center")
            tree.column(col, width=w, anchor="center")
        tree.pack(fill="both", expand=True, padx=18, pady=10)
        total_label = self.label(parent, "", 10, True, PLUM)
        total_label.pack(anchor="w", padx=18)

        def refresh():
            try:
                rows = loader(search_entry.get().strip())
            except FriendlyError as exc:
                self.err(exc)
                return
            for item in tree.get_children():
                tree.delete(item)
            for row in rows:
                tree.insert("", "end", values=[("" if v is None else v) for v in row])
            total_label.config(text=f"Total {noun} Found: {len(rows)}")

        def selected():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Select", "Please select a record first.")
                return None
            return tree.item(sel[0], "values")

        btns = tk.Frame(parent, bg=BG)
        btns.pack(fill="x", padx=18, pady=10)
        self.button(top, "Search", refresh).pack(side="left", padx=2)
        self.button(top, "Refresh", lambda: (search_entry.delete(0, "end"), refresh()),
                    primary=False).pack(side="left", padx=2)
        if add_fn:
            self.button(btns, "Add", lambda: add_fn(refresh)).pack(side="left", padx=2)
        if edit_fn:
            self.button(btns, "Edit Selected",
                        lambda: (selected() and edit_fn(selected(), refresh))).pack(side="left", padx=2)

        def do_delete():
            values = selected()
            if not values:
                return
            if not messagebox.askyesno("Confirm Delete", "Delete the selected record?"):
                return
            try:
                delete_fn(values)
                refresh()
            except FriendlyError as exc:
                self.err(exc)

        if delete_fn:
            self.button(btns, "Delete Selected", do_delete).pack(side="left", padx=2)
        for text, fn in (extra_buttons or []):
            self.button(btns, text, lambda f=fn: (selected() and f(selected(), refresh)),
                        primary=False).pack(side="left", padx=2)
        refresh()
        return tree

    def page_customers(self, parent):
        self.list_page(
            parent, "Customers",
            ["ID", "Customer Name", "Phone", "Address", "Joined", "Due (AED)"],
            [50, 200, 120, 240, 100, 100],
            loader=lambda s: [(r[0], r[1], r[2], r[3], r[4], money_str(r[5]))
                              for r in self.db.list_customers(s)],
            add_fn=lambda refresh: self.customer_form(refresh),
            edit_fn=lambda values, refresh: self.customer_form(refresh, values),
            delete_fn=lambda values: self.db.delete_customer(int(values[0])),
            noun="Customers",
            extra_buttons=[("Add Payment", self.payment_form)],
        )

    def customer_form(self, parent_refresh, values=None):
        editing = values is not None
        win = self.form_window(("Edit" if editing else "Add") + " Customer", 330)
        self.form_label(win, "Customer Name", first=True)
        name_e = self.entry(win, values[1] if editing else "", width=36)
        name_e.pack(padx=16, fill="x")
        self.form_label(win, "Phone")
        phone_e = self.entry(win, values[2] if editing else "", width=36)
        phone_e.pack(padx=16, fill="x")
        self.form_label(win, "Address")
        addr_e = self.entry(win, values[3] if editing else "", width=36)
        addr_e.pack(padx=16, fill="x")

        def save():
            name = name_e.get().strip()
            if not name:
                messagebox.showerror("Problem", "Customer Name cannot be empty.")
                return
            try:
                args = (name, phone_e.get().strip(), addr_e.get().strip())
                if editing:
                    self.db.update_customer(int(values[0]), *args)
                else:
                    self.db.add_customer(*args)
            except FriendlyError as exc:
                self.err(exc)
                return
            win.destroy()
            parent_refresh()

        self.button(win, "Save", save).pack(pady=16)

    def payment_form(self, values, refresh):
        customer_id = int(values[0])
        due = float(values[5]) if values[5] else 0.0
        win = self.form_window("Add Payment", 320)
        self.form_label(win, f"Customer: {values[1]}", first=True)
        self.form_label(win, f"Due now: AED {money_str(due)}")
        self.form_label(win, "Payment Amount (AED)")
        amount_e = self.entry(win, money_str(due) if due > 0 else "", width=36)
        amount_e.pack(padx=16, fill="x")
        self.form_label(win, "Note - can be empty")
        note_e = self.entry(win, "", width=36)
        note_e.pack(padx=16, fill="x")

        def save():
            try:
                amount = self._float_or_error(amount_e.get(), "Payment Amount")
                if amount <= 0:
                    messagebox.showerror("Problem", "Payment Amount must be more than 0.")
                    return
            except ValueError:
                return
            try:
                self.db.add_payment(customer_id, amount, note_e.get().strip())
            except FriendlyError as exc:
                self.err(exc)
                return
            win.destroy()
            refresh()
            messagebox.showinfo("Saved", "Payment saved. The dues are updated.")

        self.button(win, "Save Payment", save).pack(pady=16)

    # ================================================================
    #  STAFF + SALARY - team list, pay salary, salary history
    # ================================================================
    def page_staff(self, parent):
        self.page_title(parent, "Staff  -  Team & Salaries")
        top = tk.Frame(parent, bg=BG)
        top.pack(fill="x", padx=18)
        self.label(top, "Search:", 10).pack(side="left")
        search_entry = tk.Entry(top, font=(FONT, 11), width=30)
        search_entry.pack(side="left", padx=6)
        self.style_tree()
        cols = ["ID", "Name", "Designation", "Phone", "Monthly Salary",
                "Joined", "Status", "Salary This Month"]
        tree = ttk.Treeview(parent, columns=cols, show="headings")
        for col, w in zip(cols, [45, 165, 135, 110, 120, 95, 85, 200]):
            tree.heading(col, text=col, anchor="center")
            tree.column(col, width=w, anchor="center")
        tree.pack(fill="both", expand=True, padx=18, pady=10)
        total_label = self.label(parent, "", 10, True, PLUM)
        total_label.pack(anchor="w", padx=18)

        def refresh():
            try:
                rows = self.db.list_staff(search_entry.get().strip())
            except FriendlyError as exc:
                self.err(exc)
                return
            for item in tree.get_children():
                tree.delete(item)
            for r in rows:
                month_txt = (f"Paid AED {money_str(r[8])}" if r[8] > 0
                             else "Not paid yet")
                tree.insert("", "end", values=(
                    r[0], r[1], r[2], r[3], money_str(r[5]), r[6],
                    "Active" if r[7] else "Inactive", month_txt))
            active = [r for r in rows if r[7]]
            total_label.config(
                text=f"Total Staff Found: {len(rows)}   |   "
                     f"Active: {len(active)}   |   Monthly salary bill: "
                     f"AED {money_str(sum(r[5] for r in active))}")

        def selected():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Select", "Please select a staff member first.")
                return None
            return tree.item(sel[0], "values")

        def toggle_active():
            values = selected()
            if not values:
                return
            staff = self.db.get_staff(int(values[0]))
            if not staff:
                return
            try:
                self.db.set_staff_active(staff["staff_id"], not staff["is_active"])
            except FriendlyError as exc:
                self.err(exc)
                return
            refresh()

        btns = tk.Frame(parent, bg=BG)
        btns.pack(fill="x", padx=18, pady=10)
        self.button(top, "Search", refresh).pack(side="left", padx=2)
        self.button(top, "Refresh", lambda: (search_entry.delete(0, "end"), refresh()),
                    primary=False).pack(side="left", padx=2)
        self.button(btns, "Add Staff", lambda: self.staff_form(refresh)).pack(side="left", padx=2)
        self.button(btns, "Edit Selected",
                    lambda: (selected() and self.staff_form(refresh, selected()))).pack(side="left", padx=2)
        self.button(btns, "Deactivate / Activate", toggle_active,
                    primary=False).pack(side="left", padx=2)
        self.button(btns, "Pay Salary",
                    lambda: (selected() and self.pay_salary_form(selected(), refresh))).pack(side="left", padx=2)
        self.button(btns, "Salary History",
                    lambda: (selected() and self.salary_history_window(selected())),
                    primary=False).pack(side="left", padx=2)
        refresh()

    def staff_form(self, parent_refresh, values=None):
        editing = values is not None
        staff = self.db.get_staff(int(values[0])) if editing else None
        win = self.form_window(("Edit" if editing else "Add") + " Staff", 520)
        self.form_label(win, "Staff Name", first=True)
        name_e = self.entry(win, staff["staff_name"] if editing else "", width=36)
        name_e.pack(padx=16, fill="x")
        self.form_label(win, "Designation (job)")
        role_cur = STAFF_ROLES.index(staff["designation"]) \
            if editing and staff["designation"] in STAFF_ROLES else 0
        role_c = self.combo(win, STAFF_ROLES, role_cur, width=35, readonly=False)
        role_c.pack(padx=16, fill="x")
        if editing and staff["designation"]:
            role_c.set(staff["designation"])
        self.form_label(win, "Phone")
        phone_e = self.entry(win, staff["phone"] if editing else "", width=36)
        phone_e.pack(padx=16, fill="x")
        self.form_label(win, "Address")
        addr_e = self.entry(win, staff["address"] if editing else "", width=36)
        addr_e.pack(padx=16, fill="x")
        self.form_label(win, "Monthly Salary (AED)")
        sal_e = self.entry(win, money_str(staff["monthly_salary"]) if editing else "",
                           width=36)
        sal_e.pack(padx=16, fill="x")
        self.form_label(win, "Joining Date (YYYY-MM-DD) - empty = today")
        join_e = self.entry(win, staff["joining_date"] if editing else "", width=36)
        join_e.pack(padx=16, fill="x")

        def save():
            name = name_e.get().strip()
            if not name:
                messagebox.showerror("Problem", "Staff Name cannot be empty.")
                return
            try:
                salary = self._float_or_error(sal_e.get(), "Monthly Salary")
                if salary < 0:
                    messagebox.showerror("Problem", "Monthly Salary cannot be less than 0.")
                    return
                joined = self._date_or_error(join_e.get(), "Joining Date")
            except ValueError:
                return
            try:
                args = (name, role_c.get().strip(), phone_e.get().strip(),
                        addr_e.get().strip(), salary, joined)
                if editing:
                    self.db.update_staff(staff["staff_id"], *args)
                else:
                    self.db.add_staff(*args)
            except FriendlyError as exc:
                self.err(exc)
                return
            win.destroy()
            parent_refresh()

        self.button(win, "Save Staff", save).pack(pady=16)

    def pay_salary_form(self, values, refresh):
        staff = self.db.get_staff(int(values[0]))
        if not staff:
            return
        month = date.today().strftime("%Y-%m")
        already = self.db.salary_paid_in_month(staff["staff_id"], month)
        win = self.form_window("Pay Salary", 400)
        self.form_label(win, f"Staff: {staff['staff_name']} ({staff['designation']})",
                        first=True)
        self.form_label(win, f"Monthly salary: AED {money_str(staff['monthly_salary'])}"
                             f"   |   Already paid for {month}: AED {money_str(already)}")
        self.form_label(win, "Salary Month (YYYY-MM)")
        month_e = self.entry(win, month, width=36)
        month_e.pack(padx=16, fill="x")
        self.form_label(win, "Amount (AED)")
        amount_e = self.entry(win, money_str(staff["monthly_salary"]), width=36)
        amount_e.pack(padx=16, fill="x")
        self.form_label(win, "Note - can be empty")
        note_e = self.entry(win, "", width=36)
        note_e.pack(padx=16, fill="x")

        def save():
            try:
                amount = self._float_or_error(amount_e.get(), "Amount")
                if amount <= 0:
                    messagebox.showerror("Problem", "Amount must be more than 0.")
                    return
            except ValueError:
                return
            try:
                self.db.pay_salary(staff["staff_id"], month_e.get().strip(),
                                   amount, note=note_e.get().strip())
            except FriendlyError as exc:
                self.err(exc)
                return
            win.destroy()
            refresh()
            messagebox.showinfo("Saved", "Salary payment saved.")

        self.button(win, "Save Salary Payment", save).pack(pady=16)

    def salary_history_window(self, values):
        staff = self.db.get_staff(int(values[0]))
        if not staff:
            return
        win = tk.Toplevel(self.root)
        win.title(f"Salary History - {staff['staff_name']}")
        win.geometry("560x430")
        win.configure(bg=CARD)
        self.label(win, f"Salary History - {staff['staff_name']}", 13, True, PLUM,
                   CARD).pack(anchor="w", padx=16, pady=(14, 4))
        self.label(win, f"Monthly salary: AED {money_str(staff['monthly_salary'])}",
                   10, False, MUTED, CARD).pack(anchor="w", padx=16)
        self.style_tree()
        tree = ttk.Treeview(win, columns=["Month", "Amount (AED)", "Paid Date", "Note"],
                            show="headings")
        for col, w in zip(["Month", "Amount (AED)", "Paid Date", "Note"],
                          [100, 120, 110, 190]):
            tree.heading(col, text=col, anchor="center")
            tree.column(col, width=w, anchor="center")
        tree.pack(fill="both", expand=True, padx=16, pady=10)
        try:
            rows = self.db.salary_history(staff["staff_id"])
        except FriendlyError as exc:
            self.err(exc)
            rows = []
        for r in rows:
            tree.insert("", "end", values=(r[1], money_str(r[2]), r[3], r[4]))
        self.label(win, f"Total paid so far: AED {money_str(sum(r[2] for r in rows))}",
                   11, True, PLUM, CARD).pack(anchor="w", padx=16, pady=(0, 12))

    # ================================================================
    #  PURCHASES - stock-in from suppliers
    # ================================================================
    def page_purchases(self, parent):
        self.page_title(parent, "Purchases  -  Stock In (buying from suppliers)")
        top = tk.Frame(parent, bg=BG)
        top.pack(fill="x", padx=18)
        self.label(top, "Search:", 10).pack(side="left")
        search_entry = tk.Entry(top, font=(FONT, 11), width=30)
        search_entry.pack(side="left", padx=6)
        self.style_tree()
        cols = ["ID", "Product", "Qty", "Cost Price", "Total Cost", "Supplier", "Date"]
        tree = ttk.Treeview(parent, columns=cols, show="headings")
        for col, w in zip(cols, [50, 230, 60, 100, 110, 200, 100]):
            tree.heading(col, text=col, anchor="center")
            tree.column(col, width=w, anchor="center")
        tree.pack(fill="both", expand=True, padx=18, pady=10)
        total_label = self.label(parent, "", 10, True, PLUM)
        total_label.pack(anchor="w", padx=18)

        def refresh():
            try:
                rows = self.db.list_purchases(search_entry.get().strip())
            except FriendlyError as exc:
                self.err(exc)
                return
            for item in tree.get_children():
                tree.delete(item)
            for r in rows:
                tree.insert("", "end", values=(r[0], r[1], r[2], money_str(r[3]),
                                               money_str(r[4]), r[5], r[6]))
            total_label.config(
                text=f"Total Purchases Found: {len(rows)}   |   "
                     f"Total buying cost: AED {money_str(sum(r[4] for r in rows))}")

        btns = tk.Frame(parent, bg=BG)
        btns.pack(fill="x", padx=18, pady=10)
        self.button(top, "Search", refresh).pack(side="left", padx=2)
        self.button(top, "Refresh", lambda: (search_entry.delete(0, "end"), refresh()),
                    primary=False).pack(side="left", padx=2)
        self.button(btns, "Add Purchase", lambda: self.purchase_form(refresh)).pack(side="left", padx=2)
        refresh()

    def purchase_form(self, parent_refresh):
        try:
            products = self.db.list_products()
        except FriendlyError as exc:
            self.err(exc)
            return
        if not products:
            messagebox.showwarning("Purchases", "No products yet. Add a product first.")
            return
        win = self.form_window("Add Purchase (Stock In)", 470)
        self.form_label(win, "Product", first=True)
        p_names = [f"{p[0]} - {p[1]} (stock {p[5]})" for p in products]
        prod_c = self.combo(win, p_names, 0, width=40)
        prod_c.pack(padx=16, fill="x")
        self.form_label(win, "Quantity Bought")
        qty_e = self.entry(win, "1", width=36)
        qty_e.pack(padx=16, fill="x")
        self.form_label(win, "Cost Price per piece (AED)")
        cost_e = self.entry(win, "", width=36)
        cost_e.pack(padx=16, fill="x")
        self.form_label(win, "Supplier Name")
        sup_e = self.entry(win, "", width=36)
        sup_e.pack(padx=16, fill="x")
        self.form_label(win, "Purchase Date (YYYY-MM-DD) - empty = today")
        date_e = self.entry(win, "", width=36)
        date_e.pack(padx=16, fill="x")
        self.label(win, "Saving adds the quantity to the product stock and\n"
                        "updates the product cost price to this cost.",
                   9, False, MUTED, CARD).pack(anchor="w", padx=16, pady=(8, 0))

        def fill_cost(*_args):
            idx = prod_c.current()
            if idx < 0:
                return
            cost = products[idx][4]
            cost_e.delete(0, "end")
            if cost != "":
                cost_e.insert(0, money_str(cost))

        prod_c.bind("<<ComboboxSelected>>", fill_cost)
        fill_cost()

        def save():
            idx = prod_c.current()
            if idx < 0:
                return
            try:
                qty = self._int_or_error(qty_e.get(), "Quantity")
                if qty <= 0:
                    messagebox.showerror("Problem", "Quantity must be at least 1.")
                    return
                cost = self._float_or_error(cost_e.get(), "Cost Price")
                if cost < 0:
                    messagebox.showerror("Problem", "Cost Price cannot be less than 0.")
                    return
                day = self._date_or_error(date_e.get(), "Purchase Date")
            except ValueError:
                return
            try:
                self.db.add_purchase(products[idx][0], qty, cost,
                                     sup_e.get().strip(), day)
            except FriendlyError as exc:
                self.err(exc)
                return
            win.destroy()
            parent_refresh()
            messagebox.showinfo("Saved", "Purchase saved. Stock is updated.")

        self.button(win, "Save Purchase", save).pack(pady=16)

    # ================================================================
    #  EXPENSES - shop running costs (uses the shared list page)
    # ================================================================
    def page_expenses(self, parent):
        self.list_page(
            parent, "Expenses  -  Shop Running Costs",
            ["ID", "Category", "Amount (AED)", "Date", "Note"],
            [50, 160, 120, 110, 320],
            loader=lambda s: [(r[0], r[1], money_str(r[2]), r[3], r[4])
                              for r in self.db.list_expenses(s)],
            add_fn=lambda refresh: self.expense_form(refresh),
            edit_fn=lambda values, refresh: self.expense_form(refresh, values),
            delete_fn=lambda values: self.db.delete_expense(int(values[0])),
            noun="Expenses",
        )

    def expense_form(self, parent_refresh, values=None):
        editing = values is not None
        win = self.form_window(("Edit" if editing else "Add") + " Expense", 400)
        self.form_label(win, "Category", first=True)
        cat_cur = EXPENSE_CATEGORIES.index(values[1]) \
            if editing and values[1] in EXPENSE_CATEGORIES else 0
        cat_c = self.combo(win, EXPENSE_CATEGORIES, cat_cur, width=35, readonly=False)
        cat_c.pack(padx=16, fill="x")
        if editing and values[1]:
            cat_c.set(values[1])
        self.form_label(win, "Amount (AED)")
        amount_e = self.entry(win, values[2] if editing else "", width=36)
        amount_e.pack(padx=16, fill="x")
        self.form_label(win, "Date (YYYY-MM-DD) - empty = today")
        date_e = self.entry(win, values[3] if editing else "", width=36)
        date_e.pack(padx=16, fill="x")
        self.form_label(win, "Note - can be empty")
        note_e = self.entry(win, values[4] if editing else "", width=36)
        note_e.pack(padx=16, fill="x")

        def save():
            try:
                amount = self._float_or_error(amount_e.get(), "Amount")
                if amount <= 0:
                    messagebox.showerror("Problem", "Amount must be more than 0.")
                    return
                day = self._date_or_error(date_e.get(), "Date")
            except ValueError:
                return
            try:
                args = (cat_c.get().strip(), amount, day, note_e.get().strip())
                if editing:
                    self.db.update_expense(int(values[0]), *args)
                else:
                    self.db.add_expense(*args)
            except FriendlyError as exc:
                self.err(exc)
                return
            win.destroy()
            parent_refresh()

        self.button(win, "Save Expense", save).pack(pady=16)

    # ================================================================
    #  NEW SALE / POS - with product photo preview
    # ================================================================
    def page_new_sale(self, parent):
        self.page_title(parent, "New Sale  -  Point of Sale (POS)")
        try:
            customers = self.db.list_customers()
            products = self.db.list_products()
        except FriendlyError as exc:
            self.err(exc)
            return
        if not products:
            self.label(parent, "No products yet. Add a product first (Products page).",
                       11, True).pack(anchor="w", padx=18)
            return

        bill = []  # dicts: product_id, name, qty, price

        row1 = tk.Frame(parent, bg=BG)
        row1.pack(fill="x", padx=18, pady=4)
        self.label(row1, "Customer:", 10).pack(side="left")
        cust_ids = [None] + [c[0] for c in customers]  # None = walk-in customer
        cust_c = self.combo(row1, ["Walk-in Customer (cash sale)"] +
                            [f"{c[0]} - {c[1]}" for c in customers], 0, width=36)
        cust_c.pack(side="left", padx=6)

        row2 = tk.Frame(parent, bg=BG)
        row2.pack(fill="x", padx=18, pady=4)
        self.label(row2, "Product:", 10).pack(side="left")
        p_names = [f"{p[0]} - {p[1]} (AED {money_str(p[3])}, stock {p[5]})" for p in products]
        prod_c = self.combo(row2, p_names, 0, width=52)
        prod_c.pack(side="left", padx=6)
        self.label(row2, "Qty:", 10).pack(side="left")
        qty_e = self.entry(row2, "1", width=6)
        qty_e.pack(side="left", padx=4)

        # photo preview of the selected product
        preview_row = tk.Frame(parent, bg=BG)
        preview_row.pack(fill="x", padx=18, pady=2)
        preview = tk.Label(preview_row, bg=BG)
        preview.pack(side="left", padx=(52, 8))
        preview_text = self.label(preview_row, "", 10, False, MUTED)
        preview_text.pack(side="left")

        def show_preview(*_args):
            idx = prod_c.current()
            if idx < 0:
                return
            p = products[idx]
            photo = self.thumb(p[7], 90)
            if photo:
                preview.config(image=photo)
            preview_text.config(text=f"{p[1]}\nBrand: {p[6] or '-'}  •  {p[2]}  •  "
                                     f"AED {money_str(p[3])}  •  Stock: {p[5]}")

        prod_c.bind("<<ComboboxSelected>>", show_preview)
        show_preview()

        self.style_tree()
        tree = ttk.Treeview(parent, columns=["Product", "Qty", "Price", "Amount"],
                            show="headings", height=8)
        for col, w in zip(["Product", "Qty", "Price", "Amount"], [320, 70, 110, 110]):
            tree.heading(col, text=col, anchor="center")
            tree.column(col, width=w, anchor="center")
        tree.pack(fill="x", padx=18, pady=8)

        total_label = self.label(parent, "Total: AED 0.00", 13, True, PLUM)
        total_label.pack(anchor="w", padx=18)

        def bill_total():
            return round(sum(i["qty"] * i["price"] for i in bill), 2)

        paid_e_holder = {}

        def refresh_bill():
            for item in tree.get_children():
                tree.delete(item)
            for i in bill:
                tree.insert("", "end", values=(i["name"], i["qty"], money_str(i["price"]),
                                               money_str(i["qty"] * i["price"])))
            total_label.config(text=f"Total: AED {money_str(bill_total())}")
            paid_e = paid_e_holder.get("e")
            if paid_e:
                paid_e.delete(0, "end")
                paid_e.insert(0, money_str(bill_total()))

        def add_to_bill():
            idx = prod_c.current()
            if idx < 0:
                return
            try:
                qty = self._int_or_error(qty_e.get(), "Qty")
                if qty <= 0:
                    messagebox.showerror("Problem", "Qty must be at least 1.")
                    return
            except ValueError:
                return
            p = products[idx]
            for i in bill:
                if i["product_id"] == p[0]:
                    i["qty"] += qty
                    refresh_bill()
                    return
            bill.append({"product_id": p[0], "name": p[1], "qty": qty, "price": float(p[3])})
            refresh_bill()

        def remove_selected():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Select", "Please select a bill line first.")
                return
            del bill[tree.index(sel[0])]
            refresh_bill()

        btns = tk.Frame(parent, bg=BG)
        btns.pack(fill="x", padx=18, pady=2)
        self.button(btns, "Add to Bill", add_to_bill).pack(side="left", padx=2)
        self.button(btns, "Remove Line", remove_selected, primary=False).pack(side="left", padx=2)

        row3 = tk.Frame(parent, bg=BG)
        row3.pack(fill="x", padx=18, pady=8)
        self.label(row3, "Paid Amount (AED):", 10).pack(side="left")
        paid_e = self.entry(row3, "0.00", width=14)
        paid_e.pack(side="left", padx=6)
        paid_e_holder["e"] = paid_e
        self.label(row3, "(less than total = dues / baki)", 9, False, MUTED).pack(side="left")

        def save_sale():
            if not bill:
                messagebox.showwarning("Empty Bill", "Add at least one product to the bill.")
                return
            try:
                paid = self._float_or_error(paid_e.get(), "Paid Amount", allow_empty=0.0) \
                    if paid_e.get().strip() else 0.0
            except ValueError:
                return
            cust_idx = cust_c.current()
            customer_id = cust_ids[cust_idx if cust_idx >= 0 else 0]
            items = [(i["product_id"], i["qty"]) for i in bill]
            try:
                sale_id = self.db.create_sale(customer_id, items, paid)
            except FriendlyError as exc:
                self.err(exc)
                return
            # Sale saved -> show the printable invoice for this bill.
            self.navigate("New Sale", self.page_new_sale)
            self.show_invoice(sale_id)

        self.button(parent, "Save Sale", save_sale).pack(anchor="w", padx=18, pady=4)

    # ================================================================
    #  INVOICE - printable bill window
    #  Opens automatically after a sale is saved (New Sale page) and
    #  from the Reports page with the "View Invoice" button.
    # ================================================================
    def show_invoice(self, sale_id):
        try:
            inv = self.db.get_sale_invoice(sale_id)
        except FriendlyError as exc:
            self.err(exc)
            return
        if not inv:
            messagebox.showwarning("Invoice", "This bill was not found.")
            return
        win = tk.Toplevel(self.root)
        win.title(f"Invoice - Bill No: {inv['sale_id']}")
        win.geometry("580x640")
        win.configure(bg=CARD)

        # ---- Shop header ----
        self.label(win, "Pureva Cosmetics", 19, True, PLUM, CARD).pack(pady=(16, 2))
        tk.Frame(win, bg=GOLD, height=3, width=200).pack(pady=(0, 6))
        self.label(win, "INVOICE", 13, True, ROSE, CARD).pack(pady=(0, 10))

        # ---- Bill info ----
        info = tk.Frame(win, bg=CARD)
        info.pack(fill="x", padx=24)
        info_rows = [
            ("Bill No:", str(inv["sale_id"])),
            ("Date & Time:", inv["sale_date"]),
            ("Customer:", inv["customer_name"] or "Walk-in Customer"),
        ]
        if inv["phone"]:
            info_rows.append(("Phone:", inv["phone"]))
        for text, value in info_rows:
            r = tk.Frame(info, bg=CARD)
            r.pack(fill="x", pady=1)
            self.label(r, text, 10, True, bg=CARD).pack(side="left")
            self.label(r, value, 10, False, bg=CARD).pack(side="right")

        # ---- Line items ----
        self.style_tree()
        tree = ttk.Treeview(win, columns=["Product", "Qty", "Price", "Amount"],
                            show="headings", height=min(max(len(inv["items"]), 1), 10))
        for col, w in zip(["Product", "Qty", "Price", "Amount"], [270, 60, 100, 110]):
            tree.heading(col, text=col, anchor="center")
            tree.column(col, width=w, anchor="center")
        tree.pack(fill="x", padx=24, pady=12)
        for name, qty, price, amount in inv["items"]:
            tree.insert("", "end", values=(name, qty, money_str(price), money_str(amount)))

        # ---- Totals ----
        totals = tk.Frame(win, bg=CARD)
        totals.pack(fill="x", padx=24)
        for text, value, color, bold in [
            ("Total:", inv["total"], TEXT, True),
            ("Paid:", inv["paid"], TEXT, False),
            ("Due (baki):", inv["due"], RED if inv["due"] > 0 else GREEN, True),
        ]:
            r = tk.Frame(totals, bg=CARD)
            r.pack(fill="x", pady=1)
            self.label(r, text, 11, bold, bg=CARD).pack(side="left")
            self.label(r, "AED " + money_str(value), 11, bold, color, CARD).pack(side="right")

        self.label(win, "Thank you for shopping with Pureva Cosmetics!",
                   9, False, MUTED, CARD).pack(pady=(14, 0))

        # ---- Buttons ----
        btns = tk.Frame(win, bg=CARD)
        btns.pack(pady=14)
        self.button(btns, "Print", lambda: self.print_invoice(inv)).pack(side="left", padx=4)
        self.button(btns, "Close", win.destroy, primary=False).pack(side="left", padx=4)

    def invoice_text(self, inv):
        """The same invoice as plain text - this is what gets printed."""
        line, thin = "=" * 48, "-" * 48
        out = [
            line,
            "               PUREVA COSMETICS",
            "                    INVOICE",
            line,
            f"Bill No : {inv['sale_id']}",
            f"Date    : {inv['sale_date']}",
            f"Customer: {inv['customer_name'] or 'Walk-in Customer'}",
        ]
        if inv["phone"]:
            out.append(f"Phone   : {inv['phone']}")
        out += [thin, f"{'Product':<26}{'Qty':>5}{'Price':>8}{'Amount':>9}", thin]
        for name, qty, price, amount in inv["items"]:
            out.append(f"{name[:26]:<26}{qty:>5}{money_str(price):>8}"
                       f"{money_str(amount):>9}")
        out += [
            thin,
            f"{'Total':<32}{'AED ' + money_str(inv['total']):>16}",
            f"{'Paid':<32}{'AED ' + money_str(inv['paid']):>16}",
            f"{'Due (baki)':<32}{'AED ' + money_str(inv['due']):>16}",
            line,
            "   Thank you for shopping with Pureva Cosmetics!",
            line,
        ]
        return "\n".join(out) + "\n"

    def print_invoice(self, inv):
        """Save the invoice as a text file in an 'invoices' folder next
        to main.py and send it to the default printer (Windows).
        On any problem it opens the file instead - it never crashes."""
        try:
            folder = os.path.join(BASE_DIR, "invoices")
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, f"invoice_{inv['sale_id']}.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.invoice_text(inv))
        except Exception as exc:
            self.err(exc)
            return
        startfile = getattr(os, "startfile", None)  # Windows only
        if startfile is None:
            messagebox.showinfo("Print", "Printing works on Windows.\n"
                                         f"The invoice was saved here:\n{path}")
            return
        try:
            startfile(path, "print")
            messagebox.showinfo("Print", "Invoice sent to the printer.\n"
                                         f"Saved: {path}")
        except Exception:
            try:
                startfile(path)
            except Exception:
                pass
            messagebox.showinfo("Print", "Could not print directly, so the "
                                         "invoice file was opened instead.\n"
                                         f"Saved: {path}")

    # ================================================================
    #  REPORTS
    # ================================================================
    def page_reports(self, parent):
        self.page_title(parent, "Reports")
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", padx=18, pady=2)
        self.label(row, "Report:", 10).pack(side="left")
        report_names = ["Daily Sales (Today)", "All Sales", "Dues List (Baki)",
                        "Low Stock Products", "Profit & Loss"]
        report_c = self.combo(row, report_names, 0, width=30)
        report_c.pack(side="left", padx=6)
        # Month picker - used by the Profit & Loss report
        self.label(row, "Month (P&L):", 10).pack(side="left", padx=(10, 0))
        months = []
        _y, _m = date.today().year, date.today().month
        for i in range(12):
            mm, yy = _m - i, _y
            while mm <= 0:
                mm += 12
                yy -= 1
            months.append(f"{yy:04d}-{mm:02d}")
        month_c = self.combo(row, months + ["All Time"], 0, width=14)
        month_c.pack(side="left", padx=6)
        self.style_tree()
        tree = ttk.Treeview(parent, show="headings")
        tree.pack(fill="both", expand=True, padx=18, pady=10)
        total_label = self.label(parent, "", 11, True, PLUM)
        total_label.pack(anchor="w", padx=18)

        def show_report():
            name = report_c.get()
            try:
                if name in ("Daily Sales (Today)", "All Sales"):
                    rows = self.db.list_sales(today_only=(name == "Daily Sales (Today)"))
                    cols = ["Bill No", "Customer", "Date & Time", "Total", "Paid", "Due"]
                    data = [(r[0], r[1], r[2], money_str(r[3]), money_str(r[4]), money_str(r[5]))
                            for r in rows]
                    total = sum(r[3] for r in rows)
                    summary = (f"Bills: {len(rows)}   |   Total sales: AED {money_str(total)}")
                elif name == "Dues List (Baki)":
                    rows = self.db.dues_list()
                    cols = ["ID", "Customer", "Phone", "Address", "Due (AED)"]
                    data = [(r[0], r[1], r[2], r[3], money_str(r[4])) for r in rows]
                    summary = (f"Customers with dues: {len(rows)}   |   "
                               f"Total dues: AED {money_str(sum(r[4] for r in rows))}")
                elif name == "Profit & Loss":
                    sel = month_c.get()
                    pl = self.db.profit_loss(None if sel == "All Time" else sel)
                    cols = ["Item", "Amount (AED)"]
                    data = [
                        ("Sales Income", money_str(pl["income"])),
                        ("Cost of Goods Sold (COGS)", money_str(pl["cogs"])),
                        ("Gross Profit  (Income - COGS)", money_str(pl["gross_profit"])),
                        ("Salary Paid", money_str(pl["salary_total"])),
                        ("Other Expenses  (rent, bills, ...)", money_str(pl["expenses_total"])),
                        ("NET PROFIT" if pl["net"] >= 0 else "NET LOSS",
                         money_str(abs(pl["net"]))),
                    ]
                    period = "all time" if sel == "All Time" else "month " + sel
                    summary = (f"Profit & Loss - {period}:   Net "
                               + ("Profit" if pl["net"] >= 0 else "Loss")
                               + f": AED {money_str(abs(pl['net']))}")
                else:
                    rows = self.db.low_stock_products()
                    cols = ["ID", "Product", "Category", "Price (AED)", "Stock Left", "Brand"]
                    data = [(r[0], r[1], r[2], money_str(r[3]), r[4], r[5]) for r in rows]
                    summary = f"Low stock products: {len(rows)}"
            except FriendlyError as exc:
                self.err(exc)
                return
            tree.config(columns=cols)
            for col in cols:
                tree.heading(col, text=col, anchor="center")
                tree.column(col, width=150, anchor="center")
            for item in tree.get_children():
                tree.delete(item)
            for r in data:
                tree.insert("", "end", values=[("" if v is None else v) for v in r])
            total_label.config(text=summary)

        def view_invoice():
            if report_c.get() not in ("Daily Sales (Today)", "All Sales"):
                messagebox.showwarning(
                    "Invoice", "Invoices are only for sales reports.\n"
                               "Please choose 'Daily Sales (Today)' or 'All Sales' first.")
                return
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Select", "Please select a bill in the list first.")
                return
            self.show_invoice(int(tree.item(sel[0], "values")[0]))

        self.button(row, "Show", show_report).pack(side="left", padx=4)
        self.button(row, "View Invoice", view_invoice, primary=False).pack(side="left", padx=4)
        show_report()

    # ================================================================
    #  SETTINGS - DB info + CSV export backup
    # ================================================================
    def page_settings(self, parent):
        self.page_title(parent, "Settings")
        box = tk.Frame(parent, bg=CARD, padx=20, pady=16)
        box.pack(fill="x", padx=18, pady=6)
        self.label(box, "Database Connection", 12, True, PLUM, CARD).pack(anchor="w")
        info = [
            ("Engine", "PostgreSQL" if not (self.db and self.db.test_mode) else "SQLite (test mode)"),
            ("Host", self.cfg.get("host", "localhost")),
            ("Port", self.cfg.get("port", 5432)),
            ("Database", self.cfg.get("database", "pureva_cosmetics_db")),
            ("User", self.cfg.get("user", "postgres")),
            ("App", APP_TITLE),
            ("Login", "admin / admin123"),
        ]
        for k, v in info:
            self.label(box, f"{k}: {v}", 10, False, bg=CARD).pack(anchor="w", pady=1)

        box2 = tk.Frame(parent, bg=CARD, padx=20, pady=16)
        box2.pack(fill="x", padx=18, pady=6)
        self.label(box2, "Backup - Export to CSV", 12, True, PLUM, CARD).pack(anchor="w")
        self.label(box2, "Save a table as a CSV file (opens in Excel).",
                   9, False, MUTED, CARD).pack(anchor="w", pady=(0, 8))
        for name, text in [
            ("products", "Export Products (with brand + photo path)"),
            ("customers", "Export Customers (with dues)"),
            ("sales", "Export Sales"),
            ("sale_items", "Export Sale Items"),
            ("payments", "Export Payments"),
            ("staff", "Export Staff"),
            ("salary_payments", "Export Salary Payments"),
            ("purchases", "Export Purchases"),
            ("expenses", "Export Expenses"),
        ]:
            self.button(box2, text, lambda n=name: self.export_csv(n),
                        primary=False).pack(anchor="w", pady=2)
        self.label(parent, "Full database backup: pgAdmin -> pureva_cosmetics_db "
                           "-> right click -> Backup...",
                   9, False, MUTED).pack(anchor="w", padx=18, pady=10)

    def export_csv(self, name):
        try:
            cols, rows = self.db.export_rows(name)
        except FriendlyError as exc:
            self.err(exc)
            return
        path = filedialog.asksaveasfilename(
            title="Save CSV", defaultextension=".csv",
            initialfile=f"pureva_{name}.csv",
            filetypes=[("CSV files", "*.csv")],
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(cols)
                for r in rows:
                    w.writerow(["" if v is None else v for v in r])
            messagebox.showinfo("Saved", f"Saved: {path}\nRows: {len(rows)}")
        except Exception as exc:
            self.err(exc)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
