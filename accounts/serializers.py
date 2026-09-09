from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from datetime import timedelta
from .models import StudentProfile, TeacherProfile, AdminProfile

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'phone', 'role', 
                  'profile_picture', 'is_active', 'date_joined', 'full_name']
        read_only_fields = ['id', 'date_joined', 'full_name']


class StudentProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = StudentProfile
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class TeacherProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.full_name', read_only=True)
    specializations_list = serializers.ListField(source='get_specializations_list', read_only=True)
    
    class Meta:
        model = TeacherProfile
        fields = '__all__'
        read_only_fields = ['approval_status', 'approved_by', 'approved_at', 
                           'rejection_reason', 'created_at', 'updated_at']


class AdminProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = AdminProfile
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class StudentRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, min_length=8)
    address = serializers.CharField()
    city = serializers.CharField()
    country = serializers.CharField(default='Ethiopia')
    date_of_birth = serializers.DateField(required=False)
    emergency_contact = serializers.CharField(required=False)
    
    class Meta:
        model = User
        fields = ['email', 'password', 'password_confirm', 'first_name', 'last_name', 
                  'phone', 'address', 'city', 'country', 'date_of_birth', 'emergency_contact']
    
    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({'password': 'Passwords do not match'})
        return data
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        address = validated_data.pop('address')
        city = validated_data.pop('city')
        country = validated_data.pop('country', 'Ethiopia')
        date_of_birth = validated_data.pop('date_of_birth', None)
        emergency_contact = validated_data.pop('emergency_contact', '')
        
        user = User.objects.create_user(role='STUDENT', **validated_data)
        StudentProfile.objects.create(
            user=user,
            address=address,
            city=city,
            country=country,
            date_of_birth=date_of_birth,
            emergency_contact=emergency_contact
        )
        return user


class TeacherRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, min_length=8)
    bio = serializers.CharField()
    qualifications = serializers.CharField()
    qualification_document = serializers.FileField()
    years_of_experience = serializers.IntegerField(min_value=0)
    specializations = serializers.CharField()
    
    class Meta:
        model = User
        fields = ['email', 'password', 'password_confirm', 'first_name', 'last_name', 
                  'phone', 'bio', 'qualifications', 'qualification_document', 
                  'years_of_experience', 'specializations']
    
    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({'password': 'Passwords do not match'})
        return data
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        bio = validated_data.pop('bio')
        qualifications = validated_data.pop('qualifications')
        qualification_document = validated_data.pop('qualification_document')
        years_of_experience = validated_data.pop('years_of_experience')
        specializations = validated_data.pop('specializations')
        
        user = User.objects.create_user(role='TEACHER', is_active=False, **validated_data)
        TeacherProfile.objects.create(
            user=user,
            bio=bio,
            qualifications=qualifications,
            qualification_document=qualification_document,
            years_of_experience=years_of_experience,
            specializations=specializations
        )
        return user


class TeacherApprovalSerializer(serializers.Serializer):
    approval_status = serializers.ChoiceField(choices=['APPROVED', 'REJECTED'])
    rejection_reason = serializers.CharField(required=False, allow_blank=True)
    
    def validate(self, data):
        if data['approval_status'] == 'REJECTED' and not data.get('rejection_reason'):
            raise serializers.ValidationError({'rejection_reason': 'Rejection reason is required'})
        return data


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, min_length=8)
    new_password_confirm = serializers.CharField(required=True, min_length=8)
    
    def validate(self, data):
        if data['new_password'] != data['new_password_confirm']:
            raise serializers.ValidationError({'new_password': 'Passwords do not match'})
        return data


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom JWT serializer with role-based token expiration times:
    - Students: 60 minutes inactivity timeout
    - Teachers: 30 minutes inactivity timeout
    - Admins: 15 minutes inactivity timeout
    """
    
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        
        # Add custom claims
        token['role'] = user.role
        token['email'] = user.email
        token['full_name'] = user.full_name
        
        # Set role-based expiration time
        if user.role == 'STUDENT':
            # Students: 60 minutes
            token.set_exp(lifetime=timedelta(minutes=60))
        elif user.role == 'TEACHER':
            # Teachers: 30 minutes
            token.set_exp(lifetime=timedelta(minutes=30))
        elif user.role == 'ADMIN':
            # Admins: 15 minutes
            token.set_exp(lifetime=timedelta(minutes=15))
        
        return token
    
    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Add user info to response
        data['user'] = {
            'id': self.user.id,
            'email': self.user.email,
            'role': self.user.role,
            'full_name': self.user.full_name,
        }
        
        return data
