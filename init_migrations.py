"""
Script to initialize migrations for all apps
Run: python init_migrations.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.core.management import call_command

print("="*60)
print("Creating migrations for all apps...")
print("="*60)

apps = ['accounts', 'courses', 'bookings', 'payments', 'notifications']

for app in apps:
    try:
        print(f"\n[{app}] Creating migrations...")
        call_command('makemigrations', app, interactive=False)
        print(f"✓ [{app}] Migrations created successfully")
    except Exception as e:
        print(f"✗ [{app}] Error: {e}")

print("\n" + "="*60)
print("Running migrations...")
print("="*60)

try:
    call_command('migrate', interactive=False)
    print("\n✓ All migrations applied successfully!")
except Exception as e:
    print(f"\n✗ Migration failed: {e}")

print("\n" + "="*60)
print("Database setup complete!")
print("="*60)
