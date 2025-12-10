from django.urls import path
from . import views

urlpatterns = [
    path('home/', views.home, name='home'),          # homepage
    path('about/', views.about, name='about'),  # about page
    path('tips/', views.tips, name='tips'),     # tips page
    path('contact/', views.contact, name='contact'),  # contact page

    path('', views.login, name='login'),
    path('employee/login/', views.employee_login, name='employee_login'),
    path('register/', views.register, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Simple JSON API endpoints
    path('api/profiles/', views.api_profiles, name='api_profiles'),
    path('api/profiles/<int:pk>/', views.api_profile_detail, name='api_profile_detail'),

    # Donation routes
    path('donate/', views.donate, name='donate'),
    path('donation/thanks/', views.donation_thanks, name='donation_thanks'),
    path('employee/donations/', views.employee_donations, name='employee_donations'),
    path('employee/donations/accept/<int:pk>/', views.accept_donation, name='accept_donation'),
    path('employee/donations/delete_donor/<int:pk>/', views.delete_donor, name='delete_donor'),
    path('employee/donations/collect/<int:pk>/', views.mark_collected, name='mark_collected'),
]

