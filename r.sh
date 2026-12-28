# Runs this folder's own Python (.venv).  To make it again: python3.15 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
exec "$(dirname "$0")/.venv/bin/python" "$@"
