#!/bin/bash

# Status checker for test data cleanup system
# Run this to check if everything is working properly

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
LOG_FILE="$PROJECT_DIR/logs/cleanup_test_data.log"
CLEANUP_SCRIPT="$SCRIPT_DIR/cleanup_test_data.sh"

echo "🔍 Test Data Cleanup System Status Check"
echo "========================================"
echo ""

# Check if cleanup script exists and is executable
if [ -x "$CLEANUP_SCRIPT" ]; then
    echo "✓ Cleanup script exists and is executable"
else
    echo "❌ Cleanup script missing or not executable"
    echo "   Run: chmod +x $CLEANUP_SCRIPT"
fi

# Check if logs directory exists
if [ -d "$PROJECT_DIR/logs" ]; then
    echo "✓ Logs directory exists"
else
    echo "❌ Logs directory missing"
    echo "   Run: mkdir -p $PROJECT_DIR/logs"
fi

# Check cron job
echo ""
echo "📅 Cron Job Status:"
if crontab -l 2>/dev/null | grep -q "$CLEANUP_SCRIPT"; then
    echo "✓ Cron job is configured:"
    crontab -l | grep "$CLEANUP_SCRIPT"
else
    echo "❌ No cron job found for cleanup script"
    echo "   Expected: 0 5 * * * $CLEANUP_SCRIPT"
fi

# Check log file
echo ""
echo "📝 Log File Status:"
if [ -f "$LOG_FILE" ]; then
    echo "✓ Log file exists: $LOG_FILE"
    echo "   File size: $(du -h "$LOG_FILE" | cut -f1)"
    echo "   Last modified: $(stat -c %y "$LOG_FILE" 2>/dev/null || stat -f %Sm "$LOG_FILE" 2>/dev/null)"
    
    echo ""
    echo "📖 Last 10 log entries:"
    echo "----------------------"
    tail -10 "$LOG_FILE"
else
    echo "⚠️  Log file doesn't exist yet: $LOG_FILE"
    echo "   This is normal if the cleanup hasn't run yet"
fi

# Test Django command
echo ""
echo "🧪 Testing Cleanup Script:"
cd "$PROJECT_DIR"
python scripts/cleanup_test_data.py --dry-run --hours 1 2>/dev/null
if [ $? -eq 0 ]; then
    echo "✓ Cleanup script works"
else
    echo "❌ Cleanup script failed"
    echo "   Try: python scripts/cleanup_test_data.py --dry-run"
fi

# Check recent cron activity
echo ""
echo "🕐 Recent Cron Activity:"
echo "----------------------"
if [ -f /var/log/syslog ]; then
    sudo grep -i cron /var/log/syslog | grep -E "($(date +%b).*$(date +%d))" | tail -5
else
    echo "⚠️  Cannot access system logs (need sudo)"
fi

# Check for test data
echo ""
echo "📊 Current Test Data Count (last 24 hours):"
cd "$PROJECT_DIR"
python -c "
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pmcdb_public.settings')
django.setup()
from django.utils import timezone
from datetime import timedelta
from clinical.models import Patient, TumorSample, Clinical
from pdx.models import Pdx, PdxBiomarkers

cutoff = timezone.now() - timedelta(hours=24)
try:
    patients = Patient.objects.filter(dCreated__gte=cutoff).count()
    samples = TumorSample.objects.filter(dCreated__gte=cutoff).count()
    clinical = Clinical.objects.filter(dCreated__gte=cutoff).count()
    pdx = Pdx.objects.filter(dCreated__gte=cutoff).count()
    biomarkers = PdxBiomarkers.objects.filter(dCreated__gte=cutoff).count()
    
    total = patients + samples + clinical + pdx + biomarkers
    print(f'  - Patients: {patients}')
    print(f'  - Tumour Samples: {samples}')
    print(f'  - Clinical Records: {clinical}')
    print(f'  - PDX Records: {pdx}')
    print(f'  - Biomarkers: {biomarkers}')
    print(f'  - Total test records: {total}')
    
    if total > 0:
        print('⚠️  Test data found - cleanup may be needed')
    else:
        print('✓ No test data found in last 24 hours')
except Exception as e:
    print(f'❌ Error checking test data: {e}')
" 2>/dev/null

echo ""
echo "🔧 Quick Commands:"
echo "  - Run cleanup now: cd $PROJECT_DIR && ./scripts/cleanup_test_data.sh"
echo "  - Dry run test: cd $PROJECT_DIR && python scripts/cleanup_test_data.py --dry-run"
echo "  - Watch logs: tail -f $LOG_FILE"
echo "  - Check cron: crontab -l" 