# ============================================================
# Name         : Swapna D N
# Register No  : 25PG00198
# Project No   : 44
# Project      : Freelance Consultant Project Milestone & Invoice Tracker
# Domain       : Professional Services
# Technologies : Python, Tkinter, tkcalendar, SQLite
# ============================================================

# main.py
# Freelance Consultant Project Milestone & Invoice Tracker
# Step 8: Forest & Gold theme + Clients, Projects and Milestones tabs (full CRUD + validation)

import re
import sqlite3
import tkinter as tk
from datetime import datetime, date
from tkinter import ttk, messagebox

from tkcalendar import DateEntry

from database import create_tables, get_connection

# ---------- Color palette (Forest & Gold) ----------
C = {
    "header": "#14352A", "subtitle": "#E7D9A8",
    "accent": "#8A6508", "accent_hover": "#6E5006",
    "bg": "#F5F1E8", "stripe": "#EFE8D6", "card": "#FFFFFF",
    "text": "#1F2937",
    "danger": "#B91C1C", "danger_hover": "#991B1B",
}

CURRENCIES = ["INR", "USD", "EUR", "GBP", "AED"]
PROJECT_STATUSES = ["Planning", "Development", "In Review", "Completed"]
MILESTONE_STATUSES = ["Pending", "In Progress", "Completed"]
EMAIL_PATTERN = r"^[\w\.-]+@[\w\.-]+\.\w+$"   # simple email regex


class TrackerApp:
    """Main application class. Holds the window and all widgets."""

    def __init__(self, root):
        self.root = root
        self.root.title("Freelance Consultant Project Milestone & Invoice Tracker")
        self.root.geometry("1180x720")
        self.root.minsize(1000, 650)
        self.root.configure(bg=C["bg"])

        self.selected_client_id = None    # row chosen in the Clients table
        self.selected_project_id = None   # row chosen in the Projects table
        self.client_map = {}              # "Rahul (ID 1)" -> 1
        self.selected_milestone_id = None  # row chosen in the Milestones table
        self.project_map = {}             # "Website (ID 2)" -> 2

        self.setup_styles()
        self.build_header()
        self.build_tabs()
        self.build_clients_tab()
        self.load_clients()
        self.build_projects_tab()
        self.refresh_client_choices()
        self.load_projects()
        self.build_milestones_tab()
        self.refresh_project_choices()
        self.load_milestones()

    # ------------------------------------------------------------------
    # Styles
    # ------------------------------------------------------------------
    def setup_styles(self):
        """Set colors and fonts for all ttk widgets."""
        style = ttk.Style()
        style.theme_use("clam")

        # Tabs
        style.configure("TNotebook", background=C["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", background=C["stripe"],
                        foreground=C["text"], padding=(28, 10),
                        font=("Segoe UI", 11, "bold"), borderwidth=0)
        style.map("TNotebook.Tab",
                  background=[("selected", C["accent"])],
                  foreground=[("selected", "white")])

        # Buttons
        style.configure("Accent.TButton", background=C["accent"],
                        foreground="white", font=("Segoe UI", 10, "bold"),
                        padding=(14, 9), borderwidth=0, relief="flat")
        style.map("Accent.TButton",
                  background=[("active", C["accent_hover"])],
                  foreground=[("active", "white")])

        style.configure("Success.TButton", background="#166534",
                        foreground="white", font=("Segoe UI", 10, "bold"),
                        padding=(14, 9), borderwidth=0, relief="flat")
        style.map("Success.TButton",
                  background=[("active", "#14532D")],
                  foreground=[("active", "white")])

        style.configure("Danger.TButton", background=C["danger"],
                        foreground="white", font=("Segoe UI", 10, "bold"),
                        padding=(14, 9), borderwidth=0, relief="flat")
        style.map("Danger.TButton",
                  background=[("active", C["danger_hover"])],
                  foreground=[("active", "white")])

        # Entry and Combobox
        style.configure("TEntry", fieldbackground="white", padding=6)
        style.configure("TCombobox", fieldbackground="white", padding=6)

        # Treeview (table)
        style.configure("Treeview", background="white", fieldbackground="white",
                        foreground=C["text"], rowheight=30,
                        font=("Segoe UI", 10), borderwidth=0)
        style.configure("Treeview.Heading", background=C["header"],
                        foreground="white", font=("Segoe UI", 10, "bold"),
                        padding=8, relief="flat")
        style.map("Treeview.Heading", background=[("active", C["header"])])
        style.map("Treeview",
                  background=[("selected", C["accent"])],
                  foreground=[("selected", "white")])

    # ------------------------------------------------------------------
    # Header and tabs
    # ------------------------------------------------------------------
    def build_header(self):
        """Dark green banner with a gold line under it."""
        header = tk.Frame(self.root, bg=C["header"], height=85)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Freelance Consultant Tracker",
                 bg=C["header"], fg="white",
                 font=("Segoe UI", 22, "bold")).pack(side="left", padx=(25, 15))
        tk.Label(header, text="Project Milestone & Invoice Manager",
                 bg=C["header"], fg=C["subtitle"],
                 font=("Segoe UI", 11)).pack(side="left", pady=(12, 0))

        tk.Frame(self.root, bg=C["accent"], height=4).pack(fill="x")

    def build_tabs(self):
        """Create the 3 tabs: Clients, Projects, Milestones."""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=20)

        self.clients_tab = tk.Frame(self.notebook, bg=C["bg"])
        self.projects_tab = tk.Frame(self.notebook, bg=C["bg"])
        self.milestones_tab = tk.Frame(self.notebook, bg=C["bg"])

        self.notebook.add(self.clients_tab, text="  Clients  ")
        self.notebook.add(self.projects_tab, text="  Projects  ")
        self.notebook.add(self.milestones_tab, text="  Milestones  ")

    def make_card(self, parent):
        """A white box with a soft border, used for forms and tables."""
        return tk.Frame(parent, bg=C["card"],
                        highlightbackground=C["stripe"], highlightthickness=2)

    def field_label(self, parent, text, row, column=0, columnspan=2):
        """Helper: a bold label inside a form card."""
        tk.Label(parent, text=text, bg=C["card"], fg=C["text"],
                 font=("Segoe UI", 10, "bold")).grid(
                     row=row, column=column, columnspan=columnspan,
                     sticky="w", padx=20)

    def add_field(self, parent, label, variable, row):
        """Helper: one Label (on top) + one Entry (below)."""
        self.field_label(parent, label, row)
        ttk.Entry(parent, textvariable=variable, width=34).grid(
            row=row + 1, column=0, columnspan=2, padx=20,
            pady=(2, 8), sticky="we")

    # ------------------------------------------------------------------
    # Database helper (used by every tab)
    # ------------------------------------------------------------------
    def run_query(self, sql, params=(), fetch=False):
        """Run one SQL command safely using ? placeholders (parameterized).
        Returns rows if fetch=True, True if OK, or None if an error happened."""
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(sql, params)
            rows = cur.fetchall() if fetch else True
            conn.commit()
            conn.close()
            return rows
        except sqlite3.Error as err:
            messagebox.showerror("Database Error", f"Something went wrong:\n{err}")
            return None

    # ==================================================================
    # CLIENTS TAB
    # ==================================================================
    def build_clients_tab(self):
        """Left: form card. Right: table card."""
        # ---------- Left card: form ----------
        form = self.make_card(self.clients_tab)
        form.pack(side="left", fill="y", padx=(15, 8), pady=15)

        tk.Label(form, text="Client Details", bg=C["card"], fg=C["accent"],
                 font=("Segoe UI", 15, "bold")).grid(
                     row=0, column=0, columnspan=2, sticky="w",
                     padx=20, pady=(18, 8))

        self.name_var = tk.StringVar()
        self.company_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.currency_var = tk.StringVar()
        self.rate_var = tk.StringVar()

        self.add_field(form, "Client Name *", self.name_var, 1)
        self.add_field(form, "Company", self.company_var, 3)
        self.add_field(form, "Email *", self.email_var, 5)

        self.field_label(form, "Currency *", 7)
        ttk.Combobox(form, textvariable=self.currency_var, values=CURRENCIES,
                     state="readonly", width=32).grid(
                         row=8, column=0, columnspan=2, padx=20,
                         pady=(2, 8), sticky="we")

        self.add_field(form, "Hourly Rate *", self.rate_var, 9)

        # Buttons
        btns = tk.Frame(form, bg=C["card"])
        btns.grid(row=11, column=0, columnspan=2, padx=20, pady=(12, 20))
        ttk.Button(btns, text="Add", style="Accent.TButton",
                   command=self.add_client).grid(row=0, column=0, padx=4, pady=4)
        ttk.Button(btns, text="Update", style="Accent.TButton",
                   command=self.update_client).grid(row=0, column=1, padx=4, pady=4)
        ttk.Button(btns, text="Delete", style="Danger.TButton",
                   command=self.delete_client).grid(row=1, column=0, padx=4, pady=4)
        ttk.Button(btns, text="Clear", style="Accent.TButton",
                   command=self.clear_form).grid(row=1, column=1, padx=4, pady=4)

        # ---------- Right card: search + table ----------
        table_card = self.make_card(self.clients_tab)
        table_card.pack(side="left", fill="both", expand=True,
                        padx=(8, 15), pady=15)

        top = tk.Frame(table_card, bg=C["card"])
        top.pack(fill="x", padx=20, pady=(18, 8))
        tk.Label(top, text="All Clients", bg=C["card"], fg=C["accent"],
                 font=("Segoe UI", 15, "bold")).pack(side="left")

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.load_clients())
        ttk.Entry(top, textvariable=self.search_var, width=22).pack(side="right")
        tk.Label(top, text="Search:", bg=C["card"], fg=C["text"],
                 font=("Segoe UI", 10)).pack(side="right", padx=(0, 6))

        # Treeview with scrollbar
        wrap = tk.Frame(table_card, bg=C["card"])
        wrap.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        cols = ("id", "name", "company", "email", "currency", "rate")
        self.client_tree = ttk.Treeview(wrap, columns=cols, show="headings",
                                        selectmode="browse")
        headings = {"id": "ID", "name": "Client Name", "company": "Company",
                    "email": "Email", "currency": "Currency", "rate": "Hourly Rate"}
        widths = {"id": 50, "name": 150, "company": 140,
                  "email": 190, "currency": 80, "rate": 90}
        for col in cols:
            self.client_tree.heading(col, text=headings[col])
            self.client_tree.column(col, width=widths[col], anchor="w")

        scroll = ttk.Scrollbar(wrap, orient="vertical",
                               command=self.client_tree.yview)
        self.client_tree.configure(yscrollcommand=scroll.set)
        self.client_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        # Striped rows
        self.client_tree.tag_configure("even", background=C["stripe"])
        self.client_tree.tag_configure("odd", background="white")

        # When a row is clicked, load it into the form
        self.client_tree.bind("<<TreeviewSelect>>", self.on_client_select)

        self.count_label = tk.Label(table_card, text="", bg=C["card"],
                                    fg=C["text"], font=("Segoe UI", 10))
        self.count_label.pack(anchor="w", padx=20, pady=(0, 14))

    def load_clients(self):
        """READ: fill the table with clients (filtered by the search box)."""
        term = f"%{self.search_var.get().strip()}%"
        rows = self.run_query(
            "SELECT client_id, client_name, company, email, currency, hourly_rate "
            "FROM clients WHERE client_name LIKE ? OR company LIKE ? "
            "OR email LIKE ? OR currency LIKE ? "
            "ORDER BY client_id DESC",
            (term, term, term, term), fetch=True)
        if rows is None:
            return

        self.client_tree.delete(*self.client_tree.get_children())
        for i, r in enumerate(rows):
            rate = f"{r[5]:.2f}" if r[5] is not None else ""
            tag = "even" if i % 2 == 0 else "odd"
            # iid = client_id, so we can always find the selected client
            self.client_tree.insert("", "end", iid=str(r[0]), tags=(tag,),
                                    values=(r[0], r[1], r[2] or "", r[3] or "",
                                            r[4] or "", rate))
        self.count_label.config(text=f"Total clients shown: {len(rows)}")

    def validate_client(self):
        """Check all inputs. Returns a tuple of clean values, or None if invalid."""
        name = self.name_var.get().strip()
        company = self.company_var.get().strip()
        email = self.email_var.get().strip()
        currency = self.currency_var.get().strip()
        rate_text = self.rate_var.get().strip()

        if not name:
            messagebox.showerror("Validation Error", "Client name cannot be empty.")
            return None
        if not email:
            messagebox.showerror("Validation Error", "Email cannot be empty.")
            return None
        if not re.match(EMAIL_PATTERN, email):
            messagebox.showerror("Validation Error",
                                 "Please enter a valid email (example: name@gmail.com).")
            return None
        if not currency:
            messagebox.showerror("Validation Error", "Please select a currency.")
            return None
        try:
            rate = float(rate_text)
        except ValueError:
            messagebox.showerror("Validation Error", "Hourly rate must be a number.")
            return None
        if rate <= 0:
            messagebox.showerror("Validation Error",
                                 "Hourly rate must be greater than 0.")
            return None

        return name, company, email, currency, rate

    def add_client(self):
        """CREATE: insert a new client."""
        data = self.validate_client()
        if data is None:
            return
        ok = self.run_query(
            "INSERT INTO clients (client_name, company, email, currency, hourly_rate) "
            "VALUES (?, ?, ?, ?, ?)", data)
        if ok:
            messagebox.showinfo("Success", "Client added successfully!")
            self.clear_form()
            self.load_clients()
            self.refresh_client_choices()

    def update_client(self):
        """UPDATE: save changes to the selected client."""
        if self.selected_client_id is None:
            messagebox.showwarning("No Selection",
                                   "Please click a client in the table first.")
            return
        data = self.validate_client()
        if data is None:
            return
        ok = self.run_query(
            "UPDATE clients SET client_name=?, company=?, email=?, currency=?, "
            "hourly_rate=? WHERE client_id=?",
            data + (self.selected_client_id,))
        if ok:
            messagebox.showinfo("Success", "Client updated successfully!")
            self.clear_form()
            self.load_clients()
            self.refresh_client_choices()
            self.load_projects()

    def delete_client(self):
        """DELETE: remove the selected client (after confirmation)."""
        if self.selected_client_id is None:
            messagebox.showwarning("No Selection",
                                   "Please click a client in the table first.")
            return
        sure = messagebox.askyesno(
            "Confirm Delete",
            "Delete this client?\nTheir projects and milestones will also be deleted.")
        if not sure:
            return
        ok = self.run_query("DELETE FROM clients WHERE client_id=?",
                            (self.selected_client_id,))
        if ok:
            messagebox.showinfo("Deleted", "Client deleted successfully.")
            self.clear_form()
            self.load_clients()
            self.refresh_client_choices()
            self.load_projects()

    def on_client_select(self, event):
        """When a table row is clicked, copy its data into the form."""
        selection = self.client_tree.selection()
        if not selection:
            return
        self.selected_client_id = int(selection[0])
        rows = self.run_query(
            "SELECT client_name, company, email, currency, hourly_rate "
            "FROM clients WHERE client_id=?",
            (self.selected_client_id,), fetch=True)
        if rows:
            name, company, email, currency, rate = rows[0]
            self.name_var.set(name)
            self.company_var.set(company or "")
            self.email_var.set(email or "")
            self.currency_var.set(currency or "")
            self.rate_var.set("" if rate is None else rate)

    def clear_form(self):
        """Empty the form and forget the selected row."""
        self.selected_client_id = None
        for var in (self.name_var, self.company_var, self.email_var,
                    self.currency_var, self.rate_var):
            var.set("")
        if self.client_tree.selection():
            self.client_tree.selection_remove(self.client_tree.selection())

    # ==================================================================
    # PROJECTS TAB
    # ==================================================================
    def build_projects_tab(self):
        """Left: form card. Right: table card."""
        # ---------- Left card: form ----------
        form = self.make_card(self.projects_tab)
        form.pack(side="left", fill="y", padx=(15, 8), pady=15)

        tk.Label(form, text="Project Details", bg=C["card"], fg=C["accent"],
                 font=("Segoe UI", 15, "bold")).grid(
                     row=0, column=0, columnspan=2, sticky="w",
                     padx=20, pady=(18, 8))

        self.p_client_var = tk.StringVar()
        self.p_name_var = tk.StringVar()
        self.p_budget_var = tk.StringVar()
        self.p_status_var = tk.StringVar()

        # Client dropdown (foreign key)
        self.field_label(form, "Client *", 1)
        self.p_client_combo = ttk.Combobox(form, textvariable=self.p_client_var,
                                           state="readonly", width=32)
        self.p_client_combo.grid(row=2, column=0, columnspan=2, padx=20,
                                 pady=(2, 8), sticky="we")

        self.add_field(form, "Project Name *", self.p_name_var, 3)
        self.add_field(form, "Total Budget *", self.p_budget_var, 5)

        # Start date and deadline side by side (calendar pickers)
        self.field_label(form, "Start Date *", 7, column=0, columnspan=1)
        self.field_label(form, "Deadline *", 7, column=1, columnspan=1)
        self.p_start = DateEntry(form, date_pattern="yyyy-mm-dd", width=13,
                                 background=C["header"], foreground="white",
                                 borderwidth=1)
        self.p_start.grid(row=8, column=0, padx=(20, 4), pady=(2, 8), sticky="we")
        self.p_deadline = DateEntry(form, date_pattern="yyyy-mm-dd", width=13,
                                    background=C["header"], foreground="white",
                                    borderwidth=1)
        self.p_deadline.grid(row=8, column=1, padx=(4, 20), pady=(2, 8), sticky="we")

        # Project status dropdown
        self.field_label(form, "Project Status *", 9)
        ttk.Combobox(form, textvariable=self.p_status_var,
                     values=PROJECT_STATUSES, state="readonly",
                     width=32).grid(row=10, column=0, columnspan=2, padx=20,
                                    pady=(2, 8), sticky="we")

        # Buttons
        btns = tk.Frame(form, bg=C["card"])
        btns.grid(row=11, column=0, columnspan=2, padx=20, pady=(8, 18))
        ttk.Button(btns, text="Add", style="Accent.TButton",
                   command=self.add_project).grid(row=0, column=0, padx=4, pady=4)
        ttk.Button(btns, text="Update", style="Accent.TButton",
                   command=self.update_project).grid(row=0, column=1, padx=4, pady=4)
        ttk.Button(btns, text="Delete", style="Danger.TButton",
                   command=self.delete_project).grid(row=1, column=0, padx=4, pady=4)
        ttk.Button(btns, text="Clear", style="Accent.TButton",
                   command=self.clear_project_form).grid(row=1, column=1, padx=4, pady=4)

        # ---------- Right card: search + table ----------
        table_card = self.make_card(self.projects_tab)
        table_card.pack(side="left", fill="both", expand=True,
                        padx=(8, 15), pady=15)

        top = tk.Frame(table_card, bg=C["card"])
        top.pack(fill="x", padx=20, pady=(18, 8))
        tk.Label(top, text="All Projects", bg=C["card"], fg=C["accent"],
                 font=("Segoe UI", 15, "bold")).pack(side="left")

        self.p_search_var = tk.StringVar()
        self.p_search_var.trace_add("write", lambda *args: self.load_projects())
        ttk.Entry(top, textvariable=self.p_search_var, width=22).pack(side="right")
        tk.Label(top, text="Search:", bg=C["card"], fg=C["text"],
                 font=("Segoe UI", 10)).pack(side="right", padx=(0, 6))

        wrap = tk.Frame(table_card, bg=C["card"])
        wrap.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        cols = ("id", "client", "project", "budget", "start", "deadline", "status")
        self.project_tree = ttk.Treeview(wrap, columns=cols, show="headings",
                                         selectmode="browse")
        headings = {"id": "ID", "client": "Client", "project": "Project",
                    "budget": "Budget", "start": "Start", "deadline": "Deadline",
                    "status": "Status"}
        widths = {"id": 40, "client": 110, "project": 140, "budget": 85,
                  "start": 85, "deadline": 85, "status": 90}
        for col in cols:
            self.project_tree.heading(col, text=headings[col])
            self.project_tree.column(col, width=widths[col], anchor="w")

        scroll = ttk.Scrollbar(wrap, orient="vertical",
                               command=self.project_tree.yview)
        self.project_tree.configure(yscrollcommand=scroll.set)
        self.project_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.project_tree.tag_configure("even", background=C["stripe"])
        self.project_tree.tag_configure("odd", background="white")
        self.project_tree.tag_configure("done", foreground="#16A34A")

        self.project_tree.bind("<<TreeviewSelect>>", self.on_project_select)

        self.p_count_label = tk.Label(table_card, text="", bg=C["card"],
                                      fg=C["text"], font=("Segoe UI", 10))
        self.p_count_label.pack(anchor="w", padx=20, pady=(0, 14))

        # Refresh the client dropdown whenever the user switches tabs
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)

    def on_tab_change(self, event):
        """Keep dropdowns and tables up to date when switching tabs."""
        self.refresh_client_choices()
        self.load_projects()
        self.refresh_project_choices()
        self.load_milestones()

    def refresh_client_choices(self):
        """READ: fill the Client dropdown from the clients table."""
        rows = self.run_query(
            "SELECT client_id, client_name FROM clients ORDER BY client_name",
            fetch=True) or []
        self.client_map = {f"{name} (ID {cid})": cid for cid, name in rows}
        self.p_client_combo["values"] = list(self.client_map.keys())
        # If the chosen client no longer exists, clear the selection
        if self.p_client_var.get() not in self.client_map:
            self.p_client_var.set("")

    def load_projects(self):
        """READ: fill the table. JOIN shows the client name, not the ID."""
        term = f"%{self.p_search_var.get().strip()}%"
        rows = self.run_query(
            "SELECT p.project_id, c.client_name, p.project_name, "
            "p.total_budget, p.start_date, p.deadline, p.status "
            "FROM projects p JOIN clients c ON p.client_id = c.client_id "
            "WHERE p.project_name LIKE ? OR c.client_name LIKE ? "
            "OR p.status LIKE ? ORDER BY p.project_id DESC",
            (term, term, term), fetch=True)
        if rows is None:
            return

        self.project_tree.delete(*self.project_tree.get_children())
        for i, r in enumerate(rows):
            budget = f"{r[3]:,.2f}" if r[3] is not None else ""
            tags = ["even" if i % 2 == 0 else "odd"]
            if r[6] == "Completed":
                tags.append("done")
            self.project_tree.insert("", "end", iid=str(r[0]), tags=tuple(tags),
                                     values=(r[0], r[1], r[2], budget,
                                             r[4], r[5], r[6]))
        self.p_count_label.config(text=f"Total projects shown: {len(rows)}")

    def validate_project(self):
        """Check all inputs. Returns clean values, or None if invalid."""
        client_text = self.p_client_var.get()
        name = self.p_name_var.get().strip()
        budget_text = self.p_budget_var.get().strip()
        start = self.p_start.get().strip()
        deadline = self.p_deadline.get().strip()
        status = self.p_status_var.get().strip()

        if client_text not in self.client_map:
            messagebox.showerror("Validation Error",
                                 "Please select a client.\n"
                                 "(Add a client in the Clients tab first.)")
            return None
        if not name:
            messagebox.showerror("Validation Error", "Project name cannot be empty.")
            return None
        try:
            budget = float(budget_text)
        except ValueError:
            messagebox.showerror("Validation Error", "Total budget must be a number.")
            return None
        if budget <= 0:
            messagebox.showerror("Validation Error",
                                 "Total budget must be greater than 0.")
            return None
        try:
            start_d = datetime.strptime(start, "%Y-%m-%d")
            deadline_d = datetime.strptime(deadline, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Validation Error",
                                 "Please pick valid dates (YYYY-MM-DD).")
            return None
        if deadline_d < start_d:
            messagebox.showerror("Validation Error",
                                 "Deadline cannot be before the start date.")
            return None
        if not status:
            messagebox.showerror("Validation Error", "Please select a project status.")
            return None

        return self.client_map[client_text], name, budget, start, deadline, status

    def add_project(self):
        """CREATE: insert a new project."""
        data = self.validate_project()
        if data is None:
            return
        ok = self.run_query(
            "INSERT INTO projects (client_id, project_name, total_budget, "
            "start_date, deadline, status) VALUES (?, ?, ?, ?, ?, ?)", data)
        if ok:
            messagebox.showinfo("Success", "Project added successfully!")
            self.clear_project_form()
            self.load_projects()

    def update_project(self):
        """UPDATE: save changes to the selected project."""
        if self.selected_project_id is None:
            messagebox.showwarning("No Selection",
                                   "Please click a project in the table first.")
            return
        data = self.validate_project()
        if data is None:
            return
        ok = self.run_query(
            "UPDATE projects SET client_id=?, project_name=?, total_budget=?, "
            "start_date=?, deadline=?, status=? WHERE project_id=?",
            data + (self.selected_project_id,))
        if ok:
            messagebox.showinfo("Success", "Project updated successfully!")
            self.clear_project_form()
            self.load_projects()

    def delete_project(self):
        """DELETE: remove the selected project (after confirmation)."""
        if self.selected_project_id is None:
            messagebox.showwarning("No Selection",
                                   "Please click a project in the table first.")
            return
        sure = messagebox.askyesno(
            "Confirm Delete",
            "Delete this project?\nIts milestones will also be deleted.")
        if not sure:
            return
        ok = self.run_query("DELETE FROM projects WHERE project_id=?",
                            (self.selected_project_id,))
        if ok:
            messagebox.showinfo("Deleted", "Project deleted successfully.")
            self.clear_project_form()
            self.load_projects()

    def on_project_select(self, event):
        """When a table row is clicked, copy its data into the form."""
        selection = self.project_tree.selection()
        if not selection:
            return
        self.selected_project_id = int(selection[0])
        rows = self.run_query(
            "SELECT client_id, project_name, total_budget, start_date, "
            "deadline, status FROM projects WHERE project_id=?",
            (self.selected_project_id,), fetch=True)
        if rows:
            cid, name, budget, start, deadline, status = rows[0]
            # Find the dropdown text that belongs to this client_id
            for label, value in self.client_map.items():
                if value == cid:
                    self.p_client_var.set(label)
            self.p_name_var.set(name)
            self.p_budget_var.set("" if budget is None else budget)
            if start:
                self.p_start.set_date(datetime.strptime(start, "%Y-%m-%d"))
            if deadline:
                self.p_deadline.set_date(datetime.strptime(deadline, "%Y-%m-%d"))
            self.p_status_var.set(status or "")

    def clear_project_form(self):
        """Empty the form and forget the selected row."""
        self.selected_project_id = None
        self.p_client_var.set("")
        self.p_name_var.set("")
        self.p_budget_var.set("")
        self.p_status_var.set("")
        self.p_start.set_date(datetime.today())
        self.p_deadline.set_date(datetime.today())
        if self.project_tree.selection():
            self.project_tree.selection_remove(self.project_tree.selection())


    # ==================================================================
    # MILESTONES TAB
    # ==================================================================
    def build_milestones_tab(self):
        """Left: form card. Right: summary + Milestone Tracker table."""
        # ---------- Left card: form ----------
        form = self.make_card(self.milestones_tab)
        form.pack(side="left", fill="y", padx=(15, 8), pady=15)

        tk.Label(form, text="Milestone Details", bg=C["card"], fg=C["accent"],
                 font=("Segoe UI", 15, "bold")).grid(
                     row=0, column=0, columnspan=2, sticky="w",
                     padx=20, pady=(18, 8))

        self.m_project_var = tk.StringVar()
        self.m_title_var = tk.StringVar()
        self.m_amount_var = tk.StringVar()
        self.m_status_var = tk.StringVar()

        # Project dropdown (foreign key)
        self.field_label(form, "Project *", 1)
        self.m_project_combo = ttk.Combobox(form, textvariable=self.m_project_var,
                                            state="readonly", width=32)
        self.m_project_combo.grid(row=2, column=0, columnspan=2, padx=20,
                                  pady=(2, 8), sticky="we")

        self.add_field(form, "Milestone Title *", self.m_title_var, 3)
        self.add_field(form, "Amount *", self.m_amount_var, 5)

        # Due date calendar
        self.field_label(form, "Due Date *", 7)
        self.m_due = DateEntry(form, date_pattern="yyyy-mm-dd", width=30,
                               background=C["header"], foreground="white",
                               borderwidth=1)
        self.m_due.grid(row=8, column=0, columnspan=2, padx=20,
                        pady=(2, 8), sticky="we")

        # Milestone status dropdown
        self.field_label(form, "Status *", 9)
        ttk.Combobox(form, textvariable=self.m_status_var,
                     values=MILESTONE_STATUSES, state="readonly",
                     width=32).grid(row=10, column=0, columnspan=2, padx=20,
                                    pady=(2, 8), sticky="we")

        # Buttons
        btns = tk.Frame(form, bg=C["card"])
        btns.grid(row=11, column=0, columnspan=2, padx=20, pady=(8, 18))
        ttk.Button(btns, text="Add", style="Accent.TButton",
                   command=self.add_milestone).grid(row=0, column=0, padx=4, pady=4)
        ttk.Button(btns, text="Update", style="Accent.TButton",
                   command=self.update_milestone).grid(row=0, column=1, padx=4, pady=4)
        ttk.Button(btns, text="Delete", style="Danger.TButton",
                   command=self.delete_milestone).grid(row=1, column=0, padx=4, pady=4)
        ttk.Button(btns, text="Clear", style="Accent.TButton",
                   command=self.clear_milestone_form).grid(row=1, column=1, padx=4, pady=4)

        # ---------- Right card: summary + table ----------
        table_card = self.make_card(self.milestones_tab)
        table_card.pack(side="left", fill="both", expand=True,
                        padx=(8, 15), pady=15)

        top = tk.Frame(table_card, bg=C["card"])
        top.pack(fill="x", padx=20, pady=(18, 8))
        tk.Label(top, text="Milestone Tracker", bg=C["card"], fg=C["accent"],
                 font=("Segoe UI", 15, "bold")).pack(side="left")

        self.m_search_var = tk.StringVar()
        self.m_search_var.trace_add("write", lambda *args: self.load_milestones())
        ttk.Entry(top, textvariable=self.m_search_var, width=18).pack(side="right")
        tk.Label(top, text="Search:", bg=C["card"], fg=C["text"],
                 font=("Segoe UI", 10)).pack(side="right", padx=(0, 6))

        # Summary boxes (Earned / Pending / Overdue) + project filter
        summary = tk.Frame(table_card, bg=C["card"])
        summary.pack(fill="x", padx=20, pady=(0, 10))
        self.sum_labels = {}
        for key, title, color in [("earned", "Earned", "#166534"),
                                  ("pending", "Pending", "#92400E"),
                                  ("overdue", "Overdue", "#991B1B")]:
            box = tk.Frame(summary, bg=C["stripe"], padx=14, pady=6)
            box.pack(side="left", padx=(0, 10))
            tk.Label(box, text=title, bg=C["stripe"], fg=C["text"],
                     font=("Segoe UI", 9, "bold")).pack(anchor="w")
            lbl = tk.Label(box, text="0.00", bg=C["stripe"], fg=color,
                           font=("Segoe UI", 14, "bold"))
            lbl.pack(anchor="w")
            self.sum_labels[key] = lbl

        self.m_filter_var = tk.StringVar(value="All Projects")
        self.m_filter_combo = ttk.Combobox(summary, textvariable=self.m_filter_var,
                                           state="readonly", width=24,
                                           values=["All Projects"])
        self.m_filter_combo.pack(side="right")
        self.m_filter_combo.bind("<<ComboboxSelected>>",
                                 lambda e: self.load_milestones())
        tk.Label(summary, text="Show:", bg=C["card"], fg=C["text"],
                 font=("Segoe UI", 10)).pack(side="right", padx=(0, 6))

        # Table
        wrap = tk.Frame(table_card, bg=C["card"])
        wrap.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        cols = ("id", "project", "title", "amount", "due", "status", "invoice")
        self.milestone_tree = ttk.Treeview(wrap, columns=cols, show="headings",
                                           selectmode="browse")
        headings = {"id": "ID", "project": "Project", "title": "Milestone",
                    "amount": "Amount", "due": "Due Date", "status": "Status",
                    "invoice": "Invoice"}
        widths = {"id": 40, "project": 130, "title": 130, "amount": 85,
                  "due": 90, "status": 85, "invoice": 75}
        for col in cols:
            self.milestone_tree.heading(col, text=headings[col])
            self.milestone_tree.column(col, width=widths[col], anchor="w")

        scroll = ttk.Scrollbar(wrap, orient="vertical",
                               command=self.milestone_tree.yview)
        self.milestone_tree.configure(yscrollcommand=scroll.set)
        self.milestone_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        # Color-coded rows: paid = green, pending = orange, overdue = red
        self.milestone_tree.tag_configure("paid", background="#DCFCE7",
                                          foreground="#166534")
        self.milestone_tree.tag_configure("pending", background="#FEF3C7",
                                          foreground="#92400E")
        self.milestone_tree.tag_configure("overdue", background="#FEE2E2",
                                          foreground="#991B1B")
        self.milestone_tree.bind("<<TreeviewSelect>>", self.on_milestone_select)

        # Bottom bar: invoice buttons + row count
        bottom = tk.Frame(table_card, bg=C["card"])
        bottom.pack(fill="x", padx=20, pady=(0, 14))
        ttk.Button(bottom, text="Mark Invoice Paid", style="Success.TButton",
                   command=lambda: self.set_invoice_paid(True)).pack(side="left")
        ttk.Button(bottom, text="Mark Unpaid", style="Accent.TButton",
                   command=lambda: self.set_invoice_paid(False)).pack(
                       side="left", padx=8)
        self.m_count_label = tk.Label(bottom, text="", bg=C["card"],
                                      fg=C["text"], font=("Segoe UI", 10))
        self.m_count_label.pack(side="right")

    def refresh_project_choices(self):
        """READ: fill the Project dropdown and the filter from the projects table."""
        rows = self.run_query(
            "SELECT project_id, project_name FROM projects ORDER BY project_name",
            fetch=True) or []
        self.project_map = {f"{name} (ID {pid})": pid for pid, name in rows}
        labels = list(self.project_map.keys())
        self.m_project_combo["values"] = labels
        self.m_filter_combo["values"] = ["All Projects"] + labels
        if self.m_project_var.get() not in self.project_map:
            self.m_project_var.set("")
        if self.m_filter_var.get() not in (["All Projects"] + labels):
            self.m_filter_var.set("All Projects")

    def load_milestones(self):
        """READ: fill the table (JOIN shows project name) and update the totals."""
        term = f"%{self.m_search_var.get().strip()}%"
        today = date.today().isoformat()

        # Optional filter: show only one project
        filter_id = self.project_map.get(self.m_filter_var.get())

        sql = ("SELECT m.milestone_id, p.project_name, m.title, m.amount, "
               "m.due_date, m.status, m.invoice_paid "
               "FROM milestones m JOIN projects p ON m.project_id = p.project_id "
               "WHERE (m.title LIKE ? OR p.project_name LIKE ? OR m.status LIKE ?)")
        params = [term, term, term]
        if filter_id is not None:
            sql += " AND m.project_id = ?"
            params.append(filter_id)
        sql += " ORDER BY m.due_date"
        rows = self.run_query(sql, tuple(params), fetch=True)
        if rows is None:
            return

        self.milestone_tree.delete(*self.milestone_tree.get_children())
        for r in rows:
            mid, project, title, amount, due, status, paid = r
            # Decide the invoice state: Paid / Overdue / Pending
            if paid == 1:
                invoice, tag = "Paid", "paid"
            elif due and due < today:
                invoice, tag = "Overdue", "overdue"
            else:
                invoice, tag = "Pending", "pending"
            amount_text = f"{amount:,.2f}" if amount is not None else ""
            self.milestone_tree.insert("", "end", iid=str(mid), tags=(tag,),
                                       values=(mid, project, title, amount_text,
                                               due, status, invoice))
        self.m_count_label.config(text=f"Total milestones shown: {len(rows)}")

        # Totals (same filter)
        sql = ("SELECT "
               "COALESCE(SUM(CASE WHEN invoice_paid=1 THEN amount ELSE 0 END), 0), "
               "COALESCE(SUM(CASE WHEN invoice_paid=0 AND due_date>=? THEN amount ELSE 0 END), 0), "
               "COALESCE(SUM(CASE WHEN invoice_paid=0 AND due_date<? THEN amount ELSE 0 END), 0) "
               "FROM milestones")
        params = [today, today]
        if filter_id is not None:
            sql += " WHERE project_id = ?"
            params.append(filter_id)
        totals = self.run_query(sql, tuple(params), fetch=True)
        if totals:
            earned, pending, overdue = totals[0]
            self.sum_labels["earned"].config(text=f"{earned:,.2f}")
            self.sum_labels["pending"].config(text=f"{pending:,.2f}")
            self.sum_labels["overdue"].config(text=f"{overdue:,.2f}")

    def validate_milestone(self, exclude_id=0):
        """Check all inputs. Returns clean values, or None if invalid."""
        project_text = self.m_project_var.get()
        title = self.m_title_var.get().strip()
        amount_text = self.m_amount_var.get().strip()
        due = self.m_due.get().strip()
        status = self.m_status_var.get().strip()

        if project_text not in self.project_map:
            messagebox.showerror("Validation Error",
                                 "Please select a project.\n"
                                 "(Add a project in the Projects tab first.)")
            return None
        if not title:
            messagebox.showerror("Validation Error", "Milestone title cannot be empty.")
            return None
        try:
            amount = float(amount_text)
        except ValueError:
            messagebox.showerror("Validation Error", "Amount must be a number.")
            return None
        if amount <= 0:
            messagebox.showerror("Validation Error", "Amount must be greater than 0.")
            return None
        try:
            datetime.strptime(due, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Validation Error",
                                 "Please pick a valid due date (YYYY-MM-DD).")
            return None
        if not status:
            messagebox.showerror("Validation Error", "Please select a status.")
            return None

        # Milestones of one project must not add up to more than its budget
        project_id = self.project_map[project_text]
        budget_row = self.run_query(
            "SELECT total_budget FROM projects WHERE project_id=?",
            (project_id,), fetch=True)
        used_row = self.run_query(
            "SELECT COALESCE(SUM(amount), 0) FROM milestones "
            "WHERE project_id=? AND milestone_id<>?",
            (project_id, exclude_id), fetch=True)
        if budget_row and used_row and budget_row[0][0] is not None:
            budget, used = budget_row[0][0], used_row[0][0]
            if used + amount > budget:
                messagebox.showerror(
                    "Validation Error",
                    f"Total milestone amount would be {used + amount:,.2f},\n"
                    f"which is more than the project budget ({budget:,.2f}).")
                return None

        return project_id, title, amount, due, status

    def add_milestone(self):
        """CREATE: insert a new milestone (invoice starts as unpaid)."""
        data = self.validate_milestone()
        if data is None:
            return
        ok = self.run_query(
            "INSERT INTO milestones (project_id, title, amount, due_date, "
            "status, invoice_paid) VALUES (?, ?, ?, ?, ?, 0)", data)
        if ok:
            messagebox.showinfo("Success", "Milestone added successfully!")
            self.clear_milestone_form()
            self.load_milestones()

    def update_milestone(self):
        """UPDATE: save changes to the selected milestone."""
        if self.selected_milestone_id is None:
            messagebox.showwarning("No Selection",
                                   "Please click a milestone in the table first.")
            return
        data = self.validate_milestone(exclude_id=self.selected_milestone_id)
        if data is None:
            return
        ok = self.run_query(
            "UPDATE milestones SET project_id=?, title=?, amount=?, due_date=?, "
            "status=? WHERE milestone_id=?",
            data + (self.selected_milestone_id,))
        if ok:
            messagebox.showinfo("Success", "Milestone updated successfully!")
            self.clear_milestone_form()
            self.load_milestones()

    def delete_milestone(self):
        """DELETE: remove the selected milestone (after confirmation)."""
        if self.selected_milestone_id is None:
            messagebox.showwarning("No Selection",
                                   "Please click a milestone in the table first.")
            return
        sure = messagebox.askyesno("Confirm Delete", "Delete this milestone?")
        if not sure:
            return
        ok = self.run_query("DELETE FROM milestones WHERE milestone_id=?",
                            (self.selected_milestone_id,))
        if ok:
            messagebox.showinfo("Deleted", "Milestone deleted successfully.")
            self.clear_milestone_form()
            self.load_milestones()

    def set_invoice_paid(self, paid):
        """UPDATE: mark the selected milestone's invoice as paid or unpaid."""
        if self.selected_milestone_id is None:
            messagebox.showwarning("No Selection",
                                   "Please click a milestone in the table first.")
            return
        rows = self.run_query(
            "SELECT invoice_paid FROM milestones WHERE milestone_id=?",
            (self.selected_milestone_id,), fetch=True)
        if not rows:
            return
        if paid and rows[0][0] == 1:
            messagebox.showinfo("Already Paid", "This invoice is already paid.")
            return
        if not paid and rows[0][0] == 0:
            messagebox.showinfo("Already Unpaid", "This invoice is already unpaid.")
            return

        if paid:
            ok = self.run_query(
                "UPDATE milestones SET invoice_paid=1, status='Completed' "
                "WHERE milestone_id=?", (self.selected_milestone_id,))
            message = "Invoice marked as PAID."
        else:
            ok = self.run_query(
                "UPDATE milestones SET invoice_paid=0 WHERE milestone_id=?",
                (self.selected_milestone_id,))
            message = "Invoice marked as UNPAID."
        if ok:
            messagebox.showinfo("Success", message)
            self.clear_milestone_form()
            self.load_milestones()

    def on_milestone_select(self, event):
        """When a table row is clicked, copy its data into the form."""
        selection = self.milestone_tree.selection()
        if not selection:
            return
        self.selected_milestone_id = int(selection[0])
        rows = self.run_query(
            "SELECT project_id, title, amount, due_date, status "
            "FROM milestones WHERE milestone_id=?",
            (self.selected_milestone_id,), fetch=True)
        if rows:
            pid, title, amount, due, status = rows[0]
            for label, value in self.project_map.items():
                if value == pid:
                    self.m_project_var.set(label)
            self.m_title_var.set(title)
            self.m_amount_var.set("" if amount is None else amount)
            if due:
                self.m_due.set_date(datetime.strptime(due, "%Y-%m-%d"))
            self.m_status_var.set(status or "")

    def clear_milestone_form(self):
        """Empty the form and forget the selected row."""
        self.selected_milestone_id = None
        self.m_project_var.set("")
        self.m_title_var.set("")
        self.m_amount_var.set("")
        self.m_status_var.set("")
        self.m_due.set_date(datetime.today())
        if self.milestone_tree.selection():
            self.milestone_tree.selection_remove(self.milestone_tree.selection())


# ---------- Start the program ----------
if __name__ == "__main__":
    create_tables()          # make sure the database exists
    root = tk.Tk()
    app = TrackerApp(root)
    root.mainloop()