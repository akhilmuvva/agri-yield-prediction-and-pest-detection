# Development Notes

Key workflows

- Git branches created by the integration work:
  - `integrate/frontend-backend-models` — integration branch used during development
  - `frontend-only` — branch containing only frontend files for sharing
  - `full-stack` — branch restoring backend + frontend

- Share artifacts are in `shared_artifacts/` for offline transfer (git bundle + patch files).

Testing
- Frontend: run `npm run dev` and use the browser to exercise the `YieldPrediction` page.
- Backend: run `python manage.py runserver` and use curl or Postman to hit the API endpoints (the ModelAdmin UI was removed; use the preset endpoints directly).

Quality gates
- Run `python -m pip install -r requirements.txt` in backend venv to get Django and DRF.
- Run `python manage.py test` to run Django tests (if any are present).

Contribution tips
- Follow existing code style in `src/` (JSX + CSS modules).
- Avoid committing heavy ML artefacts to repository; prefer uploading models via the `/api/yield/upload_model/` endpoint or store them in releases/asset storage.
