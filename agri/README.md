# Agritech Hero (local)

Small Vite + React sample reproducing the hero UI from the screenshot. Files created under `src/`.

This repository contains two parts:
- Frontend: Vite + React app at the repo root (use `npm run dev` to preview).
- Backend: Django project in the `backend/` folder that provides pest-detection and yield prediction APIs.

Documentation
-------------
See the lightweight docs in the `docs/` folder for setup and developer notes:

- `docs/index.md` — docs home
- `docs/frontend.md` — frontend setup and env
- `docs/backend.md` — backend setup, migrations, and endpoints
 - `docs/presets.md` — presets usage (Model Admin UI removed)
- `docs/development.md` — development and branch notes
- `docs/troubleshooting.md` — common errors and fixes

Quick start (PowerShell):

```powershell
# frontend
cd C:\Users\akhil\agri\agri
npm install
npm run dev

# backend (in a separate shell)
Set-Location -Path 'C:\Users\akhil\agri\agri\backend'
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Place a background image at `public/hero.jpg` or update `--hero-bg` in `src/styles/hero.css`.
