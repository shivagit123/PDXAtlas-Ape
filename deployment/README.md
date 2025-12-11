# Deployment Configuration

This directory contains environment detection and configuration setup for the Django application.

## Overview

The deployment system uses interactive prompts or `ENVIRONMENT` variable to select the environment (local, test, or production) and configures Django settings accordingly using `django-environ` and environment-specific `.env` files.

## How It Works

1. **Environment Setup** (`setup_environment.py`):
   - Interactive prompt to select environment (0=local, 1=test, 2=production)
   - Or uses `ENVIRONMENT` variable for automation
   - Creates `pmcdb_public/.env` from the appropriate template file
   - Automatically generates `SECRET_KEY` if missing

2. **Environment Templates**:
   - `env.local.template` - Local development configuration
   - `env.test.template` - Test server configuration
   - `env.production.template` - Production server configuration

3. **Django Settings** (`pmcdb_public/settings.py`):
   - Uses `django-environ` to read configuration from `.env` file
   - Database credentials, DEBUG mode, and other settings are loaded from environment variables

## Usage

### Interactive Setup (Recommended)

**Run the setup script to configure your environment:**

```bash
python deployment/setup_environment.py
```

You will be prompted to select your environment:
- **0** - Local development
- **1** - Test server  
- **2** - Production server

The script will:
- Create `pmcdb_public/.env` from the appropriate template
- Automatically generate a unique `SECRET_KEY`
- Set up all required environment variables

### Quick Deployment (For Servers)

For fast deployment on test or production servers, use the deployment script:

```bash
# For test server
./deployment/deploy.sh test

# For production server
./deployment/deploy.sh production
```

This script automatically:
- Detects and configures the environment
- Installs/updates dependencies
- Runs database migrations
- Collects static files
- Restarts gunicorn and nginx services

See [QUICK_DEPLOY.md](QUICK_DEPLOY.md) for detailed deployment instructions.

### Manual Setup (Advanced)

If you prefer to manually create the `.env` file:

1. Copy the appropriate template to `pmcdb_public/.env`:
   ```bash
   # For local development
   cp deployment/env.local.template pmcdb_public/.env
   
   # For test server
   cp deployment/env.test.template pmcdb_public/.env
   
   # For production server
   cp deployment/env.production.template pmcdb_public/.env
   ```

2. Edit `pmcdb_public/.env` and replace placeholders:
   - Replace `your-secret-key-here` with a generated SECRET_KEY
   - Replace `your-database-password-here` with your actual database password
   - Update other settings as needed

3. Run Django:
   ```bash
   python manage.py runserver
   ```

**Note:** The interactive setup (recommended) automatically handles SECRET_KEY generation and is much easier.

## Environment Selection

The system selects environment in this order:

1. **Explicit `ENVIRONMENT` variable** (for automation/scripts):
   ```bash
   export ENVIRONMENT=test        # or production, local
   python deployment/setup_environment.py
   ```
   When `ENVIRONMENT` is set, the script runs non-interactively.

2. **Interactive prompt** (default for manual setup):
   ```bash
   python deployment/setup_environment.py
   ```
   You will be prompted to choose:
   - **0** - Local development
   - **1** - Test server
   - **2** - Production server

## Configuration Files

### `.env` File Location
- Location: `pmcdb_public/.env`
- This file is git-ignored (contains sensitive credentials)
- Created automatically by `setup_environment.py`

### Template Files
- `deployment/env.local.template` - Local development settings
- `deployment/env.test.template` - Test server settings
- `deployment/env.production.template` - Production server settings

## Environment Variables

The `.env` file supports these variables:

- `DEBUG` - Django debug mode (True/False)
- `SECRET_KEY` - Django secret key (automatically generated if missing)
- `ALLOWED_HOSTS` - Comma-separated list of allowed hosts
- `DATABASE_ENGINE` - Database backend (e.g., `django.db.backends.mysql`)
- `DATABASE_NAME` - Database name
- `DATABASE_USER` - Database username
- `DATABASE_PASSWORD` - Database password
- `DATABASE_HOST` - Database host
- `DATABASE_PORT` - Database port

## Static Files Configuration

The application automatically handles static files (CSS, JavaScript, images) in both development and production modes:

### Development Mode (`DEBUG=True`)
- Static files are automatically served from `static/` directory
- No additional setup required

### Production Mode (`DEBUG=False`)
- Before running the server, collect static files:
  ```bash
  python manage.py collectstatic
  ```
- This collects all static files into `staticfiles/` directory
- The application will serve files from `staticfiles/` automatically

**Important**: For production deployments, always run `collectstatic` after code updates to ensure all static files are available.

## Notes

- The `.env` file is created/updated when you run `setup_environment.py`
- Never commit `.env` files to version control (already in `.gitignore`)
- Template files (`.template`) are safe to commit as they don't contain actual credentials
- For server deployments, use `./deployment/deploy.sh` for automated deployment
- For servers, always set `ENVIRONMENT` variable explicitly (e.g., `export ENVIRONMENT=production`)
- Static files work in both `DEBUG=True` and `DEBUG=False` modes - no need to change DEBUG setting for static files
- To update database credentials, edit the appropriate template file and run `setup_environment.py`

