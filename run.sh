#!/usr/bin/env bash
# Start both legacy services. Pharmacy :8101, Clinic :8102.
cd "$(dirname "$0")"
(cd pharmacy && exec ../.venv/bin/uvicorn app:app --port 8101 --reload) &
(cd clinic && exec ../.venv/bin/uvicorn app:app --port 8102 --reload) &
wait
