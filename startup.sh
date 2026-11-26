#!/usr/bin/env bash
set -euo pipefail

if [[ -f antenv/bin/activate ]]; then
	source antenv/bin/activate
fi

exec python -m uvicorn saitynai.main:app --host 0.0.0.0 --port "${PORT:-8000}"