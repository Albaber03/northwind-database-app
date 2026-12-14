"""
load_database.py
----------------
Creates the Northwind SQLite database (northwind.db) and loads every table
from the provided CSV data files.

Run this ONCE before using any of the GUI programs.

Usage:
    python load_database.py
    python load_database.py --data-dir path/to/csv/files
"""

import argparse
import csv
import os
import sqlite3
import sys

DB_FILE = "northwind.db"


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def clean(value):
    """Convert empty strings and the literal text 'NULL' to actual None,
    and strip surrounding whitespace from real values."""
    if value is None:
        return None
    v = value.strip()
    if v == "" or v.upper() == "NULL":
        return None
    return v


def read_csv(path):
    """Read a CSV file and yield cleaned rows as lists.
    Skips any trailing empty columns left over from stray commas."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader)
        # Strip trailing empty header columns (e.g., customers_out.csv)
        while header and header[-1].strip() == "":
            header.pop()
        col_count = len(header)
        for row in reader:
            if not row or all((c or "").strip() == "" for c in row):
                continue
            row = row[:col_count]
            while len(row) < col_count:
                row.append(None)
            yield [clean(c) for c in row]


# ----------------------------------------------------------------------
# Schema
# ----------------------------------------------------------------------
SCHEMA = [
    """
    CREATE TABLE IF NOT EXISTS Categories (
        CategoryID    INTEGER PRIMARY KEY,
        CategoryName  TEXT NOT NULL,
        Description   TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS Customers (
        CustomerID    TEXT PRIMARY KEY,
        CompanyName   TEXT NOT NULL,
        ContactName   TEXT,
        ContactTitle  TEXT,
        Address       TEXT,
        City          TEXT,
        Region        TEXT,
        PostalCode    TEXT,
        Country       TEXT,
        Phone         TEXT,
        Fax           TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS Employees (
        EmployeeID       INTEGER PRIMARY KEY,
        LastName         TEXT NOT NULL,
        FirstName        TEXT NOT NULL,
        Title            TEXT,
        TitleOfCourtesy  TEXT,
        BirthDate        TEXT,
        HireDate         TEXT,
        Address          TEXT,
        City             TEXT,
        Region           TEXT,
        PostalCode       TEXT,
        Country          TEXT,
        HomePhone        TEXT,
        Extension        TEXT,
        Notes            TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS Suppliers (
        SupplierID    INTEGER PRIMARY KEY,
        CompanyName   TEXT NOT NULL,
        ContactName   TEXT,
        ContactTitle  TEXT,
        Address       TEXT,
        City          TEXT,
        Region        TEXT,
        PostalCode    TEXT,
        Country       TEXT,
        Phone         TEXT,
        Fax           TEXT,
        HomePage      TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS Shippers (
        ShipperID    INTEGER PRIMARY KEY,
        CompanyName  TEXT NOT NULL,
        Phone        TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS Regions (
        RegionID           INTEGER PRIMARY KEY,
        RegionDescription  TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS Territories (
        TerritoryID           TEXT PRIMARY KEY,
        TerritoryDescription  TEXT NOT NULL,
        RegionID              INTEGER,
        FOREIGN KEY (RegionID) REFERENCES Regions (RegionID)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS Products (
        ProductID        INTEGER PRIMARY KEY,
        ProductName      TEXT NOT NULL,
        SupplierID       INTEGER,
        CategoryID       INTEGER,
        QuantityPerUnit  TEXT,
        UnitPrice        REAL,
        UnitsInStock     INTEGER,
        UnitsOnOrder     INTEGER,
        ReorderLevel     INTEGER,
        Discontinued     INTEGER,
        FOREIGN KEY (SupplierID) REFERENCES Suppliers (SupplierID),
        FOREIGN KEY (CategoryID) REFERENCES Categories (CategoryID)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS Orders (
        OrderID         INTEGER PRIMARY KEY,
        CustomerID      TEXT,
        EmployeeID      INTEGER,
        OrderDate       TEXT,
        RequiredDate    TEXT,
        ShippedDate     TEXT,
        ShipVia         INTEGER,
        Freight         REAL,
        ShipName        TEXT,
        ShipAddress     TEXT,
        ShipCity        TEXT,
        ShipRegion      TEXT,
        ShipPostalCode  TEXT,
        ShipCountry     TEXT,
        FOREIGN KEY (CustomerID) REFERENCES Customers (CustomerID),
        FOREIGN KEY (EmployeeID) REFERENCES Employees (EmployeeID),
        FOREIGN KEY (ShipVia)    REFERENCES Shippers  (ShipperID)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS OrderDetails (
        OrderID    INTEGER,
        ProductID  INTEGER,
        UnitPrice  REAL,
        Quantity   INTEGER,
        Discount   REAL,
        PRIMARY KEY (OrderID, ProductID),
        FOREIGN KEY (OrderID)   REFERENCES Orders   (OrderID),
        FOREIGN KEY (ProductID) REFERENCES Products (ProductID)
    )
    """,
]


# Maps each CSV file name to (table_name, column_list)
LOAD_PLAN = [
    ("categories.csv",      "Categories",   ["CategoryID", "CategoryName", "Description"]),
    ("customers_out.csv",   "Customers",    ["CustomerID", "CompanyName", "ContactName", "ContactTitle",
                                             "Address", "City", "Region", "PostalCode", "Country",
                                             "Phone", "Fax"]),
    ("employees.csv",       "Employees",    ["EmployeeID", "LastName", "FirstName", "Title",
                                             "TitleOfCourtesy", "BirthDate", "HireDate", "Address",
                                             "City", "Region", "PostalCode", "Country",
                                             "HomePhone", "Extension", "Notes"]),
    ("suppliers.csv",       "Suppliers",    ["SupplierID", "CompanyName", "ContactName", "ContactTitle",
                                             "Address", "City", "Region", "PostalCode", "Country",
                                             "Phone", "Fax", "HomePage"]),
    ("shippers.csv",        "Shippers",     ["ShipperID", "CompanyName", "Phone"]),
    ("regions.csv",         "Regions",      ["RegionID", "RegionDescription"]),
    ("territories.csv",     "Territories",  ["TerritoryID", "TerritoryDescription", "RegionID"]),
    ("products.csv",        "Products",     ["ProductID", "ProductName", "SupplierID", "CategoryID",
                                             "QuantityPerUnit", "UnitPrice", "UnitsInStock",
                                             "UnitsOnOrder", "ReorderLevel", "Discontinued"]),
    ("orders_out.csv",      "Orders",       ["OrderID", "CustomerID", "EmployeeID", "OrderDate",
                                             "RequiredDate", "ShippedDate", "ShipVia", "Freight",
                                             "ShipName", "ShipAddress", "ShipCity", "ShipRegion",
                                             "ShipPostalCode", "ShipCountry"]),
    ("order-details.csv",   "OrderDetails", ["OrderID", "ProductID", "UnitPrice", "Quantity", "Discount"]),
]


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def build_database(data_dir, db_path=DB_FILE):
    # Always rebuild for a clean load
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    print(f"Creating database: {db_path}")
    for stmt in SCHEMA:
        cur.execute(stmt)
    conn.commit()
    print(f"  Created {len(SCHEMA)} tables.\n")

    for filename, table, columns in LOAD_PLAN:
        path = os.path.join(data_dir, filename)
        if not os.path.isfile(path):
            print(f"  [SKIP] {filename} not found in {data_dir}")
            continue

        placeholders = ",".join(["?"] * len(columns))
        col_list = ",".join(columns)
        sql = f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})"

        rows = list(read_csv(path))
        try:
            cur.executemany(sql, rows)
            conn.commit()
            print(f"  Loaded {len(rows):>5} rows into {table:<13} (from {filename})")
        except sqlite3.Error as e:
            print(f"  [ERROR] Failed loading {table}: {e}")
            conn.rollback()

    conn.close()
    print(f"\nDone. Database is ready: {db_path}")


def main():
    parser = argparse.ArgumentParser(description="Load Northwind data into SQLite.")
    parser.add_argument("--data-dir", default=".",
                        help="Folder containing the CSV data files (default: current directory)")
    parser.add_argument("--db", default=DB_FILE,
                        help=f"Output database file (default: {DB_FILE})")
    args = parser.parse_args()

    if not os.path.isdir(args.data_dir):
        print(f"Error: data directory '{args.data_dir}' does not exist.")
        sys.exit(1)

    build_database(args.data_dir, args.db)


if __name__ == "__main__":
    main()
