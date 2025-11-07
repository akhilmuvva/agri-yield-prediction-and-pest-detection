"""Auto-generated migration for CategoryPreset model.

This migration was created by the assistant to add the CategoryPreset table.
"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('yield_predictor', '0002_modelmetadata'),
    ]

    operations = [
        migrations.CreateModel(
            name='CategoryPreset',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True)),
                ('config', models.JSONField()),
                ('is_default', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
        ),
    ]
