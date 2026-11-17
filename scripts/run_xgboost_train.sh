#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MM="$ROOT/.local/micromamba/bin/micromamba"
ENV="$ROOT/.venv-xgb"
export MAMBA_ROOT_PREFIX="$ROOT/.local/mamba"

if [[ ! -x "$MM" ]]; then
  echo "Micromamba not found. Run the XGBoost setup first from the project README notes."
  exit 1
fi

if [[ ! -d "$ENV" ]]; then
  echo "Creating XGBoost environment..."
  "$MM" create -y -p "$ENV" -c conda-forge python=3.12 xgboost pandas scikit-learn joblib numpy
fi

cd "$ROOT"
"$MM" run -p "$ENV" python scripts/08_train_xgboost.py "$@"