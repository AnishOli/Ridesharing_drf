from django.db import models
from cloudinary.models import CloudinaryField


# ─────────────────────────────────────────
# CHOICES
# ─────────────────────────────────────────

class VehicleTypeChoices(models.TextChoices):
    SEDAN     = 'sedan',     'Sedan'
    SUV       = 'suv',       'SUV'
    HATCHBACK = 'hatchback', 'Hatchback'
    BIKE      = 'bike',      'Bike'
    VAN       = 'van',       'Van'
    TRUCK     = 'truck',     'Truck'


class CapacityChoices(models.IntegerChoices):
    TWO   = 2,  '2 Seats'
    FOUR  = 4,  '4 Seats'
    SIX   = 6,  '6 Seats'
    EIGHT = 8,  '8 Seats'


class VehicleStatusChoices(models.TextChoices):
    PENDING  = 'pending',  'Pending'   # registered, waiting admin approval
    ACTIVE   = 'active',   'Active'    # approved, can accept rides
    INACTIVE = 'inactive', 'Inactive'  # driver deactivated it
    REJECTED = 'rejected', 'Rejected'  # admin rejected


# ─────────────────────────────────────────
# VEHICLE BRAND
# e.g. Toyota, Honda, Suzuki
# ─────────────────────────────────────────

class VehicleBrand(models.Model):
    brand_name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'vehicle_brand'

    def __str__(self):
        return self.brand_name


# ─────────────────────────────────────────
# VEHICLE COLOR
# e.g. Red, White, Black
# ─────────────────────────────────────────

class VehicleColor(models.Model):
    color      = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'vehicle_color'

    def __str__(self):
        return self.color


# ─────────────────────────────────────────
# VEHICLE MODEL
# e.g. Corolla (Toyota), Civic (Honda)
# ─────────────────────────────────────────

class VehicleModel(models.Model):
    model_name = models.CharField(max_length=100)
    brand      = models.ForeignKey(
                    VehicleBrand,
                    on_delete=models.CASCADE,
                    related_name='models')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table        = 'vehicle_model'
        unique_together = ('model_name', 'brand')

    def __str__(self):
        return f"{self.brand.brand_name} {self.model_name}"


# ─────────────────────────────────────────
# VEHICLE
# actual car a driver registers
# ─────────────────────────────────────────

class Vehicle(models.Model):
    user                = models.ForeignKey(
                            'accounts.User',
                            on_delete=models.CASCADE,
                            related_name='vehicles')
    model               = models.ForeignKey(
                            VehicleModel,
                            on_delete=models.SET_NULL,
                            null=True,
                            related_name='vehicles')
    year                = models.IntegerField()
    color               = models.ForeignKey(
                            VehicleColor,
                            on_delete=models.SET_NULL,
                            null=True,
                            related_name='vehicles')
    license_plate       = models.CharField(max_length=20, unique=True)
    registration_number = models.CharField(max_length=100, unique=True)
    registration_expiry = models.DateField(null=True, blank=True)
    vehicle_type        = models.CharField(
                            max_length=20,
                            choices=VehicleTypeChoices.choices)
    capacity            = models.IntegerField(
                            choices=CapacityChoices.choices,
                            default=CapacityChoices.FOUR)
    insurance_number    = models.CharField(max_length=100, blank=True)
    insurance_expiry    = models.DateField(null=True, blank=True)
    image_url           = CloudinaryField(
                            'vehicle_images',
                            blank=True,
                            null=True)
    status              = models.CharField(
                            max_length=20,
                            choices=VehicleStatusChoices.choices,
                            default=VehicleStatusChoices.PENDING)
    created_at          = models.DateTimeField(auto_now_add=True)
    updated_at          = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'vehicle'

    def __str__(self):
        return f"{self.license_plate} — {self.user.email}"