# Frontend — Vite + React

This project uses Vite + React for the UI located at the repository root (not `backend`).

Files of interest
- `index.html` — app shell
- `src/` — React source files
  - `src/App.jsx` — route registration
  - `src/components/` — components including `YieldPrediction.jsx` and `PestDetection.jsx`
- `package.json` — frontend scripts

Quick start (PowerShell)

```powershell
# from repository root
npm install
npm run dev
```

Build for production

```powershell
npm run build
# serve the build locally
npm run preview
```

Environment variables
- Use `.env` or `.env.local` with `VITE_API_BASE` pointing to the backend API (e.g. `http://localhost:8000/api`).

Notes
- `src/components/YieldPrediction.jsx` reads/writes local presets to `localStorage` keys `agri:categoryPreset` and `agri:categoryConfig`.
Note: The frontend no longer includes an admin UI. Model uploads and preset management are handled via the backend API.
