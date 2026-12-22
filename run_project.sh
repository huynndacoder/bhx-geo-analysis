#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$PWD"
PY="${PYTHON:-$ROOT/.venv/bin/python}"
DPY="${DASHBOARD_PYTHON:-$PY}"
if [[ -z "${DASHBOARD_PYTHON:-}" && -x "$ROOT/.venv-demo/bin/python" ]]; then
  DPY="$ROOT/.venv-demo/bin/python"
fi
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-2}" OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
if [[ -d "$ROOT/.deps" ]]; then export PYTHONPATH="$ROOT/.deps${PYTHONPATH:+:$PYTHONPATH}"; fi
case "${1:-dashboard}" in
  dashboard)
    cd hcmc_accessibility/revised
    exec "$DPY" -m streamlit run dashboard.py --server.address 127.0.0.1 --server.port "${PORT:-8507}"
    ;;
  matrix)
    "$PY" hcmc_accessibility/scripts/build_candidate_matrix.py
    ;;
  prepare)
    "$PY" hcmc_accessibility/revised/prepare.py
    "$PY" hcmc_accessibility/revised/eda_osm.py
    "$PY" hcmc_accessibility/revised/verify.py
    "$PY" hcmc_accessibility/revised/sensitivity.py
    "$PY" hcmc_accessibility/revised/benchmark.py
    "$PY" hcmc_accessibility/revised/data_dictionary.py
    "$PY" hcmc_accessibility/revised/publish_results.py
    ;;
  verify)
    "$PY" validate_bhx.py
    "$PY" hcmc_accessibility/revised/verify.py
    ;;
  rebuild)
    "$PY" scripts/download_external.py
    "$PY" validate_bhx.py
    "$PY" scripts/prepare_store_join.py
    "$PY" hcmc_accessibility/scripts/network_pilot.py
    "$PY" hcmc_accessibility/scripts/edge_accessibility.py
    "$PY" hcmc_accessibility/scripts/build_candidate_matrix.py
    bash "$ROOT/run_project.sh" prepare
    ;;
  *) echo "Usage: $0 {dashboard|matrix|prepare|verify|rebuild}" >&2; exit 2 ;;
esac
