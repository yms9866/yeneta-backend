from rest_framework import serializers
from .models import Booking, JoinRequest, SessionAttendance, CustomTimeSlotRequest
from courses.serializers import TimeSlotSerializer, CourseSerializer
from django.utils import timezone
from courses.models import TimeSlot
from .validators import validate_no_time_conflict, validate_teacher_availability


class BookingSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_email = serializers.CharField(source='student.email', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    teacher_name = serializers.CharField(source='time_slot.teacher.full_name', read_only=True)
    time_slot_details = TimeSlotSerializer(source='time_slot', read_only=True)
    course_details = CourseSerializer(source='course', read_only=True)
    
    class Meta:
        model = Booking
        fields = ['id', 'student', 'time_slot', 'time_slot_details', 'course', 'course_title', 
                 'course_details', 'teacher_name', 'student_name', 'student_email', 'status', 
                 'is_primary', 'notes', 'booking_date', 'confirmation_date', 'cancellation_date', 
                 'cancellation_reason']
        read_only_fields = ['student', 'status', 'is_primary', 'booking_date', 'confirmation_date', 
                          'cancellation_date', 'cancellation_reason']
    
    def validate(self, data):
        # Only validate for new bookings (not updates)
        if self.instance is None and 'time_slot' in data:
            time_slot = data['time_slot']
            user = self.context['request'].user
            
            # Check if the time slot is in the future
            if time_slot.start_datetime <= timezone.now():
                raise serializers.ValidationError({
                    'time_slot': 'Cannot book a session in the past.'
                })
            
            # Check for time conflicts
            try:
                validate_no_time_conflict(
                    user=user,
                    start_datetime=time_slot.start_datetime,
                    end_datetime=time_slot.end_datetime
                )
            except serializers.ValidationError as e:
                raise serializers.ValidationError({
                    'time_slot': str(e)
                })
            
            # Check teacher availability
            availability = validate_teacher_availability(
                teacher=time_slot.teacher,
                start_datetime=time_slot.start_datetime,
                end_datetime=time_slot.end_datetime,
                exclude_slot_id=time_slot.id if time_slot.id else None
            )
            
            if not availability['is_available']:
                raise serializers.ValidationError({
                    'time_slot': availability['message']
                })
        
        return data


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
        
        return time_slot  # Return the time_slot object for use in validate
    
    def validate(self, data):
        time_slot = data.get('time_slot_id')  # This now contains the TimeSlot object
        user = self.context['request'].user
        
        # Check for time conflicts
        try:
            validate_no_time_conflict(
                user=user,
                start_datetime=time_slot.start_datetime,
                end_datetime=time_slot.end_datetime
            )
        except serializers.ValidationError as e:
            raise serializers.ValidationError({
                'time_slot': str(e)
            })
        
        # Check teacher availability
        availability = validate_teacher_availability(
            teacher=time_slot.teacher,
            start_datetime=time_slot.start_datetime,
            end_datetime=time_slot.end_datetime,
            exclude_slot_id=time_slot.id
        )
        
        if not availability['is_available']:
            raise serializers.ValidationError({
                'time_slot': availability['message']
            })
        
        data['time_slot'] = time_slot  # Add time_slot to validated data
        return data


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
    conflict_info = serializers.SerializerMethodField()
    
    def get_conflict_info(self, obj):
        if not hasattr(obj, 'teacher_has_conflicts') or not obj.teacher_has_conflicts:
            return None
            
        return {
            'has_conflicts': True,
            'message': 'You have other sessions scheduled during this time',
            'conflicts': getattr(obj, 'conflict_details', {})
        }
    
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
            course = Course.objects.get(id=value, is_active=True, is_approved=True)
        except Course.DoesNotExist:
            raise serializers.ValidationError('Course not found or not available for booking')
        return course
    
    def validate(self, data):
        start = data['requested_start_datetime']
        end = data['requested_end_datetime']
        course = data['course_id']  # This is the Course object from validate_course_id
        user = self.context['request'].user
        
        if start >= end:
            raise serializers.ValidationError({
                'requested_end_datetime': 'End time must be after start time'
            })
            
        if start <= timezone.now():
            raise serializers.ValidationError({
                'requested_start_datetime': 'Start time must be in the future'
            })
            
        # Ensure the time slot is at least 30 minutes
        if (end - start).total_seconds() < 1800:  # 30 minutes in seconds
            raise serializers.ValidationError({
                'requested_end_datetime': 'Time slot must be at least 30 minutes'
            })
        
        # Check for student's time conflicts
        try:
            validate_no_time_conflict(
                user=user,
                start_datetime=start,
                end_datetime=end
            )
        except serializers.ValidationError as e:
            raise serializers.ValidationError({
                'requested_time': str(e)
            })
        
        # Check teacher's availability but don't block the request
        availability = validate_teacher_availability(
            teacher=course.teacher,
            start_datetime=start,
            end_datetime=end
        )
        
        # Instead of raising an error, add the conflict information to the validated data
        # The frontend can use this to show a warning to the teacher
        if not availability['is_available']:
            data['teacher_conflicts'] = {
                'has_conflicts': True,
                'message': 'Warning: Teacher has conflicting sessions during this time',
                'conflicts': availability.get('conflicts', [])
            }
        else:
            data['teacher_conflicts'] = {
                'has_conflicts': False
            }
            
        return data


class RespondCustomTimeSlotRequestSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=['APPROVE', 'DECLINE'])
    teacher_response = serializers.CharField(required=False, allow_blank=True)
