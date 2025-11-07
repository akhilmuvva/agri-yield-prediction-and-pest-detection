Pest Detection Backend
======================

This is a Django-based backend for the pest detection prototype included with this repository.

Quick start (development):

1. Create and activate a Python virtual environment (recommended):

   powershell> python -m venv .venv
   powershell> .\.venv\Scripts\Activate.ps1

2. Install dependencies:

   powershell> pip install -r requirements.txt

3. Apply migrations and create the media folder:

   powershell> python manage.py migrate
   powershell> mkdir media

4. (Optional) Provide a trained Keras model file. The view looks for a model path in the MODEL_PATH environment variable. If not provided, prediction will be unavailable and the frontend will fallback to a mock.

   Place a model (Keras .h5) in backend/model.h5 and set the environment variable before running, for example using PowerShell:

   powershell> $env:MODEL_PATH = (Resolve-Path .\model.h5).Path

5. Run the dev server:

   powershell> python manage.py runserver 8000

API endpoint:

- POST /api/predict/ : accepts multipart/form-data with `image` file, `crop`, `location`. Returns JSON with prediction results.

Notes:

- This is development scaffolding. For production you should secure settings, configure allowed hosts, and use a production-grade model server.
- If you plan to use MongoDB (djongo), ensure MongoDB is running and credentials in settings.py are set.
