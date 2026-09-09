"""
Update Payment Settings Script
Run this after migrations to set default values for new features
"""
import os
import sys
import django

# Add the parent directory to the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import PaymentSettings


def update_payment_settings():
    """Update payment settings with new defaults"""
    print("🔧 Updating Payment Settings...")
    
    settings = PaymentSettings.objects.first()
    
    if settings:
        print(f"   Found existing settings (ID: {settings.id})")
        settings.admin_fee_percentage = 30.0
        settings.teacher_registration_fee = 500.0
        settings.save()
        print("   ✅ Updated existing settings:")
    else:
        print("   Creating new payment settings...")
        settings = PaymentSettings.objects.create(
            admin_fee_percentage=30.0,
            teacher_registration_fee=500.0,
            currency='ETB',
            allow_cash_payment=True,
            allow_bank_transfer=True,
            refund_policy_days=3,
            auto_payment_on_booking=True,
            payment_deadline_hours=24
        )
        print("   ✅ Created new settings:")
    
    print(f"      - Admin Fee: {settings.admin_fee_percentage}%")
    print(f"      - Teacher Registration Fee: {settings.teacher_registration_fee} {settings.currency}")
    print(f"      - Currency: {settings.currency}")
    print()


def display_summary():
    """Display summary of changes"""
    print("=" * 60)
    print("📊 PAYMENT SETTINGS SUMMARY")
    print("=" * 60)
    
    settings = PaymentSettings.objects.first()
    
    if settings:
        print(f"Admin Fee Percentage:      {settings.admin_fee_percentage}%")
        print(f"Teacher Share:             {100 - float(settings.admin_fee_percentage)}%")
        print(f"Registration Fee:          {settings.teacher_registration_fee} {settings.currency}")
        print(f"Allow Cash Payment:        {settings.allow_cash_payment}")
        print(f"Allow Bank Transfer:       {settings.allow_bank_transfer}")
        print()
        print("💡 Payment Split Example (150 ETB booking):")
        amount = 150.0
        admin_fee = amount * (float(settings.admin_fee_percentage) / 100)
        teacher_amount = amount - admin_fee
        print(f"   Total:           {amount} ETB")
        print(f"   Admin Fee (30%): {admin_fee} ETB")
        print(f"   Teacher (70%):   {teacher_amount} ETB")
    else:
        print("❌ No payment settings found!")
    
    print("=" * 60)


if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("🚀 YENETA PAYMENT SETTINGS UPDATE")
    print("=" * 60)
    print()
    
    try:
        update_payment_settings()
        display_summary()
        
        print("✅ Payment settings updated successfully!")
        print()
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)
