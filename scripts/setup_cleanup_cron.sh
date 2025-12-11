#!/bin/bash

# Setup script for test data cleanup cron job
# Run this script to configure the daily cleanup at 5am

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
CLEANUP_SCRIPT="$SCRIPT_DIR/cleanup_test_data.sh"

echo "Setting up test data cleanup system..."
echo "Project directory: $PROJECT_DIR"

# Make cleanup script executable
chmod +x "$CLEANUP_SCRIPT"
echo "✓ Made cleanup script executable"

# Create logs directory
mkdir -p "$PROJECT_DIR/logs"
echo "✓ Created logs directory"

# Test the Django management command first
echo ""
echo "Testing cleanup script..."
cd "$PROJECT_DIR"

echo "Running dry-run test..."
python scripts/cleanup_test_data.py --dry-run
if [ $? -ne 0 ]; then
    echo "❌ Cleanup script failed. Please check your Django setup."
    exit 1
fi
echo "✓ Cleanup script works"

# Test the shell script
echo ""
echo "Testing shell script..."
bash "$CLEANUP_SCRIPT"
if [ $? -ne 0 ]; then
    echo "❌ Shell script failed. Check the logs at: $PROJECT_DIR/logs/cleanup_test_data.log"
    exit 1
fi
echo "✓ Shell script works"

# Add cron job
echo ""
echo "Setting up cron job for daily cleanup at 5:00 AM..."

# Check if cron job already exists
CRON_JOB="0 5 * * * $CLEANUP_SCRIPT"
if crontab -l 2>/dev/null | grep -q "$CLEANUP_SCRIPT"; then
    echo "⚠️  Cron job already exists. Removing old one..."
    (crontab -l 2>/dev/null | grep -v "$CLEANUP_SCRIPT") | crontab -
fi

# Add new cron job
(crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -
echo "✓ Added cron job: $CRON_JOB"

# Verify cron job
echo ""
echo "Current crontab:"
crontab -l

echo ""
echo "✅ Setup complete!"
echo ""
echo "📋 What was configured:"
echo "  - Cleanup script made executable"
echo "  - Logs directory created at: $PROJECT_DIR/logs/"
echo "  - Cron job scheduled for 5:00 AM daily"
echo "  - Log file will be: $PROJECT_DIR/logs/cleanup_test_data.log"
echo ""
echo "🔍 To monitor the system:"
echo "  - Check logs: tail -f $PROJECT_DIR/logs/cleanup_test_data.log"
echo "  - View cron jobs: crontab -l"
echo "  - Test manually: cd $PROJECT_DIR && ./cleanup_test_data.sh"
echo "  - Dry run test: cd $PROJECT_DIR && python manage.py cleanup_test_data --dry-run"
echo ""
echo "📅 Next scheduled run: Tomorrow at 5:00 AM" 