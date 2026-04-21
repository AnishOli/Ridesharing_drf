from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [

    # ── registration + verification ───────────────────────
    path('register/',
         views.RegisterView.as_view()),

    path('verify-email/<str:uid>/<str:token>/',
         views.VerifyEmailView.as_view()),

    path('resend-verification/',
         views.ResendVerificationEmailView.as_view()),

    # ── login / logout / token ────────────────────────────
    path('login/',
         views.CustomLoginView.as_view()),        # replaces TokenObtainPairView

    path('token/refresh/',
         TokenRefreshView.as_view()),

    path('logout/',
         views.LogoutView.as_view()),

    # ── profile ───────────────────────────────────────────
    path('me/',
         views.MeView.as_view()),

    path('change-password/',
         views.ChangePasswordView.as_view()),

    # ── driver documents ──────────────────────────────────
    path('documents/',
         views.DriverDocumentListCreateView.as_view()),

    path('documents/<int:pk>/',
         views.DriverDocumentDetailView.as_view()),

    # ── addresses ─────────────────────────────────────────
    path('addresses/',
         views.AddressListCreateView.as_view()),

    path('addresses/<int:pk>/',
         views.AddressDetailView.as_view()),
]