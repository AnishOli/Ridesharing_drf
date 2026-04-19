from rest_framework.permissions import BasePermission


class IsDriver(BasePermission):
    """
    Allows access only to users with role = 'driver'.
    Used for: registering a vehicle, updating own vehicle.
    """
    message = "Only drivers can perform this action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role == 'driver'
        )


class IsAdminOrStaff(BasePermission):
    """
    Allows access only to users with role = 'admin' or 'staff'.
    Used for: creating brands/colors/models, approving vehicles.
    """
    message = "Only admin or staff can perform this action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role in ['admin', 'staff']
        )


class IsOwnerOrAdminOrStaff(BasePermission):
    """
    Object-level permission.
    Allows access if:
      - user is the owner of the object (vehicle.user == request.user)
      - OR user is admin/staff
    Used for: viewing/updating a specific vehicle.
    """
    message = "You do not have permission to access this vehicle."

    def has_object_permission(self, request, view, obj):
        if request.user.role in ['admin', 'staff']:
            return True
        return obj.user == request.user