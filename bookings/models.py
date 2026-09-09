from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from courses.models import Course, TimeSlot

User = get_user_model()


class Booking(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('CANCELLED', 'Cancelled'),
        ('COMPLETED', 'Completed'),
        ('NO_SHOW', 'No Show'),
    ]
    
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    time_slot = models.ForeignKey(TimeSlot, on_delete=models.CASCADE, related_name='bookings')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='bookings')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')
    is_primary = models.BooleanField(default=True, help_text='True if student booked the slot first')
    notes = models.TextField(blank=True)
    booking_date = models.DateTimeField(auto_now_add=True)
    confirmation_date = models.DateTimeField(null=True, blank=True)
    cancellation_date = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)
    reminder_sent = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'bookings'
        ordering = ['-booking_date']
        unique_together = ['student', 'time_slot']
    
    def __str__(self):
        return f"{self.student.full_name} - {self.course.title} - {self.time_slot.start_datetime}"
    
    def confirm(self):
        self.status = 'CONFIRMED'
        self.confirmation_date = timezone.now()
        self.save()
        self.time_slot.update_status()
    
    def cancel(self, reason=''):
        self.status = 'CANCELLED'
        self.cancellation_date = timezone.now()
        self.cancellation_reason = reason
        self.save()
        self.time_slot.update_status()


class JoinRequest(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='join_requests')
    time_slot = models.ForeignKey(TimeSlot, on_delete=models.CASCADE, related_name='join_requests')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='join_requests')
    primary_student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_join_requests')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')
    request_message = models.TextField(blank=True)
    response_message = models.TextField(blank=True)
    requested_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'join_requests'
        ordering = ['-requested_at']
        unique_together = ['student', 'time_slot']
    
    def __str__(self):
        return f"{self.student.full_name} requests to join {self.time_slot}"
    
    def approve(self, response_message=''):
        if self.time_slot.available_slots() <= 0:
            raise ValueError('No available slots')
        
        self.status = 'APPROVED'
        self.response_message = response_message
        self.responded_at = timezone.now()
        self.save()
        
        # Create booking for the requesting student
        Booking.objects.create(
            student=self.student,
            time_slot=self.time_slot,
            course=self.course,
            status='CONFIRMED',
            is_primary=False,
            confirmation_date=timezone.now()
        )
        
        self.time_slot.update_status()
    
    def reject(self, response_message=''):
        self.status = 'REJECTED'
        self.response_message = response_message
        self.responded_at = timezone.now()
        self.save()


class SessionAttendance(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='attendance')
    joined_at = models.DateTimeField(null=True, blank=True)
    left_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=0)
    attended = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'session_attendance'
    
    def __str__(self):
        return f"Attendance: {self.booking.student.full_name} - {self.booking.course.title}"


class CustomTimeSlotRequest(models.Model):
    """Students can request custom time slots for courses"""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('DECLINED', 'Declined'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='custom_timeslot_requests')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='custom_timeslot_requests')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_timeslot_requests')
    
    # Requested time details
    requested_start_datetime = models.DateTimeField()
    requested_end_datetime = models.DateTimeField()
    meeting_type = models.CharField(max_length=10, choices=[('ZOOM', 'Zoom'), ('IN_APP', 'In-App')], default='ZOOM')
    student_message = models.TextField(blank=True, help_text='Message from student explaining why they need this time')
    
    # Response
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')
    teacher_response = models.TextField(blank=True)
    
    # Conflict tracking
    teacher_has_conflicts = models.BooleanField(default=False, help_text='True if the teacher has other bookings during this time')
    conflict_details = models.JSONField(null=True, blank=True, help_text='Details about scheduling conflicts with this time slot')
    
    # If approved, link to created time slot
    created_time_slot = models.ForeignKey(TimeSlot, on_delete=models.SET_NULL, null=True, blank=True, related_name='custom_requests')
    
    # Timestamps
    requested_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'custom_timeslot_requests'
        ordering = ['-requested_at']
    
    def __str__(self):
        return f"{self.student.full_name} requests {self.course.title} at {self.requested_start_datetime}"
    
    def approve(self, teacher_response=''):
        """Teacher approves the request and creates a time slot with priority for the student"""
        from courses.models import TimeSlot
        
        # Create the time slot
        time_slot = TimeSlot.objects.create(
            course=self.course,
            teacher=self.teacher,
            start_datetime=self.requested_start_datetime,
            end_datetime=self.requested_end_datetime,
            meeting_type=self.meeting_type,
            status='AVAILABLE',
            notes=f'Custom request by {self.student.full_name}'
        )
        
        # Update request status
        self.status = 'APPROVED'
        self.teacher_response = teacher_response
        self.responded_at = timezone.now()
        self.created_time_slot = time_slot
        self.save()
        
        # Automatically create a booking for the requesting student (priority booking)
        booking = Booking.objects.create(
            student=self.student,
            time_slot=time_slot,
            course=self.course,
            status='CONFIRMED',
            is_primary=True,
            notes=f'Priority booking - custom time request approved',
            confirmation_date=timezone.now()
        )
        
        time_slot.update_status()
        
        return time_slot, booking
    
    def decline(self, teacher_response=''):
        """Teacher declines the request"""
        self.status = 'DECLINED'
        self.teacher_response = teacher_response
        self.responded_at = timezone.now()
        self.save()
    
    def cancel(self):
        """Student cancels their request"""
        if self.status == 'PENDING':
            self.status = 'CANCELLED'
            self.save()
