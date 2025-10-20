from django.contrib import admin
from .models import Payment, PaymentSettings, Payout


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['id', 'student', 'teacher', 'amount', 'status', 'payment_method', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['student__email', 'teacher__email', 'transaction_id']
    readonly_fields = ['created_at', 'updated_at', 'payment_date', 'refund_date']


@admin.register(PaymentSettings)
class PaymentSettingsAdmin(admin.ModelAdmin):
    list_display = ['admin_fee_percentage', 'currency', 'auto_payment_on_booking']
    
    def has_add_permission(self, request):
        # Only allow one instance
        return not PaymentSettings.objects.exists()


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = ['id', 'teacher', 'amount', 'status', 'payout_date', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['teacher__email', 'stripe_transfer_id']
    readonly_fields = ['created_at', 'updated_at', 'payout_date']
