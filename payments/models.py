from django.db import models
from django.contrib.auth import get_user_model
from bookings.models import Booking

User = get_user_model()


class Payment(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('REFUNDED', 'Refunded'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('STRIPE', 'Stripe'),
        ('CASH', 'Cash'),
        ('BANK_TRANSFER', 'Bank Transfer'),
    ]
    
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='payment')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='ETB')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='STRIPE')
    stripe_payment_intent_id = models.CharField(max_length=200, blank=True)
    stripe_charge_id = models.CharField(max_length=200, blank=True)
    transaction_id = models.CharField(max_length=200, blank=True)
    payment_date = models.DateTimeField(null=True, blank=True)
    refund_date = models.DateTimeField(null=True, blank=True)
    refund_reason = models.TextField(blank=True)
    admin_fee_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=10.0)
    admin_fee_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    teacher_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    receipt_file = models.FileField(upload_to='receipts/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'payments'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Payment {self.id} - {self.student.full_name} - {self.amount} {self.currency}"
    
    def calculate_fees(self):
        self.admin_fee_amount = (self.amount * self.admin_fee_percentage) / 100
        self.teacher_amount = self.amount - self.admin_fee_amount
        self.save()


class PaymentSettings(models.Model):
    admin_fee_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=30.0)
    teacher_registration_fee = models.DecimalField(max_digits=10, decimal_places=2, default=500.0, help_text='Registration fee for new teachers')
    currency = models.CharField(max_length=3, default='ETB')
    allow_cash_payment = models.BooleanField(default=True)
    allow_bank_transfer = models.BooleanField(default=True)
    refund_policy_days = models.PositiveIntegerField(default=3)
    auto_payment_on_booking = models.BooleanField(default=True)
    payment_deadline_hours = models.PositiveIntegerField(default=24)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'payment_settings'
        verbose_name = 'Payment Settings'
        verbose_name_plural = 'Payment Settings'
    
    def __str__(self):
        return f"Payment Settings - {self.admin_fee_percentage}% fee"


class Payout(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
    
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payouts')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='ETB')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')
    stripe_transfer_id = models.CharField(max_length=200, blank=True)
    payout_date = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'payouts'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Payout {self.id} - {self.teacher.full_name} - {self.amount} {self.currency}"


class TeacherRegistrationFee(models.Model):
    """
    Tracks teacher registration fee payments.
    Teachers must pay this fee after admin approval and before they can create courses.
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('STRIPE', 'Stripe'),
        ('CASH', 'Cash'),
        ('BANK_TRANSFER', 'Bank Transfer'),
    ]
    
    teacher = models.OneToOneField(User, on_delete=models.CASCADE, related_name='registration_fee')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='ETB')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='STRIPE')
    stripe_payment_intent_id = models.CharField(max_length=200, blank=True)
    transaction_id = models.CharField(max_length=200, blank=True)
    payment_date = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'teacher_registration_fees'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Registration Fee - {self.teacher.full_name} - {self.amount} {self.currency}"
