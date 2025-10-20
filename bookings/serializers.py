from rest_framework import serializers
from .models import Booking, JoinRequest, SessionAttendance, CustomTimeSlotRequest
from courses.serializers import TimeSlotSerializer, CourseSerializer
from django.utils import timezone


class BookingSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_email = serializers.CharField(source='student.email', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    teacher_name = serializers.CharField(source='time_slot.teacher.full_name', read_only=True)
    time_slot_details = TimeSlotSerializer(source='time_slot', read_only=True)
    course_details = CourseSerializer(source='course', read_only=True)
    
    class Meta:
        model = Booking
        fields = '__all__'
        read_only_fields = ['student', 'booking_date', 'confirmation_date', 
                           'cancellation_date', 'reminder_sent']


class CreateBookingSerializer(serializers.Serializer):
    time_slot_id = serializers.IntegerField()
    notes = serializers.CharField(required=False, allow_blank=True)
    
    def validate_time_slot_id(self, value):
        from courses.models import TimeSlot
        try:
            time_slot = TimeSlot.objects.get(id=value)
        except TimeSlot.DoesNotExist:
            raise serializers.ValidationError('Time slot not found')
        
        if time_slot.is_expired():
            raise serializers.ValidationError('This time slot has expired')
        
        if time_slot.status == 'FULLY_BOOKED':
            raise serializers.ValidationError('This time slot is fully booked')
        
        return value


class JoinRequestSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_email = serializers.CharField(source='student.email', read_only=True)
    primary_student_name = serializers.CharField(source='primary_student.full_name', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    time_slot_details = TimeSlotSerializer(source='time_slot', read_only=True)
    
    class Meta:
        model = JoinRequest
        fields = '__all__'
        read_only_fields = ['student', 'primary_student', 'status', 'responded_at', 'requested_at']


class CreateJoinRequestSerializer(serializers.Serializer):
    time_slot_id = serializers.IntegerField()
    request_message = serializers.CharField(required=False, allow_blank=True)
    
    def validate_time_slot_id(self, value):
        from courses.models import TimeSlot
        try:
            time_slot = TimeSlot.objects.get(id=value)
        except TimeSlot.DoesNotExist:
            raise serializers.ValidationError('Time slot not found')
        
        if time_slot.is_expired():
            raise serializers.ValidationError('This time slot has expired')
        
        if time_slot.status == 'AVAILABLE':
            raise serializers.ValidationError('This time slot is available. Book it directly instead.')
        
        if time_slot.status == 'FULLY_BOOKED':
            raise serializers.ValidationError('This time slot is fully booked')
        
        return value


class RespondJoinRequestSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=['APPROVE', 'REJECT'])
    response_message = serializers.CharField(required=False, allow_blank=True)


class SessionAttendanceSerializer(serializers.ModelSerializer):
    booking_details = BookingSerializer(source='booking', read_only=True)
    
    class Meta:
        model = SessionAttendance
        fields = '__all__'
        read_only_fields = ['booking', 'joined_at', 'left_at', 'duration_minutes']


class CustomTimeSlotRequestSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_email = serializers.CharField(source='student.email', read_only=True)
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    course_details = CourseSerializer(source='course', read_only=True)
    time_slot_details = TimeSlotSerializer(source='created_time_slot', read_only=True)
    
    class Meta:
        model = CustomTimeSlotRequest
        fields = '__all__'
        read_only_fields = ['student', 'teacher', 'status', 'teacher_response', 
                           'created_time_slot', 'requested_at', 'responded_at']


class CreateCustomTimeSlotRequestSerializer(serializers.Serializer):
    course_id = serializers.IntegerField()
    requested_start_datetime = serializers.DateTimeField()
    requested_end_datetime = serializers.DateTimeField()
    meeting_type = serializers.ChoiceField(choices=['ZOOM', 'IN_APP'], default='ZOOM')
    student_message = serializers.CharField(required=False, allow_blank=True)
    
    def validate_course_id(self, value):
        from courses.models import Course
        try:
            course = Course.objects.get(id=value, is_approved=True, is_active=True)
        except Course.DoesNotExist:
            raise serializers.ValidationError('Course not found or not available')
        return value
    
    def validate(self, data):
        start = data.get('requested_start_datetime')
        end = data.get('requested_end_datetime')
        
        # Validate end time is after start time
        if end <= start:
            raise serializers.ValidationError({
                'requested_end_datetime': 'End time must be after start time'
            })
        
        # Validate start time is in the future
        if start <= timezone.now():
            raise serializers.ValidationError({
                'requested_start_datetime': 'Start time must be in the future'
            })
        
        # Validate reasonable duration (at least 30 minutes, max 4 hours)
        duration = (end - start).total_seconds() / 60
        if duration < 30:
            raise serializers.ValidationError('Session must be at least 30 minutes long')
        if duration > 240:
            raise serializers.ValidationError('Session cannot be longer than 4 hours')
        
        return data


class RespondCustomTimeSlotRequestSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=['APPROVE', 'DECLINE'])
    teacher_response = serializers.CharField(required=False, allow_blank=True)
