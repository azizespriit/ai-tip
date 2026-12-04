# Setup Guide: Run This Project on Another PC (Windows)

This file explains how to set up the full project from zero on a new computer.

## 1. Install required software

Install these first:

- Git
- Docker Desktop (with Docker Compose)
- Python 3.13+
- Node.js 20+ (npm included)
- Ollama

Check installation:

```powershell
git --version
docker --version
docker compose version
python --version
node --version
npm --version
ollama --version
```

## 2. Clone the project

```powershell
git clone <YOUR_REPOSITORY_URL>
cd projet
```

## 3. Set environment files

Best option (recommended): copy these files from your old PC to the same paths:

- `backend/.env`
- `frontend/.env.local`
- `docker/.env`

If you do not have old env files, create new ones from examples:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env.local
```

Then edit `backend/.env` and set secure keys:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Use the first output for `JWT_SECRET_KEY` and the second output for `FERNET_KEY`.

## 4. Start infrastructure services

This starts PostgreSQL, Redis, Qdrant, and pgAdmin from Docker:

```powershell
cd docker
docker compose up -d
docker compose ps
cd ..
```

## 5. Set up backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
alembic upgrade head
```

Optional:

```powershell
python -m script.seed_admins
python -m app.cli.warmup
```

If PowerShell blocks activation, run this once in that terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## 6. Pull Ollama model

```powershell
ollama pull qwen3:4b-instruct
```

## 7. Run backend processes (3 terminals)

Open 3 terminals and run:

Terminal 1 (API):

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Terminal 2 (Worker):

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
dramatiq app.tasks --processes 2 --threads 4
```

Terminal 3 (Scheduler):

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.scheduler
```

## 8. Set up and run frontend

```powershell
cd frontend
npm install
npm run dev
```

## 9. Open the app

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Backend docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`
- pgAdmin: `http://localhost:5051` (or the port in `docker/.env`)

## 10. Quick troubleshooting

- If frontend cannot connect, check `NEXT_PUBLIC_API_URL` in `frontend/.env.local`.
- If backend fails on startup, re-check `backend/.env` values.
- If Docker services are down, run:

```powershell
cd docker
docker compose ps
docker compose logs --tail 100
```
