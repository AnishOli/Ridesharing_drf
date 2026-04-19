from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import VehicleBrand, VehicleColor, VehicleModel, Vehicle
from .serializers import (
    VehicleBrandSerializer,
    VehicleColorSerializer,
    VehicleModelSerializer,
    VehicleSerializer,
    VehicleCreateSerializer,
    VehicleUpdateSerializer,
    VehicleStatusUpdateSerializer,
)
from .permissions import IsDriver, IsAdminOrStaff, IsOwnerOrAdminOrStaff


# ─────────────────────────────────────────
# VEHICLE BRAND
# ─────────────────────────────────────────

class VehicleBrandListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/vehicles/brands/   → anyone authenticated can list brands
                                   (drivers/passengers need this to register vehicles)
    POST /api/vehicles/brands/   → admin/staff only
    """
    queryset           = VehicleBrand.objects.all().order_by('brand_name')
    serializer_class   = VehicleBrandSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminOrStaff()]
        return [permissions.IsAuthenticated()]


class VehicleBrandDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/vehicles/brands/<id>/   → anyone authenticated
    PATCH  /api/vehicles/brands/<id>/   → admin/staff only
    DELETE /api/vehicles/brands/<id>/   → admin/staff only
    """
    queryset         = VehicleBrand.objects.all()
    serializer_class = VehicleBrandSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.IsAuthenticated()]
        return [IsAdminOrStaff()]


# ─────────────────────────────────────────
# VEHICLE COLOR
# ─────────────────────────────────────────

class VehicleColorListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/vehicles/colors/   → anyone authenticated
    POST /api/vehicles/colors/   → admin/staff only
    """
    queryset         = VehicleColor.objects.all().order_by('color')
    serializer_class = VehicleColorSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminOrStaff()]
        return [permissions.IsAuthenticated()]


class VehicleColorDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/vehicles/colors/<id>/   → anyone authenticated
    PATCH  /api/vehicles/colors/<id>/   → admin/staff only
    DELETE /api/vehicles/colors/<id>/   → admin/staff only
    """
    queryset         = VehicleColor.objects.all()
    serializer_class = VehicleColorSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.IsAuthenticated()]
        return [IsAdminOrStaff()]


# ─────────────────────────────────────────
# VEHICLE MODEL
# ─────────────────────────────────────────

class VehicleModelListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/vehicles/models/           → anyone authenticated
    GET  /api/vehicles/models/?brand=1   → filter by brand id
    POST /api/vehicles/models/           → admin/staff only
    """
    serializer_class = VehicleModelSerializer

    def get_queryset(self):
        qs = VehicleModel.objects.select_related('brand').order_by('model_name')
        brand_id = self.request.query_params.get('brand')
        if brand_id:
            qs = qs.filter(brand__id=brand_id)
        return qs

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminOrStaff()]
        return [permissions.IsAuthenticated()]


class VehicleModelDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/vehicles/models/<id>/   → anyone authenticated
    PATCH  /api/vehicles/models/<id>/   → admin/staff only
    DELETE /api/vehicles/models/<id>/   → admin/staff only
    """
    queryset         = VehicleModel.objects.select_related('brand').all()
    serializer_class = VehicleModelSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.IsAuthenticated()]
        return [IsAdminOrStaff()]


# ─────────────────────────────────────────
# VEHICLE
# ─────────────────────────────────────────

class VehicleListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/vehicles/
         → driver sees only their own vehicles
         → admin/staff sees all vehicles
         → filter by status: /api/vehicles/?status=pending

    POST /api/vehicles/
         → only drivers can register a vehicle
         → status defaults to 'pending' (admin must approve)
    """
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsDriver()]
        return [permissions.IsAuthenticated()]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return VehicleCreateSerializer
        return VehicleSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Vehicle.objects.select_related(
            'user', 'model', 'model__brand', 'color'
        ).order_by('-created_at')

        # admin/staff see all vehicles
        if user.role in ['admin', 'staff']:
            # optional filter by status
            status_filter = self.request.query_params.get('status')
            if status_filter:
                qs = qs.filter(status=status_filter)
            return qs

        # driver sees only their own vehicles
        return qs.filter(user=user)


class VehicleDetailView(generics.RetrieveUpdateAPIView):
    """
    GET   /api/vehicles/<id>/
          → driver sees only their own vehicle
          → admin/staff sees any vehicle

    PATCH /api/vehicles/<id>/
          → driver can update only their own vehicle
          → admin/staff can update any vehicle
          → re-uploading image resets status to pending
    """
    def get_permissions(self):
        return [permissions.IsAuthenticated(), IsOwnerOrAdminOrStaff()]

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return VehicleUpdateSerializer
        return VehicleSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Vehicle.objects.select_related(
            'user', 'model', 'model__brand', 'color'
        )
        if user.role in ['admin', 'staff']:
            return qs
        return qs.filter(user=user)


class VehicleStatusUpdateView(generics.UpdateAPIView):
    """
    PATCH /api/vehicles/<id>/status/
    Admin approves, deactivates or rejects a vehicle.
    Only admin/staff can access this endpoint.
    Exposes only the status field.
    """
    permission_classes = [IsAdminOrStaff]
    serializer_class   = VehicleStatusUpdateSerializer
    queryset           = Vehicle.objects.all()
    http_method_names  = ['patch']  # only PATCH, no PUT


class VehicleDeleteView(generics.DestroyAPIView):
    """
    DELETE /api/vehicles/<id>/
    Admin/staff can delete any vehicle.
    Driver can delete only their own vehicle (and only if status is pending/inactive).
    """
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdminOrStaff]

    def get_queryset(self):
        user = self.request.user
        if user.role in ['admin', 'staff']:
            return Vehicle.objects.all()
        # driver can only delete pending or inactive vehicles
        # cannot delete an active vehicle that may be in use
        return Vehicle.objects.filter(
            user=user,
            status__in=['pending', 'inactive']
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(
            {'detail': 'Vehicle deleted successfully.'},
            status=status.HTTP_200_OK
        )