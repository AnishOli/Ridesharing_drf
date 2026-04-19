from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Ride, RideRating
from .serializers import (
    RideSerializer,
    RideRequestSerializer,
    RideAcceptSerializer,
    RideStartSerializer,
    RideCompleteSerializer,
    RideCancelSerializer,
    RideRatingSerializer,
)
from .permissions import (
    IsPassenger,
    IsDriver,
    IsPassengerOrDriver,
    IsAdminOrStaff,
    IsRidePassenger,
    IsRideDriver,
    IsRideParticipant,
)


# ─────────────────────────────────────────
# HELPER — get ride or 404
# ─────────────────────────────────────────

def get_ride_or_404(pk):
    from django.shortcuts import get_object_or_404
    return get_object_or_404(
        Ride.objects.select_related(
            'passenger', 'driver',
            'vehicle', 'vehicle__model', 'vehicle__model__brand',
            'pickup_location', 'dropoff_location',
        ),
        pk=pk
    )


# ─────────────────────────────────────────
# REQUEST A RIDE
# POST /api/rides/
# passenger only
# ─────────────────────────────────────────

class RideRequestView(generics.CreateAPIView):
    """
    Passenger requests a new ride by sending pickup + dropoff coordinates.
    Status starts as 'requested'.
    driver and vehicle are null until a driver accepts.
    """
    serializer_class   = RideRequestSerializer
    permission_classes = [IsPassenger]

    def perform_create(self, serializer):
        # inject passenger from token — never from request body
        serializer.save(passenger=self.request.user)


# ─────────────────────────────────────────
# RIDE LIST
# GET /api/rides/
# role-based queryset
# ─────────────────────────────────────────

class RideListView(generics.ListAPIView):
    """
    GET /api/rides/
    passenger → sees only their own rides
    driver    → sees only their own rides (as driver)
    admin     → sees all rides
    Supports filter by status: /api/rides/?status=completed
    """
    serializer_class   = RideSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs   = Ride.objects.select_related(
                    'passenger', 'driver',
                    'vehicle', 'vehicle__model', 'vehicle__model__brand',
                    'pickup_location', 'dropoff_location',
                ).order_by('-created_at')

        # optional status filter for all roles
        status_filter = self.request.query_params.get('status')

        if user.role == 'passenger':
            qs = qs.filter(passenger=user)
        elif user.role == 'driver':
            qs = qs.filter(driver=user)
        # admin/staff sees all — no filter on user

        if status_filter:
            qs = qs.filter(status=status_filter)

        return qs


# ─────────────────────────────────────────
# RIDE DETAIL
# GET /api/rides/<id>/
# passenger, driver of this ride, or admin
# ─────────────────────────────────────────

class RideDetailView(APIView):
    """
    GET /api/rides/<id>/
    Only the passenger, driver of the ride, or admin/staff can view.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        ride = get_ride_or_404(pk)
        user = request.user

        # check access — participant or admin
        is_participant = (
            ride.passenger == user or ride.driver == user
        )
        is_admin = user.role in ['admin', 'staff']

        if not (is_participant or is_admin):
            return Response(
                {'error': 'You do not have access to this ride.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = RideSerializer(ride, context={'request': request})
        return Response(serializer.data)


# ─────────────────────────────────────────
# AVAILABLE RIDES
# GET /api/rides/available/
# driver only — sees all 'requested' rides waiting for a driver
# ─────────────────────────────────────────

class AvailableRidesView(generics.ListAPIView):
    """
    GET /api/rides/available/
    Driver sees all rides with status='requested' that have no driver yet.
    This is the pool of rides a driver can accept.
    """
    serializer_class   = RideSerializer
    permission_classes = [IsDriver]

    def get_queryset(self):
        return Ride.objects.select_related(
                    'passenger',
                    'pickup_location', 'dropoff_location',
                ).filter(
                    status='requested',
                    driver__isnull=True,
                ).order_by('-created_at')


# ─────────────────────────────────────────
# ACCEPT RIDE
# PATCH /api/rides/<id>/accept/
# driver only
# ─────────────────────────────────────────

class RideAcceptView(APIView):
    """
    Driver accepts a requested ride by sending their vehicle id.
    Ride status moves: requested → accepted.
    Driver and vehicle are assigned.
    """
    permission_classes = [IsDriver]

    def patch(self, request, pk):
        ride = get_ride_or_404(pk)

        # make sure this ride is still available (not taken by another driver)
        if ride.status != 'requested':
            return Response(
                {'error': f"Ride is already '{ride.status}'. "
                          "It may have been accepted by another driver."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = RideAcceptSerializer(
            ride,
            data=request.data,
            partial=True,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


# ─────────────────────────────────────────
# START RIDE
# PATCH /api/rides/<id>/start/
# driver of this ride only
# ─────────────────────────────────────────

class RideStartView(APIView):
    """
    Driver starts the trip.
    Ride status moves: accepted → started.
    start_time is recorded automatically.
    No request body needed.
    """
    permission_classes = [IsDriver]

    def patch(self, request, pk):
        ride = get_ride_or_404(pk)

        # only the assigned driver of THIS ride can start it
        if ride.driver != request.user:
            return Response(
                {'error': 'You are not the driver of this ride.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = RideStartSerializer(
            ride,
            data={},
            partial=True,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


# ─────────────────────────────────────────
# COMPLETE RIDE
# PATCH /api/rides/<id>/complete/
# driver of this ride only
# ─────────────────────────────────────────

class RideCompleteView(APIView):
    """
    Driver completes the trip.
    Ride status moves: started → completed.
    Driver sends distance (km) and duration (minutes).
    fare is calculated automatically from distance + duration.
    end_time is recorded automatically.
    """
    permission_classes = [IsDriver]

    def patch(self, request, pk):
        ride = get_ride_or_404(pk)

        # only the assigned driver of THIS ride can complete it
        if ride.driver != request.user:
            return Response(
                {'error': 'You are not the driver of this ride.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = RideCompleteSerializer(
            ride,
            data=request.data,
            partial=True,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


# ─────────────────────────────────────────
# CANCEL RIDE
# PATCH /api/rides/<id>/cancel/
# passenger or driver — both can cancel
# ─────────────────────────────────────────

class RideCancelView(APIView):
    """
    Both passenger and driver can cancel.
    Cancellable statuses: requested, accepted, started.
    Cannot cancel a completed or already cancelled ride.
    Creates a RideCancellation record automatically.
    Refund logic is basic — a real project would trigger a payment refund here.
    """
    permission_classes = [IsPassengerOrDriver]

    def patch(self, request, pk):
        ride = get_ride_or_404(pk)
        user = request.user

        # only the passenger or assigned driver of THIS ride can cancel
        is_passenger = ride.passenger == user
        is_driver    = ride.driver == user

        if not (is_passenger or is_driver):
            return Response(
                {'error': 'You are not a participant of this ride.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = RideCancelSerializer(
            data=request.data,
            context={'request': request, 'ride': ride}
        )
        serializer.is_valid(raise_exception=True)
        ride = serializer.save()

        return Response(
            RideSerializer(ride, context={'request': request}).data,
            status=status.HTTP_200_OK
        )


# ─────────────────────────────────────────
# RATE RIDE
# POST /api/rides/<id>/rate/
# passenger only — after ride is completed
# ─────────────────────────────────────────

class RideRatingView(APIView):
    """
    Passenger rates the driver after ride completion.
    Rating value must be 1–5.
    One rating per ride — second attempt returns 400.
    Also stores rating value on the Ride record itself for quick access.
    """
    permission_classes = [IsPassenger]

    def post(self, request, pk):
        ride = get_ride_or_404(pk)

        # only the passenger of THIS ride can rate it
        if ride.passenger != request.user:
            return Response(
                {'error': 'You are not the passenger of this ride.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = RideRatingSerializer(
            data=request.data,
            context={'request': request, 'ride': ride}
        )
        serializer.is_valid(raise_exception=True)
        rating = serializer.save()

        return Response(
            RideRatingSerializer(rating).data,
            status=status.HTTP_201_CREATED
        )


# ─────────────────────────────────────────
# RIDE HISTORY
# GET /api/rides/history/
# passenger → their completed rides
# driver    → their completed rides
# ─────────────────────────────────────────

class RideHistoryView(generics.ListAPIView):
    """
    GET /api/rides/history/
    Returns only completed rides for the requesting user.
    Separate from /api/rides/ which returns all statuses.
    Supports pagination via DEFAULT_PAGINATION_CLASS in settings.
    """
    serializer_class   = RideSerializer
    permission_classes = [IsPassengerOrDriver]

    def get_queryset(self):
        user = self.request.user
        qs   = Ride.objects.select_related(
                    'passenger', 'driver',
                    'vehicle', 'vehicle__model', 'vehicle__model__brand',
                    'pickup_location', 'dropoff_location',
                ).filter(status='completed').order_by('-end_time')

        if user.role == 'passenger':
            return qs.filter(passenger=user)
        elif user.role == 'driver':
            return qs.filter(driver=user)

        return qs.none()


# ─────────────────────────────────────────
# ACTIVE RIDE
# GET /api/rides/active/
# passenger or driver — get their current active ride
# ─────────────────────────────────────────

class ActiveRideView(APIView):
    """
    GET /api/rides/active/
    Returns the single active ride for the requesting user.
    Active means status is 'requested', 'accepted', or 'started'.
    Returns 404 if no active ride exists.
    Useful for the frontend to restore state on app open.
    """
    permission_classes = [IsPassengerOrDriver]

    def get(self, request):
        user = request.user
        active_statuses = ['requested', 'accepted', 'started']

        if user.role == 'passenger':
            ride = Ride.objects.filter(
                        passenger=user,
                        status__in=active_statuses
                    ).select_related(
                        'passenger', 'driver',
                        'vehicle', 'vehicle__model',
                        'pickup_location', 'dropoff_location',
                    ).first()
        else:  # driver
            ride = Ride.objects.filter(
                        driver=user,
                        status__in=active_statuses
                    ).select_related(
                        'passenger', 'driver',
                        'vehicle', 'vehicle__model',
                        'pickup_location', 'dropoff_location',
                    ).first()

        if not ride:
            return Response(
                {'detail': 'No active ride found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = RideSerializer(ride, context={'request': request})
        return Response(serializer.data)