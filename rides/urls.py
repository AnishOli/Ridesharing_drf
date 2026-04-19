from django.urls import path
from . import views

urlpatterns = [

    # ── list + create ─────────────────────────────────────
    path('',             views.RideListView.as_view()),        # GET  — all my rides
    path('request/',     views.RideRequestView.as_view()),     # POST — passenger requests ride
    path('available/',   views.AvailableRidesView.as_view()),  # GET  — driver sees open rides
    path('history/',     views.RideHistoryView.as_view()),     # GET  — completed rides
    path('active/',      views.ActiveRideView.as_view()),      # GET  — current active ride

    # ── ride detail + actions ─────────────────────────────
    path('<int:pk>/',            views.RideDetailView.as_view()),    # GET
    path('<int:pk>/accept/',     views.RideAcceptView.as_view()),    # PATCH — driver accepts
    path('<int:pk>/start/',      views.RideStartView.as_view()),     # PATCH — driver starts
    path('<int:pk>/complete/',   views.RideCompleteView.as_view()),  # PATCH — driver completes
    path('<int:pk>/cancel/',     views.RideCancelView.as_view()),    # PATCH — passenger or driver
    path('<int:pk>/rate/',       views.RideRatingView.as_view()),    # POST  — passenger rates
]