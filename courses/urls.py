from django.urls import path
from .views import (
    CourseListView, CourseDetailView, TeacherCourseListView,
    CreateCourseView, UpdateCourseView, DeleteCourseView,
    CourseTimeSlotsView, TeacherTimeSlotsView, CreateTimeSlotView,
    UpdateTimeSlotView, DeleteTimeSlotView, CoursesByTeacherView,
    CourseReviewListView, CreateCourseReviewView, UpdateCourseReviewView,
    DeleteCourseReviewView, AvailableTimeSlotsView,
    PendingCoursesView, ApproveCourseView, DeclineCourseView,
    CategoryListView, CreateCategoryView, CoursesByCategoryView
)

urlpatterns = [
    # Courses
    path('', CourseListView.as_view(), name='course_list'),
    path('<int:id>/', CourseDetailView.as_view(), name='course_detail'),
    path('my-courses/', TeacherCourseListView.as_view(), name='teacher_courses'),
    path('create/', CreateCourseView.as_view(), name='create_course'),
    path('<int:id>/update/', UpdateCourseView.as_view(), name='update_course'),
    path('<int:id>/delete/', DeleteCourseView.as_view(), name='delete_course'),
    path('teacher/<int:teacher_id>/', CoursesByTeacherView.as_view(), name='courses_by_teacher'),
    
    # Time Slots
    path('<int:course_id>/timeslots/', CourseTimeSlotsView.as_view(), name='course_timeslots'),
    path('timeslots/my-slots/', TeacherTimeSlotsView.as_view(), name='teacher_timeslots'),
    path('timeslots/create/', CreateTimeSlotView.as_view(), name='create_timeslot'),
    path('timeslots/<int:id>/update/', UpdateTimeSlotView.as_view(), name='update_timeslot'),
    path('timeslots/<int:slot_id>/delete/', DeleteTimeSlotView.as_view(), name='delete_timeslot'),
    path('timeslots/available/', AvailableTimeSlotsView.as_view(), name='available_timeslots'),
    
    # Reviews
    path('<int:course_id>/reviews/', CourseReviewListView.as_view(), name='course_reviews'),
    path('<int:course_id>/reviews/create/', CreateCourseReviewView.as_view(), name='create_review'),
    path('reviews/<int:id>/update/', UpdateCourseReviewView.as_view(), name='update_review'),
    path('reviews/<int:id>/delete/', DeleteCourseReviewView.as_view(), name='delete_review'),
    
    # Admin - Course Approval
    path('pending/', PendingCoursesView.as_view(), name='pending_courses'),
    path('<int:course_id>/approve/', ApproveCourseView.as_view(), name='approve_course'),
    path('<int:course_id>/decline/', DeclineCourseView.as_view(), name='decline_course'),
    
    # Categories
    path('categories/', CategoryListView.as_view(), name='category_list'),
    path('categories/create/', CreateCategoryView.as_view(), name='create_category'),
    path('categories/<str:category>/', CoursesByCategoryView.as_view(), name='courses_by_category'),
]
