"""
Setup script for Custom Time Slot Request feature
Run: python setup_custom_timeslot_feature.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.core.management import call_command

print("="*70)
print(" CUSTOM TIME SLOT REQUEST FEATURE SETUP")
print("="*70)

# Step 1: Create migrations
print("\n[1/3] Creating migrations...")
try:
    call_command('makemigrations', 'bookings', interactive=False)
    print("✓ Migrations created")
except Exception as e:
    print(f"✗ Error creating migrations: {e}")
    exit(1)

# Step 2: Apply migrations
print("\n[2/3] Applying migrations...")
try:
    call_command('migrate', interactive=False)
    print("✓ Migrations applied successfully")
except Exception as e:
    print(f"✗ Error applying migrations: {e}")
    exit(1)

# Step 3: Verify
print("\n[3/3] Verifying setup...")
from bookings.models import CustomTimeSlotRequest
from django.db import connection

with connection.cursor() as cursor:
    cursor.execute("DESCRIBE custom_timeslot_requests;")
    columns = [col[0] for col in cursor.fetchall()]
    
    print(f"✓ Table 'custom_timeslot_requests' created with {len(columns)} columns")

print("\n" + "="*70)
print(" ✅ SETUP COMPLETE!")
print("="*70)

print("\n📚 Next Steps:")
print("\n1. Restart your backend server:")
print("   python manage.py runserver")

print("\n2. API Endpoints are now available:")
print("   POST   /api/bookings/custom-timeslot-request/create/")
print("   GET    /api/bookings/custom-timeslot-requests/")
print("   GET    /api/bookings/custom-timeslot-requests/teacher/")
print("   POST   /api/bookings/custom-timeslot-requests/<id>/respond/")
print("   POST   /api/bookings/custom-timeslot-requests/<id>/cancel/")

print("\n3. Add frontend components:")
print("   - CustomTimeSlotRequestForm.jsx (for students)")
print("   - MyCustomRequests.jsx (student view)")
print("   - CustomTimeSlotRequests.jsx (teacher view)")
print("   See: CUSTOM_TIMESLOT_REQUEST_GUIDE.md for full code")

print("\n4. Test the feature:")
print("   - Login as student")
print("   - Browse a course")
print("   - Request a custom time")
print("   - Login as teacher")
print("   - Approve the request")
print("   - Verify time slot is created")
print("   - Verify student is auto-booked")

print("\n" + "="*70)
print("📖 Full documentation: CUSTOM_TIMESLOT_REQUEST_GUIDE.md")
print("="*70 + "\n")
