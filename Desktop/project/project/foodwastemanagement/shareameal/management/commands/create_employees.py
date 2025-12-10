from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

class Command(BaseCommand):
    help = 'Create 5 employee users (role=volunteer) for dashboard access'

    def handle(self, *args, **options):
        User = get_user_model()
        employees = [
            ('employee1', 'employee1@example.com', 'EmployeePass1!'),
            ('employee2', 'employee2@example.com', 'EmployeePass2!'),
            ('employee3', 'employee3@example.com', 'EmployeePass3!'),
            ('employee4', 'employee4@example.com', 'EmployeePass4!'),
            ('employee5', 'employee5@example.com', 'EmployeePass5!'),
        ]

        created = []
        for username, email, password in employees:
            if User.objects.filter(username=username).exists():
                self.stdout.write(self.style.WARNING(f"User '{username}' already exists - skipping"))
                continue
            user = User.objects.create_user(username=username, email=email, password=password)
            # create profile lazily to avoid circular imports at top-level
            try:
                from shareameal.models import Profile
                Profile.objects.create(user=user, role='volunteer')
            except Exception as e:
                # if Profile cannot be created, delete user to avoid partial state
                user.delete()
                self.stdout.write(self.style.ERROR(f"Failed to create profile for {username}: {e}"))
                continue

            created.append((username, password))
            self.stdout.write(self.style.SUCCESS(f"Created employee: {username} / {password}"))

        if created:
            self.stdout.write(self.style.SUCCESS('\nCreated employees:'))
            for u, p in created:
                self.stdout.write(f" - {u}  (password: {p})")
        else:
            self.stdout.write(self.style.WARNING('No new employees created.'))
