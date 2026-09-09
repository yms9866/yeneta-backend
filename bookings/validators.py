from django.utils import timezone
from django.core.exceptions import ValidationError

def validate_no_time_conflict(user, start_datetime, end_datetime, exclude_booking_id=None):
    """
    Validates that the user doesn't have any conflicting bookings or time slots
    in the specified time range.
    """
    from .models import Booking
    from courses.models import TimeSlot
    
    # Check for conflicting bookings
    conflicting_bookings = Booking.objects.filter(
        student=user,
        time_slot__start_datetime__lt=end_datetime,
        time_slot__end_datetime__gt=start_datetime,
        status__in=['PENDING', 'CONFIRMED']
    )
    
    if exclude_booking_id:
        conflicting_bookings = conflicting_bookings.exclude(id=exclude_booking_id)
    
    if conflicting_bookings.exists():
        conflicts = [
            f"{b.time_slot.course.title} at {b.time_slot.start_datetime}" 
            for b in conflicting_bookings[:3]  # Show first 3 conflicts
        ]
        raise ValidationError(
            f"You already have a booking during this time: {', '.join(conflicts)}"
        )
    
    # Check for conflicting time slots where user is a teacher
    conflicting_slots = TimeSlot.objects.filter(
        teacher=user,
        start_datetime__lt=end_datetime,
        end_datetime__gt=start_datetime
    )
    
    if conflicting_slots.exists():
        conflicts = [
            f"{slot.course.title} at {slot.start_datetime}" 
            for slot in conflicting_slots[:3]
        ]
        raise ValidationError(
            f"You have a teaching session during this time: {', '.join(conflicts)}"
        )


def validate_teacher_availability(teacher, start_datetime, end_datetime, exclude_slot_id=None):
    """
    Validates that the teacher doesn't have any conflicting time slots
    during the specified time range.
    """
    from courses.models import TimeSlot
    
    # Check for conflicting time slots
    conflicting_slots = TimeSlot.objects.filter(
        teacher=teacher,
        start_datetime__lt=end_datetime,
        end_datetime__gt=start_datetime
    )
    
    if exclude_slot_id:
        conflicting_slots = conflicting_slots.exclude(id=exclude_slot_id)
    
    if conflicting_slots.exists():
        conflicts = [
            f"{slot.course.title} at {slot.start_datetime}" 
            for slot in conflicting_slots[:3]
        ]
        return {
            'is_available': False,
            'conflicts': conflicts,
            'message': f"Teacher has conflicting sessions: {', '.join(conflicts)}"
        }
    
    return {'is_available': True}
