from django.urls import path
from .views import (
    CreatePaymentView, StudentPaymentsView, TeacherPaymentsView,
    PaymentDetailView, AllPaymentsAdminView, PaymentSettingsView,
    TeacherPayoutsView, AllPayoutsAdminView, TeacherEarningsView
)

urlpatterns = [
    # Payments
    path('create/', CreatePaymentView.as_view(), name='create_payment'),
    path('student/', StudentPaymentsView.as_view(), name='student_payments'),
    path('teacher/', TeacherPaymentsView.as_view(), name='teacher_payments'),
    path('<int:pk>/', PaymentDetailView.as_view(), name='payment_detail'),
    path('all/', AllPaymentsAdminView.as_view(), name='all_payments'),
    
    # Payment Settings
    path('settings/', PaymentSettingsView.as_view(), name='payment_settings'),
    
    # Payouts
    path('payouts/teacher/', TeacherPayoutsView.as_view(), name='teacher_payouts'),
    path('payouts/all/', AllPayoutsAdminView.as_view(), name='all_payouts'),
    path('earnings/', TeacherEarningsView.as_view(), name='teacher_earnings'),
]
