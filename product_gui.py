"""
product_gui.py
--------------
Tkinter GUI to add, update, and delete records in the Products table.

Run after load_database.py has built northwind.db.

Usage:
    python product_gui.py
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "northwind.db"


class ProductApp:
    def __init__(self, root):
        self.root = root
        if isinstance(root, (tk.Tk, tk.Toplevel)):
            self.root.title("Northwind - Product Maintenance")
            self.root.geometry("1000x600")

        self.entries = {}
        self.category_map = {}   # display_name -> CategoryID
        self.supplier_map = {}   # display_name -> SupplierID

        self._build_ui()
        self._load_lookups()
        self._refresh_list()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        # ---- Left: form ----
        form = ttk.LabelFrame(main, text="Product Details", padding=10)
        form.pack(side="left", fill="y", padx=(0, 10))

        row = 0

        ttk.Label(form, text="Product ID").grid(row=row, column=0, sticky="w", pady=2)
        self.entries["ProductID"] = ttk.Entry(form, width=32)
        self.entries["ProductID"].grid(row=row, column=1, pady=2, padx=(8, 0))
        row += 1

        ttk.Label(form, text="Product Name *").grid(row=row, column=0, sticky="w", pady=2)
        self.entries["ProductName"] = ttk.Entry(form, width=32)
        self.entries["ProductName"].grid(row=row, column=1, pady=2, padx=(8, 0))
        row += 1

        ttk.Label(form, text="Supplier").grid(row=row, column=0, sticky="w", pady=2)
        self.supplier_cb = ttk.Combobox(form, width=30, state="readonly")
        self.supplier_cb.grid(row=row, column=1, pady=2, padx=(8, 0))
        row += 1

        ttk.Label(form, text="Category").grid(row=row, column=0, sticky="w", pady=2)
        self.category_cb = ttk.Combobox(form, width=30, state="readonly")
        self.category_cb.grid(row=row, column=1, pady=2, padx=(8, 0))
        row += 1

        for label, key in [
            ("Quantity Per Unit", "QuantityPerUnit"),
            ("Unit Price",        "UnitPrice"),
            ("Units In Stock",    "UnitsInStock"),
            ("Units On Order",    "UnitsOnOrder"),
            ("Reorder Level",     "ReorderLevel"),
        ]:
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=2)
            self.entries[key] = ttk.Entry(form, width=32)
            self.entries[key].grid(row=row, column=1, pady=2, padx=(8, 0))
            row += 1

        # Discontinued is a checkbox
        ttk.Label(form, text="Discontinued").grid(row=row, column=0, sticky="w", pady=2)
        self.discontinued_var = tk.IntVar()
        ttk.Checkbutton(form, variable=self.discontinued_var).grid(
            row=row, column=1, sticky="w", padx=(8, 0)
        )
        row += 1

        ttk.Label(form, text="* required", foreground="gray").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(4, 8)
        )
        row += 1

        btns = ttk.Frame(form)
        btns.grid(row=row, column=0, columnspan=2, pady=4, sticky="ew")
        ttk.Button(btns, text="Add",    command=self.add_record).pack(side="left", padx=2)
        ttk.Button(btns, text="Update", command=self.update_record).pack(side="left", padx=2)
        ttk.Button(btns, text="Delete", command=self.delete_record).pack(side="left", padx=2)
        ttk.Button(btns, text="Clear",  command=self.clear_form).pack(side="left", padx=2)

        # ---- Right: list ----
        list_frame = ttk.LabelFrame(main, text="Products (click a row to load)", padding=10)
        list_frame.pack(side="right", fill="both", expand=True)

        cols = ("ProductID", "ProductName", "Category", "Supplier",
                "UnitPrice", "InStock", "Disc")
        self.tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=22)
        widths = {"ProductID": 70, "ProductName": 200, "Category": 110,
                  "Supplier": 170, "UnitPrice": 70, "InStock": 60, "Disc": 50}
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=widths.get(c, 100), anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)

        sb = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    # ------------------------------------------------------------------
    # DB helpers
    # ------------------------------------------------------------------
    def _connect(self):
        return sqlite3.connect(DB_FILE)

    def _load_lookups(self):
        try:
            with self._connect() as conn:
                self.category_map = {"": None}
                for cid, name in conn.execute(
                    "SELECT CategoryID, CategoryName FROM Categories ORDER BY CategoryName"
                ):
                    self.category_map[f"{name} (#{cid})"] = cid

                self.supplier_map = {"": None}
                for sid, name in conn.execute(
                    "SELECT SupplierID, CompanyName FROM Suppliers ORDER BY CompanyName"
                ):
                    self.supplier_map[f"{name} (#{sid})"] = sid

            self.category_cb["values"] = list(self.category_map.keys())
            self.supplier_cb["values"] = list(self.supplier_map.keys())
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Could not load lookups:\n{e}")

    def _refresh_list(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            with self._connect() as conn:
                cur = conn.execute("""
                    SELECT p.ProductID, p.ProductName, c.CategoryName, s.CompanyName,
                           p.UnitPrice, p.UnitsInStock, p.Discontinued
                    FROM Products p
                    LEFT JOIN Categories c ON p.CategoryID = c.CategoryID
                    LEFT JOIN Suppliers  s ON p.SupplierID = s.SupplierID
                    ORDER BY p.ProductID
                """)
                for r in cur.fetchall():
                    pid, name, cat, sup, price, stock, disc = r
                    price_str = f"${price:.2f}" if price is not None else ""
                    disc_str = "Yes" if disc else "No"
                    self.tree.insert("", "end",
                                     values=(pid, name, cat or "", sup or "",
                                             price_str, stock or 0, disc_str))
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Could not load products:\n{e}")

    # ------------------------------------------------------------------
    # Form helpers
    # ------------------------------------------------------------------
    def _key_for_value(self, mapping, value):
        for k, v in mapping.items():
            if v == value:
                return k
        return ""

    def _set_form(self, row):
        for key in ("ProductID", "ProductName", "QuantityPerUnit", "UnitPrice",
                    "UnitsInStock", "UnitsOnOrder", "ReorderLevel"):
            self.entries[key].delete(0, "end")
            val = row[key]
            if val is not None:
                self.entries[key].insert(0, str(val))
        self.category_cb.set(self._key_for_value(self.category_map, row["CategoryID"]))
        self.supplier_cb.set(self._key_for_value(self.supplier_map, row["SupplierID"]))
        self.discontinued_var.set(1 if row["Discontinued"] else 0)

    def clear_form(self):
        for ent in self.entries.values():
            ent.delete(0, "end")
        self.category_cb.set("")
        self.supplier_cb.set("")
        self.discontinued_var.set(0)
        self.tree.selection_remove(self.tree.selection())

    def _on_select(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        pid = self.tree.item(sel[0])["values"][0]
        try:
            with self._connect() as conn:
                conn.row_factory = sqlite3.Row
                row = conn.execute(
                    "SELECT * FROM Products WHERE ProductID = ?", (pid,)
                ).fetchone()
            if row:
                self._set_form(row)
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))

    def _gather_form(self, require_pk):
        name = self.entries["ProductName"].get().strip()
        if not name:
            messagebox.showwarning("Missing Field", "'Product Name' is required.")
            return None

        pid_str = self.entries["ProductID"].get().strip()
        pid = None
        if pid_str:
            try:
                pid = int(pid_str)
            except ValueError:
                messagebox.showwarning("Invalid", "Product ID must be a whole number.")
                return None
        elif require_pk:
            messagebox.showwarning("Missing ID", "Select a product or enter a Product ID.")
            return None

        # Numeric fields - optional but must parse if present
        def parse_num(key, label, kind=float):
            s = self.entries[key].get().strip()
            if not s:
                return None
            try:
                return kind(s)
            except ValueError:
                messagebox.showwarning("Invalid", f"'{label}' must be a number.")
                return "ERR"

        unit_price = parse_num("UnitPrice", "Unit Price", float)
        if unit_price == "ERR": return None
        in_stock = parse_num("UnitsInStock", "Units In Stock", int)
        if in_stock == "ERR": return None
        on_order = parse_num("UnitsOnOrder", "Units On Order", int)
        if on_order == "ERR": return None
        reorder = parse_num("ReorderLevel", "Reorder Level", int)
        if reorder == "ERR": return None

        return {
            "ProductID":       pid,
            "ProductName":     name,
            "SupplierID":      self.supplier_map.get(self.supplier_cb.get()),
            "CategoryID":      self.category_map.get(self.category_cb.get()),
            "QuantityPerUnit": self.entries["QuantityPerUnit"].get().strip() or None,
            "UnitPrice":       unit_price,
            "UnitsInStock":    in_stock,
            "UnitsOnOrder":    on_order,
            "ReorderLevel":    reorder,
            "Discontinued":    self.discontinued_var.get(),
        }

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def add_record(self):
        data = self._gather_form(require_pk=False)
        if data is None:
            return
        cols = [c for c in data if not (c == "ProductID" and data[c] is None)]
        sql = (f"INSERT INTO Products ({','.join(cols)}) "
               f"VALUES ({','.join(['?']*len(cols))})")
        vals = [data[c] for c in cols]
        try:
            with self._connect() as conn:
                cur = conn.execute(sql, vals)
                new_id = data["ProductID"] or cur.lastrowid
            messagebox.showinfo("Success", f"Product #{new_id} added.")
            self._refresh_list()
            self.clear_form()
        except sqlite3.IntegrityError as e:
            messagebox.showerror("Integrity Error", str(e))
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))

    def update_record(self):
        data = self._gather_form(require_pk=True)
        if data is None:
            return
        cols = [c for c in data if c != "ProductID"]
        sets = ", ".join(f"{c} = ?" for c in cols)
        vals = [data[c] for c in cols] + [data["ProductID"]]
        try:
            with self._connect() as conn:
                cur = conn.execute(
                    f"UPDATE Products SET {sets} WHERE ProductID = ?", vals
                )
                if cur.rowcount == 0:
                    messagebox.showwarning("Not Found",
                                           f"No product with ID {data['ProductID']}.")
                    return
            messagebox.showinfo("Success", f"Product #{data['ProductID']} updated.")
            self._refresh_list()
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))

    def delete_record(self):
        pid_str = self.entries["ProductID"].get().strip()
        if not pid_str:
            messagebox.showwarning("Missing ID", "Select a product to delete.")
            return
        try:
            pid = int(pid_str)
        except ValueError:
            messagebox.showwarning("Invalid", "Product ID must be a number.")
            return
        if not messagebox.askyesno("Confirm Delete", f"Delete product #{pid}?"):
            return
        try:
            with self._connect() as conn:
                ref = conn.execute(
                    "SELECT COUNT(*) FROM OrderDetails WHERE ProductID = ?", (pid,)
                ).fetchone()[0]
                if ref:
                    if not messagebox.askyesno(
                        "Has Orders",
                        f"Product #{pid} appears on {ref} order line(s).\n"
                        "Delete anyway?"
                    ):
                        return
                cur = conn.execute("DELETE FROM Products WHERE ProductID = ?", (pid,))
                if cur.rowcount == 0:
                    messagebox.showwarning("Not Found", f"No product with ID {pid}.")
                    return
            messagebox.showinfo("Deleted", f"Product #{pid} deleted.")
            self._refresh_list()
            self.clear_form()
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))


def main():
    root = tk.Tk()
    ProductApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
