from django.contrib.auth.models import Group


def is_developer(request):
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return {'is_developer': False, 'is_employee': False}
    # Developer if superuser or member of 'developer' group
    in_dev_group = user.groups.filter(name='developer').exists()
    is_dev = user.is_superuser or in_dev_group

    # Employee if user profile role == 'volunteer' or member of 'volunteer' group
    in_vol_group = user.groups.filter(name='volunteer').exists()
    is_emp = False
    try:
        is_emp = (getattr(user, 'profile', None) is not None and user.profile.role == 'volunteer') or in_vol_group
    except Exception:
        is_emp = in_vol_group

    return {'is_developer': is_dev, 'is_employee': is_emp}
