# Generated migration file for category choices update

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0002_course_approved_at_course_approved_by_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='course',
            name='category',
            field=models.CharField(choices=[('ZEMA', 'Zema'), ('NBAN', 'Nban'), ('KIRAR', 'Kirar')], max_length=100),
        ),
    ]
