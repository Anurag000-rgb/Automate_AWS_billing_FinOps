#!/usr/bin/env bash
# Build Lambda deployment package and dependency layer.
# Run this before `terraform apply`.
#
# Usage: ./scripts/package.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
DIST_DIR="$ROOT_DIR/dist"
LAYER_DIR="$DIST_DIR/layer/python"
LAMBDA_DIR="$ROOT_DIR/lambda"

echo "==> Cleaning dist/"
rm -rf "$DIST_DIR"
mkdir -p "$LAYER_DIR"

# ── 1. Copy tools/ into lambda/ so they're in the same zip ───────────────────
echo "==> Copying tools/ into lambda/"
cp -r "$ROOT_DIR/tools" "$LAMBDA_DIR/tools"
# lambda/config.py already exists (Lambda-compatible, no dotenv)

# ── 2. Install Python dependencies into the layer ────────────────────────────
echo "==> Installing Python dependencies into layer..."
python3 -m pip install \
  --quiet \
  --target "$LAYER_DIR" \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version 3.12 \
  --only-binary=:all: \
  boto3 \
  strands-agents \
  strands-agents-tools \
  tabulate \
  pandas

# Remove unnecessary files to keep layer size down
echo "==> Pruning layer (removing tests, __pycache__, *.dist-info docs)..."
find "$LAYER_DIR" -type d -name "tests" -exec rm -rf {} + 2>/dev/null || true
find "$LAYER_DIR" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find "$LAYER_DIR" -name "*.pyc" -delete 2>/dev/null || true

echo ""
echo "==> Done. Layer size: $(du -sh "$LAYER_DIR" | cut -f1)"
echo "==> Run: cd terraform && terraform init && terraform apply"
