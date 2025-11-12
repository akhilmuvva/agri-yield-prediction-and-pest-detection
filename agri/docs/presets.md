# Presets

The app supports "category presets" — named threshold configurations that map numeric yield values to categories (e.g., Poor / Average / Good). Presets are stored server-side (Django model `CategoryPreset`) and exposed via the API.

How presets work
- Preset is JSON configuration (labels, thresholds, colors) stored in `CategoryPreset.config`.
- Frontend `YieldPrediction.jsx` will use a local preset (from `localStorage`) if present. If not, it will use the server `active_preset` returned by `/api/yield/model_info/`.

Preset management
- The frontend admin UI has been removed; server endpoints remain available and are public by project decision. This makes it easier to manage presets during development but removes built-in protection — consider adding authentication/authorization for production deployments.

Preset API endpoints:
- GET `/api/yield/presets/` — list presets
- POST `/api/yield/presets/` — create or update a preset (public)
- POST `/api/yield/presets/set_default/` — set an existing preset as the default (public)
- GET/PATCH/DELETE `/api/yield/presets/<id>/` — get/rename/delete a preset (public)

Example client JSON for creating a preset
```json
{
  "name": "RainySeason",
  "config": {
    "labels": ["Poor","Average","Good"],
    "thresholds": [2.5, 4.0],
    "colors": ["#b91c1c","#f59e0b","#16a34a"]
  }
}
```
