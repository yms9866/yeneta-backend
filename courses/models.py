from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.utils import timezone

User = get_user_model()


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=50, unique=True, help_text='Unique identifier code (e.g., ZEMA)')
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text='Icon name for frontend (e.g., Music, Book, Guitar)')
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_categories')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'categories'
        verbose_name_plural = 'Categories'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Course(models.Model):
    LEVEL_CHOICES = [
        ('BEGINNER', 'Beginner'),
        ('INTERMEDIATE', 'Intermediate'),
        ('ADVANCED', 'Advanced'),
    ]
    
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courses')
    title = models.CharField(max_length=200)
    description = models.TextField()
    level = models.CharField(max_length=15, choices=LEVEL_CHOICES)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='courses')
    duration_minutes = models.PositiveIntegerField(help_text='Session duration in minutes')
    price_per_session = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    max_students_per_session = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    image = models.ImageField(upload_to='courses/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=False, help_text='Admin approval status')
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_courses')
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, help_text='Reason if course was declined')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'courses'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} by {self.teacher.full_name}"


class TimeSlot(models.Model):
    STATUS_CHOICES = [
        ('AVAILABLE', 'Available'),
        ('PARTIALLY_BOOKED', 'Partially Booked'),
        ('FULLY_BOOKED', 'Fully Booked'),
        ('EXPIRED', 'Expired'),
    ]
    
    MEETING_TYPE_CHOICES = [
        ('ZOOM', 'Zoom'),
        ('IN_APP', 'In-App'),
    ]
    
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='time_slots')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='teacher_time_slots')
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AVAILABLE')
    meeting_type = models.CharField(max_length=10, choices=MEETING_TYPE_CHOICES, default='ZOOM')
    zoom_meeting_id = models.CharField(max_length=100, blank=True)
    zoom_meeting_link = models.URLField(max_length=500, blank=True)
    zoom_meeting_password = models.CharField(max_length=50, blank=True)
    in_app_room_id = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'time_slots'
        ordering = ['start_datetime']
    
    def __str__(self):
        return f"{self.course.title} - {self.start_datetime.strftime('%Y-%m-%d %H:%M')}"
    
    def is_expired(self):
        return self.end_datetime < timezone.now()
    
    def available_slots(self):
        from bookings.models import Booking
        booked_count = Booking.objects.filter(
            time_slot=self,
            status__in=['CONFIRMED', 'PENDING']
        ).count()
        return self.course.max_students_per_session - booked_count
    
    def update_status(self):
        if self.is_expired():
            self.status = 'EXPIRED'
        else:
            available = self.available_slots()
            if available == 0:
                self.status = 'FULLY_BOOKED'
            elif available < self.course.max_students_per_session:
                self.status = 'PARTIALLY_BOOKED'
            else:
                self.status = 'AVAILABLE'
        self.save()


class CourseReview(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='reviews')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='course_reviews')
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'course_reviews'
        ordering = ['-created_at']
        unique_together = ['course', 'student']
    
    def __str__(self):
        return f"Review by {self.student.full_name} for {self.course.title} - {self.rating}/5"
