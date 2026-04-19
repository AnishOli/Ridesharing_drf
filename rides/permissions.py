from rest_framework.permissions import BasePermission


class IsPassenger(BasePermission):
    """
    Allows access only to users with role = 'passenger'.
    Used for: requesting a ride, rating a ride.
    """
    message = "Only passengers can perform this action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role == 'passenger'
        )


class IsDriver(BasePermission):
    """
    Allows access only to users with role = 'driver'.
    Used for: accepting, starting, completing a ride.
    """
    message = "Only drivers can perform this action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role == 'driver'
        )


class IsPassengerOrDriver(BasePermission):
    """
    Allows passengers and drivers.
    Used for: cancelling a ride (both sides can cancel).
    """
    message = "Only passengers or drivers can perform this action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role in ['passenger', 'driver']
        )


class IsAdminOrStaff(BasePermission):
    """
    Allows access only to admin or staff.
    Used for: viewing all rides.
    """
    message = "Only admin or staff can perform this action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role in ['admin', 'staff']
        )


class IsRidePassenger(BasePermission):
    """
    Object-level permission.
    Checks that the requesting user is the passenger of this ride.
    Used for: rating a ride, cancelling as passenger.
    """
    message = "You are not the passenger of this ride."

    def has_object_permission(self, request, view, obj):
        return obj.passenger == request.user


class IsRideDriver(BasePermission):
    """
    Object-level permission.
    Checks that the requesting user is the assigned driver of this ride.
    Used for: starting, completing a ride.
    """
    message = "You are not the driver of this ride."

    def has_object_permission(self, request, view, obj):
        return obj.driver == request.user


class IsRideParticipant(BasePermission):
    """
    Object-level permission.
    Checks that the requesting user is either the passenger or driver.
    Used for: viewing ride detail, cancelling.
    """
    message = "You are not a participant of this ride."

    def has_object_permission(self, request, view, obj):
        return (
            obj.passenger == request.user or
            obj.driver == request.user
        )