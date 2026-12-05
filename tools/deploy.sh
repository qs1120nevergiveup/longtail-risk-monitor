#!/bin/bash
# Long Tail Risk Monitor - deploy static site to Cloudflare Pages
# Usage: bash tools/deploy.sh
# Re-deploy after each run of longtail_monitor.py to refresh site/data/latest.json.
set -euo pipefail
cd "$(dirname "$0")/.."

export PATH="$HOME/.local/bin:$PATH"
if ! command -v wrangler >/dev/null 2>&1; then
  echo "== wrangler missing, installing to ~/.local =="
  npm install -g --prefix "$HOME/.local" wrangler
fi

# Refresh the site data from the latest monitor run (no-op if never run live;
# ships the bundled sample data from 2026-12-03 in that case).
if [ -f data/latest.json ]; then
  cp data/latest.json site/data/latest.json
fi

export CLOUDFLARE_API_TOKEN=$(python3 -c "import sys; sys.path.insert(0,'/opt/muse/skills/custom-connector-setup/bin'); from dynamic_credentials import dynamic_credential_entry; print(dynamic_credential_entry('custom.cloudflare','access_token')['surrogate'].strip())")
export CLOUDFLARE_ACCOUNT_ID=77f056d52a405bec24788f7fac113aed
wrangler pages deploy site --project-name longtail-risk-monitor --branch main

echo "== done: https://longtail-risk-monitor.pages.dev =="
