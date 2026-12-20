# Weekly Shift Scheduler

A Python-based shift scheduling application with three interfaces:

- **Browser interface** (recommended): generate, edit, save, print, and email schedules
- **Desktop interface**: a local Tkinter window
- **Command-line interface**: an interactive terminal menu

## Requirements

- Python 3
- Flask
- Tkinter, if you use the desktop interface

Install the Python dependency from the project directory:

```bash
python3 -m pip install -r requirements.txt
```

On macOS, Python can usually be installed with the Python.org installer or
Homebrew. Tkinter is included with many standard Python distributions.

## Browser interface

Start the web scheduler:

```bash
python3 ShiftSchedulerApp.py
```

The application opens `http://127.0.0.1:5001` in your default browser. The first
browser launch requires you to create a username and password. This login protects
the local scheduler at that address.

You can also start it directly:

```bash
python3 ShiftSchedulerWeb.py
```

To stop the server, return to the terminal and press `Ctrl+C`.

## Desktop interface

```bash
python3 ShiftSchedulerApp.py --desktop
```

The desktop interface lets you manage employees and shift types, generate a
weekly schedule, save employee details, and print or email the schedule.

## Command-line interface

```bash
python3 NewFish.py
```

The command-line menu can create schedules and maintain employees and shift
types.

## Using the scheduler

- Employee and shift configuration is stored in `shift_totals.json`.
- Generated schedules are saved there as weekly history.
- Employee information and time-off notes are stored locally in the same file.
- Time-off notes are informational; they are not automatically applied as
  employee exclusions when generating assignments.
- Generating the schedule again for the current week replaces that week's saved
  schedule instead of adding duplicate monthly hours.
- Schedules are generated Monday through Sunday.
- Assignments distribute work fairly while avoiding multiple shifts for the same
  employee on the same day when enough employees are available.

## Login security

The browser login is stored locally in `scheduler_auth.json`. That file contains
a password hash and session secret, not the plaintext password.

Because the scheduler can also be opened at `127.0.0.1`, it is intended as a
local application. Do not expose it directly to an untrusted network. Back up
both JSON files before changing or replacing them.

## Email setup

Email scheduling requires an SMTP account and the following environment
variables:

| Variable | Required | Description |
|---|---:|---|
| `SMTP_HOST` | Yes | SMTP server hostname |
| `SMTP_PORT` | No | SMTP server port; defaults to `587` |
| `SMTP_USERNAME` | Yes | SMTP account username |
| `SMTP_PASSWORD` | Yes | SMTP account password or app password |
| `SMTP_SENDER_EMAIL` | No | From address; defaults to `SMTP_USERNAME` |

Example for macOS/Linux:

```bash
export SMTP_HOST="smtp.example.com"
export SMTP_PORT="587"
export SMTP_USERNAME="scheduler@example.com"
export SMTP_PASSWORD="your-app-password"
export SMTP_SENDER_EMAIL="scheduler@example.com"

python3 ShiftSchedulerApp.py
```

Keep SMTP passwords out of source control and shell history when possible.

## Data files

- `shift_totals.json`: employees, shift types, employee details, and schedule history
- `scheduler_auth.json`: browser login credentials and session secret

The existing `.gitignore` excludes `scheduler_auth.json` and local virtual
environments. Use separate credentials for any deployment or shared environment.