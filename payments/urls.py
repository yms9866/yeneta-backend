from django.urls import path
from .views import (
    CreatePaymentView, StudentPaymentsView, TeacherPaymentsView,
    PaymentDetailView, AllPaymentsAdminView, PaymentSettingsView,
    TeacherPayoutsView, AllPayoutsAdminView, TeacherEarningsView,
    UpdateBankDetailsView, CreateTeacherRegistrationFeeView,
    CompleteTeacherRegistrationFeeView, TeacherRegistrationFeeStatusView,
    AllRegistrationFeesAdminView, StripeWebhookView, UploadManualReceiptView,
    AdminReviewPaymentView
)

urlpatterns = [
    # Payments
    path('create/', CreatePaymentView.as_view(), name='create_payment'),
    path('student/', StudentPaymentsView.as_view(), name='student_payments'),
    path('teacher/', TeacherPaymentsView.as_view(), name='teacher_payments'),
    path('<int:pk>/', PaymentDetailView.as_view(), name='payment_detail'),
    path('all/', AllPaymentsAdminView.as_view(), name='all_payments'),
    path('webhook/stripe/', StripeWebhookView.as_view(), name='stripe_webhook'),
    
    # Payment Settings
    path('settings/', PaymentSettingsView.as_view(), name='payment_settings'),
    
    # Payouts
    path('payouts/teacher/', TeacherPayoutsView.as_view(), name='teacher_payouts'),
    path('payouts/all/', AllPayoutsAdminView.as_view(), name='all_payouts'),
    path('earnings/', TeacherEarningsView.as_view(), name='teacher_earnings'),
    
    # Bank Details
    path('bank-details/', UpdateBankDetailsView.as_view(), name='update_bank_details'),
    # Manual Receipt
    path('manual/upload-receipt/', UploadManualReceiptView.as_view(), name='upload_manual_receipt'),
    path('admin/review-payment/', AdminReviewPaymentView.as_view(), name='admin_review_payment'),
    
    # Teacher Registration Fee
    path('registration-fee/create/', CreateTeacherRegistrationFeeView.as_view(), name='create_registration_fee'),
    path('registration-fee/status/', TeacherRegistrationFeeStatusView.as_view(), name='registration_fee_status'),
    path('registration-fee/complete/<int:teacher_id>/', CompleteTeacherRegistrationFeeView.as_view(), name='complete_registration_fee'),
    path('registration-fee/all/', AllRegistrationFeesAdminView.as_view(), name='all_registration_fees'),
]
