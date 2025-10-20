from django.urls import path
from .views import (
    CreateBookingView, StudentBookingsView, UpcomingBookingsView,
    CancelBookingView, CreateJoinRequestView, StudentJoinRequestsView,
    ReceivedJoinRequestsView, RespondJoinRequestView, TeacherBookingsView,
    TeacherUpcomingSessionsView, BookingDetailView, AllBookingsAdminView,
    CreateCustomTimeSlotRequestView, StudentCustomTimeSlotRequestsView,
    TeacherCustomTimeSlotRequestsView, RespondCustomTimeSlotRequestView,
    CancelCustomTimeSlotRequestView
)

urlpatterns = [
    # Student Bookings
    path('create/', CreateBookingView.as_view(), name='create_booking'),
    path('my-bookings/', StudentBookingsView.as_view(), name='student_bookings'),
    path('upcoming/', UpcomingBookingsView.as_view(), name='upcoming_bookings'),
    path('<int:booking_id>/cancel/', CancelBookingView.as_view(), name='cancel_booking'),
    path('<int:pk>/', BookingDetailView.as_view(), name='booking_detail'),
    
    # Join Requests
    path('join-request/create/', CreateJoinRequestView.as_view(), name='create_join_request'),
    path('join-requests/', StudentJoinRequestsView.as_view(), name='student_join_requests'),
    path('join-requests/received/', ReceivedJoinRequestsView.as_view(), name='received_join_requests'),
    path('join-requests/<int:request_id>/respond/', RespondJoinRequestView.as_view(), name='respond_join_request'),
    
    # Teacher Bookings
    path('teacher/bookings/', TeacherBookingsView.as_view(), name='teacher_bookings'),
    path('teacher/upcoming/', TeacherUpcomingSessionsView.as_view(), name='teacher_upcoming'),
    
    # Admin
    path('all/', AllBookingsAdminView.as_view(), name='all_bookings'),
    
    # Custom Time Slot Requests
    path('custom-timeslot-request/create/', CreateCustomTimeSlotRequestView.as_view(), name='create_custom_timeslot_request'),
    path('custom-timeslot-requests/', StudentCustomTimeSlotRequestsView.as_view(), name='student_custom_timeslot_requests'),
    path('custom-timeslot-requests/teacher/', TeacherCustomTimeSlotRequestsView.as_view(), name='teacher_custom_timeslot_requests'),
    path('custom-timeslot-requests/<int:request_id>/respond/', RespondCustomTimeSlotRequestView.as_view(), name='respond_custom_timeslot_request'),
    path('custom-timeslot-requests/<int:request_id>/cancel/', CancelCustomTimeSlotRequestView.as_view(), name='cancel_custom_timeslot_request'),
]
