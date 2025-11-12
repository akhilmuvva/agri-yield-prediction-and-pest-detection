# Backend — Django API

The backend is a Django project under `backend/` providing the pest-detection API and a `yield_predictor` app that offers model upload and yield prediction endpoints.

Prerequisites
- Python 3.9+ installed on your machine (not required inside this repo). See troubleshooting if `python` is not on PATH.
- It's recommended to use a virtual environment.

Quick start (PowerShell)

```powershell
# from repository root
Set-Location -Path 'C:\Users\akhil\agri\agri\backend'
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Important endpoints
- POST `/api/yield/` — submit yield features and get a prediction JSON. Returns diagnostic fields like `model_loaded` and `model_used`.
- POST `/api/yield/upload_model/` — upload a Keras `.keras` model file and metadata (public in this repo's configuration).
- GET `/api/yield/model_info/` — returns model metadata and `active_preset` when available.
- Presets API: GET/POST `/api/yield/presets/`, POST `/api/yield/presets/set_default/`, GET/PATCH/DELETE `/api/yield/presets/<id>/` (endpoints are public in this repo).

Notes
- A migration `backend/yield_predictor/migrations/0003_categorypreset.py` is included to create the `CategoryPreset` table. Run `python manage.py migrate` to apply it.
- TensorFlow is optional and not listed in `requirements.txt`; install it only if you need to run model inference locally.
