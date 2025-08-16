#!/bin/bash
set -e

echo "Starting Patchright CDP + noVNC container..."

echo "Initializing container services..."

# Ensure display is available
export DISPLAY=:99

# Create necessary directories with proper permissions
mkdir -p /tmp/chrome-profile /tmp/supervisor /var/log/supervisor
chmod 755 /tmp/chrome-profile /tmp/supervisor /var/log/supervisor

# Set proper ownership

# Handle ownership of large directories at runtime to avoid Docker build memory issues
echo "Setting ownership for Playwright and Python venv directories..."
chown -R patchright:patchright /ms-playwright /opt/venv || echo "Warning: Could not set ownership for some directories"
chown patchright:patchright /tmp/chrome-profile /tmp/supervisor /var/log/supervisor

# Ensure CDP proxy script has proper permissions
# chown patchright:patchright /usr/local/bin/cdp_proxy_simple.js
# chmod +x /usr/local/bin/cdp_proxy_simple.js

# chown patchright:patchright /usr/local/bin/start_chrome_cdp.sh
# chmod +x /usr/local/bin/start_chrome_cdp.sh

# Ensure environment variables are set
export VNC_PORT=${VNC_PORT:-5901}
export NOVNC_PORT=${NOVNC_PORT:-6080}
export CDP_PORT=${CDP_PORT:-9223}
export CDP_STANDALONE_PORT=${CDP_STANDALONE_PORT:-9221}
export API_PORT=${API_PORT:-8000}
export CDP_API_PORT=${CDP_API_PORT:-8080}

# Try to detect external host for CDP proxy using hostname command
SANDBOX_ID=$(hostname)
if [ -n "$SANDBOX_ID" ]; then
    # Construct the external host using the sandbox ID from hostname
    export EXTERNAL_HOST="${CDP_PORT}-${SANDBOX_ID}.proxy.daytona.work"
    echo "Detected Daytona sandbox ID: $SANDBOX_ID"
    echo "CDP external host: $EXTERNAL_HOST"
fi

echo "Environment variables set:"
echo "VNC_PORT=$VNC_PORT"
echo "NOVNC_PORT=$NOVNC_PORT"
echo "CDP_PORT=$CDP_PORT"
echo "CDP_STANDALONE_PORT=$CDP_STANDALONE_PORT"
echo "API_PORT=$API_PORT"
echo "CDP_API_PORT=$CDP_API_PORT"
echo "EXTERNAL_HOST=${EXTERNAL_HOST:-auto-detect}"

# Start supervisord in background first to initialize X server
echo "Starting supervisord to initialize X server and other services..."
/usr/bin/supervisord -c /etc/supervisor/conf.d/supervisord.conf &

# Wait for X server to be available (now managed by supervisord)
echo "Waiting for X server to be available (managed by supervisord)..."
for i in {1..30}; do
    if [ -e /tmp/.X11-unix/X99 ]; then
        echo "✅ X server socket found"
        break
    fi
    echo "Waiting for X server socket... ($i/30)"
    sleep 1
done

if [ ! -e /tmp/.X11-unix/X99 ]; then
    echo "❌ X server socket not found after 30 seconds"
    exit 1
fi

# Wait for supervisord services to be fully ready
echo "Waiting for supervisord services to be ready..."
sleep 5

# Check if X server is ready with better detection
echo "Verifying X server is accessible..."
for i in {1..15}; do
    if DISPLAY=:99 xset q &>/dev/null || [ -S /tmp/.X11-unix/X99 ]; then
        echo "✅ X server is ready for Chrome"
        break
    fi
    echo "Waiting for X server readiness... ($i/15)"
    sleep 2
done

# Prepare Chrome environment (but don't launch yet)
echo "Preparing Chrome environment for API launch..."
export DISPLAY=:99
export PATH="/opt/venv/bin:$PATH"

# Create Chrome profile directory
mkdir -p /tmp/chrome-cdp-profile
chmod 755 /tmp/chrome-cdp-profile

# Verify Chrome binary exists
CHROME_PATH=$(find /ms-playwright -path "*/chrome-linux/chrome" -type f | head -1)
if [ -z "$CHROME_PATH" ]; then
    echo "❌ Chrome binary not found"
    exit 1
fi

echo "✅ Chrome binary found: $CHROME_PATH"
echo "✅ Chrome environment prepared - waiting for API to launch browser"

# Start FastAPI browser automation service
echo "Starting FastAPI browser automation service..."
cd /app
export PATH="/opt/venv/bin:$PATH"
export DISPLAY=:99

# Start FastAPI in background
/opt/venv/bin/uvicorn browser_api.main:app --host 0.0.0.0 --port ${API_PORT} --log-level info &

echo "✅ FastAPI browser automation started on port ${API_PORT}"

sleep 3
echo "✅ All CDP and Patchright services launched directly from startup.sh"

# Trap signals to ensure graceful shutdown
trap 'echo "Received termination signal, shutting down..."; supervisorctl -c /etc/supervisor/conf.d/supervisord.conf shutdown; exit 0' TERM INT

# Keep container alive by waiting indefinitely
echo "Container initialization complete. Running indefinitely..."
echo "Services are managed by supervisord running in background"
wait