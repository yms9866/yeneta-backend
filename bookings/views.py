from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from django.db.models import Q
from .models import Booking, JoinRequest, SessionAttendance, CustomTimeSlotRequest
from courses.models import TimeSlot, Course
from .serializers import (
    BookingSerializer, CreateBookingSerializer, JoinRequestSerializer,
    CreateJoinRequestSerializer, RespondJoinRequestSerializer,
    SessionAttendanceSerializer, CustomTimeSlotRequestSerializer,
    CreateCustomTimeSlotRequestSerializer, RespondCustomTimeSlotRequestSerializer
)
from accounts.permissions import IsStudent, IsTeacher
from .validators import validate_no_time_conflict, validate_teacher_availability
from utils.zoom_helper import create_zoom_meeting


class CreateBookingView(APIView):
    permission_classes = [IsStudent]
    
    def post(self, request):
        serializer = CreateBookingSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            # CreateBookingSerializer.validate returns a TimeSlot object under 'time_slot'
            time_slot = serializer.validated_data['time_slot']
            notes = serializer.validated_data.get('notes', '')
            
            # Check if student already booked this slot
            existing_booking = Booking.objects.filter(
                student=request.user,
                time_slot=time_slot
            ).first()
            
            if existing_booking:
                return Response(
                    {'error': 'You have already booked this time slot'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check if slot is available
            if time_slot.available_slots() <= 0:
                return Response(
                    {'error': 'No available slots. Consider requesting to join.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check for scheduling conflicts
            conflicting_bookings = Booking.objects.filter(
                student=request.user,
                status__in=['PENDING', 'CONFIRMED'],
                time_slot__start_datetime__lt=time_slot.end_datetime,
                time_slot__end_datetime__gt=time_slot.start_datetime
            )
            
            if conflicting_bookings.exists():
                return Response(
                    {'error': 'You have a conflicting booking at this time'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Determine if this is a primary booking
            is_primary = not Booking.objects.filter(time_slot=time_slot).exists()

            # Create booking as PENDING (payment required)
            booking = Booking.objects.create(
                student=request.user,
                time_slot=time_slot,
                course=time_slot.course,
                status='PENDING',
                is_primary=is_primary,
                notes=notes
            )

            # Reflect slot occupancy (PENDING counts toward availability)
            time_slot.update_status()

            return Response({
                'message': 'Booking created. Complete payment to confirm.',
                'booking': BookingSerializer(booking).data
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class StudentBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsStudent]
    
    def get_queryset(self):
        status_filter = self.request.query_params.get('status')
        queryset = Booking.objects.filter(student=self.request.user)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset.order_by('-booking_date')


class UpcomingBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsStudent]
    
    def get_queryset(self):
        now = timezone.now()
        return Booking.objects.filter(
            student=self.request.user,
            status='CONFIRMED',
            time_slot__start_datetime__gte=now
        ).order_by('time_slot__start_datetime')


class CancelBookingView(APIView):
    permission_classes = [IsStudent]
    
    def post(self, request, booking_id):
        try:
            booking = Booking.objects.get(id=booking_id, student=request.user)
        except Booking.DoesNotExist:
            return Response(
                {'error': 'Booking not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if booking.status == 'CANCELLED':
            return Response(
                {'error': 'Booking is already cancelled'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get time slot before deleting to update its status
        time_slot = booking.time_slot
        
        # Delete the booking record
        booking.delete()
        
        # Update time slot status after deletion
        time_slot.update_status()
        
        return Response({
            'message': 'Booking cancelled and removed successfully'
        })


class CreateJoinRequestView(APIView):
    permission_classes = [IsStudent]
    
    def post(self, request):
        serializer = CreateJoinRequestSerializer(data=request.data)
        if serializer.is_valid():
            time_slot_id = serializer.validated_data['time_slot_id']
            request_message = serializer.validated_data.get('request_message', '')
            
            try:
                time_slot = TimeSlot.objects.get(id=time_slot_id)
            except TimeSlot.DoesNotExist:
                return Response(
                    {'error': 'Time slot not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Check if student already has a booking or request for this slot
            existing_booking = Booking.objects.filter(
                student=request.user,
                time_slot=time_slot
            ).first()
            
            if existing_booking:
                return Response(
                    {'error': 'You have already booked this time slot'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            existing_request = JoinRequest.objects.filter(
                student=request.user,
                time_slot=time_slot,
                status='PENDING'
            ).first()
            
            if existing_request:
                return Response(
                    {'error': 'You already have a pending join request for this slot'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get primary booking
            primary_booking = Booking.objects.filter(
                time_slot=time_slot,
                is_primary=True
            ).first()
            
            if not primary_booking:
                return Response(
                    {'error': 'No primary booking found for this slot'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create join request
            join_request = JoinRequest.objects.create(
                student=request.user,
                time_slot=time_slot,
                course=time_slot.course,
                primary_student=primary_booking.student,
                request_message=request_message
            )
            
            return Response({
                'message': 'Join request sent successfully',
                'join_request': JoinRequestSerializer(join_request).data
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class StudentJoinRequestsView(generics.ListAPIView):
    serializer_class = JoinRequestSerializer
    permission_classes = [IsStudent]
    
    def get_queryset(self):
        return JoinRequest.objects.filter(student=self.request.user).order_by('-requested_at')


class ReceivedJoinRequestsView(generics.ListAPIView):
    serializer_class = JoinRequestSerializer
    permission_classes = [IsStudent]
    
    def get_queryset(self):
        return JoinRequest.objects.filter(
            primary_student=self.request.user,
            status='PENDING'
        ).order_by('-requested_at')


class RespondJoinRequestView(APIView):
    permission_classes = [IsStudent]
    
    def post(self, request, request_id):
        try:
            join_request = JoinRequest.objects.get(
                id=request_id,
                primary_student=request.user
            )
        except JoinRequest.DoesNotExist:
            return Response(
                {'error': 'Join request not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if join_request.status != 'PENDING':
            return Response(
                {'error': 'This request has already been responded to'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = RespondJoinRequestSerializer(data=request.data)
        if serializer.is_valid():
            action = serializer.validated_data['action']
            response_message = serializer.validated_data.get('response_message', '')
            
            try:
                if action == 'APPROVE':
                    join_request.approve(response_message)
                    message = 'Join request approved successfully'
                else:
                    join_request.reject(response_message)
                    message = 'Join request rejected'
                
                return Response({
                    'message': message,
                    'join_request': JoinRequestSerializer(join_request).data
                })
            except ValueError as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TeacherBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsTeacher]
    
    def get_queryset(self):
        return Booking.objects.filter(
            time_slot__teacher=self.request.user
        ).order_by('-booking_date')


class TeacherUpcomingSessionsView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsTeacher]
    
    def get_queryset(self):
        now = timezone.now()
        return Booking.objects.filter(
            time_slot__teacher=self.request.user,
            status='CONFIRMED',
            time_slot__start_datetime__gte=now
        ).order_by('time_slot__start_datetime')


class BookingDetailView(generics.RetrieveAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'STUDENT':
            return Booking.objects.filter(student=user)
        elif user.role == 'TEACHER':
            return Booking.objects.filter(time_slot__teacher=user)
        return Booking.objects.none()


class AllBookingsAdminView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Booking.objects.all().order_by('-booking_date')


# Custom Time Slot Request Views
class CreateCustomTimeSlotRequestView(APIView):
    """Student creates a custom time slot request"""
    permission_classes = [IsStudent]
    
    def post(self, request):
        # Pass request context to serializer to access the current user
        serializer = CreateCustomTimeSlotRequestSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            # Get the course object from the serializer's validated data
            # The validate_course_id method already returns a Course object
            course = serializer.validated_data['course_id']
            
            # The course is already validated in the serializer, but let's double check
            # that it's active and approved as an extra safety measure
            if not (hasattr(course, 'is_approved') and hasattr(course, 'is_active') and 
                   course.is_approved and course.is_active):
                return Response(
                    {'error': 'Course is not available for booking'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create the request with teacher conflict information if any
            teacher_conflicts = serializer.validated_data.get('teacher_conflicts', {'has_conflicts': False})
            
            custom_request = CustomTimeSlotRequest.objects.create(
                student=request.user,
                course=course,
                teacher=course.teacher,
                requested_start_datetime=serializer.validated_data['requested_start_datetime'],
                requested_end_datetime=serializer.validated_data['requested_end_datetime'],
                meeting_type=serializer.validated_data.get('meeting_type', 'ZOOM'),
                student_message=serializer.validated_data.get('student_message', ''),
                teacher_has_conflicts=teacher_conflicts.get('has_conflicts', False),
                conflict_details=teacher_conflicts if teacher_conflicts.get('has_conflicts') else None
            )
            
            # TODO: Send notification to teacher
            
            return Response({
                'message': 'Custom time slot request submitted successfully',
                'request': CustomTimeSlotRequestSerializer(custom_request).data
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class StudentCustomTimeSlotRequestsView(generics.ListAPIView):
    """Student views their custom time slot requests"""
    serializer_class = CustomTimeSlotRequestSerializer
    permission_classes = [IsStudent]
    
    def get_queryset(self):
        return CustomTimeSlotRequest.objects.filter(student=self.request.user)


class TeacherCustomTimeSlotRequestsView(generics.ListAPIView):
    """Teacher views custom time slot requests for their courses"""
    serializer_class = CustomTimeSlotRequestSerializer
    permission_classes = [IsTeacher]
    
    def get_queryset(self):
        status_filter = self.request.query_params.get('status', 'PENDING')
        queryset = CustomTimeSlotRequest.objects.filter(teacher=self.request.user)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter.upper())
        
        return queryset


class RespondCustomTimeSlotRequestView(APIView):
    """Teacher approves or declines a custom time slot request"""
    permission_classes = [IsTeacher]
    
    def post(self, request, request_id):
        try:
            custom_request = CustomTimeSlotRequest.objects.get(
                id=request_id,
                teacher=request.user
            )
        except CustomTimeSlotRequest.DoesNotExist:
            return Response(
                {'error': 'Request not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if custom_request.status != 'PENDING':
            return Response(
                {'error': f'Request has already been {custom_request.status.lower()}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Pass request context to serializer
        serializer = RespondCustomTimeSlotRequestSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            action = serializer.validated_data['action']
            teacher_response = serializer.validated_data.get('teacher_response', '')
            
            if action == 'APPROVE':
                try:
                    time_slot, booking = custom_request.approve(teacher_response)
                    
                    # TODO: Send notification to student
                    
                    return Response({
                        'message': 'Request approved and time slot created',
                        'request': CustomTimeSlotRequestSerializer(custom_request).data,
                        'time_slot': time_slot.id,
                        'booking': booking.id
                    })
                except Exception as e:
                    return Response(
                        {'error': str(e)},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            else:  # DECLINE
                custom_request.decline(teacher_response)
                
                # TODO: Send notification to student
                
                return Response({
                    'message': 'Request declined',
                    'request': CustomTimeSlotRequestSerializer(custom_request).data
                })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CancelCustomTimeSlotRequestView(APIView):
    """Student cancels their pending custom time slot request"""
    permission_classes = [IsStudent]
    
    def post(self, request, request_id):
        try:
            custom_request = CustomTimeSlotRequest.objects.get(
                id=request_id,
                student=request.user
            )
        except CustomTimeSlotRequest.DoesNotExist:
            return Response(
                {'error': 'Request not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if custom_request.status != 'PENDING':
            return Response(
                {'error': 'Can only cancel pending requests'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        custom_request.cancel()
        
        return Response({
            'message': 'Request cancelled successfully',
            'request': CustomTimeSlotRequestSerializer(custom_request).data
        })
