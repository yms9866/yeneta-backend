from rest_framework import serializers
from .models import Payment, PaymentSettings, Payout, TeacherRegistrationFee


class PaymentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    course_title = serializers.CharField(source='booking.course.title', read_only=True)
    
    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['student', 'teacher', 'admin_fee_amount', 'teacher_amount',
                           'payment_date', 'refund_date', 'created_at', 'updated_at']


class PaymentSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentSettings
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class PayoutSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    teacher_email = serializers.CharField(source='teacher.email', read_only=True)
    
    class Meta:
        model = Payout
        fields = '__all__'
        read_only_fields = ['teacher', 'stripe_transfer_id', 'payout_date', 
                           'created_at', 'updated_at']


class CreatePaymentIntentSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField()
    payment_method = serializers.ChoiceField(
        choices=['STRIPE', 'CASH', 'BANK_TRANSFER'],
        default='STRIPE'
    )


class TeacherRegistrationFeeSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    teacher_email = serializers.CharField(source='teacher.email', read_only=True)
    
    class Meta:
        model = TeacherRegistrationFee
        fields = '__all__'
        read_only_fields = ['teacher', 'payment_date', 'created_at', 'updated_at']


class CreateRegistrationFeeSerializer(serializers.Serializer):
    payment_method = serializers.ChoiceField(
        choices=['STRIPE', 'CASH', 'BANK_TRANSFER'],
        default='STRIPE'
    )


class UpdateBankDetailsSerializer(serializers.Serializer):
    bank_name = serializers.CharField(max_length=200)
    account_number = serializers.CharField(max_length=100)
    account_holder_name = serializers.CharField(max_length=200)
    bank_branch = serializers.CharField(max_length=200, required=False, allow_blank=True)
    swift_code = serializers.CharField(max_length=50, required=False, allow_blank=True)
