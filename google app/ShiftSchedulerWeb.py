"""Browser interface for the weekly shift scheduler."""

import json
import os
import re
import secrets
import smtplib
import threading
import webbrowser
from datetime import date, datetime, timedelta
from email.utils import parseaddr
from pathlib import Path

from flask import Flask, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

import NewFish as scheduler


app = Flask(__name__)
AUTH_FILE = Path(__file__).with_name("scheduler_auth.json")
AUTH_PUBLIC_ENDPOINTS = {"auth_status", "auth_setup", "auth_login", "index"}
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Strict",
)

EMPLOYEE_INFO_FIELDS = (
    "email",
    "phone",
    "role",
    "availability",
    "time_off_requests",
)


def load_auth_state():
    if not AUTH_FILE.exists():
        return None
    with AUTH_FILE.open(encoding="utf-8") as auth_file:
        state = json.load(auth_file)
    if (
        not isinstance(state, dict)
        or not isinstance(state.get("username"), str)
        or not isinstance(state.get("password_hash"), str)
        or not isinstance(state.get("session_secret"), str)
    ):
        raise ValueError("Invalid scheduler login data.")
    return state


initial_auth_state = load_auth_state()
if initial_auth_state:
    app.secret_key = initial_auth_state["session_secret"]


def save_auth_state(state):
    descriptor = os.open(AUTH_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as auth_file:
        json.dump(state, auth_file)


@app.before_request
def require_login():
    auth_state = load_auth_state()
    if auth_state:
        app.secret_key = auth_state["session_secret"]
    if request.endpoint in AUTH_PUBLIC_ENDPOINTS:
        return None
    if (
        not auth_state
        or session.get("username") != auth_state["username"]
    ):
        return jsonify(error="Sign in to use the scheduler."), 401
    return None


@app.get("/api/auth/status")
def auth_status():
    auth_state = load_auth_state()
    return jsonify(
        setup_required=auth_state is None,
        authenticated=bool(
            auth_state and session.get("username") == auth_state["username"]
        ),
        username=session.get("username") if auth_state else None,
    )


@app.post("/api/auth/setup")
def auth_setup():
    if load_auth_state():
        return jsonify(error="Scheduler login is already configured."), 409
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Provide a username and password."), 400
    username = payload.get("username")
    password = payload.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify(error="Provide a username and password."), 400
    username = username.strip()
    if not 3 <= len(username) <= 80:
        return jsonify(error="Username must be between 3 and 80 characters."), 400
    if len(password) < 12:
        return jsonify(error="Password must be at least 12 characters."), 400

    state = {
        "username": username,
        "password_hash": generate_password_hash(
            password, method="pbkdf2:sha256:600000"
        ),
        "session_secret": secrets.token_urlsafe(32),
    }
    try:
        save_auth_state(state)
    except OSError as error:
        return jsonify(error=f"Could not save scheduler login: {error}"), 500
    app.secret_key = state["session_secret"]
    return jsonify(username=username, authenticated=False)


@app.post("/api/auth/login")
def auth_login():
    auth_state = load_auth_state()
    if not auth_state:
        return jsonify(error="Create the scheduler login first."), 409
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Enter your username and password."), 400
    username = payload.get("username")
    password = payload.get("password")
    if (
        not isinstance(username, str)
        or not isinstance(password, str)
        or username.strip() != auth_state["username"]
        or not check_password_hash(auth_state["password_hash"], password)
    ):
        return jsonify(error="Invalid username or password."), 401
    session.clear()
    session["username"] = auth_state["username"]
    return jsonify(username=auth_state["username"], authenticated=True)


@app.post("/api/auth/logout")
def auth_logout():
    session.clear()
    return jsonify(authenticated=False)


@app.get("/")
def index():
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Weekly Shift Scheduler</title>
  <style>
    :root { color-scheme: light; font-family: Arial, sans-serif; }
    body { margin: 0; background: #eef2f7; color: #172033; }
    header { padding: 18px 24px; background: #172033; color: white; }
    main { max-width: 1500px; margin: 24px auto; padding: 0 16px; }
    .grid { display: flex; flex-direction: column; gap: 18px; }
    .grid > section:nth-child(2) { order: -1; }
    .card { background: white; border-radius: 10px; padding: 16px; box-shadow: 0 3px 12px #0001; }
    h1, h2 { margin-top: 0; }
    button { border: 0; border-radius: 6px; padding: 9px 12px; background: #2563eb; color: white; cursor: pointer; }
    button.secondary { background: #64748b; }
    button.danger { background: #b91c1c; }
    .actions { display: flex; gap: 8px; margin-bottom: 14px; }
    input { width: 100%; box-sizing: border-box; padding: 9px; margin: 5px 0 10px; border: 1px solid #cbd5e1; border-radius: 5px; }
    ul { list-style: none; padding: 0; }
    li { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 8px; border-bottom: 1px solid #e2e8f0; }
    .employee-name { padding: 4px 8px; background: transparent; color: #172033; text-align: left; }
    .employee-actions { display: flex; gap: 6px; }
    .employee-actions button { padding: 6px 9px; }
    .employee-editor { max-width: 640px; margin-top: 16px; padding-top: 12px; border-top: 1px solid #e2e8f0; }
    .employee-editor label { display: block; margin-top: 8px; color: #334155; font-size: 14px; }
    .employee-editor textarea { width: 100%; box-sizing: border-box; min-height: 76px; padding: 9px; border: 1px solid #cbd5e1; border-radius: 5px; font: inherit; }
    pre { white-space: pre-wrap; min-height: 330px; background: #f8fafc; padding: 14px; border-radius: 6px; }
    .status { margin-top: 10px; color: #475569; }
    .schedule-table { width: 100%; overflow: auto; max-height: 65vh; }
    .schedule-table table { width: 100%; min-width: 685px; table-layout: fixed; border-collapse: collapse; }
    .schedule-table th, .schedule-table td { border: 1px solid #68717b; padding: 5px 8px; text-align: center; }
    .schedule-table thead th { position: sticky; top: 0; z-index: 2; background: #dce1e5; font-size: 10px; }
    .schedule-table thead tr:nth-child(2) th { top: 32px; background: #edf0f2; font-weight: 700; }
    .schedule-table th:first-child, .schedule-table td:first-child { position: sticky; left: 0; z-index: 1; background: #edf0f2; text-align: left; min-width: 130px; }
    .schedule-table thead th:first-child { z-index: 3; background: #dce1e5; }
    .schedule-table td { background: #f6f7f8; }
    .schedule-table td input[type="text"] { width: 70px; max-width: 100%; padding: 3px 1px; border: 1px solid transparent; border-radius: 2px; background: transparent; text-align: center; font: inherit; font-size: 13px; font-weight: 600; }
    .schedule-table td input[type="text"]:hover { border-color: #94a3b8; background: white; }
    .schedule-table td input[type="text"]:focus { outline: 2px solid #2563eb; background: white; }
    .schedule-table td.hours-total { min-width: 48px; font-weight: 700; background: #e8ecef; }
    .edit-actions { display: flex; gap: 8px; margin-top: 12px; }
    .totals { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin: 14px 0; }
    .totals table { min-width: 0; }
    .totals h3 { margin: 0 0 8px; }
    .auth-view main { max-width: 480px; }
    .auth-card { margin-top: 10vh; }
    .auth-card label { display: block; margin-top: 12px; }
    .auth-card input { margin-bottom: 4px; }
    .auth-card button { margin-top: 14px; }
    #auth-status { min-height: 1.4em; margin-top: 12px; color: #b91c1c; }
    @media (max-width: 800px) { .grid { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <div id="auth-view" class="auth-view" hidden>
    <header><h1>Weekly Shift Scheduler</h1></header>
    <main>
      <section id="setup-view" class="card auth-card" hidden>
        <h2>Create scheduler login</h2>
        <p>Create the local account used to protect this schedule.</p>
        <form id="setup-form">
          <label>Username<input id="setup-username" autocomplete="username" required minlength="3" maxlength="80"></label>
          <label>Password<input id="setup-password" type="password" autocomplete="new-password" required minlength="12"></label>
          <label>Confirm password<input id="setup-confirm-password" type="password" autocomplete="new-password" required minlength="12"></label>
          <button type="submit">Create Login</button>
        </form>
      </section>
      <section id="login-view" class="card auth-card" hidden>
        <h2>Sign in</h2>
        <form id="login-form">
          <label>Username<input id="login-username" autocomplete="username" required></label>
          <label>Password<input id="login-password" type="password" autocomplete="current-password" required></label>
          <button type="submit">Sign In</button>
        </form>
      </section>
      <div id="auth-status" role="status" aria-live="polite"></div>
    </main>
  </div>
  <div id="app-view" hidden>
  <header>
    <h1>Weekly Shift Scheduler</h1>
    <div>Signed in as <span id="current-user"></span> <button id="logout" class="secondary">Sign Out</button></div>
  </header>
  <main>
    <div class="actions">
      <button id="generate">Generate This Week</button>
      <button class="secondary" id="reload">Reload Data</button>
    </div>
    <div class="grid">
      <section class="card">
        <h2>Employees</h2>
        <ul id="employees"></ul>
        <input id="employee-name" placeholder="New employee name">
        <button id="add">Add Employee</button>
        <div class="employee-editor" id="employee-editor" hidden>
          <h3>Edit information: <span id="editing-employee"></span></h3>
          <label>Email<input id="info-email" type="email" autocomplete="email"></label>
          <label>Phone<input id="info-phone" type="tel" autocomplete="tel"></label>
          <label>Role<input id="info-role"></label>
          <label>Availability<input id="info-availability"></label>
          <label>Time off requests / notes<textarea id="info-time-off"></textarea></label>
          <button id="save-employee-info">Save Information</button>
        </div>
      </section>
      <section class="card">
        <h2>Schedule</h2>
        <p>Edit each cell with a range such as <strong>7a-3p</strong>; leave blank or enter <strong>Off</strong> for a day off.</p>
        <div class="schedule-table">
          <table id="schedule-table">
            <colgroup></colgroup>
            <thead></thead>
            <tbody></tbody>
          </table>
        </div>
        <div class="edit-actions">
          <button id="save-schedule">Save Manual Changes</button>
        </div>
        <div class="totals">
          <section>
            <h3>This Week</h3>
            <table id="weekly-totals"><thead><tr><th>Employee</th><th>Hours</th></tr></thead><tbody></tbody></table>
          </section>
          <section>
            <h3 id="monthly-totals-title">Running Month</h3>
            <table id="monthly-totals"><thead><tr><th>Employee</th><th>Hours</th></tr></thead><tbody></tbody></table>
          </section>
        </div>
        <pre id="schedule">Loading schedule data...</pre>
        <div class="status" id="status"></div>
      </section>
    </div>
  </main>
  </div>
  <script>
    let employeeInfo = {};
    let selectedEmployee = null;
    async function api(path, options) {
      const response = await fetch(path, options);
      const data = await response.json();
      if (!response.ok) {
        if (response.status === 401 && !path.startsWith("/api/auth/")) {
          await refreshAuthState();
        }
        throw new Error(data.error || "Request failed");
      }
      return data;
    }
    async function refreshAuthState() {
      try {
        const response = await fetch("/api/auth/status");
        const state = await response.json();
        if (!response.ok) throw new Error(state.error || "Could not check login status.");
        const authView = document.querySelector("#auth-view");
        const appView = document.querySelector("#app-view");
        if (state.authenticated) {
          authView.hidden = true;
          appView.hidden = false;
          document.querySelector("#current-user").textContent = state.username;
          await reload();
          return;
        }
        appView.hidden = true;
        authView.hidden = false;
        document.querySelector("#setup-view").hidden = !state.setup_required;
        document.querySelector("#login-view").hidden = state.setup_required;
        document.querySelector("#auth-status").textContent = "";
      } catch (error) {
        document.querySelector("#auth-view").hidden = false;
        document.querySelector("#auth-status").textContent = error.message;
      }
    }
    async function reload() {
      try {
        const data = await api("/api/data");
        employeeInfo = data.employee_info;
        const list = document.querySelector("#employees");
        list.replaceChildren();
        data.employees.forEach(name => {
          const row = document.createElement("li");
          const label = document.createElement("button");
          label.className = "employee-name";
          label.textContent = name;
          label.onclick = () => selectEmployee(name);
          const actions = document.createElement("div");
          actions.className = "employee-actions";
          const email = document.createElement("button");
          email.textContent = "Email Schedule";
          email.className = "secondary";
          email.onclick = async () => {
            const recipient = employeeInfo[name]?.email;
            if (!recipient) {
              document.querySelector("#status").textContent =
                `Add an email address for ${name} before sending their schedule.`;
              selectEmployee(name);
              return;
            }
            if (!confirm(`Email this week's schedule to ${name} at ${recipient}?`)) return;
            try {
              await api(`/api/employees/${encodeURIComponent(name)}/email-schedule`, {method: "POST"});
              document.querySelector("#status").textContent = `Schedule emailed to ${name}.`;
            } catch (error) { document.querySelector("#status").textContent = error.message; }
          };
          const remove = document.createElement("button");
          remove.textContent = "Delete";
          remove.className = "danger";
          remove.onclick = async () => {
            if (!confirm(`Delete ${name}?`)) return;
            try {
              await api("/api/employees/" + encodeURIComponent(name), {method: "DELETE"});
              await reload();
            } catch (error) { document.querySelector("#status").textContent = error.message; }
          };
          actions.append(email, remove);
          row.append(label, actions);
          list.append(row);
        });
        if (selectedEmployee && data.employees.includes(selectedEmployee)) {
          fillEmployeeInfo(selectedEmployee);
        } else if (selectedEmployee) {
          selectedEmployee = null;
          document.querySelector("#employee-editor").hidden = true;
        }
        document.querySelector("#status").textContent = data.status;
        await loadSchedule();
      } catch (error) { document.querySelector("#status").textContent = error.message; }
    }
    function renderTotals(tableId, totals) {
      const tbody = document.querySelector(`#${tableId} tbody`);
      tbody.replaceChildren();
      Object.entries(totals).forEach(([employee, hours]) => {
        const row = document.createElement("tr");
        const name = document.createElement("td");
        const value = document.createElement("td");
        name.textContent = employee;
        value.textContent = `${Number(hours).toLocaleString()} hours`;
        row.append(name, value);
        tbody.append(row);
      });
      if (!Object.keys(totals).length) {
        const row = document.createElement("tr");
        const empty = document.createElement("td");
        empty.colSpan = 2;
        empty.textContent = "No scheduled hours";
        row.append(empty);
        tbody.append(row);
      }
    }
    function selectEmployee(name) {
      selectedEmployee = name;
      document.querySelector("#employee-editor").hidden = false;
      fillEmployeeInfo(name);
    }
    function fillEmployeeInfo(name) {
      const details = employeeInfo[name] || {};
      document.querySelector("#editing-employee").textContent = name;
      document.querySelector("#info-email").value = details.email || "";
      document.querySelector("#info-phone").value = details.phone || "";
      document.querySelector("#info-role").value = details.role || "";
      document.querySelector("#info-availability").value = details.availability || "";
      document.querySelector("#info-time-off").value = details.time_off_requests || "";
    }
    async function loadSchedule() {
      try {
        const data = await api("/api/schedule");
        const table = document.querySelector("#schedule-table");
        const colgroup = table.querySelector("colgroup");
        const thead = table.querySelector("thead");
        const tbody = table.querySelector("tbody");
        colgroup.replaceChildren();
        const employeeColumn = document.createElement("col");
        employeeColumn.style.width = "110px";
        colgroup.append(employeeColumn);
        data.days.forEach(() => {
          const dayColumn = document.createElement("col");
          dayColumn.style.width = "75px";
          colgroup.append(dayColumn);
        });
        const hoursColumn = document.createElement("col");
        hoursColumn.style.width = "50px";
        colgroup.append(hoursColumn);
        thead.replaceChildren();
        tbody.replaceChildren();

        const headerRow = document.createElement("tr");
        const employeeHeader = document.createElement("th");
        employeeHeader.rowSpan = 2;
        employeeHeader.textContent = "Employee";
        headerRow.append(employeeHeader);
        const dateHeaderRow = document.createElement("tr");
        data.days.forEach(day => {
          const date = new Date(day + "T12:00:00");
          const weekdayHeader = document.createElement("th");
          weekdayHeader.textContent = date.toLocaleDateString(undefined, {
            weekday: "long"
          }).toUpperCase();
          headerRow.append(weekdayHeader);
          const dateHeader = document.createElement("th");
          dateHeader.textContent = date.toLocaleDateString(undefined, {
            month: "short", day: "numeric"
          });
          dateHeaderRow.append(dateHeader);
        });
        const hoursHeader = document.createElement("th");
        hoursHeader.rowSpan = 2;
        hoursHeader.textContent = "Hrs";
        headerRow.append(hoursHeader);
        thead.append(headerRow, dateHeaderRow);

        data.employees.forEach(employee => {
          const row = document.createElement("tr");
          const nameCell = document.createElement("td");
          nameCell.textContent = employee;
          row.append(nameCell);
          data.days.forEach(day => {
            const cell = document.createElement("td");
            const input = document.createElement("input");
            input.type = "text";
            input.value = data.assignments[day]?.[employee]?.time_range || "";
            input.placeholder = "Off";
            input.dataset.employee = employee;
            input.dataset.day = day;
            input.setAttribute("aria-label", `${employee} shift on ${day}; enter a range such as 7a-3p or Off`);
            cell.append(input);
            row.append(cell);
          });
          const hoursCell = document.createElement("td");
          hoursCell.className = "hours-total";
          hoursCell.textContent = Number(data.weekly_totals[employee] || 0).toLocaleString();
          row.append(hoursCell);
          tbody.append(row);
        });
        renderTotals("weekly-totals", data.weekly_totals);
        renderTotals("monthly-totals", data.monthly_totals);
        document.querySelector("#monthly-totals-title").textContent =
          `Running Month (${data.month_name})`;
        document.querySelector("#schedule").textContent =
          data.assignments && Object.keys(data.assignments).length
            ? "Generate or edit assignments, then save manual changes."
            : "No schedule saved for this week.";
      } catch (error) { document.querySelector("#status").textContent = error.message; }
    }
    document.querySelector("#generate").onclick = async () => {
      try {
        const data = await api("/api/generate", {method: "POST"});
        document.querySelector("#schedule").textContent = data.report;
        document.querySelector("#status").textContent = "Schedule generated.";
        await loadSchedule();
      } catch (error) { document.querySelector("#status").textContent = error.message; }
    };
    document.querySelector("#save-schedule").onclick = async () => {
      const assignments = {};
      document.querySelectorAll("#schedule-table input[type=text]").forEach(input => {
        if (!assignments[input.dataset.day]) assignments[input.dataset.day] = {};
        assignments[input.dataset.day][input.dataset.employee] = {
          time_range: input.value.trim()
        };
      });
      try {
        const data = await api("/api/schedule", {
          method: "PUT",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({assignments})
        });
        document.querySelector("#schedule").textContent = data.report;
        document.querySelector("#status").textContent = "Manual shift changes saved.";
        await loadSchedule();
      } catch (error) { document.querySelector("#status").textContent = error.message; }
    };
    document.querySelector("#add").onclick = async () => {
      const input = document.querySelector("#employee-name");
      const name = input.value.trim();
      if (!name) return;
      try {
        await api("/api/employees", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({name})
        });
        input.value = "";
        await reload();
      } catch (error) { document.querySelector("#status").textContent = error.message; }
    };
    document.querySelector("#save-employee-info").onclick = async () => {
      if (!selectedEmployee) return;
      const details = {
        email: document.querySelector("#info-email").value.trim(),
        phone: document.querySelector("#info-phone").value.trim(),
        role: document.querySelector("#info-role").value.trim(),
        availability: document.querySelector("#info-availability").value.trim(),
        time_off_requests: document.querySelector("#info-time-off").value.trim()
      };
      try {
        await api(`/api/employees/${encodeURIComponent(selectedEmployee)}/info`, {
          method: "PUT",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify(details)
        });
        employeeInfo[selectedEmployee] = details;
        document.querySelector("#status").textContent =
          `Saved information for ${selectedEmployee}.`;
      } catch (error) { document.querySelector("#status").textContent = error.message; }
    };
    document.querySelector("#setup-form").onsubmit = async event => {
      event.preventDefault();
      const password = document.querySelector("#setup-password").value;
      if (password !== document.querySelector("#setup-confirm-password").value) {
        document.querySelector("#auth-status").textContent = "Passwords do not match.";
        return;
      }
      try {
        await api("/api/auth/setup", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({
            username: document.querySelector("#setup-username").value,
            password
          })
        });
        document.querySelector("#setup-password").value = "";
        document.querySelector("#setup-confirm-password").value = "";
        await refreshAuthState();
      } catch (error) { document.querySelector("#auth-status").textContent = error.message; }
    };
    document.querySelector("#login-form").onsubmit = async event => {
      event.preventDefault();
      try {
        await api("/api/auth/login", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({
            username: document.querySelector("#login-username").value,
            password: document.querySelector("#login-password").value
          })
        });
        document.querySelector("#login-password").value = "";
        await refreshAuthState();
      } catch (error) { document.querySelector("#auth-status").textContent = error.message; }
    };
    document.querySelector("#logout").onclick = async () => {
      try {
        await api("/api/auth/logout", {method: "POST"});
        await refreshAuthState();
      } catch (error) { document.querySelector("#status").textContent = error.message; }
    };
    document.querySelector("#reload").onclick = reload;
    refreshAuthState();
  </script>
</body>
</html>"""


def public_error(message, status=400):
    return jsonify(error=message), status


@app.get("/api/data")
def api_data():
    try:
        history = scheduler.load_schedule_history()
        employees = scheduler.get_employee_roster(history)
        saved_info = history.get("employee_info", {})
        if not isinstance(saved_info, dict):
            return public_error("Invalid employee information in schedule history.", 500)
        employee_info = {}
        for employee in employees:
            details = saved_info.get(employee, {})
            if not isinstance(details, dict):
                return public_error("Invalid employee information in schedule history.", 500)
            normalized = {}
            for field in EMPLOYEE_INFO_FIELDS:
                value = details.get(field, "")
                if not isinstance(value, str):
                    return public_error("Invalid employee information in schedule history.", 500)
                normalized[field] = value
            employee_info[employee] = normalized
        return jsonify(
            employees=employees,
            employee_info=employee_info,
            shifts=scheduler.get_shift_types(history),
            status="Loaded employee and shift data.",
        )
    except (OSError, ValueError) as error:
        return public_error(str(error), 500)


def find_employee(employees, name):
    return next(
        (employee for employee in employees if employee.casefold() == name.casefold()),
        None,
    )


@app.put("/api/employees/<name>/info")
def save_employee_info(name):
    try:
        history = scheduler.load_schedule_history()
        employees = scheduler.get_employee_roster(history)
        employee = find_employee(employees, name)
        if employee is None:
            return public_error("Employee not found.", 404)

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return public_error("Employee information must be an object.")
        details = {}
        for field in EMPLOYEE_INFO_FIELDS:
            value = payload.get(field, "")
            if not isinstance(value, str):
                return public_error(f"{field.replace('_', ' ').title()} must be text.")
            details[field] = value.strip()

        address = details["email"]
        if address and (
            parseaddr(address)[1] != address
            or address.count("@") != 1
            or any(character.isspace() for character in address)
        ):
            return public_error("Enter a valid email address.")

        employee_info = history.setdefault("employee_info", {})
        if not isinstance(employee_info, dict):
            return public_error("Invalid employee information in schedule history.", 500)
        employee_info[employee] = details
        scheduler.save_schedule_history(history)
        return jsonify(employee=employee, employee_info=details)
    except OSError as error:
        return public_error(str(error), 500)


@app.post("/api/employees/<name>/email-schedule")
def email_employee_schedule(name):
    try:
        history = scheduler.load_schedule_history()
        employees = scheduler.get_employee_roster(history)
        employee = find_employee(employees, name)
        if employee is None:
            return public_error("Employee not found.", 404)

        week_start = current_week_start()
        week_key = week_start.isoformat()
        weeks = history.get("weeks", {})
        if week_key not in weeks:
            return public_error("Generate or save this week's schedule before emailing it.")

        employee_info = history.get("employee_info", {})
        details = employee_info.get(employee, {}) if isinstance(employee_info, dict) else {}
        recipient = details.get("email", "") if isinstance(details, dict) else ""
        if not recipient:
            return public_error(f"Add an email address for {employee} before sending.")

        schedule = {
            week_start + timedelta(days=offset): [] for offset in range(7)
        }
        for entry in weeks[week_key]:
            day = date.fromisoformat(entry["date"])
            schedule[day].append(
                (
                    entry.get("shift_name", "Manual"),
                    entry.get("shift_time", ""),
                    entry["employee"],
                    float(entry["hours"]),
                )
            )
        monthly_hours = scheduler.get_monthly_hours(
            history, week_start.strftime("%Y-%m")
        )
        scheduler.send_employee_schedule(
            employee,
            recipient,
            schedule,
            week_start,
            float(monthly_hours.get(employee, 0)),
        )
        return jsonify(employee=employee, recipient=recipient, sent=True)
    except (OSError, smtplib.SMTPException, ValueError, KeyError, TypeError) as error:
        return public_error(f"Email was not sent: {error}", 502)


@app.post("/api/generate")
def api_generate():
    try:
        history = scheduler.load_schedule_history()
        employees = scheduler.get_employee_roster(history)
        shifts = scheduler.get_shift_types(history)
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        schedule, _ = scheduler.create_weekly_schedule(employees, week_start, shifts)
        history["employees"] = employees
        history["shifts"] = {name: [time, hours] for name, (time, hours) in shifts.items()}
        scheduler.save_week_schedule(history, week_start, schedule)
        totals = scheduler.get_monthly_hours(history, today.strftime("%Y-%m"))
        report = scheduler.format_schedule_report(schedule, employees, shifts, week_start, totals)
        return jsonify(report=report)
    except (OSError, ValueError) as error:
        return public_error(str(error), 400)


def current_week_start():
    today = date.today()
    return today - timedelta(days=today.weekday())


def normalized_time_range(value):
    try:
        start, end = value.split(" - ", 1)
        start_time = datetime.strptime(start, "%I:%M %p").strftime("%H:%M")
        end_time = datetime.strptime(end, "%I:%M %p").strftime("%H:%M")
    except (AttributeError, ValueError):
        return "", ""
    return start_time, end_time


def compact_time(value):
    parsed = datetime.strptime(value, "%H:%M")
    hour = parsed.hour % 12 or 12
    minutes = f":{parsed.minute:02d}" if parsed.minute else ""
    suffix = "a" if parsed.hour < 12 else "p"
    return f"{hour}{minutes}{suffix}"


def parse_manual_time_range(value):
    match = re.fullmatch(
        r"\s*(\d{1,2})(?::(\d{2}))?\s*([ap])?\s*-\s*"
        r"(\d{1,2})(?::(\d{2}))?\s*([ap])?\s*",
        value,
        re.IGNORECASE,
    )
    if not match:
        raise ValueError("Enter a shift like 7a-3p, or leave it blank for Off.")

    start_hour, start_minute, start_period, end_hour, end_minute, end_period = (
        match.groups()
    )
    if not start_period:
        raise ValueError("Include a or p on the start time, such as 7a-3p.")
    start_hour = int(start_hour)
    end_hour = int(end_hour)
    start_minute = int(start_minute or 0)
    end_minute = int(end_minute or 0)
    if (
        not 1 <= start_hour <= 12
        or not 1 <= end_hour <= 12
        or start_minute > 59
        or end_minute > 59
    ):
        raise ValueError("Shift times must be valid 12-hour clock times.")

    start_total = (start_hour % 12) * 60 + start_minute
    if start_period.lower() == "p":
        start_total += 12 * 60
    if end_period:
        end_total = (end_hour % 12) * 60 + end_minute
        if end_period.lower() == "p":
            end_total += 12 * 60
    else:
        end_total = (end_hour % 12) * 60 + end_minute
        if start_period.lower() == "p":
            end_total += 12 * 60
        if end_total <= start_total:
            end_total = (end_total + 12 * 60) % (24 * 60)
    if end_total <= start_total:
        end_total += 24 * 60
    duration = end_total - start_total
    if duration >= 24 * 60:
        raise ValueError("Start and end times must be different and less than 24 hours apart.")

    start_time = f"{(start_total // 60) % 24:02d}:{start_total % 60:02d}"
    end_clock = end_total % (24 * 60)
    end_time = f"{end_clock // 60:02d}:{end_clock % 60:02d}"
    return start_time, end_time, duration / 60


@app.get("/api/schedule")
def api_schedule():
    try:
        history = scheduler.load_schedule_history()
        employees = scheduler.get_employee_roster(history)
        shifts = scheduler.get_shift_types(history)
        week_start = current_week_start()
        assignments = {}
        entries = history["weeks"].get(week_start.isoformat(), [])
        for entry in entries:
            employee = entry.get("employee")
            day = entry.get("date")
            if employee in employees and day:
                start_time = entry.get("start_time", "")
                end_time = entry.get("end_time", "")
                if not start_time or not end_time:
                    shift_name = entry.get("shift_name")
                    shift_details = shifts.get(shift_name)
                    time_range = entry.get(
                        "shift_time",
                        shift_details[0] if shift_details else "",
                    )
                    start_time, end_time = normalized_time_range(time_range)
                assignments.setdefault(day, {})[employee] = {
                    "start_time": start_time,
                    "end_time": end_time,
                    "time_range": (
                        f"{compact_time(start_time)}-{compact_time(end_time)}"
                        if start_time and end_time
                        else ""
                    ),
                }
        days = [
            (week_start + timedelta(days=offset)).isoformat()
            for offset in range(7)
        ]
        weekly_totals = {employee: 0 for employee in employees}
        for entry in entries:
            employee = entry.get("employee")
            if employee in weekly_totals:
                weekly_totals[employee] += float(entry.get("hours", 0) or 0)
        monthly_totals = scheduler.get_monthly_hours(
            history, week_start.strftime("%Y-%m")
        )
        monthly_values = {
            employee: float(monthly_totals.get(employee, 0))
            for employee in employees
        }
        return jsonify(
            employees=employees,
            shifts=[
                {"name": name, "time": details[0], "hours": details[1]}
                for name, details in shifts.items()
            ],
            days=days,
            assignments=assignments,
            weekly_totals=weekly_totals,
            monthly_totals=monthly_values,
            month_name=date.today().strftime("%B %Y"),
        )
    except (OSError, ValueError) as error:
        return public_error(str(error), 500)


@app.put("/api/schedule")
def api_save_schedule():
    try:
        history = scheduler.load_schedule_history()
        employees = scheduler.get_employee_roster(history)
        shifts = scheduler.get_shift_types(history)
        payload = request.get_json(silent=True) or {}
        assignments = payload.get("assignments")
        if not isinstance(assignments, dict):
            return public_error("Assignments must be an object.")

        week_start = current_week_start()
        valid_days = {
            (week_start + timedelta(days=offset)).isoformat()
            for offset in range(7)
        }
        entries = []
        for day, employee_assignments in assignments.items():
            if day not in valid_days:
                return public_error(f"Invalid schedule date: {day}.")
            if not isinstance(employee_assignments, dict):
                return public_error("Each date must contain employee assignments.")
            for employee, time_values in employee_assignments.items():
                if employee not in employees:
                    return public_error(f"Unknown employee: {employee}.")
                if not isinstance(time_values, dict):
                    return public_error("Each shift needs a time range.")
                time_range = time_values.get("time_range")
                if time_range is not None:
                    if not isinstance(time_range, str):
                        return public_error("Enter a shift like 7a-3p, or leave it blank for Off.")
                    if not time_range.strip() or time_range.strip().casefold() == "off":
                        continue
                    try:
                        start_time, end_time, hours = parse_manual_time_range(time_range)
                    except ValueError as error:
                        return public_error(str(error))
                else:
                    start_time = time_values.get("start_time", "")
                    end_time = time_values.get("end_time", "")
                    if start_time == "" and end_time == "":
                        continue
                    if not isinstance(start_time, str) or not isinstance(end_time, str):
                        return public_error("Shift times must use the HH:MM format.")
                    try:
                        start = datetime.strptime(start_time, "%H:%M")
                        end = datetime.strptime(end_time, "%H:%M")
                    except ValueError:
                        return public_error("Shift times must use the HH:MM format.")
                    if start.strftime("%H:%M") != start_time or end.strftime("%H:%M") != end_time:
                        return public_error("Shift times must use the HH:MM format.")
                    duration_minutes = int((end - start).total_seconds() // 60)
                    if duration_minutes <= 0:
                        duration_minutes += 24 * 60
                    if duration_minutes == 24 * 60:
                        return public_error("Start and end times must be different.")
                    hours = duration_minutes / 60
                entries.append(
                    {
                        "date": day,
                        "shift_name": "Manual",
                        "shift_time": f"{start_time} - {end_time}",
                        "start_time": start_time,
                        "end_time": end_time,
                        "employee": employee,
                        "hours": hours,
                    }
                )

        history["employees"] = employees
        history["shifts"] = {
            name: [time, hours] for name, (time, hours) in shifts.items()
        }
        history.setdefault("weeks", {})[week_start.isoformat()] = entries
        scheduler.save_schedule_history(history)
        totals = scheduler.get_monthly_hours(history, week_start.strftime("%Y-%m"))
        schedule = {}
        for day in valid_days:
            schedule_date = date.fromisoformat(day)
            schedule[schedule_date] = [
                (
                    entry["shift_name"],
                    entry["shift_time"],
                    entry["employee"],
                    entry["hours"],
                )
                for entry in entries
                if entry["date"] == day
            ]
        schedule = dict(sorted(schedule.items()))
        report = scheduler.format_schedule_report(
            schedule, employees, shifts, week_start, totals
        )
        return jsonify(report=report)
    except (OSError, ValueError) as error:
        return public_error(str(error), 500)


@app.post("/api/employees")
def add_employee():
    history = scheduler.load_schedule_history()
    employees = scheduler.get_employee_roster(history)
    name = (request.get_json(silent=True) or {}).get("name", "").strip()
    if not name:
        return public_error("Employee name cannot be blank.")
    if any(employee.casefold() == name.casefold() for employee in employees):
        return public_error(f"{name} is already listed.")
    employees.append(name)
    history["employees"] = employees
    try:
        scheduler.save_schedule_history(history)
    except OSError as error:
        return public_error(str(error), 500)
    return jsonify(employee=name)


@app.delete("/api/employees/<name>")
def delete_employee(name):
    history = scheduler.load_schedule_history()
    employees = scheduler.get_employee_roster(history)
    if len(employees) <= 1:
        return public_error("Keep at least one employee on the roster.")
    matching = next(
        (employee for employee in employees if employee.casefold() == name.casefold()),
        None,
    )
    if matching is None:
        return public_error("Employee not found.", 404)
    employees.remove(matching)
    history["employees"] = employees
    employee_info = history.get("employee_info")
    if isinstance(employee_info, dict):
        employee_info.pop(matching, None)
    try:
        scheduler.save_schedule_history(history)
    except OSError as error:
        return public_error(str(error), 500)
    return jsonify(deleted=matching)


def run_web_app(host="127.0.0.1", port=5001):
    url = f"http://{host}:{port}"
    print(f"Opening the scheduler at {url}", flush=True)
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    app.run(host=host, port=port, debug=False)
