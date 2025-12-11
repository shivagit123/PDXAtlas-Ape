# Troubleshooting Guide

Common issues and solutions for developers installing/configuring PDX-Atlas Database.

## Environment Issues

### Environment Configuration
**Problem**: DEBUG mode or database settings are incorrect
**Solution**: 
The application uses interactive environment selection. Run `python deployment/setup_environment.py` to set up your environment.

- **Local Development**: Run `python deployment/setup_environment.py` and select **0** when prompted
- **Test Server**: Run `python deployment/setup_environment.py` and select **1**, or set `ENVIRONMENT=test`
- **Production Server**: Run `python deployment/setup_environment.py` and select **2**, or set `ENVIRONMENT=production`
- **For Automation**: Always set `ENVIRONMENT` variable explicitly to avoid interactive prompts

For detailed configuration, see [deployment/README.md](deployment/README.md).

**Common Issues:**
```bash
# If .env file is missing, run: python deployment/setup_environment.py
# Or manually run:
python deployment/setup_environment.py

# Check current environment detection:
python -c "from deployment.setup_environment import detect_environment; print(detect_environment())"

# For server deployments, use the deployment script:
./deployment/deploy.sh test        # For test server
./deployment/deploy.sh production  # For production server
```

### Virtual Environment Not Activated
**Problem**: Commands fail with "module not found" errors
**Solution**: 
```bash
# Always activate your virtual environment first
source venv/bin/activate  # Linux/Mac
# or 
venv\Scripts\activate     # Windows

# Verify activation
which python  # Should show path to venv
```

### MySQL Connection Issues
**Problem**: Database connection errors during setup
**Solution**:
```bash
# Linux: Install MySQL development libraries
sudo apt-get install python3-dev default-libmysqlclient-dev build-essential

# Mac: Install MySQL and pkg-config
brew install mysql pkg-config
pip install mysqlclient

# Verify MySQL is running
sudo service mysql start  # Linux
brew services start mysql # Mac
```

**Note**: Sometimes, before `mysqlclient` can be installed you may need to run:
- Linux: `sudo apt-get install python3-dev default-libmysqlclient-dev build-essential`
- Mac: `brew install mysql pkg-config` and `pip install mysqlclient`

### Package Installation Failures
**Problem**: `pip install -r requirements.txt` fails
**Solution**:
```bash
# Update pip first
pip install --upgrade pip

# Install packages individually if bulk install fails
pip install Django==<Vxxx>
pip install mysqlclient
# ... continue with other packages

# For macOS Big Sur and later, you may need:
export LDFLAGS="-L$(brew --prefix openssl)/lib"
export CPPFLAGS="-I$(brew --prefix openssl)/include"
```

## Testing Issues

### Tests Failing to Run
**Problem**: Test commands don't work or show errors
**Solution**:
```bash
# Always use test settings
python manage.py test --settings=pmcdb_public.test_settings

# If tests still fail, check virtual environment
source venv/bin/activate
pip install -r requirements.txt

# Run specific test to isolate issue
python manage.py test clinical.tests.PatientModelTest --settings=pmcdb_public.test_settings --verbosity=2
```

### Import Errors in Tests
**Problem**: `ModuleNotFoundError` or `ImportError` in tests
**Solution**:
```bash
# Ensure you're in the project root directory
cd mural_InternalV1_Melb216

# Check PYTHONPATH includes current directory
export PYTHONPATH="${PYTHONPATH}:."

# For persistent solution, add to ~/.bashrc or ~/.zshrc
echo 'export PYTHONPATH="${PYTHONPATH}:."' >> ~/.bashrc
```

### Test Database Issues
**Problem**: Test database creation fails
**Solution**:
- Tests use SQLite in-memory database (no setup needed)
- If using MySQL for tests, ensure user has CREATE DATABASE permissions
- Use test settings: `--settings=pmcdb_public.test_settings`

## Database Issues

### Migration Errors
**Problem**: `python manage.py migrate` fails
**Solution**:
```bash
# Reset migrations (development only!)
rm -rf */migrations/0*.py
python manage.py makemigrations
python manage.py migrate

# Or create fresh database
mysql -u root -p
DROP DATABASE pmcdb_public;
CREATE DATABASE pmcdb_public;
exit
python manage.py migrate
```

### Database Connection Refused
**Problem**: Django can't connect to MySQL
**Solution**:
1. Check MySQL is running: `sudo service mysql status`
2. Verify credentials in `pmcdb_public/.env` (created by `setup_environment.py` from templates)
3. Check environment detection is correct - see [deployment/README.md](deployment/README.md)
4. If credentials changed, update the appropriate template file:
   - Test server: `deployment/env.test.template`
   - Production server: `deployment/env.production.template`
   - Local: `deployment/env.local.template`
   Then run: `python deployment/setup_environment.py`
5. Test connection manually:
   ```bash
   mysql -u [username] -p [database_name]
   ```
6. Verify `.env` file exists: `cat pmcdb_public/.env`

## Static Files Issues

### Images/CSS Not Loading (404 errors)
**Problem**: Static files not displaying in browser (404 errors for CSS, JS, images)

**Solution**:

The application is configured to handle static files automatically. Follow these steps:

1. **For Production (`DEBUG=False`)**:
   ```bash
   # Collect all static files into staticfiles/ directory
   python manage.py collectstatic
   
   # Then start the server
   python manage.py runserver
   ```

2. **For Development (`DEBUG=True`)**:
   - Static files should work automatically
   - If not, verify `static/` directory exists and contains files
   - Check that `STATICFILES_DIRS` in `settings.py` points to the correct directory

3. **Verify Configuration**:
   - `settings.py` should have:
     - `STATIC_URL = '/static/'`
     - `STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]`
     - `STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')`
   - `urls.py` automatically handles static file serving in both DEBUG modes

4. **Common Issues**:
   - **404 errors**: Run `collectstatic` if `DEBUG=False`
   - **Files not updating**: Clear browser cache or run `collectstatic` again
   - **Permission errors**: Ensure `staticfiles/` directory is writable: `chmod 755 staticfiles/`

**Note**: Static files work in both `DEBUG=True` and `DEBUG=False` modes. The configuration automatically switches between `STATICFILES_DIRS` (development) and `STATIC_ROOT` (production).

## Development Issues

### Server Won't Start
**Problem**: `python manage.py runserver` fails
**Solution**:
```bash
# Check for port conflicts
lsof -ti:8000  # See what's using port 8000
kill $(lsof -ti:8000)  # Kill process using port 8000

# Try different port
python manage.py runserver 8001

# Check for syntax errors
python manage.py check

# If environment configuration issues, verify .env file
cat pmcdb_public/.env
# Or regenerate it:
python deployment/setup_environment.py
```

### Service Restart Issues (Test/Production Servers)
**Problem**: Need to manually restart services after code updates
**Solution**:
```bash
# Use the deployment script (automates everything):
./deployment/deploy.sh test        # For test server
./deployment/deploy.sh production  # For production server

# Or manually restart services:
sudo systemctl restart pmcdb_publicv1-gunicorn.service
sudo systemctl restart nginx

# Check service status if issues persist:
sudo systemctl status pmcdb_publicv1-gunicorn.service
sudo journalctl -u pmcdb_publicv1-gunicorn.service -f
```

### Import Errors in Code
**Problem**: Python modules not found
**Solution**:
1. Verify virtual environment is activated
2. Check file paths and module names
3. Ensure `__init__.py` files exist in directories
4. Add project root to PYTHONPATH if needed

### Performance Issues
**Problem**: Application runs slowly
**Solution**:
```bash
# Check database queries
# Add to settings.py for development:
DEBUG = True
LOGGING = {
    'version': 1,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'django.db.backends': {
            'level': 'DEBUG',
            'handlers': ['console'],
        },
    }
}

# Use database query optimization
# Consider adding database indexes
# Use select_related() and prefetch_related() in views
```

## Code-Specific Issues

### Search by Gene and Mutation Issues
**Problem**: Search functionality not working properly
**Known Issue**: Function `geneResult` in views needs refactoring
**Workaround**: 
- Check for empty query parameters
- Validate gene symbols before database queries
- Add error handling for malformed requests

### Gene Expression Data Issues
**Problem**: Gene expression plots not displaying
**Solution**:
1. Ensure CSV files exist in correct location:
   - `gene_heatmap.csv`
   - `out_pdxID.csv`
   - `out_sampleID.csv`
2. Check file permissions are readable
3. Verify data format matches expected structure

## Getting Help

### Debug Mode
```bash
# Run with debug output
python manage.py runserver --settings=pmcdb_public.settings --verbosity=3

# Check logs for detailed error messages
tail -f /var/log/django/debug.log  # if configured
```

### Common Commands for Debugging
```bash
# Check Django configuration
python manage.py check

# Interactive shell for testing
python manage.py shell

# See all available commands
python manage.py help

# Database shell
python manage.py dbshell
```

### Still Need Help?
1. Check the error message carefully - it usually points to the problem
2. Search for similar issues on Stack Overflow or Django documentation
3. Create a minimal test case to reproduce the issue
4. Contact project maintainers:
   - **Yuchen Wu**: chnyuchen.wu@gmail.com  
   - **Keerthikumar Shivakumar**

### Useful Resources
- [Django Documentation](https://docs.djangoproject.com/)
- [Django Testing](https://docs.djangoproject.com/en/stable/topics/testing/)
- [MySQL Documentation](https://dev.mysql.com/doc/)
- [Python Virtual Environments](https://docs.python.org/3/tutorial/venv.html)
- [Deployment Configuration Guide](deployment/README.md) - Environment setup and configuration
- [Quick Deployment Guide](deployment/QUICK_DEPLOY.md) - Fast deployment instructions for servers 
