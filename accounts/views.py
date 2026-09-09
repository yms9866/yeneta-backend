from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import StudentProfile, TeacherProfile, AdminProfile
from .serializers import (
    UserSerializer, StudentProfileSerializer, TeacherProfileSerializer,
    AdminProfileSerializer, StudentRegistrationSerializer, 
    TeacherRegistrationSerializer, TeacherApprovalSerializer,
    ChangePasswordSerializer, CustomTokenObtainPairSerializer
)
from .permissions import IsAdmin, IsTeacher, IsStudent

User = get_user_model()


class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom login view that returns JWT tokens with role-based expiration times.
    """
    serializer_class = CustomTokenObtainPairSerializer


class StudentRegistrationView(generics.CreateAPIView):
    serializer_class = StudentRegistrationSerializer
    permission_classes = [permissions.AllowAny]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({
            'message': 'Student registered successfully',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)


class TeacherRegistrationView(generics.CreateAPIView):
    serializer_class = TeacherRegistrationSerializer
    permission_classes = [permissions.AllowAny]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({
            'message': 'Teacher registration submitted. Await admin approval.',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)


class CurrentUserView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        user = request.user
        user_data = UserSerializer(user).data
        
        profile_data = None
        if user.role == 'STUDENT':
            profile_data = StudentProfileSerializer(user.student_profile).data
        elif user.role == 'TEACHER':
            profile_data = TeacherProfileSerializer(user.teacher_profile).data
        elif user.role == 'ADMIN':
            profile_data = AdminProfileSerializer(user.admin_profile).data
        
        return Response({
            'user': user_data,
            'profile': profile_data
        })


class UpdateProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def put(self, request):
        user = request.user
        user_serializer = UserSerializer(user, data=request.data, partial=True)
        
        if user_serializer.is_valid():
            user_serializer.save()
            
            # Update profile based on role
            if user.role == 'STUDENT':
                profile_serializer = StudentProfileSerializer(
                    user.student_profile, data=request.data, partial=True
                )
            elif user.role == 'TEACHER':
                profile_serializer = TeacherProfileSerializer(
                    user.teacher_profile, data=request.data, partial=True
                )
            else:
                profile_serializer = AdminProfileSerializer(
                    user.admin_profile, data=request.data, partial=True
                )
            
            if profile_serializer.is_valid():
                profile_serializer.save()
                return Response({
                    'message': 'Profile updated successfully',
                    'user': user_serializer.data,
                    'profile': profile_serializer.data
                })
            return Response(profile_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response(user_serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        if serializer.is_valid():
            user = request.user
            if not user.check_password(serializer.validated_data['old_password']):
                return Response(
                    {'old_password': 'Incorrect password'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            user.set_password(serializer.validated_data['new_password'])
            user.save()
            return Response({'message': 'Password changed successfully'})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PendingTeachersView(generics.ListAPIView):
    serializer_class = TeacherProfileSerializer
    permission_classes = [IsAdmin]
    
    def get_queryset(self):
        return TeacherProfile.objects.filter(approval_status='PENDING').order_by('-created_at')


class ApproveTeacherView(APIView):
    permission_classes = [IsAdmin]
    
    def post(self, request, teacher_id):
        try:
            teacher_profile = TeacherProfile.objects.get(id=teacher_id)
        except TeacherProfile.DoesNotExist:
            return Response(
                {'error': 'Teacher not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = TeacherApprovalSerializer(data=request.data)
        if serializer.is_valid():
            approval_status = serializer.validated_data['approval_status']
            teacher_profile.approval_status = approval_status
            teacher_profile.approved_by = request.user
            teacher_profile.approved_at = timezone.now()
            
            if approval_status == 'APPROVED':
                teacher_profile.user.is_active = True
                teacher_profile.user.save()
                message = f'Teacher {teacher_profile.user.full_name} approved successfully'
            else:
                teacher_profile.rejection_reason = serializer.validated_data.get('rejection_reason', '')
                message = f'Teacher {teacher_profile.user.full_name} rejected'
            
            teacher_profile.save()
            
            # TODO: Send email notification to teacher
            
            return Response({
                'message': message,
                'teacher': TeacherProfileSerializer(teacher_profile).data
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AllTeachersView(generics.ListAPIView):
    serializer_class = TeacherProfileSerializer
    permission_classes = [IsAdmin]
    queryset = TeacherProfile.objects.all().order_by('-created_at')


class ApprovedTeachersView(generics.ListAPIView):
    serializer_class = TeacherProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return TeacherProfile.objects.filter(approval_status='APPROVED').order_by('-created_at')


class AllStudentsView(generics.ListAPIView):
    serializer_class = StudentProfileSerializer
    permission_classes = [IsAdmin]
    queryset = StudentProfile.objects.all().order_by('-created_at')


class TeacherDetailView(generics.RetrieveAPIView):
    serializer_class = TeacherProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = TeacherProfile.objects.filter(approval_status='APPROVED')
    lookup_field = 'id'
