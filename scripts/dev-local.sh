#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

python3 -m venv "${ROOT_DIR}/.venv"
source "${ROOT_DIR}/.venv/bin/activate"
pip install -r "${ROOT_DIR}/backend/requirements.txt"

(
  cd "${ROOT_DIR}/backend"
  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
) &
API_PID=$!

trap 'kill ${API_PID}' EXIT
cd "${ROOT_DIR}/frontend"
npm install
npm run dev

