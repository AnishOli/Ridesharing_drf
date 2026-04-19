from rest_framework import serializers
from .models import VehicleBrand, VehicleColor, VehicleModel, Vehicle


# ─────────────────────────────────────────
# VEHICLE BRAND
# ─────────────────────────────────────────

class VehicleBrandSerializer(serializers.ModelSerializer):
    """
    GET  /api/vehicles/brands/     → anyone can list brands
    POST /api/vehicles/brands/     → admin/staff only (enforced in views)
    PATCH/DELETE                   → admin/staff only (enforced in views)
    """
    class Meta:
        model  = VehicleBrand
        fields = ['id', 'brand_name', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_brand_name(self, value):
        # case-insensitive duplicate check, excludes self on update
        qs = VehicleBrand.objects.filter(brand_name__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A brand with this name already exists.")
        return value


# ─────────────────────────────────────────
# VEHICLE COLOR
# ─────────────────────────────────────────

class VehicleColorSerializer(serializers.ModelSerializer):
    """
    GET  /api/vehicles/colors/     → anyone can list colors
    POST /api/vehicles/colors/     → admin/staff only (enforced in views)
    """
    class Meta:
        model  = VehicleColor
        fields = ['id', 'color', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_color(self, value):
        qs = VehicleColor.objects.filter(color__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "This color already exists.")
        return value


# ─────────────────────────────────────────
# VEHICLE MODEL
# ─────────────────────────────────────────

class VehicleModelSerializer(serializers.ModelSerializer):
    """
    GET  /api/vehicles/models/           → anyone can list
    GET  /api/vehicles/models/?brand=1   → filter by brand id
    POST /api/vehicles/models/           → admin/staff only (enforced in views)

    brand      → write: send brand id
    brand_name → read:  returns brand name string
    """
    brand_name = serializers.CharField(
                    source='brand.brand_name',
                    read_only=True)

    class Meta:
        model  = VehicleModel
        fields = [
            'id', 'model_name',
            'brand',       # write — send brand id
            'brand_name',  # read  — returns brand name string
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'brand_name', 'created_at', 'updated_at']

    def validate(self, data):
        # prevent duplicate model name under same brand
        qs = VehicleModel.objects.filter(
            model_name__iexact=data.get('model_name', ''),
            brand=data.get('brand')
        )
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "This model already exists under the selected brand.")
        return data


# ─────────────────────────────────────────
# VEHICLE — READ
# ─────────────────────────────────────────

class VehicleSerializer(serializers.ModelSerializer):
    """
    Used for: GET /api/vehicles/
              GET /api/vehicles/<id>/

    All FK fields expanded for readable responses.
    image_url is CloudinaryField — converted to plain URL via
    SerializerMethodField. Same pattern as accounts profile_image.
    """
    model_name   = serializers.CharField(
                        source='model.model_name',
                        read_only=True)
    brand_name   = serializers.CharField(
                        source='model.brand.brand_name',
                        read_only=True)
    color_name   = serializers.CharField(
                        source='color.color',
                        read_only=True)
    driver_email = serializers.CharField(
                        source='user.email',
                        read_only=True)

    # CloudinaryField returns CloudinaryResource object not a string
    # SerializerMethodField converts it to a plain URL
    image_url = serializers.SerializerMethodField()

    def get_image_url(self, obj):
        if obj.image_url:
            return obj.image_url.url  # Cloudinary full URL
        return None

    class Meta:
        model  = Vehicle
        fields = [
            'id',
            'user', 'driver_email',
            'model', 'model_name', 'brand_name',
            'color', 'color_name',
            'year', 'license_plate',
            'registration_number', 'registration_expiry',
            'vehicle_type', 'capacity',
            'insurance_number', 'insurance_expiry',
            'image_url',
            'status',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'user', 'driver_email',
            'model_name', 'brand_name', 'color_name',
            'status',
            'image_url',
            'created_at', 'updated_at',
        ]


# ─────────────────────────────────────────
# VEHICLE — CREATE
# ─────────────────────────────────────────

class VehicleCreateSerializer(serializers.ModelSerializer):
    """
    Used for: POST /api/vehicles/
    Only drivers can hit this endpoint (enforced via IsDriver permission).
    image_url accepts actual file upload (multipart/form-data).
    Cloudinary handles storage automatically via CloudinaryField on model.
    Response returned via VehicleSerializer (full expanded read).
    """
    image_url = serializers.ImageField(required=False)

    class Meta:
        model  = Vehicle
        fields = [
            'model', 'color',
            'year', 'license_plate',
            'registration_number', 'registration_expiry',
            'vehicle_type', 'capacity',
            'insurance_number', 'insurance_expiry',
            'image_url',
        ]

    def validate_year(self, value):
        import datetime
        current_year = datetime.date.today().year
        if value < 1990 or value > current_year:
            raise serializers.ValidationError(
                f"Year must be between 1990 and {current_year}.")
        return value

    def validate_license_plate(self, value):
        qs = Vehicle.objects.filter(license_plate__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A vehicle with this license plate already exists.")
        return value.upper()  # always store uppercase

    def validate_registration_number(self, value):
        qs = Vehicle.objects.filter(registration_number__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A vehicle with this registration number already exists.")
        return value

    def create(self, validated_data):
        # user always injected from token, never from request body
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)

    def to_representation(self, instance):
        # return full expanded response after create
        return VehicleSerializer(instance, context=self.context).data


# ─────────────────────────────────────────
# VEHICLE — UPDATE
# ─────────────────────────────────────────

class VehicleUpdateSerializer(serializers.ModelSerializer):
    """
    Used for: PATCH /api/vehicles/<id>/
    Driver updates their own vehicle details.
    Re-uploading image resets status to pending for admin re-approval.
    Driver cannot touch status — admin only via VehicleStatusUpdateSerializer.
    """
    image_url = serializers.ImageField(required=False)

    class Meta:
        model  = Vehicle
        fields = [
            'model', 'color',
            'year', 'license_plate',
            'registration_number', 'registration_expiry',
            'vehicle_type', 'capacity',
            'insurance_number', 'insurance_expiry',
            'image_url',
        ]

    def validate_year(self, value):
        import datetime
        current_year = datetime.date.today().year
        if value < 1990 or value > current_year:
            raise serializers.ValidationError(
                f"Year must be between 1990 and {current_year}.")
        return value

    def validate_license_plate(self, value):
        qs = Vehicle.objects.filter(license_plate__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A vehicle with this license plate already exists.")
        return value.upper()

    def update(self, instance, validated_data):
        # new image uploaded → reset to pending so admin re-approves
        if 'image_url' in validated_data:
            instance.status = 'pending'
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

    def to_representation(self, instance):
        # return full expanded response after update
        return VehicleSerializer(instance, context=self.context).data


# ─────────────────────────────────────────
# VEHICLE STATUS UPDATE — admin only
# ─────────────────────────────────────────

class VehicleStatusUpdateSerializer(serializers.ModelSerializer):
    """
    Used for: PATCH /api/vehicles/<id>/status/
    Admin approves, deactivates or rejects a vehicle.
    Only exposes status field — nothing else changeable here.
    """
    class Meta:
        model  = Vehicle
        fields = ['id', 'status', 'updated_at']
        read_only_fields = ['id', 'updated_at']

    def validate_status(self, value):
        allowed = ['active', 'inactive', 'rejected']
        if value not in allowed:
            raise serializers.ValidationError(
                f"Status must be one of: {', '.join(allowed)}")
        return value

    def to_representation(self, instance):
        # return full vehicle after status change
        return VehicleSerializer(instance, context=self.context).data