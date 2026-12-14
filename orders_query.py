"""
orders_query.py
---------------
Tkinter GUI to query the Orders + Order Details tables (joined with
Customers, Shippers, and Products).

Filters:
  - Customer ID, Customer Name, Order Date, Ship Date, Shipper,
    Freight cost, Quantity, Price, Discount

Date filters accept YYYY-MM-DD and match orders on/after that date.
Numeric filters (Freight, Quantity, Price, Discount) accept either a
single value (>= match) or a range like "10-50".

Usage:
    python orders_query.py
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "northwind.db"


class OrdersQueryApp:
    def __init__(self, root):
        self.root = root
        if isinstance(root, (tk.Tk, tk.Toplevel)):
            self.root.title("Northwind - Orders & Order Details Query")
            self.root.geometry("1200x650")

        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        # ---- Filters ----
        filt = ttk.LabelFrame(main, text="Search filters (leave blank to ignore)",
                              padding=10)
        filt.pack(fill="x")

        self.fields = {}

        def add_field(parent, label, key, width=14, hint=None, row=0, col=0):
            text = label + (f"\n({hint})" if hint else "")
            ttk.Label(parent, text=text, justify="left").grid(
                row=row, column=col, padx=4, sticky="w"
            )
            ent = ttk.Entry(parent, width=width)
            ent.grid(row=row + 1, column=col, padx=4, pady=2, sticky="w")
            ent.bind("<Return>", lambda _e: self.run_search())
            self.fields[key] = ent

        add_field(filt, "Customer #", "cust_id", 10, row=0, col=0)
        add_field(filt, "Customer Name", "cust_name", 18, row=0, col=1)
        add_field(filt, "Order Date", "order_date", 12, "YYYY-MM-DD on/after", row=0, col=2)
        add_field(filt, "Ship Date", "ship_date", 12, "YYYY-MM-DD on/after", row=0, col=3)

        # Shipper combobox
        ttk.Label(filt, text="Shipper").grid(row=0, column=4, padx=4, sticky="w")
        self.shipper_cb = ttk.Combobox(filt, state="readonly", width=22)
        self.shipper_cb.grid(row=1, column=4, padx=4, pady=2, sticky="w")
        self._load_shippers()

        add_field(filt, "Freight",  "freight",  12, "10-50 or >=10", row=2, col=0)
        add_field(filt, "Quantity", "quantity", 12, "10-50 or >=10", row=2, col=1)
        add_field(filt, "Price",    "price",    12, "10-50 or >=10", row=2, col=2)
        add_field(filt, "Discount", "discount", 12, "0.05 or 0-0.25", row=2, col=3)

        btns = ttk.Frame(filt)
        btns.grid(row=2, column=4, rowspan=2, padx=(20, 0), sticky="ns")
        ttk.Button(btns, text="Search",   command=self.run_search).pack(fill="x", pady=2)
        ttk.Button(btns, text="Show All", command=self.show_all).pack(fill="x", pady=2)
        ttk.Button(btns, text="Clear",    command=self.clear_filters).pack(fill="x", pady=2)

        # ---- Results ----
        results = ttk.LabelFrame(main, text="Results", padding=6)
        results.pack(fill="both", expand=True, pady=(10, 0))

        cols = ("OrderID", "CustID", "CustName", "OrderDate", "ShipDate",
                "Shipper", "Freight", "Product", "Qty", "Price", "Disc", "LineTotal")
        widths = {"OrderID": 70, "CustID": 70, "CustName": 170, "OrderDate": 90,
                  "ShipDate": 90, "Shipper": 110, "Freight": 70, "Product": 170,
                  "Qty": 50, "Price": 70, "Disc": 50, "LineTotal": 80}
        self.tree = ttk.Treeview(results, columns=cols, show="headings", height=22)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=widths.get(c, 100), anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)

        sb = ttk.Scrollbar(results, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=sb.set)

        self.status = ttk.Label(main, text="Ready.", anchor="w", relief="sunken")
        self.status.pack(fill="x", pady=(6, 0))

    # ------------------------------------------------------------------
    def _load_shippers(self):
        self.shipper_map = {"": None}
        try:
            with sqlite3.connect(DB_FILE) as conn:
                for sid, name in conn.execute(
                    "SELECT ShipperID, CompanyName FROM Shippers ORDER BY CompanyName"
                ):
                    self.shipper_map[name] = sid
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Could not load shippers:\n{e}")
        self.shipper_cb["values"] = list(self.shipper_map.keys())

    # ------------------------------------------------------------------
    def clear_filters(self):
        for ent in self.fields.values():
            ent.delete(0, "end")
        self.shipper_cb.set("")
        for r in self.tree.get_children():
            self.tree.delete(r)
        self.status.config(text="Ready.")

    def show_all(self):
        self.clear_filters()
        self.run_search()

    # ------------------------------------------------------------------
    def _parse_numeric_filter(self, raw, col):
        """Return (clause, params) for things like '10', '10-50', '>=10'.
        Returns ('', []) if blank, raises ValueError on bad input."""
        s = raw.strip()
        if not s:
            return "", []
        if "-" in s and not s.startswith("-"):
            lo, hi = s.split("-", 1)
            return f"{col} BETWEEN ? AND ?", [float(lo), float(hi)]
        if s.startswith(">="):
            return f"{col} >= ?", [float(s[2:])]
        if s.startswith("<="):
            return f"{col} <= ?", [float(s[2:])]
        if s.startswith(">"):
            return f"{col} > ?", [float(s[1:])]
        if s.startswith("<"):
            return f"{col} < ?", [float(s[1:])]
        # Plain number => exact-or-greater (matches the hint shown in the UI)
        return f"{col} >= ?", [float(s)]

    # ------------------------------------------------------------------
    def run_search(self):
        clauses = []
        params = []

        cust_id = self.fields["cust_id"].get().strip()
        if cust_id:
            clauses.append("o.CustomerID LIKE ?")
            params.append(f"%{cust_id}%")

        cust_name = self.fields["cust_name"].get().strip()
        if cust_name:
            clauses.append("c.CompanyName LIKE ?")
            params.append(f"%{cust_name}%")

        order_date = self.fields["order_date"].get().strip()
        if order_date:
            clauses.append("date(o.OrderDate) >= date(?)")
            params.append(order_date)

        ship_date = self.fields["ship_date"].get().strip()
        if ship_date:
            clauses.append("date(o.ShippedDate) >= date(?)")
            params.append(ship_date)

        shipper_name = self.shipper_cb.get().strip()
        if shipper_name:
            clauses.append("o.ShipVia = ?")
            params.append(self.shipper_map[shipper_name])

        try:
            for raw_key, col in [
                ("freight",  "o.Freight"),
                ("quantity", "od.Quantity"),
                ("price",    "od.UnitPrice"),
                ("discount", "od.Discount"),
            ]:
                cl, pr = self._parse_numeric_filter(self.fields[raw_key].get(), col)
                if cl:
                    clauses.append(cl)
                    params.extend(pr)
        except ValueError:
            messagebox.showwarning("Invalid Filter",
                                   "Numeric filters must be a number, '10-50', "
                                   "or '>=10'.")
            return

        sql = """
            SELECT o.OrderID, o.CustomerID, c.CompanyName,
                   o.OrderDate, o.ShippedDate, sh.CompanyName, o.Freight,
                   p.ProductName, od.Quantity, od.UnitPrice, od.Discount,
                   ROUND(od.Quantity * od.UnitPrice * (1 - od.Discount), 2) AS LineTotal
            FROM Orders o
            JOIN OrderDetails od ON o.OrderID = od.OrderID
            LEFT JOIN Customers c ON o.CustomerID = c.CustomerID
            LEFT JOIN Shippers  sh ON o.ShipVia    = sh.ShipperID
            LEFT JOIN Products  p  ON od.ProductID = p.ProductID
        """
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY o.OrderID, p.ProductName LIMIT 5000"

        for r in self.tree.get_children():
            self.tree.delete(r)

        try:
            with sqlite3.connect(DB_FILE) as conn:
                rows = conn.execute(sql, params).fetchall()
            for r in rows:
                # Format dates (trim time portion if any) and currency
                disp = list(r)
                for i in (3, 4):  # OrderDate, ShipDate
                    if disp[i]:
                        disp[i] = str(disp[i]).split(" ")[0][:10]
                if disp[6] is not None:  # Freight
                    disp[6] = f"${disp[6]:.2f}"
                if disp[9] is not None:  # UnitPrice
                    disp[9] = f"${disp[9]:.2f}"
                if disp[10] is not None:  # Discount
                    disp[10] = f"{disp[10]:.0%}"
                if disp[11] is not None:
                    disp[11] = f"${disp[11]:.2f}"
                self.tree.insert("", "end",
                                 values=tuple(c if c is not None else "" for c in disp))
            self.status.config(text=f"{len(rows)} order line(s) found.")
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))


def main():
    root = tk.Tk()
    OrdersQueryApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
