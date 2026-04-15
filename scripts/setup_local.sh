#!/usr/bin/env bash

set -e

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

if [ ! -f ".env" ]; then
  cp .env .env
  echo "Created .env from .env.example. Please edit your database password if needed."
fi

echo "Local Python environment is ready."
echo "Next:"
echo "1. Start MySQL locally or run: docker compose up -d db"
echo "2. Edit .env"
echo "3. Run: python src/main.py"
