from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import Profile, Donation


class AuthTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_register_creates_user_and_profile(self):
        url = reverse('register')
        data = {
            'first_name': 'Test',
            'last_name': 'User',
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 's3cur3-pass',
            'password_confirm': 's3cur3-pass',
            'phone': '1234567890',
            'role': 'donor',
        }
        resp = self.client.post(url, data)
        # should redirect after successful registration
        self.assertEqual(resp.status_code, 302)

        User = get_user_model()
        self.assertTrue(User.objects.filter(username='testuser').exists())
        user = User.objects.get(username='testuser')
        self.assertTrue(Profile.objects.filter(user=user, role='donor').exists())

    def test_login_with_registered_user(self):
        User = get_user_model()
        username = 'loginuser'
        password = 'p@ssword'
        user = User.objects.create_user(username=username, email='login@example.com', password=password, first_name='Login')
        Profile.objects.create(user=user, role='recipient')

        url = reverse('login')
        resp = self.client.post(url, {'username': username, 'password': password})
        self.assertEqual(resp.status_code, 302)

    def test_api_profiles_returns_list(self):
        User = get_user_model()
        user1 = User.objects.create_user(username='auser', email='a@example.com', password='x')
        user2 = User.objects.create_user(username='buser', email='b@example.com', password='x')
        Profile.objects.create(user=user1, role='donor')
        Profile.objects.create(user=user2, role='recipient')

        url = reverse('api_profiles')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn('profiles', data)
        self.assertEqual(len(data['profiles']), 2)


class DonationTests(TestCase):
    def setUp(self):
        self.client = Client()
        User = get_user_model()
        # donor user
        self.donor = User.objects.create_user(username='donor1', email='donor1@example.com', password='pass')
        self.donor_profile = Profile.objects.create(user=self.donor, role='donor', phone='111222333')
        # volunteer user
        self.vol = User.objects.create_user(username='vol1', email='vol1@example.com', password='pass')
        self.vol_profile = Profile.objects.create(user=self.vol, role='volunteer')

    def test_donation_submission_creates_record(self):
        # login as donor
        self.client.login(username='donor1', password='pass')
        url = reverse('donate')
        data = {'title': 'Bread', 'description': 'Fresh bread', 'quantity': '5', 'address': '123 Main St'}
        resp = self.client.post(url, data)
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Donation.objects.filter(title='Bread', donor=self.donor_profile).exists())

    def test_employee_view_shows_donations(self):
        # create a donation
        Donation.objects.create(donor=self.donor_profile, title='Rice', quantity=2)
        # login as volunteer
        self.client.login(username='vol1', password='pass')
        url = reverse('employee_donations')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Rice')
