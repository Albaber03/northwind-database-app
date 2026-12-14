"""
main_app.py
-----------
Main Northwind application. Brings all six screens together in one window
using a tabbed interface (notebook).

Tabs:
  - Customers (add/update/delete)
  - Products  (add/update/delete)
  - Customer Search
  - Orders Search
  - Supplier Search
  - Employee Search

Each tab is loaded lazily — its UI builds the first time you click on it.
This keeps startup fast even though several tabs run their own SELECTs.

Run after load_database.py has built northwind.db.

Usage:
    python main_app.py
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox

# Import the App classes from the existing files
from customer_gui     import CustomerApp
from product_gui      import ProductApp
from customer_query   import CustomerQueryApp
from orders_query     import OrdersQueryApp
from supplier_query   import SupplierQueryApp
from employees_query  import EmployeesQueryApp

DB_FILE = "northwind.db"


class NorthwindMainApp:
    # (tab label, App class, attribute name to remember the instance)
    TABS = [
        ("Customers",       CustomerApp,        "customer_app"),
        ("Products",        ProductApp,         "product_app"),
        ("Customer Search", CustomerQueryApp,   "customer_query"),
        ("Orders Search",   OrdersQueryApp,     "orders_query"),
        ("Supplier Search", SupplierQueryApp,   "supplier_query"),
        ("Employee Search", EmployeesQueryApp,  "employees_query"),
    ]

    def __init__(self, root):
        self.root = root
        self.root.title("Northwind Database - Main Application")
        self.root.geometry("1250x720")

        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self):
        # --- top banner ---
        banner = ttk.Frame(self.root, padding=(10, 8))
        banner.pack(fill="x")
        ttk.Label(
            banner,
            text="Northwind Database",
            font=("TkDefaultFont", 14, "bold"),
        ).pack(side="left")
        ttk.Label(
            banner,
            text="  |  CSC221 Spring 2026",
            foreground="gray",
        ).pack(side="left")
        ttk.Button(banner, text="Quit", command=self.root.destroy).pack(side="right")

        ttk.Separator(self.root, orient="horizontal").pack(fill="x")

        # --- notebook (tabs) ---
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)

        # Each tab gets a placeholder frame; we build the real screen on first click
        self._tab_frames = []
        self._tab_built = []
        for label, _cls, _attr in self.TABS:
            frame = ttk.Frame(self.notebook)
            self.notebook.add(frame, text=label)
            self._tab_frames.append(frame)
            self._tab_built.append(False)

        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        # status bar
        self.status = ttk.Label(self.root, text="Ready.", anchor="w", relief="sunken")
        self.status.pack(fill="x", side="bottom")

        # Build the first tab now so the window isn't empty on launch
        self._build_tab(0)

    # ------------------------------------------------------------------
    def _on_tab_changed(self, _event):
        idx = self.notebook.index(self.notebook.select())
        self._build_tab(idx)

    def _build_tab(self, idx):
        if self._tab_built[idx]:
            return
        label, cls, attr = self.TABS[idx]
        frame = self._tab_frames[idx]
        try:
            instance = cls(frame)
            setattr(self, attr, instance)
            self._tab_built[idx] = True
            self.status.config(text=f"Loaded: {label}")
        except Exception as e:
            messagebox.showerror(
                "Error loading screen",
                f"Could not build the '{label}' screen:\n\n{e}"
            )
            self.status.config(text=f"Failed to load: {label}")


# ----------------------------------------------------------------------
def main():
    if not os.path.isfile(DB_FILE):
        # Show a friendly message instead of a cryptic SQLite error
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Database Not Found",
            f"'{DB_FILE}' does not exist in the current folder.\n\n"
            "Please run load_database.py first to create the database."
        )
        sys.exit(1)

    root = tk.Tk()
    NorthwindMainApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
