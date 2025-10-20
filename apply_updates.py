"""
Script to apply course approval updates
Run: python apply_updates.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.core.management import call_command

print("="*60)
print("APPLYING COURSE APPROVAL UPDATES")
print("="*60)

# Step 1: Create migrations
print("\n[1/4] Creating migrations...")
try:
    call_command('makemigrations', 'courses', interactive=False)
    print("✓ Migrations created")
except Exception as e:
    print(f"✗ Error creating migrations: {e}")

# Step 2: Apply migrations
print("\n[2/4] Applying migrations...")
try:
    call_command('migrate', interactive=False)
    print("✓ Migrations applied")
except Exception as e:
    print(f"✗ Error applying migrations: {e}")

# Step 3: Update existing courses
print("\n[3/4] Updating existing courses...")
from courses.models import Course
from django.contrib.auth import get_user_model

User = get_user_model()

courses = Course.objects.all()
total = courses.count()

if total > 0:
    # Get first admin user for auto-approval
    admin = User.objects.filter(role='ADMIN', is_superuser=True).first()
    
    if admin:
        print(f"\nFound {total} existing course(s)")
        choice = input("Do you want to auto-approve all existing courses? (y/n): ")
        
        if choice.lower() == 'y':
            from django.utils import timezone
            updated = courses.update(
                is_approved=True,
                is_active=True,
                approved_by=admin,
                approved_at=timezone.now()
            )
            print(f"✓ Auto-approved {updated} course(s)")
        else:
            # Set all as pending (not approved)
            updated = courses.update(is_approved=False, is_active=False)
            print(f"✓ Set {updated} course(s) as pending approval")
    else:
        print("⚠ No admin user found. All courses set as pending.")
        courses.update(is_approved=False, is_active=False)
else:
    print("No existing courses found")

# Step 4: Summary
print("\n[4/4] Summary")
print("="*60)

pending = Course.objects.filter(is_approved=False).count()
approved = Course.objects.filter(is_approved=True).count()

print(f"Courses pending approval: {pending}")
print(f"Courses approved: {approved}")
print(f"Total courses: {pending + approved}")

print("\n✅ Update complete!")
print("\n" + "="*60)
print("NEXT STEPS")
print("="*60)
print("\n1. Restart your backend server")
print("2. Login as admin")
print("3. Access pending courses: GET /api/courses/pending/")
print("4. Approve a course: POST /api/courses/<course_id>/approve/")
print("5. Decline a course: POST /api/courses/<course_id>/decline/")
print("   Body: {\"rejection_reason\": \"Your reason here\"}")
print("\nStudents will only see approved courses!")
print("="*60)
