from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('yield_predictor', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='ModelMetadata',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('filename', models.CharField(max_length=255)),
                ('expected_features', models.IntegerField(blank=True, null=True)),
                ('feature_names', models.JSONField(blank=True, null=True)),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
            ],
        ),
    ]
