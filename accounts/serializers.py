from rest_framework import serializers
from .models import User, DriverDocument, Address


# ─────────────────────────────────────────
# REGISTRATION
# ─────────────────────────────────────────

class RegisterSerializer(serializers.ModelSerializer):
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
        # admin/staff must be created by another admin, not self-registered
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
        user = User.objects.create_user(**validated_data)
        return user


# ─────────────────────────────────────────
# USER PROFILE — READ
# ─────────────────────────────────────────

class UserProfileSerializer(serializers.ModelSerializer):
    """
    Used for: GET /api/auth/me/

    FIX: AbstractUser does not have created_at/updated_at.
    Using date_joined and last_login instead which AbstractUser provides.

    FIX: profile_image is a CloudinaryField — returns a CloudinaryResource
    object, not a string. SerializerMethodField converts it to a plain URL.
    """
    profile_image = serializers.SerializerMethodField()

    def get_profile_image(self, obj):
        if obj.profile_image:
            return obj.profile_image.url  # Cloudinary full URL
        return None

    class Meta:
        model  = User
        fields = [
            'id', 'email', 'username', 'phone',
            'first_name', 'last_name',
            'country', 'role', 'status',
            'ride_status', 'profile_image',
            'date_joined', 'last_login',   # FIX: was created_at, updated_at
        ]
        read_only_fields = [
            'id', 'email', 'role',
            'status', 'ride_status',
            'date_joined', 'last_login',
        ]


# ─────────────────────────────────────────
# USER PROFILE — UPDATE
# ─────────────────────────────────────────

class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """
    Used for: PATCH /api/auth/me/
    Frontend sends multipart/form-data when uploading a new profile image.
    Cloudinary handles upload automatically via CloudinaryField on the model.

    FIX: profile_image marked required=False because it is optional on update.
    But your model has CloudinaryField('profile_image') with no null=True —
    add blank=True, null=True to the model field to allow users without a photo.

    Model fix needed:
        profile_image = CloudinaryField('profile_image', blank=True, null=True)
    """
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
            raise serializers.ValidationError(
                "This username is already taken.")
        return value

    def validate_phone(self, value):
        user = self.context['request'].user
        if User.objects.filter(phone=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError(
                "This phone number is already in use.")
        return value

    def update(self, instance, validated_data):
        # profile_image is InMemoryUploadedFile here.
        # Assigning to CloudinaryField triggers upload to Cloudinary automatically.
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

    def to_representation(self, instance):
        # return full profile with resolved Cloudinary URL after update
        return UserProfileSerializer(instance, context=self.context).data


# ─────────────────────────────────────────
# CHANGE PASSWORD
# ─────────────────────────────────────────

class ChangePasswordSerializer(serializers.Serializer):
    """
    Used for: POST /api/auth/change-password/
    Uses base Serializer not ModelSerializer — no direct model field mapping.
    """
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
    """
    Used for: POST /api/auth/documents/  → upload document
              GET  /api/auth/documents/  → list my documents

    document_image   → write field, accepts actual file (multipart/form-data)
    document_image_url → read field, returns Cloudinary URL in response

    FIX: Your model has CloudinaryField('document_image') with no null=True.
    Add blank=True, null=True if you want document_image optional on update:
        document_image = CloudinaryField('document_image', blank=True, null=True)

    FIX: created_at and updated_at DO exist on DriverDocument (you defined them)
    so those are kept as-is unlike the User model.
    """
    document_image     = serializers.ImageField(required=True)
    document_image_url = serializers.SerializerMethodField()

    def get_document_image_url(self, obj):
        if obj.document_image:
            return obj.document_image.url  # Cloudinary full URL
        return None

    class Meta:
        model  = DriverDocument
        fields = [
            'id', 'user',
            'document_type', 'document_number',
            'document_image',      # write — accepts file upload
            'document_image_url',  # read  — returns Cloudinary URL
            'description', 'issued_date',
            'verification_status',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'user',
            'verification_status',  # only admin can change this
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
        # user is always taken from the token, never from request body
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # remove raw CloudinaryResource from response, keep only URL field
        data.pop('document_image', None)
        return data


# ─────────────────────────────────────────
# DRIVER DOCUMENT — UPDATE
# ─────────────────────────────────────────

class DriverDocumentUpdateSerializer(serializers.ModelSerializer):
    """
    Used for: PATCH /api/auth/documents/<id>/
    Re-uploading a document automatically resets verification_status to pending
    so the admin always re-reviews any re-submitted document.
    """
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
            'document_image',      # write
            'document_image_url',  # read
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
        # new image uploaded → reset to pending so admin reviews again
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
    """
    Used for: GET/POST /api/auth/addresses/
              PATCH    /api/auth/addresses/<id>/
    No Cloudinary fields here.
    """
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
        # user always injected from token, never from request body
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)