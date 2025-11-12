# Troubleshooting

Common issues and fixes

1) "Python was not found; run without arguments to install from the Microsoft Store"
- Cause: `python` is not on PATH in PowerShell. Fix by installing Python from python.org or use the `py` launcher. Then create and activate a venv:

```powershell
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
```

2) PowerShell refuses to run `.ps1` activation scripts
- Temporarily allow scripts in the session:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
. .\.venv\Scripts\Activate.ps1
```

3) Migrations don't apply or `CategoryPreset` table not found
- Ensure you're in the `backend` folder and the virtualenv is active, then run:

```powershell
python manage.py migrate
```

4) Uploading a model returns 403
- Because the project currently exposes upload endpoints as public, a 403 typically indicates either a server-side permission change, CSRF/session issues when calling from a browser, or that the endpoint expects different credentials. Check the backend server logs for a permission-related message.
- If you re-enable admin-only restrictions in production, create a superuser and use session auth or an API token when calling the upload endpoint from the frontend.

5) TensorFlow-related errors during pip install
- TensorFlow is not in `requirements.txt` by default. Install it only if you plan to run inference locally; use a suitable version for your Python (e.g., `pip install tensorflow==2.10.0`), and expect a longer install time.
