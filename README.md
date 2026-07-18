# Personal Expense Tracker

A Python expense tracker with two parts:

- **`app.py`** — Streamlit web app (this is the one to deploy for a live link).
- **`expense_tracker_cli.py`** — standalone terminal version (matches the classic assignment brief 1:1: menu, add/view/edit/delete, JSON file persistence, bonus matplotlib chart).

Both persist data with plain JSON file handling — no external database needed.

## Features
- Add expenses (amount, category, date, note)
- Category-wise and overall spending totals
- Daily / weekly / monthly trend charts
- Edit and delete existing records
- CSV export
- Data survives restarts via `expenses.json`

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
