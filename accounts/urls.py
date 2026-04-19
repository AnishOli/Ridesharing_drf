from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from . import views

urlpatterns = [

    # ── auth ──────────────────────────────
    path('register/',        views.RegisterView.as_view()),
    path('login/',           TokenObtainPairView.as_view()),   # returns access + refresh
    path('token/refresh/',   TokenRefreshView.as_view()),      # refresh access token
    path('logout/',          views.LogoutView.as_view()),
    path('change-password/', views.ChangePasswordView.as_view()),

    # ── profile ───────────────────────────
    path('me/',              views.MeView.as_view()),          # GET + PATCH

    # ── driver documents ──────────────────
    path('documents/',       views.DriverDocumentListCreateView.as_view()),   # GET + POST
    path('documents/<int:pk>/', views.DriverDocumentDetailView.as_view()),    # GET + PATCH

    # ── addresses ─────────────────────────
    path('addresses/',          views.AddressListCreateView.as_view()),       # GET + POST
    path('addresses/<int:pk>/', views.AddressDetailView.as_view()),           # GET + PATCH + DELETE
]