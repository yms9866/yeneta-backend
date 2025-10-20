from django.contrib import admin
from .models import Course, TimeSlot, CourseReview


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['title', 'teacher', 'level', 'category', 'price_per_session', 'is_active', 'created_at']
    list_filter = ['level', 'category', 'is_active', 'created_at']
    search_fields = ['title', 'description', 'teacher__email', 'teacher__first_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ['course', 'teacher', 'start_datetime', 'end_datetime', 'status', 'meeting_type']
    list_filter = ['status', 'meeting_type', 'start_datetime']
    search_fields = ['course__title', 'teacher__email']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CourseReview)
class CourseReviewAdmin(admin.ModelAdmin):
    list_display = ['course', 'student', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['course__title', 'student__email', 'comment']
    readonly_fields = ['created_at', 'updated_at']
