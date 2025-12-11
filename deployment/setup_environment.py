#!/usr/bin/env python
"""
Environment detection and .env file setup script.

This script interactively prompts for environment selection or uses ENVIRONMENT variable.
It creates the appropriate .env file for Django settings.

Interactive mode (default):
  python deployment/setup_environment.py
  # Prompts: 0=local, 1=test, 2=production

Non-interactive mode (for automation):
  export ENVIRONMENT=production  # or test, local
  python deployment/setup_environment.py
"""
import os
import sys
import shutil
import secrets
import string
from pathlib import Path

# Get project root directory (parent of deployment directory)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_DIR = PROJECT_ROOT / 'deployment'
ENV_FILE = PROJECT_ROOT / 'pmcdb_public' / '.env'


def prompt_environment():
    """
    Prompt user to select environment interactively.
    
    Returns:
        str: 'local', 'test', or 'production'
    """
    print("\n" + "="*60)
    print("Environment Selection")
    print("="*60)
    print("Please select your environment:")
    print("  0 - Local development")
    print("  1 - Test server")
    print("  2 - Production server")
    print("="*60)
    
    while True:
        try:
            choice = input("\nEnter your choice (0, 1, or 2): ").strip()
            if choice == '0':
                return 'local'
            elif choice == '1':
                return 'test'
            elif choice == '2':
                return 'production'
            else:
                print("❌ Invalid choice. Please enter 0, 1, or 2.")
        except (EOFError, KeyboardInterrupt):
            print("\n\n⚠️  Setup cancelled by user.")
            sys.exit(1)


def detect_environment():
    """
    Detect the current environment based on ENVIRONMENT variable or interactive prompt.
    
    Detection priority:
    1. ENVIRONMENT variable (explicit, for automation/scripts)
    2. Interactive prompt (for manual setup)
    
    Returns:
        str: 'local', 'test', or 'production'
    """
    # Check for explicit environment variable (highest priority, for automation)
    env_var = os.environ.get('ENVIRONMENT', '').lower()
    if env_var in ['local', 'development', 'dev', 'test', 'production', 'prod']:
        if env_var in ['development', 'dev']:
            return 'local'
        elif env_var in ['production', 'prod']:
            return 'production'
        else:
            return env_var
    
    # If no ENVIRONMENT variable set, prompt user interactively
    return prompt_environment()


def setup_environment():
    """
    Detect environment and copy the appropriate .env file.
    """
    environment = detect_environment()
    # Try both .env.{env} and env.{env}.template formats
    env_template = ENV_DIR / f'.env.{environment}'
    if not env_template.exists():
        env_template = ENV_DIR / f'env.{environment}.template'
    
    print(f"\n✓ Selected environment: {environment}")
    print(f"Looking for template: {env_template}")
    
    if not env_template.exists():
        print(f"Warning: Template file {env_template} not found!")
        print(f"Trying default .env.local template...")
        env_template = ENV_DIR / '.env.local'
        if not env_template.exists():
            env_template = ENV_DIR / 'env.local.template'
        
        if not env_template.exists():
            print("Error: No .env template files found in deployment/ directory!")
            return False
    
    # Copy template to pmcdb_public/.env
    shutil.copy2(env_template, ENV_FILE)
    
    # Generate and replace SECRET_KEY if it's a placeholder
    with open(ENV_FILE, 'r') as f:
        content = f.read()
    
    if 'your-secret-key-here' in content:
        # Try to use Django's get_random_secret_key() if Django is available
        # Otherwise, generate a compatible key manually
        try:
            # Add project root to path to import Django
            import sys
            sys.path.insert(0, str(PROJECT_ROOT))
            os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pmcdb_public.settings')
            from django.core.management.utils import get_random_secret_key
            new_secret_key = get_random_secret_key()
            print("✓ Generated SECRET_KEY using Django's utility")
        except (ImportError, Exception):
            # Fallback: Generate Django-compatible SECRET_KEY manually
            # Django secret keys are 50 characters, using letters, digits, and symbols
            alphabet = string.ascii_letters + string.digits + '!@#$%^&*(-_=+)'
            new_secret_key = ''.join(secrets.choice(alphabet) for _ in range(50))
            print("✓ Generated SECRET_KEY (Django not available, used fallback method)")
        
        content = content.replace('your-secret-key-here', new_secret_key)
    
    with open(ENV_FILE, 'w') as f:
        f.write(content)
    
    print(f"Created {ENV_FILE} from {env_template}")
    print(f"Environment setup complete for: {environment}")
    
    return True


if __name__ == '__main__':
    setup_environment()

