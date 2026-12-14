# Northwind Database App

A class project for CSC 221 (Advanced Python) at Central Piedmont Community College.

A Python + SQLite + Tkinter project that loads the Microsoft Northwind sample
database from CSV files and provides GUI screens to maintain and query it.

## What I built

- A loader that builds a 10-table SQLite database (2,600+ rows) from CSV files
- A tabbed desktop app with add / update / delete screens for Customers and Products
- Four search screens with partial-text matching and numeric filters that accept ranges like `10-50` or comparisons like `>=20`
- A warning before deleting any record that existing orders still reference

## Quick start (2 commands)

Open a terminal in this folder and run:

```
python load_database.py
python main_app.py
```

That's it. The first command creates the database; the second opens the app.

## Files in this project

### Python programs

| File | Purpose |
|------|---------|
| `load_database.py` | Creates `northwind.db` and loads every table from the CSV files |
| `main_app.py`      | **Main application** — all six screens in one tabbed window |
| `customer_gui.py`  | Add / Update / Delete records in the **Customers** table |
| `product_gui.py`   | Add / Update / Delete records in the **Products** table |
| `customer_query.py`| Search Customers by ID, name, city, region, or country |
| `orders_query.py`  | Search Orders + Order Details by customer, dates, shipper, freight, qty, price, discount |
| `supplier_query.py`| Search Suppliers by ID, name, contact, city, region, or country |
| `employees_query.py`| Search Employees by ID, name, title, hire date, or notes |

Every screen file can also be run on its own if you just want one window.

### Data files

The 10 CSV files (categories.csv, customers_out.csv, employees.csv,
order-details.csv, orders_out.csv, products.csv, regions.csv, shippers.csv,
suppliers.csv, territories.csv) are included in the same folder.

## Requirements

- Python 3.x (uses only the standard library: `sqlite3`, `tkinter`, `csv`)

No `pip install` needed.

## Step 1 — Load the database

Run this once to build `northwind.db` from the included CSV files:

```
python load_database.py
```

You should see:
```
Loaded     8 rows into Categories
Loaded    28 rows into Customers
Loaded     9 rows into Employees
Loaded    29 rows into Suppliers
Loaded     3 rows into Shippers
Loaded     4 rows into Regions
Loaded    53 rows into Territories
Loaded    77 rows into Products
Loaded   236 rows into Orders
Loaded  2155 rows into OrderDetails
```

If you ever want to start fresh, just run it again — it rebuilds from scratch.

## Step 2 — Run the application

The easiest way is to run the main app, which gives you all six screens in
a single tabbed window:

```
python main_app.py
```

Tabs across the top let you switch between Customers, Products, and the four
search screens.

### Or run individual screens

If you'd rather just open one screen at a time, each file is also a complete
standalone program:

```
python customer_gui.py
python product_gui.py
python customer_query.py
python orders_query.py
python supplier_query.py
python employees_query.py
```

## How to use the screens

### Maintenance screens (Customers, Products tabs)
- The list on the right shows all current records.
- Click a row to load it into the form on the left.
- **Add**: fill in the form and click *Add*.
- **Update**: select a row, change values, click *Update*.
- **Delete**: select a row and click *Delete*. You'll be warned if the record
  is referenced by orders.
- **Clear**: empties the form so you can start a fresh entry.

### Search screens
- Leave any filter blank to ignore it.
- Text fields use **partial match** (e.g., typing `mark` finds *Markets*).
- In Orders Search:
  - Date fields take `YYYY-MM-DD` and match orders **on or after** that date.
  - Numeric filters (Freight, Quantity, Price, Discount) accept a single
    number (= "at least that much"), a range like `10-50`, or a comparison
    like `>=20`.
- Press **Enter** in any field to run the search.
- **Show All** clears filters and lists everything.

## Troubleshooting

- **`unable to open database file`** — Make sure you ran `load_database.py`
  in the same folder where you're running the GUI.
- **`no such table: Customers`** — The database wasn't loaded successfully.
  Re-run the loader and check its output for errors.
- **GUI won't launch** — Make sure your Python install includes Tk (it does
  by default on Windows/Mac; on Linux install `python3-tk`).
