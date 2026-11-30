# 🌾 Agri Yield Prediction & Pest Detection

An agritech web app that **predicts crop yield** and **detects pests from leaf images** using deep learning.

## Structure
| Path | What's inside |
|---|---|
| `agri/` | Vite + React frontend (repo root of the app) |
| `agri/backend/` | Django backend serving the pest-detection and yield-prediction APIs |
| `agri/docs/` | Setup, backend endpoints, development and troubleshooting notes |

## Tech stack
Python · Django · TensorFlow / Keras · PyTorch · React · Vite

## Run it
```bash
# frontend
cd agri
npm install
npm run dev

# backend (separate terminal)
cd agri/backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

See [`agri/README.md`](agri/README.md) and [`agri/docs/`](agri/docs) for more detail.
