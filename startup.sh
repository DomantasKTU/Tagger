#!/usr/bin/env bash
set -euo pipefail

export PYTHONPATH="$PWD/.python_packages/lib/site-packages${PYTHONPATH:+:$PYTHONPATH}"
exec python -m uvicorn saitynai.main:app --host 0.0.0.0 --port "${PORT:-8000}"