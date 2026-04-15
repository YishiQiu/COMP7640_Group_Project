$ErrorActionPreference = "Stop"

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example. Please edit your database password if needed."
}

Write-Host "Local Python environment is ready."
Write-Host "Next:"
Write-Host "1. Start MySQL locally or run: docker compose up -d db"
Write-Host "2. Edit .env"
Write-Host "3. Run: .\.venv\Scripts\python.exe src/main.py"
