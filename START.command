#!/bin/bash
set -e
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! .venv/bin/python -c 'import flask, sklearn, numpy' 2>/dev/null; then
  echo "First setup needs internet. Installing only in the project's .venv folder."
  PYTHON=""
  for p in python3.12 python3.13 python3.11 python3; do
    if command -v "$p" >/dev/null && "$p" -c "import sys; assert (3,11)<=sys.version_info[:2]<=(3,13)" 2>/dev/null; then
      PYTHON="$p"; break
    fi
  done
  if [ -z "$PYTHON" ]; then
    echo "Install Python 3.12 from python.org, then reopen this file."
    exit 1
  fi
  "$PYTHON" -m venv .venv
  .venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
fi
exec .venv/bin/python run.py "$@"
