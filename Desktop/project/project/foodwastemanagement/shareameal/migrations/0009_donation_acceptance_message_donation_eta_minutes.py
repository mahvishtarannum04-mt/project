# Generated migration for adding acceptance message and ETA to donations

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('shareameal', '0008_donation_collected_at'),
    ]

    operations = [
        migrations.AddField(
            model_name='donation',
            name='acceptance_message',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='donation',
            name='eta_minutes',
            field=models.PositiveIntegerField(blank=True, help_text='ETA in minutes (e.g., 30 for 30 minutes)', null=True),
        ),
    ]
