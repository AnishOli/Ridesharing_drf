from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import (
    RegisterSerializer,
    UserProfileSerializer,
    UserProfileUpdateSerializer,
    ChangePasswordSerializer,
    DriverDocumentSerializer,
    DriverDocumentUpdateSerializer,
    AddressSerializer,
)
from .models import User, DriverDocument, Address


# ─────────────────────────────────────────
# REGISTER
# POST /api/auth/register/
# ─────────────────────────────────────────

class RegisterView(generics.CreateAPIView):
    serializer_class   = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'user':    UserProfileSerializer(user).data,
            'refresh': str(refresh),
            'access':  str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)


# ─────────────────────────────────────────
# ME — GET profile / PATCH profile
# GET   /api/auth/me/
# PATCH /api/auth/me/
#
# FIX: was using UserProfileSerializer for both GET and PATCH.
# UserProfileSerializer has most fields as read_only so PATCH
# would silently ignore all incoming data.
# Solution: use get_serializer_class() to switch based on method.
# ─────────────────────────────────────────

class MeView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return UserProfileUpdateSerializer
        return UserProfileSerializer

    def get_object(self):
        return self.request.user


# ─────────────────────────────────────────
# CHANGE PASSWORD
# POST /api/auth/change-password/
# ─────────────────────────────────────────

class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        # invalidate current tokens so user must log in again
        # with new password — good security practice
        return Response(
            {'detail': 'Password changed successfully.'},
            status=status.HTTP_200_OK
        )


# ─────────────────────────────────────────
# LOGOUT
# POST /api/auth/logout/
# ─────────────────────────────────────────

class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            token = RefreshToken(request.data['refresh'])
            token.blacklist()
            return Response(
                {'detail': 'Logged out successfully.'},
                status=status.HTTP_205_RESET_CONTENT
            )
        except KeyError:
            return Response(
                {'error': 'refresh token is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


# ─────────────────────────────────────────
# DRIVER DOCUMENTS
# POST /api/auth/documents/       → upload new document
# GET  /api/auth/documents/       → list my documents
# ─────────────────────────────────────────

class DriverDocumentListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = DriverDocumentSerializer

    def get_queryset(self):
        # driver sees only their own documents
        # admin sees all — checked via role
        user = self.request.user
        if user.role in ['admin', 'staff']:
            return DriverDocument.objects.all().order_by('-created_at')
        return DriverDocument.objects.filter(
            user=user).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


# ─────────────────────────────────────────
# DRIVER DOCUMENT DETAIL
# GET   /api/auth/documents/<id>/  → get single document
# PATCH /api/auth/documents/<id>/  → re-upload or fix details
# ─────────────────────────────────────────

class DriverDocumentDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return DriverDocumentUpdateSerializer
        return DriverDocumentSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role in ['admin', 'staff']:
            return DriverDocument.objects.all()
        # driver can only access their own documents
        return DriverDocument.objects.filter(user=user)


# ─────────────────────────────────────────
# ADDRESS
# GET  /api/auth/addresses/       → list my addresses
# POST /api/auth/addresses/       → add new address
# ─────────────────────────────────────────

class AddressListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = AddressSerializer

    def get_queryset(self):
        return Address.objects.filter(
            user=self.request.user).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


# ─────────────────────────────────────────
# ADDRESS DETAIL
# GET    /api/auth/addresses/<id>/  → get single address
# PATCH  /api/auth/addresses/<id>/  → update address
# DELETE /api/auth/addresses/<id>/  → delete address
# ─────────────────────────────────────────

class AddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = AddressSerializer

    def get_queryset(self):
        # user can only access their own addresses
        return Address.objects.filter(user=self.request.user)