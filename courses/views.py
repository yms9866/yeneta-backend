from rest_framework import generics, status, permissions, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from django.db.models import Count
from django_filters.rest_framework import DjangoFilterBackend
from .models import Category, Course, TimeSlot, CourseReview
from .serializers import (
    CategorySerializer, CourseSerializer, TimeSlotSerializer, 
    TimeSlotCreateSerializer, CourseReviewSerializer
)
from accounts.permissions import IsTeacher, IsStudent, IsAdmin


class CourseListView(generics.ListAPIView):
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['level', 'category', 'teacher']
    search_fields = ['title', 'description', 'category__name']
    ordering_fields = ['created_at', 'price_per_session', 'title']
    
    def get_queryset(self):
        # Students and teachers see only approved and active courses
        # Admins see all courses
        if self.request.user.role == 'ADMIN':
            return Course.objects.filter(teacher__is_active=True)
        return Course.objects.filter(is_active=True, is_approved=True, teacher__is_active=True)


class CourseDetailView(generics.RetrieveAPIView):
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Course.objects.filter(is_active=True)
    lookup_field = 'id'


class TeacherCourseListView(generics.ListAPIView):
    serializer_class = CourseSerializer
    permission_classes = [IsTeacher]
    
    def get_queryset(self):
        return Course.objects.filter(teacher=self.request.user)


class CreateCourseView(generics.CreateAPIView):
    serializer_class = CourseSerializer
    permission_classes = [IsTeacher]
    
    def create(self, request, *args, **kwargs):
        # Check if teacher can create courses (registration fee paid)
        teacher_profile = request.user.teacher_profile
        if not teacher_profile.can_create_courses:
            return Response({
                'error': 'You must complete registration fee payment before creating courses',
                'is_approved': teacher_profile.approval_status == 'APPROVED',
                'bank_details_complete': teacher_profile.bank_details_complete,
                'registration_fee_paid': teacher_profile.registration_fee_paid
            }, status=status.HTTP_403_FORBIDDEN)
        
        return super().create(request, *args, **kwargs)
    
    def perform_create(self, serializer):
        # Course created as not approved by default, requires admin approval
        serializer.save(teacher=self.request.user, is_approved=False, is_active=False)


class UpdateCourseView(generics.UpdateAPIView):
    serializer_class = CourseSerializer
    permission_classes = [IsTeacher]
    lookup_field = 'id'
    
    def get_queryset(self):
        return Course.objects.filter(teacher=self.request.user)


class DeleteCourseView(generics.DestroyAPIView):
    permission_classes = [IsTeacher]
    lookup_field = 'id'
    
    def get_queryset(self):
        return Course.objects.filter(teacher=self.request.user)


class CourseTimeSlotsView(generics.ListAPIView):
    serializer_class = TimeSlotSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        course_id = self.kwargs['course_id']
        now = timezone.now()
        return TimeSlot.objects.filter(
            course_id=course_id,
            start_datetime__gte=now,
            status__in=['AVAILABLE', 'PARTIALLY_BOOKED']
        )


class TeacherTimeSlotsView(generics.ListAPIView):
    serializer_class = TimeSlotSerializer
    permission_classes = [IsTeacher]
    
    def get_queryset(self):
        return TimeSlot.objects.filter(teacher=self.request.user).order_by('start_datetime')


class CreateTimeSlotView(generics.CreateAPIView):
    serializer_class = TimeSlotCreateSerializer
    permission_classes = [IsTeacher]
    
    def perform_create(self, serializer):
        time_slot = serializer.save(teacher=self.request.user)
        
        # Generate Zoom meeting or in-app room
        if time_slot.meeting_type == 'ZOOM':
            try:
                from utils.zoom_helper import create_zoom_meeting
                meeting_data = create_zoom_meeting(
                    topic=f"{time_slot.course.title} - {time_slot.teacher.full_name}",
                    start_time=time_slot.start_datetime,
                    duration_minutes=(time_slot.end_datetime - time_slot.start_datetime).seconds // 60,
                    agenda=time_slot.notes or ""
                )
                time_slot.zoom_meeting_id = meeting_data['id']
                time_slot.zoom_meeting_link = meeting_data['join_url']
                time_slot.zoom_meeting_password = meeting_data.get('password', '')
                time_slot.save()
            except Exception as e:
                # Log error but don't fail the creation
                print(f"Failed to create Zoom meeting: {e}")
                # You can add proper logging here
        else:
            # Generate in-app room ID
            import uuid
            time_slot.in_app_room_id = str(uuid.uuid4())
            time_slot.save()


class UpdateTimeSlotView(generics.UpdateAPIView):
    serializer_class = TimeSlotCreateSerializer
    permission_classes = [IsTeacher]
    lookup_field = 'id'
    
    def get_queryset(self):
        return TimeSlot.objects.filter(teacher=self.request.user)


class DeleteTimeSlotView(APIView):
    permission_classes = [IsTeacher]
    
    def delete(self, request, slot_id):
        try:
            time_slot = TimeSlot.objects.get(id=slot_id, teacher=request.user)
        except TimeSlot.DoesNotExist:
            return Response(
                {'error': 'Time slot not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if there are any confirmed bookings
        from bookings.models import Booking
        confirmed_bookings = Booking.objects.filter(
            time_slot=time_slot,
            status='CONFIRMED'
        )
        
        if confirmed_bookings.exists():
            return Response(
                {'error': 'Cannot delete time slot with confirmed bookings'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Cancel pending bookings
        pending_bookings = Booking.objects.filter(
            time_slot=time_slot,
            status='PENDING'
        )
        pending_bookings.update(status='CANCELLED')
        
        time_slot.delete()
        return Response({'message': 'Time slot deleted successfully'})


class CoursesByTeacherView(generics.ListAPIView):
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        teacher_id = self.kwargs['teacher_id']
        return Course.objects.filter(
            teacher_id=teacher_id,
            is_active=True,
            teacher__is_active=True
        )


class CourseReviewListView(generics.ListAPIView):
    serializer_class = CourseReviewSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        course_id = self.kwargs['course_id']
        return CourseReview.objects.filter(course_id=course_id)


class CreateCourseReviewView(generics.CreateAPIView):
    serializer_class = CourseReviewSerializer
    permission_classes = [IsStudent]
    
    def perform_create(self, serializer):
        course_id = self.kwargs['course_id']
        serializer.save(student=self.request.user, course_id=course_id)


class UpdateCourseReviewView(generics.UpdateAPIView):
    serializer_class = CourseReviewSerializer
    permission_classes = [IsStudent]
    lookup_field = 'id'
    
    def get_queryset(self):
        return CourseReview.objects.filter(student=self.request.user)


class DeleteCourseReviewView(generics.DestroyAPIView):
    permission_classes = [IsStudent]
    lookup_field = 'id'
    
    def get_queryset(self):
        return CourseReview.objects.filter(student=self.request.user)


class AvailableTimeSlotsView(generics.ListAPIView):
    serializer_class = TimeSlotSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        now = timezone.now()
        queryset = TimeSlot.objects.filter(
            start_datetime__gte=now,
            status__in=['AVAILABLE', 'PARTIALLY_BOOKED']
        )
        
        # Filter by course if provided
        course_id = self.request.query_params.get('course_id')
        if course_id:
            queryset = queryset.filter(course_id=course_id)
        
        # Filter by teacher if provided
        teacher_id = self.request.query_params.get('teacher_id')
        if teacher_id:
            queryset = queryset.filter(teacher_id=teacher_id)
        
        return queryset.order_by('start_datetime')


# Admin Course Approval Views
class PendingCoursesView(generics.ListAPIView):
    """Admin view to see all pending courses"""
    serializer_class = CourseSerializer
    permission_classes = [IsAdmin]
    
    def get_queryset(self):
        return Course.objects.filter(is_approved=False).order_by('-created_at')


class ApproveCourseView(APIView):
    """Admin endpoint to approve a course"""
    permission_classes = [IsAdmin]
    
    def post(self, request, course_id):
        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if course.is_approved:
            return Response(
                {'error': 'Course is already approved'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Approve the course
        course.is_approved = True
        course.is_active = True
        course.approved_by = request.user
        course.approved_at = timezone.now()
        course.rejection_reason = ''
        course.save()
        
        # TODO: Send notification to teacher
        
        return Response({
            'message': 'Course approved successfully',
            'course': CourseSerializer(course).data
        })


class DeclineCourseView(APIView):
    """Admin endpoint to decline a course"""
    permission_classes = [IsAdmin]
    
    def post(self, request, course_id):
        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if course.is_approved:
            return Response(
                {'error': 'Cannot decline an already approved course'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        reason = request.data.get('rejection_reason', 'No reason provided')
        
        # Decline the course
        course.is_approved = False
        course.is_active = False
        course.rejection_reason = reason
        course.save()
        
        # TODO: Send notification to teacher with rejection reason
        
        return Response({
            'message': 'Course declined successfully',
            'course': CourseSerializer(course).data
        })


class CategoryListView(generics.ListAPIView):
    """Get all active categories with course counts"""
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Category.objects.filter(is_active=True).order_by('name')


class CreateCategoryView(generics.CreateAPIView):
    """Teachers can create new categories"""
    serializer_class = CategorySerializer
    permission_classes = [IsTeacher]
    
    def perform_create(self, serializer):
        # Auto-generate code from name if not provided
        name = serializer.validated_data.get('name')
        code = serializer.validated_data.get('code')
        
        if not code:
            # Generate code from name (uppercase, replace spaces with underscores)
            code = name.upper().replace(' ', '_').replace("'", '')
        
        serializer.save(created_by=self.request.user, code=code)


class CoursesByCategoryView(generics.ListAPIView):
    """Get all courses in a specific category"""
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'price_per_session', 'title']
    
    def get_queryset(self):
        category_param = self.kwargs['category']
        
        # Try to find category by code or ID
        try:
            # Try as ID first
            category_id = int(category_param)
            category = Category.objects.get(id=category_id, is_active=True)
        except (ValueError, Category.DoesNotExist):
            # Try as code
            try:
                category = Category.objects.get(code__iexact=category_param, is_active=True)
            except Category.DoesNotExist:
                return Course.objects.none()
        
        return Course.objects.filter(
            category=category,
            is_active=True,
            is_approved=True,
            teacher__is_active=True
        ).order_by('-created_at')
