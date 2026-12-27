# SpecDesk

Multi-tenant FastAPI foundation for SpecDesk (Assignment 0).

## Setup (Windows PowerShell)

1. Create and activate the virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Configure environment variables:
   ```powershell
   Copy-Item .env.example .env
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
   Paste the generated key into `SECRET_KEY` in `.env`.
4. Run database migrations:
   ```powershell
   alembic upgrade head
   ```
5. Seed initial data (idempotent):
   ```powershell
   python -m app.db.seed
   ```
6. Start the API server:
   ```powershell
   uvicorn app.main:app --reload
   ```
7. Open Swagger UI at http://127.0.0.1:8000/docs or check `GET /health`.
