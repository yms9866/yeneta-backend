"""
Script to create sample data for testing the Yeneta platform
Run: python manage.py shell < scripts/create_sample_data.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
from accounts.models import StudentProfile, TeacherProfile, AdminProfile
from courses.models import Course, TimeSlot
from datetime import datetime, timedelta
from django.utils import timezone

User = get_user_model()

def create_sample_data():
    print("Creating sample data...")

    # Create Admin
    admin_user, created = User.objects.get_or_create(
        email='admin@yeneta.com',
        defaults={
            'first_name': 'Admin',
            'last_name': 'User',
            'phone': '+251911000000',
            'role': 'ADMIN',
            'is_staff': True,
            'is_active': True
        }
    )
    if created:
        admin_user.set_password('admin123')
        admin_user.save()
        AdminProfile.objects.create(
            user=admin_user,
            department='Platform Management'
        )
        print(f"✓ Created admin: {admin_user.email}")

    # Create Sample Teachers
    teachers_data = [
        {
            'email': 'father.dawit@yeneta.com',
            'first_name': 'Father Dawit',
            'last_name': 'Tekle',
            'phone': '+251911111111',
            'bio': 'Experienced Orthodox teacher specializing in Bible studies and Church history.',
            'qualifications': 'Master of Divinity, 15 years teaching experience',
            'years_of_experience': 15,
            'specializations': 'Bible Study, Church History, Theology'
        },
        {
            'email': 'teacher.sara@yeneta.com',
            'first_name': 'Sara',
            'last_name': 'Alemayehu',
            'phone': '+251911222222',
            'bio': 'Ge\'ez language expert with passion for teaching ancient Ethiopian scripts.',
            'qualifications': 'BA in Ethiopian Languages, Certified Ge\'ez Instructor',
            'years_of_experience': 8,
            'specializations': 'Ge\'ez Language, Ethiopian History, Manuscripts'
        },
        {
            'email': 'deacon.michael@yeneta.com',
            'first_name': 'Deacon Michael',
            'last_name': 'Haile',
            'phone': '+251911333333',
            'bio': 'Liturgy specialist teaching Orthodox worship practices and ceremonies.',
            'qualifications': 'Ordained Deacon, Liturgical Studies Certificate',
            'years_of_experience': 10,
            'specializations': 'Liturgy, Church Music, Religious Ceremonies'
        }
    ]

    for teacher_data in teachers_data:
        user, created = User.objects.get_or_create(
            email=teacher_data['email'],
            defaults={
                'first_name': teacher_data['first_name'],
                'last_name': teacher_data['last_name'],
                'phone': teacher_data['phone'],
                'role': 'TEACHER',
                'is_active': True
            }
        )
        if created:
            user.set_password('teacher123')
            user.save()
            TeacherProfile.objects.create(
                user=user,
                bio=teacher_data['bio'],
                qualifications=teacher_data['qualifications'],
                qualification_document='sample.pdf',
                years_of_experience=teacher_data['years_of_experience'],
                specializations=teacher_data['specializations'],
                approval_status='APPROVED',
                approved_by=admin_user,
                approved_at=timezone.now()
            )
            print(f"✓ Created teacher: {user.email}")

    # Create Sample Students
    students_data = [
        {
            'email': 'abel@student.com',
            'first_name': 'Abel',
            'last_name': 'Tesfaye',
            'phone': '+251922111111',
            'address': '123 Bole Road',
            'city': 'Addis Ababa',
            'country': 'Ethiopia'
        },
        {
            'email': 'liya@student.com',
            'first_name': 'Liya',
            'last_name': 'Bekele',
            'phone': '+251922222222',
            'address': '456 Piazza Street',
            'city': 'Addis Ababa',
            'country': 'Ethiopia'
        },
        {
            'email': 'yohannes@student.com',
            'first_name': 'Yohannes',
            'last_name': 'Gebre',
            'phone': '+251922333333',
            'address': '789 Merkato Area',
            'city': 'Addis Ababa',
            'country': 'Ethiopia'
        }
    ]

    for student_data in students_data:
        user, created = User.objects.get_or_create(
            email=student_data['email'],
            defaults={
                'first_name': student_data['first_name'],
                'last_name': student_data['last_name'],
                'phone': student_data['phone'],
                'role': 'STUDENT',
                'is_active': True
            }
        )
        if created:
            user.set_password('student123')
            user.save()
            StudentProfile.objects.create(
                user=user,
                address=student_data['address'],
                city=student_data['city'],
                country=student_data['country']
            )
            print(f"✓ Created student: {user.email}")

    # Create Sample Courses
    teacher1 = User.objects.get(email='father.dawit@yeneta.com')
    teacher2 = User.objects.get(email='teacher.sara@yeneta.com')
    teacher3 = User.objects.get(email='deacon.michael@yeneta.com')

    courses_data = [
        {
            'teacher': teacher1,
            'title': 'Bible Study Fundamentals',
            'description': 'Comprehensive study of the Old and New Testament with focus on Orthodox interpretation.',
            'level': 'BEGINNER',
            'category': 'Bible Study',
            'duration_minutes': 60,
            'price_per_session': 500,
            'max_students_per_session': 5
        },
        {
            'teacher': teacher1,
            'title': 'Advanced Church History',
            'description': 'Deep dive into Ethiopian Orthodox Church history from ancient times to present.',
            'level': 'ADVANCED',
            'category': 'Church History',
            'duration_minutes': 90,
            'price_per_session': 750,
            'max_students_per_session': 3
        },
        {
            'teacher': teacher2,
            'title': 'Ge\'ez Language Basics',
            'description': 'Learn to read and write Ge\'ez, the liturgical language of Ethiopian Orthodox Church.',
            'level': 'BEGINNER',
            'category': 'Ge\'ez Language',
            'duration_minutes': 60,
            'price_per_session': 600,
            'max_students_per_session': 4
        },
        {
            'teacher': teacher2,
            'title': 'Ethiopian Manuscripts Study',
            'description': 'Explore ancient Ethiopian religious manuscripts and their significance.',
            'level': 'INTERMEDIATE',
            'category': 'Church History',
            'duration_minutes': 75,
            'price_per_session': 700,
            'max_students_per_session': 3
        },
        {
            'teacher': teacher3,
            'title': 'Orthodox Liturgy & Worship',
            'description': 'Understanding the Divine Liturgy, prayers, and worship practices.',
            'level': 'INTERMEDIATE',
            'category': 'Liturgy',
            'duration_minutes': 60,
            'price_per_session': 550,
            'max_students_per_session': 6
        },
        {
            'teacher': teacher3,
            'title': 'Church Music and Hymns',
            'description': 'Learn traditional Ethiopian Orthodox hymns and church music.',
            'level': 'BEGINNER',
            'category': 'Church Music',
            'duration_minutes': 45,
            'price_per_session': 450,
            'max_students_per_session': 8
        }
    ]

    for course_data in courses_data:
        course, created = Course.objects.get_or_create(
            teacher=course_data['teacher'],
            title=course_data['title'],
            defaults=course_data
        )
        if created:
            print(f"✓ Created course: {course.title}")

            # Create sample time slots for each course
            base_date = timezone.now() + timedelta(days=1)
            for day_offset in range(7):
                slot_date = base_date + timedelta(days=day_offset)
                start_time = slot_date.replace(hour=14, minute=0, second=0, microsecond=0)
                end_time = start_time + timedelta(minutes=course.duration_minutes)
                
                TimeSlot.objects.create(
                    course=course,
                    teacher=course.teacher,
                    start_datetime=start_time,
                    end_datetime=end_time,
                    meeting_type='ZOOM',
                    status='AVAILABLE'
                )
            print(f"  ✓ Created 7 time slots for {course.title}")

    print("\n" + "="*50)
    print("Sample data created successfully!")
    print("="*50)
    print("\nLogin Credentials:")
    print("\nAdmin:")
    print("  Email: admin@yeneta.com")
    print("  Password: admin123")
    print("\nTeachers:")
    print("  Email: father.dawit@yeneta.com | Password: teacher123")
    print("  Email: teacher.sara@yeneta.com | Password: teacher123")
    print("  Email: deacon.michael@yeneta.com | Password: teacher123")
    print("\nStudents:")
    print("  Email: abel@student.com | Password: student123")
    print("  Email: liya@student.com | Password: student123")
    print("  Email: yohannes@student.com | Password: student123")
    print("="*50)

if __name__ == '__main__':
    create_sample_data()
