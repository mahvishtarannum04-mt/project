# Generated manually to add FoodItem model and remove Donation.food_type & Donation.category
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):

    dependencies = [
        ('shareameal', '0005_rename_title_donation_food_type_donation_category'),
    ]

    operations = [
        migrations.CreateModel(
            name='FoodItem',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('food_type', models.CharField(max_length=200)),
                ('category', models.CharField(choices=[('veg', 'Vegetarian'), ('nonveg', 'Non - Vegetarian')], max_length=10)),
                ('quantity', models.PositiveIntegerField(default=1)),
                ('donation', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='food_items', to='shareameal.donation')),
            ],
        ),
        migrations.RemoveField(
            model_name='donation',
            name='food_type',
        ),
        migrations.RemoveField(
            model_name='donation',
            name='category',
        ),
    ]
