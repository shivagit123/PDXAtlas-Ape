#!/bin/bash
# Quick deployment script for Django application
# Usage: ./deployment/deploy.sh [environment]
# Environment: local, test, or production (set via ENVIRONMENT variable or interactive prompt)

set -e  # Exit on error

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

cd "$PROJECT_ROOT"

echo "=========================================="
echo "Deployment Script"
echo "=========================================="

# Set environment if provided
if [ -n "$1" ]; then
    export ENVIRONMENT="$1"
    echo "Environment set to: $ENVIRONMENT"
fi

# Step 1: Setup environment
echo ""
echo "Step 1: Setting up environment..."
python deployment/setup_environment.py

# Step 2: Activate virtual environment if exists
if [ -d "venv" ]; then
    echo ""
    echo "Step 2: Activating virtual environment..."
    source venv/bin/activate
elif [ -d ".venv" ]; then
    echo ""
    echo "Step 2: Activating virtual environment..."
    source .venv/bin/activate
fi

# Step 3: Install/update dependencies
echo ""
echo "Step 3: Installing dependencies..."
pip install -q -r requirements.txt

# Step 4: Run migrations
echo ""
echo "Step 4: Running database migrations..."
python manage.py migrate --noinput

# Step 5: Collect static files
echo ""
echo "Step 5: Collecting static files..."
python manage.py collectstatic --noinput

# Step 6: Restart services (only on servers, not local)
ENV_TYPE=$(python -c "from deployment.setup_environment import detect_environment; print(detect_environment())" 2>/dev/null || echo "local")

if [ "$ENV_TYPE" != "local" ]; then
    echo ""
    echo "Step 6: Restarting services..."
    
    # Check if running as root or with sudo
    if [ "$EUID" -eq 0 ] || sudo -n true 2>/dev/null; then
        echo "Restarting gunicorn service..."
        sudo systemctl restart pmcdb_publicv1-gunicorn.service || echo "Warning: Could not restart gunicorn service"
        
        echo "Restarting nginx..."
        sudo systemctl restart nginx || echo "Warning: Could not restart nginx"
    else
        echo "Note: Not running as root. Skipping service restart."
        echo "Please run manually:"
        echo "  sudo systemctl restart pmcdb_publicv1-gunicorn.service"
        echo "  sudo systemctl restart nginx"
    fi
else
    echo ""
    echo "Step 6: Skipping service restart (local environment)"
fi

echo ""
echo "=========================================="
echo "Deployment completed successfully!"
echo "=========================================="

