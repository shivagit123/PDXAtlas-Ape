# Quick Deployment Guide

## Immediate Actions for Fast Deployment

### 1. For Test Server

**Option A: Use deployment script (Recommended)**
```bash
cd /path/to/project
./deployment/deploy.sh test
```

**Option B: Manual steps**
```bash
# 1. Set environment
export ENVIRONMENT=test

# 2. Setup environment
python deployment/setup_environment.py

# 3. Update code (if using git)
git pull

# 4. Install dependencies
source venv/bin/activate  # if using virtual environment
pip install -r requirements.txt

# 5. Run migrations
python manage.py migrate

# 6. Collect static files
python manage.py collectstatic --noinput

# 7. Restart services
sudo systemctl restart pmcdb_publicv1-gunicorn.service
sudo systemctl restart nginx
```

### 2. For Production Server

**Option A: Use deployment script (Recommended)**
```bash
cd /path/to/project
./deployment/deploy.sh production
```

**Option B: Manual steps**
```bash
# 1. Set environment
export ENVIRONMENT=production

# 2. Setup environment
python deployment/setup_environment.py

# 3. Update code (if using git)
git pull

# 4. Install dependencies
source venv/bin/activate
pip install -r requirements.txt

# 5. Run migrations
python manage.py migrate

# 6. Collect static files
python manage.py collectstatic --noinput

# 7. Restart services
sudo systemctl restart pmcdb_publicv1-gunicorn.service
sudo systemctl restart nginx
```

### 3. For Local Development

```bash
# Interactive setup - select 0 when prompted
python deployment/setup_environment.py
python manage.py runserver
```

## Environment Selection

The setup script uses interactive prompts or `ENVIRONMENT` variable:

**Interactive mode (default):**
```bash
python deployment/setup_environment.py
# Prompts: 0=local, 1=test, 2=production
```

**Non-interactive mode (for automation):**
```bash
export ENVIRONMENT=test      # or production, local
python deployment/setup_environment.py
```

For server deployments, always set `ENVIRONMENT` variable explicitly to avoid prompts.

## Updating Database Credentials

If database password/username changes:

1. **Edit the appropriate template file:**
   - Test Server: `deployment/env.test.template`
   - Production Server: `deployment/env.production.template`
   - Local: `deployment/env.local.template`

2. **Update the placeholders** (`your-database-password-here`, etc.) with actual values

3. **Regenerate .env file:**
   ```bash
   export ENVIRONMENT=test  # or production
   python deployment/setup_environment.py
   ```

4. **Restart services:**
   ```bash
   sudo systemctl restart pmcdb_publicv1-gunicorn.service
   sudo systemctl restart nginx
   ```

## Quick Troubleshooting

**Service won't restart:**
```bash
# Check service status
sudo systemctl status pmcdb_publicv1-gunicorn.service
sudo systemctl status nginx

# Check logs
sudo journalctl -u pmcdb_publicv1-gunicorn.service -f
```

**Environment not detected correctly:**
```bash
# Force environment
export ENVIRONMENT=test  # or production
python deployment/setup_environment.py
```

**Static files not updating:**
```bash
python manage.py collectstatic --noinput
sudo systemctl restart pmcdb_publicv1-gunicorn.service
```

