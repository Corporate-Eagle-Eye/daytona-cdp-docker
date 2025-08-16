#!/bin/bash
set -e

echo "🧹 Clearing Daytona Deployment Cache & Force Rebuild"
echo "=================================================="

# Configuration
SNAPSHOT_NAME="browser-automation-api"
VERSION_TAG="${VERSION_TAG:-$(date +%Y.%m.%d)}"

echo "📋 Cache Clearing Configuration:"
echo "   Snapshot Name: ${SNAPSHOT_NAME}"
echo "   Version: ${VERSION_TAG}"
echo ""

# Step 1: Clear Docker build cache
echo "🗑️  Step 1: Clearing Docker build cache..."
docker builder prune -f --all 2>/dev/null || echo "   No docker cache to clear"

# Step 2: Remove any existing Docker images
echo "🗑️  Step 2: Removing existing Docker images..."
docker rmi $(docker images --filter="reference=*patchwright*" -q) 2>/dev/null || echo "   No existing images to remove"

# Step 3: Clear Python cache
echo "🗑️  Step 3: Clearing Python cache..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -name "*.pyc" -delete 2>/dev/null || true

# Step 4: Remove any temporary files
echo "🗑️  Step 4: Removing temporary files..."
rm -rf .venv/lib/python*/site-packages/__pycache__ 2>/dev/null || true
rm -rf tmp/ temp/ *.tmp 2>/dev/null || true

# Step 5: List all files that will be included in the build context
echo "📦 Step 5: Build context verification..."
echo "   Files to be included in Daytona snapshot:"
find . -type f \
    ! -path "./.git/*" \
    ! -path "./.venv/*" \
    ! -path "./node_modules/*" \
    ! -path "./__pycache__/*" \
    ! -name "*.pyc" \
    ! -name "*.log" \
    ! -name ".DS_Store" \
    | head -20
echo "   ... (showing first 20 files)"
echo ""

# Step 6: Force rebuild with no cache
echo "🚀 Step 6: Creating Daytona snapshot (force rebuild, no cache)..."
echo ""

# First try to delete any existing snapshot
daytona snapshot delete "${SNAPSHOT_NAME}:${VERSION_TAG}" --force 2>/dev/null || echo "   No existing snapshot to delete"

# Create new snapshot with maximum resources and no cache
daytona snapshot create "${SNAPSHOT_NAME}:${VERSION_TAG}" \
    --dockerfile Dockerfile \
    --context .dockerignore \
    --context Dockerfile \
    --context README.md \
    --context requirements.txt \
    --context package.json \
    --context startup.sh \
    --context supervisord.conf \
    --context start_chrome_cdp.sh \
    --context cdp_proxy_simple.js \
    --context healthcheck.sh \
    --context docker-compose.yml \
    --context app/ \
    --context docker/ \
    --context workspace/ \
    --cpu 3 \
    --memory 8 \
    --disk 12

echo ""
echo "✅ Force rebuild completed successfully!"
echo ""
echo "🎯 What was fixed:"
echo "   ✅ Docker build cache cleared"
echo "   ✅ Python cache cleared"
echo "   ✅ Temporary files removed"
echo "   ✅ Build context verified"
echo "   ✅ Snapshot created with no cache"
echo ""
echo "🚀 Ready to deploy! Create workspace with:"
echo "   daytona create ${SNAPSHOT_NAME}:${VERSION_TAG}"
