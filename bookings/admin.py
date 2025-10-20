from django.contrib import admin
from .models import Booking, JoinRequest, SessionAttendance


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['student', 'course', 'time_slot', 'status', 'is_primary', 'booking_date']
    list_filter = ['status', 'is_primary', 'booking_date']
    search_fields = ['student__email', 'course__title', 'student__first_name']
    readonly_fields = ['booking_date', 'confirmation_date', 'cancellation_date']


@admin.register(JoinRequest)
class JoinRequestAdmin(admin.ModelAdmin):
    list_display = ['student', 'primary_student', 'time_slot', 'status', 'requested_at']
    list_filter = ['status', 'requested_at']
    search_fields = ['student__email', 'primary_student__email']
    readonly_fields = ['requested_at', 'responded_at']


@admin.register(SessionAttendance)
class SessionAttendanceAdmin(admin.ModelAdmin):
    list_display = ['booking', 'attended', 'joined_at', 'duration_minutes']
    list_filter = ['attended', 'joined_at']
    search_fields = ['booking__student__email', 'booking__course__title']
