from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from .models import Payment, PaymentSettings, Payout
from bookings.models import Booking
from .serializers import (
    PaymentSerializer, PaymentSettingsSerializer, PayoutSerializer,
    CreatePaymentIntentSerializer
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
            settings = PaymentSettings.objects.first()
            if not settings:
                settings = PaymentSettings.objects.create()
            
            # Create payment
            payment = Payment.objects.create(
                booking=booking,
                student=request.user,
                teacher=booking.time_slot.teacher,
                amount=booking.course.price_per_session,
                payment_method=payment_method,
                admin_fee_percentage=settings.admin_fee_percentage
            )
            payment.calculate_fees()
            
            # If Stripe, create payment intent
            if payment_method == 'STRIPE':
                # TODO: Integrate with Stripe API
                payment.status = 'PENDING'
                payment.save()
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
