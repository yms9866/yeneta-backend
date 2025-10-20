@echo off
REM Development setup script for Yeneta Backend (Windows)

echo ======================================
echo Yeneta Backend Development Setup
echo ======================================

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing Python dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Check if .env exists
if not exist .env (
    echo Creating .env file from .env.example...
    copy .env.example .env
    echo WARNING: Please configure your .env file with proper credentials
)

REM Run migrations
echo Running database migrations...
python manage.py makemigrations
python manage.py migrate

REM Create superuser prompt
echo.
set /p create_superuser="Do you want to create a superuser? (y/n): "
if /i "%create_superuser%"=="y" (
    python manage.py createsuperuser
)

REM Load sample data prompt
echo.
set /p load_sample="Do you want to load sample data for testing? (y/n): "
if /i "%load_sample%"=="y" (
    python manage.py shell < scripts\create_sample_data.py
)

REM Collect static files
echo Collecting static files...
python manage.py collectstatic --noinput

echo.
echo ======================================
echo Setup completed successfully!
echo ======================================
echo.
echo To start the development server:
echo   python manage.py runserver
echo.
echo To start Celery worker:
echo   celery -A config worker -l info
echo.
echo To start Celery beat:
echo   celery -A config beat -l info
echo.
pause
