from rest_framework import serializers
from .models import Ride, RideLocation, RideCancellation, RideRating


# ─────────────────────────────────────────
# RIDE LOCATION
# ─────────────────────────────────────────

class RideLocationSerializer(serializers.ModelSerializer):
    """
    Nested inside RideSerializer for read responses.
    Also used standalone when creating a ride request.
    """
    class Meta:
        model  = RideLocation
        fields = [
            'id', 'latitude', 'longitude',
            'city', 'state', 'country',
            'postal_code', 'location_type', 'landmark',
        ]
        read_only_fields = ['id']


# ─────────────────────────────────────────
# RIDE — READ
# ─────────────────────────────────────────

class RideSerializer(serializers.ModelSerializer):
    """
    Used for all GET responses — list and detail.
    Expands all FK fields so frontend never has to make extra calls.
    """
    # passenger info
    passenger_name  = serializers.SerializerMethodField()
    passenger_phone = serializers.SerializerMethodField()

    # driver info
    driver_name     = serializers.SerializerMethodField()
    driver_phone    = serializers.SerializerMethodField()

    # vehicle info
    vehicle_plate   = serializers.SerializerMethodField()
    vehicle_model   = serializers.SerializerMethodField()

    # nested location objects — full detail in response
    pickup_location  = RideLocationSerializer(read_only=True)
    dropoff_location = RideLocationSerializer(read_only=True)

    def get_passenger_name(self, obj):
        if obj.passenger:
            return f"{obj.passenger.first_name} {obj.passenger.last_name}".strip()
        return None

    def get_passenger_phone(self, obj):
        return obj.passenger.phone if obj.passenger else None

    def get_driver_name(self, obj):
        if obj.driver:
            return f"{obj.driver.first_name} {obj.driver.last_name}".strip()
        return None

    def get_driver_phone(self, obj):
        return obj.driver.phone if obj.driver else None

    def get_vehicle_plate(self, obj):
        return obj.vehicle.license_plate if obj.vehicle else None

    def get_vehicle_model(self, obj):
        if obj.vehicle and obj.vehicle.model:
            return str(obj.vehicle.model)  # calls VehicleModel.__str__
        return None

    class Meta:
        model  = Ride
        fields = [
            'id',
            'passenger', 'passenger_name', 'passenger_phone',
            'driver', 'driver_name', 'driver_phone',
            'vehicle', 'vehicle_plate', 'vehicle_model',
            'pickup_location', 'dropoff_location',
            'start_time', 'end_time',
            'status', 'fare',
            'distance', 'duration', 'rating',
            'cancellation_reason',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['__all__']


# ─────────────────────────────────────────
# RIDE REQUEST — passenger creates a ride
# ─────────────────────────────────────────

class RideRequestSerializer(serializers.ModelSerializer):
    """
    Used for: POST /api/rides/
    Passenger sends pickup + dropoff coordinates.
    pickup_location and dropoff_location are created as nested objects.
    passenger is injected from token in view — never from request body.
    status defaults to 'requested' on model.
    """
    pickup_location  = RideLocationSerializer()
    dropoff_location = RideLocationSerializer()

    class Meta:
        model  = Ride
        fields = [
            'pickup_location',
            'dropoff_location',
        ]

    def create(self, validated_data):
        # pop nested data
        pickup_data  = validated_data.pop('pickup_location')
        dropoff_data = validated_data.pop('dropoff_location')

        # create location records
        pickup  = RideLocation.objects.create(
                        location_type='pickup', **pickup_data)
        dropoff = RideLocation.objects.create(
                        location_type='dropoff', **dropoff_data)

        # passenger injected from view via perform_create
        ride = Ride.objects.create(
            pickup_location=pickup,
            dropoff_location=dropoff,
            **validated_data
        )
        return ride

    def to_representation(self, instance):
        # return full expanded response after create
        return RideSerializer(instance, context=self.context).data


# ─────────────────────────────────────────
# RIDE ACCEPT — driver accepts a ride
# ─────────────────────────────────────────

class RideAcceptSerializer(serializers.ModelSerializer):
    """
    Used for: PATCH /api/rides/<id>/accept/
    Driver sends their vehicle id.
    Status is forced to 'accepted' in the serializer.
    driver is injected from token in view.
    """
    class Meta:
        model  = Ride
        fields = ['vehicle']

    def validate_vehicle(self, vehicle):
        driver = self.context['request'].user

        # vehicle must belong to this driver
        if vehicle.user != driver:
            raise serializers.ValidationError(
                "This vehicle does not belong to you.")

        # vehicle must be active (admin approved)
        if vehicle.status != 'active':
            raise serializers.ValidationError(
                "Only active vehicles can accept rides.")

        return vehicle

    def validate(self, data):
        # ride must be in 'requested' state to be accepted
        if self.instance.status != 'requested':
            raise serializers.ValidationError(
                f"Cannot accept a ride with status '{self.instance.status}'. "
                "Only 'requested' rides can be accepted.")
        return data

    def update(self, instance, validated_data):
        instance.driver  = self.context['request'].user
        instance.vehicle = validated_data['vehicle']
        instance.status  = 'accepted'
        instance.save()
        return instance

    def to_representation(self, instance):
        return RideSerializer(instance, context=self.context).data


# ─────────────────────────────────────────
# RIDE START — driver starts the trip
# ─────────────────────────────────────────

class RideStartSerializer(serializers.ModelSerializer):
    """
    Used for: PATCH /api/rides/<id>/start/
    No request body needed — just the action.
    Validates ride must be 'accepted' before it can be started.
    Records start_time automatically.
    """
    class Meta:
        model  = Ride
        fields = []  # no input fields needed

    def validate(self, data):
        if self.instance.status != 'accepted':
            raise serializers.ValidationError(
                f"Cannot start a ride with status '{self.instance.status}'. "
                "Only 'accepted' rides can be started.")
        return data

    def update(self, instance, validated_data):
        from django.utils import timezone
        instance.status     = 'started'
        instance.start_time = timezone.now()
        instance.save()
        return instance

    def to_representation(self, instance):
        return RideSerializer(instance, context=self.context).data


# ─────────────────────────────────────────
# RIDE COMPLETE — driver completes the trip
# ─────────────────────────────────────────

class RideCompleteSerializer(serializers.ModelSerializer):
    """
    Used for: PATCH /api/rides/<id>/complete/
    Driver sends distance and duration on completion.
    fare calculation is handled here based on distance.
    Records end_time automatically.
    """
    distance = serializers.DecimalField(
                    max_digits=8, decimal_places=2,
                    required=True)
    duration = serializers.IntegerField(required=True)  # minutes

    class Meta:
        model  = Ride
        fields = ['distance', 'duration']

    def validate(self, data):
        if self.instance.status != 'started':
            raise serializers.ValidationError(
                f"Cannot complete a ride with status '{self.instance.status}'. "
                "Only 'started' rides can be completed.")
        return data

    def update(self, instance, validated_data):
        from django.utils import timezone

        instance.status   = 'completed'
        instance.end_time = timezone.now()
        instance.distance = validated_data['distance']
        instance.duration = validated_data['duration']

        # basic fare calculation
        # in a real project this would call a pricing service
        # that reads from the Pricing and Surge tables
        base_fare      = 2.00
        per_km_rate    = 1.50
        per_minute_rate = 0.20
        instance.fare  = (
            base_fare +
            (float(instance.distance) * per_km_rate) +
            (instance.duration * per_minute_rate)
        )

        instance.save()
        return instance

    def to_representation(self, instance):
        return RideSerializer(instance, context=self.context).data


# ─────────────────────────────────────────
# RIDE CANCEL — passenger or driver cancels
# ─────────────────────────────────────────

class RideCancelSerializer(serializers.Serializer):
    """
    Used for: PATCH /api/rides/<id>/cancel/
    Both passenger and driver can cancel.
    Reason is optional.
    Creates a RideCancellation record automatically.
    """
    reason = serializers.CharField(
                max_length=255,
                required=False,
                allow_blank=True)

    def validate(self, data):
        ride = self.context['ride']
        # can only cancel rides that are not already done
        if ride.status in ['completed', 'cancelled']:
            raise serializers.ValidationError(
                f"Cannot cancel a ride with status '{ride.status}'.")
        return data

    def save(self):
        from django.utils import timezone
        ride    = self.context['ride']
        user    = self.context['request'].user
        reason  = self.validated_data.get('reason', '')

        # update ride status
        ride.status               = 'cancelled'
        ride.cancellation_reason  = reason
        ride.save()

        # create cancellation record
        RideCancellation.objects.create(
            ride              = ride,
            cancelled_by      = user,
            cancelled_by_role = user.role,
            reason            = reason,
            refund_status     = 'pending' if ride.fare else '',
            refund_amount     = ride.fare if ride.fare else None,
        )
        return ride


# ─────────────────────────────────────────
# RIDE RATING — passenger rates after completion
# ─────────────────────────────────────────

class RideRatingSerializer(serializers.ModelSerializer):
    """
    Used for: POST /api/rides/<id>/rate/
    Only passengers can rate.
    Only completed rides can be rated.
    Only one rating per ride (OneToOneField on model).
    """
    class Meta:
        model  = RideRating
        fields = ['id', 'rating_value', 'feedback_text', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_rating_value(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError(
                "Rating must be between 1 and 5.")
        return value

    def validate(self, data):
        ride = self.context['ride']

        if ride.status != 'completed':
            raise serializers.ValidationError(
                "You can only rate a completed ride.")

        # check if already rated
        if hasattr(ride, 'ride_rating'):
            raise serializers.ValidationError(
                "This ride has already been rated.")

        return data

    def create(self, validated_data):
        ride = self.context['ride']
        user = self.context['request'].user

        # also store rating value on the ride itself for quick access
        ride.rating = validated_data['rating_value']
        ride.save()

        return RideRating.objects.create(
            ride=ride,
            user=user,
            **validated_data
        )


# ─────────────────────────────────────────
# RIDE CANCELLATION — read only
# ─────────────────────────────────────────

class RideCancellationSerializer(serializers.ModelSerializer):
    """
    Used in RideSerializer for reading cancellation details.
    Read only — cancellation is created via RideCancelSerializer.
    """
    cancelled_by_name = serializers.SerializerMethodField()

    def get_cancelled_by_name(self, obj):
        if obj.cancelled_by:
            return f"{obj.cancelled_by.first_name} {obj.cancelled_by.last_name}".strip()
        return None

    class Meta:
        model  = RideCancellation
        fields = [
            'id', 'cancelled_by', 'cancelled_by_name',
            'cancelled_by_role', 'cancellation_time',
            'reason', 'refund_amount', 'refund_status',
        ]
        read_only_fields = ['__all__']