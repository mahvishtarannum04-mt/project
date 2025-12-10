from django.contrib import admin
from .models import Profile, Donation, FoodItem


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone', 'created_at')
    search_fields = ('user__username', 'user__email', 'user__first_name')
    list_filter = ('role',)


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ('id', 'donor', 'contact_email', 'contact_phone', 'status', 'accepted_by', 'accepted_at', 'donor_notified', 'created_at')
    search_fields = ('donor__user__username', 'donor__user__email')
    list_filter = ('status',)
    readonly_fields = ('created_at',)


@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ('food_type', 'category', 'quantity', 'donation')
    search_fields = ('food_type', 'donation__donor__user__username')
    list_filter = ('category',)
