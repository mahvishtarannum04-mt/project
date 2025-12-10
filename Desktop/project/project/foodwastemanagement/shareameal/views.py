from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout, get_user_model
from .models import Profile, Donation, FoodItem
from django.views.decorators.http import require_http_methods
from django.core.mail import send_mail
from django.conf import settings

User = get_user_model()


def home(request):
    context = {}
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        if profile:
            # find accepted donations not yet seen by donor
            unseen = Donation.objects.filter(donor=profile, status='accepted', donor_seen=False)
            if unseen.exists():
                notifications = []
                for d in unseen:
                    # build a friendly title for the notification
                    if d.description:
                        notif_title = (d.description[:80] + '...') if len(d.description) > 80 else d.description
                    else:
                        # try to use the first few food item names
                        try:
                            items = d.food_items.all()
                            if items:
                                names = [it.food_type for it in items[:3]]
                                notif_title = ', '.join(names)
                            else:
                                notif_title = f"Donation #{d.id}"
                        except Exception:
                            notif_title = f"Donation #{d.id}"

                    notifications.append({
                        'id': d.id,
                        'title': notif_title,
                        'accepted_at': d.accepted_at,
                        'acceptance_message': d.acceptance_message,
                        'eta_minutes': d.eta_minutes,
                    })
                    d.donor_seen = True
                    d.save(update_fields=['donor_seen'])
                context['accepted_notifications'] = notifications
    return render(request, 'home.html', context)


def about(request):
    return render(request, 'about.html')


def tips(request):
    return render(request, 'tips.html')


def contact(request):
    return render(request, 'contact.html')


def login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            return redirect('home')
        return render(request, 'login.html', {'error': 'Invalid credentials'})
    return render(request, 'login.html')


def employee_login(request):
    """Login view specifically for employees (volunteers/developers/staff).
    Rejects non-employee accounts with a clear error message.
    """
    print("hello")
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            # determine employee status
            is_dev = False
            is_emp = False
            try:
                is_dev = user.is_superuser or user.groups.filter(name='developer').exists()
            except Exception:
                is_dev = user.is_superuser
            try:
                is_emp = (getattr(user, 'profile', None) is not None and user.profile.role == 'volunteer') or user.groups.filter(name='volunteer').exists() or user.is_staff
            except Exception:
                is_emp = user.is_staff

            if is_dev or is_emp:
                auth_login(request, user)
                return redirect('employee_donations')
            else:
                return render(request, 'employee_login.html', {'error': 'This login portal is for employees only. Please use your employee account.'})

        return render(request, 'employee_login.html', {'error': 'Invalid username or password. Please try again.'})

    return render(request, 'employee_login.html')


def logout_view(request):
    auth_logout(request)
    return redirect('login')


def register(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        phone = request.POST.get('phone')
        role = request.POST.get('role')

        # Basic validation
        if not username or not email or not password:
            return render(request, 'register.html', {'error': 'Missing required fields'})
        if password != password_confirm:
            return render(request, 'register.html', {'error': 'Passwords do not match'})

        # Create Django auth user
        user = User.objects.create_user(username=username, email=email, password=password, first_name=first_name or '', last_name=last_name or '')

        # Create profile
        Profile.objects.create(user=user, phone=phone, role=role)

        # Log the user in and redirect
        user = authenticate(request, username=username, password=password)
        if user:
            auth_login(request, user)
        return redirect('home')

    return render(request, 'register.html')


@require_http_methods(["GET"])
def api_profiles(request):
    profiles = Profile.objects.select_related('user').all()
    data = []
    for p in profiles:
        data.append({
            'id': p.id,
            'name': p.user.get_full_name() or p.user.username,
            'email': p.user.email,
            'phone': p.phone,
            'role': p.role,
            'created_at': p.created_at.isoformat(),
        })
    return JsonResponse({'profiles': data})


@require_http_methods(["GET"])
def api_profile_detail(request, pk):
    p = get_object_or_404(Profile, pk=pk)
    data = {
        'id': p.id,
        'name': p.user.get_full_name() or p.user.username,
        'email': p.user.email,
        'phone': p.phone,
        'role': p.role,
        'created_at': p.created_at.isoformat(),
    }
    return JsonResponse(data)


from django.utils import timezone
from django.contrib.auth import get_user_model
from django.urls import reverse


@require_http_methods(["GET", "POST"])
def donate(request):
    if not request.user.is_authenticated:
        return redirect('login')

    # get or create profile for the logged-in user
    profile = getattr(request.user, 'profile', None)
    if profile is None:
        profile = Profile.objects.create(user=request.user, role='donor')

    if request.method == 'POST':
        description = request.POST.get('description')
        pickup_time = request.POST.get('pickup_time')
        address = request.POST.get('address')
        contact_email = request.POST.get('contact_email')
        contact_phone = request.POST.get('contact_phone')

        # Create the Donation record
        donation = Donation.objects.create(
            donor=profile,
            description=description or '',
            address=address or '',
            pickup_time=pickup_time or None,
            contact_email=contact_email or request.user.email,
            contact_phone=contact_phone or (profile.phone if profile else ''),
            status='pending',
        )

        # Parse vegetarian food items
        veg_foods = request.POST.getlist('veg_food')
        veg_quantities = request.POST.getlist('veg_quantity')
        for food, qty in zip(veg_foods, veg_quantities):
            if food and qty:
                try:
                    FoodItem.objects.create(
                        donation=donation,
                        food_type=food,
                        category='veg',
                        quantity=int(qty),
                    )
                except Exception:
                    pass

        # Parse non-vegetarian food items
        nonveg_foods = request.POST.getlist('nonveg_food')
        nonveg_quantities = request.POST.getlist('nonveg_quantity')
        for food, qty in zip(nonveg_foods, nonveg_quantities):
            if food and qty:
                try:
                    FoodItem.objects.create(
                        donation=donation,
                        food_type=food,
                        category='nonveg',
                        quantity=int(qty),
                    )
                except Exception:
                    pass

        # Notify volunteers by email
        volunteers = Profile.objects.filter(role='volunteer').select_related('user')
        recipient_list = [v.user.email for v in volunteers if v.user.email]
        if recipient_list:
            subject = f"New donation submitted by {donation.donor.user.get_full_name() or donation.donor.user.username}"
            message = (
                f"A new donation has been submitted.\n\n"
                f"Donor: {donation.donor.user.get_full_name() or donation.donor.user.username}\n"
                f"Email: {donation.donor.user.email}\n"
                f"Phone: {donation.donor.phone or 'N/A'}\n"
                f"Contact Email: {donation.contact_email or 'N/A'}\n"
                f"Contact Phone: {donation.contact_phone or 'N/A'}\n"
                f"Address: {donation.address or 'N/A'}\n"
                f"Pickup Time: {donation.pickup_time or 'Not provided'}\n"
                f"Description: {donation.description or 'N/A'}\n"
                f"Food Items:\n"
            )
            for item in donation.food_items.all():
                message += f"  - {item.food_type} ({item.get_category_display()}): {item.quantity} units\n"

            from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com')
            try:
                send_mail(subject, message, from_email, recipient_list, fail_silently=True)
            except Exception:
                pass

        return redirect('donation_thanks')

    return render(request, 'donation.html')


@require_http_methods(["GET"])
def donation_thanks(request):
    return render(request, 'donation_thanks.html')


@require_http_methods(["GET"])
def employee_donations(request):
    if not request.user.is_authenticated:
        return redirect('employee_login')
    # allow developers (superuser or member of 'developer' group) or employees (volunteers)
    
    is_developer = False
    is_volunteer = False
    try:
        if request.user.is_superuser:
            is_developer = True
        else:
            is_developer = request.user.groups.filter(name='developer').exists()
    except Exception:
        is_developer = False

    try:
        is_volunteer = (request.user.profile.role == 'volunteer')
    except Exception:
        is_volunteer = False

    if not (is_developer or is_volunteer or request.user.is_staff):
        donations  = Donation.objects.all()
        print("hello ji")
        newdonation = []
        for donation in donations:
            if donation.donor.user.username == request.user.username:
                newdonation.append(donation)
               
        return render(request, 'employee_donations.html', {
                    'donations': newdonation
                    })
                # return HttpResponse(donation_details, status=403)

    donations = Donation.objects.select_related('donor__user').order_by('-created_at')
    return render(request, 'employee_donations.html', {
        'donations': donations,
        'is_developer': is_developer,
        'is_volunteer': is_volunteer,
    })


@require_http_methods(["POST"])
def accept_donation(request, pk):
    if not request.user.is_authenticated:
        return redirect('employee_login')

    # permission: developers or volunteers (employees)
    is_developer = False
    is_volunteer = False
    try:
        if request.user.is_superuser:
            is_developer = True
        else:
            is_developer = request.user.groups.filter(name='developer').exists()
    except Exception:
        is_developer = False
    try:
        is_volunteer = (request.user.profile.role == 'volunteer')
    except Exception:
        is_volunteer = False

    if not (is_developer or is_volunteer or request.user.is_staff):
        return HttpResponse('Forbidden', status=403)

    donation = get_object_or_404(Donation, pk=pk)
    if donation.status != 'pending':
        return redirect('employee_donations')

    # Get acceptance message and ETA from POST request
    acceptance_message = request.POST.get('acceptance_message', '')
    eta_minutes = request.POST.get('eta_minutes', None)
    
    # Try to convert eta_minutes to int, default to None if not provided
    try:
        eta_minutes = int(eta_minutes) if eta_minutes else None
    except (ValueError, TypeError):
        eta_minutes = None

    # set acceptance details
    donation.status = 'accepted'
    donation.accepted_at = timezone.now()
    donation.acceptance_message = acceptance_message
    donation.eta_minutes = eta_minutes
    try:
        donation.accepted_by = request.user.profile
    except Exception:
        donation.accepted_by = None
    donation.donor_notified = True
    donation.donor_seen = False
    donation.save()

    # notify donor via email
    donor_email = donation.contact_email or (donation.donor.user.email if donation.donor and donation.donor.user else None)
    if donor_email:
        # build a friendly subject and message including the list of food items
        subject = f"Your donation (ID: {donation.id}) has been accepted"
        items = []
        for item in donation.food_items.all():
            try:
                items.append(f"{item.food_type} ({item.get_category_display()}): {item.quantity}")
            except Exception:
                items.append(f"{item.food_type}: {item.quantity}")

        items_text = "\n".join([f" - {i}" for i in items]) if items else "(no items listed)"

        # Build message with custom acceptance message and ETA
        eta_text = ""
        if eta_minutes:
            eta_text = f"\n\nEstimated Time of Arrival (ETA): {eta_minutes} minute{'s' if eta_minutes != 1 else ''}\n"

        message = (
            f"Hello {donation.donor.user.get_full_name() or donation.donor.user.username},\n\n"
            f"Good news — your donation (ID: {donation.id}) has been accepted by our team.\n\n"
            f"{acceptance_message}\n"
            f"{eta_text}\n"
            f"Donation details:\n"
            f"Address: {donation.address or 'Not provided'}\n"
            f"Pickup Time: {donation.pickup_time or 'Not provided'}\n\n"
            f"Food Items:\n{items_text}\n\n"
            f"We will contact you if we need additional information.\n\n"
            f"Thank you for supporting the community.\n"
        )

        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com')
        try:
            send_mail(subject, message, from_email, [donor_email], fail_silently=False)
            donation.donor_notified = True
            donation.save(update_fields=['donor_notified'])
        except Exception:
            # do not crash the accept flow if email fails; log could be added here
            pass

    return redirect('employee_donations')


@require_http_methods(["POST"])
def delete_donor(request, pk):
    """Delete a donor (Profile + related User). Only developers or volunteers may perform this."""
    if not request.user.is_authenticated:
        return redirect('employee_login')

    # permission: developers or volunteers (employees)
    is_developer = False
    is_volunteer = False
    try:
        if request.user.is_superuser:
            is_developer = True
        else:
            is_developer = request.user.groups.filter(name='developer').exists()
    except Exception:
        is_developer = False
    try:
        is_volunteer = (request.user.profile.role == 'volunteer')
    except Exception:
        is_volunteer = False

    if not (is_developer or is_volunteer or request.user.is_staff):
        return HttpResponse('Forbidden', status=403)

    # find the profile to delete
    profile = get_object_or_404(Profile, pk=pk)

    # prevent self-deletion
    try:
        if profile.user == request.user:
            return HttpResponse('Forbidden: cannot delete yourself', status=403)
    except Exception:
        pass

    # delete the user and profile (cascade should clean donations/fooditems)
    User = get_user_model()
    try:
        user = profile.user
        user.delete()
    except Exception:
        # fallback: delete profile only
        try:
            profile.delete()
        except Exception:
            return HttpResponse('Unable to delete donor', status=500)

    return redirect('employee_donations')


@require_http_methods(["POST"])
def mark_collected(request, pk):
    """Mark a donation as collected. Accessible to developers/volunteers/staff."""
    if not request.user.is_authenticated:
        return redirect('employee_login')

    # permission check
    is_developer = False
    is_volunteer = False
    try:
        if request.user.is_superuser:
            is_developer = True
        else:
            is_developer = request.user.groups.filter(name='developer').exists()
    except Exception:
        is_developer = False
    try:
        is_volunteer = (request.user.profile.role == 'volunteer')
    except Exception:
        is_volunteer = False

    if not (is_developer or is_volunteer or request.user.is_staff):
        return HttpResponse('Forbidden', status=403)

    donation = get_object_or_404(Donation, pk=pk)
    if donation.status != 'accepted':
        return redirect('employee_donations')

    donation.status = 'collected'
    donation.collected_at = timezone.now()
    donation.save(update_fields=['status', 'collected_at'])

    # notify donor that the donation was collected
    donor_email = donation.contact_email or (donation.donor.user.email if donation.donor and donation.donor.user else None)
    if donor_email:
        subject = f"Your donation (ID: {donation.id}) has been collected"
        try:
            home_url = request.build_absolute_uri(reverse('home'))
        except Exception:
            home_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000/')

        message = (
            f"Hello {donation.donor.user.get_full_name() or donation.donor.user.username},\n\n"
            f"Good news — your donation (ID: {donation.id}) has been marked as collected by our team.\n\n"
            f"You can view the project here: {home_url}\n\n"
            f"Thank you for supporting the community.\n"
        )

        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com')
        try:
            send_mail(subject, message, from_email, [donor_email], fail_silently=True)
            donation.donor_notified = True
            donation.save(update_fields=['donor_notified'])
        except Exception:
            pass

    return redirect('employee_donations')

