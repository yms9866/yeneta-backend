"""
Quick test to verify the course approval API is working
Run: python test_api.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
from courses.models import Course
from django.test import RequestFactory
from courses.views import PendingCoursesView
from rest_framework.test import force_authenticate

User = get_user_model()

print("="*60)
print("TESTING COURSE APPROVAL API")
print("="*60)

# Get or create admin user
admin = User.objects.filter(role='ADMIN', is_superuser=True).first()

if not admin:
    print("\n❌ No admin user found!")
    print("Create one using: python manage.py createsuperuser")
else:
    print(f"\n✓ Found admin user: {admin.email}")
    
    # Test the pending courses view
    factory = RequestFactory()
    request = factory.get('/api/courses/pending/')
    force_authenticate(request, user=admin)
    
    view = PendingCoursesView.as_view()
    response = view(request)
    
    print(f"\n✓ API Status Code: {response.status_code}")
    
    if response.status_code == 200:
        print(f"✓ Response Type: {type(response.data)}")
        print(f"✓ Number of pending courses: {len(response.data) if isinstance(response.data, list) else 'N/A'}")
        
        if isinstance(response.data, list):
            if len(response.data) > 0:
                print(f"\n✓ Sample course:")
                course = response.data[0]
                print(f"   - ID: {course.get('id')}")
                print(f"   - Title: {course.get('title')}")
                print(f"   - Teacher: {course.get('teacher_name')}")
                print(f"   - Approved: {course.get('is_approved')}")
            else:
                print("\n✓ No pending courses found (this is OK)")
        else:
            print(f"\n⚠️  Response is not a list: {response.data}")
    else:
        print(f"\n❌ API returned error: {response.data}")

# Show all courses
print("\n" + "="*60)
print("ALL COURSES IN DATABASE")
print("="*60)

courses = Course.objects.all()
print(f"\nTotal courses: {courses.count()}")

for course in courses:
    print(f"\n- {course.title}")
    print(f"  Teacher: {course.teacher.full_name}")
    print(f"  Approved: {course.is_approved}")
    print(f"  Active: {course.is_active}")

print("\n" + "="*60)
