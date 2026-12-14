"""
employees_query.py
------------------
Tkinter GUI to query the Employees table by:
  - EmployeeID, Name (first/last), Title, HireDate, or Notes

HireDate filter accepts YYYY-MM-DD and matches employees hired on/after.
Notes uses partial-text search (great for finding skills, languages, etc.).

Usage:
    python employees_query.py
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "northwind.db"


class EmployeesQueryApp:
    def __init__(self, root):
        self.root = root
        if isinstance(root, (tk.Tk, tk.Toplevel)):
            self.root.title("Northwind - Employees Query")
            self.root.geometry("1150x650")

        self._build_ui()

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        filt = ttk.LabelFrame(main, text="Search filters (leave blank to ignore)",
                              padding=10)
        filt.pack(fill="x")

        ttk.Label(filt, text="Employee ID").grid(row=0, column=0, padx=4, sticky="w")
        self.id_ent = ttk.Entry(filt, width=12)
        self.id_ent.grid(row=1, column=0, padx=4, pady=2)
        self.id_ent.bind("<Return>", lambda _e: self.run_search())

        ttk.Label(filt, text="Name (first or last)").grid(row=0, column=1, padx=4, sticky="w")
        self.name_ent = ttk.Entry(filt, width=20)
        self.name_ent.grid(row=1, column=1, padx=4, pady=2)
        self.name_ent.bind("<Return>", lambda _e: self.run_search())

        ttk.Label(filt, text="Title").grid(row=0, column=2, padx=4, sticky="w")
        self.title_ent = ttk.Entry(filt, width=22)
        self.title_ent.grid(row=1, column=2, padx=4, pady=2)
        self.title_ent.bind("<Return>", lambda _e: self.run_search())

        ttk.Label(filt, text="Hired on/after\n(YYYY-MM-DD)", justify="left").grid(
            row=0, column=3, padx=4, sticky="w"
        )
        self.hire_ent = ttk.Entry(filt, width=14)
        self.hire_ent.grid(row=1, column=3, padx=4, pady=2)
        self.hire_ent.bind("<Return>", lambda _e: self.run_search())

        ttk.Label(filt, text="Notes contain").grid(row=0, column=4, padx=4, sticky="w")
        self.notes_ent = ttk.Entry(filt, width=22)
        self.notes_ent.grid(row=1, column=4, padx=4, pady=2)
        self.notes_ent.bind("<Return>", lambda _e: self.run_search())

        btns = ttk.Frame(filt)
        btns.grid(row=1, column=5, padx=(20, 0))
        ttk.Button(btns, text="Search",   command=self.run_search).pack(side="left", padx=2)
        ttk.Button(btns, text="Show All", command=self.show_all).pack(side="left", padx=2)
        ttk.Button(btns, text="Clear",    command=self.clear_filters).pack(side="left", padx=2)

        # ---- Results split: list on top, notes preview below ----
        body = ttk.Frame(main)
        body.pack(fill="both", expand=True, pady=(10, 0))

        results = ttk.LabelFrame(body, text="Results (click for full notes)", padding=6)
        results.pack(fill="both", expand=True)

        cols = ("EmployeeID", "Name", "Title", "HireDate", "City", "Country", "NotePreview")
        widths = {"EmployeeID": 70, "Name": 160, "Title": 200, "HireDate": 90,
                  "City": 100, "Country": 90, "NotePreview": 350}
        self.tree = ttk.Treeview(results, columns=cols, show="headings", height=12)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=widths.get(c, 100), anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)

        sb = ttk.Scrollbar(results, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<<TreeviewSelect>>", self._show_notes)

        notes_frame = ttk.LabelFrame(body, text="Full notes for selected employee", padding=6)
        notes_frame.pack(fill="x", pady=(8, 0))
        self.notes_text = tk.Text(notes_frame, height=6, wrap="word")
        self.notes_text.pack(fill="x")
        self.notes_text.config(state="disabled")

        self.status = ttk.Label(main, text="Ready.", anchor="w", relief="sunken")
        self.status.pack(fill="x", pady=(6, 0))

    # ------------------------------------------------------------------
    def clear_filters(self):
        for ent in (self.id_ent, self.name_ent, self.title_ent,
                    self.hire_ent, self.notes_ent):
            ent.delete(0, "end")
        for r in self.tree.get_children():
            self.tree.delete(r)
        self._set_notes("")
        self.status.config(text="Ready.")

    def show_all(self):
        self.clear_filters()
        self.run_search()

    def _set_notes(self, text):
        self.notes_text.config(state="normal")
        self.notes_text.delete("1.0", "end")
        self.notes_text.insert("1.0", text or "")
        self.notes_text.config(state="disabled")

    def _show_notes(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        emp_id = self.tree.item(sel[0])["values"][0]
        try:
            with sqlite3.connect(DB_FILE) as conn:
                row = conn.execute(
                    "SELECT Notes FROM Employees WHERE EmployeeID = ?", (emp_id,)
                ).fetchone()
            self._set_notes(row[0] if row else "")
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))

    def run_search(self):
        clauses = []
        params = []

        eid = self.id_ent.get().strip()
        if eid:
            try:
                clauses.append("EmployeeID = ?")
                params.append(int(eid))
            except ValueError:
                messagebox.showwarning("Invalid", "Employee ID must be a number.")
                return

        name = self.name_ent.get().strip()
        if name:
            clauses.append("(FirstName LIKE ? OR LastName LIKE ?)")
            params.extend([f"%{name}%", f"%{name}%"])

        title = self.title_ent.get().strip()
        if title:
            clauses.append("Title LIKE ?")
            params.append(f"%{title}%")

        hire = self.hire_ent.get().strip()
        if hire:
            clauses.append("date(HireDate) >= date(?)")
            params.append(hire)

        notes = self.notes_ent.get().strip()
        if notes:
            clauses.append("Notes LIKE ?")
            params.append(f"%{notes}%")

        sql = """
            SELECT EmployeeID, FirstName || ' ' || LastName, Title, HireDate,
                   City, Country, Notes
            FROM Employees
        """
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY LastName, FirstName"

        for r in self.tree.get_children():
            self.tree.delete(r)
        self._set_notes("")

        try:
            with sqlite3.connect(DB_FILE) as conn:
                rows = conn.execute(sql, params).fetchall()
            for r in rows:
                eid, full_name, title, hire, city, country, notes = r
                preview = (notes[:80] + "...") if notes and len(notes) > 80 else (notes or "")
                hire_disp = hire.split(" ")[0] if hire else ""
                self.tree.insert("", "end",
                                 values=(eid, full_name, title or "",
                                         hire_disp, city or "", country or "",
                                         preview))
            self.status.config(text=f"{len(rows)} employee(s) found.")
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", str(e))


def main():
    root = tk.Tk()
    EmployeesQueryApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
