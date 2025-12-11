# PDX-Atlas: A Web-Based Database for Patient-Derived Xenografts

A modern Django web application for managing, searching, and visualizing
**Patient-Derived Xenograft (PDX)** models and associated
clinical/experimental datasets.

## 🚀 Quick Start for New Developers

If you're new to this project, start here:

1.  **Read the full setup guide:** 👉
    **[LOCAL_SETUP.md](LOCAL_SETUP.md)**
2.  Use this Quick Setup as a condensed version.

## 📦 Prerequisites

Ensure the following are installed:

-   **Python ≥ 3.12.2**
-   **MySQL 8+**
-   **pip**

### Ubuntu 24.04 Setup Notes

``` bash
sudo apt install -y python3.12-dev python3.12-venv
sudo apt install -y mysql-server mysql-client default-libmysqlclient-dev build-essential pkg-config
sudo mysql_secure_installation (for securing mysqldb setup including remote access if required!)
sudo mysql
create database 'mockdb' & setup user and privileges
```

### Ubuntu 22.04.5 -- Python 3.12 Install

``` bash
wget https://www.python.org/ftp/python/3.12.2/Python-3.12.2.tgz
tar xzf Python-3.12.2.tgz
cd Python-3.12.2
./configure --enable-optimizations --prefix=<your_install_path>
make -j$(nproc)
make altinstall
export PATH=<your_install_path>/bin:$PATH
source ~/.bashrc
```

### macOS

``` bash
brew install python@3.12 mysql pkg-config
brew services start mysql
```

### Windows

Download Python and MySQL from their official websites.

## ⚡ Quick Setup Steps

``` bash
cd <Database_project>
python3.12 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
mysql -u <mockuser> -p < database_setup/mockdb_data_dump.sql
python deployment/setup_environment.py
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```

## 📚 Documentation

-   **[LOCAL_SETUP.md](LOCAL_SETUP.md)**
-   **[TESTING.md](TESTING.md)**
-   **[Troubleshooting.md](Troubleshooting.md)**
-   **[deployment/README.md](deployment/README.md)**
-   **[deployment/QUICK_DEPLOY.md](deployment/QUICK_DEPLOY.md)**
-   **[database_setup/README.md](database_setup/README.md)**

## 🧪 Testing

``` bash
python manage.py test --settings=pmcdb_public.test_settings
```

## 🌐 Server Deployment

``` bash
./deployment/deploy.sh test
./deployment/deploy.sh production
```

## 🧰 Common Commands

``` bash
source venv/bin/activate
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic
python manage.py runserver
```

## 📁 Project Structure

    mural_InternalV1_Melb216/
    ├── clinical/
    ├── pdx/
    ├── mutations/
    ├── index/
    ├── common/
    ├── pmcdb_public/
    ├── deployment/
    ├── database_setup/
    │   └── sample_database.sql
    ├── static/
    ├── templates/
    ├── requirements.txt
    └── manage.py

## 📬 Contact

-   **Keerthikumar Shivakumar** -- Shivakumar.Keerthikumar@petermac.org\
-   **Yuchen Wu** -- chnyuchen.wu@gmail.com
