# Local Development Environment Setup Guide

This guide provides detailed step-by-step instructions for setting up a local development environment.

## 📋 Quick Start Checklist

- [ ] Install Python 3.12.2+ and MySQL
- [ ] Navigate to project directory
- [ ] Create and activate virtual environment
- [ ] Install Python dependencies
- [ ] Import sample database
- [ ] Configure environment variables
- [ ] Run Django migrations
- [ ] (Optional) Create superuser
- [ ] Start development server

**Estimated time: 15-20 minutes**

## 📖 Detailed Setup Instructions

### 1. Prerequisites Installation

#### Python 3.12.2

**macOS:**
```bash
# Using Homebrew
brew install python@3.12

# Verify installation
python3.12 --version
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install python3.12 python3.12-venv python3-pip

# Verify installation
python3.12 --version
```

**Windows:**
- Download from [python.org](https://www.python.org/downloads/)
- During installation, check "Add Python to PATH"
- Verify: `python --version`

#### MySQL

**macOS:**
```bash
brew install mysql
brew services start mysql

# Set root password (optional, recommended)
mysql_secure_installation
```

**Linux:**
```bash
sudo apt-get install mysql-server mysql-client
sudo service mysql start

# Set root password
sudo mysql_secure_installation
```

**Windows:**
- Download MySQL Installer from [mysql.com](https://dev.mysql.com/downloads/installer/)
- Follow installation wizard
- Remember the root password you set

### 2. Navigate to Project Directory

```bash
cd mural_InternalV1_Melb216
# or navigate to wherever you have the project code
```

### 3. Create Virtual Environment

**Why?** Virtual environments isolate project dependencies from your system Python.

```bash
# Create virtual environment
python3.12 -m venv venv

# Activate it
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate     # Windows

# Verify (should show venv path)
which python  # macOS/Linux
where python  # Windows
```

**Tip:** Always activate the virtual environment before working on the project!

### 4. Install Dependencies

```bash
# Upgrade pip first
pip install --upgrade pip

# Install all dependencies (this may take a few minutes)
pip install -r requirements.txt
```

**Troubleshooting: If `mysqlclient` installation fails:**

**macOS:**
```bash
brew install mysql pkg-config
export LDFLAGS="-L$(brew --prefix openssl)/lib"
export CPPFLAGS="-I$(brew --prefix openssl)/include"
pip install mysqlclient
```

**Linux:**
```bash
sudo apt-get install python3-dev default-libmysqlclient-dev build-essential
pip install mysqlclient
```

**Windows:**
- May need to install Visual C++ Build Tools
- Or use pre-built wheel: `pip install mysqlclient` (may work automatically)

### 5. Set Up MySQL Database

**Why?** The application uses MySQL to store data. We'll import a sample database structure.

#### Start MySQL Service

**macOS:**
```bash
brew services start mysql
```

**Linux:**
```bash
sudo service mysql start
```

**Windows:**
- MySQL should run as a service automatically

#### Import Sample Database

The project includes a sample database SQL file that sets up the database structure automatically:

```bash
# Import the sample database
mysql -u root -p < database_setup/<mockdb here>.sql
```

Enter your MySQL root password when prompted.

This command will:
- Create the `pmcdb_dev` database
- Create all necessary tables with proper structure
- Set up foreign key relationships

**Verify the database was created:**
```bash
mysql -u root -p -e "SHOW DATABASES;"
```

You should see `mockdb` in the list.

**Note:** The sample database contains minimal structure. For full database with sample data, contact project maintainers or Django migrations will create additional tables as needed.

### 6. Configure Environment Variables

**Why?** Environment variables store database credentials and settings securely.

The application uses interactive environment selection. For local development:

**Option A: Interactive Setup (Recommended)**
```bash
python deployment/setup_environment.py
```

You will be prompted to select your environment:
- **0** - Local development (choose this for your local machine)
- **1** - Test server
- **2** - Production server

The script will:
- Create `pmcdb_public/.env` from the appropriate template
- Automatically generate a unique `SECRET_KEY` for you
- Set up all required environment variables

**Option B: Manual Configuration (Advanced)**

If you need to manually customize settings:

```bash
# Copy template
cp deployment/env.local.template pmcdb_public/.env

# Edit the file
nano pmcdb_public/.env  # or use your preferred editor
```

**Important:** 
- Replace `your-secret-key-here` with a generated SECRET_KEY (or let setup script do it)
- Replace `your-database-password-here` with your actual MySQL password
- The `.env` file is git-ignored (contains sensitive info)
- Never commit `.env` files to version control
- If you created a dedicated MySQL user, use those credentials instead of root

**Note:** The interactive setup (Option A) is recommended as it automatically generates SECRET_KEY.

### 7. Run Database Migrations

**Why?** Migrations ensure your database schema matches the application's models.

```bash
# Make sure virtual environment is activated
source venv/bin/activate  # if not already activated

# Run migrations to ensure database schema is up to date
python manage.py migrate
```

You should see output like:
```
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, sessions, ...
Running migrations:
  Applying contenttypes.0001_initial... OK
  ...
```

**Note:** The base database structure is already created from the SQL dump. Django migrations will handle any additional tables or schema updates needed by the application.

### 8. Create Superuser (Optional but Recommended)

**Why?** A superuser account lets you access the Django admin panel to manage data.

```bash
python manage.py createsuperuser
```

Follow prompts to create an admin account:
- Username (e.g., `admin`)
- Email (optional)
- Password (will be hidden - choose a secure password)

This allows you to access the Django admin panel at `http://127.0.0.1:8000/admin/`

### 9. Start Development Server

```bash
python manage.py runserver
```

You should see:
```
Starting development server at http://127.0.0.1:8000/
Quit the server with CONTROL-C.
```

**🎉 Success!** Open your browser and visit:
- **Homepage**: http://127.0.0.1:8000/
- **Admin Panel**: http://127.0.0.1:8000/admin/ (if you created a superuser)

### 10. Verify Everything Works

1. ✅ Server starts without errors
2. ✅ Homepage loads in browser
3. ✅ Can log into admin panel (if you created superuser)
4. ✅ No database connection errors in terminal

## Daily Development Workflow

```bash
# 1. Activate virtual environment
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate     # Windows

# 2. Pull latest changes (if using git)
git pull

# 3. Update dependencies (if requirements.txt changed)
pip install -r requirements.txt

# 4. Run migrations (if database schema changed)
python manage.py migrate

# 5. Start development server
python manage.py runserver
```

## Common Issues and Solutions

### Issue: `ModuleNotFoundError` or `No module named 'django'`

**Solution:** Virtual environment not activated
```bash
source venv/bin/activate  # Make sure this is done first
pip install -r requirements.txt
```

### Issue: `django.db.utils.OperationalError: (2002, "Can't connect to MySQL server")`

**Solution:** MySQL service not running
```bash
# macOS
brew services start mysql

# Linux
sudo service mysql start

# Windows: Check Services panel, ensure MySQL service is running
```

### Issue: `Access denied for user 'root'@'localhost'`

**Solution:** Wrong database credentials
```bash
# Check/update credentials in pmcdb_public/.env
cat pmcdb_public/.env

# Test MySQL connection manually
mysql -u root -p
# Enter password, should connect successfully
```

### Issue: `django.db.utils.ProgrammingError: (1146, "Table 'pmcdb_dev.xxx' doesn't exist")`

**Solution:** Database not imported or migrations not run
```bash
# First, make sure database was imported
mysql -u root -p < database_setup/sample_database.sql

# Then run migrations
python manage.py migrate
```

### Issue: Port 8000 already in use

**Solution:** Use different port or kill existing process
```bash
# Find process using port 8000
lsof -ti:8000  # macOS/Linux

# Kill it
kill $(lsof -ti:8000)

# Or use different port
python manage.py runserver 8001
```

### Issue: Environment detected as 'production' instead of 'local'

**Solution:** Force local environment
```bash
export ENVIRONMENT=local
python deployment/setup_environment.py
```

## Project Structure Overview

```
mural_InternalV1_Melb216/
├── clinical/          # Patient and sample data management
├── pdx/              # PDX model data and search
├── mutations/        # Experimental data (mutations, CNV)
├── index/            # Home pages and statistics
├── common/           # Shared utilities and test helpers
├── pmcdb_public/     # Django settings and configuration
│   └── .env         # Environment variables (git-ignored, created by setup_environment.py)
├── deployment/       # Environment detection and configuration
│   ├── env.local.template    # Local dev template
│   ├── env.test.template     # Test server template
│   └── setup_environment.py  # Auto environment setup
├── database_setup/   # Database setup files
│   └── <mockdb>.sql  # Sample database structure for developers
├── static/           # CSS, JavaScript, images
├── templates/        # Django HTML templates
├── requirements.txt  # Python dependencies
└── manage.py        # Django management script
```

## Next Steps

After setup is complete:

1. **Read the Documentation:**
   - [README.md](README.md) - Project overview
   - [TESTING.md](TESTING.md) - Testing guide
   - [Troubleshooting.md](Troubleshooting.md) - Common issues and solutions
   - [database_setup/README.md](database_setup/README.md) - Database setup details

2. **Run Tests:**
   ```bash
   python manage.py test --settings=pmcdb_public.test_settings
   ```

3. **Explore the Code:**
   - Start with `pmcdb_public/settings.py` to understand configuration
   - Check `pdx/views.py` and `mutations/views.py` for main functionality
   - Review `clinical/models.py` for data models

4. **Get Help:**
   - Check [Troubleshooting.md](Troubleshooting.md) for common issues
   - Contact maintainers:
     - Yuchen Wu: chnyuchen.wu@gmail.com
     - Keerthikumar Shivakumar: Shivakumar.Keerthikumar@petermac.org

## Tips for New Developers

1. **Always activate virtual environment** before running any Python commands
2. **Never commit `.env` files** - they contain sensitive credentials
3. **Run tests** before committing code: `python manage.py test --settings=pmcdb_public.test_settings`
4. **Use migrations** for database changes, never modify database directly
5. **Check logs** in terminal when debugging - Django shows helpful error messages
6. **Read error messages carefully** - they usually point to the exact problem

---

**Welcome to the project! Happy coding! 🚀**

