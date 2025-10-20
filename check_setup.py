"""
Quick check to see if course approval setup is complete
Run: python check_setup.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from courses.models import Course
from django.db import connection

print("="*60)
print("CHECKING COURSE APPROVAL SETUP")
print("="*60)

# Check if new fields exist
with connection.cursor() as cursor:
    cursor.execute("DESCRIBE courses;")
    columns = [col[0] for col in cursor.fetchall()]
    
    print("\n✓ Checking database columns:")
    required_fields = ['is_approved', 'approved_by_id', 'approved_at', 'rejection_reason']
    
    all_exist = True
    for field in required_fields:
        if field in columns:
            print(f"  ✓ {field} - EXISTS")
        else:
            print(f"  ✗ {field} - MISSING")
            all_exist = False
    
    if not all_exist:
        print("\n❌ MIGRATIONS NOT APPLIED!")
        print("\nRun these commands:")
        print("  python manage.py makemigrations courses")
        print("  python manage.py migrate")
    else:
        print("\n✅ All database fields exist!")
        
        # Check course statuses
        print("\n" + "="*60)
        print("COURSE STATUS SUMMARY")
        print("="*60)
        
        total = Course.objects.count()
        approved = Course.objects.filter(is_approved=True).count()
        pending = Course.objects.filter(is_approved=False).count()
        
        print(f"\nTotal courses: {total}")
        print(f"Approved: {approved}")
        print(f"Pending: {pending}")
        
        if pending > 0:
            print(f"\n⚠️  You have {pending} course(s) pending approval")
            print("Visit: /admin/pending-courses to review them")

print("\n" + "="*60)
