# Yeneta Backend API

Django REST Framework backend for the Ethiopian Orthodox Church teaching platform.

## Setup Instructions

### 1. Install Dependencies

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install requirements
pip install -r requirements.txt
```

### 2. Configure Database

```bash
# Create MySQL database
mysql -u root -p
CREATE DATABASE yeneta_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;
```

### 3. Environment Variables

Copy `.env.example` to `.env` and configure:

```env
SECRET_KEY=your-django-secret-key
DEBUG=True
DB_NAME=yeneta_db
DB_USER=root
DB_PASSWORD=your-password
```

### 4. Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create Superuser

```bash
python manage.py createsuperuser
```

### 6. Run Development Server

```bash
python manage.py runserver
```

## API Endpoints

### Authentication
- POST `/api/accounts/login/`
- POST `/api/accounts/register/student/`
- POST `/api/accounts/register/teacher/`

### Courses
- GET `/api/courses/`
- POST `/api/courses/create/`
- GET `/api/courses/{id}/`

### Bookings
- POST `/api/bookings/create/`
- GET `/api/bookings/my-bookings/`

### Admin
- GET `/api/accounts/teachers/pending/`
- POST `/api/accounts/teachers/{id}/approve/`

## Project Structure

```
backend/
├── config/          # Project settings
├── accounts/        # User management
├── courses/         # Course and time slot management
├── bookings/        # Booking and join request system
├── payments/        # Payment processing
├── notifications/   # Notification system
└── manage.py
```

## Running Celery

```bash
# Worker
celery -A config worker -l info

# Beat scheduler
celery -A config beat -l info
```

## Testing

```bash
python manage.py test
```
