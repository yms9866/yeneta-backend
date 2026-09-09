from rest_framework import serializers
from .models import Category, Course, TimeSlot, CourseReview
from accounts.serializers import UserSerializer


class CategorySerializer(serializers.ModelSerializer):
    course_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'code', 'description', 'icon', 'is_active', 
                  'created_by', 'created_at', 'updated_at', 'course_count']
        read_only_fields = ['created_by', 'created_at', 'updated_at']
    
    def get_course_count(self, obj):
        return obj.courses.filter(is_active=True, is_approved=True).count()


class CourseSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    teacher_email = serializers.CharField(source='teacher.email', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_code = serializers.CharField(source='category.code', read_only=True)
    average_rating = serializers.SerializerMethodField()
    total_reviews = serializers.SerializerMethodField()
    approved_by_name = serializers.CharField(source='approved_by.full_name', read_only=True, allow_null=True)
    
    class Meta:
        model = Course
        fields = '__all__'
        read_only_fields = ['teacher', 'is_approved', 'approved_by', 'approved_at', 
                           'rejection_reason', 'created_at', 'updated_at']
    
    def get_average_rating(self, obj):
        reviews = obj.reviews.all()
        if reviews.exists():
            return round(sum(r.rating for r in reviews) / reviews.count(), 1)
        return 0
    
    def get_total_reviews(self, obj):
        return obj.reviews.count()


class TimeSlotSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='course.title', read_only=True)
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    available_slots = serializers.SerializerMethodField()
    max_students = serializers.IntegerField(source='course.max_students_per_session', read_only=True)
    
    class Meta:
        model = TimeSlot
        fields = '__all__'
        read_only_fields = ['teacher', 'status', 'zoom_meeting_id', 'zoom_meeting_link', 
                           'zoom_meeting_password', 'in_app_room_id', 'created_at', 'updated_at']
    
    def get_available_slots(self, obj):
        return obj.available_slots()
    
    def validate(self, data):
        start_datetime = data.get('start_datetime')
        end_datetime = data.get('end_datetime')
        
        if start_datetime and end_datetime:
            if end_datetime <= start_datetime:
                raise serializers.ValidationError({
                    'end_datetime': 'End time must be after start time'
                })
        
        return data


class TimeSlotCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TimeSlot
        fields = ['course', 'start_datetime', 'end_datetime', 'meeting_type', 'notes']
    
    def validate(self, data):
        start_datetime = data.get('start_datetime')
        end_datetime = data.get('end_datetime')
        course = data.get('course')
        
        if end_datetime <= start_datetime:
            raise serializers.ValidationError({
                'end_datetime': 'End time must be after start time'
            })
        
        # Check for overlapping slots for the same teacher
        teacher = self.context['request'].user
        overlapping_slots = TimeSlot.objects.filter(
            teacher=teacher,
            start_datetime__lt=end_datetime,
            end_datetime__gt=start_datetime,
            status__in=['AVAILABLE', 'PARTIALLY_BOOKED', 'FULLY_BOOKED']
        )
        
        if self.instance:
            overlapping_slots = overlapping_slots.exclude(id=self.instance.id)
        
        if overlapping_slots.exists():
            raise serializers.ValidationError({
                'start_datetime': 'This time slot overlaps with an existing slot'
            })
        
        return data


class CourseReviewSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_email = serializers.CharField(source='student.email', read_only=True)
    
    class Meta:
        model = CourseReview
        fields = '__all__'
        read_only_fields = ['student', 'created_at', 'updated_at']
    
    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError('Rating must be between 1 and 5')
        return value
