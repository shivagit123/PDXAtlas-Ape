# Maintenance Scripts

This directory contains all maintenance and cleanup scripts for the PMCDB project.

## Files

### Core Cleanup Scripts
- **`cleanup_test_data.py`** - Standalone Python script that removes test data from the database
- **`cleanup_test_data.sh`** - Shell wrapper script for cron scheduling
- **`setup_cleanup_cron.sh`** - Setup script to configure automated daily cleanup
- **`check_cleanup_status.sh`** - Status monitoring script

## Quick Start

### 1. Setup Automated Cleanup
```bash
# From project root directory
cd /ubuntu/devPCadbVol/pmcdb_publicv1/pmcdb_public
./scripts/setup_cleanup_cron.sh
```

### 2. Test Manually
```bash
# Dry run (safe - shows what would be deleted)
python scripts/cleanup_test_data.py --dry-run

# Run actual cleanup
python scripts/cleanup_test_data.py

# Custom time window
python scripts/cleanup_test_data.py --hours 12
```

### 3. Monitor System
```bash
# Check system status
./scripts/check_cleanup_status.sh

# Watch logs
tail -f logs/cleanup_test_data.log
```

## Script Details

### cleanup_test_data.py
Standalone Python script that:
- Removes test data created in the last 24 hours (configurable)
- Handles foreign key relationships properly
- Supports dry-run mode for safe testing
- Logs all operations with timestamps

**Usage:**
```bash
python scripts/cleanup_test_data.py [--dry-run] [--hours N]
```

**Options:**
- `--dry-run`: Show what would be deleted without deleting
- `--hours N`: Delete data from last N hours (default: 24)

### cleanup_test_data.sh
Shell wrapper that:
- Changes to correct project directory
- Creates log directory if needed
- Runs the Python script
- Logs all output to `logs/cleanup_test_data.log`
- Reports success/failure status

### setup_cleanup_cron.sh
Setup script that:
- Tests all components
- Creates necessary directories
- Sets up cron job for 5:00 AM daily
- Verifies everything works

### check_cleanup_status.sh
Monitoring script that:
- Checks all script components
- Shows recent log entries
- Tests Python script functionality
- Displays current test data counts
- Shows cron job status

## Scheduled Execution

The cleanup runs automatically at **5:00 AM daily** via cron job:
```
0 5 * * * /ubuntu/devPCadbVol/pmcdb_publicv1/pmcdb_public/scripts/cleanup_test_data.sh
```

## Logs

All operations are logged to:
```
logs/cleanup_test_data.log
```

Log entries include:
- Timestamp of each operation
- Number of records deleted from each table
- Success/failure status
- Error messages if any issues occur

## Safety Features

1. **Dry-run mode**: Test without deleting data
2. **Time-based filtering**: Only deletes recent test data
3. **Foreign key handling**: Deletes in correct order
4. **Comprehensive logging**: All operations tracked
5. **Error handling**: Graceful failure with error messages

## Troubleshooting

If issues occur:

1. **Check logs**: `tail -f logs/cleanup_test_data.log`
2. **Test manually**: `python scripts/cleanup_test_data.py --dry-run`
3. **Check status**: `./scripts/check_cleanup_status.sh`
4. **Verify cron**: `crontab -l`

See `../TEST_DATA_CLEANUP_TROUBLESHOOTING.md` for detailed troubleshooting guide.

## File Organization

```
project_root/
├── scripts/                    # This directory
│   ├── cleanup_test_data.py   # Main cleanup logic
│   ├── cleanup_test_data.sh   # Shell wrapper
│   ├── setup_cleanup_cron.sh  # Setup script
│   ├── check_cleanup_status.sh # Monitoring script
│   └── README.md              # This file
├── logs/
│   └── cleanup_test_data.log  # Operation logs
└── ... (other project files)
```

This organization keeps all maintenance scripts together and separate from the main application code, making them easier to maintain and manage.

