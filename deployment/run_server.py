#!/usr/bin/env python
"""
Helper script to run Django server with automatic environment setup.

This script:
1. Detects the environment
2. Sets up the appropriate .env file
3. Runs the Django development server
"""
import os
import sys
import subprocess
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from deployment.setup_environment import setup_environment

if __name__ == '__main__':
    # Setup environment first
    print("Setting up environment...")
    if not setup_environment():
        print("Failed to setup environment. Exiting.")
        sys.exit(1)
    
    # Run Django server
    print("\nStarting Django development server...")
    os.chdir(PROJECT_ROOT)
    subprocess.run([sys.executable, 'manage.py', 'runserver'] + sys.argv[1:])

