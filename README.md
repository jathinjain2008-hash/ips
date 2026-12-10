# Smart Classroom Power Management System

A small Flask and SQLite project for reporting classroom power-socket problems. Students can submit a report and check its status with a private reference. Administrators can review reports, locate the classroom and row, and update progress.

## Requirements

- Python 3.10 or newer
- A terminal in VS Code

## Run locally

Open the project folder in VS Code, then run these commands in the integrated PowerShell terminal:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> in a browser. The SQLite database is created automatically at `instance/complaints.db` and remains there between runs.

If PowerShell blocks environment activation, run the interpreter and pip directly:

```powershell
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe app.py
```

## Administrator access

Open <http://127.0.0.1:5000/admin/login>. The local demonstration defaults are:

- Username: `admin`
- Password: `classroom123`

Set your own values before starting the app when needed:

```powershell
$env:ADMIN_USERNAME = "facilities"
$env:ADMIN_PASSWORD = "choose-a-local-password"
$env:SECRET_KEY = "replace-this-with-a-long-random-value"
python app.py
```

These values apply to the current terminal session. Change the demonstration credentials and secret before using the app beyond a local classroom demo. The built-in Flask development server is intended for local use, not public deployment.

## Deploy to Vercel

The repository includes a Vercel Python function entry point and route rewrite. Import the GitHub repository into Vercel and deploy it with the project root as the root directory. Configure `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD` as Vercel environment variables before deploying; do not use the demonstration credentials on a public deployment.

Vercel functions can write only to temporary storage. This app uses `/tmp/classroom_power.db` there so the function can start, but that SQLite database is not durable and can be reset or differ between function instances. For persistent complaints on Vercel, connect a managed database and configure its connection in the app instead of relying on SQLite.

## Test

Run the workflow tests with:

```powershell
python -m unittest discover -s tests -v
```

## Project layout

```text
app.py                  Flask routes and SQLite database setup
templates/              Student pages and administrator dashboard
static/style.css        Responsive styles
tests/test_app.py       Student and administrator workflow tests
instance/complaints.db  Created automatically; excluded from Git
requirements.txt        Python dependency list
```

# ips
# ips
