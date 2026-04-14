"""
Custom management command: create a demo superuser quickly.
Usage: python manage.py create_demo_user
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User


class Command(BaseCommand):
    help = 'Create a demo superuser (admin/admin123) for development'

    def handle(self, *args, **kwargs):
        username = 'admin'
        password = 'admin123'
        email    = 'admin@smartretail.local'

        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.WARNING(f'User "{username}" already exists.'))
        else:
            User.objects.create_superuser(username=username, email=email, password=password)
            self.stdout.write(self.style.SUCCESS(
                f'✅ Superuser created → username: {username}  password: {password}'
            ))
