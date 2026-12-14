"""
supplier_query.py
-----------------
Tkinter GUI to query the Suppliers table by:
  - SupplierID, CompanyName, ContactName, City, Region, or Country

Usage:
    python supplier_query.py
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "northwind.db"


class SupplierQueryApp:
    def __init__(self, root):
        self.root = root
        if isinstance(root, (tk.Tk, tk.Toplevel)):
            self.root.title("Northwind - Supplier Query")
            self.root.geometry("1100x600")

        self._build_ui()

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        filt = ttk.LabelFrame(main, text="Search filters (any field, partial match OK)",
                              padding=10)
        filt.pack(fill="x")

        self.fields = {}
        for col, (label, key) in enumerate([
            ("Supplier ID", "SupplierID"),
            ("Name",        "CompanyName"),
            ("Contact",     "ContactName"),
            ("City",        "City"),
            ("Region/State","Region"),
            ("Country",     "Country"),
        ]):
            ttk.Label(filt, text=label).grid(row=0, column=col, padx=4, sticky="w")
            ent = ttk.Entry(filt, width=16)
            ent.grid(row=1, column=col, padx=4, pady=2)
            ent.bind("<Return>", lambda _e: self.run_search())
            self.fields[key] = ent

        btns = ttk.Frame(filt)
        btns.grid(row=1, column=6, padx=(20, 0))
        ttk.Button(btns, text="Search",   command=self.run_search).pack(side="left", padx=2)
        ttk.Button(btns, text="Show All", command=self.show_all).pack(side="left", padx=2)
        ttk.Button(btns, text="Clear",    command=self.clear_filters).pack(side="left", padx=2)

        results = ttk.LabelFrame(main, text="Results", padding=6)
        results.pack(fill="both", expand=True, pady=(10, 0))

        cols = ("SupplierID", "CompanyName", "ContactName", "ContactTitle",
                "City", "Region", "Country", "Phone")
        widths = {"SupplierID": 70, "CompanyName": 200, "ContactName": 140,
                  "ContactTitle": 130, "City": 110, "Region": 90,
                  "Country": 100, "Phone": 130}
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

    def clear_filters(self):
        for ent in self.fields.values():
            ent.delete(0, "end")
        for r in self.tree.get_children():
            self.tree.delete(r)
        self.status.config(text="Ready.")

    def show_all(self):
        self.clear_filters()
        self.run_search()

    def run_search(self):
        clauses = []
        params = []
        for col, ent in self.fields.items():
            val = ent.get().strip()
            if val:
                if col == "SupplierID":
                    # IDs are integers - try exact match first, fall back to text
                    clauses.append("CAST(SupplierID AS TEXT) LIKE ?")
                    params.append(f"%{val}%")
                else:
                    clauses.append(f"{col} LIKE ?")
                    params.append(f"%{val}%")

        sql = """
            SELECT SupplierID, CompanyName, ContactName, ContactTitle,
                   City, Region, Country, Phone
            FROM Suppliers
        """
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY CompanyName"

        for r in self.tree.get_children():
            self.tree.delete(r)
        try:
            with sqlite3.connect(DB_FILE) as conn:
                rows = conn.execute(sql, params).fetchall()
            for r in rows:
                self.tree.insert("", "end",
                                 values=tuple(c if c is not None else "" for c in r))
            self.status.config(text=f"{len(rows)} supplier(s) found.")
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))


def main():
    root = tk.Tk()
    SupplierQueryApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
