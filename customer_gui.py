"""
customer_gui.py
---------------
Tkinter GUI to add, update, and delete records in the Customers table.

Run after load_database.py has built northwind.db.

Usage:
    python customer_gui.py
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "northwind.db"

FIELDS = [
    ("CustomerID",   "Customer ID",   True),   # primary key, required
    ("CompanyName",  "Company Name",  True),
    ("ContactName",  "Contact Name",  False),
    ("ContactTitle", "Contact Title", False),
    ("Address",      "Address",       False),
    ("City",         "City",          False),
    ("Region",       "Region",        False),
    ("PostalCode",   "Postal Code",   False),
    ("Country",      "Country",       False),
    ("Phone",        "Phone",         False),
    ("Fax",          "Fax",           False),
]


class CustomerApp:
    def __init__(self, root):
        self.root = root
        # Only set window title/size if we're the top-level window
        if isinstance(root, (tk.Tk, tk.Toplevel)):
            self.root.title("Northwind - Customer Maintenance")
            self.root.geometry("950x600")

        self.entries = {}
        self._build_ui()
        self._refresh_list()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        # ---- Left: form ----
        form = ttk.LabelFrame(main, text="Customer Details", padding=10)
        form.pack(side="left", fill="y", padx=(0, 10))

        for i, (col, label, required) in enumerate(FIELDS):
            text = label + (" *" if required else "")
            ttk.Label(form, text=text).grid(row=i, column=0, sticky="w", pady=2)
            ent = ttk.Entry(form, width=32)
            ent.grid(row=i, column=1, pady=2, padx=(8, 0))
            self.entries[col] = ent

        ttk.Label(form, text="* required", foreground="gray").grid(
            row=len(FIELDS), column=0, columnspan=2, sticky="w", pady=(4, 8)
        )

        # ---- Buttons ----
        btns = ttk.Frame(form)
        btns.grid(row=len(FIELDS) + 1, column=0, columnspan=2, pady=4, sticky="ew")
        ttk.Button(btns, text="Add",    command=self.add_record).pack(side="left", padx=2)
        ttk.Button(btns, text="Update", command=self.update_record).pack(side="left", padx=2)
        ttk.Button(btns, text="Delete", command=self.delete_record).pack(side="left", padx=2)
        ttk.Button(btns, text="Clear",  command=self.clear_form).pack(side="left", padx=2)

        # ---- Right: list ----
        list_frame = ttk.LabelFrame(main, text="Customers (click a row to load)", padding=10)
        list_frame.pack(side="right", fill="both", expand=True)

        cols = ("CustomerID", "CompanyName", "ContactName", "City", "Country")
        self.tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=22)
        widths = {"CustomerID": 80, "CompanyName": 220, "ContactName": 150,
                  "City": 110, "Country": 100}
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=widths.get(c, 120), anchor="w")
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

    def _refresh_list(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            with self._connect() as conn:
                cur = conn.cursor()
                cur.execute("""
                    SELECT CustomerID, CompanyName, ContactName, City, Country
                    FROM Customers
                    ORDER BY CustomerID
                """)
                for r in cur.fetchall():
                    self.tree.insert("", "end", values=r)
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Could not load customers:\n{e}")

    # ------------------------------------------------------------------
    # Form helpers
    # ------------------------------------------------------------------
    def _get_form(self):
        return {col: self.entries[col].get().strip() for col, _, _ in FIELDS}

    def _set_form(self, data):
        for col, _, _ in FIELDS:
            self.entries[col].delete(0, "end")
            val = data.get(col)
            if val is not None:
                self.entries[col].insert(0, str(val))

    def clear_form(self):
        for col, _, _ in FIELDS:
            self.entries[col].delete(0, "end")
        self.tree.selection_remove(self.tree.selection())

    def _on_select(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        cid = self.tree.item(sel[0])["values"][0]
        try:
            with self._connect() as conn:
                conn.row_factory = sqlite3.Row
                row = conn.execute(
                    "SELECT * FROM Customers WHERE CustomerID = ?", (cid,)
                ).fetchone()
            if row:
                self._set_form(dict(row))
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))

    def _validate(self, data, require_pk=True):
        for col, label, required in FIELDS:
            if required and not data.get(col):
                if col == "CustomerID" and not require_pk:
                    continue
                messagebox.showwarning("Missing Field", f"'{label}' is required.")
                return False
        if data.get("CustomerID") and len(data["CustomerID"]) > 5:
            messagebox.showwarning("Invalid ID",
                                   "CustomerID must be 5 characters or fewer.")
            return False
        return True

    # ------------------------------------------------------------------
    # CRUD actions
    # ------------------------------------------------------------------
    def add_record(self):
        data = self._get_form()
        if not self._validate(data):
            return
        cols = [c for c, _, _ in FIELDS]
        vals = [data[c] or None for c in cols]
        sql = f"INSERT INTO Customers ({','.join(cols)}) VALUES ({','.join(['?']*len(cols))})"
        try:
            with self._connect() as conn:
                conn.execute(sql, vals)
            messagebox.showinfo("Success", f"Customer '{data['CustomerID']}' added.")
            self._refresh_list()
            self.clear_form()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate",
                                 f"CustomerID '{data['CustomerID']}' already exists.")
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))

    def update_record(self):
        data = self._get_form()
        if not data["CustomerID"]:
            messagebox.showwarning("Missing ID",
                                   "Select a customer or enter a CustomerID to update.")
            return
        if not self._validate(data):
            return
        cols = [c for c, _, _ in FIELDS if c != "CustomerID"]
        sets = ", ".join(f"{c} = ?" for c in cols)
        vals = [data[c] or None for c in cols] + [data["CustomerID"]]
        try:
            with self._connect() as conn:
                cur = conn.execute(f"UPDATE Customers SET {sets} WHERE CustomerID = ?", vals)
                if cur.rowcount == 0:
                    messagebox.showwarning("Not Found",
                                           f"No customer with ID '{data['CustomerID']}'.")
                    return
            messagebox.showinfo("Success", f"Customer '{data['CustomerID']}' updated.")
            self._refresh_list()
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))

    def delete_record(self):
        cid = self.entries["CustomerID"].get().strip()
        if not cid:
            messagebox.showwarning("Missing ID", "Select a customer to delete.")
            return
        if not messagebox.askyesno("Confirm Delete",
                                   f"Delete customer '{cid}'?\nThis cannot be undone."):
            return
        try:
            with self._connect() as conn:
                # Check for orders that reference this customer
                ref = conn.execute(
                    "SELECT COUNT(*) FROM Orders WHERE CustomerID = ?", (cid,)
                ).fetchone()[0]
                if ref:
                    if not messagebox.askyesno(
                        "Has Orders",
                        f"Customer '{cid}' has {ref} order(s) on file.\n"
                        "Delete anyway? (Orders will keep the ID but lose the link.)"
                    ):
                        return
                cur = conn.execute("DELETE FROM Customers WHERE CustomerID = ?", (cid,))
                if cur.rowcount == 0:
                    messagebox.showwarning("Not Found", f"No customer with ID '{cid}'.")
                    return
            messagebox.showinfo("Deleted", f"Customer '{cid}' deleted.")
            self._refresh_list()
            self.clear_form()
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))


def main():
    root = tk.Tk()
    CustomerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
