from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    CustomTokenObtainPairView, StudentRegistrationView, TeacherRegistrationView, 
    CurrentUserView, UpdateProfileView, ChangePasswordView, PendingTeachersView,
    ApproveTeacherView, AllTeachersView, ApprovedTeachersView,
    AllStudentsView, TeacherDetailView
)

urlpatterns = [
    # Authentication
    path('login/', CustomTokenObtainPairView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Registration
    path('register/student/', StudentRegistrationView.as_view(), name='register_student'),
    path('register/teacher/', TeacherRegistrationView.as_view(), name='register_teacher'),
    
    # Profile
    path('me/', CurrentUserView.as_view(), name='current_user'),
    path('profile/update/', UpdateProfileView.as_view(), name='update_profile'),
    path('password/change/', ChangePasswordView.as_view(), name='change_password'),
    
    # Teachers
    path('teachers/pending/', PendingTeachersView.as_view(), name='pending_teachers'),
    path('teachers/<int:teacher_id>/approve/', ApproveTeacherView.as_view(), name='approve_teacher'),
    path('teachers/all/', AllTeachersView.as_view(), name='all_teachers'),
    path('teachers/approved/', ApprovedTeachersView.as_view(), name='approved_teachers'),
    path('teachers/<int:id>/', TeacherDetailView.as_view(), name='teacher_detail'),
    
    # Students
    path('students/all/', AllStudentsView.as_view(), name='all_students'),
]
