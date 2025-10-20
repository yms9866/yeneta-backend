from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from .models import Booking
from notifications.models import Notification


@shared_task
def send_session_reminders():
    """Send reminders for sessions starting in 30 minutes"""
    now = timezone.now()
    reminder_time = now + timedelta(minutes=30)
    
    # Get bookings for sessions starting in ~30 minutes that haven't been reminded
    upcoming_bookings = Booking.objects.filter(
        status='CONFIRMED',
        reminder_sent=False,
        time_slot__start_datetime__gte=now,
        time_slot__start_datetime__lte=reminder_time
    ).select_related('student', 'time_slot', 'course')
    
    for booking in upcoming_bookings:
        # Create notification for student
        Notification.objects.create(
            user=booking.student,
            notification_type='REMINDER',
            title='Session Reminder',
            message=f'Your session "{booking.course.title}" starts in 30 minutes',
            related_booking=booking
        )
        
        # Mark reminder as sent
        booking.reminder_sent = True
        booking.save()
    
    return f'Sent {upcoming_bookings.count()} reminders'


@shared_task
def check_expired_sessions():
    """Mark expired sessions as completed or no-show"""
    now = timezone.now()
    
    # Get bookings for sessions that have ended
    expired_bookings = Booking.objects.filter(
        status='CONFIRMED',
        time_slot__end_datetime__lt=now
    )
    
    for booking in expired_bookings:
        # Check if attendance was recorded
        if hasattr(booking, 'attendance') and booking.attendance.attended:
            booking.status = 'COMPLETED'
        else:
            booking.status = 'NO_SHOW'
        booking.save()
    
    return f'Processed {expired_bookings.count()} expired sessions'
