"""Create a simple, fair weekly shift schedule.

Edit the default EMPLOYEES and SHIFT_TYPES below, then run:
    python "google app/NewFish.py"

Use the menu to add or delete employees and edit shift types. Roster, shift
types, and schedule history are saved beside this file. Re-running during the
same week replaces that week's schedule instead of adding its hours twice.
To email schedules, configure SMTP_HOST, SMTP_PORT, SMTP_USERNAME, and
SMTP_PASSWORD in the environment. SMTP_PORT defaults to 587, and
SMTP_SENDER_EMAIL is optional.
"""

import json
import os
import shutil
import smtplib
import ssl
import subprocess
from collections import defaultdict
from datetime import date, timedelta
from email.message import EmailMessage
from email.utils import parseaddr
from math import isfinite
from pathlib import Path

EMPLOYEES = ["Alex", "Jordan", "Taylor", "Morgan", "Sam"]

SHIFT_TYPES = {
    "Morning": ("7:00 AM - 3:00 PM", 8),
    "Evening": ("3:00 PM - 11:00 PM", 8),
    "Night": ("11:00 PM - 7:00 AM", 8),
}

HISTORY_FILE = Path(__file__).with_name("shift_totals.json")


def create_weekly_schedule(employees, week_start, shifts=SHIFT_TYPES):
    """Assign every shift, spreading work evenly and avoiding same-day duplicates."""
    employees = list(dict.fromkeys(name.strip() for name in employees if name.strip()))
    if not employees:
        raise ValueError("Add at least one employee to create a schedule.")
    if week_start.weekday() != 0:
        raise ValueError("week_start must be a Monday.")

    assignment_count = {name: 0 for name in employees}
    next_employee = 0
    schedule = {}

    for day_offset in range(7):
        day = week_start + timedelta(days=day_offset)
        assigned_today = set()
        schedule[day] = []

        for shift_name, (shift_time, hours) in shifts.items():
            available = [
                (assignment_count[name], (index - next_employee) % len(employees), index, name)
                for index, name in enumerate(employees)
                if name not in assigned_today
            ]
            if not available:
                available = [
                    (assignment_count[name], (index - next_employee) % len(employees), index, name)
                    for index, name in enumerate(employees)
                ]
            _, _, employee_index, employee = min(available)
            schedule[day].append((shift_name, shift_time, employee, hours))
            assignment_count[employee] += 1
            assigned_today.add(employee)
            next_employee = (employee_index + 1) % len(employees)

    return schedule, assignment_count


def load_schedule_history(path=None):
    path = path or HISTORY_FILE
    if not path.exists():
        return {"weeks": {}}

    with path.open(encoding="utf-8") as history_file:
        history = json.load(history_file)
    if not isinstance(history, dict) or not isinstance(history.get("weeks"), dict):
        raise ValueError(f"Invalid schedule history format in {path}.")
    return history


def save_schedule_history(history, path=None):
    path = path or HISTORY_FILE
    with path.open("w", encoding="utf-8") as history_file:
        json.dump(history, history_file, indent=2)
    os.chmod(path, 0o600)


def get_employee_roster(history):
    employees = history.get("employees", EMPLOYEES)
    if not isinstance(employees, list) or any(
        not isinstance(employee, str) for employee in employees
    ):
        raise ValueError("Invalid employee roster in schedule history.")
    return list(dict.fromkeys(employee.strip() for employee in employees if employee.strip()))


def get_shift_types(history):
    shifts = history.get("shifts", SHIFT_TYPES)
    if not isinstance(shifts, dict) or not shifts:
        raise ValueError("Invalid shift types in schedule history.")

    normalized = {}
    for name, details in shifts.items():
        if (
            not isinstance(name, str)
            or not name.strip()
            or not isinstance(details, (list, tuple))
            or len(details) != 2
            or not isinstance(details[0], str)
            or not details[0].strip()
            or isinstance(details[1], bool)
        ):
            raise ValueError("Invalid shift type in schedule history.")
        try:
            hours = float(details[1])
        except (TypeError, ValueError) as error:
            raise ValueError("Invalid shift duration in schedule history.") from error
        if not isfinite(hours) or hours <= 0:
            raise ValueError("Shift durations must be positive finite numbers.")
        normalized[name.strip()] = (details[0].strip(), hours)
    return normalized


def edit_shift_types(shifts, history):
    while True:
        print("\nSHIFT TYPES")
        for number, (name, (time, hours)) in enumerate(shifts.items(), start=1):
            print(f"  {number}. {name}: {time} ({hours:g} hours)")
        choice = input("Enter a shift number to edit, or press Enter to return: ").strip()
        if not choice:
            return
        try:
            number = int(choice)
        except ValueError:
            print("Enter a valid shift number.")
            continue
        if not 1 <= number <= len(shifts):
            print("That shift number is not on the list.")
            continue

        old_name = list(shifts)[number - 1]
        old_time, old_hours = shifts[old_name]
        new_name = input(f"Shift name [{old_name}]: ").strip() or old_name
        if any(
            name != old_name and name.casefold() == new_name.casefold()
            for name in shifts
        ):
            print(f"A shift named {new_name} already exists.")
            continue
        new_time = input(f"Shift time [{old_time}]: ").strip() or old_time
        hours_text = input(f"Shift length in hours [{old_hours:g}]: ").strip()
        try:
            new_hours = float(hours_text) if hours_text else old_hours
        except ValueError:
            print("Enter a valid number of hours.")
            continue
        if not isfinite(new_hours) or new_hours <= 0:
            print("Shift length must be a positive number of hours.")
            continue

        updated_shifts = {}
        for name, details in shifts.items():
            if name == old_name:
                updated_shifts[new_name] = (new_time, new_hours)
            else:
                updated_shifts[name] = details
        shifts.clear()
        shifts.update(updated_shifts)
        history["shifts"] = {
            name: [time, hours] for name, (time, hours) in shifts.items()
        }
        save_schedule_history(history)
        print(f"Updated shift type: {new_name}.")


def manage_employees(employees, shifts, history):
    while True:
        print("\nEMPLOYEES")
        if employees:
            for number, employee in enumerate(employees, start=1):
                print(f"  {number}. {employee}")
        else:
            print("  No employees added.")

        print("\n1. List employees")
        print("2. Add employee")
        print("3. Delete employee")
        print("4. Edit shift types")
        print("5. Create this week's schedule")
        print("6. Exit")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            continue
        if choice == "2":
            name = input("Employee name to add: ").strip()
            if not name:
                print("Employee name cannot be blank.")
            elif any(employee.casefold() == name.casefold() for employee in employees):
                print(f"{name} is already on the roster.")
            else:
                employees.append(name)
                history["employees"] = employees
                save_schedule_history(history)
                print(f"Added {name}.")
        elif choice == "3":
            if len(employees) <= 1:
                print("Keep at least one employee on the roster.")
                continue
            try:
                number = int(input("Enter the employee number to delete: "))
            except ValueError:
                print("Enter a valid employee number.")
                continue
            if not 1 <= number <= len(employees):
                print("That employee number is not on the list.")
                continue
            employee_info = history.get("employee_info", {})
            if not isinstance(employee_info, dict):
                raise ValueError("Invalid employee information in schedule history.")
            removed = employees.pop(number - 1)
            employee_info.pop(removed, None)
            history["employees"] = employees
            save_schedule_history(history)
            print(f"Deleted {removed}. Past monthly hours are retained.")
        elif choice == "4":
            edit_shift_types(shifts, history)
        elif choice == "5":
            if not employees:
                print("Add at least one employee before creating a schedule.")
                continue
            return employees, shifts
        elif choice == "6":
            return None
        else:
            print("Choose an option from 1 to 6.")


def save_week_schedule(history, week_start, schedule, path=None):
    path = path or HISTORY_FILE
    history["weeks"][week_start.isoformat()] = [
        {
            "date": day.isoformat(),
            "shift_name": shift_name,
            "shift_time": shift_time,
            "employee": employee,
            "hours": hours,
        }
        for day, shifts in schedule.items()
        for shift_name, shift_time, employee, hours in shifts
    ]
    save_schedule_history(history, path)


def get_monthly_hours(history, month):
    totals = defaultdict(float)
    for shifts in history["weeks"].values():
        for shift in shifts:
            if shift["date"][:7] == month:
                totals[shift["employee"]] += shift["hours"]
    return totals


def send_employee_schedule(employee, recipient, schedule, week_start, monthly_hours):
    settings = {
        "SMTP_HOST": os.environ.get("SMTP_HOST"),
        "SMTP_USERNAME": os.environ.get("SMTP_USERNAME"),
        "SMTP_PASSWORD": os.environ.get("SMTP_PASSWORD"),
    }
    missing_settings = [name for name, value in settings.items() if not value]
    if missing_settings:
        raise ValueError(
            "Set the following environment variables to send email: "
            + ", ".join(missing_settings)
        )

    recipient = recipient.strip()
    parsed_recipient = parseaddr(recipient)[1]
    if (
        parsed_recipient != recipient
        or recipient.count("@") != 1
        or any(character.isspace() for character in recipient)
    ):
        raise ValueError("Enter a valid recipient email address.")

    try:
        port = int(os.environ.get("SMTP_PORT", "587"))
    except ValueError as error:
        raise ValueError("SMTP_PORT must be a valid port number.") from error
    if not 1 <= port <= 65535:
        raise ValueError("SMTP_PORT must be between 1 and 65535.")

    sender = os.environ.get("SMTP_SENDER_EMAIL") or settings["SMTP_USERNAME"]
    weekly_shifts = []
    weekly_hours = 0
    for day, daily_shifts in schedule.items():
        for shift_name, shift_time, assigned_employee, hours in daily_shifts:
            if assigned_employee == employee:
                weekly_shifts.append(
                    f"{day:%A, %B %-d}: {shift_name} - {shift_time} ({hours:g} hours)"
                )
                weekly_hours += hours

    body = [
        f"Hello {employee},",
        "",
        f"Here is your shift schedule for the week of {week_start:%B %-d}.",
        "",
    ]
    body.extend(weekly_shifts or ["No shifts are assigned to you this week."])
    body.extend(
        [
            "",
            f"Weekly scheduled hours: {weekly_hours:g}",
            f"Running monthly scheduled hours: {monthly_hours:g}",
        ]
    )

    message = EmailMessage()
    message["Subject"] = f"Your shift schedule for the week of {week_start:%B %-d}"
    message["From"] = sender
    message["To"] = recipient
    message.set_content("\n".join(body))

    with smtplib.SMTP(settings["SMTP_HOST"], port, timeout=30) as server:
        server.ehlo()
        server.starttls(context=ssl.create_default_context())
        server.ehlo()
        server.login(settings["SMTP_USERNAME"], settings["SMTP_PASSWORD"])
        server.send_message(message)


def offer_schedule_email(employees, schedule, week_start, monthly_totals):
    answer = input("\nEmail an employee their schedule? (y/N): ").strip().casefold()
    if answer not in {"y", "yes"}:
        return

    for number, employee in enumerate(employees, start=1):
        print(f"  {number}. {employee}")
    try:
        number = int(input("Choose an employee number: "))
    except ValueError:
        print("Enter a valid employee number; no email was sent.")
        return
    if not 1 <= number <= len(employees):
        print("That employee number is not on the list; no email was sent.")
        return

    employee = employees[number - 1]
    recipient = input(f"Email address for {employee}: ")
    try:
        send_employee_schedule(
            employee,
            recipient,
            schedule,
            week_start,
            monthly_totals[employee],
        )
    except (OSError, smtplib.SMTPException, ValueError) as error:
        print(f"Email was not sent: {error}")
        return
    print(f"Schedule emailed to {employee}.")


def render_schedule_grid(schedule, employees):
    days = list(schedule)
    assignments = {employee: {day: [] for day in days} for employee in employees}
    for day, daily_shifts in schedule.items():
        for shift_name, _, employee, hours in daily_shifts:
            assignments.setdefault(employee, {date: [] for date in days})
            assignments[employee][day].append(f"{shift_name} ({hours:g}h)")

    headers = [f"{day:%a} {day:%b} {day.day}" for day in days]
    employee_width = max([len("Employee")] + [len(name) for name in assignments])
    column_widths = [
        max(
            12,
            len(header),
            max(
                (
                    len(assignment)
                    for employee in assignments.values()
                    for assignment in employee[day]
                ),
                default=0,
            ),
        )
        for day, header in zip(days, headers)
    ]

    def append_border():
        lines.append(
            "+"
            + "-" * (employee_width + 2)
            + "+"
            + "+".join("-" * (width + 2) for width in column_widths)
            + "+"
        )

    lines = []
    append_border()
    lines.append(
        f"| {'Employee':<{employee_width}} | "
        + " | ".join(
            f"{header:<{width}}" for header, width in zip(headers, column_widths)
        )
        + " |"
    )
    append_border()

    for employee, daily_assignments in assignments.items():
        row_height = max(
            1, max((len(daily_assignments[day]) for day in days), default=0)
        )
        for line in range(row_height):
            name = employee if line == 0 else ""
            cells = [
                daily_assignments[day][line]
                if line < len(daily_assignments[day])
                else ""
                for day in days
            ]
            lines.append(
                f"| {name:<{employee_width}} | "
                + " | ".join(
                    f"{cell:<{width}}" for cell, width in zip(cells, column_widths)
                )
                + " |"
            )
        append_border()
    return "\n".join(lines)


def offer_schedule_print(schedule_text):
    answer = input("\nPrint the entire schedule? (y/N): ").strip().casefold()
    if answer not in {"y", "yes"}:
        return

    try:
        print_schedule_to_default_printer(schedule_text)
    except RuntimeError as error:
        print(f"Could not print the schedule: {error}")
        return
    print("Schedule sent to the default printer queue.")


def print_schedule_to_default_printer(schedule_text):
    printer = shutil.which("lp")
    if printer is None:
        raise RuntimeError("the 'lp' printer command was not found.")
    try:
        subprocess.run(
            [printer, "-o", "landscape"],
            input=schedule_text,
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as error:
        detail = getattr(error, "stderr", None)
        raise RuntimeError(detail.strip() if detail else str(error)) from error


def format_schedule_report(schedule, employees, shifts, week_start, monthly_totals):
    today = date.today()
    weekly_totals = defaultdict(float)
    report_lines = [
        f"WEEKLY SHIFT SCHEDULE ({week_start:%b %-d} - "
        f"{(week_start + timedelta(days=6)):%b %-d})",
        "",
        render_schedule_grid(schedule, employees),
        "",
        "SHIFT TYPES",
    ]
    for shift_name, (shift_time, hours) in shifts.items():
        report_lines.append(f"  {shift_name}: {shift_time} ({hours:g} hours)")
    for daily_shifts in schedule.values():
        for _, _, employee, hours in daily_shifts:
            weekly_totals[employee] += hours

    report_lines.extend(["", "HOURS PER EMPLOYEE THIS WEEK"])
    for employee in sorted(set(employees) | set(weekly_totals)):
        report_lines.append(f"  {employee}: {weekly_totals[employee]:g} hours")

    report_lines.extend(["", f"RUNNING MONTHLY TOTAL ({today:%B %Y})"])
    for employee in sorted(set(employees) | set(monthly_totals)):
        report_lines.append(f"  {employee}: {monthly_totals[employee]:g} hours")
    return "\n".join(report_lines)


def main():
    history = load_schedule_history()
    employees = get_employee_roster(history)
    shifts = get_shift_types(history)
    managed = manage_employees(employees, shifts, history)
    if managed is None:
        return
    employees, shifts = managed

    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    schedule, _ = create_weekly_schedule(employees, week_start, shifts)
    history["employees"] = employees
    history["shifts"] = {
        name: [time, hours] for name, (time, hours) in shifts.items()
    }
    save_week_schedule(history, week_start, schedule)
    monthly_totals = get_monthly_hours(history, today.strftime("%Y-%m"))
    report = format_schedule_report(
        schedule, employees, shifts, week_start, monthly_totals
    )
    print(report)
    offer_schedule_email(employees, schedule, week_start, monthly_totals)
    offer_schedule_print(report)


if __name__ == "__main__":
    main()