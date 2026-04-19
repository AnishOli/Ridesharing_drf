from django.db import models


# ─────────────────────────────────────────
# CHOICES
# ─────────────────────────────────────────

class RideStatusChoices(models.TextChoices):
    REQUESTED = 'requested', 'Requested'  # passenger created ride
    ACCEPTED  = 'accepted',  'Accepted'   # driver accepted
    STARTED   = 'started',   'Started'    # driver started trip
    COMPLETED = 'completed', 'Completed'  # trip finished
    CANCELLED = 'cancelled', 'Cancelled'  # cancelled by either side


class CancelledByChoices(models.TextChoices):
    PASSENGER = 'passenger', 'Passenger'
    DRIVER    = 'driver',    'Driver'
    SYSTEM    = 'system',    'System'


class LocationTypeChoices(models.TextChoices):
    PICKUP  = 'pickup',  'Pickup'
    DROPOFF = 'dropoff', 'Dropoff'


# ─────────────────────────────────────────
# RIDE LOCATION
# stores pickup and dropoff coordinates
# created before the Ride so we can FK to it
# ─────────────────────────────────────────

class RideLocation(models.Model):
    latitude      = models.DecimalField(max_digits=9, decimal_places=6)
    longitude     = models.DecimalField(max_digits=9, decimal_places=6)
    city          = models.CharField(max_length=100, blank=True)
    state         = models.CharField(max_length=100, blank=True)
    country       = models.CharField(max_length=100, blank=True)
    postal_code   = models.CharField(max_length=20, blank=True)
    location_type = models.CharField(
                        max_length=20,
                        choices=LocationTypeChoices.choices,
                        blank=True)
    landmark      = models.CharField(max_length=255, blank=True)
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ride_location'

    def __str__(self):
        return f"{self.latitude}, {self.longitude}"


# ─────────────────────────────────────────
# RIDE
# core table — one row per trip
# ─────────────────────────────────────────

class Ride(models.Model):
    passenger        = models.ForeignKey(
                            'accounts.User',
                            on_delete=models.CASCADE,
                            related_name='passenger_rides')
    driver           = models.ForeignKey(
                            'accounts.User',
                            on_delete=models.SET_NULL,
                            null=True, blank=True,
                            related_name='driver_rides')
    vehicle          = models.ForeignKey(
                            'vehicles.Vehicle',
                            on_delete=models.SET_NULL,
                            null=True, blank=True,
                            related_name='rides')
    pickup_location  = models.ForeignKey(
                            RideLocation,
                            on_delete=models.SET_NULL,
                            null=True,
                            related_name='pickup_rides')
    dropoff_location = models.ForeignKey(
                            RideLocation,
                            on_delete=models.SET_NULL,
                            null=True,
                            related_name='dropoff_rides')
    start_time       = models.DateTimeField(null=True, blank=True)
    end_time         = models.DateTimeField(null=True, blank=True)
    status           = models.CharField(
                            max_length=20,
                            choices=RideStatusChoices.choices,
                            default=RideStatusChoices.REQUESTED)
    fare             = models.DecimalField(
                            max_digits=10, decimal_places=2,
                            null=True, blank=True)
    # payment          = models.ForeignKey(
    #                         'payments.Payment',
    #                         on_delete=models.SET_NULL,
    #                         null=True, blank=True,
    #                         related_name='rides')
    distance         = models.DecimalField(
                            max_digits=8, decimal_places=2,
                            null=True, blank=True)
    duration         = models.IntegerField(null=True, blank=True)  # minutes
    rating           = models.IntegerField(null=True, blank=True)
    cancellation_reason = models.CharField(max_length=255, blank=True)
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ride'

    def __str__(self):
        return f"Ride #{self.id} — {self.status}"


# ─────────────────────────────────────────
# RIDE CANCELLATION
# one-to-one with Ride — only exists if cancelled
# ─────────────────────────────────────────

class RideCancellation(models.Model):
    ride              = models.OneToOneField(
                            Ride,
                            on_delete=models.CASCADE,
                            related_name='cancellation')
    cancelled_by      = models.ForeignKey(
                            'accounts.User',
                            on_delete=models.SET_NULL,
                            null=True,
                            related_name='cancellations')
    cancelled_by_role = models.CharField(
                            max_length=20,
                            choices=CancelledByChoices.choices)
    cancellation_time = models.DateTimeField(auto_now_add=True)
    reason            = models.CharField(max_length=255, blank=True)
    refund_amount     = models.DecimalField(
                            max_digits=10, decimal_places=2,
                            null=True, blank=True)
    refund_status     = models.CharField(max_length=50, blank=True)
    created_at        = models.DateTimeField(auto_now_add=True)
    updated_at        = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ride_cancellation'

    def __str__(self):
        return f"Cancellation for Ride #{self.ride.id}"


# ─────────────────────────────────────────
# RIDE RATING
# passenger rates the driver after completion
# ─────────────────────────────────────────

class RideRating(models.Model):
    ride         = models.OneToOneField(
                        Ride,
                        on_delete=models.CASCADE,
                        related_name='ride_rating')
    user         = models.ForeignKey(
                        'accounts.User',
                        on_delete=models.CASCADE,
                        related_name='ratings_given')
    rating_value = models.IntegerField()   # 1–5
    feedback_text = models.CharField(max_length=500, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ride_rating'

    def __str__(self):
        return f"Rating {self.rating_value} for Ride #{self.ride.id}"