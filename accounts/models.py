from django.contrib.auth.models import AbstractUser
from django.db import models
from cloudinary.models import CloudinaryField


# ─────────────────────────────────────────
# CHOICES
# ─────────────────────────────────────────

class RoleChoices(models.TextChoices):
    PASSENGER = 'passenger', 'Passenger'
    DRIVER    = 'driver',    'Driver'
    ADMIN     = 'admin',     'Admin'
    STAFF     = 'staff',     'Staff'


class UserStatusChoices(models.TextChoices):
    ACTIVE   = 'active'
    INACTIVE = 'inactive'
    BANNED   = 'banned'


class RideStatusChoices(models.TextChoices):
    ONLINE  = 'online'
    OFFLINE = 'offline'
    ON_TRIP = 'on_trip'


# ─────────────────────────────────────────
# USER
# ─────────────────────────────────────────

class User(AbstractUser):
    country       = models.CharField(max_length=100, blank=True)
    phone         = models.CharField(max_length=20, unique=True, null=True)
    username      = models.CharField(max_length=50, unique=True)
    role          = models.CharField(
                        max_length=20,
                        choices=RoleChoices.choices,
                        default=RoleChoices.PASSENGER)
    profile_image = CloudinaryField('profile_image', blank=True, null=True)
    apple_login   = models.CharField(max_length=255, blank=True, null=True)
    google_login  = models.CharField(max_length=255, blank=True, null=True)
    status        = models.CharField(
                        max_length=20,
                        choices=UserStatusChoices.choices,
                        default=UserStatusChoices.ACTIVE)
    ride_status   = models.CharField(
                        max_length=20,
                        choices=RideStatusChoices.choices,
                        default=RideStatusChoices.OFFLINE)

    # NEW — account is inactive until email is verified
    is_email_verified = models.BooleanField(default=False)

    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['username']
    email = models.EmailField(unique=True)

    class Meta:
        db_table = 'users'


# ─────────────────────────────────────────
# DRIVER DOCUMENT
# ─────────────────────────────────────────

class VerificationStatusChoices(models.TextChoices):
    PENDING  = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'


class DriverDocument(models.Model):
    user                = models.ForeignKey(
                            User,
                            on_delete=models.CASCADE,
                            related_name='documents')
    document_type       = models.CharField(max_length=100)
    document_number     = models.CharField(max_length=100)
    document_image      = CloudinaryField('document_image', blank=True, null=True)
    description         = models.TextField(blank=True)
    issued_date         = models.DateField(null=True, blank=True)
    verification_status = models.CharField(
                            max_length=20,
                            choices=VerificationStatusChoices.choices,
                            default=VerificationStatusChoices.PENDING)
    created_at          = models.DateTimeField(auto_now_add=True)
    updated_at          = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'driver_document'


# ─────────────────────────────────────────
# ADDRESS
# ─────────────────────────────────────────

class LocationTypeChoices(models.TextChoices):
    HOME  = 'home'
    WORK  = 'work'
    OTHER = 'other'


class Address(models.Model):
    user          = models.ForeignKey(
                        User,
                        on_delete=models.CASCADE,
                        related_name='addresses')
    description   = models.CharField(max_length=255, blank=True)
    latitude      = models.DecimalField(max_digits=9, decimal_places=6)
    longitude     = models.DecimalField(max_digits=9, decimal_places=6)
    city          = models.CharField(max_length=100, blank=True)
    state         = models.CharField(max_length=100, blank=True)
    country       = models.CharField(max_length=100, blank=True)
    postal_code   = models.CharField(max_length=20, blank=True)
    location_type = models.CharField(
                        max_length=20,
                        choices=LocationTypeChoices.choices,
                        default=LocationTypeChoices.HOME)
    landmark      = models.CharField(max_length=255, blank=True)
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'address'