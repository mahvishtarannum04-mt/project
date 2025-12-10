from django.db import models
from django.conf import settings


class Profile(models.Model):
    ROLE_CHOICES = [
        ('donor', 'Donor'),
        ('recipient', 'Recipient'),
        ('volunteer', 'Volunteer'),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    phone = models.CharField(max_length=15, blank=True, null=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.role})"


class Donation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('collected', 'Collected'),
        ('cancelled', 'Cancelled'),
    ]

    donor = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='donations')
    description = models.TextField(blank=True)
    quantity = models.PositiveIntegerField(default=1)
    pickup_time = models.DateTimeField(blank=True, null=True)
    address = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(blank=True, null=True)
    accepted_by = models.ForeignKey('Profile', on_delete=models.SET_NULL, null=True, blank=True, related_name='accepted_donations')
    collected_at = models.DateTimeField(blank=True, null=True)
    donor_notified = models.BooleanField(default=False)
    donor_seen = models.BooleanField(default=False)
    # Contact info captured at submission (may differ from profile)
    contact_email = models.EmailField(blank=True, null=True)
    contact_phone = models.CharField(max_length=30, blank=True, null=True)
    # Custom acceptance message and ETA
    acceptance_message = models.TextField(blank=True, null=True)
    eta_minutes = models.PositiveIntegerField(blank=True, null=True, help_text="ETA in minutes (e.g., 30 for 30 minutes)")

    def __str__(self):
        return f"Donation {self.id} by {self.donor.user.username} ({self.status})"


class FoodItem(models.Model):
    CATEGORY_CHOICES = [
        ('veg', 'Vegetarian'),
        ('nonveg', 'Non - Vegetarian'),
    ]

    donation = models.ForeignKey(Donation, on_delete=models.CASCADE, related_name='food_items')
    food_type = models.CharField(max_length=200)
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.food_type} ({self.category}) - {self.quantity} units"
