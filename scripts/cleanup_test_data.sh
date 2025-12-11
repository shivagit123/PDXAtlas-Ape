#!/bin/bash

# Test Data Cleanup Script
# This script runs the Django management command to clean up test data
# Designed to be scheduled with cron to run daily at 5am

# Set the project directory - go up one level from scripts directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Set the log file location
LOG_FILE="$PROJECT_DIR/logs/cleanup_test_data.log"

# Create logs directory if it doesn't exist
mkdir -p "$PROJECT_DIR/logs"

# Change to project directory
cd "$PROJECT_DIR" || {
    echo "$(date): Failed to change to project directory: $PROJECT_DIR" | tee -a "$LOG_FILE"
    exit 1
}

# Activate virtual environment (required for Django)
source ../venv2/bin/activate

# Run the cleanup command
echo "$(date): Starting test data cleanup..." | tee -a "$LOG_FILE"
echo "$(date): Working directory: $(pwd)" >> "$LOG_FILE"
echo "$(date): Python path: $(which python)" >> "$LOG_FILE"

python scripts/cleanup_test_data.py 2>&1 | tee -a "$LOG_FILE"

# Check if the command was successful
if [ ${PIPESTATUS[0]} -eq 0 ]; then
    echo "$(date): Test data cleanup completed successfully" | tee -a "$LOG_FILE"
else
    echo "$(date): Test data cleanup failed with exit code ${PIPESTATUS[0]}" | tee -a "$LOG_FILE"
    exit 1
fi 