"""Desktop interface for the weekly shift scheduler.

Run with:
    python3 "google app/ShiftSchedulerApp.py"

Email uses the SMTP environment variables documented in NewFish.py.
Employee information is saved locally in shift_totals.json. Time-off requests
are stored as notes and are not automatically applied to assignments.
"""

import math
import smtplib
import tkinter as tk
import sys
from datetime import date, timedelta
from tkinter import messagebox, simpledialog, ttk
from email.utils import parseaddr

import NewFish as scheduler

EMPLOYEE_INFO_FIELDS = {
    "email": "Email",
    "phone": "Phone",
    "role": "Role",
    "availability": "Availability",
    "time_off_requests": "Time off requests / notes",
}


class ShiftSchedulerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Weekly Shift Scheduler")
        self.root.geometry("1180x760")
        self.root.minsize(900, 600)

        self.history = scheduler.load_schedule_history()
        self.employees = scheduler.get_employee_roster(self.history)
        self.shifts = scheduler.get_shift_types(self.history)
        self.employee_info = self.history.get("employee_info", {})
        if not isinstance(self.employee_info, dict) or any(
            not isinstance(details, dict)
            or any(
                not isinstance(details.get(field, ""), str)
                for field in EMPLOYEE_INFO_FIELDS
            )
            for details in self.employee_info.values()
        ):
            raise ValueError("Invalid employee information in schedule history.")
        self.schedule = None
        self.week_start = None
        self.monthly_totals = {}
        self.current_info_employee = None
        self.employee_info_snapshot = {}

        self.build_interface()
        self.refresh_employees()
        self.refresh_shifts()
        if self.employees:
            self.employee_list.selection_set(0)
            self.load_employee_info(self.employees[0])

    def build_interface(self):
        header = ttk.Frame(self.root, padding=(12, 12, 12, 6))
        header.place(relx=0, rely=0, relwidth=1, height=55)
        header.columnconfigure(0, weight=1)
        ttk.Label(
            header, text="Weekly Shift Scheduler", font=("TkDefaultFont", 18, "bold")
        ).grid(row=0, column=0, sticky="w")
        ttk.Button(
            header, text="Generate This Week", command=self.generate_schedule
        ).grid(row=0, column=1, padx=(6, 0))
        ttk.Button(
            header, text="Email Employee", command=self.email_schedule
        ).grid(row=0, column=2, padx=(6, 0))
        ttk.Button(
            header, text="Print Schedule", command=self.print_schedule
        ).grid(row=0, column=3, padx=(6, 0))

        content = ttk.Frame(self.root, padding=(12, 6, 12, 12))
        content.place(relx=0, rely=55 / 760, relwidth=1, height=675)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        sidebar = ttk.Frame(content, width=260)
        sidebar.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        sidebar.grid_propagate(False)

        employees_box = ttk.LabelFrame(sidebar, text="Employees", padding=8)
        employees_box.pack(fill="both", expand=True, pady=(0, 10))
        employees_box.rowconfigure(0, weight=1)
        employees_box.columnconfigure(0, weight=1)
        self.employee_list = tk.Listbox(employees_box, height=5, exportselection=False)
        self.employee_list.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.employee_list.bind("<<ListboxSelect>>", self.on_employee_selected)
        ttk.Button(
            employees_box, text="Add", command=self.add_employee
        ).grid(row=1, column=0, sticky="ew", pady=(8, 0), padx=(0, 4))
        ttk.Button(
            employees_box, text="Delete", command=self.delete_employee
        ).grid(row=1, column=1, sticky="ew", pady=(8, 0), padx=(4, 0))

        information_box = ttk.LabelFrame(
            sidebar, text="Employee information", padding=8
        )
        information_box.pack(fill="x", expand=False, pady=(0, 10))
        self.info_vars = {
            field: tk.StringVar()
            for field in ("email", "phone", "role", "availability")
        }
        for row, field in enumerate(self.info_vars):
            ttk.Label(information_box, text=EMPLOYEE_INFO_FIELDS[field]).grid(
                row=row, column=0, sticky="w", pady=2
            )
            ttk.Entry(
                information_box, textvariable=self.info_vars[field]
            ).grid(row=row, column=1, sticky="ew", pady=2)
        notes_row = len(self.info_vars)
        ttk.Label(
            information_box,
            text="Time off requests / notes",
            wraplength=220,
        ).grid(row=notes_row, column=0, columnspan=2, sticky="w", pady=(5, 2))
        self.time_off_text = tk.Text(information_box, height=3, wrap="word")
        self.time_off_text.grid(
            row=notes_row + 1, column=0, columnspan=2, sticky="ew"
        )
        ttk.Button(
            information_box, text="Save Information", command=self.save_employee_info
        ).grid(
            row=notes_row + 2, column=0, columnspan=2, sticky="ew", pady=(6, 0)
        )
        information_box.columnconfigure(1, weight=1)

        shifts_box = ttk.LabelFrame(sidebar, text="Shift types", padding=8)
        shifts_box.pack(fill="both", expand=True)
        self.shift_list = ttk.Treeview(
            shifts_box,
            columns=("name", "time", "hours"),
            show="headings",
            height=7,
            selectmode="browse",
        )
        self.shift_list.heading("name", text="Shift")
        self.shift_list.heading("time", text="Time")
        self.shift_list.heading("hours", text="Hours")
        self.shift_list.column("name", width=85, anchor="w")
        self.shift_list.column("time", width=120, anchor="w")
        self.shift_list.column("hours", width=50, anchor="center")
        self.shift_list.grid(row=0, column=0, sticky="nsew")
        shifts_box.rowconfigure(0, weight=1)
        shifts_box.columnconfigure(0, weight=1)
        ttk.Button(
            shifts_box, text="Edit Selected Shift", command=self.edit_shift
        ).grid(row=1, column=0, sticky="ew", pady=(8, 0))

        schedule_frame = ttk.LabelFrame(content, text="Schedule and totals", padding=8)
        schedule_frame.grid(row=0, column=1, sticky="nsew")
        schedule_frame.rowconfigure(0, weight=1)
        schedule_frame.columnconfigure(0, weight=1)
        self.schedule_view = tk.Text(
            schedule_frame,
            wrap="none",
            font=("Courier", 10),
            padx=8,
            pady=8,
            state="disabled",
        )
        self.schedule_view.grid(row=0, column=0, sticky="nsew")
        vertical_scroll = ttk.Scrollbar(
            schedule_frame, orient="vertical", command=self.schedule_view.yview
        )
        vertical_scroll.grid(row=0, column=1, sticky="ns")
        horizontal_scroll = ttk.Scrollbar(
            schedule_frame, orient="horizontal", command=self.schedule_view.xview
        )
        horizontal_scroll.grid(row=1, column=0, sticky="ew")
        self.schedule_view.configure(
            yscrollcommand=vertical_scroll.set, xscrollcommand=horizontal_scroll.set
        )
        self.status = tk.StringVar(value="Generate a schedule to get started.")
        ttk.Label(
            self.root, textvariable=self.status, padding=(12, 0, 12, 8)
        ).place(relx=0, rely=730 / 760, relwidth=1, height=30)

    def persist_settings(self):
        self.history["employees"] = self.employees
        self.history["shifts"] = {
            name: [time, hours] for name, (time, hours) in self.shifts.items()
        }
        self.history["employee_info"] = self.employee_info
        try:
            scheduler.save_schedule_history(self.history)
        except OSError as error:
            messagebox.showerror("Could not save changes", str(error), parent=self.root)
            return False
        return True

    def collect_employee_info(self):
        details = {
            field: variable.get().strip()
            for field, variable in self.info_vars.items()
        }
        details["time_off_requests"] = self.time_off_text.get("1.0", "end-1c").strip()
        return details

    def employee_info_is_dirty(self):
        return (
            self.current_info_employee is not None
            and self.collect_employee_info() != self.employee_info_snapshot
        )

    def save_employee_info(self):
        employee = self.current_info_employee
        if employee is None:
            messagebox.showinfo(
                "Select an employee", "Choose an employee before saving information."
            )
            return False

        details = self.collect_employee_info()
        address = details["email"]
        if address and (
            parseaddr(address)[1] != address
            or address.count("@") != 1
            or any(character.isspace() for character in address)
        ):
            messagebox.showerror("Invalid email", "Enter a valid email address.")
            return False

        old_details = self.employee_info.get(employee)
        self.employee_info[employee] = details
        if not self.persist_settings():
            if old_details is None:
                self.employee_info.pop(employee, None)
            else:
                self.employee_info[employee] = old_details
            return False
        self.employee_info_snapshot = details.copy()
        self.status.set(f"Saved information for {employee}.")
        return True

    def load_employee_info(self, employee):
        details = self.employee_info.get(employee, {})
        normalized = {
            field: details.get(field, "") for field in EMPLOYEE_INFO_FIELDS
        }
        for field, variable in self.info_vars.items():
            variable.set(normalized[field])
        self.time_off_text.delete("1.0", tk.END)
        self.time_off_text.insert("1.0", normalized["time_off_requests"])
        self.current_info_employee = employee
        self.employee_info_snapshot = normalized

    def confirm_employee_info_changes(self):
        if not self.employee_info_is_dirty():
            return True
        answer = messagebox.askyesnocancel(
            "Unsaved employee information",
            "Save changes to this employee's information?",
            parent=self.root,
        )
        if answer is None:
            return False
        if answer:
            return self.save_employee_info()
        return True

    def on_employee_selected(self, _event=None):
        selection = self.employee_list.curselection()
        if not selection:
            return
        employee = self.employees[selection[0]]
        if employee == self.current_info_employee:
            return
        if not self.confirm_employee_info_changes():
            if self.current_info_employee in self.employees:
                self.employee_list.selection_clear(0, tk.END)
                self.employee_list.selection_set(
                    self.employees.index(self.current_info_employee)
                )
            return
        self.load_employee_info(employee)

    def refresh_employees(self):
        self.employee_list.delete(0, tk.END)
        for employee in self.employees:
            self.employee_list.insert(tk.END, employee)

    def refresh_shifts(self):
        existing_items = self.shift_list.get_children()
        if existing_items:
            self.shift_list.delete(*existing_items)
        for name, (time, hours) in self.shifts.items():
            self.shift_list.insert(
                "", tk.END, iid=name, values=(name, time, f"{hours:g}")
            )

    def clear_schedule(self, status_message):
        self.schedule = None
        self.week_start = None
        self.schedule_view.configure(state="normal")
        self.schedule_view.delete("1.0", tk.END)
        self.schedule_view.insert("1.0", "Generate a schedule to see it here.")
        self.schedule_view.configure(state="disabled")
        self.status.set(status_message)

    def add_employee(self):
        if not self.confirm_employee_info_changes():
            return
        name = simpledialog.askstring(
            "Add employee", "Employee name:", parent=self.root
        )
        if name is None:
            return
        name = name.strip()
        if not name:
            messagebox.showerror("Invalid name", "Employee name cannot be blank.")
            return
        if any(existing.casefold() == name.casefold() for existing in self.employees):
            messagebox.showerror("Duplicate employee", f"{name} is already listed.")
            return

        self.employees.append(name)
        if not self.persist_settings():
            self.employees.pop()
            return
        self.refresh_employees()
        self.employee_list.selection_set(len(self.employees) - 1)
        self.load_employee_info(name)
        self.clear_schedule("Roster changed. Generate the schedule again.")

    def delete_employee(self):
        if not self.confirm_employee_info_changes():
            return
        selection = self.employee_list.curselection()
        if not selection:
            messagebox.showinfo("Select an employee", "Choose an employee to delete.")
            return
        if len(self.employees) <= 1:
            messagebox.showerror(
                "Cannot delete employee", "Keep at least one employee on the roster."
            )
            return

        index = selection[0]
        removed = self.employees.pop(index)
        removed_info = self.employee_info.pop(removed, None)
        if not self.persist_settings():
            self.employees.insert(index, removed)
            if removed_info is not None:
                self.employee_info[removed] = removed_info
            return
        self.refresh_employees()
        self.current_info_employee = None
        self.employee_info_snapshot = {}
        if self.employees:
            next_index = min(index, len(self.employees) - 1)
            self.employee_list.selection_set(next_index)
            self.load_employee_info(self.employees[next_index])
        self.clear_schedule("Roster changed. Generate the schedule again.")

    def edit_shift(self):
        selection = self.shift_list.selection()
        if not selection:
            messagebox.showinfo("Select a shift", "Choose a shift type to edit.")
            return

        old_name = selection[0]
        old_time, old_hours = self.shifts[old_name]
        name = simpledialog.askstring(
            "Edit shift", "Shift name:", initialvalue=old_name, parent=self.root
        )
        if name is None:
            return
        name = name.strip()
        if not name:
            messagebox.showerror("Invalid name", "Shift name cannot be blank.")
            return
        if any(
            existing != old_name and existing.casefold() == name.casefold()
            for existing in self.shifts
        ):
            messagebox.showerror("Duplicate shift", f"{name} already exists.")
            return

        time = simpledialog.askstring(
            "Edit shift", "Shift time:", initialvalue=old_time, parent=self.root
        )
        if time is None:
            return
        time = time.strip()
        if not time:
            messagebox.showerror("Invalid time", "Shift time cannot be blank.")
            return

        hours_text = simpledialog.askstring(
            "Edit shift",
            "Shift length in hours:",
            initialvalue=f"{old_hours:g}",
            parent=self.root,
        )
        if hours_text is None:
            return
        try:
            hours = float(hours_text)
        except ValueError:
            messagebox.showerror("Invalid hours", "Enter a number greater than zero.")
            return
        if not math.isfinite(hours) or hours <= 0:
            messagebox.showerror("Invalid hours", "Enter a number greater than zero.")
            return

        old_shifts = self.shifts.copy()
        updated_shifts = {}
        for shift_name, details in self.shifts.items():
            if shift_name == old_name:
                updated_shifts[name] = (time, hours)
            else:
                updated_shifts[shift_name] = details
        self.shifts = updated_shifts
        if not self.persist_settings():
            self.shifts = old_shifts
            return
        self.refresh_shifts()
        self.clear_schedule("Shift types changed. Generate the schedule again.")

    def generate_schedule(self):
        if not self.employees:
            messagebox.showerror(
                "No employees", "Add at least one employee before scheduling."
            )
            return

        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        try:
            schedule, _ = scheduler.create_weekly_schedule(
                self.employees, week_start, self.shifts
            )
            self.history["employees"] = self.employees
            self.history["shifts"] = {
                name: [time, hours] for name, (time, hours) in self.shifts.items()
            }
            scheduler.save_week_schedule(self.history, week_start, schedule)
        except (OSError, ValueError) as error:
            messagebox.showerror("Could not create schedule", str(error))
            return

        self.schedule = schedule
        self.week_start = week_start
        self.monthly_totals = scheduler.get_monthly_hours(
            self.history, today.strftime("%Y-%m")
        )
        report = scheduler.format_schedule_report(
            schedule,
            self.employees,
            self.shifts,
            week_start,
            self.monthly_totals,
        )
        self.schedule_view.configure(state="normal")
        self.schedule_view.delete("1.0", tk.END)
        self.schedule_view.insert("1.0", report)
        self.schedule_view.configure(state="disabled")
        self.status.set(
            f"Schedule generated for the week of {week_start.strftime('%B %d')}."
        )

    def selected_employee(self):
        selection = self.employee_list.curselection()
        if not selection:
            messagebox.showinfo(
                "Select an employee",
                "Choose the employee who should receive the schedule.",
            )
            return None
        return self.employees[selection[0]]

    def email_schedule(self):
        if self.schedule is None:
            messagebox.showinfo(
                "No schedule", "Generate the schedule before emailing it."
            )
            return
        if not self.confirm_employee_info_changes():
            return
        employee = self.selected_employee()
        if employee is None:
            return

        recipient = self.employee_info.get(employee, {}).get("email", "")
        if not recipient:
            recipient = simpledialog.askstring(
                "Email schedule",
                f"Email address for {employee}:",
                parent=self.root,
            )
            if recipient is None:
                return
        try:
            scheduler.send_employee_schedule(
                employee,
                recipient,
                self.schedule,
                self.week_start,
                self.monthly_totals[employee],
            )
        except (OSError, smtplib.SMTPException, ValueError) as error:
            messagebox.showerror("Email was not sent", str(error), parent=self.root)
            return
        messagebox.showinfo(
            "Email sent", f"The schedule was emailed to {employee}.", parent=self.root
        )

    def print_schedule(self):
        if self.schedule is None:
            messagebox.showinfo(
                "No schedule", "Generate the schedule before printing it."
            )
            return
        report = self.schedule_view.get("1.0", "end-1c")
        try:
            scheduler.print_schedule_to_default_printer(report)
        except RuntimeError as error:
            messagebox.showerror("Could not print schedule", str(error))
            return
        messagebox.showinfo(
            "Print queued", "The schedule was sent to the default printer."
        )


def main():
    if "--desktop" not in sys.argv:
        try:
            from ShiftSchedulerWeb import run_web_app
        except ImportError as error:
            print(f"Could not start the browser interface: {error}", flush=True)
            return
        run_web_app()
        return

    try:
        root = tk.Tk()
    except tk.TclError as error:
        print(f"Could not create the scheduler window: {error}", flush=True)
        return

    try:
        root.scheduler_app = ShiftSchedulerApp(root)
    except (OSError, ValueError, tk.TclError) as error:
        print(f"Could not open the scheduler: {error}", flush=True)
        if not isinstance(error, tk.TclError):
            messagebox.showerror("Could not open scheduler", str(error), parent=root)
        root.destroy()
        return
    root.geometry("1180x760")
    root.update_idletasks()
    root.deiconify()
    root.lift()
    root.focus_force()
    root.after_idle(lambda: root.update_idletasks())
    print("Scheduler window opened. Close it to return to the terminal.", flush=True)
    root.mainloop()
    print("Scheduler window closed.", flush=True)


if __name__ == "__main__":
    main()
