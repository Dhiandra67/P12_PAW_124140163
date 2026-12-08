# Tugas 3 Pemweb: Inventaris Laboratorium

API FastAPI + SQLAlchemy + Alembic + PostgreSQL, dengan website React (hasil UTS)
yang mengambil data lewat fetch.

## Backend
```
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env          # isi password PostgreSQL di .env
python -m alembic upgrade head
python seed.py
python -m fastapi dev app/main.py
```
Dokumentasi API: http://127.0.0.1:8000/docs

## Frontend
```
cd frontend
npm install
copy .env.example .env
npm run dev
```
Website: http://localhost:5173
