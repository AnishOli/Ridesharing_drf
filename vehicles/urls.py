from django.urls import path
from . import views

urlpatterns = [

    # ── brands ────────────────────────────────────────────
    path('brands/',           views.VehicleBrandListCreateView.as_view()),  # GET + POST
    path('brands/<int:pk>/',  views.VehicleBrandDetailView.as_view()),      # GET + PATCH + DELETE

    # ── colors ────────────────────────────────────────────
    path('colors/',           views.VehicleColorListCreateView.as_view()),  # GET + POST
    path('colors/<int:pk>/',  views.VehicleColorDetailView.as_view()),      # GET + PATCH + DELETE

    # ── models ────────────────────────────────────────────
    path('models/',           views.VehicleModelListCreateView.as_view()),  # GET + POST
    path('models/<int:pk>/',  views.VehicleModelDetailView.as_view()),      # GET + PATCH + DELETE

    # ── vehicles ──────────────────────────────────────────
    path('',                  views.VehicleListCreateView.as_view()),       # GET + POST
    path('<int:pk>/',         views.VehicleDetailView.as_view()),           # GET + PATCH
    path('<int:pk>/status/',  views.VehicleStatusUpdateView.as_view()),     # PATCH (admin only)
    path('<int:pk>/delete/',  views.VehicleDeleteView.as_view()),           # DELETE
]