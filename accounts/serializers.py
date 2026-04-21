from rest_framework import serializers
from .models import User, DriverDocument, Address


# ─────────────────────────────────────────
# REGISTRATION
# ─────────────────────────────────────────

class RegisterSerializer(serializers.ModelSerializer):
    """
    No tokens returned here anymore.
    Returns only a success message.
    Account cannot log in until email is verified.
    is_email_verified defaults to False on User model.
    """
    password  = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model  = User
        fields = [
            'email', 'username', 'phone',
            'first_name', 'last_name',
            'country', 'role',
            'password', 'password2',
        ]

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "A user with this email already exists.")
        return value

    def validate_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError(
                "A user with this phone already exists.")
        return value

    def validate_role(self, value):
        allowed = ['passenger', 'driver']
        if value not in allowed:
            raise serializers.ValidationError(
                f"Role must be one of: {', '.join(allowed)}")
        return value

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError(
                {'password': 'Passwords do not match.'})
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        # is_active=False so user cannot log in until email verified
        user = User.objects.create_user(
            **validated_data,
            is_active=False
        )
        return user


# ─────────────────────────────────────────
# USER PROFILE — READ
# ─────────────────────────────────────────

class UserProfileSerializer(serializers.ModelSerializer):
    profile_image = serializers.SerializerMethodField()

    def get_profile_image(self, obj):
        if obj.profile_image:
            return obj.profile_image.url
        return None

    class Meta:
        model  = User
        fields = [
            'id', 'email', 'username', 'phone',
            'first_name', 'last_name',
            'country', 'role', 'status',
            'ride_status', 'profile_image',
            'is_email_verified',
            'date_joined', 'last_login',
        ]
        read_only_fields = [
            'id', 'email', 'role',
            'status', 'ride_status',
            'is_email_verified',
            'date_joined', 'last_login',
        ]


# ─────────────────────────────────────────
# USER PROFILE — UPDATE
# ─────────────────────────────────────────

class UserProfileUpdateSerializer(serializers.ModelSerializer):
    profile_image = serializers.ImageField(required=False)

    class Meta:
        model  = User
        fields = [
            'username', 'phone',
            'first_name', 'last_name',
            'country', 'profile_image',
        ]

    def validate_username(self, value):
        user = self.context['request'].user
        if User.objects.filter(username=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_phone(self, value):
        user = self.context['request'].user
        if User.objects.filter(phone=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError("This phone number is already in use.")
        return value

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

    def to_representation(self, instance):
        return UserProfileSerializer(instance, context=self.context).data


# ─────────────────────────────────────────
# CHANGE PASSWORD
# ─────────────────────────────────────────

class ChangePasswordSerializer(serializers.Serializer):
    old_password  = serializers.CharField(write_only=True)
    new_password  = serializers.CharField(write_only=True, min_length=8)
    new_password2 = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Old password is incorrect.")
        return value

    def validate(self, data):
        if data['new_password'] != data['new_password2']:
            raise serializers.ValidationError(
                {'new_password': 'New passwords do not match.'})
        return data

    def save(self):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user


# ─────────────────────────────────────────
# DRIVER DOCUMENT — CREATE / LIST
# ─────────────────────────────────────────

class DriverDocumentSerializer(serializers.ModelSerializer):
    document_image     = serializers.ImageField(required=True)
    document_image_url = serializers.SerializerMethodField()

    def get_document_image_url(self, obj):
        if obj.document_image:
            return obj.document_image.url
        return None

    class Meta:
        model  = DriverDocument
        fields = [
            'id', 'user',
            'document_type', 'document_number',
            'document_image',
            'document_image_url',
            'description', 'issued_date',
            'verification_status',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'user',
            'verification_status',
            'document_image_url',
            'created_at', 'updated_at',
        ]

    def validate_document_type(self, value):
        allowed = ['license', 'insurance', 'registration', 'identity']
        if value not in allowed:
            raise serializers.ValidationError(
                f"document_type must be one of: {', '.join(allowed)}")
        return value

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.pop('document_image', None)
        return data


# ─────────────────────────────────────────
# DRIVER DOCUMENT — UPDATE
# ─────────────────────────────────────────

class DriverDocumentUpdateSerializer(serializers.ModelSerializer):
    document_image     = serializers.ImageField(required=False)
    document_image_url = serializers.SerializerMethodField()

    def get_document_image_url(self, obj):
        if obj.document_image:
            return obj.document_image.url
        return None

    class Meta:
        model  = DriverDocument
        fields = [
            'id',
            'document_type', 'document_number',
            'document_image',
            'document_image_url',
            'description', 'issued_date',
            'verification_status',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id',
            'verification_status',
            'document_image_url',
            'created_at', 'updated_at',
        ]

    def update(self, instance, validated_data):
        if 'document_image' in validated_data:
            instance.verification_status = 'pending'
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.pop('document_image', None)
        return data


# ─────────────────────────────────────────
# ADDRESS
# ─────────────────────────────────────────

class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Address
        fields = [
            'id', 'user',
            'description', 'latitude', 'longitude',
            'city', 'state', 'country', 'postal_code',
            'location_type', 'landmark',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)