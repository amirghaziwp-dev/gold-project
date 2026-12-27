@echo off
setlocal
cd /d "%~dp0"
set DB_ENGINE=mysql
set DB_NAME=gold_project
set DB_USER=root
set DB_PASSWORD=
set DB_HOST=127.0.0.1
set DB_PORT=3306

echo ============================================================
echo Gold Trading Platform - XAMPP MySQL Launcher
echo ============================================================
echo.
echo Make sure MySQL is green in XAMPP Control Panel.
echo This launcher will create the gold_project database if missing.
echo Default XAMPP account is usually root with an empty password.
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python was not found.
    echo Install Python from https://www.python.org/downloads/
    echo During installation, enable Add Python to PATH.
    pause
    exit /b 1
)

echo [1/5] Python version:
python --version
if not exist "venv\Scripts\python.exe" (
    echo [2/5] Creating virtual environment. Please wait...
    python -m venv venv
    if errorlevel 1 goto error
) else (
    echo [2/5] Virtual environment already exists.
)
echo.

echo [3/5] Installing requirements...
"venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt
if errorlevel 1 goto error

echo [4/5] Connecting to MySQL and creating the database if needed...
"venv\Scripts\python.exe" -c "import os,pymysql; c=pymysql.connect(host=os.environ['DB_HOST'],port=int(os.environ['DB_PORT']),user=os.environ['DB_USER'],password=os.environ.get('DB_PASSWORD','')); cur=c.cursor(); cur.execute('CREATE DATABASE IF NOT EXISTS gold_project CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci'); c.close()"
if errorlevel 1 goto error
"venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto error
"venv\Scripts\python.exe" manage.py seed_demo
if errorlevel 1 goto error

echo.
echo ============================================================
echo Setup complete. Keep this window open.
echo Open your browser and visit http://127.0.0.1:8000
echo.
echo Login: admin / admin12345
echo Login: dealer1 / demo12345
echo Login: supplier1 / demo12345
echo.
echo To stop the server, press Ctrl+C in this window.
echo ============================================================
echo.
"venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000

echo.
echo Server stopped.
pause
exit /b 0

:error
echo.
echo ERROR: Setup failed. Check the message above.
echo If it mentions access denied, verify DB_PASSWORD in this file.
echo If it says the MariaDB version is unsupported, upgrade XAMPP.
pause
exit /b 1
