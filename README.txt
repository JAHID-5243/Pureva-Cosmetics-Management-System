====================================================================
 PUREVA COSMETICS - Professional Desktop Application with Database
====================================================================
 A sellable COMPLETE company management system for a cosmetics
 shop: Dashboard with sales chart and this month's net profit,
 Products with PHOTOS and cost prices, Point of Sale, Customers
 with dues (baki), Staff with monthly Salaries, Purchases
 (stock-in), Expenses, a Profit & Loss report and CSV backup.

 Login:   username: admin      password: admin123
 Database: PostgreSQL - pureva_cosmetics_db

--------------------------------------------------------------------
 (A) EXAM / PyCharm STEPS  -  use this in PyCharm
--------------------------------------------------------------------
 1. pgAdmin 4: create the database ONCE
      - Open pgAdmin 4 -> Servers -> PostgreSQL -> right-click
        "Databases" -> Create -> Database...
      - Database name:  pureva_cosmetics_db   -> Save

 2. pgAdmin 4: create tables + sample data ONCE
      - Click pureva_cosmetics_db -> Query Tool
      - Open file:  pureva_cosmetics_db_COMPLETE.sql
      - Run it (F5). Run it ONLY ONE TIME.

 3. PyCharm: open the project
      - Open PyCharm -> Open -> select this folder
        (Pureva_Cosmetics) -> OK -> "Trust Project"

 4. PyCharm: set the Python interpreter
      - File -> Settings -> Project -> Python Interpreter
      - Add Interpreter (or use the existing one)
      - Install the 2 packages if PyCharm asks:
            psycopg2-binary   and   Pillow
        (or open PyCharm Terminal and run:  pip install -r requirements.txt)

 5. PyCharm: run the app
      - Open main.py -> right-click -> Run 'main'
      - Window 1: PostgreSQL Connection
            Host: localhost    Port: 5432
            Database: pureva_cosmetics_db
            User: postgres     Password: YOUR PostgreSQL password
          -> Connect & Login
      - Window 2: Admin Login -> admin / admin123 -> Login

 6. To SHOW the examiner the database connection code:
      - Open database.py -> class DB -> connect() method.
        That is the PyCharm <-> PostgreSQL connection
        (psycopg2.connect with host/port/dbname/user/password).

--------------------------------------------------------------------
 (B) QUICK START - run.bat (no PyCharm)
--------------------------------------------------------------------
 1. Do steps (A) 1 and 2 above first (database + SQL, one time only).
 2. Double-click run.bat
    - It installs psycopg2-binary + Pillow automatically if needed,
      then starts the app.
 3. Connect with your PostgreSQL password, then login admin/admin123.

--------------------------------------------------------------------
 WHAT IS INSIDE
--------------------------------------------------------------------
 Dashboard   Today's sales, total products, total customers, total
             dues, THIS MONTH'S NET PROFIT, bar chart of the last
             7 days of sales, low-stock alert panel, recent sales,
             top selling products.
 Products    Photo card grid - every product has a photo, brand,
             category, selling price, COST PRICE and a stock badge.
             Click a card to select it, double-click to edit.
             "Choose Photo" in the Add/Edit form copies your photo
             into images/products/. The cost price is what the shop
             paid for the product - it is used for profit math.
 New Sale    POS billing: choose a customer - or "Walk-in Customer"
             for a cash sale with no account (full payment then) -
             choose product (photo preview is shown), add bill lines,
             enter paid amount. Stock decreases automatically; the
             unpaid part becomes the customer's due (baki). Saving
             the sale opens the printable invoice.
 Customers   Add/edit customers, see each customer's due, and take
             payments with "Add Payment" (due goes down at once).
 Staff       The whole team: name, designation (job), phone,
             address, monthly salary, joining date, Active/Inactive
             status. "Pay Salary" records a salary payment for a
             month (dialog is prefilled with the monthly salary);
             the list shows who is Paid / Not paid this month, and
             "Salary History" shows every payment of a person.
             Deactivating a staff member keeps the history - nothing
             is deleted.
 Purchases   Stock-in: when the shop buys products from a supplier,
             record product, quantity, cost price per piece and
             supplier. The product stock INCREASES at once and its
             cost price updates to the latest buying cost. The list
             shows the full buying history with total cost.
 Expenses    Shop running costs: Rent, Electricity, Transport,
             Supplies, Other - add, edit and delete, each with date
             and note.
 Reports     Daily Sales (today), All Sales, Dues List (baki),
             Low Stock Products - each with totals - plus
             PROFIT & LOSS for any month (or All Time):
               Income        = sales total of the month
               COGS          = qty sold x product cost price
               Gross Profit  = Income - COGS
               Net Profit    = Gross Profit - salaries - expenses
             (shown green as NET PROFIT, red as NET LOSS)
 Settings    Database information + one-click CSV export of every
             table (products, customers, sales, sale items, payments,
             staff, salary payments, purchases, expenses) as a simple
             backup that opens in Excel.

 Product photos live in:   images/products/   (12 sample photos)
 Database code:            database.py  (one DB class, all SQL)
 Connection settings:      config.py + config.json (saved on this PC)

--------------------------------------------------------------------
 TROUBLESHOOTING
--------------------------------------------------------------------
 - "Could not connect to PostgreSQL": PostgreSQL/pgAdmin must be
   running, the database pureva_cosmetics_db must exist, the SQL
   file must have been run once, and the password must be correct.
 - "psycopg2 is not installed": run run.bat once, or in PyCharm
   Terminal run:  pip install -r requirements.txt
====================================================================
