# Generated migration for Category model and Course update

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def create_initial_categories(apps, schema_editor):
    """Create initial categories from the old hardcoded choices"""
    Category = apps.get_model('courses', 'Category')
    
    initial_categories = [
        {
            'name': 'Zema',
            'code': 'ZEMA',
            'description': 'Traditional Ethiopian Orthodox chants and hymns, a rich spiritual musical heritage.',
            'icon': 'Music',
        },
        {
            'name': 'Nban',
            'code': 'NBAN',
            'description': 'The art of reading and understanding Ge\'ez scripture and religious texts.',
            'icon': 'Book',
        },
        {
            'name': 'Kirar',
            'code': 'KIRAR',
            'description': 'Traditional Ethiopian string instrument, the lyre of ancient melodies.',
            'icon': 'Guitar',
        },
    ]
    
    for cat_data in initial_categories:
        Category.objects.get_or_create(
            code=cat_data['code'],
            defaults={
                'name': cat_data['name'],
                'description': cat_data['description'],
                'icon': cat_data['icon'],
                'is_active': True,
            }
        )


def migrate_course_categories(apps, schema_editor):
    """Migrate existing course categories to use the new Category model"""
    Course = apps.get_model('courses', 'Course')
    Category = apps.get_model('courses', 'Category')
    
    # Map old category strings to new category codes
    category_mapping = {
        'ZEMA': 'ZEMA',
        'NBAN': 'NBAN',
        'KIRAR': 'KIRAR',
        'Zema': 'ZEMA',
        'Nban': 'NBAN',
        'Kirar': 'KIRAR',
    }
    
    # Get default category (Zema)
    default_category = Category.objects.filter(code='ZEMA').first()
    
    # Update all courses
    for course in Course.objects.all():
        old_category = course.category_old if hasattr(course, 'category_old') else None
        
        if old_category:
            # Try to find matching category
            category_code = category_mapping.get(old_category, 'ZEMA')
            category = Category.objects.filter(code=category_code).first()
            
            if category:
                course.category_new = category
            else:
                course.category_new = default_category
        else:
            course.category_new = default_category
        
        if course.category_new:
            course.save()


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('courses', '0003_alter_course_category'),
    ]

    operations = [
        # Create Category model
        migrations.CreateModel(
            name='Category',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True)),
                ('code', models.CharField(help_text='Unique identifier code (e.g., ZEMA)', max_length=50, unique=True)),
                ('description', models.TextField(blank=True)),
                ('icon', models.CharField(blank=True, help_text='Icon name for frontend (e.g., Music, Book, Guitar)', max_length=50)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='created_categories', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name_plural': 'Categories',
                'db_table': 'categories',
                'ordering': ['name'],
            },
        ),
        
        # Rename old category field
        migrations.RenameField(
            model_name='course',
            old_name='category',
            new_name='category_old',
        ),
        
        # Add new category field (nullable for migration)
        migrations.AddField(
            model_name='course',
            name='category_new',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='courses', to='courses.category'),
        ),
        
        # Create initial categories
        migrations.RunPython(create_initial_categories, migrations.RunPython.noop),
        
        # Migrate existing course data
        migrations.RunPython(migrate_course_categories, migrations.RunPython.noop),
        
        # Remove old category field
        migrations.RemoveField(
            model_name='course',
            name='category_old',
        ),
        
        # Rename new category field to category
        migrations.RenameField(
            model_name='course',
            old_name='category_new',
            new_name='category',
        ),
        
        # Make category non-nullable
        migrations.AlterField(
            model_name='course',
            name='category',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='courses', to='courses.category'),
        ),
    ]
