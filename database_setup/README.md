# Database Setup Files

This directory contains SQL files for setting up the local development database.

## 🚀 Quick Setup

**One command to set up your database:**

```bash
# Make sure MySQL is running first
# macOS: brew services start mysql
# Linux: sudo service mysql start

# Import the sample database
mysql -u root -p < database_setup/sample_database.sql
```

Enter your MySQL root password when prompted.

**What this does:**
- ✅ Creates the `mockdb` database
- ✅ Creates all necessary tables with proper structure
- ✅ Sets up foreign key relationships

## 📝 Next Steps

After importing the database:

1. **Configure environment:**
   ```bash
   python deployment/setup_environment.py
   ```

2. **Run Django migrations:**
   ```bash
   python manage.py migrate
   ```
   
   *Note: Django migrations handle any additional tables or schema changes not in the SQL file.*

3. **Create superuser (optional):**
   ```bash
   python manage.py createsuperuser
   ```

## 📁 Files

- **`sample_database.sql`** - Minimal database structure for new developers
  - Contains basic table definitions
  - Creates `mockdb` database
  - Suitable for development and testing
  - **No sensitive data** - structure only


## ⚠️ Important Notes

- The SQL file creates database `mockdb` (local development name)
- Database credentials are configured in `pmcdb_public/.env`
- **Never commit** actual database dumps with real data to version control
- The sample file contains structure only, no sensitive data

