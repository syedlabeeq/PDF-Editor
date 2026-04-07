#!/usr/bin/env bash
# ─── PDF Editor v0.1 — run script ───
# Creates venv if missing, installs deps, runs the server,
# and cleans up on CTRL+C before exiting.
set -e
cd "$(dirname "$0")"

# ── 1. Create .venv if it doesn't exist ──
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment…"
  python3 -m venv .venv
fi

# ── 2. Activate the venv ──
echo -e "\033[1;31m>>> Activating virtual environment (.venv)…\033[0m"
source .venv/bin/activate

# ── 3. Install missing packages ──
# pip --quiet check returns non-zero if deps are broken/missing
if ! pip --quiet --disable-pip-version-check install --dry-run -r requirements.txt 2>/dev/null | grep -q "Would install"; then
  : # all packages already satisfied
else
  echo "Installing dependencies…"
  pip install --quiet -r requirements.txt
fi
# Simpler fallback: just run install (pip is fast when everything is cached)
pip install --quiet -r requirements.txt

export PYTHONPATH="."

# ── 4. Trap CTRL+C: stop server, clean jobs, deactivate, exit ──
cleanup() {
  echo ""
  echo "Stopping server…"
  # Send SIGTERM to uvicorn and wait for it to fully exit
  if [[ -n "$UVICORN_PID" ]] && kill -0 "$UVICORN_PID" 2>/dev/null; then
    kill -TERM "$UVICORN_PID" 2>/dev/null
    wait "$UVICORN_PID" 2>/dev/null
  fi
  echo "Cleaning up jobs…"
  python3 -c "
import shutil, pathlib
jobs = pathlib.Path('jobs')
count = 0
if jobs.exists():
    for d in jobs.iterdir():
        if d.is_dir():
            shutil.rmtree(d)
            count += 1
print(f'Removed {count} job(s).')
"
  echo -e "\033[1;31m>>> Deactivating virtual environment…\033[0m"
  deactivate 2>/dev/null || true
  echo "Done."
  exit 0
}
trap cleanup INT TERM

# ── 5. Run the server (no exec, so trap can fire) ──
echo "Starting PDF Editor v0.1 on http://localhost:8000"
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
UVICORN_PID=$!
wait $UVICORN_PID
