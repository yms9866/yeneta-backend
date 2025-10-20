#!/bin/bash

# Development setup script for Yeneta Backend

echo "======================================"
echo "Yeneta Backend Development Setup"
echo "======================================"

# Create virtual environment
echo "Creating virtual environment..."
python -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Check if .env exists
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "⚠️  Please configure your .env file with proper credentials"
fi

# Run migrations
echo "Running database migrations..."
python manage.py makemigrations
python manage.py migrate

# Create superuser prompt
echo ""
read -p "Do you want to create a superuser? (y/n): " create_superuser
if [ "$create_superuser" == "y" ]; then
    python manage.py createsuperuser
fi

# Load sample data prompt
echo ""
read -p "Do you want to load sample data for testing? (y/n): " load_sample
if [ "$load_sample" == "y" ]; then
    python manage.py shell < scripts/create_sample_data.py
fi

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput

echo ""
echo "======================================"
echo "Setup completed successfully!"
echo "======================================"
echo ""
echo "To start the development server:"
echo "  python manage.py runserver"
echo ""
echo "To start Celery worker:"
echo "  celery -A config worker -l info"
echo ""
echo "To start Celery beat:"
echo "  celery -A config beat -l info"
echo ""
