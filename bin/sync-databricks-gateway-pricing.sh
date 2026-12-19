#!/bin/sh
# Sync pi's models.json and tokscale's custom-pricing.json from the shared
# Databricks gateway catalog (dev-scripts: llm-installers/shared/models.json).
#
# Prices only change when that catalog changes (it is regenerated upstream by
# generate-models-json.sh and committed), so --pull first fetches the latest
# committed catalog before syncing — suitable for a periodic job.
#
# Usage:   sync-databricks-gateway-pricing.sh [--pull] [--profile NAME]
# Env:     LLM_MODELS_CATALOG  path to models.json (see the python scripts)
#          DATABRICKS_PROFILE  Databricks CLI profile (default: claude)
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
PROFILE=${DATABRICKS_PROFILE:-claude}
PULL=0
while [ $# -gt 0 ]; do
  case "$1" in
    --pull) PULL=1 ;;
    --profile) PROFILE=$2; shift ;;
    *) echo "unknown option: $1" >&2; exit 64 ;;
  esac
  shift
done

CATALOG=${LLM_MODELS_CATALOG:-$HOME/Documents/Projects/GitHub/IAS/dev-scripts/llm-installers/shared/models.json}
if [ "$PULL" = 1 ]; then
  REPO=$(git -C "$(dirname "$CATALOG")" rev-parse --show-toplevel)
  git -C "$REPO" pull --ff-only --quiet || echo "warning: git pull failed; using existing catalog" >&2
fi

python3 "$HERE/pi-databricks-setup.py" --profile "$PROFILE"
python3 "$HERE/tokscale-databricks-pricing.py"
echo "Synced pi models.json + tokscale custom-pricing.json from the shared catalog."
