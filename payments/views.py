from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from django.conf import settings
import stripe
from .models import Payment, PaymentSettings, Payout, TeacherRegistrationFee
from bookings.models import Booking
from .serializers import (
    PaymentSerializer, PaymentSettingsSerializer, PayoutSerializer,
    CreatePaymentIntentSerializer, TeacherRegistrationFeeSerializer,
    CreateRegistrationFeeSerializer, UpdateBankDetailsSerializer
)
from accounts.permissions import IsStudent, IsTeacher, IsAdmin


class CreatePaymentView(APIView):
    permission_classes = [IsStudent]
    
    def post(self, request):
        serializer = CreatePaymentIntentSerializer(data=request.data)
        if serializer.is_valid():
            booking_id = serializer.validated_data['booking_id']
            payment_method = serializer.validated_data['payment_method']
            
            try:
                booking = Booking.objects.get(id=booking_id, student=request.user)
            except Booking.DoesNotExist:
                return Response(
                    {'error': 'Booking not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Check if payment already exists
            if hasattr(booking, 'payment'):
                return Response(
                    {'error': 'Payment already exists for this booking'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get payment settings
            settings_obj = PaymentSettings.objects.first()
            if not settings_obj:
                settings_obj = PaymentSettings.objects.create()
            
            # Create payment
            payment = Payment.objects.create(
                booking=booking,
                student=request.user,
                teacher=booking.time_slot.teacher,
                amount=booking.course.price_per_session,
                payment_method=payment_method,
                currency='USD',
                admin_fee_percentage=settings_obj.admin_fee_percentage
            )
            payment.calculate_fees()
            
            # If Stripe, create payment intent
            if payment_method == 'STRIPE':
                stripe.api_key = settings.STRIPE_SECRET_KEY
                success_url = f"{settings.FRONTEND_URL}/payments/success?booking_id={booking.id}"
                cancel_url = f"{settings.FRONTEND_URL}/payments/cancel?booking_id={booking.id}"
                session = stripe.checkout.Session.create(
                    mode='payment',
                    line_items=[{
                        'price_data': {
                            'currency': 'usd',
                            'product_data': {
                                'name': booking.course.title,
                            },
                            'unit_amount': int(payment.amount * 100),
                        },
                        'quantity': 1,
                    }],
                    metadata={
                        'booking_id': str(booking.id),
                        'payment_id': str(payment.id),
                        'student_id': str(request.user.id),
                    },
                    success_url=success_url,
                    cancel_url=cancel_url,
                )
                payment.transaction_id = session.id
                payment.status = 'PENDING'
                payment.save()
                return Response({
                    'message': 'Stripe session created',
                    'payment': PaymentSerializer(payment).data,
                    'payment_url': session.url
                }, status=status.HTTP_201_CREATED)
            else:
                payment.status = 'PENDING'
                payment.save()
            
            return Response({
                'message': 'Payment created successfully',
                'payment': PaymentSerializer(payment).data
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class StudentPaymentsView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsStudent]
    
    def get_queryset(self):
        return Payment.objects.filter(student=self.request.user).order_by('-created_at')


class TeacherPaymentsView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsTeacher]
    
    def get_queryset(self):
        return Payment.objects.filter(teacher=self.request.user).order_by('-created_at')


class PaymentDetailView(generics.RetrieveAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'STUDENT':
            return Payment.objects.filter(student=user)
        elif user.role == 'TEACHER':
            return Payment.objects.filter(teacher=user)
        elif user.role == 'ADMIN':
            return Payment.objects.all()
        return Payment.objects.none()


class AllPaymentsAdminView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsAdmin]
    queryset = Payment.objects.all().order_by('-created_at')


class PaymentSettingsView(APIView):
    permission_classes = [IsAdmin]
    
    def get(self, request):
        settings = PaymentSettings.objects.first()
        if not settings:
            settings = PaymentSettings.objects.create()
        return Response(PaymentSettingsSerializer(settings).data)
    
    def put(self, request):
        settings = PaymentSettings.objects.first()
        if not settings:
            settings = PaymentSettings.objects.create()
        
        serializer = PaymentSettingsSerializer(settings, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'message': 'Payment settings updated successfully',
                'settings': serializer.data
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TeacherPayoutsView(generics.ListAPIView):
    serializer_class = PayoutSerializer
    permission_classes = [IsTeacher]
    
    def get_queryset(self):
        return Payout.objects.filter(teacher=self.request.user).order_by('-created_at')


class AllPayoutsAdminView(generics.ListAPIView):
    serializer_class = PayoutSerializer
    permission_classes = [IsAdmin]
    queryset = Payout.objects.all().order_by('-created_at')


class TeacherEarningsView(APIView):
    permission_classes = [IsTeacher]
    
    def get(self, request):
        teacher = request.user
        
        # Calculate total earnings
        completed_payments = Payment.objects.filter(
            teacher=teacher,
            status='COMPLETED'
        )
        
        total_earnings = sum(p.teacher_amount for p in completed_payments)
        pending_earnings = sum(
            p.teacher_amount for p in Payment.objects.filter(
                teacher=teacher,
                status='PENDING'
            )
        )
        
        # Get completed payouts
        completed_payouts = Payout.objects.filter(
            teacher=teacher,
            status='COMPLETED'
        )
        total_payouts = sum(p.amount for p in completed_payouts)
        
        available_balance = total_earnings - total_payouts
        
        return Response({
            'total_earnings': float(total_earnings),
            'pending_earnings': float(pending_earnings),
            'total_payouts': float(total_payouts),
            'available_balance': float(available_balance),
            'completed_sessions': completed_payments.count()
        })


class UpdateBankDetailsView(APIView):
    """Teacher or Student updates their bank details"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = UpdateBankDetailsSerializer(data=request.data)
        if serializer.is_valid():
            user = request.user
            
            if user.role == 'TEACHER':
                profile = user.teacher_profile
            elif user.role == 'STUDENT':
                profile = user.student_profile
            else:
                return Response(
                    {'error': 'Only teachers and students can update bank details'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            # Update bank details
            profile.bank_name = serializer.validated_data['bank_name']
            profile.account_number = serializer.validated_data['account_number']
            profile.account_holder_name = serializer.validated_data['account_holder_name']
            profile.bank_branch = serializer.validated_data.get('bank_branch', '')
            
            if user.role == 'TEACHER':
                profile.swift_code = serializer.validated_data.get('swift_code', '')
            
            profile.bank_details_complete = True
            profile.save()
            
            return Response({
                'message': 'Bank details updated successfully',
                'bank_details_complete': True
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CreateTeacherRegistrationFeeView(APIView):
    """Teacher creates registration fee payment after admin approval"""
    permission_classes = [IsTeacher]
    
    def post(self, request):
        teacher = request.user
        teacher_profile = teacher.teacher_profile
        
        # Check if teacher is approved
        if teacher_profile.approval_status != 'APPROVED':
            return Response(
                {'error': 'Teacher must be approved by admin first'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if registration fee already exists
        if hasattr(teacher, 'registration_fee'):
            return Response(
                {'error': 'Registration fee already exists'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if bank details are complete
        if not teacher_profile.bank_details_complete:
            return Response(
                {'error': 'Please complete bank details before proceeding with payment'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = CreateRegistrationFeeSerializer(data=request.data)
        if serializer.is_valid():
            # Get payment settings for fee amount
            settings = PaymentSettings.objects.first()
            if not settings:
                settings = PaymentSettings.objects.create()
            
            # Create registration fee
            registration_fee = TeacherRegistrationFee.objects.create(
                teacher=teacher,
                amount=settings.teacher_registration_fee,
                payment_method=serializer.validated_data['payment_method'],
                status='PENDING'
            )
            
            return Response({
                'message': 'Registration fee created. Please complete payment.',
                'registration_fee': TeacherRegistrationFeeSerializer(registration_fee).data
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CompleteTeacherRegistrationFeeView(APIView):
    """Admin marks teacher registration fee as completed (for cash/bank transfer)"""
    permission_classes = [IsAdmin]
    
    def post(self, request, teacher_id):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        try:
            teacher = User.objects.get(id=teacher_id, role='TEACHER')
            registration_fee = teacher.registration_fee
        except User.DoesNotExist:
            return Response(
                {'error': 'Teacher not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except TeacherRegistrationFee.DoesNotExist:
            return Response(
                {'error': 'Registration fee not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if registration_fee.status == 'COMPLETED':
            return Response(
                {'error': 'Registration fee already completed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Mark as completed
        registration_fee.status = 'COMPLETED'
        registration_fee.payment_date = timezone.now()
        registration_fee.save()
        
        # Update teacher profile
        teacher_profile = teacher.teacher_profile
        teacher_profile.registration_fee_paid = True
        teacher_profile.registration_fee_paid_at = timezone.now()
        teacher_profile.can_create_courses = True
        teacher_profile.save()
        
        return Response({
            'message': 'Registration fee marked as completed',
            'registration_fee': TeacherRegistrationFeeSerializer(registration_fee).data
        })


class TeacherRegistrationFeeStatusView(APIView):
    """Teacher checks their registration fee status"""
    permission_classes = [IsTeacher]
    
    def get(self, request):
        teacher = request.user
        teacher_profile = teacher.teacher_profile
        
        response_data = {
            'is_approved': teacher_profile.approval_status == 'APPROVED',
            'bank_details_complete': teacher_profile.bank_details_complete,
            'registration_fee_paid': teacher_profile.registration_fee_paid,
            'can_create_courses': teacher_profile.can_create_courses,
        }
        
        # Check if registration fee exists
        if hasattr(teacher, 'registration_fee'):
            response_data['registration_fee'] = TeacherRegistrationFeeSerializer(teacher.registration_fee).data
        else:
            response_data['registration_fee'] = None
        
        return Response(response_data)


class AllRegistrationFeesAdminView(generics.ListAPIView):
    """Admin views all teacher registration fees"""
    serializer_class = TeacherRegistrationFeeSerializer
    permission_classes = [IsAdmin]
    queryset = TeacherRegistrationFee.objects.all().order_by('-created_at')


class StripeWebhookView(APIView):
    permission_classes = []
    authentication_classes = []
    
    def post(self, request):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
        try:
            event = stripe.Webhook.construct_event(
                payload=payload, sig_header=sig_header, secret=settings.STRIPE_WEBHOOK_SECRET
            )
        except Exception:
            return Response(status=status.HTTP_400_BAD_REQUEST)
        if event['type'] == 'checkout.session.completed':
            session = event['data']['object']
            payment_id = session.get('metadata', {}).get('payment_id')
            if payment_id:
                try:
                    payment = Payment.objects.get(id=payment_id)
                    payment.status = 'COMPLETED'
                    payment.payment_date = timezone.now()
                    pi = session.get('payment_intent')
                    if pi:
                        payment.stripe_payment_intent_id = str(pi)
                    payment.save()
                    booking = payment.booking
                    if booking.status != 'CONFIRMED':
                        booking.confirm()
                except Payment.DoesNotExist:
                    pass
        return Response(status=status.HTTP_200_OK)


class UploadManualReceiptView(APIView):
    permission_classes = [IsStudent]
    
    def post(self, request):
        from rest_framework.parsers import MultiPartParser, FormParser
        self.parser_classes = (MultiPartParser, FormParser)
        booking_id = request.data.get('booking_id')
        file_obj = request.data.get('receipt')
        if not booking_id or not file_obj:
            return Response({'error': 'booking_id and receipt are required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            booking = Booking.objects.get(id=booking_id, student=request.user)
        except Booking.DoesNotExist:
            return Response({'error': 'Booking not found'}, status=status.HTTP_404_NOT_FOUND)
        payment = getattr(booking, 'payment', None)
        if not payment:
            settings_obj = PaymentSettings.objects.first() or PaymentSettings.objects.create()
            payment = Payment.objects.create(
                booking=booking,
                student=request.user,
                teacher=booking.time_slot.teacher,
                amount=booking.course.price_per_session,
                payment_method='BANK_TRANSFER',
                currency='USD',
                admin_fee_percentage=settings_obj.admin_fee_percentage
            )
            payment.calculate_fees()
        payment.receipt_file = file_obj
        payment.status = 'PENDING'
        payment.save()
        return Response({'message': 'Receipt uploaded', 'payment': PaymentSerializer(payment).data})


class AdminReviewPaymentView(APIView):
    permission_classes = [IsAdmin]
    
    def post(self, request):
        payment_id = request.data.get('payment_id')
        action = request.data.get('action')
        if not payment_id or action not in ['APPROVE', 'REJECT']:
            return Response({'error': 'payment_id and valid action are required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            payment = Payment.objects.get(id=payment_id)
        except Payment.DoesNotExist:
            return Response({'error': 'Payment not found'}, status=status.HTTP_404_NOT_FOUND)
        if action == 'APPROVE':
            payment.status = 'COMPLETED'
            payment.payment_date = timezone.now()
            payment.save()
            booking = payment.booking
            if booking.status != 'CONFIRMED':
                booking.confirm()
            return Response({'message': 'Payment approved and booking confirmed', 'payment': PaymentSerializer(payment).data})
        else:
            payment.status = 'FAILED'
            payment.save()
            return Response({'message': 'Payment rejected', 'payment': PaymentSerializer(payment).data})
